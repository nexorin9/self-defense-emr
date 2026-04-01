"""Max rounds enforcer for preventing infinite dialogue loops."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional

from dialogue.dialogue_state import DialoguePhase


class EnforcementResult(Enum):
    """Result of round enforcement check."""
    ALLOWED = "allowed"              # Round is allowed
    SOFT_LIMIT_REACHED = "soft_limit"  # Soft limit reached, can continue
    HARD_LIMIT_REACHED = "hard_limit"  # Hard limit reached, must stop
    DIALOGUE_CONCLUDED = "concluded"  # Dialogue already concluded


@dataclass
class RoundLimitConfig:
    """Configuration for round limits."""
    soft_limit: int = 3               # Soft limit - LLM may choose to stop
    hard_limit: int = 5                # Hard limit - must stop
    per_challenge_soft_limit: int = 3  # Per-challenge soft limit
    per_challenge_hard_limit: int = 5   # Per-challenge hard limit

    # Allow extension for critical challenges
    allow_critical_extension: bool = True
    critical_extension_max: int = 2   # Additional rounds for critical

    # Time-based limits
    max_total_duration_minutes: Optional[float] = None
    max_challenge_duration_minutes: Optional[float] = None


@dataclass
class RoundRecord:
    """Record of a completed round."""
    round_number: int
    challenge_id: str
    started_at: datetime = field(default_factory=datetime.now)
    ended_at: Optional[datetime] = None
    was_concluded: bool = False
    conclusion_reason: str = ""

    def duration_seconds(self) -> float:
        """Get duration of the round in seconds."""
        if self.ended_at is None:
            return 0.0
        return (self.ended_at - self.started_at).total_seconds()


class MaxRoundsEnforcer:
    """Enforces maximum rounds to prevent infinite dialogue loops.

    Implements:
    - Global round limits (soft and hard)
    - Per-challenge round limits
    - Time-based limits
    - Critical challenge extensions
    """

    def __init__(
        self,
        max_rounds: int = 3,
        config: Optional[RoundLimitConfig] = None,
    ):
        """Initialize enforcer.

        Args:
            max_rounds: Default max rounds (default 3)
            config: Optional round limit configuration
        """
        self.max_rounds = max_rounds
        self.config = config or RoundLimitConfig()

        # Track rounds per dialogue
        self._dialogue_rounds: dict[str, list[RoundRecord]] = {}

        # Track current state
        self._current_dialogue: Optional[str] = None
        self._current_challenge: Optional[str] = None

    def start_dialogue(self, dialogue_id: str) -> None:
        """Start tracking a new dialogue.

        Args:
            dialogue_id: Unique dialogue ID
        """
        self._current_dialogue = dialogue_id
        self._dialogue_rounds[dialogue_id] = []

    def start_challenge(self, challenge_id: str) -> None:
        """Start a new challenge within the dialogue.

        Args:
            challenge_id: Challenge ID
        """
        self._current_challenge = challenge_id

    def end_challenge(self, challenge_id: str, concluded: bool = False, reason: str = "") -> None:
        """End a challenge round.

        Args:
            challenge_id: Challenge ID
            concluded: Whether dialogue was concluded
            reason: Reason for conclusion
        """
        if self._current_dialogue and self._current_dialogue in self._dialogue_rounds:
            rounds = self._dialogue_rounds[self._current_dialogue]
            # Find and update the last round record for this challenge
            for record in reversed(rounds):
                if record.challenge_id == challenge_id and record.ended_at is None:
                    record.ended_at = datetime.now()
                    record.was_concluded = concluded
                    record.conclusion_reason = reason
                    break

    def can_start_round(self, dialogue_id: str) -> EnforcementResult:
        """Check if a new round can be started.

        Args:
            dialogue_id: Dialogue ID

        Returns:
            EnforcementResult indicating if round is allowed
        """
        # Check if dialogue exists
        if dialogue_id not in self._dialogue_rounds:
            return EnforcementResult.ALLOWED

        rounds = self._dialogue_rounds[dialogue_id]
        total_rounds = len(rounds)

        # Check hard limit
        if total_rounds >= self.max_rounds:
            return EnforcementResult.HARD_LIMIT_REACHED

        # Check soft limit
        if total_rounds >= self.config.soft_limit:
            return EnforcementResult.SOFT_LIMIT_REACHED

        return EnforcementResult.ALLOWED

    def can_follow_up_challenge(
        self,
        challenge_id: str,
        is_critical: bool = False,
    ) -> EnforcementResult:
        """Check if follow-up is allowed for a specific challenge.

        Args:
            challenge_id: Challenge ID
            is_critical: Whether the challenge is critical risk

        Returns:
            EnforcementResult indicating if follow-up is allowed
        """
        # Count rounds for this specific challenge
        challenge_rounds = self._get_challenge_round_count(challenge_id)

        # Determine limits
        hard_limit = self.config.per_challenge_hard_limit
        soft_limit = self.config.per_challenge_soft_limit

        # Extend for critical challenges if configured
        if is_critical and self.config.allow_critical_extension:
            hard_limit += self.config.critical_extension_max
            soft_limit += 1

        # Check hard limit
        if challenge_rounds >= hard_limit:
            return EnforcementResult.HARD_LIMIT_REACHED

        # Check soft limit
        if challenge_rounds >= soft_limit:
            return EnforcementResult.SOFT_LIMIT_REACHED

        return EnforcementResult.ALLOWED

    def record_round_start(self, dialogue_id: str, challenge_id: str) -> RoundRecord:
        """Record the start of a new round.

        Args:
            dialogue_id: Dialogue ID
            challenge_id: Challenge ID

        Returns:
            Created RoundRecord
        """
        if dialogue_id not in self._dialogue_rounds:
            self._dialogue_rounds[dialogue_id] = []

        round_number = len(self._dialogue_rounds[dialogue_id]) + 1
        record = RoundRecord(
            round_number=round_number,
            challenge_id=challenge_id,
        )
        self._dialogue_rounds[dialogue_id].append(record)
        return record

    def record_round_end(
        self,
        dialogue_id: str,
        challenge_id: str,
        concluded: bool = False,
        reason: str = "",
    ) -> None:
        """Record the end of a round.

        Args:
            dialogue_id: Dialogue ID
            challenge_id: Challenge ID
            concluded: Whether this concluded the dialogue
            reason: Reason for conclusion
        """
        if dialogue_id in self._dialogue_rounds:
            for record in reversed(self._dialogue_rounds[dialogue_id]):
                if record.challenge_id == challenge_id and record.ended_at is None:
                    record.ended_at = datetime.now()
                    record.was_concluded = concluded
                    record.conclusion_reason = reason
                    break

    def _get_challenge_round_count(self, challenge_id: str) -> int:
        """Get number of rounds for a specific challenge.

        Args:
            challenge_id: Challenge ID

        Returns:
            Number of rounds
        """
        if self._current_dialogue not in self._dialogue_rounds:
            return 0

        return sum(
            1 for r in self._dialogue_rounds[self._current_dialogue]
            if r.challenge_id == challenge_id
        )

    def get_remaining_rounds(self, dialogue_id: str) -> int:
        """Get number of remaining rounds allowed.

        Args:
            dialogue_id: Dialogue ID

        Returns:
            Number of rounds remaining
        """
        if dialogue_id not in self._dialogue_rounds:
            return self.max_rounds

        current = len(self._dialogue_rounds[dialogue_id])
        return max(0, self.max_rounds - current)

    def get_total_rounds(self, dialogue_id: str) -> int:
        """Get total rounds for a dialogue.

        Args:
            dialogue_id: Dialogue ID

        Returns:
            Total rounds
        """
        if dialogue_id not in self._dialogue_rounds:
            return 0
        return len(self._dialogue_rounds[dialogue_id])

    def check_time_limits(self, dialogue_id: str) -> tuple[bool, str]:
        """Check if time limits have been exceeded.

        Args:
            dialogue_id: Dialogue ID

        Returns:
            Tuple of (exceeded, reason)
        """
        if dialogue_id not in self._dialogue_rounds:
            return False, ""

        rounds = self._dialogue_rounds[dialogue_id]
        if not rounds:
            return False, ""

        # Check total duration
        if self.config.max_total_duration_minutes:
            first_round = rounds[0]
            total_duration = (datetime.now() - first_round.started_at).total_seconds() / 60

            if total_duration > self.config.max_total_duration_minutes:
                return True, f"total_duration_exceeded ({total_duration:.1f}min)"

        # Check per-challenge duration
        if self.config.max_challenge_duration_minutes:
            last_round = rounds[-1]
            if last_round.ended_at is None:
                challenge_duration = (datetime.now() - last_round.started_at).total_seconds() / 60
                if challenge_duration > self.config.max_challenge_duration_minutes:
                    return True, f"challenge_duration_exceeded ({challenge_duration:.1f}min)"

        return False, ""

    def get_round_summary(self, dialogue_id: str) -> dict:
        """Get a summary of rounds for a dialogue.

        Args:
            dialogue_id: Dialogue ID

        Returns:
            Summary dictionary
        """
        if dialogue_id not in self._dialogue_rounds:
            return {
                "dialogue_id": dialogue_id,
                "total_rounds": 0,
                "remaining_rounds": self.max_rounds,
                "max_rounds": self.max_rounds,
            }

        rounds = self._dialogue_rounds[dialogue_id]
        return {
            "dialogue_id": dialogue_id,
            "total_rounds": len(rounds),
            "remaining_rounds": self.get_remaining_rounds(dialogue_id),
            "max_rounds": self.max_rounds,
            "soft_limit": self.config.soft_limit,
            "hard_limit": self.config.hard_limit,
            "is_soft_limit_reached": len(rounds) >= self.config.soft_limit,
            "is_hard_limit_reached": len(rounds) >= self.max_rounds,
            "challenge_breakdown": self._get_challenge_breakdown(dialogue_id),
        }

    def _get_challenge_breakdown(self, dialogue_id: str) -> dict:
        """Get breakdown of rounds per challenge.

        Args:
            dialogue_id: Dialogue ID

        Returns:
            Dictionary of challenge_id -> round count
        """
        if dialogue_id not in self._dialogue_rounds:
            return {}

        breakdown = {}
        for record in self._dialogue_rounds[dialogue_id]:
            if record.challenge_id not in breakdown:
                breakdown[record.challenge_id] = 0
            breakdown[record.challenge_id] += 1

        return breakdown

    def end_dialogue(self, dialogue_id: str, reason: str = "") -> None:
        """End tracking a dialogue.

        Args:
            dialogue_id: Dialogue ID
            reason: Reason for ending
        """
        if dialogue_id in self._dialogue_rounds:
            # Mark all un-ended rounds as concluded
            for record in self._dialogue_rounds[dialogue_id]:
                if record.ended_at is None:
                    record.ended_at = datetime.now()
                    record.was_concluded = True
                    record.conclusion_reason = reason

        if self._current_dialogue == dialogue_id:
            self._current_dialogue = None
            self._current_challenge = None

    def get_enforcement_summary(self, dialogue_id: str) -> dict:
        """Get complete enforcement summary.

        Args:
            dialogue_id: Dialogue ID

        Returns:
            Full enforcement summary
        """
        return {
            "dialogue_id": dialogue_id,
            "round_summary": self.get_round_summary(dialogue_id),
            "time_limits": {
                "max_total_minutes": self.config.max_total_duration_minutes,
                "max_challenge_minutes": self.config.max_challenge_duration_minutes,
            },
            "current_dialogue": self._current_dialogue,
            "current_challenge": self._current_challenge,
        }
