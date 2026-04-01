"""Depth controller for managing follow-up question depth in multi-round dialogues."""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

from models.challenge import ChallengePoint, RiskLevel


class DepthStrategy(Enum):
    """Strategy for determining max depth."""
    FIXED = "fixed"                  # Fixed depth for all challenges
    RISK_ADAPTIVE = "risk_adaptive"  # Depth based on risk level
    RESPONSE_QUALITY = "response_quality"  # Depth based on response quality


@dataclass
class DepthConfig:
    """Configuration for depth control."""
    default_max_depth: int = 3           # Default max follow-up depth
    max_depth_by_risk: dict[RiskLevel, int] = field(default_factory=lambda: {
        RiskLevel.CRITICAL: 5,           # More follow-ups for critical
        RiskLevel.HIGH: 4,               # More follow-ups for high
        RiskLevel.MEDIUM: 3,             # Standard for medium
        RiskLevel.LOW: 2,                 # Fewer for low
    })
    strategy: DepthStrategy = DepthStrategy.RISK_ADAPTIVE

    # Thresholds for early termination
    min_defense_score_to_continue: float = 0.7  # Stop if defense is strong
    max_defense_score_to_continue: float = 0.2  # Stop if defense is very weak

    # Quality decay
    quality_decay_threshold: float = 0.15  # Reduce depth if quality drops by this


class DepthController:
    """Controls follow-up question depth to prevent infinite questioning.

    Manages:
    - Maximum allowed depth per challenge
    - Depth reduction based on defense quality
    - Early termination conditions
    """

    def __init__(self, config: Optional[DepthConfig] = None):
        """Initialize depth controller.

        Args:
            config: Depth configuration (uses defaults if not provided)
        """
        self.config = config or DepthConfig()

        # Track depth per challenge
        self._depths: dict[str, int] = {}
        self._previous_scores: dict[str, float] = {}

    def get_max_depth(self, challenge: ChallengePoint) -> int:
        """Get maximum allowed depth for a challenge.

        Args:
            challenge: The challenge to check

        Returns:
            Maximum depth allowed
        """
        if self.config.strategy == DepthStrategy.FIXED:
            return self.config.default_max_depth

        if self.config.strategy == DepthStrategy.RISK_ADAPTIVE:
            return self.config.max_depth_by_risk.get(
                challenge.risk_level,
                self.config.default_max_depth
            )

        # Default to fixed
        return self.config.default_max_depth

    def get_current_depth(self, challenge_id: str) -> int:
        """Get current depth for a challenge.

        Args:
            challenge_id: Challenge ID

        Returns:
            Current depth (0 if never followed up)
        """
        return self._depths.get(challenge_id, 0)

    def increment_depth(self, challenge_id: str) -> int:
        """Increment depth for a challenge.

        Args:
            challenge_id: Challenge ID

        Returns:
            New depth value
        """
        current = self.get_current_depth(challenge_id)
        new_depth = current + 1
        self._depths[challenge_id] = new_depth
        return new_depth

    def can_follow_up(self, challenge: ChallengePoint) -> bool:
        """Check if further follow-up is allowed for a challenge.

        Args:
            challenge: The challenge to check

        Returns:
            True if follow-up is allowed
        """
        current = self.get_current_depth(challenge.challenge_id)
        max_depth = self.get_max_depth(challenge)
        return current < max_depth

    def should_terminate_early(
        self,
        challenge_id: str,
        defense_score: float,
    ) -> tuple[bool, str]:
        """Determine if dialogue should terminate early.

        Args:
            challenge_id: Challenge ID
            defense_score: Current defense score (0.0-1.0)

        Returns:
            Tuple of (should_terminate, reason)
        """
        # Check against minimum score threshold
        if defense_score >= self.config.min_defense_score_to_continue:
            return True, "defense_strong_enough"

        # Check against maximum score threshold (very weak defense)
        if defense_score <= self.config.max_defense_score_to_continue:
            return True, "defense_too_weak"

        return False, ""

    def check_quality_decay(
        self,
        challenge_id: str,
        current_score: float,
    ) -> tuple[bool, int]:
        """Check if defense quality is decaying (may warrant depth reduction).

        Args:
            challenge_id: Challenge ID
            current_score: Current defense score

        Returns:
            Tuple of (should_reduce_depth, suggested_new_max)
        """
        previous_score = self._previous_scores.get(challenge_id)

        if previous_score is None:
            self._previous_scores[challenge_id] = current_score
            return False, self.config.default_max_depth

        # Calculate decay
        decay = previous_score - current_score

        if decay >= self.config.quality_decay_threshold:
            # Quality dropped significantly, suggest reducing max depth
            current_max = self.get_current_depth(challenge_id)
            suggested = max(1, current_max - 1)
            self._previous_scores[challenge_id] = current_score
            return True, suggested

        self._previous_scores[challenge_id] = current_score
        return False, self.get_current_depth(challenge_id)

    def reset_depth(self, challenge_id: str) -> None:
        """Reset depth for a challenge.

        Args:
            challenge_id: Challenge ID
        """
        if challenge_id in self._depths:
            del self._depths[challenge_id]
        if challenge_id in self._previous_scores:
            del self._previous_scores[challenge_id]

    def reset_all(self) -> None:
        """Reset all depth tracking."""
        self._depths.clear()
        self._previous_scores.clear()

    def get_depth_summary(self, challenge_id: str) -> dict:
        """Get a summary of depth tracking for a challenge.

        Args:
            challenge_id: Challenge ID

        Returns:
            Summary dictionary
        """
        return {
            "challenge_id": challenge_id,
            "current_depth": self.get_current_depth(challenge_id),
            "previous_score": self._previous_scores.get(challenge_id),
        }


class AdaptiveDepthController(DepthController):
    """Extended depth controller with adaptive learning.

    Adjusts depth limits based on:
    - Historical defense patterns
    - Challenge type frequency
    - Resolution outcomes
    """

    def __init__(self, config: Optional[DepthConfig] = None):
        """Initialize adaptive depth controller.

        Args:
            config: Depth configuration
        """
        super().__init__(config)

        # Track outcomes for learning
        self._outcome_history: dict[str, list[bool]] = {}  # challenge_type -> outcomes
        self._type_depth_preferences: dict[str, int] = {}  # challenge_type -> preferred_depth

    def record_outcome(self, challenge_type: str, was_resolved: bool) -> None:
        """Record resolution outcome for a challenge type.

        Args:
            challenge_type: Type of challenge (as string)
            was_resolved: Whether it was resolved
        """
        if challenge_type not in self._outcome_history:
            self._outcome_history[challenge_type] = []
        self._outcome_history[challenge_type].append(was_resolved)

        # Update preferred depth based on outcomes
        outcomes = self._outcome_history[challenge_type]
        resolution_rate = sum(outcomes) / len(outcomes)

        # If resolution rate is high, maybe reduce depth
        # If resolution rate is low, maybe increase depth
        if resolution_rate > 0.7:
            self._type_depth_preferences[challenge_type] = max(1, self.config.default_max_depth - 1)
        elif resolution_rate < 0.3:
            self._type_depth_preferences[challenge_type] = min(5, self.config.default_max_depth + 1)
        else:
            self._type_depth_preferences[challenge_type] = self.config.default_max_depth

    def get_adaptive_max_depth(self, challenge: ChallengePoint) -> int:
        """Get adaptive max depth considering historical outcomes.

        Args:
            challenge: The challenge

        Returns:
            Adjusted max depth
        """
        base_depth = super().get_max_depth(challenge)
        challenge_type_str = challenge.challenge_type.value

        # Check if we have historical data
        if challenge_type_str in self._type_depth_preferences:
            return self._type_depth_preferences[challenge_type_str]

        return base_depth

    def get_type_resolution_rate(self, challenge_type: str) -> Optional[float]:
        """Get resolution rate for a challenge type.

        Args:
            challenge_type: Challenge type string

        Returns:
            Resolution rate or None if no data
        """
        if challenge_type not in self._outcome_history:
            return None

        outcomes = self._outcome_history[challenge_type]
        return sum(outcomes) / len(outcomes) if outcomes else None
