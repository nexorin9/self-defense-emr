"""Table visualization for CLI output.

Provides ASCII-based table formatting for displaying
challenges, scores, and other structured data.
"""

from typing import Optional
from dataclasses import dataclass

from models.challenge import ChallengePoint, ChallengeReport, RiskLevel


@dataclass
class TableColumn:
    """Column definition for a table."""
    header: str
    width: int
    align: str = "left"  # "left", "center", "right"


class TableVisualizer:
    """ASCII table visualizer for CLI output."""

    # Box drawing characters
    HORIZONTAL = "─"
    VERTICAL = "│"
    TOP_LEFT = "┌"
    TOP_RIGHT = "┐"
    BOTTOM_LEFT = "└"
    BOTTOM_RIGHT = "┘"
    TOP_MIDDLE = "┬"
    BOTTOM_MIDDLE = "┴"
    MIDDLE_MIDDLE = "┼"
    LEFT_MIDDLE = "├"
    RIGHT_MIDDLE = "┤"

    # Chinese risk level labels
    RISK_LABELS = {
        RiskLevel.CRITICAL: "严重",
        RiskLevel.HIGH: "高",
        RiskLevel.MEDIUM: "中",
        RiskLevel.LOW: "低",
    }

    # Challenge type labels
    TYPE_LABELS = {
        "timeliness": "时效性",
        "completeness": "完整性",
        "consistency": "一致性",
        "reasonableness": "合理性",
        "compliance": "合规性",
        "signature": "签名/资质",
        "drg": "DRG相关",
        "consent": "知情同意",
        "critical_value": "危急值",
        "transfusion": "输血合规",
        "formatted": "格式规范",
        "other": "其他",
    }

    def __init__(self):
        pass

    def _create_border(
        self,
        columns: list[TableColumn],
        corners: tuple[str, str, str, str, str],
        middle: str,
    ) -> str:
        """Create a table border line.

        Args:
            columns: List of column definitions
            corners: Tuple of (left, middle, right, top_char, bottom_char)

        Returns:
            Border line string
        """
        left, mid, right, top_char, bottom_char = corners
        parts = [left]
        for col in columns:
            parts.append(top_char * col.width)
            parts.append(mid)
        parts[-1] = right  # Replace last middle with right corner
        return "".join(parts)

    def _format_cell(
        self,
        content: str,
        width: int,
        align: str = "left",
    ) -> str:
        """Format cell content to fit column width.

        Args:
            content: Cell content
            width: Column width
            align: Alignment ("left", "center", "right")

        Returns:
            Formatted cell string
        """
        content_len = len(content)
        if content_len > width:
            # Truncate with ellipsis
            return content[:width - 1] + "…"

        padding = width - content_len
        if align == "left":
            return content + " " * padding
        elif align == "right":
            return " " * padding + content
        else:  # center
            left_pad = padding // 2
            right_pad = padding - left_pad
            return " " * left_pad + content + " " * right_pad

    def _create_row(
        self,
        columns: list[TableColumn],
        values: list[str],
    ) -> str:
        """Create a table row.

        Args:
            columns: Column definitions
            values: Row values (must match column count)

        Returns:
            Row string
        """
        parts = [self.VERTICAL]
        for col, val in zip(columns, values):
            parts.append(" ")
            parts.append(self._format_cell(val, col.width, col.align))
            parts.append(" ")
            parts.append(self.VERTICAL)
        return "".join(parts)

    def render_challenge_table(
        self,
        report: ChallengeReport,
        max_rows: Optional[int] = None,
    ) -> str:
        """Render challenge report as an ASCII table.

        Args:
            report: Challenge report to display
            max_rows: Maximum number of rows to display (None for all)

        Returns:
            Formatted table string
        """
        columns = [
            TableColumn("序号", 4, "center"),
            TableColumn("风险", 6, "center"),
            TableColumn("类型", 10, "center"),
            TableColumn("质疑要点", 50, "left"),
        ]

        # Build table
        lines = []

        # Header
        header = self._create_row(
            columns,
            [c.header for c in columns],
        )
        lines.append(self._create_border(
            columns,
            (self.TOP_LEFT, self.TOP_MIDDLE, self.TOP_RIGHT, self.HORIZONTAL, self.HORIZONTAL),
        ))
        lines.append(header)
        lines.append(self._create_border(
            columns,
            (self.LEFT_MIDDLE, self.MIDDLE_MIDDLE, self.RIGHT_MIDDLE, self.HORIZONTAL, self.HORIZONTAL),
        ))

        # Data rows
        challenges = report.challenges[:max_rows] if max_rows else report.challenges
        for i, challenge in enumerate(challenges, 1):
            risk = self.RISK_LABELS.get(challenge.risk_level, "未知")
            challenge_type = self.TYPE_LABELS.get(
                challenge.challenge_type.value if hasattr(challenge.challenge_type, 'value') else challenge.challenge_type,
                "其他"
            )
            title = challenge.title[:47] + "…" if len(challenge.title) > 50 else challenge.title

            row = self._create_row(
                columns,
                [str(i), risk, challenge_type, title],
            )
            lines.append(row)

        # Footer with count
        lines.append(self._create_border(
            columns,
            (self.BOTTOM_LEFT, self.BOTTOM_MIDDLE, self.BOTTOM_RIGHT, self.HORIZONTAL, self.HORIZONTAL),
        ))

        # Summary line
        total = report.total_challenges
        shown = len(challenges)
        if max_rows and total > max_rows:
            summary = f"显示 {shown}/{total} 项质疑"
        else:
            summary = f"共 {total} 项质疑"

        lines.append(f"\n{summary}")

        return "\n".join(lines)

    def render_score_table(
        self,
        completeness: float,
        consistency: float,
        explainability: float,
        overall: float,
        level: str,
    ) -> str:
        """Render score summary as an ASCII table.

        Args:
            completeness: Completeness score (0-1)
            consistency: Consistency score (0-1)
            explainability: Explainability score (0-1)
            overall: Overall score (0-1)
            level: Defense level label

        Returns:
            Formatted table string
        """
        columns = [
            TableColumn("评估维度", 16, "center"),
            TableColumn("得分", 10, "center"),
            TableColumn("可视化", 20, "left"),
        ]

        lines = []

        # Header
        lines.append(self._create_border(
            columns,
            (self.TOP_LEFT, self.TOP_MIDDLE, self.TOP_RIGHT, self.HORIZONTAL, self.HORIZONTAL),
        ))
        lines.append(self._create_row(
            columns,
            [c.header for c in columns],
        ))
        lines.append(self._create_border(
            columns,
            (self.LEFT_MIDDLE, self.MIDDLE_MIDDLE, self.RIGHT_MIDDLE, self.HORIZONTAL, self.HORIZONTAL),
        ))

        # Score rows
        scores = [
            ("完整性", completeness),
            ("一致性", consistency),
            ("可解释性", explainability),
            ("综合评分", overall),
        ]

        for dim, score in scores:
            bar = self._score_bar(score)
            value = f"{score * 100:.1f}%"
            row = self._create_row(columns, [dim, value, bar])
            lines.append(row)

        lines.append(self._create_border(
            columns,
            (self.BOTTOM_LEFT, self.BOTTOM_MIDDLE, self.BOTTOM_RIGHT, self.HORIZONTAL, self.HORIZONTAL),
        ))

        # Level summary
        lines.append(f"\n辩护强度等级: {level}")

        return "\n".join(lines)

    def _score_bar(self, score: float, width: int = 16) -> str:
        """Create a visual score bar.

        Args:
            score: Score value (0-1)
            width: Bar width in characters

        Returns:
            ASCII bar string
        """
        filled = int(score * width)
        empty = width - filled
        # Use block characters for better visual
        return "█" * filled + "░" * empty

    def render_risk_summary(self, report: ChallengeReport) -> str:
        """Render risk level summary.

        Args:
            report: Challenge report

        Returns:
            Formatted risk summary
        """
        lines = []
        lines.append("风险分布:")

        total = max(report.total_challenges, 1)

        risk_data = [
            ("严重", report.critical_count, self.RISK_LABELS[RiskLevel.CRITICAL]),
            ("高", report.high_count, self.RISK_LABELS[RiskLevel.HIGH]),
            ("中", report.medium_count, self.RISK_LABELS[RiskLevel.MEDIUM]),
            ("低", report.low_count, self.RISK_LABELS[RiskLevel.LOW]),
        ]

        for risk, count, label in risk_data:
            bar_len = int((count / total) * 20)
            bar = "█" * bar_len + "░" * (20 - bar_len)
            pct = (count / total) * 100
            lines.append(f"  [{risk}] {bar} {count}项 ({pct:.1f}%)")

        return "\n".join(lines)