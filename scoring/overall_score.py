"""Overall score calculation module.

Combines all scoring dimensions into a final overall score
with weighted calculation and interpretation.
"""

from dataclasses import dataclass, field
from typing import Optional
from datetime import datetime

from generators.defense_argument import DefenseNarrative
from scoring.completeness import CompletenessScorer, CompletenessScore
from scoring.consistency import ConsistencyScorer, ConsistencyScore
from scoring.explainability import ExplainabilityScorer, ExplainabilityScore


@dataclass
class OverallScore:
    """Complete overall scoring result."""
    # Individual dimension scores
    completeness: CompletenessScore
    consistency: ConsistencyScore
    explainability: ExplainabilityScore

    # Weighted overall score
    overall: float

    # Level interpretation
    level: str
    level_description: str

    # Contribution breakdown
    weighted_contributions: dict[str, float]

    # Final recommendations
    recommendations: list[str]
    priority_fixes: list[str]

    # Metadata
    scored_at: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> dict:
        return {
            "completeness": self.completeness.to_dict(),
            "consistency": self.consistency.to_dict(),
            "explainability": self.explainability.to_dict(),
            "overall": self.overall,
            "level": self.level,
            "level_description": self.level_description,
            "weighted_contributions": self.weighted_contributions,
            "recommendations": self.recommendations,
            "priority_fixes": self.priority_fixes,
            "scored_at": self.scored_at.isoformat(),
        }


class OverallScorer:
    """Calculates overall defense score from all dimensions."""

    # Dimension weights for overall calculation
    DIMENSION_WEIGHTS = {
        "completeness": 0.40,
        "consistency": 0.30,
        "explainability": 0.30,
    }

    # Level thresholds
    LEVEL_THRESHOLDS = [
        (0.85, "强", "辩护依据充分，说服力强"),
        (0.70, "较强", "辩护依据较充分，有一定说服力"),
        (0.55, "中等", "辩护依据基本合理，但存在改进空间"),
        (0.40, "较弱", "辩护依据不够充分，说服力不足"),
        (0.00, "很弱", "辩护依据严重不足，难以自证合规"),
    ]

    def __init__(self):
        self.completeness_scorer = CompletenessScorer()
        self.consistency_scorer = ConsistencyScorer()
        self.explainability_scorer = ExplainabilityScorer()

    def score(
        self,
        narrative: DefenseNarrative,
    ) -> OverallScore:
        """Calculate overall score for a defense narrative.

        Args:
            narrative: Defense narrative to score

        Returns:
            OverallScore with complete breakdown
        """
        # Score each dimension
        completeness = self.completeness_scorer.score_narrative_completeness(
            arguments=narrative.arguments,
            total_rules=narrative.total_rules_reviewed,
        )

        consistency = self.consistency_scorer.score_narrative_consistency(
            arguments=narrative.arguments,
        )

        explainability = self.explainability_scorer.score_narrative_explainability(
            arguments=narrative.arguments,
        )

        # Calculate weighted overall
        overall = (
            completeness.total_score * self.DIMENSION_WEIGHTS["completeness"] +
            consistency.total_score * self.DIMENSION_WEIGHTS["consistency"] +
            explainability.total_score * self.DIMENSION_WEIGHTS["explainability"]
        )

        # Determine level
        level, level_desc = self._interpret_score(overall)

        # Calculate weighted contributions
        weighted_contributions = {
            "completeness": completeness.total_score * self.DIMENSION_WEIGHTS["completeness"],
            "consistency": consistency.total_score * self.DIMENSION_WEIGHTS["consistency"],
            "explainability": explainability.total_score * self.DIMENSION_WEIGHTS["explainability"],
        }

        # Generate recommendations
        recommendations = self._generate_recommendations(
            completeness=completeness,
            consistency=consistency,
            explainability=explainability,
            overall=overall,
        )

        # Priority fixes
        priority_fixes = self._get_priority_fixes(
            completeness=completeness,
            consistency=consistency,
            explainability=explainability,
        )

        return OverallScore(
            completeness=completeness,
            consistency=consistency,
            explainability=explainability,
            overall=round(overall, 3),
            level=level,
            level_description=level_desc,
            weighted_contributions=weighted_contributions,
            recommendations=recommendations,
            priority_fixes=priority_fixes,
        )

    def score_argument(
        self,
        argument,
    ) -> OverallScore:
        """Calculate overall score for a single argument.

        Args:
            argument: Defense argument to score

        Returns:
            OverallScore for the argument
        """
        completeness = self.completeness_scorer.score(argument)
        consistency = self.consistency_scorer.score(argument)
        explainability = self.explainability_scorer.score(argument)

        overall = (
            completeness.total_score * self.DIMENSION_WEIGHTS["completeness"] +
            consistency.total_score * self.DIMENSION_WEIGHTS["consistency"] +
            explainability.total_score * self.DIMENSION_WEIGHTS["explainability"]
        )

        level, level_desc = self._interpret_score(overall)

        weighted_contributions = {
            "completeness": completeness.total_score * self.DIMENSION_WEIGHTS["completeness"],
            "consistency": consistency.total_score * self.DIMENSION_WEIGHTS["consistency"],
            "explainability": explainability.total_score * self.DIMENSION_WEIGHTS["explainability"],
        }

        recommendations = self._generate_recommendations(
            completeness=completeness,
            consistency=consistency,
            explainability=explainability,
            overall=overall,
        )

        priority_fixes = self._get_priority_fixes(
            completeness=completeness,
            consistency=consistency,
            explainability=explainability,
        )

        return OverallScore(
            completeness=completeness,
            consistency=consistency,
            explainability=explainability,
            overall=round(overall, 3),
            level=level,
            level_description=level_desc,
            weighted_contributions=weighted_contributions,
            recommendations=recommendations,
            priority_fixes=priority_fixes,
        )

    def _interpret_score(self, score: float) -> tuple[str, str]:
        """Interpret score into level and description.

        Args:
            score: Overall score (0.0-1.0)

        Returns:
            Tuple of (level, description)
        """
        for threshold, level, desc in self.LEVEL_THRESHOLDS:
            if score >= threshold:
                return level, desc
        return "很弱", "辩护依据严重不足，难以自证合规"

    def _generate_recommendations(
        self,
        completeness: CompletenessScore,
        consistency: ConsistencyScore,
        explainability: ExplainabilityScore,
        overall: float,
    ) -> list[str]:
        """Generate improvement recommendations.

        Args:
            completeness: Completeness score
            consistency: Consistency score
            explainability: Explainability score
            overall: Overall score

        Returns:
            List of recommendations
        """
        recommendations = []

        # Based on overall score
        if overall < 0.5:
            recommendations.append("建议全面补充辩护内容，包括法律依据、临床证据和完整的时间线")
        elif overall < 0.7:
            recommendations.append("建议针对薄弱环节进行重点改进")

        # Based on completeness
        if completeness.total_score < 0.5:
            recommendations.extend([
                "补充具体的法律依据和法规条款引用",
                "增加临床证据和病历记录支持",
            ])
        elif completeness.total_score < 0.7:
            recommendations.append("建议补充更多支持性证据")

        # Based on consistency
        if consistency.total_score < 0.5:
            recommendations.append("建议梳理辩护内容的逻辑结构，确保前后一致")
        if consistency.inconsistencies:
            recommendations.append("注意修正内容中的逻辑矛盾")

        # Based on explainability
        if explainability.total_score < 0.5:
            recommendations.append("建议使用更清晰的结构化表述，便于审查者理解")
        elif explainability.total_score < 0.7:
            recommendations.append("可补充更多推理过程和解释")

        return list(set(recommendations))  # Dedupe

    def _get_priority_fixes(
        self,
        completeness: CompletenessScore,
        consistency: ConsistencyScore,
        explainability: ExplainabilityScore,
    ) -> list[str]:
        """Get priority fixes (most impactful improvements).

        Args:
            completeness: Completeness score
            consistency: Consistency score
            explainability: Explainability score

        Returns:
            List of priority fixes sorted by impact
        """
        fixes = []

        # Find the weakest dimension
        scores = {
            "完整性": completeness.total_score,
            "一致性": consistency.total_score,
            "可解释性": explainability.total_score,
        }
        weakest = min(scores, key=scores.get)

        if scores[weakest] < 0.5:
            fixes.append(f"优先改进{weakest}维度")

        # Add specific missing elements
        if completeness.missing_elements:
            fixes.append(f"补充缺失内容：{completeness.missing_elements[0]}")

        if consistency.inconsistencies:
            fixes.append(f"修正逻辑矛盾：{consistency.inconsistencies[0]}")

        if explainability.issues:
            fixes.append(f"改进解释清晰度：{explainability.issues[0]}")

        return fixes[:3]  # Limit to top 3