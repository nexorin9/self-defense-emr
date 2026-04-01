"""Tests for self-defense generation module."""

import pytest
from datetime import datetime
from unittest.mock import Mock, MagicMock

from llm.base_client import LLMResponse, LLMProvider
from models.medical_record import MedicalRecord, Diagnosis, DiagnosisType, Medication
from generators.self_defense_generator import (
    SelfDefenseGenerator,
    BatchSelfDefenseGenerator,
)
from generators.defense_argument import DefenseNarrative, DefenseArgument, ArgumentType, LegalBasis
from generators.defense_strength import (
    score_argument_strength,
    score_narrative_strength,
    interpret_strength_score,
    generate_strength_report,
)


class MockLLMClient:
    """Mock LLM client for testing."""

    def __init__(self, response_content: str = "", should_fail: bool = False):
        """Initialize mock client.

        Args:
            response_content: Content to return in response
            should_fail: Whether to return error response
        """
        self.response_content = response_content
        self.should_fail = should_fail
        self.generate_call_count = 0

    def generate(
        self,
        prompt: str,
        system_prompt: str = None,
        **kwargs
    ) -> LLMResponse:
        """Generate mock response."""
        self.generate_call_count += 1

        if self.should_fail:
            return LLMResponse(
                content="",
                raw_response=None,
                model="mock",
                provider=LLMProvider.ANTHROPIC,
                error="Mock error",
            )

        return LLMResponse(
            content=self.response_content,
            raw_response={"mock": True},
            model="mock-model",
            provider=LLMProvider.ANTHROPIC,
            usage={"input_tokens": 100, "output_tokens": 200},
            latency_ms=100.0,
        )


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
        chief_complaint="胸闷、心悸3天",
    )
    record.diagnoses = [
        Diagnosis(
            name="冠心病 急性心肌梗死",
            code="I21.001",
            diagnosis_type=DiagnosisType.PRIMARY,
        ),
    ]
    record.medications = [
        Medication(
            name="阿司匹林肠溶片",
            dosage="100mg",
            route="口服",
            frequency="每日一次",
        ),
        Medication(
            name="硫酸氢氯吡格雷片",
            dosage="75mg",
            route="口服",
            frequency="每日一次",
        ),
    ]
    record.raw_text = """
    主诉：胸闷、心悸3天
    现病史：患者3天前无明显诱因出现胸闷、心悸，呈持续性，
    伴大汗淋漓，无恶心呕吐，无发热咳嗽。
    既往史：高血压病史10年，糖尿病史5年。
    """
    return record


@pytest.fixture
def sample_compliance_rules():
    """Create sample compliance rules for testing."""
    return [
        {
            "id": "MCR001",
            "category": "病历基本规范",
            "title": "病历内容客观性",
            "description": "病历内容应当客观描述诊疗过程，不得伪造、篡改",
            "risk_level": "critical",
            "legal_basis": "《病历书写基本规范》第六条",
        },
        {
            "id": "MCR004",
            "category": "诊断与医嘱",
            "title": "医嘱开具规范性",
            "description": "医嘱应依据诊断和病情开具，用药应符合说明书和指南",
            "risk_level": "high",
            "legal_basis": "《处方管理办法》及药品说明书",
        },
    ]


@pytest.fixture
def sample_defense_response():
    """Sample LLM defense response for testing."""
    return """## 一、合规要点总结

本病历在以下方面符合规范要求：

1. 病历内容客观真实，如实记录患者主诉和检查结果
2. 医嘱开具依据诊断，符合药品说明书和临床指南要求

## 二、规则依据说明

### 规则MCR001 - 病历内容客观性
根据《病历书写基本规范》第六条，病历内容应当客观描述诊疗过程。
本病历：
- 主诉记录患者原话"胸闷、心悸3天"，为患者主诉内容
- 现病史如实记录发病经过和伴随症状
- 既往史记录高血压、糖尿病病史，供鉴别诊断参考

### 规则MCR004 - 医嘱开具规范性
根据《处方管理办法》，医嘱应依据诊断开具。
本病历：
- 阿司匹林100mg每日一次：为冠心病二级预防标准剂量
- 氯吡格雷75mg每日一次：符合急性心肌梗死抗血小板治疗方案
- 用药与诊断"冠心病 急性心肌梗死"相符

## 三、特殊情况说明
无特殊需要说明的情况。

## 四、持续改进措施
如有任何不足，将持续改进病历书写质量。
"""


class TestSelfDefenseGenerator:
    """Tests for SelfDefenseGenerator class."""

    def test_initialization(self):
        """Test generator initialization."""
        mock_client = MockLLMClient()
        generator = SelfDefenseGenerator(llm_client=mock_client)

        assert generator.llm_client is mock_client
        assert generator.enable_structured_output is True

    def test_generate_defense_narrative(
        self,
        sample_medical_record,
        sample_compliance_rules,
        sample_defense_response,
    ):
        """Test generating a complete defense narrative."""
        mock_client = MockLLMClient(response_content=sample_defense_response)
        generator = SelfDefenseGenerator(llm_client=mock_client)

        narrative = generator.generate(
            medical_record=sample_medical_record,
            compliance_rules=sample_compliance_rules,
        )

        assert isinstance(narrative, DefenseNarrative)
        assert narrative.summary == sample_defense_response
        assert narrative.total_rules_reviewed == len(sample_compliance_rules)
        assert len(narrative.arguments) > 0
        assert narrative.overall_strength_score > 0

    def test_generate_with_challenges(
        self,
        sample_medical_record,
        sample_compliance_rules,
        sample_defense_response,
    ):
        """Test generating defense with specific challenges."""
        mock_client = MockLLMClient(response_content=sample_defense_response)
        generator = SelfDefenseGenerator(llm_client=mock_client)

        challenges = ["用药剂量是否符合指南要求？"]
        narrative = generator.generate(
            medical_record=sample_medical_record,
            compliance_rules=sample_compliance_rules,
            challenge_points=challenges,
        )

        assert isinstance(narrative, DefenseNarrative)
        assert len(narrative.arguments) > 0
        assert narrative.arguments[0].addressed_challenge is not None

    def test_generate_handles_error(self, sample_medical_record, sample_compliance_rules):
        """Test handling of LLM generation errors."""
        mock_client = MockLLMClient(should_fail=True)
        generator = SelfDefenseGenerator(llm_client=mock_client)

        narrative = generator.generate(
            medical_record=sample_medical_record,
            compliance_rules=sample_compliance_rules,
        )

        assert isinstance(narrative, DefenseNarrative)
        assert narrative.summary.startswith("生成失败")
        assert "LLM调用失败" in narrative.unaddressed_gaps

    def test_summarize_medical_record(self, sample_medical_record):
        """Test medical record summarization."""
        mock_client = MockLLMClient()
        generator = SelfDefenseGenerator(llm_client=mock_client)

        summary = generator._summarize_medical_record(sample_medical_record)

        assert "张三" in summary
        assert "心内科" in summary
        assert "冠心病" in summary
        assert "阿司匹林" in summary


class TestDefenseStrength:
    """Tests for defense strength scoring."""

    def test_score_argument_with_legal_basis(self):
        """Test scoring argument with legal basis."""
        argument = DefenseArgument(
            argument_id="test1",
            rule_id="MCR001",
            argument_type=ArgumentType.LEGAL_BASIS,
            content="根据《病历书写基本规范》第六条，本病历内容客观真实。",
            legal_basis=[
                LegalBasis(law_name="《病历书写基本规范》", article="第六条", description="")
            ],
            evidences=[],
        )

        score = score_argument_strength(argument)
        assert 0.0 <= score <= 1.0

    def test_score_argument_without_support(self):
        """Test scoring argument without supporting evidence."""
        argument = DefenseArgument(
            argument_id="test2",
            rule_id="MCR002",
            argument_type=ArgumentType.SPECIAL_CIRCUMSTANCES,
            content="情况特殊。",
        )

        score = score_argument_strength(argument)
        assert 0.0 <= score <= 1.0

    def test_interpret_strength_score(self):
        """Test strength score interpretation."""
        level, desc = interpret_strength_score(0.85)
        assert level == "强"
        assert "充分" in desc

        level, desc = interpret_strength_score(0.5)
        assert level == "弱"

    def test_generate_strength_report(self, sample_medical_record, sample_compliance_rules, sample_defense_response):
        """Test generating detailed strength report."""
        mock_client = MockLLMClient(response_content=sample_defense_response)
        generator = SelfDefenseGenerator(llm_client=mock_client)

        narrative = generator.generate(
            medical_record=sample_medical_record,
            compliance_rules=sample_compliance_rules,
        )

        report = generate_strength_report(narrative)

        assert report.overall_score > 0
        assert report.level in ["强", "中等", "弱", "很弱"]
        assert "factor_scores" in report.to_dict()


class TestBatchSelfDefenseGenerator:
    """Tests for batch self-defense generation."""

    def test_batch_generation(self, sample_compliance_rules, sample_defense_response):
        """Test batch processing of multiple records."""
        mock_client = MockLLMClient(response_content=sample_defense_response)
        generator = SelfDefenseGenerator(llm_client=mock_client)
        batch_generator = BatchSelfDefenseGenerator(generator)

        records = [
            MedicalRecord(patient_id=f"P{i:03d}", patient_name=f"患者{i}")
            for i in range(3)
        ]

        narratives = batch_generator.generate_batch(
            records=records,
            compliance_rules=sample_compliance_rules,
        )

        assert len(narratives) == 3
        assert all(isinstance(n, DefenseNarrative) for n in narratives)


class TestDefenseArgument:
    """Tests for DefenseArgument class."""

    def test_argument_to_dict(self):
        """Test argument serialization."""
        argument = DefenseArgument(
            argument_id="test1",
            rule_id="MCR001",
            argument_type=ArgumentType.LEGAL_BASIS,
            content="Test content",
            strength_score=0.75,
            confidence_level=0.8,
        )

        result = argument.to_dict()

        assert result["argument_id"] == "test1"
        assert result["rule_id"] == "MCR001"
        assert result["strength_score"] == 0.75


class TestDefenseNarrative:
    """Tests for DefenseNarrative class."""

    def test_narrative_add_argument(self):
        """Test adding arguments to narrative."""
        narrative = DefenseNarrative(narrative_id="test1")

        argument = DefenseArgument(
            argument_id="arg1",
            rule_id="MCR001",
            argument_type=ArgumentType.LEGAL_BASIS,
            content="Test",
        )
        narrative.add_argument(argument)

        assert len(narrative.arguments) == 1
        assert narrative.total_arguments_generated == 1

    def test_get_arguments_by_type(self):
        """Test filtering arguments by type."""
        narrative = DefenseNarrative(narrative_id="test1")

        narrative.add_argument(DefenseArgument(
            argument_id="1", rule_id="R1",
            argument_type=ArgumentType.LEGAL_BASIS, content="A"
        ))
        narrative.add_argument(DefenseArgument(
            argument_id="2", rule_id="R2",
            argument_type=ArgumentType.CLINICAL_JUSTIFICATION, content="B"
        ))

        legal_args = narrative.get_arguments_by_type(ArgumentType.LEGAL_BASIS)
        assert len(legal_args) == 1
