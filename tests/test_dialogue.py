"""Tests for dialogue module."""

import pytest
from datetime import datetime
from unittest.mock import Mock, MagicMock

from llm.base_client import LLMResponse, LLMProvider
from models.challenge import ChallengePoint, ChallengeType, RiskLevel, LegalReference
from generators.defense_argument import DefenseNarrative, DefenseArgument, ArgumentType
from dialogue.dialogue_round import (
    DialogueRound,
    DialogueRole,
    DialogueMessage,
    RoundStatus,
)
from dialogue.single_round_manager import SingleRoundManager
from dialogue.response_evaluator import (
    ResponseEvaluator,
    EvaluationResult,
    PersuasivenessScore,
    PersuasivenessLevel,
)
from prompts.rebuttal_prompt import (
    build_rebuttal_prompt,
    build_simple_rebuttal_prompt,
    extract_rebuttal_from_response,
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
def sample_challenge():
    """Create a sample challenge for testing."""
    return ChallengePoint(
        challenge_id="CH001",
        challenge_type=ChallengeType.COMPLETENESS,
        title="病程记录缺失",
        content="长期医嘱单显示开具了糖尿病饮食，但病程记录中未见饮食医嘱的执行记录和效果评价。",
        risk_level=RiskLevel.HIGH,
        severity_score=0.75,
        legal_references=[
            LegalReference(
                law_name="《病历书写基本规范》",
                article="第二十二条",
                description="医嘱执行记录应当及时、准确记录",
            )
        ],
        evidence_requirements=["饮食医嘱执行单", "护理记录", "血糖监测记录"],
    )


@pytest.fixture
def sample_defense_narrative():
    """Create a sample defense narrative for testing."""
    narrative = DefenseNarrative(
        narrative_id="DN001",
        medical_record_id="MR001",
        total_rules_reviewed=1,
    )
    narrative.summary = """根据《病历书写基本规范》第二十二条，饮食医嘱的执行情况应在护理记录中体现。

本病例实际情况：
1. 饮食医嘱于入院当日开具
2. 护理记录显示入院当日已向患者告知糖尿病饮食要求
3. 营养科会诊记录显示营养师已进行饮食指导
4. 血糖监测记录显示患者空腹血糖在饮食控制后逐渐趋于稳定

因此，饮食医嘱的执行情况已通过护理记录和血糖监测记录得到充分体现。"""
    narrative.overall_strength_score = 0.75
    narrative.compliance_coverage = 1.0

    argument = DefenseArgument(
        argument_id="ARG001",
        rule_id="MCR001",
        argument_type=ArgumentType.LEGAL_BASIS,
        content="根据《病历书写基本规范》第二十二条...",
        strength_score=0.8,
        confidence_level=0.85,
    )
    narrative.add_argument(argument)

    return narrative


@pytest.fixture
def sample_llm_evaluation_response():
    """Sample LLM evaluation response for testing."""
    return """### 一、评估摘要
辩护回复基本有效，能够回应质疑的主要问题。

### 二、有效辩护点（Strengths）
- 引用了《病历书写基本规范》第二十二条作为依据
- 说明了饮食医嘱的执行通过护理记录体现
- 提供了营养科会诊和血糖监测作为辅证

### 三、薄弱环节（Weaknesses）
- 未直接说明为何病程记录中没有饮食执行记录
- 护理记录的具体内容未在辩护中详细列出
- 血糖监测记录的时间节点与饮食医嘱的对应关系不明确

### 四、反驳/追问内容（如有）
针对薄弱环节，提出以下追问：
1. 请提供护理记录中关于饮食医嘱执行的具体记载内容
2. 请说明为何病程记录中没有饮食医嘱执行的相关记录
3. 请补充血糖监测记录与饮食医嘱的时间对应表"""


class TestDialogueRound:
    """Tests for DialogueRound class."""

    def test_initialization(self, sample_challenge):
        """Test dialogue round initialization."""
        round_obj = DialogueRound(
            round_id="R001",
            round_number=1,
            challenge_id=sample_challenge.challenge_id,
            challenge_title=sample_challenge.title,
            challenge_content=sample_challenge.content,
            challenge_type=sample_challenge.challenge_type.value,
            risk_level=sample_challenge.risk_level.value,
        )

        assert round_obj.round_id == "R001"
        assert round_obj.round_number == 1
        assert round_obj.status == RoundStatus.PENDING
        assert len(round_obj.messages) == 0

    def test_add_message(self, sample_challenge):
        """Test adding messages to dialogue round."""
        round_obj = DialogueRound(
            round_id="R001",
            round_number=1,
            challenge_id=sample_challenge.challenge_id,
            challenge_title=sample_challenge.title,
            challenge_content=sample_challenge.content,
            challenge_type=sample_challenge.challenge_type.value,
            risk_level=sample_challenge.risk_level.value,
        )

        # Add inspector message
        msg1 = round_obj.add_message(
            role=DialogueRole.INSPECTOR,
            content="这是质疑内容",
        )
        assert len(round_obj.messages) == 1
        assert msg1.role == DialogueRole.INSPECTOR

        # Add defender message
        msg2 = round_obj.add_message(
            role=DialogueRole.DEFENDER,
            content="这是辩护内容",
        )
        assert len(round_obj.messages) == 2
        assert msg2.role == DialogueRole.DEFENDER
        assert round_obj.status == RoundStatus.IN_PROGRESS

    def test_get_messages_by_role(self, sample_challenge):
        """Test filtering messages by role."""
        round_obj = DialogueRound(
            round_id="R001",
            round_number=1,
            challenge_id=sample_challenge.challenge_id,
            challenge_title=sample_challenge.title,
            challenge_content=sample_challenge.content,
            challenge_type=sample_challenge.challenge_type.value,
            risk_level=sample_challenge.risk_level.value,
        )

        round_obj.add_message(DialogueRole.INSPECTOR, "质疑1")
        round_obj.add_message(DialogueRole.DEFENDER, "辩护1")
        round_obj.add_message(DialogueRole.INSPECTOR, "质疑2")

        inspector_msgs = round_obj.get_inspector_messages()
        defender_msgs = round_obj.get_defender_messages()

        assert len(inspector_msgs) == 2
        assert len(defender_msgs) == 1

    def test_complete_round(self, sample_challenge):
        """Test completing a dialogue round."""
        round_obj = DialogueRound(
            round_id="R001",
            round_number=1,
            challenge_id=sample_challenge.challenge_id,
            challenge_title=sample_challenge.title,
            challenge_content=sample_challenge.content,
            challenge_type=sample_challenge.challenge_type.value,
            risk_level=sample_challenge.risk_level.value,
        )

        round_obj.add_message(DialogueRole.INSPECTOR, "质疑")
        round_obj.add_message(DialogueRole.DEFENDER, "辩护")

        round_obj.complete_round(
            is_resolved=True,
            resolution_notes="质疑已解决",
        )

        assert round_obj.status == RoundStatus.COMPLETED
        assert round_obj.is_resolved is True
        assert round_obj.resolution_notes == "质疑已解决"
        assert round_obj.completed_at is not None

    def test_to_dict_and_from_dict(self, sample_challenge):
        """Test serialization and deserialization."""
        round_obj = DialogueRound(
            round_id="R001",
            round_number=1,
            challenge_id=sample_challenge.challenge_id,
            challenge_title=sample_challenge.title,
            challenge_content=sample_challenge.content,
            challenge_type=sample_challenge.challenge_type.value,
            risk_level=sample_challenge.risk_level.value,
        )
        round_obj.add_message(DialogueRole.INSPECTOR, "测试质疑")

        # Serialize
        data = round_obj.to_dict()
        assert data["round_id"] == "R001"
        assert len(data["messages"]) == 1

        # Deserialize
        restored = DialogueRound.from_dict(data)
        assert restored.round_id == "R001"
        assert len(restored.messages) == 1
        assert restored.messages[0].content == "测试质疑"


class TestResponseEvaluator:
    """Tests for ResponseEvaluator class."""

    def test_initialization(self):
        """Test evaluator initialization."""
        mock_client = MockLLMClient()
        evaluator = ResponseEvaluator(llm_client=mock_client)

        assert evaluator.llm_client is mock_client
        assert evaluator.enable_detailed_evaluation is True

    def test_calculate_base_score_with_good_defense(self, sample_challenge, sample_defense_narrative):
        """Test scoring a well-structured defense."""
        mock_client = MockLLMClient()
        evaluator = ResponseEvaluator(llm_client=mock_client)

        score = evaluator._calculate_base_score(
            content=sample_defense_narrative.summary,
            challenge=sample_challenge,
        )

        assert 0.0 <= score.overall_score <= 1.0
        assert score.evidence_score > 0.0
        assert score.logic_score > 0.0
        assert score.relevance_score > 0.0

    def test_calculate_base_score_with_weak_defense(self, sample_challenge):
        """Test scoring a weak defense."""
        mock_client = MockLLMClient()
        evaluator = ResponseEvaluator(llm_client=mock_client)

        weak_content = "我不知道。"
        score = evaluator._calculate_base_score(
            content=weak_content,
            challenge=sample_challenge,
        )

        assert score.overall_score < 0.5
        assert score.evidence_score < 0.3

    def test_calculate_challenge_strength(self, sample_challenge):
        """Test challenge strength calculation."""
        mock_client = MockLLMClient()
        evaluator = ResponseEvaluator(llm_client=mock_client)

        strength = evaluator._calculate_challenge_strength(sample_challenge)

        assert 0.0 <= strength <= 1.0
        assert strength >= 0.7  # HIGH risk level should give high strength

    def test_evaluate_with_llm_evaluation(
        self,
        sample_challenge,
        sample_defense_narrative,
        sample_llm_evaluation_response,
    ):
        """Test evaluation with LLM-based detailed evaluation."""
        mock_client = MockLLMClient(response_content=sample_llm_evaluation_response)
        evaluator = ResponseEvaluator(llm_client=mock_client)

        result = evaluator.evaluate(
            challenge=sample_challenge,
            defense_response=sample_defense_narrative.summary,
        )

        assert isinstance(result, EvaluationResult)
        assert result.challenge_id == sample_challenge.challenge_id
        assert result.defense_score.overall_score > 0.0
        assert len(result.strengths) > 0
        assert len(result.weaknesses) > 0
        assert result.verdict != ""

    def test_evaluate_without_llm(self, sample_challenge, sample_defense_narrative):
        """Test evaluation without LLM (heuristic only)."""
        mock_client = MockLLMClient(should_fail=True)
        evaluator = ResponseEvaluator(
            llm_client=mock_client,
            enable_detailed_evaluation=False,
        )

        result = evaluator.evaluate(
            challenge=sample_challenge,
            defense_response=sample_defense_narrative.summary,
        )

        assert isinstance(result, EvaluationResult)
        assert result.verdict != ""  # Should still determine verdict from scores
        assert result.llm_evaluation is None

    def test_determine_verdict_resolved(self):
        """Test verdict determination when defense is strong."""
        mock_client = MockLLMClient()
        evaluator = ResponseEvaluator(llm_client=mock_client)

        strong_defense = PersuasivenessScore(
            overall_score=0.9,
            level=PersuasivenessLevel.VERY_STRONG,
            strength_count=5,
            weakness_count=1,
            evidence_score=0.9,
            logic_score=0.8,
            relevance_score=0.85,
        )

        verdict, reason = evaluator._determine_verdict(
            defense_score=strong_defense,
            challenge_strength=0.6,
        )

        assert verdict == "resolved"

    def test_determine_verdict_unresolved(self):
        """Test verdict determination when defense is weak."""
        mock_client = MockLLMClient()
        evaluator = ResponseEvaluator(llm_client=mock_client)

        weak_defense = PersuasivenessScore(
            overall_score=0.3,
            level=PersuasivenessLevel.WEAK,
            strength_count=1,
            weakness_count=4,
            evidence_score=0.2,
            logic_score=0.3,
            relevance_score=0.3,
        )

        verdict, reason = evaluator._determine_verdict(
            defense_score=weak_defense,
            challenge_strength=0.8,
        )

        assert verdict == "unresolved"


class TestSingleRoundManager:
    """Tests for SingleRoundManager class."""

    def test_initialization(self):
        """Test manager initialization."""
        mock_client = MockLLMClient()
        manager = SingleRoundManager(llm_client=mock_client)

        assert manager.llm_client is mock_client
        assert manager.enable_rebuttal is True
        assert manager.evaluator is not None

    def test_start_round(self, sample_challenge):
        """Test starting a new dialogue round."""
        mock_client = MockLLMClient()
        manager = SingleRoundManager(llm_client=mock_client)

        dialogue_round = manager.start_round(
            challenge=sample_challenge,
            round_number=1,
        )

        assert isinstance(dialogue_round, DialogueRound)
        assert dialogue_round.round_number == 1
        assert dialogue_round.challenge_id == sample_challenge.challenge_id
        assert len(dialogue_round.messages) == 1
        assert dialogue_round.messages[0].role == DialogueRole.INSPECTOR

    def test_process_defense(
        self,
        sample_challenge,
        sample_defense_narrative,
    ):
        """Test processing defense response."""
        mock_client = MockLLMClient()
        manager = SingleRoundManager(llm_client=mock_client)

        # Start round
        dialogue_round = manager.start_round(
            challenge=sample_challenge,
            round_number=1,
        )

        # Process defense
        updated_round, evaluation = manager.process_defense(
            dialogue_round=dialogue_round,
            defense_narrative=sample_defense_narrative,
        )

        assert len(updated_round.messages) == 2  # Initial + defense
        assert updated_round.messages[-1].role == DialogueRole.DEFENDER
        assert isinstance(evaluation, EvaluationResult)
        assert evaluation.defense_score.overall_score > 0.0

    def test_conclude_round(
        self,
        sample_challenge,
        sample_defense_narrative,
    ):
        """Test concluding a dialogue round."""
        mock_client = MockLLMClient()
        evaluator = ResponseEvaluator(
            llm_client=mock_client,
            enable_detailed_evaluation=False,
        )
        manager = SingleRoundManager(
            llm_client=mock_client,
            evaluator=evaluator,
            enable_rebuttal=False,
        )

        # Start and process
        dialogue_round = manager.start_round(challenge=sample_challenge)
        _, evaluation = manager.process_defense(
            dialogue_round=dialogue_round,
            defense_narrative=sample_defense_narrative,
        )

        # Conclude
        concluded = manager.conclude_round(
            dialogue_round=dialogue_round,
            evaluation=evaluation,
        )

        assert concluded.status == RoundStatus.COMPLETED
        assert concluded.is_resolved in [True, False]


class TestRebuttalPrompts:
    """Tests for rebuttal prompt functions."""

    def test_build_rebuttal_prompt(self):
        """Test building rebuttal prompt."""
        prompt = build_rebuttal_prompt(
            original_challenge="这是原始质疑内容",
            defense_response="这是辩护回复",
            challenge_type="完整性",
            risk_level="high",
            legal_basis="《病历书写基本规范》第七条",
        )

        assert "原始质疑" in prompt
        assert "医方辩护回复" in prompt
        assert "完整性" in prompt
        assert "high" in prompt
        assert "《病历书写基本规范》第七条" in prompt

    def test_build_simple_rebuttal_prompt(self):
        """Test building simple rebuttal prompt."""
        prompt = build_simple_rebuttal_prompt(
            challenge_content="质疑内容",
            defense_content="辩护回复",
        )

        assert "质疑内容" in prompt
        assert "辩护回复" in prompt

    def test_extract_rebuttal_from_response(self, sample_llm_evaluation_response):
        """Test extracting rebuttal from LLM response."""
        result = extract_rebuttal_from_response(sample_llm_evaluation_response)

        assert "full_text" in result
        assert len(result["strengths"]) > 0
        assert len(result["weaknesses"]) > 0
        assert result["rebuttal_content"] != ""


class TestDialogueMessage:
    """Tests for DialogueMessage class."""

    def test_to_dict(self):
        """Test message serialization."""
        msg = DialogueMessage(
            role=DialogueRole.DEFENDER,
            content="测试内容",
            metadata={"key": "value"},
        )

        data = msg.to_dict()

        assert data["role"] == "defender"
        assert data["content"] == "测试内容"
        assert data["metadata"]["key"] == "value"
        assert "timestamp" in data


class TestPersuasivenessScore:
    """Tests for PersuasivenessScore."""

    def test_to_dict(self):
        """Test score serialization."""
        score = PersuasivenessScore(
            overall_score=0.75,
            level=PersuasivenessLevel.STRONG,
            strength_count=3,
            weakness_count=1,
            evidence_score=0.8,
            logic_score=0.7,
            relevance_score=0.75,
        )

        data = score.to_dict()

        assert data["overall_score"] == 0.75
        assert data["level"] == "strong"
        assert data["strength_count"] == 3
        assert data["weakness_count"] == 1


class TestEvaluationResult:
    """Tests for EvaluationResult."""

    def test_to_dict(self, sample_challenge, sample_defense_narrative):
        """Test evaluation result serialization."""
        defense_score = PersuasivenessScore(
            overall_score=0.7,
            level=PersuasivenessLevel.STRONG,
            strength_count=3,
            weakness_count=1,
            evidence_score=0.7,
            logic_score=0.7,
            relevance_score=0.7,
        )

        rebuttal_score = PersuasivenessScore(
            overall_score=0.6,
            level=PersuasivenessLevel.MODERATE,
            strength_count=2,
            weakness_count=2,
            evidence_score=0.6,
            logic_score=0.6,
            relevance_score=0.6,
        )

        result = EvaluationResult(
            challenge_id=sample_challenge.challenge_id,
            challenge_content=sample_challenge.content,
            defense_response=sample_defense_narrative.summary,
            defense_score=defense_score,
            challenge_strength=0.7,
            rebuttal_score=rebuttal_score,
            strengths=["引用了法规依据"],
            weaknesses=["证据不够充分"],
            rebuttal_content="追问内容",
            verdict="partial",
            verdict_reason="基本回应但有不足",
        )

        data = result.to_dict()

        assert data["challenge_id"] == sample_challenge.challenge_id
        assert data["defense_score"]["overall_score"] == 0.7
        assert data["verdict"] == "partial"
        assert "evaluated_at" in data