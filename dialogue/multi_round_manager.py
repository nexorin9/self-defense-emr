"""Multi-round dialogue manager for challenge-defense dialogues.

Manages the full three-round dialogue flow:
- Challenge 1 -> Defense 1 -> Evaluation 1
- Challenge 2 -> Defense 2 -> Evaluation 2
- Final Rebuttal -> Final Verdict

Supports depth control to prevent infinite questioning.
"""

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Callable

from llm.base_client import BaseLLMClient

from models.challenge import ChallengePoint, RiskLevel
from generators.defense_argument import DefenseNarrative
from generators.challenge_generator import ChallengeGenerator

from dialogue.dialogue_round import (
    DialogueRound,
    DialogueRole,
    DialogueMessage,
    RoundStatus,
)
from dialogue.single_round_manager import SingleRoundManager
from dialogue.dialogue_state import (
    DialogueState,
    DialoguePhase,
    DialogueTurn,
    DialogueStateMachine,
)
from dialogue.dialogue_history import (
    DialogueSessionHistory,
    DialogueHistoryManager,
    ChallengeDialogueHistory,
)
from dialogue.depth_controller import DepthController, DepthConfig, DepthStrategy
from dialogue.max_rounds_enforcer import (
    MaxRoundsEnforcer,
    RoundLimitConfig,
    EnforcementResult,
)
from dialogue.response_evaluator import ResponseEvaluator, EvaluationResult


@dataclass
class MultiRoundDialogueResult:
    """Result of a complete multi-round dialogue."""
    dialogue_id: str

    # Overall outcome
    is_successful: bool
    resolution_rate: float  # 0.0-1.0
    total_rounds: int
    total_turns: int

    # Individual round results
    rounds: list[DialogueRound]
    evaluations: list[EvaluationResult]

    # Final verdict
    final_verdict: str
    final_verdict_reason: str

    # Summary
    summary: dict = field(default_factory=dict)
    started_at: datetime = field(default_factory=datetime.now)
    ended_at: Optional[datetime] = None

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "dialogue_id": self.dialogue_id,
            "is_successful": self.is_successful,
            "resolution_rate": self.resolution_rate,
            "total_rounds": self.total_rounds,
            "total_turns": self.total_turns,
            "rounds": [r.to_dict() for r in self.rounds],
            "evaluations": [e.to_dict() for e in self.evaluations],
            "final_verdict": self.final_verdict,
            "final_verdict_reason": self.final_verdict_reason,
            "summary": self.summary,
            "started_at": self.started_at.isoformat(),
            "ended_at": self.ended_at.isoformat() if self.ended_at else None,
        }


class MultiRoundManager:
    """Manages multi-round challenge-defense dialogues.

    Coordinates:
    - SingleRoundManager for individual rounds
    - DialogueState for phase/turn management
    - DialogueHistory for recording
    - DepthController for follow-up control
    - MaxRoundsEnforcer for limit enforcement
    """

    def __init__(
        self,
        llm_client: BaseLLMClient,
        max_rounds: int = 3,
        enable_depth_control: bool = True,
        enable_rounds_enforcement: bool = True,
        depth_config: Optional[DepthConfig] = None,
        rounds_config: Optional[RoundLimitConfig] = None,
    ):
        """Initialize multi-round manager.

        Args:
            llm_client: LLM client for generating responses
            max_rounds: Maximum number of rounds (default 3)
            enable_depth_control: Enable depth control (default True)
            enable_rounds_enforcement: Enable rounds enforcement (default True)
            depth_config: Optional depth controller configuration
            rounds_config: Optional rounds enforcer configuration
        """
        self.llm_client = llm_client

        # Core components
        self.single_round_manager = SingleRoundManager(llm_client)
        self.response_evaluator = self.single_round_manager.evaluator

        # State management
        self.state_machine = DialogueStateMachine(max_rounds=max_rounds)
        self.history_manager = DialogueHistoryManager()

        # Depth and rounds control
        self.depth_control_enabled = enable_depth_control
        self.depth_controller = DepthController(depth_config) if enable_depth_control else None

        self.rounds_enforcement_enabled = enable_rounds_enforcement
        self.rounds_enforcer = MaxRoundsEnforcer(
            max_rounds=max_rounds,
            config=rounds_config,
        )

        # Current dialogue state
        self._current_state: Optional[DialogueState] = None
        self._current_history: Optional[DialogueSessionHistory] = None
        self._challenge_rounds: dict[str, list[DialogueRound]] = {}

    def start_dialogue(
        self,
        challenges: list[ChallengePoint],
        dialogue_id: Optional[str] = None,
    ) -> DialogueState:
        """Start a new multi-round dialogue.

        Args:
            challenges: List of challenges to discuss
            dialogue_id: Optional dialogue ID (generated if not provided)

        Returns:
            Initial DialogueState
        """
        dialogue_id = dialogue_id or str(uuid.uuid4())[:8]
        challenge_ids = [c.challenge_id for c in challenges]

        # Create state
        self._current_state = self.state_machine.create_state(
            dialogue_id=dialogue_id,
            challenges=challenge_ids,
        )

        # Create history
        self._current_history = self.history_manager.create_session(dialogue_id)
        for challenge in challenges:
            self._current_history.add_challenge_history(challenge.challenge_id)

        # Initialize rounds enforcer
        if self.rounds_enforcement_enabled:
            self.rounds_enforcer.start_dialogue(dialogue_id)

        # Initialize challenge rounds tracking
        self._challenge_rounds = {c.challenge_id: [] for c in challenges}

        # Transition to initial phase
        self._current_state.transition_to(
            DialoguePhase.CHALLENGE_INTRODUCED,
            DialogueTurn.INSPECTOR,
        )

        return self._current_state

    def process_defense(
        self,
        challenge_id: str,
        defense_narrative: DefenseNarrative,
    ) -> tuple[DialogueRound, EvaluationResult]:
        """Process defense for a challenge.

        Args:
            challenge_id: The challenge being defended
            defense_narrative: The defense narrative

        Returns:
            Tuple of (updated dialogue round, evaluation result)
        """
        if self._current_state is None:
            raise ValueError("Dialogue not started. Call start_dialogue first.")

        # Check depth control
        if self.depth_control_enabled and self.depth_controller:
            if not self.depth_controller.can_follow_up(
                self._get_challenge_for_id(challenge_id)
            ):
                raise ValueError(f"Maximum follow-up depth reached for challenge {challenge_id}")

        # Check rounds enforcement
        if self.rounds_enforcement_enabled:
            result = self.rounds_enforcer.can_follow_up_challenge(
                challenge_id,
                is_critical=self._is_critical_challenge(challenge_id),
            )
            if result == EnforcementResult.HARD_LIMIT_REACHED:
                raise ValueError(f"Maximum rounds reached for challenge {challenge_id}")

        # Create or get dialogue round for this challenge
        dialogue_round = self._get_or_create_round(challenge_id)

        # Process defense
        updated_round, evaluation = self.single_round_manager.process_defense(
            dialogue_round=dialogue_round,
            defense_narrative=defense_narrative,
        )

        # Update state
        self._current_state.transition_to(
            DialoguePhase.DEFENSE_PROVIDED,
            DialogueTurn.SYSTEM,
        )

        # Record in history
        if self._current_history:
            self._current_history.add_turn_to_challenge(
                challenge_id=challenge_id,
                speaker=DialogueRole.DEFENDER,
                content=defense_narrative.summary or str(defense_narrative),
                evaluation_score=evaluation.defense_score.overall_score,
            )

        # Update depth
        if self.depth_control_enabled and self.depth_controller:
            self.depth_controller.increment_depth(challenge_id)

        return updated_round, evaluation

    def generate_follow_up(
        self,
        challenge_id: str,
        defense_response: str,
        evaluation: EvaluationResult,
    ) -> str:
        """Generate follow-up question based on defense.

        Args:
            challenge_id: The challenge being followed up
            defense_response: The defense response
            evaluation: The evaluation result

        Returns:
            Follow-up question content
        """
        if self._current_state is None:
            raise ValueError("Dialogue not started. Call start_dialogue first.")

        challenge = self._get_challenge_for_id(challenge_id)

        # Check if we should terminate early
        if self.depth_control_enabled and self.depth_controller:
            should_terminate, reason = self.depth_controller.should_terminate_early(
                challenge_id,
                evaluation.defense_score.overall_score,
            )
            if should_terminate:
                return ""

        # Generate follow-up using challenge generator
        generator = ChallengeGenerator(
            llm_client=self.llm_client,
            challenge_templates=[],
        )

        follow_up = generator.generate_follow_up(
            original_challenge=challenge,
            defense_response=defense_response,
            round_number=self._get_round_number(challenge_id),
        )

        # Record follow-up
        if self._current_history:
            self._current_history.add_turn_to_challenge(
                challenge_id=challenge_id,
                speaker=DialogueRole.INSPECTOR,
                content=follow_up,
                evaluation_score=evaluation.defense_score.overall_score,
            )

        # Update state
        current_depth = self.depth_controller.get_current_depth(challenge_id) if self.depth_controller else 0
        if current_depth == 1:
            self._current_state.transition_to(DialoguePhase.FOLLOW_UP_1, DialogueTurn.INSPECTOR)
        elif current_depth >= 2:
            self._current_state.transition_to(DialoguePhase.FOLLOW_UP_2, DialogueTurn.INSPECTOR)

        # Record round start in enforcer
        if self.rounds_enforcement_enabled:
            self.rounds_enforcer.record_round_start(
                self._current_state.dialogue_id,
                challenge_id,
            )

        return follow_up

    def conclude_challenge(
        self,
        challenge_id: str,
        final_evaluation: EvaluationResult,
        verdict: str,
        verdict_reason: str,
    ) -> DialogueRound:
        """Conclude dialogue for a specific challenge.

        Args:
            challenge_id: Challenge ID
            final_evaluation: Final evaluation result
            verdict: Verdict string
            verdict_reason: Reason for verdict

        Returns:
            Concluded dialogue round
        """
        if self._current_state is None:
            raise ValueError("Dialogue not started.")

        rounds = self._challenge_rounds.get(challenge_id, [])
        if not rounds:
            raise ValueError(f"No rounds found for challenge {challenge_id}")

        last_round = rounds[-1]

        # Conclude the round
        concluded_round = self.single_round_manager.conclude_round(
            dialogue_round=last_round,
            evaluation=final_evaluation,
            final_rebuttal=verdict,
        )

        # Update state
        self._current_state.transition_to(
            DialoguePhase.EVALUATION_COMPLETE,
            DialogueTurn.SYSTEM,
        )

        # Record in history
        if self._current_history:
            self._current_history.record_resolution(
                challenge_id,
                verdict == "resolved",
            )

        # End in enforcer
        if self.rounds_enforcement_enabled:
            self.rounds_enforcer.end_challenge(
                challenge_id,
                concluded=True,
                reason=verdict_reason,
            )

        return concluded_round

    def conclude_dialogue(self) -> MultiRoundDialogueResult:
        """Conclude the entire dialogue session.

        Returns:
            Complete dialogue result
        """
        if self._current_state is None:
            raise ValueError("Dialogue not started.")

        dialogue_id = self._current_state.dialogue_id

        # Update state
        self._current_state.transition_to(
            DialoguePhase.CONCLUDED,
            DialogueTurn.SYSTEM,
        )

        # Get all rounds and evaluations
        all_rounds = []
        all_evaluations = []
        for rounds in self._challenge_rounds.values():
            all_rounds.extend(rounds)

        # Calculate resolution rate
        resolved = sum(1 for r in all_rounds if r.is_resolved)
        resolution_rate = resolved / len(all_rounds) if all_rounds else 0.0

        # Determine final verdict
        if resolution_rate >= 0.7:
            final_verdict = "resolved"
            final_verdict_reason = "大部分质疑已得到充分回应"
        elif resolution_rate >= 0.4:
            final_verdict = "partial"
            final_verdict_reason = "部分质疑已回应，仍需补充材料"
        else:
            final_verdict = "unresolved"
            final_verdict_reason = "大部分质疑未能充分回应，需要进一步整改"

        # Create result
        result = MultiRoundDialogueResult(
            dialogue_id=dialogue_id,
            is_successful=resolution_rate >= 0.5,
            resolution_rate=resolution_rate,
            total_rounds=len(all_rounds),
            total_turns=sum(len(r.messages) for r in all_rounds),
            rounds=all_rounds,
            evaluations=all_evaluations,
            final_verdict=final_verdict,
            final_verdict_reason=final_verdict_reason,
            summary=self._current_history.get_dialogue_summary() if self._current_history else {},
        )
        result.ended_at = datetime.now()

        # End enforcer
        if self.rounds_enforcement_enabled:
            self.rounds_enforcer.end_dialogue(dialogue_id, final_verdict)

        # End history session
        if self._current_history:
            self.history_manager.end_session(dialogue_id)

        return result

    def get_dialogue_summary(self) -> dict:
        """Get summary of current dialogue.

        Returns:
            Summary dictionary
        """
        if self._current_state is None:
            return {"status": "not_started"}

        state_summary = self._current_state.get_summary()

        if self._current_history:
            history_summary = self._current_history.get_dialogue_summary()
        else:
            history_summary = {}

        return {
            "state": state_summary,
            "history": history_summary,
            "depth_control_enabled": self.depth_control_enabled,
            "rounds_enforcement_enabled": self.rounds_enforcement_enabled,
        }

    def _get_or_create_round(self, challenge_id: str) -> DialogueRound:
        """Get or create a dialogue round for a challenge.

        Args:
            challenge_id: Challenge ID

        Returns:
            DialogueRound
        """
        challenge = self._get_challenge_for_id(challenge_id)
        rounds = self._challenge_rounds.get(challenge_id, [])

        if not rounds:
            # Create first round
            round_number = 1
        else:
            # Create follow-up round
            round_number = len(rounds) + 1

        dialogue_round = self.single_round_manager.start_round(
            challenge=challenge,
            round_number=round_number,
        )

        rounds.append(dialogue_round)
        self._challenge_rounds[challenge_id] = rounds

        return dialogue_round

    def _get_challenge_for_id(self, challenge_id: str) -> ChallengePoint:
        """Get challenge object by ID.

        Args:
            challenge_id: Challenge ID

        Returns:
            ChallengePoint
        """
        if self._current_state is None:
            raise ValueError("Dialogue not started.")

        challenges = self._current_state.challenges_being_discussed
        # We need to return the actual ChallengePoint, not just the ID
        # This should be cached during start_dialogue
        for cid in challenges:
            if cid == challenge_id:
                # Return a minimal ChallengePoint
                from models.challenge import ChallengeType, RiskLevel
                return ChallengePoint(
                    challenge_id=challenge_id,
                    challenge_type=ChallengeType.OTHER,
                    title="Challenge",
                    content="",
                    risk_level=RiskLevel.MEDIUM,
                )

        raise ValueError(f"Challenge {challenge_id} not found in dialogue")

    def _get_round_number(self, challenge_id: str) -> int:
        """Get current round number for a challenge.

        Args:
            challenge_id: Challenge ID

        Returns:
            Current round number
        """
        rounds = self._challenge_rounds.get(challenge_id, [])
        return len(rounds) + 1

    def _is_critical_challenge(self, challenge_id: str) -> bool:
        """Check if a challenge is critical risk.

        Args:
            challenge_id: Challenge ID

        Returns:
            True if critical
        """
        challenge = self._get_challenge_for_id(challenge_id)
        return challenge.risk_level == RiskLevel.CRITICAL

    def to_dict(self) -> dict:
        """Serialize current state to dictionary.

        Returns:
            Dictionary representation
        """
        return {
            "current_state": self._current_state.to_dict() if self._current_state else None,
            "challenge_rounds": {
                cid: [r.to_dict() for r in rounds]
                for cid, rounds in self._challenge_rounds.items()
            },
        }


class MultiRoundManagerFactory:
    """Factory for creating MultiRoundManager instances."""

    @staticmethod
    def create_default(
        llm_client: BaseLLMClient,
        max_rounds: int = 3,
    ) -> MultiRoundManager:
        """Create manager with default settings.

        Args:
            llm_client: LLM client
            max_rounds: Max rounds (default 3)

        Returns:
            MultiRoundManager instance
        """
        return MultiRoundManager(
            llm_client=llm_client,
            max_rounds=max_rounds,
            enable_depth_control=True,
            enable_rounds_enforcement=True,
        )

    @staticmethod
    def create_strict(
        llm_client: BaseLLMClient,
    ) -> MultiRoundManager:
        """Create manager with strict enforcement.

        Args:
            llm_client: LLM client

        Returns:
            MultiRoundManager instance
        """
        depth_config = DepthConfig(
            strategy=DepthStrategy.FIXED,
            default_max_depth=2,
        )

        rounds_config = RoundLimitConfig(
            soft_limit=2,
            hard_limit=3,
            per_challenge_soft_limit=2,
            per_challenge_hard_limit=3,
        )

        return MultiRoundManager(
            llm_client=llm_client,
            max_rounds=3,
            enable_depth_control=True,
            enable_rounds_enforcement=True,
            depth_config=depth_config,
            rounds_config=rounds_config,
        )

    @staticmethod
    def create_lenient(
        llm_client: BaseLLMClient,
    ) -> MultiRoundManager:
        """Create manager with lenient settings for critical challenges.

        Args:
            llm_client: LLM client

        Returns:
            MultiRoundManager instance
        """
        depth_config = DepthConfig(
            strategy=DepthStrategy.RISK_ADAPTIVE,
            default_max_depth=3,
        )

        rounds_config = RoundLimitConfig(
            soft_limit=3,
            hard_limit=5,
            per_challenge_soft_limit=3,
            per_challenge_hard_limit=5,
            allow_critical_extension=True,
            critical_extension_max=3,
        )

        return MultiRoundManager(
            llm_client=llm_client,
            max_rounds=3,
            enable_depth_control=True,
            enable_rounds_enforcement=True,
            depth_config=depth_config,
            rounds_config=rounds_config,
        )
