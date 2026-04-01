"""Dialogue state machine for managing multi-round dialogue."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


class DialoguePhase(Enum):
    """Phase of the multi-round dialogue."""
    INITIAL = "initial"              # Initial state
    CHALLENGE_INTRODUCED = "challenge_introduced"  # Challenge presented
    DEFENSE_PROVIDED = "defense_provided"          # Defense provided
    EVALUATION_COMPLETE = "evaluation_complete"     # Evaluation done
    FOLLOW_UP_1 = "follow_up_1"     # First follow-up
    FOLLOW_UP_2 = "follow_up_2"     # Second follow-up
    FINAL_REBUTTAL = "final_rebuttal"  # Final rebuttal
    CONCLUDED = "concluded"          # Dialogue concluded


class DialogueTurn(Enum):
    """Whose turn in the dialogue."""
    INSPECTOR = "inspector"          # Inspector/Challenger
    DEFENDER = "defender"            # Defender/Respondent
    SYSTEM = "system"               # System evaluation


@dataclass
class DialogueState:
    """State machine for multi-round dialogue.

    Manages:
    - Current phase
    - Current turn
    - Round tracking
    - Depth tracking
    - History
    """
    dialogue_id: str

    # Current state
    current_phase: DialoguePhase = DialoguePhase.INITIAL
    current_turn: DialogueTurn = DialogueTurn.INSPECTOR

    # Round tracking
    current_round: int = 0            # 1-indexed
    max_rounds: int = 3
    challenges_being_discussed: list[str] = field(default_factory=list)  # Challenge IDs

    # Depth tracking (follow-up questions per challenge)
    follow_up_depth: dict[str, int] = field(default_factory=dict)  # challenge_id -> depth

    # Timestamps
    started_at: Optional[datetime] = None
    last_updated_at: Optional[datetime] = None

    # Phase history
    phase_history: list[str] = field(default_factory=list)

    # Metadata
    metadata: dict = field(default_factory=dict)

    def __post_init__(self):
        """Initialize timestamps if not set."""
        if self.started_at is None:
            self.started_at = datetime.now()
        if self.last_updated_at is None:
            self.last_updated_at = datetime.now()

    def transition_to(self, new_phase: DialoguePhase, new_turn: DialogueTurn) -> None:
        """Transition to a new state.

        Args:
            new_phase: New dialogue phase
            new_turn: New turn holder
        """
        old_phase = self.current_phase
        self.current_phase = new_phase
        self.current_turn = new_turn
        self.last_updated_at = datetime.now()

        # Record phase transition
        self.phase_history.append(f"{old_phase.value} -> {new_phase.value}")

    def advance_round(self) -> None:
        """Advance to the next round."""
        if self.current_round < self.max_rounds:
            self.current_round += 1

    def increment_follow_up_depth(self, challenge_id: str) -> int:
        """Increment follow-up depth for a challenge.

        Args:
            challenge_id: The challenge being followed up

        Returns:
            New depth value
        """
        current_depth = self.follow_up_depth.get(challenge_id, 0)
        new_depth = current_depth + 1
        self.follow_up_depth[challenge_id] = new_depth
        return new_depth

    def get_follow_up_depth(self, challenge_id: str) -> int:
        """Get current follow-up depth for a challenge.

        Args:
            challenge_id: The challenge ID

        Returns:
            Current depth (0 if never followed up)
        """
        return self.follow_up_depth.get(challenge_id, 0)

    def can_follow_up(self, challenge_id: str, max_depth: int = 3) -> bool:
        """Check if further follow-up is allowed.

        Args:
            challenge_id: The challenge ID
            max_depth: Maximum allowed depth (default 3)

        Returns:
            True if follow-up is allowed
        """
        return self.get_follow_up_depth(challenge_id) < max_depth

    def is_within_max_rounds(self) -> bool:
        """Check if within maximum rounds.

        Returns:
            True if current round < max rounds
        """
        return self.current_round < self.max_rounds

    def is_concluded(self) -> bool:
        """Check if dialogue is concluded.

        Returns:
            True if in concluded phase
        """
        return self.current_phase == DialoguePhase.CONCLUDED

    def get_summary(self) -> dict:
        """Get state summary.

        Returns:
            Dictionary with state summary
        """
        return {
            "dialogue_id": self.dialogue_id,
            "current_phase": self.current_phase.value,
            "current_turn": self.current_turn.value,
            "current_round": self.current_round,
            "max_rounds": self.max_rounds,
            "challenges_being_discussed": self.challenges_being_discussed,
            "follow_up_depths": self.follow_up_depth,
            "is_concluded": self.is_concluded(),
            "phase_history": self.phase_history,
        }

    def to_dict(self) -> dict:
        """Convert to dictionary.

        Returns:
            Dictionary representation
        """
        return {
            "dialogue_id": self.dialogue_id,
            "current_phase": self.current_phase.value,
            "current_turn": self.current_turn.value,
            "current_round": self.current_round,
            "max_rounds": self.max_rounds,
            "challenges_being_discussed": self.challenges_being_discussed,
            "follow_up_depth": self.follow_up_depth,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "last_updated_at": self.last_updated_at.isoformat() if self.last_updated_at else None,
            "phase_history": self.phase_history,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "DialogueState":
        """Create from dictionary.

        Args:
            data: Dictionary data

        Returns:
            DialogueState instance
        """
        state = cls(
            dialogue_id=data["dialogue_id"],
            current_phase=DialoguePhase(data["current_phase"]),
            current_turn=DialogueTurn(data["current_turn"]),
            current_round=data.get("current_round", 0),
            max_rounds=data.get("max_rounds", 3),
            challenges_being_discussed=data.get("challenges_being_discussed", []),
            follow_up_depth=data.get("follow_up_depth", {}),
            metadata=data.get("metadata", {}),
        )

        if data.get("started_at"):
            state.started_at = datetime.fromisoformat(data["started_at"])
        if data.get("last_updated_at"):
            state.last_updated_at = datetime.fromisoformat(data["last_updated_at"])
        state.phase_history = data.get("phase_history", [])

        return state


class DialogueStateMachine:
    """Factory and manager for DialogueState objects."""

    def __init__(self, max_rounds: int = 3):
        """Initialize state machine.

        Args:
            max_rounds: Maximum number of rounds (default 3)
        """
        self.max_rounds = max_rounds
        self._states: dict[str, DialogueState] = {}

    def create_state(self, dialogue_id: str, challenges: list[str] = None) -> DialogueState:
        """Create a new dialogue state.

        Args:
            dialogue_id: Unique dialogue ID
            challenges: Optional list of challenge IDs being discussed

        Returns:
            New DialogueState object
        """
        state = DialogueState(
            dialogue_id=dialogue_id,
            max_rounds=self.max_rounds,
            challenges_being_discussed=challenges or [],
        )
        self._states[dialogue_id] = state
        return state

    def get_state(self, dialogue_id: str) -> Optional[DialogueState]:
        """Get existing dialogue state.

        Args:
            dialogue_id: Dialogue ID

        Returns:
            DialogueState or None if not found
        """
        return self._states.get(dialogue_id)

    def remove_state(self, dialogue_id: str) -> None:
        """Remove a dialogue state.

        Args:
            dialogue_id: Dialogue ID to remove
        """
        if dialogue_id in self._states:
            del self._states[dialogue_id]

    def list_active_dialogues(self) -> list[str]:
        """List IDs of active (non-concluded) dialogues.

        Returns:
            List of dialogue IDs
        """
        return [
            sid for sid, state in self._states.items()
            if not state.is_concluded()
        ]
