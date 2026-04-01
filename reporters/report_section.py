"""Report section generators for building Markdown report sections."""

from dataclasses import dataclass
from typing import Optional
from datetime import datetime


@dataclass
class ReportSection:
    """Base class for report sections."""
    title: str
    level: int = 2  # Markdown heading level (2 = ##)

    def render(self) -> str:
        """Render the section as Markdown string."""
        raise NotImplementedError


class HeaderSection(ReportSection):
    """Report header section with metadata."""

    def __init__(
        self,
        report_title: str,
        patient_id: Optional[str] = None,
        patient_name: Optional[str] = None,
        department: Optional[str] = None,
        generated_at: Optional[datetime] = None,
    ):
        super().__init__("", level=1)
        self.report_title = report_title
        self.patient_id = patient_id
        self.patient_name = patient_name
        self.department = department
        self.generated_at = generated_at or datetime.now()

    def render(self) -> str:
        lines = [
            f"# {self.report_title}",
            "",
            "---",
            "",
            "## 基本信息",
            "",
        ]

        if self.patient_id:
            lines.append(f"- **患者ID**: {self.patient_id}")
        if self.patient_name:
            lines.append(f"- **患者姓名**: {self.patient_name}")
        if self.department:
            lines.append(f"- **科室**: {self.department}")
        lines.append(f"- **生成时间**: {self.generated_at.strftime('%Y-%m-%d %H:%M:%S')}")

        return "\n".join(lines)


class SummarySection(ReportSection):
    """Executive summary section."""

    def __init__(
        self,
        total_challenges: int,
        critical_count: int,
        high_count: int,
        medium_count: int,
        low_count: int,
        overall_risk_score: float,
        resolution_rate: float,
    ):
        super().__init__("执行摘要", level=2)
        self.total_challenges = total_challenges
        self.critical_count = critical_count
        self.high_count = high_count
        self.medium_count = medium_count
        self.low_count = low_count
        self.overall_risk_score = overall_risk_score
        self.resolution_rate = resolution_rate

    def render(self) -> str:
        risk_label = self._risk_label(self.overall_risk_score)
        resolution_label = self._resolution_label(self.resolution_rate)

        lines = [
            "## 执行摘要",
            "",
            f"本报告对病历进行了全面的自辩护生成与质疑审查，识别出 **{self.total_challenges}** 个潜在质疑点。",
            "",
            "### 风险分布",
            "",
            "| 风险等级 | 数量 |",
            "|---------|------|",
            f"| 🔴 严重 (Critical) | {self.critical_count} |",
            f"| 🟠 高 (High) | {self.high_count} |",
            f"| 🟡 中 (Medium) | {self.medium_count} |",
            f"| 🟢 低 (Low) | {self.low_count} |",
            "",
            "### 综合评估",
            "",
            f"- **整体风险等级**: {risk_label} ({self.overall_risk_score:.1%})",
            f"- **质疑解决率**: {resolution_label} ({self.resolution_rate:.1%})",
        ]

        return "\n".join(lines)

    def _risk_label(self, score: float) -> str:
        if score >= 0.8:
            return "极高风险"
        elif score >= 0.6:
            return "高风险"
        elif score >= 0.4:
            return "中等风险"
        elif score >= 0.2:
            return "低风险"
        return "极低风险"

    def _resolution_label(self, rate: float) -> str:
        if rate >= 0.8:
            return "优秀"
        elif rate >= 0.6:
            return "良好"
        elif rate >= 0.4:
            return "一般"
        elif rate >= 0.2:
            return "较差"
        return "极差"


class MetadataSection(ReportSection):
    """Analysis metadata section."""

    def __init__(
        self,
        total_rules_reviewed: int,
        total_arguments: int,
        dialogue_rounds: int,
        analysis_duration_seconds: Optional[float] = None,
    ):
        super().__init__("分析元数据", level=2)
        self.total_rules_reviewed = total_rules_reviewed
        self.total_arguments = total_arguments
        self.dialogue_rounds = dialogue_rounds
        self.analysis_duration_seconds = analysis_duration_seconds

    def render(self) -> str:
        lines = [
            "## 分析元数据",
            "",
            f"- **审查规则数**: {self.total_rules_reviewed}",
            f"- **生成辩护论点**: {self.total_arguments}",
            f"- **对话轮次**: {self.dialogue_rounds}",
        ]

        if self.analysis_duration_seconds:
            lines.append(f"- **分析耗时**: {self.analysis_duration_seconds:.2f}秒")

        return "\n".join(lines)
