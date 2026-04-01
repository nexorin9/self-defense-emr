"""Risk level badge component for HTML reports."""

from enum import Enum


class RiskLevel(Enum):
    """Risk level enumeration."""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class BadgeStyle(Enum):
    """Badge style types."""
    FILLED = "filled"
    OUTLINE = "outline"
    PILL = "pill"


class RiskBadge:
    """Generates HTML badges for risk levels."""

    # Color schemes for different risk levels
    COLORS = {
        RiskLevel.CRITICAL: {
            "bg": "#dc2626",
            "text": "#ffffff",
            "border": "#dc2626",
        },
        RiskLevel.HIGH: {
            "bg": "#ea580c",
            "text": "#ffffff",
            "border": "#ea580c",
        },
        RiskLevel.MEDIUM: {
            "bg": "#ca8a04",
            "text": "#ffffff",
            "border": "#ca8a04",
        },
        RiskLevel.LOW: {
            "bg": "#16a34a",
            "text": "#ffffff",
            "border": "#16a34a",
        },
    }

    # Labels
    LABELS = {
        RiskLevel.CRITICAL: "严重",
        RiskLevel.HIGH: "高风险",
        RiskLevel.MEDIUM: "中风险",
        RiskLevel.LOW: "低风险",
    }

    def __init__(
        self,
        risk_level: RiskLevel,
        style: BadgeStyle = BadgeStyle.FILLED,
        show_icon: bool = True,
    ):
        self.risk_level = risk_level
        self.style = style
        self.show_icon = show_icon

    def render(self) -> str:
        """Render the badge as HTML."""
        colors = self.COLORS.get(self.risk_level, self.COLORS[RiskLevel.LOW])
        label = self.LABELS.get(self.risk_level, "未知")
        icon = self._get_icon() if self.show_icon else ""

        if self.style == BadgeStyle.FILLED:
            return self._render_filled(colors, label, icon)
        elif self.style == BadgeStyle.OUTLINE:
            return self._render_outline(colors, label, icon)
        elif self.style == BadgeStyle.PILL:
            return self._render_pill(colors, label, icon)
        return self._render_filled(colors, label, icon)

    def _render_filled(self, colors: dict, label: str, icon: str) -> str:
        """Render filled style badge."""
        return (
            f'<span class="risk-badge risk-badge--{self.risk_level.value}" '
            f'style="background-color: {colors["bg"]}; color: {colors["text"]}; '
            f'border: 1px solid {colors["border"]};">{icon}{label}</span>'
        )

    def _render_outline(self, colors: dict, label: str, icon: str) -> str:
        """Render outline style badge."""
        return (
            f'<span class="risk-badge risk-badge--outline risk-badge--{self.risk_level.value}" '
            f'style="background-color: transparent; color: {colors["bg"]}; '
            f'border: 1px solid {colors["border"]};">{icon}{label}</span>'
        )

    def _render_pill(self, colors: dict, label: str, icon: str) -> str:
        """Render pill style badge."""
        return (
            f'<span class="risk-badge risk-badge--pill risk-badge--{self.risk_level.value}" '
            f'style="background-color: {colors["bg"]}; color: {colors["text"]}; '
            f'border: 1px solid {colors["border"]};">{icon}{label}</span>'
        )

    def _get_icon(self) -> str:
        """Get icon for risk level."""
        icons = {
            RiskLevel.CRITICAL: "🔴 ",
            RiskLevel.HIGH: "🟠 ",
            RiskLevel.MEDIUM: "🟡 ",
            RiskLevel.LOW: "🟢 ",
        }
        return icons.get(self.risk_level, "")


class ScoreBadge:
    """Generates HTML badges for scores."""

    @staticmethod
    def render_score(score: float, threshold_high: float = 0.8,
                     threshold_medium: float = 0.6, threshold_low: float = 0.4) -> str:
        """Render a score badge with color based on value.

        Args:
            score: Score value between 0.0 and 1.0
            threshold_high: Threshold for high/strong (default 0.8)
            threshold_medium: Threshold for medium (default 0.6)
            threshold_low: Threshold for low (default 0.4)
        """
        if score >= threshold_high:
            color = "#16a34a"  # Green - strong
            label = "强"
        elif score >= threshold_medium:
            color = "#ca8a04"  # Yellow - medium
            label = "中"
        elif score >= threshold_low:
            color = "#ea580c"  # Orange - weak
            label = "弱"
        else:
            color = "#dc2626"  # Red - very weak
            label = "很弱"

        return (
            f'<span class="score-badge" '
            f'style="background-color: {color}; color: white; '
            f'padding: 2px 8px; border-radius: 4px; font-size: 0.875rem;">'
            f'{label} ({score:.2f})</span>'
        )

    @staticmethod
    def render_progress_bar(score: float, width: int = 100) -> str:
        """Render a progress bar for a score.

        Args:
            score: Score value between 0.0 and 1.0
            width: Width of the progress bar in pixels
        """
        percentage = int(score * 100)
        if score >= 0.8:
            color = "#16a34a"
        elif score >= 0.6:
            color = "#ca8a04"
        elif score >= 0.4:
            color = "#ea580c"
        else:
            color = "#dc2626"

        return (
            f'<div class="progress-bar" style="width: {width}px; '
            f'background-color: #e5e7eb; border-radius: 4px; overflow: hidden;">'
            f'<div class="progress-bar__fill" style="width: {percentage}%; '
            f'background-color: {color}; height: 8px;"></div></div>'
            f'<span class="progress-bar__label">{percentage}%</span>'
        )


class StatusBadge:
    """Generates HTML badges for challenge status."""

    LABELS = {
        "open": ("待回应", "#6b7280"),
        "addressed": ("已回应", "#2563eb"),
        "resolved": ("已解决", "#16a34a"),
        "unresolved": ("未解决", "#dc2626"),
    }

    @classmethod
    def render(cls, status: str) -> str:
        """Render a status badge.

        Args:
            status: Status value (open, addressed, resolved, unresolved)
        """
        label, color = cls.LABELS.get(status, ("未知", "#6b7280"))
        return (
            f'<span class="status-badge" '
            f'style="background-color: {color}; color: white; '
            f'padding: 2px 8px; border-radius: 4px; font-size: 0.75rem;">'
            f'{label}</span>'
        )


class ChallengeTypeBadge:
    """Generates HTML badges for challenge types."""

    LABELS = {
        "timeliness": "时效性",
        "completeness": "完整性",
        "consistency": "一致性",
        "reasonableness": "合理性",
        "compliance": "合规性",
        "signature": "签名",
        "drg": "DRG",
        "consent": "知情同意",
        "critical_value": "危急值",
        "transfusion": "输血",
        "formatted": "格式化",
        "other": "其他",
    }

    @classmethod
    def render(cls, challenge_type: str) -> str:
        """Render a challenge type badge.

        Args:
            challenge_type: Challenge type value
        """
        label = cls.LABELS.get(challenge_type, challenge_type)
        return (
            f'<span class="type-badge" '
            f'style="background-color: #f3f4f6; color: #374151; '
            f'padding: 2px 8px; border-radius: 4px; font-size: 0.75rem; '
            f'border: 1px solid #d1d5db;">{label}</span>'
        )