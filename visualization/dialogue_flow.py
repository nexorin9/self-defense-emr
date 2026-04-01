"""Dialogue flow visualization for CLI output.

Provides ASCII-based visualization for displaying
multi-round dialogue between inspector and defender.
"""

from typing import Optional, Any


class DialogueFlowVisualizer:
    """ASCII dialogue flow visualizer for CLI output."""

    # Flow characters
    HORIZONTAL = "─"
    VERTICAL = "│"
    DOWN_RIGHT = "┌"
    DOWN_LEFT = "┐"
    UP_RIGHT = "└"
    UP_LEFT = "┘"
    T_RIGHT = "┬"
    T_LEFT = "┴"
    CROSS = "┼"
    VERTICAL_RIGHT = "├"
    VERTICAL_LEFT = "┤"

    # Role indicators
    INSPECTOR_CHAR = "📋"
    DEFENDER_CHAR = "🛡"
    SYSTEM_CHAR = "⚙"

    # Status indicators
    STATUS_OPEN = "○"
    STATUS_ADDRESSED = "◐"
    STATUS_RESOLVED = "●"
    STATUS_UNRESOLVED = "✗"

    def __init__(self):
        pass

    def _truncate(self, text: str, max_len: int) -> str:
        """Truncate text to max length."""
        if len(text) <= max_len:
            return text
        return text[:max_len - 1] + "…"

    def render_dialogue_timeline(
        self,
        dialogue_rounds: list,
        max_content_len: int = 50,
    ) -> str:
        """Render dialogue rounds as a timeline.

        Args:
            dialogue_rounds: List of DialogueRound objects
            max_content_len: Maximum content length to show

        Returns:
            Formatted timeline string
        """
        lines = []
        lines.append("💬 三轮对话流程")
        lines.append("")

        if not dialogue_rounds:
            lines.append("  (无对话记录)")
            return "\n".join(lines)

        for i, round_obj in enumerate(dialogue_rounds, 1):
            lines.append(f"┌{'─' * 60}┐")
            lines.append(f"│ 第 {i} 轮                                    │")

            # Challenge info
            challenge = self._truncate(round_obj.challenge_content, max_content_len)
            lines.append(f"│ {self.INSPECTOR_CHAR} 质疑: {challenge:<40} │")

            # Defender response
            defender_msgs = round_obj.get_defender_messages()
            if defender_msgs:
                defense = self._truncate(defender_msgs[0].content, max_content_len)
                lines.append(f"│ {self.DEFENDER_CHAR} 辩护: {defense:<40} │")
            else:
                lines.append(f"│ {self.DEFENDER_CHAR} 辩护: (待回复){' ' * 32} │")

            # Rebuttal if exists
            inspector_msgs = round_obj.get_inspector_messages()
            if len(inspector_msgs) > 1:
                rebuttal = self._truncate(inspector_msgs[-1].content, max_content_len)
                lines.append(f"│ {self.INSPECTOR_CHAR} 反驳: {rebuttal:<40} │")

            # Status
            status = self._get_status_indicator(round_obj)
            lines.append(f"│ 状态: {status}  {' ' * 48}│")
            lines.append(f"└{'─' * 60}┘")
            lines.append("")

        return "\n".join(lines)

    def _get_status_indicator(self, round_obj) -> str:
        """Get status indicator for a dialogue round."""
        status = round_obj.status.value if hasattr(round_obj.status, 'value') else str(round_obj.status)

        if status == "completed":
            if round_obj.is_resolved:
                return f"{self.STATUS_RESOLVED} 已解决"
            else:
                return f"{self.STATUS_UNRESOLVED} 未解决"
        elif status == "in_progress":
            return f"{self.STATUS_ADDRESSED} 处理中"
        else:
            return f"{self.STATUS_OPEN} 待处理"

    def render_dialogue_flowchart(
        self,
        dialogue_rounds: list,
        max_width: int = 70,
    ) -> str:
        """Render dialogue as a flowchart.

        Args:
            dialogue_rounds: List of DialogueRound objects
            max_width: Maximum width for each column

        Returns:
            Formatted flowchart string
        """
        lines = []
        lines.append("对话流程图")
        lines.append("")

        if not dialogue_rounds:
            lines.append("  (无对话记录)")
            return "\n".join(lines)

        # Header
        header = f"{'质疑':^{max_width}}"
        lines.append(header)
        lines.append("┌" + "─" * max_width + "┐")

        for i, round_obj in enumerate(dialogue_rounds):
            round_id = round_obj.round_number if hasattr(round_obj, 'round_number') else i + 1

            # Inspector challenge
            challenge_type = round_obj.challenge_type if hasattr(round_obj, 'challenge_type') else "general"
            challenge_title = self._truncate(round_obj.challenge_title, max_width - 10)
            lines.append(f"│{self.INSPECTOR_CHAR} [{challenge_type}] {challenge_title:<{max_width - 20}}│")

            # Arrow down
            lines.append("│" + " " * max_width + "│")
            lines.append("│" + " " * (max_width // 2) + "▼" + " " * (max_width // 2 - 1) + "│")

            # Defender response
            defender_msgs = round_obj.get_defender_messages()
            if defender_msgs:
                defense_preview = self._truncate(defender_msgs[0].content, max_width - 10)
                lines.append(f"│{self.DEFENDER_CHAR} 辩护: {defense_preview:<{max_width - 20}}│")
            else:
                lines.append(f"│{self.DEFENDER_CHAR} 辩护: (待回复)" + " " * (max_width - 22) + "│")

            # Status at the end
            status = self._get_status_indicator(round_obj)
            if i < len(dialogue_rounds) - 1:
                lines.append("│" + " " * max_width + "│")
                lines.append("└" + "─" * max_width + "┘")
                lines.append("│" + " " * max_width + "│")
            else:
                lines.append("│" + f" 状态: {status}" + " " * (max_width - 15) + "│")
                lines.append("└" + "─" * max_width + "┘")

        return "\n".join(lines)

    def render_round_detail(
        self,
        round_obj,
        show_messages: bool = True,
        max_content_len: int = 60,
    ) -> str:
        """Render detailed view of a single dialogue round.

        Args:
            round_obj: DialogueRound object
            show_messages: Whether to show all messages
            max_content_len: Maximum content length

        Returns:
            Formatted detail string
        """
        lines = []
        round_num = round_obj.round_number if hasattr(round_obj, 'round_number') else 1

        lines.append(f"第 {round_num} 轮对话详情")
        lines.append("=" * 60)

        # Round info
        lines.append(f"\n质疑 ID: {round_obj.challenge_id}")
        lines.append(f"质疑标题: {round_obj.challenge_title}")
        lines.append(f"质疑类型: {round_obj.challenge_type}")
        lines.append(f"风险等级: {round_obj.risk_level}")
        if round_obj.legal_basis:
            lines.append(f"法律依据: {round_obj.legal_basis}")

        # Challenge content
        lines.append(f"\n{self.INSPECTOR_CHAR} 质疑内容:")
        challenge = round_obj.challenge_content
        # Wrap text
        for i in range(0, len(challenge), max_content_len):
            lines.append(f"  {challenge[i:i+max_content_len]}")

        # Messages
        if show_messages:
            lines.append(f"\n对话记录:")
            for msg in round_obj.messages:
                role = msg.role.value if hasattr(msg.role, 'value') else str(msg.role)
                if role == "inspector":
                    char = self.INSPECTOR_CHAR
                elif role == "defender":
                    char = self.DEFENDER_CHAR
                else:
                    char = self.SYSTEM_CHAR

                content = msg.content
                for i in range(0, len(content), max_content_len):
                    lines.append(f"  {char} {content[i:i+max_content_len]}")

        # Scores
        lines.append(f"\n评分:")
        lines.append(f"  辩护强度: {round_obj.defense_strength_score * 100:.1f}%")
        lines.append(f"  质疑强度: {round_obj.challenge_strength_score * 100:.1f}%")
        lines.append(f"  反驳强度: {round_obj.rebuttal_strength_score * 100:.1f}%")

        # Resolution
        lines.append(f"\n状态: {self._get_status_indicator(round_obj)}")
        if round_obj.resolution_notes:
            lines.append(f"备注: {round_obj.resolution_notes}")

        return "\n".join(lines)

    def render_summary_table(
        self,
        dialogue_rounds: list,
    ) -> str:
        """Render dialogue summary as a table.

        Args:
            dialogue_rounds: List of DialogueRound objects

        Returns:
            Formatted summary table string
        """
        lines = []
        lines.append("对话摘要表")
        lines.append("")

        if not dialogue_rounds:
            return "(无对话记录)"

        # Header
        header = f"{'轮次':^6}|{'质疑标题':^25}|{'状态':^12}|{'辩护强度':^10}|{'结果':^10}"
        separator = "─" * 70
        lines.append(header)
        lines.append(separator)

        for round_obj in dialogue_rounds:
            round_num = round_obj.round_number if hasattr(round_obj, 'round_number') else "?"
            title = self._truncate(round_obj.challenge_title, 23)
            status = self._get_status_indicator(round_obj)
            defense_score = f"{round_obj.defense_strength_score * 100:.0f}%" if round_obj.defense_strength_score else "-"
            result = "已解决" if round_obj.is_resolved else "未解决"

            line = f"{round_num:^6}|{title:^25}|{status:^12}|{defense_score:^10}|{result:^10}"
            lines.append(line)

        lines.append(separator)

        # Summary
        total = len(dialogue_rounds)
        resolved = sum(1 for r in dialogue_rounds if r.is_resolved)
        lines.append(f"总计: {total} 轮 | 已解决: {resolved} | 未解决: {total - resolved}")

        return "\n".join(lines)

    def render_message_thread(
        self,
        messages: list,
        max_content_len: int = 60,
    ) -> str:
        """Render a thread of messages.

        Args:
            messages: List of DialogueMessage objects
            max_content_len: Maximum content length per line

        Returns:
            Formatted message thread
        """
        lines = []

        if not messages:
            return "(无消息)"

        for msg in messages:
            role = msg.role.value if hasattr(msg.role, 'value') else str(msg.role)

            if role == "inspector":
                char = self.INSPECTOR_CHAR
                prefix = "质疑"
            elif role == "defender":
                char = self.DEFENDER_CHAR
                prefix = "辩护"
            else:
                char = self.SYSTEM_CHAR
                prefix = "系统"

            content = msg.content
            # Word wrap
            wrapped = []
            for i in range(0, len(content), max_content_len):
                wrapped.append(content[i:i+max_content_len])

            lines.append(f"\n{char} {prefix}:")
            for w in wrapped:
                lines.append(f"  {w}")

        return "\n".join(lines)