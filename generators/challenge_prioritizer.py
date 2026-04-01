"""Challenge prioritizer for ranking and filtering challenges by importance."""

from typing import Optional

from models.challenge import (
    ChallengePoint,
    ChallengeReport,
    ChallengeType,
    RiskLevel,
)


class ChallengePrioritizer:
    """Prioritizes and filters challenges based on various criteria."""

    def __init__(
        self,
        critical_types: Optional[list[ChallengeType]] = None,
        high_risk_threshold: RiskLevel = RiskLevel.HIGH,
    ):
        """Initialize challenge prioritizer.

        Args:
            critical_types: Challenge types that are always high priority
            high_risk_threshold: Risk level threshold for high priority
        """
        self.critical_types = critical_types or [
            ChallengeType.CRITICAL_VALUE,
            ChallengeType.TRANSFUSION,
            ChallengeType.CONSENT,
        ]
        self.high_risk_threshold = high_risk_threshold

    def prioritize(self, report: ChallengeReport) -> list[ChallengePoint]:
        """Prioritize challenges in a report.

        Args:
            report: ChallengeReport to prioritize

        Returns:
            Sorted list of challenges by priority
        """
        challenges = report.challenges.copy()

        # Sort by priority criteria
        def priority_key(challenge: ChallengePoint) -> tuple:
            # 1. Risk level (critical first)
            risk_order = {
                RiskLevel.CRITICAL: 0,
                RiskLevel.HIGH: 1,
                RiskLevel.MEDIUM: 2,
                RiskLevel.LOW: 3,
            }
            risk_score = risk_order.get(challenge.risk_level, 4)

            # 2. Challenge type (critical types first)
            type_score = 0 if challenge.challenge_type in self.critical_types else 1

            # 3. Severity score (higher first)
            severity = challenge.severity_score

            return (risk_score, type_score, -severity)

        challenges.sort(key=priority_key)

        return challenges

    def filter_by_risk(
        self,
        report: ChallengeReport,
        min_risk: RiskLevel = RiskLevel.MEDIUM,
    ) -> list[ChallengePoint]:
        """Filter challenges by minimum risk level.

        Args:
            report: ChallengeReport to filter
            min_risk: Minimum risk level to include

        Returns:
            Filtered list of challenges
        """
        risk_order = {
            RiskLevel.CRITICAL: 0,
            RiskLevel.HIGH: 1,
            RiskLevel.MEDIUM: 2,
            RiskLevel.LOW: 3,
        }
        min_level = risk_order.get(min_risk, 2)

        filtered = []
        for challenge in report.challenges:
            challenge_level = risk_order.get(challenge.risk_level, 4)
            if challenge_level <= min_level:
                filtered.append(challenge)

        return filtered

    def filter_by_type(
        self,
        report: ChallengeReport,
        challenge_types: list[ChallengeType],
    ) -> list[ChallengePoint]:
        """Filter challenges by type.

        Args:
            report: ChallengeReport to filter
            challenge_types: List of challenge types to include

        Returns:
            Filtered list of challenges
        """
        return [
            c for c in report.challenges
            if c.challenge_type in challenge_types
        ]

    def filter_by_rule(
        self,
        report: ChallengeReport,
        rule_ids: list[str],
    ) -> list[ChallengePoint]:
        """Filter challenges by related rule IDs.

        Args:
            report: ChallengeReport to filter
            rule_ids: List of rule IDs to filter by

        Returns:
            Filtered list of challenges
        """
        return [
            c for c in report.challenges
            if any(rid in c.related_rules for rid in rule_ids)
        ]

    def get_top_n(
        self,
        report: ChallengeReport,
        n: int = 5,
    ) -> list[ChallengePoint]:
        """Get top N highest priority challenges.

        Args:
            report: ChallengeReport to get top challenges from
            n: Number of challenges to return

        Returns:
            Top N prioritized challenges
        """
        prioritized = self.prioritize(report)
        return prioritized[:n]

    def get_critical_and_high(
        self,
        report: ChallengeReport,
    ) -> list[ChallengePoint]:
        """Get all critical and high risk challenges.

        Args:
            report: ChallengeReport to filter

        Returns:
            List of critical and high risk challenges
        """
        return self.filter_by_risk(report, min_risk=RiskLevel.HIGH)

    def group_by_risk(
        self,
        report: ChallengeReport,
    ) -> dict[RiskLevel, list[ChallengePoint]]:
        """Group challenges by risk level.

        Args:
            report: ChallengeReport to group

        Returns:
            Dictionary mapping risk level to list of challenges
        """
        grouped = {
            RiskLevel.CRITICAL: [],
            RiskLevel.HIGH: [],
            RiskLevel.MEDIUM: [],
            RiskLevel.LOW: [],
        }

        for challenge in report.challenges:
            grouped[challenge.risk_level].append(challenge)

        return grouped

    def group_by_type(
        self,
        report: ChallengeReport,
    ) -> dict[ChallengeType, list[ChallengePoint]]:
        """Group challenges by type.

        Args:
            report: ChallengeReport to group

        Returns:
            Dictionary mapping challenge type to list of challenges
        """
        grouped: dict[ChallengeType, list[ChallengePoint]] = {}

        for challenge in report.challenges:
            if challenge.challenge_type not in grouped:
                grouped[challenge.challenge_type] = []
            grouped[challenge.challenge_type].append(challenge)

        return grouped

    def calculate_defense_priority(
        self,
        challenge: ChallengePoint,
        has_defense: bool = False,
        defense_strength: float = 0.0,
    ) -> float:
        """Calculate defense priority score for a challenge.

        Higher score = higher priority to address in defense.

        Args:
            challenge: Challenge to calculate priority for
            has_defense: Whether defense has been provided
            defense_strength: Strength of existing defense (0.0-1.0)

        Returns:
            Priority score (0.0-1.0)
        """
        # Base priority from risk
        risk_priority = {
            RiskLevel.CRITICAL: 1.0,
            RiskLevel.HIGH: 0.75,
            RiskLevel.MEDIUM: 0.5,
            RiskLevel.LOW: 0.25,
        }
        base = risk_priority.get(challenge.risk_level, 0.5)

        # Adjust if already has defense
        if has_defense:
            # Lower priority if defense exists and is strong
            base *= (1.0 - defense_strength * 0.5)
        else:
            # Higher priority if no defense yet
            base *= 1.2

        return min(base, 1.0)

    def get_defense_priority_list(
        self,
        report: ChallengeReport,
        existing_defenses: dict[str, tuple[bool, float]],
    ) -> list[tuple[ChallengePoint, float]]:
        """Get prioritized list of challenges for defense.

        Args:
            report: ChallengeReport to prioritize
            existing_defenses: Dict mapping challenge_id to (has_defense, strength)

        Returns:
            List of (challenge, priority) tuples sorted by priority
        """
        prioritized = []

        for challenge in report.challenges:
            has_defense, strength = existing_defenses.get(
                challenge.challenge_id, (False, 0.0)
            )
            priority = self.calculate_defense_priority(
                challenge=challenge,
                has_defense=has_defense,
                defense_strength=strength,
            )
            prioritized.append((challenge, priority))

        # Sort by priority descending
        prioritized.sort(key=lambda x: x[1], reverse=True)

        return prioritized


def summarize_challenge_distribution(report: ChallengeReport) -> dict:
    """Summarize the distribution of challenges in a report.

    Args:
        report: ChallengeReport to summarize

    Returns:
        Dictionary with distribution summary
    """
    by_risk = {
        "critical": report.critical_count,
        "high": report.high_count,
        "medium": report.medium_count,
        "low": report.low_count,
    }

    by_type: dict[str, int] = {}
    for challenge in report.challenges:
        type_name = challenge.challenge_type.value
        by_type[type_name] = by_type.get(type_name, 0) + 1

    return {
        "total": report.total_challenges,
        "by_risk": by_risk,
        "by_type": by_type,
        "overall_risk_score": report.overall_risk_score,
        "open_count": len(report.get_open_challenges()),
    }