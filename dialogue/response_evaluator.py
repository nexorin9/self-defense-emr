"""Response evaluator for assessing defense vs challenge persuasiveness."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional

from llm.base_client import BaseLLMClient, LLMResponse
from models.challenge import ChallengePoint, RiskLevel
from generators.defense_argument import DefenseNarrative, DefenseArgument
from prompts.rebuttal_prompt import (
    REBUTTAL_SYSTEM_PROMPT,
    build_rebuttal_prompt,
    build_simple_rebuttal_prompt,
    build_final_verdict_prompt,
    extract_rebuttal_from_response,
)


class PersuasivenessLevel(Enum):
    """Level of persuasiveness."""
    VERY_STRONG = "very_strong"     # Highly persuasive
    STRONG = "strong"               # Persuasive
    MODERATE = "moderate"           # Somewhat persuasive
    WEAK = "weak"                  # Not very persuasive
    VERY_WEAK = "very_weak"        # Not persuasive at all


@dataclass
class PersuasivenessScore:
    """Persuasiveness score for a response."""
    overall_score: float           # 0.0-1.0
    level: PersuasivenessLevel
    strength_count: int            # Number of strong points
    weakness_count: int            # Number of weak points
    evidence_score: float           # Evidence quality score (0.0-1.0)
    logic_score: float             # Logical coherence score (0.0-1.0)
    relevance_score: float         # Relevance to challenge score (0.0-1.0)

    def to_dict(self) -> dict:
        """Convert to dictionary representation."""
        return {
            "overall_score": self.overall_score,
            "level": self.level.value,
            "strength_count": self.strength_count,
            "weakness_count": self.weakness_count,
            "evidence_score": self.evidence_score,
            "logic_score": self.logic_score,
            "relevance_score": self.relevance_score,
        }


@dataclass
class EvaluationResult:
    """Result of evaluating a defense response."""
    challenge_id: str
    challenge_content: str
    defense_response: str

    # Scores
    defense_score: PersuasivenessScore
    challenge_strength: float       # Original challenge's strength (0.0-1.0)
    rebuttal_score: PersuasivenessScore

    # Analysis
    strengths: list[str] = field(default_factory=list)
    weaknesses: list[str] = field(default_factory=list)
    rebuttal_content: str = ""

    # Verdict
    verdict: str = ""               # "resolved", "partial", "unresolved"
    verdict_reason: str = ""

    # Metadata
    evaluated_at: datetime = field(default_factory=datetime.now)
    llm_evaluation: Optional[str] = None

    def to_dict(self) -> dict:
        """Convert to dictionary representation."""
        return {
            "challenge_id": self.challenge_id,
            "challenge_content": self.challenge_content,
            "defense_response": self.defense_response,
            "defense_score": self.defense_score.to_dict(),
            "challenge_strength": self.challenge_strength,
            "rebuttal_score": self.rebuttal_score.to_dict(),
            "strengths": self.strengths,
            "weaknesses": self.weaknesses,
            "rebuttal_content": self.rebuttal_content,
            "verdict": self.verdict,
            "verdict_reason": self.verdict_reason,
            "evaluated_at": self.evaluated_at.isoformat(),
            "llm_evaluation": self.llm_evaluation,
        }


class ResponseEvaluator:
    """Evaluates defense responses against challenges."""

    def __init__(
        self,
        llm_client: BaseLLMClient,
        enable_detailed_evaluation: bool = True,
    ):
        """Initialize response evaluator.

        Args:
            llm_client: LLM client for generating evaluations
            enable_detailed_evaluation: Whether to enable detailed LLM-based evaluation
        """
        self.llm_client = llm_client
        self.enable_detailed_evaluation = enable_detailed_evaluation

    def evaluate(
        self,
        challenge: ChallengePoint,
        defense_response: str,
    ) -> EvaluationResult:
        """Evaluate a defense response against a challenge.

        Args:
            challenge: The challenge being addressed
            defense_response: The defense response to evaluate

        Returns:
            EvaluationResult with detailed evaluation
        """
        # Calculate base scores using heuristic methods
        defense_score = self._calculate_base_score(
            content=defense_response,
            challenge=challenge,
        )

        # Calculate challenge strength
        challenge_strength = self._calculate_challenge_strength(challenge)

        # Initialize result
        result = EvaluationResult(
            challenge_id=challenge.challenge_id,
            challenge_content=challenge.content,
            defense_response=defense_response,
            defense_score=defense_score,
            challenge_strength=challenge_strength,
            rebuttal_score=PersuasivenessScore(
                overall_score=0.0,
                level=PersuasivenessLevel.MODERATE,
                strength_count=0,
                weakness_count=0,
                evidence_score=0.0,
                logic_score=0.0,
                relevance_score=0.0,
            ),
        )

        # If detailed evaluation is enabled, use LLM
        if self.enable_detailed_evaluation:
            llm_result = self._generate_llm_evaluation(challenge, defense_response)
            if llm_result:
                result.strengths = llm_result.get("strengths", [])
                result.weaknesses = llm_result.get("weaknesses", [])
                result.rebuttal_content = llm_result.get("rebuttal_content", "")
                result.verdict = llm_result.get("verdict", "")
                result.verdict_reason = llm_result.get("verdict_reason", "")
                result.llm_evaluation = llm_result.get("full_text", "")

                # Update rebuttal score if LLM provided it
                if llm_result.get("rebuttal_content"):
                    rebuttal_score = self._calculate_base_score(
                        content=llm_result["rebuttal_content"],
                        challenge=challenge,
                    )
                    result.rebuttal_score = rebuttal_score

        # If no LLM verdict, determine based on scores
        if not result.verdict:
            result.verdict, result.verdict_reason = self._determine_verdict(
                defense_score=defense_score,
                challenge_strength=challenge_strength,
            )

        return result

    def _calculate_base_score(
        self,
        content: str,
        challenge: ChallengePoint,
    ) -> PersuasivenessScore:
        """Calculate base persuasiveness score using heuristics.

        Args:
            content: Text content to evaluate
            challenge: The challenge being addressed

        Returns:
            PersuasivenessScore
        """
        content_lower = content.lower()

        # Evidence score - check for evidence indicators
        evidence_indicators = [
            "根据", "依据", "证据", "病历记录", "检查结果", "检验报告",
            "医嘱", "处方", "手术记录", "入院记录", "出院记录",
            "《", "条规定", "第", "条",
        ]
        evidence_count = sum(1 for indicator in evidence_indicators if indicator in content)
        evidence_score = min(evidence_count / 5.0, 1.0)

        # Logic score - check for logical connectors
        logic_indicators = [
            "因此", "所以", "故", "由于", "基于", "按照",
            "符合", "满足", "达到", "说明", "表明",
        ]
        logic_count = sum(1 for indicator in logic_indicators if indicator in content_lower)
        logic_score = min(logic_count / 3.0, 1.0)

        # Relevance score - check for challenge-related terms
        relevance_indicators = [
            challenge.challenge_type.value,
            "诊断", "医嘱", "病历", "记录", "规范", "合规",
            "完整", "及时", "准确",
        ]
        relevance_count = sum(1 for indicator in relevance_indicators if indicator in content_lower)
        relevance_score = min(relevance_count / 4.0, 1.0)

        # Calculate strength and weakness counts
        strength_indicators = ["符合", "满足", "达到", "正确", "完整", "规范"]
        weakness_indicators = ["不足", "缺失", "未", "未能", "不够", "存在问题"]

        strength_count = sum(1 for ind in strength_indicators if ind in content_lower)
        weakness_count = sum(1 for ind in weakness_indicators if ind in content_lower)

        # Overall score
        overall = (evidence_score * 0.4 + logic_score * 0.3 + relevance_score * 0.3)
        overall = min(overall * (1 + (strength_count - weakness_count) * 0.05), 1.0)
        overall = max(overall, 0.0)

        # Determine level
        if overall >= 0.8:
            level = PersuasivenessLevel.VERY_STRONG
        elif overall >= 0.6:
            level = PersuasivenessLevel.STRONG
        elif overall >= 0.4:
            level = PersuasivenessLevel.MODERATE
        elif overall >= 0.2:
            level = PersuasivenessLevel.WEAK
        else:
            level = PersuasivenessLevel.VERY_WEAK

        return PersuasivenessScore(
            overall_score=overall,
            level=level,
            strength_count=strength_count,
            weakness_count=weakness_count,
            evidence_score=evidence_score,
            logic_score=logic_score,
            relevance_score=relevance_score,
        )

    def _calculate_challenge_strength(self, challenge: ChallengePoint) -> float:
        """Calculate the inherent strength of a challenge.

        Args:
            challenge: The challenge to evaluate

        Returns:
            Strength score (0.0-1.0)
        """
        # Base score from risk level
        risk_weights = {
            RiskLevel.CRITICAL: 0.95,
            RiskLevel.HIGH: 0.8,
            RiskLevel.MEDIUM: 0.6,
            RiskLevel.LOW: 0.4,
        }
        base_score = risk_weights.get(challenge.risk_level, 0.5)

        # Boost if has legal references
        if challenge.legal_references:
            base_score = min(base_score + 0.05 * len(challenge.legal_references), 1.0)

        # Boost if has evidence requirements
        if challenge.evidence_requirements:
            base_score = min(base_score + 0.03 * len(challenge.evidence_requirements), 1.0)

        return base_score

    def _generate_llm_evaluation(
        self,
        challenge: ChallengePoint,
        defense_response: str,
    ) -> Optional[dict]:
        """Generate detailed evaluation using LLM.

        Args:
            challenge: The challenge being addressed
            defense_response: The defense response

        Returns:
            Dictionary with evaluation results or None if failed
        """
        try:
            # Build legal basis string
            legal_basis = None
            if challenge.legal_references:
                legal_basis = ", ".join([
                    f"{ref.law_name}{ref.article}"
                    for ref in challenge.legal_references
                ])

            prompt = build_rebuttal_prompt(
                original_challenge=challenge.content,
                defense_response=defense_response,
                challenge_type=challenge.challenge_type.value,
                risk_level=challenge.risk_level.value,
                legal_basis=legal_basis,
            )

            response = self.llm_client.generate(
                prompt=prompt,
                system_prompt=REBUTTAL_SYSTEM_PROMPT,
            )

            if response.is_error:
                return None

            return extract_rebuttal_from_response(response.content)

        except Exception:
            return None

    def _determine_verdict(
        self,
        defense_score: PersuasivenessScore,
        challenge_strength: float,
    ) -> tuple[str, str]:
        """Determine verdict based on scores.

        Args:
            defense_score: Defense persuasiveness score
            challenge_strength: Challenge's inherent strength

        Returns:
            Tuple of (verdict, reason)
        """
        # Compare defense score to challenge strength
        score_diff = defense_score.overall_score - challenge_strength

        if score_diff >= 0.2:
            return "resolved", "辩护回复充分回应了质疑，证据链完整，逻辑清晰"
        elif score_diff >= -0.1:
            return "partial", "辩护回复基本回应了质疑，但存在轻微不足"
        else:
            return "unresolved", "辩护回复未能充分回应质疑，需要补充材料或进一步说明"

    def evaluate_batch(
        self,
        challenges: list[ChallengePoint],
        defense_responses: list[str],
    ) -> list[EvaluationResult]:
        """Evaluate multiple defense responses.

        Args:
            challenges: List of challenges
            defense_responses: Corresponding defense responses

        Returns:
            List of evaluation results
        """
        if len(challenges) != len(defense_responses):
            raise ValueError("Number of challenges and responses must match")

        results = []
        for challenge, response in zip(challenges, defense_responses):
            result = self.evaluate(challenge, response)
            results.append(result)

        return results