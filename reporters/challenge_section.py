"""Challenge section generator for inspector-level questioning points."""

from typing import Optional
from dataclasses import dataclass

from models.challenge import ChallengeReport, ChallengePoint, ChallengeType, RiskLevel


@dataclass
class ChallengeSectionConfig:
    """Configuration for challenge section rendering."""
    include_legal_references: bool = True
    include_response_guidance: bool = True
    include_evidence_requirements: bool = True
    group_by_risk: bool = True
    group_by_type: bool = False
    max_challenges_shown: int = 20


class ChallengeSection:
    """Generates the challenge section of the report."""

    def __init__(
        self,
        challenge_report: ChallengeReport,
        config: Optional[ChallengeSectionConfig] = None,
    ):
        self.report = challenge_report
        self.config = config or ChallengeSectionConfig()

    def render(self) -> str:
        """Render the complete challenge section as Markdown."""
        lines = [
            "## 质疑点清单",
            "",
            f"**报告ID**: {self.report.report_id}",
            f"**生成时间**: {self.report.created_at.strftime('%Y-%m-%d %H:%M:%S')}",
            "",
            f"共识别出 **{self.report.total_challenges}** 个潜在质疑点：",
            f"- 🔴 严重: {self.report.critical_count} 个",
            f"- 🟠 高: {self.report.high_count} 个",
            f"- 🟡 中: {self.report.medium_count} 个",
            f"- 🟢 低: {self.report.low_count} 个",
            "",
            f"**整体风险评分**: {self.report.overall_risk_score:.1%}",
            "",
        ]

        # Compliance gaps
        if self.report.compliance_gaps:
            lines.append("### 合规缺口")
            lines.append("")
            for gap in self.report.compliance_gaps:
                lines.append(f"- ⚠️ {gap}")
            lines.append("")

        # Group challenges
        if self.config.group_by_risk:
            lines.extend(self._render_by_risk())
        else:
            lines.extend(self._render_all())

        return "\n".join(lines)

    def _render_by_risk(self) -> list[str]:
        """Render challenges grouped by risk level."""
        lines = []

        risk_order = [RiskLevel.CRITICAL, RiskLevel.HIGH, RiskLevel.MEDIUM, RiskLevel.LOW]

        for risk_level in risk_order:
            challenges = self.report.get_challenges_by_risk(risk_level)
            if not challenges:
                continue

            emoji = self._risk_emoji(risk_level)
            risk_label = self._risk_label(risk_level)

            lines.append(f"### {emoji} {risk_label} ({len(challenges)}个)")
            lines.append("")

            for challenge in challenges[:self.config.max_challenges_shown]:
                lines.extend(self._render_single_challenge(challenge))

            if len(challenges) > self.config.max_challenges_shown:
                lines.append(
                    f"*...还有 {len(challenges) - self.config.max_challenges_shown} 个{self._risk_label(risk_level)}质疑点未显示*"
                )
            lines.append("")

        return lines

    def _render_all(self) -> list[str]:
        """Render all challenges without grouping."""
        lines = ["### 所有质疑点", ""]

        for i, challenge in enumerate(self.report.challenges[:self.config.max_challenges_shown], 1):
            lines.append(f"#### {i}. {challenge.title}")
            lines.extend(self._render_challenge_fields(challenge))
            lines.append("")

        if len(self.report.challenges) > self.config.max_challenges_shown:
            lines.append(
                f"*...还有 {len(self.report.challenges) - self.config.max_challenges_shown} 个质疑点未显示*"
            )
            lines.append("")

        return lines

    def _render_single_challenge(self, challenge: ChallengePoint) -> list[str]:
        """Render a single challenge with its details."""
        lines = []

        lines.append(f"**{challenge.title}**")
        lines.append("")
        lines.append(f"- 类型: {self._challenge_type_label(challenge.challenge_type)}")
        lines.append(f"- 状态: {self._status_label(challenge.status)}")
        if challenge.addressed_in_round:
            lines.append(f"- 已在第{challenge.addressed_in_round}轮回应")
        lines.append("")
        lines.append("**质疑内容**:")
        lines.append(challenge.content)
        lines.append("")

        lines.extend(self._render_challenge_fields(challenge))
        lines.append("---")
        lines.append("")

        return lines

    def _render_challenge_fields(self, challenge: ChallengePoint) -> list[str]:
        """Render additional fields for a challenge."""
        lines = []

        # Legal references
        if self.config.include_legal_references and challenge.legal_references:
            lines.append("**法规依据**:")
            lines.append("")
            for ref in challenge.legal_references:
                lines.append(f"- **{ref.law_name}** {ref.article}: {ref.description}")
            lines.append("")

        # Evidence requirements
        if self.config.include_evidence_requirements and challenge.evidence_requirements:
            lines.append("**所需证据**:")
            lines.append("")
            for req in challenge.evidence_requirements:
                lines.append(f"- {req}")
            lines.append("")

        # Response guidance
        if self.config.include_response_guidance and challenge.response_guidance:
            lines.append("**回应建议**:")
            lines.append("")
            for guidance in challenge.response_guidance:
                lines.append(f"- {guidance}")
            lines.append("")

        # Relevant record section
        if challenge.relevant_record_section:
            lines.append(f"**相关记录部位**: {challenge.relevant_record_section}")

        return lines

    def _risk_emoji(self, risk_level: RiskLevel) -> str:
        """Get emoji for risk level."""
        return {
            RiskLevel.CRITICAL: "🔴",
            RiskLevel.HIGH: "🟠",
            RiskLevel.MEDIUM: "🟡",
            RiskLevel.LOW: "🟢",
        }.get(risk_level, "⚪")

    def _risk_label(self, risk_level: RiskLevel) -> str:
        """Get label for risk level."""
        return {
            RiskLevel.CRITICAL: "严重风险",
            RiskLevel.HIGH: "高风险",
            RiskLevel.MEDIUM: "中等风险",
            RiskLevel.LOW: "低风险",
        }.get(risk_level, "未知")

    def _challenge_type_label(self, challenge_type: ChallengeType) -> str:
        """Get label for challenge type."""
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
        return labels.get(challenge_type, challenge_type.value)

    def _status_label(self, status) -> str:
        """Get label for challenge status."""
        from models.challenge import ChallengeStatus
        labels = {
            ChallengeStatus.OPEN: "待回应",
            ChallengeStatus.ADDRESSED: "已回应",
            ChallengeStatus.RESOLVED: "已解决",
            ChallengeStatus.UNRESOLVED: "未解决",
        }
        return labels.get(status, status.value if hasattr(status, 'value') else str(status))
