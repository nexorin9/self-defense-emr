"""Defense section generator for self-defense narrative report."""

from typing import Optional
from dataclasses import dataclass

from generators.defense_argument import DefenseNarrative, DefenseArgument, ArgumentType
from models.medical_record import MedicalRecord


@dataclass
class DefenseSectionConfig:
    """Configuration for defense section rendering."""
    include_legal_basis: bool = True
    include_evidence: bool = True
    include_arguments: bool = True
    max_arguments_shown: int = 10


class DefenseSection:
    """Generates the defense section of the report."""

    def __init__(
        self,
        defense_narrative: DefenseNarrative,
        medical_record: Optional[MedicalRecord] = None,
        config: Optional[DefenseSectionConfig] = None,
    ):
        self.narrative = defense_narrative
        self.medical_record = medical_record
        self.config = config or DefenseSectionConfig()

    def render(self) -> str:
        """Render the complete defense section as Markdown."""
        lines = [
            "## 自辩护报告",
            "",
            f"**辩护ID**: {self.narrative.narrative_id}",
            f"**生成时间**: {self.narrative.created_at.strftime('%Y-%m-%d %H:%M:%S')}",
            "",
        ]

        # Summary
        lines.append("### 辩护摘要")
        lines.append("")
        lines.append(self.narrative.summary)
        lines.append("")

        # Overall metrics
        lines.append("### 辩护强度评分")
        lines.append("")
        lines.append(f"- **综合评分**: {self._render_score(self.narrative.overall_strength_score)}")
        lines.append(f"- **规则覆盖率**: {self.narrative.compliance_coverage:.1%}")
        lines.append(f"- **论点总数**: {self.narrative.total_arguments_generated}")
        lines.append("")

        # Identified risks
        if self.narrative.identified_risks:
            lines.append("### 识别的风险点")
            lines.append("")
            for risk in self.narrative.identified_risks:
                lines.append(f"- {risk}")
            lines.append("")

        # Unaddressed gaps
        if self.narrative.unaddressed_gaps:
            lines.append("### 未覆盖的缺口")
            lines.append("")
            for gap in self.narrative.unaddressed_gaps:
                lines.append(f"- ⚠️ {gap}")
            lines.append("")

        # Arguments
        if self.config.include_arguments and self.narrative.arguments:
            lines.append("### 详细辩护论点")
            lines.append("")
            lines.extend(self._render_arguments())
            lines.append("")

        return "\n".join(lines)

    def _render_arguments(self) -> list[str]:
        """Render individual defense arguments."""
        lines = []
        arguments = self.narrative.arguments[:self.config.max_arguments_shown]

        for i, arg in enumerate(arguments, 1):
            lines.append(f"#### 论点 {i}: {self._arg_type_label(arg.argument_type)}")
            lines.append("")
            lines.append(f"**规则ID**: {arg.rule_id}")
            lines.append(f"**强度评分**: {self._render_score(arg.strength_score)}")
            lines.append(f"**置信度**: {arg.confidence_level:.1%}")
            lines.append("")
            lines.append("**论证内容**:")
            lines.append("")
            lines.append(arg.content)
            lines.append("")

            # Legal basis
            if self.config.include_legal_basis and arg.legal_basis:
                lines.append("**法律依据**:")
                lines.append("")
                for lb in arg.legal_basis:
                    lines.append(f"- **{lb.law_name}** {lb.article}: {lb.description}")
                lines.append("")

            # Evidence
            if self.config.include_evidence and arg.evidences:
                lines.append("**支持证据**:")
                lines.append("")
                for ev in arg.evidences:
                    lines.append(f"- [{ev.evidence_type}] {ev.description}")
                    if ev.source:
                        lines.append(f"  - 来源: {ev.source}")
                lines.append("")

            lines.append("---")
            lines.append("")

        if len(self.narrative.arguments) > self.config.max_arguments_shown:
            lines.append(
                f"*...还有 {len(self.narrative.arguments) - self.config.max_arguments_shown} 个论点未显示*"
            )
            lines.append("")

        return lines

    def _arg_type_label(self, arg_type: ArgumentType) -> str:
        """Get human-readable label for argument type."""
        labels = {
            ArgumentType.LEGAL_BASIS: "法律依据型",
            ArgumentType.CLINICAL_JUSTIFICATION: "临床论证型",
            ArgumentType.PROCEDURAL_COMPLIANCE: "程序合规型",
            ArgumentType.SPECIAL_CIRCUMSTANCES: "特殊情况型",
            ArgumentType.EVIDENCE_SUPPORT: "证据支持型",
            ArgumentType.IMPROVEMENT_PLAN: "改进计划型",
        }
        return labels.get(arg_type, arg_type.value)

    def _render_score(self, score: float) -> str:
        """Render a score with visual indicator."""
        if score >= 0.8:
            indicator = "🟢 强"
        elif score >= 0.6:
            indicator = "🟡 中等"
        elif score >= 0.4:
            indicator = "🟠 较弱"
        else:
            indicator = "🔴 弱"
        return f"{indicator} ({score:.2f})"
