"""Dialogue section generator for multi-round dialogue records."""

from typing import Optional
from dataclasses import dataclass

from dialogue.dialogue_round import DialogueRound, DialogueMessage, DialogueRole
from dialogue.multi_round_manager import MultiRoundDialogueResult
from models.challenge import ChallengeType, RiskLevel


@dataclass
class DialogueSectionConfig:
    """Configuration for dialogue section rendering."""
    show_timestamps: bool = True
    show_scores: bool = True
    show_system_messages: bool = False
    max_rounds_shown: int = 10


class DialogueSection:
    """Generates the dialogue section of the report."""

    def __init__(
        self,
        dialogue_result: MultiRoundDialogueResult,
        config: Optional[DialogueSectionConfig] = None,
    ):
        self.result = dialogue_result
        self.config = config or DialogueSectionConfig()

    def render(self) -> str:
        """Render the complete dialogue section as Markdown."""
        lines = [
            "## 三轮对话记录",
            "",
            f"**对话ID**: {self.result.dialogue_id}",
            "",
        ]

        # Summary
        lines.append("### 对话摘要")
        lines.append("")
        lines.append(f"- **总轮次**: {self.result.total_rounds}")
        lines.append(f"- **总消息数**: {self.result.total_turns}")
        lines.append(f"- **解决率**: {self.result.resolution_rate:.1%}")
        lines.append(f"- **最终裁定**: {self._verdict_label(self.result.final_verdict)}")
        lines.append(f"- **裁定理由**: {self.result.final_verdict_reason}")
        lines.append("")

        # Scores summary
        if self.config.show_scores and self.result.rounds:
            lines.append("### 评分概览")
            lines.append("")
            lines.append("| 轮次 | 质疑标题 | 辩护强度 | 质疑强度 | 反驳强度 | 结果 |")
            lines.append("|------|----------|---------|---------|---------|------|")

            for round_obj in self.result.rounds[:self.config.max_rounds_shown]:
                lines.append(self._render_round_summary_row(round_obj))

            lines.append("")

        # Detailed rounds
        lines.append("### 详细对话记录")
        lines.append("")

        for i, round_obj in enumerate(self.result.rounds[:self.config.max_rounds_shown], 1):
            lines.extend(self._render_round_detail(round_obj, i))

        if len(self.result.rounds) > self.config.max_rounds_shown:
            lines.append(
                f"*...还有 {len(self.result.rounds) - self.config.max_rounds_shown} 轮对话未显示*"
            )
            lines.append("")

        return "\n".join(lines)

    def _render_round_summary_row(self, round_obj: DialogueRound) -> str:
        """Render a summary row for a round."""
        status = "✓ 解决" if round_obj.is_resolved else "✗ 未解决"
        return (
            f"| {round_obj.round_number} | "
            f"{round_obj.challenge_title[:20]}... | "
            f"{self._score_bar(round_obj.defense_strength_score)} | "
            f"{self._score_bar(round_obj.challenge_strength_score)} | "
            f"{self._score_bar(round_obj.rebuttal_strength_score)} | "
            f"{status} |"
        )

    def _render_round_detail(self, round_obj: DialogueRound, index: int) -> list[str]:
        """Render detailed dialogue for a single round."""
        lines = []

        risk_emoji = self._risk_emoji(round_obj.risk_level)
        lines.append(f"#### 第{round_obj.round_number}轮: {risk_emoji} {round_obj.challenge_title}")
        lines.append("")
        lines.append(f"**质疑类型**: {self._challenge_type_label(round_obj.challenge_type)}")
        lines.append(f"**风险等级**: {self._risk_label(round_obj.risk_level)}")
        if round_obj.legal_basis:
            lines.append(f"**法规依据**: {round_obj.legal_basis}")
        lines.append("")

        # Challenge content
        lines.append("**质疑内容**:")
        lines.append(round_obj.challenge_content)
        lines.append("")

        # Messages
        for msg in round_obj.messages:
            if msg.role == DialogueRole.SYSTEM and not self.config.show_system_messages:
                continue
            lines.extend(self._render_message(msg))

        # Scores
        if self.config.show_scores:
            lines.append("**评分结果**:")
            lines.append("")
            lines.append(f"- 辩护强度: {self._render_score(round_obj.defense_strength_score)}")
            lines.append(f"- 质疑强度: {self._render_score(round_obj.challenge_strength_score)}")
            lines.append(f"- 反驳强度: {self._render_score(round_obj.rebuttal_strength_score)}")
            lines.append("")

        # Resolution
        if round_obj.is_resolved:
            lines.append(f"**✓ 已解决**: {round_obj.resolution_notes or '无补充说明'}")
        else:
            lines.append("**✗ 未解决**")

        lines.append("")
        lines.append("---")
        lines.append("")

        return lines

    def _render_message(self, msg: DialogueMessage) -> list[str]:
        """Render a single dialogue message."""
        role_label = self._role_label(msg.role)
        emoji = self._role_emoji(msg.role)

        lines = []
        timestamp_str = ""
        if self.config.show_timestamps:
            timestamp_str = f" *[{msg.timestamp.strftime('%H:%M:%S')}]*"

        lines.append(f"**{emoji} {role_label}**{timestamp_str}:")
        lines.append("")
        lines.append(msg.content)
        lines.append("")

        return lines

    def _role_label(self, role: DialogueRole) -> str:
        """Get label for dialogue role."""
        return {
            DialogueRole.INSPECTOR: "检查官",
            DialogueRole.DEFENDER: "辩护方",
            DialogueRole.SYSTEM: "系统",
        }.get(role, role.value)

    def _role_emoji(self, role: DialogueRole) -> str:
        """Get emoji for dialogue role."""
        return {
            DialogueRole.INSPECTOR: "🔍",
            DialogueRole.DEFENDER: "🛡️",
            DialogueRole.SYSTEM: "⚙️",
        }.get(role, "💬")

    def _challenge_type_label(self, challenge_type: str) -> str:
        """Get label for challenge type."""
        try:
            ct = ChallengeType(challenge_type)
        except (ValueError, TypeError):
            return challenge_type

        labels = {
            ChallengeType.TIMELINESS: "时效性质疑",
            ChallengeType.COMPLETENESS: "完整性质疑",
            ChallengeType.CONSISTENCY: "一致性质疑",
            ChallengeType.REASONABLENESS: "合理性质疑",
            ChallengeType.COMPLIANCE: "合规性质疑",
            ChallengeType.SIGNATURE: "签名质疑",
            ChallengeType.DRG: "DRG相关质疑",
            ChallengeType.CONSENT: "知情同意质疑",
            ChallengeType.CRITICAL_VALUE: "危急值处理质疑",
            ChallengeType.TRANSFUSION: "输血合规质疑",
            ChallengeType.FORMATTED: "格式化病历质疑",
            ChallengeType.OTHER: "其他质疑",
        }
        return labels.get(ct, challenge_type)

    def _risk_label(self, risk_level: str) -> str:
        """Get label for risk level."""
        try:
            rl = RiskLevel(risk_level)
        except (ValueError, TypeError):
            return risk_level

        return {
            RiskLevel.CRITICAL: "严重",
            RiskLevel.HIGH: "高",
            RiskLevel.MEDIUM: "中",
            RiskLevel.LOW: "低",
        }.get(rl, risk_level)

    def _risk_emoji(self, risk_level: str) -> str:
        """Get emoji for risk level."""
        try:
            rl = RiskLevel(risk_level)
        except (ValueError, TypeError):
            return "⚪"

        return {
            RiskLevel.CRITICAL: "🔴",
            RiskLevel.HIGH: "🟠",
            RiskLevel.MEDIUM: "🟡",
            RiskLevel.LOW: "🟢",
        }.get(rl, "⚪")

    def _verdict_label(self, verdict: str) -> str:
        """Get label for final verdict."""
        return {
            "resolved": "✓ 已解决",
            "partial": "⚠️ 部分解决",
            "unresolved": "✗ 未解决",
        }.get(verdict, verdict)

    def _score_bar(self, score: float) -> str:
        """Render a score as a mini bar chart."""
        filled = int(score * 5)
        empty = 5 - filled
        return "█" * filled + "░" * empty

    def _render_score(self, score: float) -> str:
        """Render a score with visual indicator."""
        if score >= 0.8:
            return f"🟢 强 ({score:.2f})"
        elif score >= 0.6:
            return f"🟡 中等 ({score:.2f})"
        elif score >= 0.4:
            return f"🟠 较弱 ({score:.2f})"
        return f"🔴 弱 ({score:.2f})"
