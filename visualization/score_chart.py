"""Score chart visualization for CLI output.

Provides ASCII-based charts for displaying
score comparisons and distributions.
"""

from typing import Optional


class ScoreChartVisualizer:
    """ASCII chart visualizer for score display."""

    # Chart characters
    BLOCK = "█"
    HALF_BLOCK = "▌"
    EMPTY = "░"
    VERTICAL_BAR = "│"

    def __init__(self):
        pass

    def horizontal_bar_chart(
        self,
        data: dict[str, float],
        width: int = 40,
        show_labels: bool = True,
        show_values: bool = True,
    ) -> str:
        """Create a horizontal bar chart.

        Args:
            data: Dict of label -> score (0-1)
            width: Bar width in characters
            show_labels: Whether to show labels
            show_values: Whether to show numeric values

        Returns:
            Formatted bar chart string
        """
        lines = []

        for label, score in data.items():
            # Calculate bar length
            score = max(0.0, min(1.0, score))  # Clamp to 0-1
            filled = int(score * width)
            empty = width - filled

            # Build bar
            bar = self.BLOCK * filled + self.EMPTY * empty

            # Format line
            if show_labels and show_values:
                lines.append(f"{label:<12} [{bar}] {score * 100:5.1f}%")
            elif show_labels:
                lines.append(f"{label:<12} [{bar}]")
            elif show_values:
                lines.append(f"[{bar}] {score * 100:5.1f}%")
            else:
                lines.append(f"[{bar}]")

        return "\n".join(lines)

    def vertical_bar_chart(
        self,
        data: dict[str, float],
        height: int = 10,
        show_labels: bool = True,
    ) -> str:
        """Create a vertical bar chart.

        Args:
            data: Dict of label -> score (0-1)
            height: Chart height in rows
            show_labels: Whether to show labels

        Returns:
            Formatted bar chart string
        """
        if not data:
            return "(无数据)"

        labels = list(data.keys())
        values = list(data.values())
        max_label_len = max(len(str(l)) for l in labels) if labels else 0

        lines = []

        # Draw chart from top to bottom
        for row in range(height, -1, -1):
            line_parts = []

            for i, (label, value) in enumerate(zip(labels, values)):
                scaled_value = value * height
                if scaled_value >= row:
                    line_parts.append(f"{self.BLOCK}  ")
                else:
                    line_parts.append(f"{self.EMPTY}  ")

            if show_labels:
                # Find which label this row corresponds to (simplified)
                if row == height:
                    label_row = labels[0] if labels else ""
                    lines.append(f"{label_row:<{max_label_len}} " + "".join(line_parts))
                elif row == 0:
                    label_row = labels[-1] if labels else ""
                    lines.append(f"{label_row:<{max_label_len}} " + "".join(line_parts))
                else:
                    lines.append(" " * max_label_len + " " + "".join(line_parts))
            else:
                lines.append(" " + "".join(line_parts))

        # X-axis
        if show_labels:
            axis_labels = "  ".join(str(l)[:2] for l in labels)
            lines.append(" " * max_label_len + " " + "-" * (len(labels) * 3))
            lines.append(" " * max_label_len + " " + axis_labels)

        return "\n".join(lines)

    def radar_chart_simple(
        self,
        dimensions: list[str],
        scores: list[float],
        width: int = 40,
    ) -> str:
        """Create a simplified radar/spider chart.

        Args:
            dimensions: List of dimension names
            scores: List of scores (0-1) matching dimensions
            width: Chart width

        Returns:
            Formatted radar chart string
        """
        lines = []
        lines.append("雷达图 (简化版)")
        lines.append("")

        if not dimensions:
            return "(无数据)"

        # Draw concentric circles
        num_rings = 4
        center = width // 2

        # Ring labels (percentages)
        for ring in range(num_rings, 0, -1):
            ring_value = ring / num_rings
            ring_radius = int(ring_value * (center - 5))

            # Draw ring
            row = [" "] * (width + 10)
            for angle_idx in range(len(dimensions)):
                angle = (angle_idx / len(dimensions)) * 2 * 3.14159
                x = int(center + ring_radius * (angle_idx - len(dimensions)/2) / (len(dimensions)/2) * 0.5)
                x = max(0, min(width + 9, x))
                row[x] = self.EMPTY

            # Show percentage at top
            if ring == num_rings:
                lines.append(f"100%".center(width + 10))
            else:
                lines.append("".join(row))

        # Draw axes and labels
        axis_line = "-" * (width + 10)
        lines.append(axis_line)

        # Dimension labels
        dim_scores = list(zip(dimensions, scores))
        label_row = []
        for dim, score in dim_scores:
            label = dim[:6]
            label_row.append(f"{label}({score:.0%})".center(8))

        lines.append("".join(label_row))
        lines.append(axis_line)

        return "\n".join(lines)

    def score_comparison_chart(
        self,
        dimensions: dict[str, float],
        thresholds: Optional[dict[str, float]] = None,
        width: int = 50,
    ) -> str:
        """Create a score comparison chart with threshold indicators.

        Args:
            dimensions: Dict of dimension -> score (0-1)
            thresholds: Optional dict of dimension -> threshold (0-1)
            width: Bar width

        Returns:
            Formatted comparison chart string
        """
        lines = []
        lines.append("辩护强度评分")
        lines.append("=" * (width + 20))
        lines.append("")

        if not dimensions:
            return "(无数据)"

        max_label_len = max(len(str(k)) for k in dimensions.keys()) if dimensions else 0

        for dim, score in dimensions.items():
            score = max(0.0, min(1.0, score))
            filled = int(score * width)
            empty = width - filled

            # Color indicator based on score
            if score >= 0.8:
                indicator = "✓ 强"
            elif score >= 0.6:
                indicator = "● 中"
            elif score >= 0.4:
                indicator = "○ 弱"
            else:
                indicator = "✗ 很弱"

            bar = self.BLOCK * filled + self.EMPTY * empty
            lines.append(f"{str(dim):<{max_label_len}} [{bar}] {score*100:5.1f}% {indicator}")

            # Show threshold if provided
            if thresholds and dim in thresholds:
                thresh = thresholds[dim]
                thresh_pos = int(thresh * width)
                thresh_marker = " " * thresh_pos + "▲"
                lines.append(" " * (max_label_len + 2) + "[" + thresh_marker + "] 阈值")

        lines.append("")
        return "\n".join(lines)

    def progress_gauge(
        self,
        score: float,
        label: str = "综合评分",
        width: int = 30,
    ) -> str:
        """Create a progress gauge.

        Args:
            score: Score value (0-1)
            label: Label for the gauge
            width: Gauge width

        Returns:
            Formatted gauge string
        """
        score = max(0.0, min(1.0, score))
        filled = int(score * width)
        empty = width - filled

        # Arrow indicator
        arrow_pos = filled
        gauge = list(self.EMPTY * width)
        gauge[max(0, arrow_pos - 1)] = ">"
        gauge[arrow_pos - 1] = self.BLOCK if arrow_pos > 0 else self.EMPTY

        lines = []
        lines.append(f"{label}")
        lines.append(f"0%{''.join(gauge)}100%")
        lines.append(f"     {score * 100:.1f}%")

        # Level description
        if score >= 0.85:
            level = "强 - 辩护依据充分"
        elif score >= 0.70:
            level = "较强 - 有一定说服力"
        elif score >= 0.55:
            level = "中等 - 存在改进空间"
        elif score >= 0.40:
            level = "较弱 - 说服力不足"
        else:
            level = "很弱 - 难以自证"

        lines.append(f"等级: {level}")

        return "\n".join(lines)

    def dimension_breakdown_chart(
        self,
        breakdown: dict[str, dict[str, float]],
        width: int = 40,
    ) -> str:
        """Create a multi-dimensional breakdown chart.

        Args:
            breakdown: Dict of dimension -> sub_dimension -> score
            width: Bar width per dimension

        Returns:
            Formatted breakdown chart string
        """
        lines = []
        lines.append("评分维度分解")
        lines.append("")

        for dim_name, sub_dims in breakdown.items():
            lines.append(f"【{dim_name}】")

            for sub_name, score in sub_dims.items():
                score = max(0.0, min(1.0, score))
                filled = int(score * width)
                bar = self.BLOCK * filled + self.EMPTY * (width - filled)
                lines.append(f"  {sub_name:<20} [{bar}] {score*100:5.1f}%")

            lines.append("")

        return "\n".join(lines)

    def comparison_legend(self) -> str:
        """Return a legend for chart symbols.

        Returns:
            Legend string
        """
        return """
图例:
  █ (满格) - 得分高 / 达标
  ░ (空格) - 得分低 / 未达标
  >        - 当前值指示
  ▲       - 阈值标记
  ✓ 强    - 分数 >= 80%
  ● 中    - 分数 60-80%
  ○ 弱    - 分数 40-60%
  ✗ 很弱  - 分数 < 40%
"""