"""Tests for the Markdown report generation module."""

import pytest
from datetime import datetime
from unittest.mock import MagicMock

from models.medical_record import MedicalRecord, Diagnosis, DiagnosisType
from models.challenge import ChallengeReport, ChallengePoint, ChallengeType, RiskLevel, ChallengeStatus, LegalReference
from generators.defense_argument import DefenseNarrative, DefenseArgument, ArgumentType, LegalBasis
from dialogue.dialogue_round import DialogueRound, DialogueMessage, DialogueRole, RoundStatus
from dialogue.multi_round_manager import MultiRoundDialogueResult
from dialogue.response_evaluator import EvaluationResult

from reporters.md_reporter import MarkdownReporter, MarkdownReporterConfig
from reporters.defense_section import DefenseSection, DefenseSectionConfig
from reporters.challenge_section import ChallengeSection, ChallengeSectionConfig
from reporters.dialogue_section import DialogueSection, DialogueSectionConfig
from reporters.report_section import HeaderSection, SummarySection, MetadataSection


@pytest.fixture
def sample_medical_record():
    """Create a sample medical record for testing."""
    record = MedicalRecord(
        patient_id="P001",
        patient_name="张三",
        gender="男",
        age=65,
        age_unit="岁",
        department="心内科",
        admission_date=datetime(2024, 1, 15),
        discharge_date=datetime(2024, 1, 22),
        hospitalization_days=7,
    )
    record.diagnoses.append(Diagnosis(
        name="急性心肌梗死",
        code="I21.0",
        diagnosis_type=DiagnosisType.PRIMARY,
    ))
    record.chief_complaint = "胸痛2小时"
    return record


@pytest.fixture
def sample_defense_narrative():
    """Create a sample defense narrative for testing."""
    narrative = DefenseNarrative(
        narrative_id="DEF001",
        medical_record_id="P001",
        total_rules_reviewed=5,
        summary="该病历记录完整，诊断依据充分，治疗方案符合临床指南要求。",
    )

    argument = DefenseArgument(
        argument_id="ARG001",
        rule_id="RULE001",
        argument_type=ArgumentType.CLINICAL_JUSTIFICATION,
        content="患者因急性胸痛入院，心电图显示ST段抬高，心肌酶谱升高，符合急性心肌梗死诊断标准。",
        strength_score=0.85,
        confidence_level=0.9,
    )
    argument.legal_basis.append(LegalBasis(
        law_name="《临床诊疗指南》",
        article="心血管分册",
        description="急性心肌梗死诊断标准",
    ))
    narrative.add_argument(argument)
    narrative.overall_strength_score = 0.85
    narrative.compliance_coverage = 0.8

    return narrative


@pytest.fixture
def sample_challenge_report():
    """Create a sample challenge report for testing."""
    report = ChallengeReport(
        report_id="CHAL001",
        medical_record_id="P001",
        total_challenges=3,
    )

    challenge1 = ChallengePoint(
        challenge_id="C001",
        challenge_type=ChallengeType.TIMELINESS,
        title="病程记录时效性质疑",
        content="患者入院后24小时内未完成首次病程记录",
        risk_level=RiskLevel.HIGH,
        severity_score=0.75,
    )
    challenge1.legal_references.append(LegalReference(
        law_name="《病历书写基本规范》",
        article="第二十二条",
        description="入院记录应在24小时内完成",
    ))
    challenge1.response_guidance.append("提供入院时实际书写时间记录")
    challenge1.response_guidance.append("说明延迟原因")
    report.add_challenge(challenge1)

    challenge2 = ChallengePoint(
        challenge_id="C002",
        challenge_type=ChallengeType.COMPLETENESS,
        title="知情同意书缺失",
        content="未签署知情同意书",
        risk_level=RiskLevel.CRITICAL,
        severity_score=0.95,
    )
    report.add_challenge(challenge2)

    challenge3 = ChallengePoint(
        challenge_id="C003",
        challenge_type=ChallengeType.CONSISTENCY,
        title="诊断与用药不一致",
        content="出院诊断为肺炎，但出院带药未包含抗生素",
        risk_level=RiskLevel.MEDIUM,
        severity_score=0.5,
    )
    report.add_challenge(challenge3)

    report.calculate_overall_risk()
    return report


@pytest.fixture
def sample_dialogue_result():
    """Create a sample dialogue result for testing."""
    # Create rounds first
    round1 = DialogueRound(
        round_id="R001",
        round_number=1,
        challenge_id="C001",
        challenge_title="病程记录时效性质疑",
        challenge_content="患者入院后24小时内未完成首次病程记录",
        challenge_type=ChallengeType.TIMELINESS.value,
        risk_level=RiskLevel.HIGH.value,
    )
    round1.add_message(DialogueRole.INSPECTOR, "请解释为何首次病程记录未在24小时内完成？")
    round1.add_message(DialogueRole.DEFENDER, "由于患者病情紧急，优先进行了抢救处理，病程记录在入院后30小时完成。")
    round1.defense_strength_score = 0.7
    round1.challenge_strength_score = 0.8
    round1.rebuttal_strength_score = 0.65
    round1.complete_round(is_resolved=True, resolution_notes="情况合理，可接受")

    round2 = DialogueRound(
        round_id="R002",
        round_number=2,
        challenge_id="C002",
        challenge_title="知情同意书缺失",
        challenge_content="未签署知情同意书",
        challenge_type=ChallengeType.COMPLETENESS.value,
        risk_level=RiskLevel.CRITICAL.value,
    )
    round2.add_message(DialogueRole.INSPECTOR, "为何未签署知情同意书？")
    round2.add_message(DialogueRole.DEFENDER, "当时患者昏迷无法签署，家属也未及时到场。")
    round2.defense_strength_score = 0.5
    round2.challenge_strength_score = 0.9
    round2.rebuttal_strength_score = 0.4
    round2.complete_round(is_resolved=False, resolution_notes="需要补充紧急情况下抢救措施的依据")

    result = MultiRoundDialogueResult(
        dialogue_id="DIA001",
        is_successful=True,
        resolution_rate=0.67,
        total_rounds=2,
        total_turns=8,
        final_verdict="partial",
        final_verdict_reason="部分质疑已回应，仍需补充材料",
        rounds=[round1, round2],
        evaluations=[],
    )

    return result


class TestHeaderSection:
    """Tests for HeaderSection."""

    def test_render_basic(self):
        """Test basic header rendering."""
        header = HeaderSection(
            report_title="测试报告",
            patient_id="P001",
            patient_name="测试患者",
            department="测试科室",
        )
        result = header.render()

        assert "# 测试报告" in result
        assert "**患者ID**: P001" in result
        assert "**患者姓名**: 测试患者" in result
        assert "**科室**: 测试科室" in result


class TestSummarySection:
    """Tests for SummarySection."""

    def test_render_with_counts(self):
        """Test summary rendering with challenge counts."""
        summary = SummarySection(
            total_challenges=10,
            critical_count=2,
            high_count=3,
            medium_count=4,
            low_count=1,
            overall_risk_score=0.65,
            resolution_rate=0.75,
        )
        result = summary.render()

        assert "## 执行摘要" in result
        assert "**10** 个潜在质疑点" in result
        assert "🔴 严重" in result
        assert "2" in result


class TestDefenseSection:
    """Tests for DefenseSection."""

    def test_render_defense_narrative(self, sample_defense_narrative, sample_medical_record):
        """Test defense section rendering."""
        section = DefenseSection(
            defense_narrative=sample_defense_narrative,
            medical_record=sample_medical_record,
        )
        result = section.render()

        assert "## 自辩护报告" in result
        assert "DEF001" in result
        assert "该病历记录完整" in result
        assert "综合评分" in result

    def test_render_with_legal_basis(self, sample_defense_narrative):
        """Test defense section with legal basis."""
        section = DefenseSection(
            defense_narrative=sample_defense_narrative,
            config=DefenseSectionConfig(include_legal_basis=True),
        )
        result = section.render()

        assert "《临床诊疗指南》" in result


class TestChallengeSection:
    """Tests for ChallengeSection."""

    def test_render_challenge_report(self, sample_challenge_report):
        """Test challenge section rendering."""
        section = ChallengeSection(challenge_report=sample_challenge_report)
        result = section.render()

        assert "## 质疑点清单" in result
        assert "CHAL001" in result
        assert "**6** 个潜在质疑点" in result
        assert "🔴" in result or "critical" in result.lower()

    def test_group_by_risk(self, sample_challenge_report):
        """Test challenge grouping by risk level."""
        section = ChallengeSection(
            challenge_report=sample_challenge_report,
            config=ChallengeSectionConfig(group_by_risk=True),
        )
        result = section.render()

        assert "严重风险" in result
        assert "高风险" in result
        assert "中等风险" in result

    def test_legal_references(self, sample_challenge_report):
        """Test legal references rendering."""
        section = ChallengeSection(
            challenge_report=sample_challenge_report,
            config=ChallengeSectionConfig(include_legal_references=True),
        )
        result = section.render()

        assert "《病历书写基本规范》" in result


class TestDialogueSection:
    """Tests for DialogueSection."""

    def test_render_dialogue_result(self, sample_dialogue_result):
        """Test dialogue section rendering."""
        section = DialogueSection(dialogue_result=sample_dialogue_result)
        result = section.render()

        assert "## 三轮对话记录" in result
        assert "DIA001" in result
        assert "2" in result  # total rounds
        assert "8" in result  # total turns

    def test_render_messages(self, sample_dialogue_result):
        """Test dialogue messages rendering."""
        section = DialogueSection(
            dialogue_result=sample_dialogue_result,
            config=DialogueSectionConfig(show_timestamps=True),
        )
        result = section.render()

        assert "检查官" in result
        assert "辩护方" in result
        assert "请解释为何" in result


class TestMarkdownReporter:
    """Tests for the main MarkdownReporter class."""

    def test_generate_report(
        self,
        sample_medical_record,
        sample_defense_narrative,
        sample_challenge_report,
        sample_dialogue_result,
    ):
        """Test complete report generation."""
        reporter = MarkdownReporter()
        result = reporter.generate(
            medical_record=sample_medical_record,
            defense_narrative=sample_defense_narrative,
            challenge_report=sample_challenge_report,
            dialogue_result=sample_dialogue_result,
        )

        assert "# 病历自辩护与审查报告" in result
        assert "## 基本信息" in result
        assert "## 执行摘要" in result
        assert "## 自辩护报告" in result
        assert "## 质疑点清单" in result
        assert "## 三轮对话记录" in result
        assert "## 分析元数据" in result

    def test_generate_with_custom_config(
        self,
        sample_medical_record,
        sample_defense_narrative,
        sample_challenge_report,
    ):
        """Test report generation with custom configuration."""
        config = MarkdownReporterConfig(
            include_summary=False,
            include_metadata=False,
        )
        reporter = MarkdownReporter(config=config)
        result = reporter.generate(
            medical_record=sample_medical_record,
            defense_narrative=sample_defense_narrative,
            challenge_report=sample_challenge_report,
        )

        assert "# 病历自辩护与审查报告" in result
        assert "## 执行摘要" not in result
        assert "## 分析元数据" not in result

    def test_generate_without_dialogue(
        self,
        sample_medical_record,
        sample_defense_narrative,
        sample_challenge_report,
    ):
        """Test report generation without dialogue result."""
        reporter = MarkdownReporter()
        result = reporter.generate(
            medical_record=sample_medical_record,
            defense_narrative=sample_defense_narrative,
            challenge_report=sample_challenge_report,
        )

        assert "# 病历自辩护与审查报告" in result
        assert "## 三轮对话记录" not in result

    def test_generate_from_dict(
        self,
        sample_medical_record,
        sample_defense_narrative,
        sample_challenge_report,
        sample_dialogue_result,
    ):
        """Test report generation from dictionary representation."""
        analysis_result = {
            "medical_record": sample_medical_record.to_dict(),
            "defense_narrative": sample_defense_narrative.to_dict(),
            "challenge_report": sample_challenge_report.to_dict(),
            "dialogue_result": sample_dialogue_result.to_dict(),
        }

        reporter = MarkdownReporter()
        result = reporter.generate_from_analysis_result(analysis_result)

        assert "# 病历自辩护与审查报告" in result
        assert "P001" in result

    def test_write_to_file(
        self,
        sample_medical_record,
        sample_defense_narrative,
        sample_challenge_report,
        tmp_path,
    ):
        """Test writing report to file."""
        output_path = tmp_path / "test_report.md"

        reporter = MarkdownReporter()
        reporter.generate(
            medical_record=sample_medical_record,
            defense_narrative=sample_defense_narrative,
            challenge_report=sample_challenge_report,
            output_path=str(output_path),
        )

        assert output_path.exists()
        content = output_path.read_text(encoding="utf-8")
        assert "# 病历自辩护与审查报告" in content


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
