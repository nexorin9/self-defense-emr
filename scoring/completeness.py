"""Completeness scoring dimension.

Evaluates how complete a defense argument is by checking:
- Content length and depth
- Presence of legal basis references
- Evidence citations
- Clinical rationale
- Special circumstances explanation
- Improvement plans
"""

from dataclasses import dataclass
from typing import Optional
from enum import Enum

from generators.defense_argument import DefenseArgument, ArgumentType


class ScoreDimension(Enum):
    """Sub-dimensions of completeness."""
    CONTENT_LENGTH = "content_length"
    LEGAL_BASIS = "legal_basis"
    EVIDENCE = "evidence"
    CLINICAL_RATIONALE = "clinical_rationale"
    SPECIAL_CIRCUMSTANCES = "special_circumstances"
    IMPROVEMENT_PLAN = "improvement_plan"


@dataclass
class CompletenessScore:
    """Completeness score breakdown."""
    dimension_scores: dict[str, float]
    total_score: float
    missing_elements: list[str]
    suggestions: list[str]

    def to_dict(self) -> dict:
        return {
            "dimension_scores": self.dimension_scores,
            "total_score": self.total_score,
            "missing_elements": self.missing_elements,
            "suggestions": self.suggestions,
        }


class CompletenessScorer:
    """Scores completeness of defense arguments."""

    # Weights for each sub-dimension
    WEIGHTS = {
        ScoreDimension.CONTENT_LENGTH: 0.15,
        ScoreDimension.LEGAL_BASIS: 0.25,
        ScoreDimension.EVIDENCE: 0.25,
        ScoreDimension.CLINICAL_RATIONALE: 0.15,
        ScoreDimension.SPECIAL_CIRCUMSTANCES: 0.10,
        ScoreDimension.IMPROVEMENT_PLAN: 0.10,
    }

    # Thresholds for content length scoring
    CONTENT_MIN_LENGTH = 50
    CONTENT_GOOD_LENGTH = 200
    CONTENT_EXCELLENT_LENGTH = 500

    def score(self, argument: DefenseArgument) -> CompletenessScore:
        """Score completeness of a defense argument.

        Args:
            argument: Defense argument to score

        Returns:
            CompletenessScore with detailed breakdown
        """
        dimension_scores = {}
        missing_elements = []
        suggestions = []

        # 1. Content length score
        content_len = len(argument.content) if argument.content else 0
        if content_len < self.CONTENT_MIN_LENGTH:
            content_score = content_len / self.CONTENT_MIN_LENGTH * 0.5
            missing_elements.append("内容过短")
            suggestions.append("建议补充更详细的辩护说明，至少50字以上")
        elif content_len < self.CONTENT_GOOD_LENGTH:
            content_score = 0.5 + (content_len - self.CONTENT_MIN_LENGTH) / (self.CONTENT_GOOD_LENGTH - self.CONTENT_MIN_LENGTH) * 0.3
        elif content_len < self.CONTENT_EXCELLENT_LENGTH:
            content_score = 0.8 + (content_len - self.CONTENT_GOOD_LENGTH) / (self.CONTENT_EXCELLENT_LENGTH - self.CONTENT_GOOD_LENGTH) * 0.2
        else:
            content_score = 1.0
        dimension_scores[ScoreDimension.CONTENT_LENGTH.value] = min(content_score, 1.0)

        # 2. Legal basis score
        if argument.legal_basis:
            lb_score = min(len(argument.legal_basis) * 0.25, 0.7)
            for lb in argument.legal_basis:
                if lb.article:
                    lb_score += 0.1
            if lb_score < 0.5 and argument.argument_type == ArgumentType.LEGAL_BASIS:
                missing_elements.append("法律依据引用不完整")
                suggestions.append("建议补充具体的法规条款和依据")
        else:
            lb_score = 0.0
            if argument.argument_type == ArgumentType.LEGAL_BASIS:
                missing_elements.append("缺少法律依据")
                suggestions.append("建议补充相关法律法规作为辩护依据")
        dimension_scores[ScoreDimension.LEGAL_BASIS.value] = min(lb_score, 1.0)

        # 3. Evidence score
        if argument.evidences:
            ev_score = min(len(argument.evidences) * 0.2, 0.8)
            for ev in argument.evidences:
                if ev.source:
                    ev_score += 0.1
            if ev_score < 0.4:
                suggestions.append("证据引用不够充分，建议增加具体证据来源")
        else:
            ev_score = 0.0
            missing_elements.append("缺少证据支持")
            suggestions.append("建议补充病历记录、检查结果等客观证据")
        dimension_scores[ScoreDimension.EVIDENCE.value] = min(ev_score, 1.0)

        # 4. Clinical rationale score
        if argument.clinical_rationale:
            cr_score = min(len(argument.clinical_rationale) / 100, 1.0)
        else:
            cr_score = 0.0
            if argument.argument_type == ArgumentType.CLINICAL_JUSTIFICATION:
                missing_elements.append("缺少临床理由说明")
                suggestions.append("建议补充临床决策的理由和依据")
        dimension_scores[ScoreDimension.CLINICAL_RATIONALE.value] = min(cr_score, 1.0)

        # 5. Special circumstances score
        if argument.special_circumstances:
            sc_score = min(len(argument.special_circumstances) / 80, 1.0)
        else:
            sc_score = 0.5  # Neutral score if not applicable
        dimension_scores[ScoreDimension.SPECIAL_CIRCUMSTANCES.value] = min(sc_score, 1.0)

        # 6. Improvement plan score
        if argument.improvement_plan:
            ip_score = min(len(argument.improvement_plan) / 60, 1.0)
        else:
            ip_score = 0.5  # Neutral if not critical
            # Only suggest if this is a weak defense
            if dimension_scores[ScoreDimension.CONTENT_LENGTH.value] < 0.6:
                suggestions.append("建议补充改进措施或整改计划")
        dimension_scores[ScoreDimension.IMPROVEMENT_PLAN.value] = min(ip_score, 1.0)

        # Calculate weighted total
        total = sum(
            dimension_scores.get(dim.value, 0.0) * self.WEIGHTS[dim]
            for dim in ScoreDimension
        )

        return CompletenessScore(
            dimension_scores=dimension_scores,
            total_score=round(total, 3),
            missing_elements=missing_elements,
            suggestions=suggestions,
        )

    def score_narrative_completeness(
        self,
        arguments: list[DefenseArgument],
        total_rules: int,
    ) -> CompletenessScore:
        """Score completeness of an entire defense narrative.

        Args:
            arguments: List of defense arguments
            total_rules: Total number of compliance rules that should be addressed

        Returns:
            CompletenessScore for the narrative
        """
        missing_elements = []
        suggestions = []

        if not arguments:
            missing_elements.append("没有任何辩护论点")
            suggestions.append("请生成针对合规要求的辩护内容")
            return CompletenessScore(
                dimension_scores={},
                total_score=0.0,
                missing_elements=missing_elements,
                suggestions=suggestions,
            )

        # Score each argument
        arg_scores = [self.score(arg) for arg in arguments]

        # Calculate average completeness
        avg_scores = {}
        for dim in ScoreDimension:
            scores_for_dim = [s.dimension_scores.get(dim.value, 0.0) for s in arg_scores]
            avg_scores[dim.value] = sum(scores_for_dim) / len(scores_for_dim) if scores_for_dim else 0.0

        # Coverage scoring
        rules_addressed = len(set(arg.rule_id for arg in arguments if arg.rule_id != "COMPREHENSIVE"))
        coverage_ratio = rules_addressed / max(total_rules, 1)

        # Add coverage to dimension scores
        coverage_dim_score = min(coverage_ratio, 1.0)
        avg_scores["coverage"] = coverage_dim_score

        if coverage_ratio < 0.8:
            missing_elements.append(f"仅覆盖 {rules_addressed}/{total_rules} 项合规规则")
            suggestions.append("建议针对更多合规规则生成辩护内容")

        # Diversity of argument types
        arg_types = set(arg.argument_type for arg in arguments)
        if len(arg_types) < 3 and len(arguments) >= 3:
            suggestions.append("建议使用多种类型的辩护论据（法律依据、临床理由、程序合规等）")

        # Aggregate missing elements and suggestions
        for s in arg_scores:
            missing_elements.extend(s.missing_elements[:2])  # Limit per argument
            suggestions.extend(s.suggestions[:2])

        total = sum(avg_scores.get(dim.value, 0.0) * self.WEIGHTS[dim] for dim in ScoreDimension)
        # Add coverage weight
        total = total * 0.7 + coverage_dim_score * 0.3

        return CompletenessScore(
            dimension_scores=avg_scores,
            total_score=round(min(total, 1.0), 3),
            missing_elements=list(set(missing_elements))[:5],  # Dedupe and limit
            suggestions=list(set(suggestions))[:5],
        )