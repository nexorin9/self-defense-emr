"""Tests for multi-round dialogue management."""

import pytest
from datetime import datetime
from unittest.mock import Mock, MagicMock

from llm.base_client import LLMResponse, LLMProvider
from models.challenge import ChallengePoint, ChallengeType, RiskLevel, LegalReference
from generators.defense_argument import DefenseNarrative, DefenseArgument, ArgumentType

from dialogue.dialogue_state import (
    DialogueState,
    DialoguePhase,
    DialogueTurn,
    DialogueStateMachine,
)
from dialogue.dialogue_history import (
    DialogueSessionHistory,
    DialogueHistoryManager,
    ChallengeDialogueHistory,
    DialogueTurnRecord,
)
from dialogue.depth_controller import (
    DepthController,
    DepthConfig,
    DepthStrategy,
    AdaptiveDepthController,
)
from dialogue.max_rounds_enforcer import (
    MaxRoundsEnforcer,
    RoundLimitConfig,
    EnforcementResult,
    RoundRecord,
)
from dialogue.multi_round_manager import (
    MultiRoundManager,
    MultiRoundDialogueResult,
    MultiRoundManagerFactory,
)


class MockLLMClient:
    """Mock LLM client for testing."""

    def __init__(self, response_content: str = "", should_fail: bool = False):
        """Initialize mock client."""
        self.response_content = response_content
        self.should_fail = should_fail
        self.generate_call_count = 0

    def generate(self, prompt: str, system_prompt: str = None, **kwargs) -> LLMResponse:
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
def sample_challenges():
    """Create sample challenges for testing."""
    return [
        ChallengePoint(
            challenge_id="CH001",
            challenge_type=ChallengeType.COMPLETENESS,
            title="病程记录缺失",
            content="长期医嘱单显示开具了糖尿病饮食，但病程记录中未见饮食医嘱的执行记录。",
            risk_level=RiskLevel.HIGH,
            severity_score=0.75,
        ),
        ChallengePoint(
            challenge_id="CH002",
            challenge_type=ChallengeType.TIMELINESS,
            title="知情同意书签署延迟",
            content="手术知情同意书签署时间为术后，不符合术前签署要求。",
            risk_level=RiskLevel.CRITICAL,
            severity_score=0.9,
        ),
    ]


@pytest.fixture
def sample_defense_narrative():
    """Create sample defense narrative."""
    narrative = DefenseNarrative(
        narrative_id="DN001",
        medical_record_id="MR001",
        total_rules_reviewed=1,
    )
    narrative.summary = """根据《病历书写基本规范》，饮食医嘱的执行情况已在护理记录中体现。

实际情况：
1. 饮食医嘱于入院当日开具
2. 护理记录显示已向患者告知饮食要求
3. 血糖监测记录显示饮食控制有效

因此，饮食医嘱的执行情况已得到充分记录。"""
    narrative.overall_strength_score = 0.75
    narrative.compliance_coverage = 1.0

    argument = DefenseArgument(
        argument_id="ARG001",
        rule_id="MCR001",
        argument_type=ArgumentType.LEGAL_BASIS,
        content="根据《病历书写基本规范》...",
        strength_score=0.8,
        confidence_level=0.85,
    )
    narrative.add_argument(argument)

    return narrative


class TestDialogueState:
    """Tests for DialogueState."""

    def test_initialization(self):
        """Test state initialization."""
        state = DialogueState(dialogue_id="D001")

        assert state.dialogue_id == "D001"
        assert state.current_phase == DialoguePhase.INITIAL
        assert state.current_turn == DialogueTurn.INSPECTOR
        assert state.current_round == 0
        assert state.max_rounds == 3

    def test_transition_to(self):
        """Test state transitions."""
        state = DialogueState(dialogue_id="D001")

        state.transition_to(DialoguePhase.CHALLENGE_INTRODUCED, DialogueTurn.INSPECTOR)

        assert state.current_phase == DialoguePhase.CHALLENGE_INTRODUCED
        assert state.current_turn == DialogueTurn.INSPECTOR
        assert len(state.phase_history) == 1

    def test_advance_round(self):
        """Test advancing rounds."""
        state = DialogueState(dialogue_id="D001", max_rounds=3)

        state.advance_round()
        assert state.current_round == 1

        state.advance_round()
        assert state.current_round == 2

    def test_follow_up_depth(self):
        """Test follow-up depth tracking."""
        state = DialogueState(dialogue_id="D001")

        depth1 = state.increment_follow_up_depth("CH001")
        assert depth1 == 1

        depth2 = state.increment_follow_up_depth("CH001")
        assert depth2 == 2

        assert state.get_follow_up_depth("CH001") == 2
        assert state.get_follow_up_depth("CH002") == 0

    def test_can_follow_up(self):
        """Test follow-up permission."""
        state = DialogueState(dialogue_id="D001")

        assert state.can_follow_up("CH001", max_depth=3) is True

        state.increment_follow_up_depth("CH001")
        state.increment_follow_up_depth("CH001")
        state.increment_follow_up_depth("CH001")

        assert state.can_follow_up("CH001", max_depth=3) is False
        assert state.can_follow_up("CH002", max_depth=3) is True

    def test_serialization(self):
        """Test to_dict and from_dict."""
        state = DialogueState(
            dialogue_id="D001",
            current_phase=DialoguePhase.CHALLENGE_INTRODUCED,
            current_turn=DialogueTurn.DEFENDER,
            current_round=2,
        )
        state.increment_follow_up_depth("CH001")

        data = state.to_dict()
        restored = DialogueState.from_dict(data)

        assert restored.dialogue_id == "D001"
        assert restored.current_phase == DialoguePhase.CHALLENGE_INTRODUCED
        assert restored.current_round == 2
        assert restored.get_follow_up_depth("CH001") == 1


class TestDialogueStateMachine:
    """Tests for DialogueStateMachine."""

    def test_create_state(self):
        """Test creating new state."""
        machine = DialogueStateMachine(max_rounds=3)
        state = machine.create_state("D001", ["CH001", "CH002"])

        assert state.dialogue_id == "D001"
        assert state.max_rounds == 3
        assert len(state.challenges_being_discussed) == 2

    def test_get_state(self):
        """Test getting existing state."""
        machine = DialogueStateMachine(max_rounds=3)
        machine.create_state("D001")

        state = machine.get_state("D001")
        assert state is not None
        assert state.dialogue_id == "D001"

        assert machine.get_state("D002") is None

    def test_list_active_dialogues(self):
        """Test listing active dialogues."""
        machine = DialogueStateMachine(max_rounds=3)
        machine.create_state("D001")
        d002 = machine.create_state("D002")
        machine.create_state("D003")

        # Conclude one
        d002.transition_to(DialoguePhase.CONCLUDED, DialogueTurn.SYSTEM)

        active = machine.list_active_dialogues()
        assert len(active) == 2
        assert "D002" not in active


class TestChallengeDialogueHistory:
    """Tests for ChallengeDialogueHistory."""

    def test_initialization(self):
        """Test history initialization."""
        history = ChallengeDialogueHistory(
            challenge_id="CH001",
            dialogue_id="D001",
        )

        assert history.challenge_id == "CH001"
        assert history.total_turns == 0
        assert history.inspector_turns == 0
        assert history.defender_turns == 0

    def test_add_turn(self):
        """Test adding turns."""
        from dialogue.dialogue_round import DialogueRole

        history = ChallengeDialogueHistory(
            challenge_id="CH001",
            dialogue_id="D001",
        )

        turn1 = history.add_turn(DialogueRole.INSPECTOR, "质疑内容1")
        turn2 = history.add_turn(DialogueRole.DEFENDER, "辩护内容1")
        turn3 = history.add_turn(DialogueRole.INSPECTOR, "质疑内容2")

        assert history.total_turns == 3
        assert history.inspector_turns == 2
        assert history.defender_turns == 1
        assert history.current_depth == 2

        assert turn1.turn_number == 1
        assert turn2.turn_number == 2
        assert turn3.turn_number == 3

    def test_get_average_evaluation(self):
        """Test average evaluation calculation."""
        from dialogue.dialogue_round import DialogueRole

        history = ChallengeDialogueHistory(
            challenge_id="CH001",
            dialogue_id="D001",
        )

        history.add_turn(DialogueRole.DEFENDER, "Defense 1", evaluation_score=0.7)
        history.add_turn(DialogueRole.DEFENDER, "Defense 2", evaluation_score=0.9)
        history.add_turn(DialogueRole.DEFENDER, "Defense 3", evaluation_score=0.5)

        avg = history.get_average_evaluation()
        assert avg == pytest.approx(0.7, rel=0.01)


class TestDialogueHistoryManager:
    """Tests for DialogueHistoryManager."""

    def test_create_session(self):
        """Test creating a session."""
        manager = DialogueHistoryManager()
        session = manager.create_session("D001")

        assert session.dialogue_id == "D001"
        assert session.total_challenges == 0

    def test_add_turn_to_challenge(self):
        """Test adding turns to challenge history."""
        from dialogue.dialogue_round import DialogueRole

        manager = DialogueHistoryManager()
        session = manager.create_session("D001")

        # Add challenge history first
        history = session.add_challenge_history(challenge_id="CH001")

        # Then add turn to the challenge
        history.add_turn(
            speaker=DialogueRole.INSPECTOR,
            content="Test content",
        )

        session = manager.get_session("D001")
        assert session is not None
        assert len(session.challenge_histories) == 1

        history = session.get_challenge_history("CH001")
        assert history.total_turns == 1


class TestDepthController:
    """Tests for DepthController."""

    def test_fixed_depth_strategy(self):
        """Test fixed depth strategy."""
        config = DepthConfig(
            strategy=DepthStrategy.FIXED,
            default_max_depth=2,
        )
        controller = DepthController(config)

        challenge = ChallengePoint(
            challenge_id="CH001",
            challenge_type=ChallengeType.COMPLETENESS,
            title="Test",
            content="Test",
            risk_level=RiskLevel.HIGH,
        )

        assert controller.get_max_depth(challenge) == 2

    def test_risk_adaptive_depth_strategy(self):
        """Test risk-adaptive depth strategy."""
        config = DepthConfig(strategy=DepthStrategy.RISK_ADAPTIVE)
        controller = DepthController(config)

        critical_challenge = ChallengePoint(
            challenge_id="CH001",
            challenge_type=ChallengeType.CRITICAL_VALUE,
            title="Critical",
            content="Critical",
            risk_level=RiskLevel.CRITICAL,
        )

        low_challenge = ChallengePoint(
            challenge_id="CH002",
            challenge_type=ChallengeType.FORMATTED,
            title="Low",
            content="Low",
            risk_level=RiskLevel.LOW,
        )

        assert controller.get_max_depth(critical_challenge) == 5  # CRITICAL gets 5
        assert controller.get_max_depth(low_challenge) == 2       # LOW gets 2

    def test_increment_depth(self):
        """Test depth increment."""
        controller = DepthController()

        assert controller.get_current_depth("CH001") == 0

        controller.increment_depth("CH001")
        controller.increment_depth("CH001")

        assert controller.get_current_depth("CH001") == 2

    def test_should_terminate_early(self):
        """Test early termination check."""
        controller = DepthController()

        # Strong defense
        should_stop, reason = controller.should_terminate_early("CH001", 0.8)
        assert should_stop is True
        assert reason == "defense_strong_enough"

        # Weak defense
        should_stop, reason = controller.should_terminate_early("CH001", 0.1)
        assert should_stop is True
        assert reason == "defense_too_weak"

        # Medium defense
        should_stop, reason = controller.should_terminate_early("CH001", 0.5)
        assert should_stop is False


class TestAdaptiveDepthController:
    """Tests for AdaptiveDepthController."""

    def test_record_outcome(self):
        """Test recording outcomes."""
        controller = AdaptiveDepthController()

        # Record good outcomes
        controller.record_outcome("completeness", True)
        controller.record_outcome("completeness", True)
        controller.record_outcome("completeness", True)

        rate = controller.get_type_resolution_rate("completeness")
        assert rate == 1.0

        # Record bad outcomes
        controller.record_outcome("timeliness", False)
        controller.record_outcome("timeliness", False)

        rate = controller.get_type_resolution_rate("timeliness")
        assert rate == 0.0

    def test_adaptive_max_depth(self):
        """Test adaptive depth adjustment."""
        config = DepthConfig(strategy=DepthStrategy.RISK_ADAPTIVE)
        controller = AdaptiveDepthController(config)

        challenge = ChallengePoint(
            challenge_id="CH001",
            challenge_type=ChallengeType.COMPLETENESS,
            title="Test",
            content="Test",
            risk_level=RiskLevel.MEDIUM,
        )

        # Initially uses config value
        initial_depth = controller.get_adaptive_max_depth(challenge)
        assert initial_depth == 3  # Default for MEDIUM

        # After many successful resolutions, may reduce depth
        for _ in range(5):
            controller.record_outcome("completeness", True)

        # Resolution rate > 0.7 should reduce depth
        adjusted_depth = controller.get_adaptive_max_depth(challenge)
        assert adjusted_depth <= initial_depth


class TestMaxRoundsEnforcer:
    """Tests for MaxRoundsEnforcer."""

    def test_initialization(self):
        """Test enforcer initialization."""
        enforcer = MaxRoundsEnforcer(max_rounds=3)

        assert enforcer.max_rounds == 3

    def test_start_dialogue(self):
        """Test starting a dialogue."""
        enforcer = MaxRoundsEnforcer(max_rounds=3)
        enforcer.start_dialogue("D001")

        assert enforcer.can_start_round("D001") == EnforcementResult.ALLOWED

    def test_soft_limit(self):
        """Test soft limit reached."""
        enforcer = MaxRoundsEnforcer(max_rounds=3, config=RoundLimitConfig(soft_limit=2))

        enforcer.start_dialogue("D001")
        enforcer.record_round_start("D001", "CH001")
        enforcer.record_round_start("D001", "CH001")

        assert enforcer.can_start_round("D001") == EnforcementResult.SOFT_LIMIT_REACHED

    def test_hard_limit(self):
        """Test hard limit reached."""
        enforcer = MaxRoundsEnforcer(max_rounds=3, config=RoundLimitConfig(hard_limit=3))

        enforcer.start_dialogue("D001")
        enforcer.record_round_start("D001", "CH001")
        enforcer.record_round_start("D001", "CH001")
        enforcer.record_round_start("D001", "CH001")

        assert enforcer.can_start_round("D001") == EnforcementResult.HARD_LIMIT_REACHED

    def test_per_challenge_limits(self):
        """Test per-challenge limits."""
        enforcer = MaxRoundsEnforcer(
            max_rounds=5,
            config=RoundLimitConfig(
                per_challenge_soft_limit=2,
                per_challenge_hard_limit=3,
            ),
        )

        enforcer.start_dialogue("D001")

        result1 = enforcer.can_follow_up_challenge("CH001", is_critical=False)
        assert result1 == EnforcementResult.ALLOWED

        enforcer.record_round_start("D001", "CH001")
        enforcer.record_round_start("D001", "CH001")

        result2 = enforcer.can_follow_up_challenge("CH001", is_critical=False)
        assert result2 == EnforcementResult.SOFT_LIMIT_REACHED

    def test_critical_extension(self):
        """Test critical challenge extension."""
        enforcer = MaxRoundsEnforcer(
            max_rounds=3,
            config=RoundLimitConfig(
                per_challenge_soft_limit=2,
                per_challenge_hard_limit=3,
                allow_critical_extension=True,
                critical_extension_max=2,
            ),
        )

        enforcer.start_dialogue("D001")

        # Critical challenge gets extension
        result = enforcer.can_follow_up_challenge("CH001", is_critical=True)
        assert result == EnforcementResult.ALLOWED

    def test_get_remaining_rounds(self):
        """Test getting remaining rounds."""
        enforcer = MaxRoundsEnforcer(max_rounds=3)

        enforcer.start_dialogue("D001")

        assert enforcer.get_remaining_rounds("D001") == 3

        enforcer.record_round_start("D001", "CH001")
        assert enforcer.get_remaining_rounds("D001") == 2

        enforcer.record_round_start("D001", "CH001")
        assert enforcer.get_remaining_rounds("D001") == 1


class TestMultiRoundManager:
    """Tests for MultiRoundManager."""

    def test_initialization(self):
        """Test manager initialization."""
        mock_client = MockLLMClient()
        manager = MultiRoundManager(llm_client=mock_client, max_rounds=3)

        assert manager.llm_client is mock_client
        assert manager.depth_control_enabled is True
        assert manager.rounds_enforcement_enabled is True

    def test_start_dialogue(self, sample_challenges):
        """Test starting a dialogue."""
        mock_client = MockLLMClient()
        manager = MultiRoundManager(llm_client=mock_client)

        state = manager.start_dialogue(sample_challenges, dialogue_id="D001")

        assert state is not None
        assert state.dialogue_id == "D001"
        assert len(state.challenges_being_discussed) == 2
        assert state.current_phase == DialoguePhase.CHALLENGE_INTRODUCED

    def test_process_defense(self, sample_challenges, sample_defense_narrative):
        """Test processing defense."""
        mock_client = MockLLMClient()
        manager = MultiRoundManager(llm_client=mock_client)
        manager.start_dialogue(sample_challenges)

        # Process defense returns a tuple of (DialogueRound, EvaluationResult)
        result = manager.process_defense("CH001", sample_defense_narrative)
        assert isinstance(result, tuple)
        assert len(result) == 2

    def test_get_dialogue_summary(self, sample_challenges):
        """Test getting dialogue summary."""
        mock_client = MockLLMClient()
        manager = MultiRoundManager(llm_client=mock_client)
        manager.start_dialogue(sample_challenges)

        summary = manager.get_dialogue_summary()

        assert "state" in summary
        assert "history" in summary
        assert summary["depth_control_enabled"] is True
        assert summary["rounds_enforcement_enabled"] is True


class TestMultiRoundManagerFactory:
    """Tests for MultiRoundManagerFactory."""

    def test_create_default(self):
        """Test creating default manager."""
        mock_client = MockLLMClient()
        manager = MultiRoundManagerFactory.create_default(mock_client)

        assert manager.state_machine.max_rounds == 3
        assert manager.depth_control_enabled is True
        assert manager.rounds_enforcement_enabled is True

    def test_create_strict(self):
        """Test creating strict manager."""
        mock_client = MockLLMClient()
        manager = MultiRoundManagerFactory.create_strict(mock_client)

        assert manager.depth_controller.config.strategy == DepthStrategy.FIXED
        assert manager.depth_controller.config.default_max_depth == 2

    def test_create_lenient(self):
        """Test creating lenient manager."""
        mock_client = MockLLMClient()
        manager = MultiRoundManagerFactory.create_lenient(mock_client)

        assert manager.rounds_enforcer.config.allow_critical_extension is True


class TestMultiRoundDialogueResult:
    """Tests for MultiRoundDialogueResult."""

    def test_to_dict(self):
        """Test serialization."""
        result = MultiRoundDialogueResult(
            dialogue_id="D001",
            is_successful=True,
            resolution_rate=0.8,
            total_rounds=3,
            total_turns=9,
            rounds=[],
            evaluations=[],
            final_verdict="resolved",
            final_verdict_reason="大部分质疑已回应",
        )

        data = result.to_dict()

        assert data["dialogue_id"] == "D001"
        assert data["is_successful"] is True
        assert data["resolution_rate"] == 0.8
        assert data["final_verdict"] == "resolved"
