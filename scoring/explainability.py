"""Explainability scoring dimension.

Evaluates how well the defense explains medical decisions:
- Clarity of explanation
- Use of medical terminology appropriately
- Step-by-step reasoning chains
- Patient-centered explanation
- Proportionality of response to challenge
"""

from dataclasses import dataclass
from typing import Optional
import re

from generators.defense_argument import DefenseArgument


@dataclass
class ExplainabilityFactors:
    """Detailed explainability factors."""
    clarity_score: float          # How clear the explanation is
    reasoning_chain_score: float  # Step-by-step reasoning
    terminology_score: float      # Appropriate use of medical terms
    proportionality_score: float  # Response matches challenge severity
    accessibility_score: float    # Understandable to non-experts

    def to_dict(self) -> dict:
        return {
            "clarity_score": self.clarity_score,
            "reasoning_chain_score": self.reasoning_chain_score,
            "terminology_score": self.terminology_score,
            "proportionality_score": self.proportionality_score,
            "accessibility_score": self.accessibility_score,
        }


@dataclass
class ExplainabilityScore:
    """Explainability score breakdown."""
    factors: ExplainabilityFactors
    total_score: float
    issues: list[str]
    recommendations: list[str]

    def to_dict(self) -> dict:
        return {
            "factors": self.factors.to_dict(),
            "total_score": self.total_score,
            "issues": self.issues,
            "recommendations": self.recommendations,
        }


class ExplainabilityScorer:
    """Scores explainability of defense arguments."""

    # Clarity indicators
    CLARITY_POSITIVE = [
        "因为", "所以", "因此", "由于", "具体来说",
        "首先", "其次", "最后", "总之", "综上所述",
        "包括", "包括以下", "表现为", "显示为",
    ]

    CLARITY_NEGATIVE = [
        "乱七八糟", "混乱", "说不清", "不清楚", "不明了",
        "难以理解", "看不懂", "不清楚",
    ]

    # Medical terminology that should be properly used
    MEDICAL_TERMS = [
        "诊断", "治疗", "检查", "检验", "影像", "病历",
        "医嘱", "处方", "手术", "麻醉", "护理",
        "入院", "出院", "转科", "会诊",
        "血压", "血糖", "体温", "心率", "呼吸",
        "药品", "剂量", "用法", "适应症", "禁忌症",
    ]

    # Reasoning chain indicators
    REASONING_INDICATORS = [
        "第一步", "第二步", "第三步",
        "首先", "然后", "接着", "最后",
        "原因如下", "理由如下", "依据如下",
        "基于以下", "根据以下", "考虑到",
    ]

    def score(self, argument: DefenseArgument) -> ExplainabilityScore:
        """Score explainability of a defense argument.

        Args:
            argument: Defense argument to score

        Returns:
            ExplainabilityScore with detailed breakdown
        """
        content = argument.content if argument.content else ""
        issues = []
        recommendations = []

        # 1. Clarity score
        clarity_score = self._score_clarity(content)
        if clarity_score < 0.4:
            issues.append("解释不够清晰明了")
            recommendations.append("建议使用更清晰的结构化表述")

        # 2. Reasoning chain score
        reasoning_score = self._score_reasoning_chain(content)
        if reasoning_score < 0.4:
            issues.append("推理过程不够完整")
            recommendations.append("建议补充从前提到结论的完整推理链条")

        # 3. Terminology score
        terminology_score = self._score_terminology(content)
        if terminology_score < 0.3:
            issues.append("医学术语使用不当")
            recommendations.append("建议规范使用医学专业术语")

        # 4. Proportionality score
        proportionality_score = self._score_proportionality(content, argument)

        # 5. Accessibility score
        accessibility_score = self._score_accessibility(content)
        if accessibility_score < 0.4:
            recommendations.append("建议在专业术语后添加简要解释，便于非专业人员理解")

        factors = ExplainabilityFactors(
            clarity_score=clarity_score,
            reasoning_chain_score=reasoning_score,
            terminology_score=terminology_score,
            proportionality_score=proportionality_score,
            accessibility_score=accessibility_score,
        )

        # Calculate weighted total
        weights = {
            "clarity": 0.25,
            "reasoning": 0.25,
            "terminology": 0.15,
            "proportionality": 0.15,
            "accessibility": 0.20,
        }
        total = (
            clarity_score * weights["clarity"] +
            reasoning_score * weights["reasoning"] +
            terminology_score * weights["terminology"] +
            proportionality_score * weights["proportionality"] +
            accessibility_score * weights["accessibility"]
        )

        return ExplainabilityScore(
            factors=factors,
            total_score=round(min(max(total, 0.0), 1.0), 3),
            issues=issues,
            recommendations=recommendations,
        )

    def _score_clarity(self, content: str) -> float:
        """Score clarity of the explanation."""
        if not content:
            return 0.0

        score = 0.3  # Base

        # Positive indicators
        positive_count = sum(1 for ind in self.CLARITY_POSITIVE if ind in content)
        score += min(positive_count * 0.1, 0.3)

        # Negative indicators
        negative_count = sum(1 for ind in self.CLARITY_NEGATIVE if ind in content)
        score -= min(negative_count * 0.15, 0.3)

        # Sentence length - shorter sentences often clearer
        sentences = re.split(r"[。！；?]", content)
        avg_sentence_len = sum(len(s) for s in sentences) / max(len(sentences), 1)
        if 10 <= avg_sentence_len <= 50:
            score += 0.2
        elif avg_sentence_len > 80:
            score -= 0.1

        return min(max(score, 0.0), 1.0)

    def _score_reasoning_chain(self, content: str) -> float:
        """Score step-by-step reasoning chain."""
        if not content:
            return 0.0

        score = 0.3  # Base

        # Reasoning indicators
        reasoning_count = sum(1 for ind in self.REASONING_INDICATORS if ind in content)
        score += min(reasoning_count * 0.12, 0.4)

        # Check for conclusion markers
        conclusion_markers = ["因此", "所以", "结论", "综上所述", "可见"]
        has_conclusion = any(marker in content for marker in conclusion_markers)
        if has_conclusion:
            score += 0.15

        return min(score, 1.0)

    def _score_terminology(self, content: str) -> float:
        """Score appropriate use of medical terminology."""
        if not content:
            return 0.0

        # Count medical terms used
        term_count = sum(1 for term in self.MEDICAL_TERMS if term in content)

        # Score based on term density
        if term_count == 0:
            return 0.3  # No terms, neutral
        elif term_count <= 3:
            return 0.5
        elif term_count <= 6:
            return 0.7
        else:
            return 0.9

    def _score_proportionality(self, content: str, argument: DefenseArgument) -> float:
        """Score whether response is proportional to challenge."""
        if not content:
            return 0.0

        content_len = len(content)

        # Ideal response length depends on argument type
        ideal_lengths = {
            "legal_basis": 200,
            "clinical": 300,
            "procedural": 150,
            "special": 250,
            "evidence": 200,
            "improvement": 150,
        }

        arg_type_key = argument.argument_type.value.replace("legal_basis", "legal_basis").replace(
            "clinical_justification", "clinical"
        ).replace("procedural_compliance", "procedural").replace(
            "special_circumstances", "special"
        ).replace("evidence_support", "evidence").replace("improvement_plan", "improvement")

        ideal = ideal_lengths.get(arg_type_key, 200)

        # Score based on how close to ideal
        if content_len < ideal * 0.5:
            return 0.4  # Too short
        elif content_len < ideal:
            return 0.7  # Acceptable
        elif content_len <= ideal * 1.5:
            return 1.0  # Ideal
        else:
            return 0.6  # Too long

    def _score_accessibility(self, content: str) -> float:
        """Score whether explanation is accessible to non-experts."""
        if not content:
            return 0.0

        score = 0.5  # Base

        # Check for explanatory phrases
        explanatory_phrases = [
            "也就是说", "通俗地说", "简单来说", "换句话说",
            "具体而言", "举个例子", "例如",
        ]
        exp_count = sum(1 for phrase in explanatory_phrases if phrase in content)
        score += min(exp_count * 0.1, 0.2)

        # Check for excessive jargon
        jargon = ["等渗", "甘油三酯", "羟基", "苷类"]
        jargon_count = sum(1 for j in jargon if j in content)
        if jargon_count > 3:
            score -= 0.2

        return min(max(score, 0.0), 1.0)

    def score_narrative_explainability(
        self,
        arguments: list[DefenseArgument],
    ) -> ExplainabilityScore:
        """Score explainability across an entire narrative.

        Args:
            arguments: List of defense arguments

        Returns:
            Aggregated ExplainabilityScore
        """
        if not arguments:
            return ExplainabilityScore(
                factors=ExplainabilityFactors(0.0, 0.0, 0.0, 0.0, 0.0),
                total_score=0.0,
                issues=["没有任何论点可评估"],
                recommendations=["请生成辩护内容后再进行评估"],
            )

        scores = [self.score(arg) for arg in arguments]

        # Average all factors
        avg_factors = ExplainabilityFactors(
            clarity_score=sum(s.factors.clarity_score for s in scores) / len(scores),
            reasoning_chain_score=sum(s.factors.reasoning_chain_score for s in scores) / len(scores),
            terminology_score=sum(s.factors.terminology_score for s in scores) / len(scores),
            proportionality_score=sum(s.factors.proportionality_score for s in scores) / len(scores),
            accessibility_score=sum(s.factors.accessibility_score for s in scores) / len(scores),
        )

        # Collect all issues and recommendations
        all_issues = []
        all_recommendations = []
        for s in scores:
            all_issues.extend(s.issues)
            all_recommendations.extend(s.recommendations)

        total = sum(s.total_score for s in scores) / len(scores)

        return ExplainabilityScore(
            factors=avg_factors,
            total_score=round(total, 3),
            issues=list(set(all_issues)),
            recommendations=list(set(all_recommendations)),
        )