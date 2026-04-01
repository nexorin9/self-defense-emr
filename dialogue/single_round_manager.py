"""Single round dialogue manager for challenge-defense dialogue."""

import uuid
from datetime import datetime
from typing import Optional

from llm.base_client import BaseLLMClient, LLMResponse
from models.challenge import ChallengePoint, RiskLevel
from generators.defense_argument import DefenseNarrative
from dialogue.dialogue_round import (
    DialogueRound,
    DialogueRole,
    DialogueMessage,
    RoundStatus,
)
from dialogue.response_evaluator import (
    ResponseEvaluator,
    EvaluationResult,
    PersuasivenessLevel,
)
from prompts.rebuttal_prompt import (
    REBUTTAL_SYSTEM_PROMPT,
    build_rebuttal_prompt,
    build_final_verdict_prompt,
    extract_rebuttal_from_response,
)


class SingleRoundManager:
    """Manages single round of challenge-defense dialogue."""

    def __init__(
        self,
        llm_client: BaseLLMClient,
        evaluator: Optional[ResponseEvaluator] = None,
        enable_rebuttal: bool = True,
    ):
        """Initialize single round manager.

        Args:
            llm_client: LLM client for generating responses
            evaluator: Optional response evaluator (creates one if not provided)
            enable_rebuttal: Whether to enable rebuttal generation
        """
        self.llm_client = llm_client
        self.evaluator = evaluator or ResponseEvaluator(llm_client)
        self.enable_rebuttal = enable_rebuttal

    def start_round(
        self,
        challenge: ChallengePoint,
        round_number: int = 1,
    ) -> DialogueRound:
        """Start a new dialogue round for a challenge.

        Args:
            challenge: The challenge to address
            round_number: Current round number

        Returns:
            DialogueRound object
        """
        # Create dialogue round
        legal_basis = None
        if challenge.legal_references:
            legal_basis = ", ".join([
                f"{ref.law_name}{ref.article}"
                for ref in challenge.legal_references
            ])

        dialogue_round = DialogueRound(
            round_id=str(uuid.uuid4())[:8],
            round_number=round_number,
            challenge_id=challenge.challenge_id,
            challenge_title=challenge.title,
            challenge_content=challenge.content,
            challenge_type=challenge.challenge_type.value,
            risk_level=challenge.risk_level.value,
            legal_basis=legal_basis,
        )

        # Add initial challenge as inspector message
        dialogue_round.add_message(
            role=DialogueRole.INSPECTOR,
            content=challenge.content,
            metadata={
                "challenge_type": challenge.challenge_type.value,
                "risk_level": challenge.risk_level.value,
                "legal_basis": legal_basis,
            },
        )

        return dialogue_round

    def process_defense(
        self,
        dialogue_round: DialogueRound,
        defense_narrative: DefenseNarrative,
    ) -> tuple[DialogueRound, EvaluationResult]:
        """Process defense response in a dialogue round.

        Args:
            dialogue_round: The current dialogue round
            defense_narrative: The defense narrative to process

        Returns:
            Tuple of (updated dialogue round, evaluation result)
        """
        # Extract defense content from narrative
        defense_content = self._extract_defense_content(defense_narrative)

        # Add defender message
        dialogue_round.add_message(
            role=DialogueRole.DEFENDER,
            content=defense_content,
            metadata={
                "narrative_id": defense_narrative.narrative_id,
                "strength_score": defense_narrative.overall_strength_score,
            },
        )

        # Create a temporary challenge object for evaluation
        challenge_obj = self._create_challenge_object(dialogue_round)

        # Evaluate the defense response
        evaluation = self.evaluator.evaluate(
            challenge=challenge_obj,
            defense_response=defense_content,
        )

        # Update round with scores
        dialogue_round.defense_strength_score = evaluation.defense_score.overall_score
        dialogue_round.challenge_strength_score = evaluation.challenge_strength

        return dialogue_round, evaluation

    def generate_rebuttal(
        self,
        dialogue_round: DialogueRound,
        defense_response: str,
    ) -> tuple[str, PersuasivenessLevel]:
        """Generate rebuttal based on defense response.

        Args:
            dialogue_round: The current dialogue round
            defense_response: The defense response

        Returns:
            Tuple of (rebuttal content, persuasiveness level)
        """
        if not self.enable_rebuttal:
            return "", PersuasivenessLevel.MODERATE

        try:
            prompt = build_rebuttal_prompt(
                original_challenge=dialogue_round.challenge_content,
                defense_response=defense_response,
                challenge_type=dialogue_round.challenge_type,
                risk_level=dialogue_round.risk_level,
                legal_basis=dialogue_round.legal_basis,
            )

            response = self.llm_client.generate(
                prompt=prompt,
                system_prompt=REBUTTAL_SYSTEM_PROMPT,
            )

            if response.is_error:
                return "", PersuasivenessLevel.MODERATE

            rebuttal_content = response.content

            # Add rebuttal as inspector message
            dialogue_round.add_message(
                role=DialogueRole.INSPECTOR,
                content=rebuttal_content,
                metadata={"type": "rebuttal"},
            )

            # Calculate rebuttal score
            rebuttal_score = self.evaluator._calculate_base_score(
                content=rebuttal_content,
                challenge=self._create_challenge_object(dialogue_round),
            )
            dialogue_round.rebuttal_strength_score = rebuttal_score.overall_score

            return rebuttal_content, rebuttal_score.level

        except Exception:
            return "", PersuasivenessLevel.MODERATE

    def conclude_round(
        self,
        dialogue_round: DialogueRound,
        evaluation: EvaluationResult,
        final_rebuttal: Optional[str] = None,
    ) -> DialogueRound:
        """Conclude a dialogue round with final evaluation.

        Args:
            dialogue_round: The dialogue round to conclude
            evaluation: The evaluation result
            final_rebuttal: Optional final rebuttal content

        Returns:
            Concluded dialogue round
        """
        # Add final rebuttal if provided
        if final_rebuttal:
            dialogue_round.add_message(
                role=DialogueRole.INSPECTOR,
                content=final_rebuttal,
                metadata={"type": "final_rebuttal"},
            )

        # Determine resolution
        if evaluation.verdict == "resolved":
            is_resolved = True
            resolution_notes = "质疑已得到充分回应"
        elif evaluation.verdict == "partial":
            is_resolved = False
            resolution_notes = f"质疑部分解决：{evaluation.verdict_reason}"
        else:
            is_resolved = False
            resolution_notes = f"质疑未解决：{evaluation.verdict_reason}"

        # Complete the round
        dialogue_round.complete_round(
            is_resolved=is_resolved,
            resolution_notes=resolution_notes,
        )

        return dialogue_round

    def _extract_defense_content(self, narrative: DefenseNarrative) -> str:
        """Extract readable content from defense narrative.

        Args:
            narrative: Defense narrative

        Returns:
            Formatted defense content string
        """
        if not narrative.summary:
            # Build from arguments
            parts = []
            for arg in narrative.arguments:
                parts.append(f"### {arg.argument_type.value} 辩护\n{arg.content}\n")
            return "\n".join(parts) if parts else "（无辩护内容）"

        return narrative.summary

    def _create_challenge_object(self, dialogue_round: DialogueRound) -> ChallengePoint:
        """Create ChallengePoint from dialogue round data.

        Args:
            dialogue_round: Dialogue round

        Returns:
            ChallengePoint object
        """
        from models.challenge import ChallengePoint, ChallengeType, RiskLevel

        # Map challenge type string to enum
        type_str = dialogue_round.challenge_type.lower()
        type_mapping = {
            "timeliness": ChallengeType.TIMELINESS,
            "completeness": ChallengeType.COMPLETENESS,
            "consistency": ChallengeType.CONSISTENCY,
            "reasonableness": ChallengeType.REASONABLENESS,
            "compliance": ChallengeType.COMPLIANCE,
            "signature": ChallengeType.SIGNATURE,
            "drg": ChallengeType.DRG,
            "consent": ChallengeType.CONSENT,
            "critical_value": ChallengeType.CRITICAL_VALUE,
            "transfusion": ChallengeType.TRANSFUSION,
            "formatted": ChallengeType.FORMATTED,
        }
        challenge_type = type_mapping.get(type_str, ChallengeType.OTHER)

        # Map risk level string to enum
        risk_str = dialogue_round.risk_level.lower()
        risk_mapping = {
            "critical": RiskLevel.CRITICAL,
            "high": RiskLevel.HIGH,
            "medium": RiskLevel.MEDIUM,
            "low": RiskLevel.LOW,
        }
        risk_level = risk_mapping.get(risk_str, RiskLevel.MEDIUM)

        return ChallengePoint(
            challenge_id=dialogue_round.challenge_id,
            challenge_type=challenge_type,
            title=dialogue_round.challenge_title,
            content=dialogue_round.challenge_content,
            risk_level=risk_level,
        )

    def to_dict(self, dialogue_round: DialogueRound) -> dict:
        """Serialize dialogue round to dictionary.

        Args:
            dialogue_round: Dialogue round to serialize

        Returns:
            Dictionary representation
        """
        return dialogue_round.to_dict()

    def from_dict(self, data: dict) -> DialogueRound:
        """Deserialize dialogue round from dictionary.

        Args:
            data: Dictionary data

        Returns:
            DialogueRound object
        """
        return DialogueRound.from_dict(data)