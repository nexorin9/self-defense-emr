"""Tests for the HTML reporter module."""

import pytest
from datetime import datetime
from pathlib import Path

from models.medical_record import MedicalRecord
from models.challenge import ChallengeReport, ChallengePoint, ChallengeType, RiskLevel, ChallengeStatus, LegalReference
from generators.defense_argument import DefenseNarrative, DefenseArgument, ArgumentType, LegalBasis, Evidence
from dialogue.multi_round_manager import MultiRoundDialogueResult
from dialogue.dialogue_round import DialogueRound, DialogueMessage, DialogueRole, RoundStatus
from reporters.html_reporter import HTMLReporter, HTMLReporterConfig


@pytest.fixture
def sample_medical_record():
    """Create a sample medical record for testing."""
    return MedicalRecord(
        patient_id="P12345",
        patient_name="张三",
        department="心内科",
        admission_date=datetime(2024, 1, 15),
        discharge_date=datetime(2024, 1, 22),
        admission_diagnosis="急性心肌梗死",
        discharge_diagnosis="急性心肌梗死",
        chief_complaint="胸痛2小时",
        raw_text="患者因胸痛2小时入院...",
    )


@pytest.fixture
def sample_defense_narrative():
    """Create a sample defense narrative for testing."""
    narrative = DefenseNarrative(
        narrative_id="DN001",
        created_at=datetime.now(),
    )
    narrative.summary = "病历记录完整，诊疗过程规范，符合相关法规要求。"
    narrative.overall_strength_score = 0.85
    narrative.compliance_coverage = 0.90
    narrative.identified_risks = ["部分病程记录时间略有延迟"]
    narrative.unaddressed_gaps = ["长期医嘱补开时间记录"]
    narrative.total_rules_reviewed = 15
    narrative.total_arguments_generated = 3

    # Add a sample argument
    arg = DefenseArgument(
        argument_id="ARG001",
        rule_id="RULE001",
        argument_type=ArgumentType.LEGAL_BASIS,
        content="根据《病历书写基本规范》第二十二条，抢救记录应在抢救结束后6小时内补记。本例抢救记录在4小时内完成，符合要求。",
        strength_score=0.9,
        confidence_level=0.85,
    )
    arg.legal_basis.append(LegalBasis(
        law_name="《病历书写基本规范》",
        article="第二十二条",
        description="抢救记录补记时间要求"
    ))
    arg.evidences.append(Evidence(
        evidence_type="medical_record",
        description="抢救记录显示开始时间14:30，完成时间18:15",
        source="病程记录第3页"
    ))
    narrative.add_argument(arg)

    return narrative


@pytest.fixture
def sample_challenge_report():
    """Create a sample challenge report for testing."""
    report = ChallengeReport(
        report_id="CR001",
        created_at=datetime.now(),
    )
    report.total_challenges = 2
    report.critical_count = 1
    report.high_count = 1
    report.medium_count = 0
    report.low_count = 0
    report.overall_risk_score = 0.75
    report.compliance_gaps = ["病程记录部分时间节点缺失"]

    # Add a critical challenge
    challenge1 = ChallengePoint(
        challenge_id="CH001",
        challenge_type=ChallengeType.TIMELINESS,
        title="抢救记录时间超过6小时",
        content="抢救记录完成时间超过《病历书写基本规范》规定的6小时时限。",
        risk_level=RiskLevel.CRITICAL,
        severity_score=0.9,
    )
    challenge1.legal_references.append(LegalReference(
        law_name="《病历书写基本规范》",
        article="第二十二条",
        description="抢救记录应在抢救结束后6小时内补记"
    ))
    challenge1.evidence_requirements = ["抢救开始时间记录", "抢救结束时间记录", "记录补记时间"]
    challenge1.response_guidance = ["说明抢救过程中的特殊情况", "提供完整的抢救时间节点"]
    report.add_challenge(challenge1)

    # Add a high risk challenge
    challenge2 = ChallengePoint(
        challenge_id="CH002",
        challenge_type=ChallengeType.COMPLETENESS,
        title="长期医嘱补开时间记录不完整",
        content="长期医嘱的补开时间记录不完整，缺少补开原因说明。",
        risk_level=RiskLevel.HIGH,
        severity_score=0.7,
    )
    challenge2.legal_references.append(LegalReference(
        law_name="《医疗质量安全核心制度》",
        article="第十条",
        description="医嘱管理制度"
    ))
    challenge2.evidence_requirements = ["补开医嘱的原始记录", "补开原因说明"]
    challenge2.response_guidance = ["说明补开医嘱的临床必要性"]
    report.add_challenge(challenge2)

    return report


@pytest.fixture
def sample_dialogue_result():
    """Create a sample dialogue result for testing."""
    round1 = DialogueRound(
        round_id="R1",
        round_number=1,
        challenge_id="CH001",
        challenge_title="抢救记录时间超过6小时",
        challenge_content="抢救记录完成时间超过规定时限",
        challenge_type="timeliness",
        risk_level="critical",
    )
    round1.status = RoundStatus.COMPLETED
    round1.defense_strength_score = 0.75
    round1.challenge_strength_score = 0.85
    round1.rebuttal_strength_score = 0.8
    round1.is_resolved = False
    round1.messages.append(DialogueMessage(
        role=DialogueRole.INSPECTOR,
        content="为什么抢救记录超过6小时才完成？",
        timestamp=datetime.now(),
    ))
    round1.messages.append(DialogueMessage(
        role=DialogueRole.DEFENDER,
        content="抢救过程中优先保证患者安全，抢救结束后立即补记，实际用时4小时。",
        timestamp=datetime.now(),
    ))

    result = MultiRoundDialogueResult(
        dialogue_id="D001",
        is_successful=False,
        resolution_rate=0.5,
        total_rounds=1,
        total_turns=2,
        final_verdict="partial",
        final_verdict_reason="部分质疑已回应",
        rounds=[round1],
        evaluations=[],
    )
    result.started_at = datetime.now()
    result.ended_at = datetime.now()

    return result


class TestHTMLReporter:
    """Test cases for HTMLReporter class."""

    def test_reporter_initialization(self):
        """Test reporter can be initialized with default config."""
        reporter = HTMLReporter()
        assert reporter.config is not None
        assert isinstance(reporter.config, HTMLReporterConfig)

    def test_reporter_initialization_with_config(self):
        """Test reporter can be initialized with custom config."""
        config = HTMLReporterConfig(
            include_header=True,
            include_summary=False,
            include_defense=True,
            theme="custom",
        )
        reporter = HTMLReporter(config)
        assert reporter.config.include_header is True
        assert reporter.config.include_summary is False
        assert reporter.config.include_defense is True

    def test_generate_report_basic(
        self,
        sample_medical_record,
        sample_defense_narrative,
        sample_challenge_report,
    ):
        """Test basic report generation without dialogue."""
        reporter = HTMLReporter()
        html = reporter.generate(
            medical_record=sample_medical_record,
            defense_narrative=sample_defense_narrative,
            challenge_report=sample_challenge_report,
        )

        # Check basic structure
        assert "<!DOCTYPE html>" in html
        assert "<html lang=" in html
        assert "病历自辩护与审查报告" in html
        assert "张三" in html
        assert "心内科" in html

    def test_generate_report_with_dialogue(
        self,
        sample_medical_record,
        sample_defense_narrative,
        sample_challenge_report,
        sample_dialogue_result,
    ):
        """Test report generation with dialogue result."""
        reporter = HTMLReporter()
        html = reporter.generate(
            medical_record=sample_medical_record,
            defense_narrative=sample_defense_narrative,
            challenge_report=sample_challenge_report,
            dialogue_result=sample_dialogue_result,
        )

        # Check dialogue section is included
        assert "三轮对话记录" in html
        assert "总轮次" in html
        assert "解决率" in html

    def test_generate_report_to_file(
        self,
        sample_medical_record,
        sample_defense_narrative,
        sample_challenge_report,
        tmp_path,
    ):
        """Test report generation to file."""
        reporter = HTMLReporter()
        output_path = tmp_path / "test_report.html"

        html = reporter.generate(
            medical_record=sample_medical_record,
            defense_narrative=sample_defense_narrative,
            challenge_report=sample_challenge_report,
            output_path=str(output_path),
        )

        # Check file was created
        assert output_path.exists()

        # Check file content matches returned content
        with open(output_path, "r", encoding="utf-8") as f:
            file_content = f.read()
        assert file_content == html

    def test_risk_distribution_display(
        self,
        sample_medical_record,
        sample_defense_narrative,
        sample_challenge_report,
    ):
        """Test risk distribution is properly displayed."""
        reporter = HTMLReporter()
        html = reporter.generate(
            medical_record=sample_medical_record,
            defense_narrative=sample_defense_narrative,
            challenge_report=sample_challenge_report,
        )

        # Check risk distribution is shown
        assert "严重" in html
        assert "高" in html
        assert "critical" in html or "高" in html

    def test_defense_arguments_display(
        self,
        sample_medical_record,
        sample_defense_narrative,
        sample_challenge_report,
    ):
        """Test defense arguments are properly displayed."""
        reporter = HTMLReporter()
        html = reporter.generate(
            medical_record=sample_medical_record,
            defense_narrative=sample_defense_narrative,
            challenge_report=sample_challenge_report,
        )

        # Check defense section
        assert "自辩护报告" in html
        assert "辩护强度" in html
        assert "法律依据" in html
        assert "病历书写基本规范" in html

    def test_challenges_display(
        self,
        sample_medical_record,
        sample_defense_narrative,
        sample_challenge_report,
    ):
        """Test challenges are properly displayed."""
        reporter = HTMLReporter()
        html = reporter.generate(
            medical_record=sample_medical_record,
            defense_narrative=sample_defense_narrative,
            challenge_report=sample_challenge_report,
        )

        # Check challenge section
        assert "质疑点清单" in html
        assert "抢救记录时间超过6小时" in html
        assert "严重" in html
        assert "时效性" in html

    def test_generate_from_analysis_result(
        self,
        sample_medical_record,
        sample_defense_narrative,
        sample_challenge_report,
    ):
        """Test generating report from dict analysis result."""
        reporter = HTMLReporter()

        analysis_result = {
            "medical_record": {
                "patient_id": "P12345",
                "patient_name": "张三",
                "department": "心内科",
            },
            "defense_narrative": sample_defense_narrative.to_dict(),
            "challenge_report": sample_challenge_report.to_dict(),
        }

        html = reporter.generate_from_analysis_result(analysis_result)

        # Check basic structure
        assert "<!DOCTYPE html>" in html
        assert "张三" in html

    def test_helper_methods(self):
        """Test helper methods for labels."""
        reporter = HTMLReporter()

        # Test argument type label
        assert "法律依据" in reporter._get_argument_type_label(ArgumentType.LEGAL_BASIS)
        assert "临床论证" in reporter._get_argument_type_label(ArgumentType.CLINICAL_JUSTIFICATION)

        # Test risk label
        assert "严重" in reporter._get_risk_label(RiskLevel.CRITICAL)
        assert "高风险" in reporter._get_risk_label(RiskLevel.HIGH)

        # Test status label
        assert "待回应" in reporter._get_status_label(ChallengeStatus.OPEN)
        assert "已解决" in reporter._get_status_label(ChallengeStatus.RESOLVED)


class TestHTMLReporterConfig:
    """Test cases for HTMLReporterConfig."""

    def test_default_config(self):
        """Test default configuration values."""
        config = HTMLReporterConfig()

        assert config.include_header is True
        assert config.include_summary is True
        assert config.include_defense is True
        assert config.include_challenges is True
        assert config.include_dialogue is True
        assert config.include_metadata is True
        assert config.include_donate is True
        assert config.theme == "default"

    def test_custom_config(self):
        """Test custom configuration values."""
        config = HTMLReporterConfig(
            include_header=False,
            include_summary=False,
            include_defense=False,
            include_challenges=False,
            include_dialogue=False,
            include_metadata=False,
            include_donate=False,
            theme="minimal",
        )

        assert config.include_header is False
        assert config.include_summary is False
        assert config.include_defense is False
        assert config.include_challenges is False
        assert config.include_dialogue is False
        assert config.include_metadata is False
        assert config.include_donate is False
        assert config.theme == "minimal"