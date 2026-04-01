"""Score formatting utilities.

Provides formatting functions for displaying scores
in various formats (text, JSON, HTML, etc.).
"""

from typing import Optional
from dataclasses import dataclass

from scoring.overall_score import OverallScore


# Color schemes for different score levels
SCORE_COLORS = {
    "强": "#28a745",      # Green
    "较强": "#5cb85c",    # Light green
    "中等": "#ffc107",    # Yellow
    "较弱": "#fd7e14",    # Orange
    "很弱": "#dc3545",    # Red
}

SCORE_BACKGROUNDS = {
    "强": "#d4edda",
    "较强": "#c3e6cb",
    "中等": "#fff3cd",
    "较弱": "#ffe5d0",
    "很弱": "#f8d7da",
}


def format_score(score: float, decimals: int = 2) -> str:
    """Format a score as a percentage string.

    Args:
        score: Score between 0.0 and 1.0
        decimals: Number of decimal places

    Returns:
        Formatted string like "85.5%"
    """
    return f"{score * 100:.{decimals}f}%"


def get_score_color(score: float) -> str:
    """Get color for a numeric score.

    Args:
        score: Score between 0.0 and 1.0

    Returns:
        Hex color code
    """
    if score >= 0.85:
        return SCORE_COLORS["强"]
    elif score >= 0.70:
        return SCORE_COLORS["较强"]
    elif score >= 0.55:
        return SCORE_COLORS["中等"]
    elif score >= 0.40:
        return SCORE_COLORS["较弱"]
    else:
        return SCORE_COLORS["很弱"]


def get_score_badge(level: str) -> str:
    """Get a formatted badge for a score level.

    Args:
        level: Score level string

    Returns:
        Formatted badge string
    """
    return f"[{level}]"


def get_score_background(level: str) -> str:
    """Get background color for a score level.

    Args:
        level: Score level string

    Returns:
        Hex background color code
    """
    return SCORE_BACKGROUNDS.get(level, "#f8f9fa")


@dataclass
class FormattedScoreBlock:
    """A formatted block of score information."""
    title: str
    score: float
    level: str
    color: str
    background: str
    details: list[str]

    def to_text(self) -> str:
        """Format as plain text."""
        lines = [
            f"{self.title}: {format_score(self.score)} {get_score_badge(self.level)}",
        ]
        if self.details:
            for detail in self.details:
                lines.append(f"  - {detail}")
        return "\n".join(lines)

    def to_markdown(self) -> str:
        """Format as Markdown."""
        lines = [
            f"### {self.title}",
            f"| 指标 | 值 |",
            f"|------|-----|",
            f"| 得分 | {format_score(self.score)} |",
            f"| 等级 | {self.level} |",
        ]
        if self.details:
            lines.append("")
            lines.append("**详情:**")
            for detail in self.details:
                lines.append(f"- {detail}")
        return "\n".join(lines)


class ScoreFormatter:
    """Formats OverallScore for various output formats."""

    def __init__(self, overall_score: OverallScore):
        self.score = overall_score

    def format_text(self) -> str:
        """Format as plain text report.

        Returns:
            Plain text formatted report
        """
        lines = [
            "=" * 50,
            "辩护强度评分报告",
            "=" * 50,
            "",
            f"综合评分: {format_score(self.score.overall)} {get_score_badge(self.score.level)}",
            f"评价: {self.score.level_description}",
            "",
            "-" * 50,
            "各维度评分:",
            "",
            f"  完整性: {format_score(self.score.completeness.total_score)}",
            f"    - 缺失项: {', '.join(self.score.completeness.missing_elements) if self.score.completeness.missing_elements else '无'}",
            "",
            f"  一致性: {format_score(self.score.consistency.total_score)}",
            f"    - 矛盾项: {', '.join(self.score.consistency.inconsistencies) if self.score.consistency.inconsistencies else '无'}",
            "",
            f"  可解释性: {format_score(self.score.explainability.total_score)}",
            f"    - 问题: {', '.join(self.score.explainability.issues) if self.score.explainability.issues else '无'}",
            "",
            "-" * 50,
            "权重贡献:",
        ]

        for dim, contrib in self.score.weighted_contributions.items():
            lines.append(f"  {dim}: {format_score(contrib)}")

        if self.score.priority_fixes:
            lines.append("")
            lines.append("优先改进:")
            for fix in self.score.priority_fixes:
                lines.append(f"  - {fix}")

        if self.score.recommendations:
            lines.append("")
            lines.append("改进建议:")
            for rec in self.score.recommendations:
                lines.append(f"  - {rec}")

        lines.append("")
        lines.append("=" * 50)

        return "\n".join(lines)

    def format_markdown(self) -> str:
        """Format as Markdown report.

        Returns:
            Markdown formatted report
        """
        lines = [
            "# 辩护强度评分报告",
            "",
            f"**综合评分**: {format_score(self.score.overall)} {get_score_badge(self.score.level)}",
            "",
            f"**评价**: {self.score.level_description}",
            "",
            "---",
            "",
            "## 各维度评分",
            "",
            "| 维度 | 得分 | 等级 | 详情 |",
            "|------|------|------|------|",
        ]

        # Completeness
        comp = self.score.completeness
        missing = ", ".join(comp.missing_elements[:2]) if comp.missing_elements else "无"
        lines.append(f"| 完整性 | {format_score(comp.total_score)} | {self._get_level(comp.total_score)} | 缺失: {missing} |")

        # Consistency
        cons = self.score.consistency
        incons = ", ".join(cons.inconsistencies[:2]) if cons.inconsistencies else "无"
        lines.append(f"| 一致性 | {format_score(cons.total_score)} | {self._get_level(cons.total_score)} | 矛盾: {incons} |")

        # Explainability
        expl = self.score.explainability
        issues = ", ".join(expl.issues[:2]) if expl.issues else "无"
        lines.append(f"| 可解释性 | {format_score(expl.total_score)} | {self._get_level(expl.total_score)} | 问题: {issues} |")

        lines.append("")
        lines.append("---")
        lines.append("")
        lines.append("## 贡献度分析")

        for dim, contrib in self.score.weighted_contributions.items():
            bar = self._make_bar(contrib)
            lines.append(f"- **{dim}**: {format_score(contrib)} {bar}")

        if self.score.priority_fixes:
            lines.append("")
            lines.append("## 优先改进")
            for fix in self.score.priority_fixes:
                lines.append(f"- {fix}")

        if self.score.recommendations:
            lines.append("")
            lines.append("## 改进建议")
            for rec in self.score.recommendations:
                lines.append(f"- {rec}")

        return "\n".join(lines)

    def format_html(self) -> str:
        """Format as HTML snippet.

        Returns:
            HTML formatted report
        """
        bg_color = get_score_background(self.score.level)
        text_color = get_score_color(self.score.overall)

        html = f"""
<div class="score-report" style="border: 1px solid #ddd; border-radius: 8px; padding: 16px; margin: 8px 0; background: {bg_color};">
  <h3 style="margin-top: 0;">辩护强度评分报告</h3>
  <div style="display: flex; align-items: baseline; gap: 12px; margin-bottom: 12px;">
    <span style="font-size: 32px; font-weight: bold; color: {text_color};">{format_score(self.score.overall)}</span>
    <span style="font-size: 18px; color: {text_color};">{get_score_badge(self.score.level)}</span>
  </div>
  <p style="color: #666;">{self.score.level_description}</p>
"""

        # Dimension breakdown
        html += """
  <table style="width: 100%; border-collapse: collapse; margin: 12px 0;">
    <tr style="background: #f8f9fa;">
      <th style="padding: 8px; text-align: left; border: 1px solid #ddd;">维度</th>
      <th style="padding: 8px; text-align: right; border: 1px solid #ddd;">得分</th>
      <th style="padding: 8px; text-align: left; border: 1px solid #ddd;">详情</th>
    </tr>
"""

        comp = self.score.completeness
        html += f"""
    <tr>
      <td style="padding: 8px; border: 1px solid #ddd;">完整性</td>
      <td style="padding: 8px; text-align: right; border: 1px solid #ddd; color: {get_score_color(comp.total_score)};">{format_score(comp.total_score)}</td>
      <td style="padding: 8px; border: 1px solid #ddd; font-size: 12px;">{', '.join(comp.missing_elements[:2]) or '无缺失'}</td>
    </tr>
"""

        cons = self.score.consistency
        html += f"""
    <tr>
      <td style="padding: 8px; border: 1px solid #ddd;">一致性</td>
      <td style="padding: 8px; text-align: right; border: 1px solid #ddd; color: {get_score_color(cons.total_score)};">{format_score(cons.total_score)}</td>
      <td style="padding: 8px; border: 1px solid #ddd; font-size: 12px;">{', '.join(cons.inconsistencies[:2]) or '无矛盾'}</td>
    </tr>
"""

        expl = self.score.explainability
        html += f"""
    <tr>
      <td style="padding: 8px; border: 1px solid #ddd;">可解释性</td>
      <td style="padding: 8px; text-align: right; border: 1px solid #ddd; color: {get_score_color(expl.total_score)};">{format_score(expl.total_score)}</td>
      <td style="padding: 8px; border: 1px solid #ddd; font-size: 12px;">{', '.join(expl.issues[:2]) or '无问题'}</td>
    </tr>
</table>
"""

        if self.score.recommendations:
            html += "<h4>改进建议:</h4><ul>"
            for rec in self.score.recommendations[:3]:
                html += f"<li>{rec}</li>"
            html += "</ul>"

        html += "</div>"
        return html

    def format_json(self) -> dict:
        """Format as JSON-serializable dict.

        Returns:
            Dictionary representation
        """
        return self.score.to_dict()

    def _get_level(self, score: float) -> str:
        """Get level string for a score."""
        if score >= 0.85:
            return "强"
        elif score >= 0.70:
            return "较强"
        elif score >= 0.55:
            return "中等"
        elif score >= 0.40:
            return "较弱"
        else:
            return "很弱"

    def _make_bar(self, value: float, width: int = 20) -> str:
        """Create a simple ASCII progress bar.

        Args:
            value: Value between 0.0 and 1.0
            width: Bar width in characters

        Returns:
            ASCII progress bar string
        """
        filled = int(value * width)
        empty = width - filled
        return f"[{'#' * filled}{'-' * empty}]"