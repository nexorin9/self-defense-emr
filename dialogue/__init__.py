"""Dialogue module for managing challenge-defense dialogue rounds."""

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

__all__ = [
    # Core dialogue round
    "DialogueRound",
    "DialogueRole",
    "DialogueMessage",
    "RoundStatus",
    # Single round management
    "SingleRoundManager",
    # Response evaluation
    "ResponseEvaluator",
    "EvaluationResult",
    "PersuasivenessScore",
    "PersuasivenessLevel",
    # Dialogue state machine
    "DialogueState",
    "DialoguePhase",
    "DialogueTurn",
    "DialogueStateMachine",
    # Dialogue history
    "DialogueSessionHistory",
    "DialogueHistoryManager",
    "ChallengeDialogueHistory",
    "DialogueTurnRecord",
    # Depth control
    "DepthController",
    "DepthConfig",
    "DepthStrategy",
    "AdaptiveDepthController",
    # Rounds enforcement
    "MaxRoundsEnforcer",
    "RoundLimitConfig",
    "EnforcementResult",
    "RoundRecord",
    # Multi-round management
    "MultiRoundManager",
    "MultiRoundDialogueResult",
    "MultiRoundManagerFactory",
]