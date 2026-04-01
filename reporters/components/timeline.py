"""Dialogue timeline component for HTML reports."""

from dataclasses import dataclass
from typing import Optional
from enum import Enum


class DialogueRole(Enum):
    """Dialogue participant roles."""
    INSPECTOR = "inspector"
    DEFENDER = "defender"
    SYSTEM = "system"


@dataclass
class TimelineNode:
    """A single node in the dialogue timeline."""
    round_number: int
    challenge_title: str
    challenge_content: str
    risk_level: str
    defense_strength: float
    challenge_strength: float
    rebuttal_strength: float
    is_resolved: bool
    messages: list["TimelineMessage"]


@dataclass
class TimelineMessage:
    """A single message in the dialogue."""
    role: DialogueRole
    content: str
    timestamp: str


class DialogueTimeline:
    """Generates HTML timeline for multi-round dialogue."""

    def __init__(self, nodes: list[TimelineNode], title: str = "对话时间线"):
        self.nodes = nodes
        self.title = title

    def render(self) -> str:
        """Render the complete timeline as HTML."""
        if not self.nodes:
            return '<div class="timeline-empty">暂无对话记录</div>'

        html_parts = [
            f'<div class="timeline">',
            f'<h3 class="timeline-title">{self.title}</h3>',
            f'<div class="timeline-container">',
        ]

        for i, node in enumerate(self.nodes):
            is_last = i == len(self.nodes) - 1
            html_parts.append(self._render_node(node, i, is_last))

        html_parts.extend([
            '</div>',
            '</div>',
        ])

        return '\n'.join(html_parts)

    def _render_node(self, node: TimelineNode, index: int, is_last: bool) -> str:
        """Render a single timeline node."""
        # Determine colors based on resolution
        status_color = "#16a34a" if node.is_resolved else "#dc2626"
        status_text = "✓ 已解决" if node.is_resolved else "✗ 未解决"

        # Risk level indicator
        risk_badge = self._get_risk_badge(node.risk_level)

        # Strength scores
        defense_score = self._render_score(node.defense_strength, "辩护强度")
        challenge_score = self._render_score(node.challenge_strength, "质疑强度")
        rebuttal_score = self._render_score(node.rebuttal_strength, "反驳强度")

        # Messages summary
        messages_html = self._render_messages(node.messages)

        # Connector line between nodes
        connector = ""
        if not is_last:
            connector = '<div class="timeline-connector"></div>'

        return f'''
        <div class="timeline-node" data-round="{node.round_number}">
            <div class="timeline-marker" style="border-color: {status_color};">
                <span class="timeline-round">{node.round_number}</span>
            </div>
            {connector}
            <div class="timeline-content">
                <div class="timeline-header">
                    <h4 class="timeline-challenge-title">
                        第{node.round_number}轮: {node.challenge_title}
                        {risk_badge}
                    </h4>
                    <span class="timeline-status" style="color: {status_color};">{status_text}</span>
                </div>
                <div class="timeline-body">
                    <div class="timeline-challenge-content">
                        <strong>质疑内容:</strong>
                        <p>{node.challenge_content[:200]}{'...' if len(node.challenge_content) > 200 else ''}</p>
                    </div>
                    <div class="timeline-scores">
                        <div class="score-item">{defense_score}</div>
                        <div class="score-item">{challenge_score}</div>
                        <div class="score-item">{rebuttal_score}</div>
                    </div>
                    <div class="timeline-messages">
                        {messages_html}
                    </div>
                </div>
            </div>
        </div>
        '''

    def _render_messages(self, messages: list[TimelineMessage]) -> str:
        """Render the messages in a round."""
        if not messages:
            return ""

        html_parts = ['<div class="messages-container">']

        for msg in messages:
            role_class = f"message--{msg.role.value}"
            role_label = {
                DialogueRole.INSPECTOR: "🔍 检查官",
                DialogueRole.DEFENDER: "🛡️ 辩护方",
                DialogueRole.SYSTEM: "⚙️ 系统",
            }.get(msg.role, msg.role.value)

            html_parts.append(f'''
            <div class="message {role_class}">
                <div class="message-header">
                    <span class="message-role">{role_label}</span>
                    <span class="message-time">{msg.timestamp}</span>
                </div>
                <div class="message-content">
                    <p>{msg.content[:300]}{'...' if len(msg.content) > 300 else ''}</p>
                </div>
            </div>
            ''')

        html_parts.append('</div>')
        return '\n'.join(html_parts)

    def _get_risk_badge(self, risk_level: str) -> str:
        """Get HTML for risk level badge."""
        colors = {
            "critical": "#dc2626",
            "high": "#ea580c",
            "medium": "#ca8a04",
            "low": "#16a34a",
        }
        labels = {
            "critical": "严重",
            "high": "高",
            "medium": "中",
            "low": "低",
        }
        color = colors.get(risk_level, "#6b7280")
        label = labels.get(risk_level, risk_level)
        return f'<span class="risk-indicator" style="background-color: {color};">{label}</span>'

    def _render_score(self, score: float, label: str) -> str:
        """Render a score indicator."""
        if score >= 0.8:
            color = "#16a34a"
            strength = "强"
        elif score >= 0.6:
            color = "#ca8a04"
            strength = "中"
        elif score >= 0.4:
            color = "#ea580c"
            strength = "弱"
        else:
            color = "#dc2626"
            strength = "很弱"

        return f'''
        <div class="score-indicator">
            <span class="score-label">{label}:</span>
            <span class="score-bar" style="background-color: {color};">{strength} {score:.2f}</span>
        </div>
        '''


class SummaryTimeline:
    """Generates a compact summary timeline for overview sections."""

    def __init__(self, rounds: list[dict]):
        self.rounds = rounds

    def render(self) -> str:
        """Render a compact timeline summary."""
        if not self.rounds:
            return '<div class="timeline-summary-empty">暂无对话轮次</div>'

        html_parts = [
            '<div class="timeline-summary">',
            '<table class="timeline-table">',
            '<thead><tr>',
            '<th>轮次</th><th>质疑标题</th><th>辩护</th><th>质疑</th><th>反驳</th><th>结果</th>',
            '</tr></thead>',
            '<tbody>',
        ]

        for round_data in self.rounds:
            round_num = round_data.get("round_number", "?")
            title = round_data.get("challenge_title", "")[:25]
            if len(round_data.get("challenge_title", "")) > 25:
                title += "..."

            defense = round_data.get("defense_strength_score", 0)
            challenge = round_data.get("challenge_strength_score", 0)
            rebuttal = round_data.get("rebuttal_strength_score", 0)
            is_resolved = round_data.get("is_resolved", False)

            html_parts.append('<tr>')
            html_parts.append(f'<td class="cell-round">第{round_num}轮</td>')
            html_parts.append(f'<td class="cell-title">{title}</td>')
            html_parts.append(f'<td class="cell-score">{self._score_cell(defense)}</td>')
            html_parts.append(f'<td class="cell-score">{self._score_cell(challenge)}</td>')
            html_parts.append(f'<td class="cell-score">{self._score_cell(rebuttal)}</td>')
            html_parts.append(f'<td class="cell-status">{"✓" if is_resolved else "✗"}</td>')
            html_parts.append('</tr>')

        html_parts.extend([
            '</tbody>',
            '</table>',
            '</div>',
        ])

        return '\n'.join(html_parts)

    def _score_cell(self, score: float) -> str:
        """Render a score cell with color coding."""
        if score >= 0.8:
            color = "#16a34a"
        elif score >= 0.6:
            color = "#ca8a04"
        elif score >= 0.4:
            color = "#ea580c"
        else:
            color = "#dc2626"

        return f'<span class="mini-score" style="color: {color};">{score:.2f}</span>'