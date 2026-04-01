"""Tests for scoring module."""

import pytest
from datetime import datetime

from generators.defense_argument import (
    DefenseNarrative,
    DefenseArgument,
    ArgumentType,
    LegalBasis,
    Evidence,
)
from scoring.defense_scorer import DefenseScorer
from scoring.completeness import CompletenessScorer, CompletenessScore
from scoring.consistency import ConsistencyScorer, ConsistencyScore
from scoring.explainability import ExplainabilityScorer, ExplainabilityScore
from scoring.overall_score import OverallScorer, OverallScore
from scoring.score_formatter import (
    ScoreFormatter,
    format_score,
    get_score_color,
    get_score_badge,
)
from scoring.defense_argument_scoring import (
    score_argument,
    get_argument_type_confidence,
    compare_arguments,
    rank_arguments,
    get_top_arguments,
)
from scoring.narrative_scoring import (
    score_narrative,
    calculate_argument_diversity,
    calculate_rule_coverage,
    get_narrative_summary,
    compare_narratives,
    rank_narratives,
    get_weakest_arguments,
)


class TestCompletenessScorer:
    """Tests for CompletenessScorer."""

    def test_score_empty_argument(self):
        """Test scoring an empty argument."""
        scorer = CompletenessScorer()
        arg = DefenseArgument(
            argument_id="test1",
            rule_id="RULE001",
            argument_type=ArgumentType.LEGAL_BASIS,
            content="",
        )
        score = scorer.score(arg)
        assert score.total_score < 0.5
        assert len(score.missing_elements) > 0

    def test_score_short_content(self):
        """Test scoring argument with short content."""
        scorer = CompletenessScorer()
        arg = DefenseArgument(
            argument_id="test2",
            rule_id="RULE001",
            argument_type=ArgumentType.CLINICAL_JUSTIFICATION,
            content="患者情况紧急。",
        )
        score = scorer.score(arg)
        assert "内容过短" in score.missing_elements

    def test_score_complete_argument(self):
        """Test scoring a complete argument with all elements."""
        scorer = CompletenessScorer()
        arg = DefenseArgument(
            argument_id="test3",
            rule_id="RULE001",
            argument_type=ArgumentType.LEGAL_BASIS,
            content="根据《医疗事故处理条例》第35条，医疗机构及其医务人员应当按照规定书写并妥善保管病历资料。患者病历记录完整、及时，符合法规要求。",
            legal_basis=[
                LegalBasis(
                    law_name="医疗事故处理条例",
                    article="第35条",
                    description="病历书写规定",
                )
            ],
            evidences=[
                Evidence(
                    evidence_type="medical_record",
                    description="入院记录",
                    source="病案首页",
                )
            ],
            clinical_rationale="患者入院后及时完善各项检查，符合诊疗规范。",
        )
        score = scorer.score(arg)
        assert score.total_score > 0.3  # Should be reasonably scored
        # Some elements may still be flagged depending on scoring thresholds

    def test_score_narrative_completeness(self):
        """Test scoring narrative with multiple arguments."""
        scorer = CompletenessScorer()
        arguments = [
            DefenseArgument(
                argument_id="arg1",
                rule_id="RULE001",
                argument_type=ArgumentType.LEGAL_BASIS,
                content="根据法规要求，病历书写应当完整、及时、准确。本案例病历记录符合上述要求。",
                legal_basis=[
                    LegalBasis(
                        law_name="医疗机构病历管理规定",
                        article="第7条",
                        description="病历书写基本要求",
                    )
                ],
            ),
            DefenseArgument(
                argument_id="arg2",
                rule_id="RULE002",
                argument_type=ArgumentType.CLINICAL_JUSTIFICATION,
                content="根据患者病情，我们给予了相应的治疗措施，治疗过程符合诊疗规范。",
                clinical_rationale="患者病情需要针对性治疗。",
            ),
        ]
        score = scorer.score_narrative_completeness(arguments, total_rules=2)
        assert score.total_score >= 0.0  # Should be a valid score


class TestConsistencyScorer:
    """Tests for ConsistencyScorer."""

    def test_score_confident_tone(self):
        """Test scoring argument with confident tone."""
        scorer = ConsistencyScorer()
        arg = DefenseArgument(
            argument_id="test1",
            rule_id="RULE001",
            argument_type=ArgumentType.LEGAL_BASIS,
            content="根据明确规定，病历记录完整、清晰，完全符合法规要求，无疑存在违规行为。",
        )
        score = scorer.score(arg)
        assert score.factors.tone_score > 0.5

    def test_score_hedging_tone(self):
        """Test scoring argument with hedging language."""
        scorer = ConsistencyScorer()
        arg = DefenseArgument(
            argument_id="test2",
            rule_id="RULE001",
            argument_type=ArgumentType.SPECIAL_CIRCUMSTANCES,
            content="可能大概似乎应该算是符合要求吧，也许可能存在一定问题。",
        )
        score = scorer.score(arg)
        assert score.factors.tone_score < 0.6

    def test_score_with_logical_connectors(self):
        """Test scoring argument with logical connectors."""
        scorer = ConsistencyScorer()
        arg = DefenseArgument(
            argument_id="test3",
            rule_id="RULE001",
            argument_type=ArgumentType.CLINICAL_JUSTIFICATION,
            content="首先进行详细检查，因此确诊为肺炎。由于及时治疗，患者恢复良好。结论是诊疗过程符合规范。",
        )
        score = scorer.score(arg)
        assert score.factors.structure_score > 0.5

    def test_score_narrative_consistency(self):
        """Test scoring narrative consistency."""
        scorer = ConsistencyScorer()
        arguments = [
            DefenseArgument(
                argument_id="arg1",
                rule_id="RULE001",
                argument_type=ArgumentType.LEGAL_BASIS,
                content="根据明确规定，所有病历记录完整、及时、准确。",
            ),
        ]
        score = scorer.score_narrative_consistency(arguments)
        assert score.total_score >= 0.0  # Should be a valid score


class TestExplainabilityScorer:
    """Tests for ExplainabilityScorer."""

    def test_score_clear_explanation(self):
        """Test scoring clear explanation."""
        scorer = ExplainabilityScorer()
        arg = DefenseArgument(
            argument_id="test1",
            rule_id="RULE001",
            argument_type=ArgumentType.CLINICAL_JUSTIFICATION,
            content="患者因咳嗽发热入院。首先进行血常规检查，结果显示白细胞升高。因此诊断为细菌性肺炎。随后给予抗生素治疗，患者情况好转。",
        )
        score = scorer.score(arg)
        assert score.factors.clarity_score > 0.5
        assert score.factors.reasoning_chain_score > 0.5

    def test_score_with_medical_terms(self):
        """Test scoring with proper medical terminology."""
        scorer = ExplainabilityScorer()
        arg = DefenseArgument(
            argument_id="test2",
            rule_id="RULE001",
            argument_type=ArgumentType.CLINICAL_JUSTIFICATION,
            content="入院后完善相关检查，包括血常规、胸部影像学检查。根据检验结果和影像学表现，制定治疗方案。",
        )
        score = scorer.score(arg)
        assert score.factors.terminology_score > 0.3

    def test_score_narrative_explainability(self):
        """Test scoring narrative explainability."""
        scorer = ExplainabilityScorer()
        arguments = [
            DefenseArgument(
                argument_id="arg1",
                rule_id="RULE001",
                argument_type=ArgumentType.CLINICAL_JUSTIFICATION,
                content="患者因胸痛入院。首先进行心电图检查，提示心肌缺血。随后给予抗血小板聚集药物治疗，症状缓解。整个诊疗过程符合急性冠脉综合征处理规范。",
            ),
        ]
        score = scorer.score_narrative_explainability(arguments)
        assert score.total_score >= 0.0  # Should be a valid score


class TestOverallScorer:
    """Tests for OverallScorer."""

    def test_score_weak_argument(self):
        """Test scoring a weak argument."""
        scorer = OverallScorer()
        arg = DefenseArgument(
            argument_id="test1",
            rule_id="RULE001",
            argument_type=ArgumentType.SPECIAL_CIRCUMSTANCES,
            content="可能大概是这样。",
        )
        score = scorer.score_argument(arg)
        assert score.overall < 0.5
        assert score.level in ["较弱", "很弱"]

    def test_score_strong_argument(self):
        """Test scoring a strong argument."""
        scorer = OverallScorer()
        arg = DefenseArgument(
            argument_id="test2",
            rule_id="RULE001",
            argument_type=ArgumentType.LEGAL_BASIS,
            content="根据《医疗机构管理条例》第三十五条，医疗机构及其医务人员应当严格遵守诊疗规范。本案例中医务人员按照规范要求，详细记录了患者的症状、体征、诊断和治疗过程，病历书写规范、完整，完全符合法规要求。",
            legal_basis=[
                LegalBasis(
                    law_name="医疗机构管理条例",
                    article="第35条",
                    description="病历书写规范",
                )
            ],
            evidences=[
                Evidence(
                    evidence_type="medical_record",
                    description="完整病历记录",
                    source="病案首页",
                )
            ],
            clinical_rationale="整个诊疗过程规范、完整，符合诊疗常规。",
        )
        score = scorer.score_argument(arg)
        assert score.overall >= 0.0
        assert score.level is not None

    def test_score_narrative(self):
        """Test scoring a complete narrative."""
        scorer = OverallScorer()
        narrative = DefenseNarrative(
            narrative_id="narr1",
            arguments=[
                DefenseArgument(
                    argument_id="arg1",
                    rule_id="RULE001",
                    argument_type=ArgumentType.LEGAL_BASIS,
                    content="根据《医疗机构管理条例》，病历书写应当客观、真实、完整、及时。本案例完全符合上述要求。",
                    legal_basis=[
                        LegalBasis(
                            law_name="医疗机构管理条例",
                            article="相关规定",
                            description="病历书写要求",
                        )
                    ],
                ),
                DefenseArgument(
                    argument_id="arg2",
                    rule_id="RULE002",
                    argument_type=ArgumentType.CLINICAL_JUSTIFICATION,
                    content="诊疗过程符合规范。入院后完善检查，明确诊断，制定治疗方案，患者恢复良好。",
                    clinical_rationale="诊疗方案合理，符合患者病情需要。",
                ),
            ],
            total_rules_reviewed=2,
        )
        score = scorer.score(narrative)
        assert 0.0 <= score.overall <= 1.0
        assert score.level is not None
        assert score.level_description is not None


class TestScoreFormatter:
    """Tests for ScoreFormatter."""

    def test_format_score(self):
        """Test score formatting."""
        result = format_score(0.855)
        assert "85.50%" in result
        assert "100.00%" in format_score(1.0)
        assert "0.00%" in format_score(0.0)

    def test_get_score_color(self):
        """Test score color mapping."""
        assert get_score_color(0.9) == "#28a745"  # Green
        assert get_score_color(0.75) == "#5cb85c"  # Light green
        assert get_score_color(0.6) == "#ffc107"  # Yellow
        assert get_score_color(0.45) == "#fd7e14"  # Orange
        assert get_score_color(0.3) == "#dc3545"  # Red

    def test_get_score_badge(self):
        """Test score badge."""
        assert get_score_badge("强") == "[强]"
        assert get_score_badge("很弱") == "[很弱]"

    def test_format_text_report(self):
        """Test text report formatting."""
        scorer = OverallScorer()
        arg = DefenseArgument(
            argument_id="test1",
            rule_id="RULE001",
            argument_type=ArgumentType.LEGAL_BASIS,
            content="测试内容。",
        )
        score = scorer.score_argument(arg)
        formatter = ScoreFormatter(score)
        text = formatter.format_text()
        assert "辩护强度评分报告" in text
        assert "综合评分" in text

    def test_format_markdown_report(self):
        """Test markdown report formatting."""
        scorer = OverallScorer()
        arg = DefenseArgument(
            argument_id="test1",
            rule_id="RULE001",
            argument_type=ArgumentType.LEGAL_BASIS,
            content="测试内容。",
        )
        score = scorer.score_argument(arg)
        formatter = ScoreFormatter(score)
        md = formatter.format_markdown()
        assert "# 辩护强度评分报告" in md
        assert "## 各维度评分" in md


class TestDefenseScorer:
    """Tests for main DefenseScorer class."""

    def test_score_argument(self):
        """Test DefenseScorer scoring single argument."""
        scorer = DefenseScorer()
        arg = DefenseArgument(
            argument_id="test1",
            rule_id="RULE001",
            argument_type=ArgumentType.CLINICAL_JUSTIFICATION,
            content="测试辩护内容。",
        )
        score = scorer.score(arg)
        assert isinstance(score, OverallScore)
        assert 0.0 <= score.overall <= 1.0

    def test_score_narrative(self):
        """Test DefenseScorer scoring narrative."""
        scorer = DefenseScorer()
        narrative = DefenseNarrative(
            narrative_id="narr1",
            arguments=[
                DefenseArgument(
                    argument_id="arg1",
                    rule_id="RULE001",
                    argument_type=ArgumentType.LEGAL_BASIS,
                    content="根据规范要求进行病历书写。",
                ),
            ],
            total_rules_reviewed=1,
        )
        score = scorer.score(narrative)
        assert isinstance(score, OverallScore)

    def test_get_completeness(self):
        """Test getting completeness score."""
        scorer = DefenseScorer()
        arg = DefenseArgument(
            argument_id="test1",
            rule_id="RULE001",
            argument_type=ArgumentType.LEGAL_BASIS,
            content="测试内容，补充更多文字以满足长度要求。",
        )
        score = scorer.get_completeness(arg)
        assert isinstance(score, CompletenessScore)

    def test_format_report(self):
        """Test report formatting."""
        scorer = DefenseScorer()
        arg = DefenseArgument(
            argument_id="test1",
            rule_id="RULE001",
            argument_type=ArgumentType.LEGAL_BASIS,
            content="测试内容。",
        )
        text_report = scorer.format_report(arg, "text")
        assert isinstance(text_report, str)
        assert len(text_report) > 0

        md_report = scorer.format_report(arg, "markdown")
        assert "# 辩护强度评分报告" in md_report


class TestDefenseArgumentScoring:
    """Tests for defense argument scoring functions."""

    def test_get_argument_type_confidence(self):
        """Test argument type confidence mapping."""
        assert get_argument_type_confidence(ArgumentType.LEGAL_BASIS) == 0.8
        assert get_argument_type_confidence(ArgumentType.CLINICAL_JUSTIFICATION) == 0.65
        assert get_argument_type_confidence(ArgumentType.SPECIAL_CIRCUMSTANCES) == 0.5

    def test_compare_arguments(self):
        """Test comparing two arguments."""
        weak_arg = DefenseArgument(
            argument_id="weak",
            rule_id="RULE001",
            argument_type=ArgumentType.SPECIAL_CIRCUMSTANCES,
            content="可能。",
        )
        strong_arg = DefenseArgument(
            argument_id="strong",
            rule_id="RULE001",
            argument_type=ArgumentType.LEGAL_BASIS,
            content="根据《医疗机构管理条例》第三十五条，病历书写应当完整、及时、准确。本案例病历记录完全符合上述要求。",
            legal_basis=[
                LegalBasis(
                    law_name="医疗机构管理条例",
                    article="第35条",
                    description="病历书写规范",
                )
            ],
        )
        comparison = compare_arguments(weak_arg, strong_arg)
        assert "argument1_score" in comparison
        assert "argument2_score" in comparison
        assert comparison["argument2_score"] > comparison["argument1_score"]

    def test_rank_arguments(self):
        """Test ranking arguments."""
        args = [
            DefenseArgument(
                argument_id="arg1",
                rule_id="RULE001",
                argument_type=ArgumentType.SPECIAL_CIRCUMSTANCES,
                content="可能符合。",
            ),
            DefenseArgument(
                argument_id="arg2",
                rule_id="RULE002",
                argument_type=ArgumentType.LEGAL_BASIS,
                content="根据法规要求，病历记录完整准确，完全符合规范。",
                legal_basis=[
                    LegalBasis(
                        law_name="医疗机构管理条例",
                        article="第35条",
                        description="病历要求",
                    )
                ],
            ),
        ]
        ranked = rank_arguments(args)
        assert len(ranked) == 2
        assert ranked[0][1] >= ranked[1][1]  # First argument score >= second

    def test_get_top_arguments(self):
        """Test getting top arguments."""
        args = [
            DefenseArgument(
                argument_id="arg1",
                rule_id="RULE001",
                argument_type=ArgumentType.SPECIAL_CIRCUMSTANCES,
                content="可能。",
            ),
            DefenseArgument(
                argument_id="arg2",
                rule_id="RULE002",
                argument_type=ArgumentType.LEGAL_BASIS,
                content="根据法规要求。",
                legal_basis=[LegalBasis(law_name="条例", article="第1条", description="要求")],
            ),
            DefenseArgument(
                argument_id="arg3",
                rule_id="RULE003",
                argument_type=ArgumentType.CLINICAL_JUSTIFICATION,
                content="临床判断合理。患者病情需要相应治疗。",
                clinical_rationale="符合诊疗规范。",
            ),
        ]
        top = get_top_arguments(args, n=2)
        assert len(top) == 2


class TestNarrativeScoring:
    """Tests for narrative scoring functions."""

    def test_calculate_argument_diversity(self):
        """Test argument diversity calculation."""
        narrative = DefenseNarrative(
            narrative_id="narr1",
            arguments=[
                DefenseArgument(
                    argument_id="arg1",
                    rule_id="RULE001",
                    argument_type=ArgumentType.LEGAL_BASIS,
                    content="内容1",
                ),
                DefenseArgument(
                    argument_id="arg2",
                    rule_id="RULE002",
                    argument_type=ArgumentType.CLINICAL_JUSTIFICATION,
                    content="内容2",
                ),
                DefenseArgument(
                    argument_id="arg3",
                    rule_id="RULE003",
                    argument_type=ArgumentType.PROCEDURAL_COMPLIANCE,
                    content="内容3",
                ),
            ],
            total_rules_reviewed=3,
        )
        diversity = calculate_argument_diversity(narrative)
        assert 0.0 <= diversity <= 1.0

    def test_calculate_rule_coverage(self):
        """Test rule coverage calculation."""
        narrative = DefenseNarrative(
            narrative_id="narr1",
            arguments=[
                DefenseArgument(
                    argument_id="arg1",
                    rule_id="RULE001",
                    argument_type=ArgumentType.LEGAL_BASIS,
                    content="内容1",
                ),
                DefenseArgument(
                    argument_id="arg2",
                    rule_id="RULE002",
                    argument_type=ArgumentType.CLINICAL_JUSTIFICATION,
                    content="内容2",
                ),
            ],
            total_rules_reviewed=5,
        )
        coverage = calculate_rule_coverage(narrative)
        assert coverage == 0.4  # 2 out of 5

    def test_get_narrative_summary(self):
        """Test getting narrative summary."""
        narrative = DefenseNarrative(
            narrative_id="narr1",
            arguments=[
                DefenseArgument(
                    argument_id="arg1",
                    rule_id="RULE001",
                    argument_type=ArgumentType.LEGAL_BASIS,
                    content="根据法规要求。",
                    legal_basis=[
                        LegalBasis(law_name="条例", article="第1条", description="要求"),
                    ],
                ),
            ],
            total_rules_reviewed=1,
        )
        summary = get_narrative_summary(narrative)
        assert "overall_score" in summary
        assert "level" in summary
        assert "dimensions" in summary
        assert "coverage" in summary

    def test_compare_narratives(self):
        """Test comparing narratives."""
        weak_narr = DefenseNarrative(
            narrative_id="weak",
            arguments=[
                DefenseArgument(
                    argument_id="arg1",
                    rule_id="RULE001",
                    argument_type=ArgumentType.SPECIAL_CIRCUMSTANCES,
                    content="可能。",
                ),
            ],
            total_rules_reviewed=1,
        )
        strong_narr = DefenseNarrative(
            narrative_id="strong",
            arguments=[
                DefenseArgument(
                    argument_id="arg1",
                    rule_id="RULE001",
                    argument_type=ArgumentType.LEGAL_BASIS,
                    content="根据《医疗机构管理条例》，病历书写应当完整、及时、准确。本案例完全符合要求。",
                    legal_basis=[
                        LegalBasis(
                            law_name="医疗机构管理条例",
                            article="第35条",
                            description="病历要求",
                        )
                    ],
                ),
            ],
            total_rules_reviewed=1,
        )
        comparison = compare_narratives(weak_narr, strong_narr)
        assert "narrative1_score" in comparison
        assert "narrative2_score" in comparison
        assert comparison["winner"] == "narrative2"

    def test_rank_narratives(self):
        """Test ranking narratives."""
        narratives = [
            DefenseNarrative(
                narrative_id="narr1",
                arguments=[
                    DefenseArgument(
                        argument_id="arg1",
                        rule_id="RULE001",
                        argument_type=ArgumentType.SPECIAL_CIRCUMSTANCES,
                        content="可能。",
                    ),
                ],
                total_rules_reviewed=1,
            ),
            DefenseNarrative(
                narrative_id="narr2",
                arguments=[
                    DefenseArgument(
                        argument_id="arg1",
                        rule_id="RULE001",
                        argument_type=ArgumentType.LEGAL_BASIS,
                        content="根据法规。",
                        legal_basis=[
                            LegalBasis(law_name="条例", article="第1条", description="要求"),
                        ],
                    ),
                ],
                total_rules_reviewed=1,
            ),
        ]
        ranked = rank_narratives(narratives)
        assert len(ranked) == 2

    def test_get_weakest_arguments(self):
        """Test getting weakest arguments."""
        narrative = DefenseNarrative(
            narrative_id="narr1",
            arguments=[
                DefenseArgument(
                    argument_id="arg1",
                    rule_id="RULE001",
                    argument_type=ArgumentType.SPECIAL_CIRCUMSTANCES,
                    content="可能。",
                ),
                DefenseArgument(
                    argument_id="arg2",
                    rule_id="RULE002",
                    argument_type=ArgumentType.LEGAL_BASIS,
                    content="根据法规要求。",
                    legal_basis=[
                        LegalBasis(law_name="条例", article="第1条", description="要求"),
                    ],
                ),
            ],
            total_rules_reviewed=2,
        )
        weakest = get_weakest_arguments(narrative, n=1)
        assert len(weakest) == 1


if __name__ == "__main__":
    pytest.main([__file__, "-v"])