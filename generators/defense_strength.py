"""Defense strength scoring module for evaluating defense quality."""

from dataclasses import dataclass
from typing import Optional

from generators.defense_argument import DefenseArgument, DefenseNarrative, ArgumentType


@dataclass
class StrengthFactors:
    """Factors contributing to defense strength."""
    completeness_score: float = 0.0      # How complete the defense is
    consistency_score: float = 0.0       # Internal consistency
    evidence_score: float = 0.0          # Evidence quality
    legal_basis_score: float = 0.0      # Legal basis clarity
    confidence_score: float = 0.0       # Tone confidence


def score_argument_strength(argument: DefenseArgument) -> float:
    """Calculate strength score for a single defense argument.

    Args:
        argument: The defense argument to score

    Returns:
        Strength score between 0.0 and 1.0
    """
    factors = StrengthFactors()

    # Completeness: has all key elements
    completeness = 0.0
    if argument.content and len(argument.content) > 50:
        completeness += 0.3
    if argument.legal_basis:
        completeness += 0.3
    if argument.evidences:
        completeness += 0.2
    if argument.clinical_rationale:
        completeness += 0.2
    factors.completeness_score = min(completeness, 1.0)

    # Consistency: tone and content match
    consistency = 0.5  # Base score
    content_lower = argument.content.lower()
    # Check for hedging language that might reduce consistency
    hedging_words = ["可能", "也许", "大致", "应该", "似乎"]
    certainty_words = ["明确", "确定", "确实", "完全", "充分"]
    hedging_count = sum(1 for w in hedging_words if w in content_lower)
    certainty_count = sum(1 for w in certainty_words if w in content_lower)
    consistency += (certainty_count - hedging_count) * 0.1
    factors.consistency_score = max(0.0, min(consistency, 1.0))

    # Evidence quality
    evidence_score = 0.0
    if argument.evidences:
        evidence_score = min(len(argument.evidences) * 0.2, 0.8)
        # Bonus for specific evidence types
        for ev in argument.evidences:
            if ev.source:  # Has specific source citation
                evidence_score += 0.1
    factors.evidence_score = min(evidence_score, 1.0)

    # Legal basis clarity
    legal_score = 0.0
    if argument.legal_basis:
        legal_score = min(len(argument.legal_basis) * 0.25, 0.7)
        for lb in argument.legal_basis:
            if lb.article:  # Has specific article citation
                legal_score += 0.1
    factors.legal_basis_score = min(legal_score, 1.0)

    # Confidence: argument type affects confidence
    type_confidence = {
        ArgumentType.LEGAL_BASIS: 0.8,
        ArgumentType.PROCEDURAL_COMPLIANCE: 0.75,
        ArgumentType.EVIDENCE_SUPPORT: 0.7,
        ArgumentType.CLINICAL_JUSTIFICATION: 0.65,
        ArgumentType.SPECIAL_CIRCUMSTANCES: 0.5,
        ArgumentType.IMPROVEMENT_PLAN: 0.6,
    }
    factors.confidence_score = type_confidence.get(argument.argument_type, 0.5)

    # Calculate weighted overall score
    weights = {
        "completeness": 0.25,
        "consistency": 0.20,
        "evidence": 0.25,
        "legal_basis": 0.20,
        "confidence": 0.10,
    }

    overall = (
        factors.completeness_score * weights["completeness"] +
        factors.consistency_score * weights["consistency"] +
        factors.evidence_score * weights["evidence"] +
        factors.legal_basis_score * weights["legal_basis"] +
        factors.confidence_score * weights["confidence"]
    )

    return round(overall, 3)


def score_narrative_strength(narrative: DefenseNarrative) -> float:
    """Calculate overall strength score for a defense narrative.

    Args:
        narrative: The defense narrative to score

    Returns:
        Overall strength score between 0.0 and 1.0
    """
    if not narrative.arguments:
        return 0.0

    # Calculate individual argument scores
    argument_scores = []
    for arg in narrative.arguments:
        arg.strength_score = score_argument_strength(arg)
        argument_scores.append(arg.strength_score)

    # Base score from average argument strength
    avg_strength = sum(argument_scores) / len(argument_scores)

    # Coverage bonus: more rules addressed = higher score
    coverage = narrative.compliance_coverage
    coverage_bonus = coverage * 0.1

    # Diversity bonus: multiple argument types = slight bonus
    unique_types = len(set(arg.argument_type for arg in narrative.arguments))
    diversity_bonus = min(unique_types * 0.02, 0.1)

    # Gap penalty: unaddressed gaps reduce score
    gap_penalty = len(narrative.unaddressed_gaps) * 0.05

    final_score = avg_strength + coverage_bonus + diversity_bonus - gap_penalty
    narrative.overall_strength_score = max(0.0, min(final_score, 1.0))

    return narrative.overall_strength_score


def interpret_strength_score(score: float) -> tuple[str, str]:
    """Interpret a strength score into human-readable format.

    Args:
        score: Strength score between 0.0 and 1.0

    Returns:
        Tuple of (level, description)
    """
    if score >= 0.8:
        return "强", "辩护依据充分，说服力强"
    elif score >= 0.6:
        return "中等", "辩护依据基本合理，有一定说服力"
    elif score >= 0.4:
        return "弱", "辩护依据不够充分，说服力不足"
    else:
        return "很弱", "辩护依据严重不足，难以自证合规"


def get_strength_color(score: float) -> str:
    """Get color code for strength score visualization.

    Args:
        score: Strength score between 0.0 and 1.0

    Returns:
        Color hex code
    """
    if score >= 0.8:
        return "#28a745"  # Green
    elif score >= 0.6:
        return "#17a2b8"  # Blue
    elif score >= 0.4:
        return "#ffc107"  # Yellow
    else:
        return "#dc3545"  # Red


@dataclass
class StrengthReport:
    """Detailed strength assessment report."""
    overall_score: float
    level: str
    level_description: str
    factor_scores: dict[str, float]
    recommendations: list[str]

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "overall_score": self.overall_score,
            "level": self.level,
            "level_description": self.level_description,
            "factor_scores": self.factor_scores,
            "recommendations": self.recommendations,
        }


def generate_strength_report(narrative: DefenseNarrative) -> StrengthReport:
    """Generate a detailed strength assessment report.

    Args:
        narrative: The defense narrative to assess

    Returns:
        Detailed strength report
    """
    score = score_narrative_strength(narrative)
    level, level_desc = interpret_strength_score(score)

    # Calculate factor scores
    if narrative.arguments:
        avg_completeness = sum(
            score_argument_strength(arg) * 0.25 for arg in narrative.arguments
        ) / len(narrative.arguments) if narrative.arguments else 0
    else:
        avg_completeness = 0

    factor_scores = {
        "综合强度": score,
        "合规覆盖率": narrative.compliance_coverage,
        "论点数量": len(narrative.arguments),
    }

    recommendations = []

    if score < 0.6:
        recommendations.append("建议补充更多法律依据和临床证据")
    if narrative.compliance_coverage < 0.8:
        recommendations.append(f"仍有 {len(narrative.unaddressed_gaps)} 项合规要求未充分回应")
    if len(narrative.arguments) < 3:
        recommendations.append("建议针对更多合规规则进行辩护")

    return StrengthReport(
        overall_score=score,
        level=level,
        level_description=level_desc,
        factor_scores=factor_scores,
        recommendations=recommendations,
    )
