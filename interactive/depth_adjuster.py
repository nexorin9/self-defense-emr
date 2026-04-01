"""Depth adjuster for controlling challenge questioning depth.

Allows users to adjust how deeply the system probes challenges
during the dialogue phase. Supports real-time depth adjustment
and predefined depth presets.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class DepthPreset(Enum):
    """Predefined depth presets."""
    SUPERFICIAL = ("浅层", 1)       # Only surface-level questions
    STANDARD = ("标准", 2)          # Standard questioning depth
    DEEP = ("深层", 3)              # Thorough investigation
    EXHAUSTIVE = ("穷尽", 5)        # Maximum depth, follow up until resolved


@dataclass
class DepthConfig:
    """Configuration for questioning depth."""
    max_depth: int = 2
    per_challenge_max: Optional[int] = None
    allow_dynamic_adjustment: bool = True
    min_depth_for_critical: int = 1
    auto_adjust_based_on_risk: bool = True

    def __post_init__(self):
        if self.per_challenge_max is None:
            self.per_challenge_max = self.max_depth


class DepthAdjuster:
    """Manages questioning depth for challenge dialogues.

    Provides a way to control how deeply the system probes each challenge.
    Higher depth means more follow-up questions and more thorough analysis.
    """

    # Risk level to minimum depth mapping
    RISK_TO_MIN_DEPTH = {
        "CRITICAL": 2,
        "HIGH": 2,
        "MEDIUM": 1,
        "LOW": 1,
    }

    # Risk level to max depth mapping
    RISK_TO_MAX_DEPTH = {
        "CRITICAL": 5,
        "HIGH": 4,
        "MEDIUM": 3,
        "LOW": 2,
    }

    def __init__(self, config: Optional[DepthConfig] = None):
        """Initialize the depth adjuster.

        Args:
            config: Depth configuration
        """
        self.config = config or DepthConfig()
        self._challenge_depths: dict[str, int] = {}
        self._current_preset: DepthPreset = DepthPreset.STANDARD

    def set_preset(self, preset: DepthPreset) -> None:
        """Set a predefined depth preset.

        Args:
            preset: The preset to apply
        """
        self._current_preset = preset
        self.config.max_depth = preset.value[1]

    def set_max_depth(self, depth: int) -> None:
        """Set maximum depth directly.

        Args:
            depth: Maximum depth (1-5)
        """
        if depth < 1:
            depth = 1
        elif depth > 5:
            depth = 5
        self.config.max_depth = depth

    def get_current_depth(self, challenge_id: str) -> int:
        """Get current depth for a challenge.

        Args:
            challenge_id: Challenge identifier

        Returns:
            Current depth level
        """
        return self._challenge_depths.get(challenge_id, 0)

    def increment_depth(self, challenge_id: str) -> int:
        """Increment depth for a challenge.

        Args:
            challenge_id: Challenge identifier

        Returns:
            New depth level
        """
        current = self.get_current_depth(challenge_id)
        new_depth = current + 1

        max_depth = self.config.per_challenge_max or self.config.max_depth
        if new_depth > max_depth:
            new_depth = max_depth

        self._challenge_depths[challenge_id] = new_depth
        return new_depth

    def can_follow_up(self, challenge_id: str, risk_level: str = "MEDIUM") -> bool:
        """Check if follow-up is allowed for a challenge.

        Args:
            challenge_id: Challenge identifier
            risk_level: Risk level of the challenge

        Returns:
            True if follow-up is allowed
        """
        current_depth = self.get_current_depth(challenge_id)

        # Check minimum depth for risk level
        min_depth = self.RISK_TO_MIN_DEPTH.get(
            risk_level, self.config.min_depth_for_critical
        )

        if current_depth < min_depth:
            return True

        # Check against max depth
        max_depth = self.RISK_TO_MAX_DEPTH.get(risk_level, self.config.max_depth)

        return current_depth < max_depth

    def should_stop(
        self,
        challenge_id: str,
        risk_level: str = "MEDIUM",
        satisfaction_score: Optional[float] = None,
    ) -> tuple[bool, str]:
        """Determine if questioning should stop for a challenge.

        Args:
            challenge_id: Challenge identifier
            risk_level: Risk level of the challenge
            satisfaction_score: Optional satisfaction score (0.0-1.0)

        Returns:
            Tuple of (should_stop, reason)
        """
        current_depth = self.get_current_depth(challenge_id)
        max_depth = self.RISK_TO_MAX_DEPTH.get(risk_level, self.config.max_depth)

        # Hard stop at max depth
        if current_depth >= max_depth:
            return True, f"已达到最大追问深度({max_depth})"

        # Early stop if satisfaction is high
        if (
            satisfaction_score is not None
            and satisfaction_score >= 0.8
            and current_depth >= self.RISK_TO_MIN_DEPTH.get(risk_level, 1)
        ):
            return True, "辩护质量满意度较高，提前结束"

        # Standard stop at configured max
        if current_depth >= self.config.max_depth:
            return True, f"已达到配置的最大深度({self.config.max_depth})"

        return False, ""

    def adjust_depth_for_challenge(
        self,
        challenge_id: str,
        risk_level: str,
        current_score: float,
    ) -> int:
        """Dynamically adjust depth based on challenge characteristics.

        Args:
            challenge_id: Challenge identifier
            risk_level: Risk level of challenge
            current_score: Current satisfaction score

        Returns:
            Adjusted depth level
        """
        if not self.config.allow_dynamic_adjustment:
            return self.get_current_depth(challenge_id)

        # Critical challenges get depth boost if score is low
        if risk_level == "CRITICAL" and current_score < 0.5:
            self.config.per_challenge_max = 4
            self.config.min_depth_for_critical = 2

        # Low risk challenges may terminate early if score is high
        if risk_level == "LOW" and current_score >= 0.7:
            self.config.max_depth = 1

        current = self.get_current_depth(challenge_id)
        return current

    def reset_challenge(self, challenge_id: str) -> None:
        """Reset depth tracking for a challenge.

        Args:
            challenge_id: Challenge identifier
        """
        if challenge_id in self._challenge_depths:
            del self._challenge_depths[challenge_id]

    def reset_all(self) -> None:
        """Reset depth tracking for all challenges."""
        self._challenge_depths.clear()

    def get_depth_summary(self) -> dict:
        """Get summary of depth settings.

        Returns:
            Dictionary with depth configuration summary
        """
        return {
            "current_preset": {
                "name": self._current_preset.value[0],
                "max_depth": self._current_preset.value[1],
            },
            "config": {
                "max_depth": self.config.max_depth,
                "per_challenge_max": self.config.per_challenge_max,
                "allow_dynamic_adjustment": self.config.allow_dynamic_adjustment,
                "auto_adjust_based_on_risk": self.config.auto_adjust_based_on_risk,
            },
            "challenge_depths": dict(self._challenge_depths),
        }

    def validate_depth_request(self, requested_depth: int) -> tuple[bool, int]:
        """Validate and clamp a depth request.

        Args:
            requested_depth: The requested depth

        Returns:
            Tuple of (is_valid, clamped_depth)
        """
        if requested_depth < 1:
            return False, 1
        if requested_depth > 5:
            return False, 5
        return True, requested_depth


def create_depth_adjuster(
    preset: Optional[str] = None,
    max_depth: Optional[int] = None,
) -> DepthAdjuster:
    """Factory function to create a depth adjuster.

    Args:
        preset: Preset name ("superficial", "standard", "deep", "exhaustive")
        max_depth: Direct max depth value (overrides preset)

    Returns:
        Configured DepthAdjuster instance
    """
    if preset:
        preset_map = {
            "superficial": DepthPreset.SUPERFICIAL,
            "standard": DepthPreset.STANDARD,
            "deep": DepthPreset.DEEP,
            "exhaustive": DepthPreset.EXHAUSTIVE,
        }
        selected = preset_map.get(preset.lower(), DepthPreset.STANDARD)
        config = DepthConfig(max_depth=selected.value[1])
    elif max_depth is not None:
        config = DepthConfig(max_depth=max_depth)
    else:
        config = None

    return DepthAdjuster(config=config)
