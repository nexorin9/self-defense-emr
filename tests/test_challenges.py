"""Tests for challenge generator module."""

import pytest
from unittest.mock import MagicMock, patch

from models.challenge import (
    ChallengePoint,
    ChallengeReport,
    ChallengeType,
    RiskLevel,
    ChallengeStatus,
    LegalReference,
)
from models.medical_record import MedicalRecord, Diagnosis, DiagnosisType
from generators.challenge_generator import ChallengeGenerator, BatchChallengeGenerator
from generators.challenge_prioritizer import ChallengePrioritizer, summarize_challenge_distribution
from llm.base_client import LLMResponse, LLMProvider


class TestChallengeGenerator:
    """Test suite for ChallengeGenerator."""

    @pytest.fixture
    def mock_llm_client(self):
        """Create a mock LLM client."""
        client = MagicMock()
        client.generate.return_value = LLMResponse(
            content="""### 质疑点1：病历记录时效性质疑
- **类型**：时效性
- **风险等级**：high
- **具体质疑**：根据《病历书写基本规范》，入院记录应在24小时内完成。病历显示入院记录于入院后48小时完成，请问延迟原因是什么？
- **法规依据**：《病历书写基本规范》第六条
- **需要补充**：延迟记录的客观原因说明

### 质疑点2：诊断依据不充分质疑
- **类型**：合理性
- **风险等级**：medium
- **具体质疑**：主要诊断"急性心肌梗死"的诊断依据不充分，仅有心电图ST段改变，缺乏心肌酶学检查结果支持。
- **法规依据**：《病历书写基本规范》第二十二条
- **需要补充**：心肌酶检查报告或说明检查时机""",
            raw_response={},
            model="test",
            provider=LLMProvider.ANTHROPIC,
        )
        return client

    @pytest.fixture
    def sample_challenge_templates(self):
        """Sample challenge templates."""
        return [
            {
                "id": "CHAL001",
                "type": "时效性质疑",
                "title": "病历记录时效性质疑",
                "risk_level": "medium",
            },
            {
                "id": "CHAL002",
                "type": "完整性质疑",
                "title": "知情同意书缺失质疑",
                "risk_level": "high",
            },
        ]

    @pytest.fixture
    def sample_medical_record(self):
        """Create a sample medical record."""
        record = MedicalRecord(
            patient_id="P001",
            patient_name="张三",
            gender="男",
            age=65,
            department="心内科",
            admission_date=None,
            chief_complaint="胸痛2小时",
        )
        record.diagnoses = [
            Diagnosis(
                name="急性心肌梗死",
                code="I21.900",
                diagnosis_type=DiagnosisType.PRIMARY,
            )
        ]
        return record

    @pytest.fixture
    def sample_compliance_rules(self):
        """Sample compliance rules."""
        return [
            {
                "id": "ACC002",
                "title": "病历书写基本规范",
                "risk_level": "high",
                "legal_basis": "《病历书写基本规范》卫医政发〔2010〕11号",
                "description": "病历书写应当客观、真实、准确、及时、完整、规范",
            }
        ]

    def test_challenge_generator_initialization(self, mock_llm_client, sample_challenge_templates):
        """Test ChallengeGenerator initialization."""
        generator = ChallengeGenerator(
            llm_client=mock_llm_client,
            challenge_templates=sample_challenge_templates,
        )
        assert generator.llm_client is mock_llm_client
        assert generator.challenge_templates == sample_challenge_templates

    def test_generate_returns_challenge_report(
        self,
        mock_llm_client,
        sample_challenge_templates,
        sample_medical_record,
        sample_compliance_rules,
    ):
        """Test that generate returns a valid ChallengeReport."""
        generator = ChallengeGenerator(
            llm_client=mock_llm_client,
            challenge_templates=sample_challenge_templates,
        )

        report = generator.generate(
            medical_record=sample_medical_record,
            compliance_rules=sample_compliance_rules,
        )

        assert isinstance(report, ChallengeReport)
        assert report.medical_record_id == "P001"
        assert report.total_challenges >= 0

    def test_generate_with_self_defense(
        self,
        mock_llm_client,
        sample_challenge_templates,
        sample_medical_record,
        sample_compliance_rules,
    ):
        """Test generate with self-defense content."""
        generator = ChallengeGenerator(
            llm_client=mock_llm_client,
            challenge_templates=sample_challenge_templates,
        )

        self_defense = "我已于48小时内完成入院记录，因患者急性发作需要优先处理。"

        report = generator.generate(
            medical_record=sample_medical_record,
            compliance_rules=sample_compliance_rules,
            self_defense_content=self_defense,
        )

        assert isinstance(report, ChallengeReport)

    def test_generate_handles_llm_error(
        self,
        sample_challenge_templates,
        sample_medical_record,
        sample_compliance_rules,
    ):
        """Test that generate handles LLM errors gracefully."""
        mock_client = MagicMock()
        mock_client.generate.return_value = LLMResponse(
            content="",
            raw_response={},
            model="test",
            provider=LLMProvider.ANTHROPIC,
            error="API rate limit exceeded",
        )

        generator = ChallengeGenerator(
            llm_client=mock_client,
            challenge_templates=sample_challenge_templates,
        )

        report = generator.generate(
            medical_record=sample_medical_record,
            compliance_rules=sample_compliance_rules,
        )

        assert len(report.compliance_gaps) > 0
        assert "生成失败" in report.compliance_gaps[0]


class TestChallengePrioritizer:
    """Test suite for ChallengePrioritizer."""

    @pytest.fixture
    def sample_challenge_report(self):
        """Create a sample challenge report with various challenges."""
        report = ChallengeReport(report_id="R001")

        challenges = [
            ChallengePoint(
                challenge_id="C1",
                challenge_type=ChallengeType.TIMELINESS,
                title="Test 1",
                content="Test challenge 1",
                risk_level=RiskLevel.LOW,
                severity_score=0.3,
            ),
            ChallengePoint(
                challenge_id="C2",
                challenge_type=ChallengeType.COMPLETENESS,
                title="Test 2",
                content="Test challenge 2",
                risk_level=RiskLevel.HIGH,
                severity_score=0.8,
            ),
            ChallengePoint(
                challenge_id="C3",
                challenge_type=ChallengeType.CRITICAL_VALUE,
                title="Test 3",
                content="Test challenge 3",
                risk_level=RiskLevel.CRITICAL,
                severity_score=0.95,
            ),
            ChallengePoint(
                challenge_id="C4",
                challenge_type=ChallengeType.CONSISTENCY,
                title="Test 4",
                content="Test challenge 4",
                risk_level=RiskLevel.MEDIUM,
                severity_score=0.5,
            ),
        ]

        for challenge in challenges:
            report.add_challenge(challenge)

        return report

    def test_prioritize_orders_by_risk(self, sample_challenge_report):
        """Test that prioritize orders challenges by risk level."""
        prioritizer = ChallengePrioritizer()
        prioritized = prioritizer.prioritize(sample_challenge_report)

        assert prioritized[0].risk_level == RiskLevel.CRITICAL
        assert prioritized[1].risk_level == RiskLevel.HIGH
        assert prioritized[2].risk_level == RiskLevel.MEDIUM
        assert prioritized[3].risk_level == RiskLevel.LOW

    def test_filter_by_risk(self, sample_challenge_report):
        """Test filtering by risk level."""
        prioritizer = ChallengePrioritizer()
        high_risk = prioritizer.filter_by_risk(
            sample_challenge_report,
            min_risk=RiskLevel.HIGH,
        )

        assert len(high_risk) == 2
        assert all(c.risk_level in [RiskLevel.CRITICAL, RiskLevel.HIGH] for c in high_risk)

    def test_filter_by_type(self, sample_challenge_report):
        """Test filtering by challenge type."""
        prioritizer = ChallengePrioritizer()
        filtered = prioritizer.filter_by_type(
            sample_challenge_report,
            [ChallengeType.CRITICAL_VALUE],
        )

        assert len(filtered) == 1
        assert filtered[0].challenge_type == ChallengeType.CRITICAL_VALUE

    def test_get_top_n(self, sample_challenge_report):
        """Test getting top N challenges."""
        prioritizer = ChallengePrioritizer()
        top_2 = prioritizer.get_top_n(sample_challenge_report, n=2)

        assert len(top_2) == 2
        assert top_2[0].risk_level == RiskLevel.CRITICAL
        assert top_2[1].risk_level == RiskLevel.HIGH

    def test_group_by_risk(self, sample_challenge_report):
        """Test grouping challenges by risk level."""
        prioritizer = ChallengePrioritizer()
        grouped = prioritizer.group_by_risk(sample_challenge_report)

        assert len(grouped[RiskLevel.CRITICAL]) == 1
        assert len(grouped[RiskLevel.HIGH]) == 1
        assert len(grouped[RiskLevel.MEDIUM]) == 1
        assert len(grouped[RiskLevel.LOW]) == 1

    def test_group_by_type(self, sample_challenge_report):
        """Test grouping challenges by type."""
        prioritizer = ChallengePrioritizer()
        grouped = prioritizer.group_by_type(sample_challenge_report)

        assert len(grouped[ChallengeType.CRITICAL_VALUE]) == 1
        assert len(grouped[ChallengeType.TIMELINESS]) == 1
        assert len(grouped[ChallengeType.COMPLETENESS]) == 1
        assert len(grouped[ChallengeType.CONSISTENCY]) == 1

    def test_calculate_defense_priority(self):
        """Test defense priority calculation."""
        prioritizer = ChallengePrioritizer()

        challenge = ChallengePoint(
            challenge_id="C1",
            challenge_type=ChallengeType.TIMELINESS,
            title="Test",
            content="Test",
            risk_level=RiskLevel.HIGH,
            severity_score=0.8,
        )

        # Without defense
        priority_no_defense = prioritizer.calculate_defense_priority(
            challenge, has_defense=False
        )

        # With weak defense
        priority_weak_defense = prioritizer.calculate_defense_priority(
            challenge, has_defense=True, defense_strength=0.3
        )

        # With strong defense
        priority_strong_defense = prioritizer.calculate_defense_priority(
            challenge, has_defense=True, defense_strength=0.9
        )

        # Priority should be highest without defense
        assert priority_no_defense > priority_weak_defense
        assert priority_no_defense > priority_strong_defense

    def test_get_defense_priority_list(self, sample_challenge_report):
        """Test getting defense priority list."""
        prioritizer = ChallengePrioritizer()

        existing_defenses = {
            "C1": (True, 0.9),  # Low risk, strong defense
            "C2": (False, 0.0),  # High risk, no defense
        }

        priority_list = prioritizer.get_defense_priority_list(
            sample_challenge_report, existing_defenses
        )

        # C3 (CRITICAL risk + critical_type) should be first due to highest base priority
        # C2 (HIGH risk) is second
        # C1 (LOW risk + strong defense) is third
        assert priority_list[0][0].challenge_id == "C3"
        assert priority_list[1][0].challenge_id == "C2"


class TestChallengeModel:
    """Test suite for challenge data models."""

    def test_challenge_point_to_dict(self):
        """Test ChallengePoint serialization."""
        challenge = ChallengePoint(
            challenge_id="C001",
            challenge_type=ChallengeType.TIMELINESS,
            title="Test Challenge",
            content="Test content",
            risk_level=RiskLevel.HIGH,
            severity_score=0.8,
            legal_references=[
                LegalReference(
                    law_name="《病历书写基本规范》",
                    article="第六条",
                    description="入院记录时限要求",
                )
            ],
            related_rules=["ACC001", "ACC002"],
        )

        result = challenge.to_dict()

        assert result["challenge_id"] == "C001"
        assert result["challenge_type"] == "timeliness"
        assert result["title"] == "Test Challenge"
        assert result["risk_level"] == "high"
        assert len(result["legal_references"]) == 1

    def test_challenge_report_add_challenge(self):
        """Test ChallengeReport add_challenge updates counts."""
        report = ChallengeReport(report_id="R001")

        challenge = ChallengePoint(
            challenge_id="C001",
            challenge_type=ChallengeType.TIMELINESS,
            title="Test",
            content="Test",
            risk_level=RiskLevel.HIGH,
            severity_score=0.7,
        )

        report.add_challenge(challenge)

        assert report.total_challenges == 1
        assert report.high_count == 1

    def test_challenge_report_calculate_overall_risk(self):
        """Test ChallengeReport overall risk calculation."""
        report = ChallengeReport(report_id="R001")

        for risk_level in [RiskLevel.CRITICAL, RiskLevel.HIGH, RiskLevel.MEDIUM, RiskLevel.LOW]:
            challenge = ChallengePoint(
                challenge_id=f"C_{risk_level.value}",
                challenge_type=ChallengeType.OTHER,
                title="Test",
                content="Test",
                risk_level=risk_level,
                severity_score=0.5,
            )
            report.add_challenge(challenge)

        overall_risk = report.calculate_overall_risk()

        # Should be weighted average
        assert 0.0 < overall_risk < 1.0
        assert report.overall_risk_score == overall_risk

    def test_challenge_report_get_by_risk(self):
        """Test ChallengeReport get_challenges_by_risk."""
        report = ChallengeReport(report_id="R001")

        for risk_level in [RiskLevel.HIGH, RiskLevel.HIGH, RiskLevel.MEDIUM]:
            challenge = ChallengePoint(
                challenge_id=f"C_{risk_level.value}_{id(risk_level)}",
                challenge_type=ChallengeType.OTHER,
                title="Test",
                content="Test",
                risk_level=risk_level,
                severity_score=0.5,
            )
            report.add_challenge(challenge)

        high_challenges = report.get_challenges_by_risk(RiskLevel.HIGH)
        assert len(high_challenges) == 2


class TestSummarizeDistribution:
    """Test suite for challenge distribution summary."""

    def test_summarize_challenge_distribution(self):
        """Test summarizing challenge distribution."""
        report = ChallengeReport(report_id="R001")

        for risk_level in [RiskLevel.CRITICAL, RiskLevel.HIGH, RiskLevel.HIGH, RiskLevel.MEDIUM]:
            challenge = ChallengePoint(
                challenge_id=f"C_{risk_level.value}_{id(risk_level)}",
                challenge_type=ChallengeType.OTHER,
                title="Test",
                content="Test",
                risk_level=risk_level,
                severity_score=0.5,
            )
            report.add_challenge(challenge)

        summary = summarize_challenge_distribution(report)

        assert summary["total"] == 4
        assert summary["by_risk"]["critical"] == 1
        assert summary["by_risk"]["high"] == 2
        assert summary["by_risk"]["medium"] == 1
        assert summary["by_risk"]["low"] == 0