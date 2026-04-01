"""
覆盖率报告生成器 - 生成合规覆盖率检查报告
"""
from dataclasses import dataclass
from typing import Dict, List, Optional, Any
from datetime import datetime

from compliance.coverage_checker import (
    CoverageChecker, CoverageResult, CoverageItem, CoverageLevel,
    CategoryCoverage, ComplianceCategory
)
from compliance.coverage_metrics import (
    CoverageMetricsCalculator, CoverageMetrics, CoverageDimension, DimensionScore
)
from compliance.missing_detector import (
    MissingDetector, MissingItem, MissingSeverity
)


@dataclass
class CoverageReport:
    """合规覆盖率报告"""
    report_date: datetime
    medical_record_id: Optional[str]
    overall_score: float
    overall_coverage_rate: float
    summary: str
    dimension_scores: List[Dict[str, Any]]
    category_coverages: List[Dict[str, Any]]
    missing_items: List[Dict[str, Any]]
    critical_gaps: List[str]
    recommendations: List[str]
    remediation_plan: List[Dict[str, Any]]


class CoverageReportGenerator:
    """覆盖率报告生成器"""

    # 风险等级标签映射
    RISK_LABELS = {
        "critical": "🔴 关键",
        "high": "🟠 高风险",
        "medium": "🟡 中等",
        "low": "🟢 低风险",
    }

    # 覆盖率等级标签
    COVERAGE_LABELS = {
        CoverageLevel.FULL: "✅ 完全覆盖",
        CoverageLevel.PARTIAL: "⚠️ 部分覆盖",
        CoverageLevel.MISSING: "❌ 完全缺失",
        CoverageLevel.NOT_APPLICABLE: "⏭️ 不适用",
    }

    # 严重程度标签
    SEVERITY_LABELS = {
        MissingSeverity.CRITICAL: "🔴 关键",
        MissingSeverity.HIGH: "🟠 高风险",
        MissingSeverity.MEDIUM: "🟡 中等",
        MissingSeverity.LOW: "🟢 低风险",
        MissingSeverity.ADVISORY: "🔵 建议",
    }

    def __init__(self, coverage_checker: Optional[CoverageChecker] = None,
                 missing_detector: Optional[MissingDetector] = None):
        """
        初始化报告生成器

        Args:
            coverage_checker: 覆盖率检查器
            missing_detector: 缺失项检测器
        """
        self.coverage_checker = coverage_checker or CoverageChecker()
        self.missing_detector = missing_detector or MissingDetector()

    def generate_report(self, medical_record_id: Optional[str],
                       coverage_result: CoverageResult,
                       metrics: CoverageMetrics,
                       missing_items: List[MissingItem]) -> CoverageReport:
        """
        生成覆盖率报告

        Args:
            medical_record_id: 病历ID
            coverage_result: 覆盖率检查结果
            metrics: 覆盖率指标
            missing_items: 缺失项列表

        Returns:
            合规覆盖率报告
        """
        # 生成摘要
        summary = self._generate_summary(coverage_result, metrics)

        # 格式化维度得分
        dimension_scores = self._format_dimension_scores(metrics)

        # 格式化类别覆盖率
        category_coverages = self._format_category_coverages(coverage_result)

        # 格式化缺失项
        formatted_missing = self._format_missing_items(missing_items)

        # 生成修复计划
        remediation_plan = self.missing_detector.generate_remediation_plan(missing_items)

        return CoverageReport(
            report_date=datetime.now(),
            medical_record_id=medical_record_id,
            overall_score=metrics.overall_score,
            overall_coverage_rate=coverage_result.overall_coverage_rate,
            summary=summary,
            dimension_scores=dimension_scores,
            category_coverages=category_coverages,
            missing_items=formatted_missing,
            critical_gaps=metrics.critical_gaps,
            recommendations=metrics.recommendations,
            remediation_plan=remediation_plan,
        )

    def _generate_summary(self, coverage_result: CoverageResult,
                          metrics: CoverageMetrics) -> str:
        """生成报告摘要"""
        rate = coverage_result.overall_coverage_rate
        score = metrics.overall_score

        if rate >= 0.9:
            rate_status = "优秀"
        elif rate >= 0.7:
            rate_status = "良好"
        elif rate >= 0.5:
            rate_status = "一般"
        else:
            rate_status = "需改进"

        missing_count = len(coverage_result.high_risk_missing) + len(coverage_result.medium_risk_missing)

        summary = (
            f"病历合规覆盖率检查完成。总体覆盖率: {rate:.1%}，综合评分: {score:.1%}，"
            f"状态: {rate_status}。共检查 {coverage_result.total_rules} 项，"
            f"完全覆盖 {coverage_result.covered_rules} 项，"
            f"部分覆盖 {coverage_result.partial_rules} 项，"
            f"缺失 {coverage_result.missing_rules} 项。"
        )

        if missing_count > 0:
            summary += f"其中高/中风险缺失 {missing_count} 项，建议优先处理。"

        return summary

    def _format_dimension_scores(self, metrics: CoverageMetrics) -> List[Dict[str, Any]]:
        """格式化维度得分"""
        result = []
        for ds in metrics.dimension_scores:
            status = "通过" if ds.score >= 0.7 else "需改进" if ds.score >= 0.5 else "不通过"
            result.append({
                "dimension": ds.dimension.value,
                "dimension_name": self._get_dimension_name(ds.dimension),
                "score": ds.score,
                "score_display": f"{ds.score:.1%}",
                "weight": ds.weight,
                "weight_display": f"{ds.weight:.0%}",
                "status": status,
                "details": ds.details,
                "suggestions": ds.suggestions,
            })
        return result

    def _get_dimension_name(self, dimension: CoverageDimension) -> str:
        """获取维度中文名称"""
        names = {
            CoverageDimension.COMPLETENESS: "完整性",
            CoverageDimension.CONSISTENCY: "一致性",
            CoverageDimension.TIMELINESS: "时效性",
            CoverageDimension.COMPLIANCE: "合规性",
            CoverageDimension.TRACEABILITY: "可追溯性",
        }
        return names.get(dimension, dimension.value)

    def _format_category_coverages(self, coverage_result: CoverageResult) -> List[Dict[str, Any]]:
        """格式化类别覆盖率"""
        result = []
        for cat in coverage_result.category_coverages:
            status = "通过" if cat.coverage_rate >= 0.7 else "需改进" if cat.coverage_rate >= 0.5 else "不通过"
            result.append({
                "category": cat.category.value,
                "category_name": self._get_category_name(cat.category),
                "coverage_rate": cat.coverage_rate,
                "rate_display": f"{cat.coverage_rate:.1%}",
                "total_items": cat.total_items,
                "covered_items": cat.covered_items,
                "status": status,
            })
        return result

    def _get_category_name(self, category: ComplianceCategory) -> str:
        """获取类别中文名称"""
        names = {
            ComplianceCategory.BASIC_INFO: "基本信息",
            ComplianceCategory.DIAGNOSIS: "诊断信息",
            ComplianceCategory.TREATMENT: "治疗/手术",
            ComplianceCategory.MEDICATION: "用药记录",
            ComplianceCategory.CONSENT: "知情同意",
            ComplianceCategory.NURSING: "护理记录",
            ComplianceCategory.LAB_RESULT: "检验结果",
            ComplianceCategory.VITAL_SIGNS: "生命体征",
            ComplianceCategory.PROGRESS_NOTE: "病程记录",
            ComplianceCategory.DISCHARGE: "出院记录",
        }
        return names.get(category, category.value)

    def _format_missing_items(self, missing_items: List[MissingItem]) -> List[Dict[str, Any]]:
        """格式化缺失项"""
        result = []
        for item in missing_items:
            result.append({
                "item_id": item.item_id,
                "category": item.category.value,
                "category_name": self._get_category_name(item.category),
                "severity": item.severity.value,
                "severity_label": self.SEVERITY_LABELS.get(item.severity, ""),
                "title": item.title,
                "description": item.description,
                "legal_basis": item.legal_basis,
                "evidence_required": item.evidence_required,
                "suggestions": item.suggestions,
                "priority": item.priority,
            })
        return result

    def to_markdown(self, report: CoverageReport) -> str:
        """
        生成Markdown格式报告

        Args:
            report: 覆盖率报告

        Returns:
            Markdown格式报告内容
        """
        lines = [
            "# 病历合规覆盖率检查报告",
            "",
            f"**生成时间**: {report.report_date.strftime('%Y-%m-%d %H:%M:%S')}",
            f"**病历ID**: {report.medical_record_id or 'N/A'}",
            "",
            "---",
            "",
            "## 总体评估",
            "",
            f"| 指标 | 数值 | 状态 |",
            f"|------|------|------|",
            f"| 综合评分 | {report.overall_score:.1%} | {'✅ 通过' if report.overall_score >= 0.7 else '⚠️ 需改进' if report.overall_score >= 0.5 else '❌ 不通过'} |",
            f"| 覆盖率 | {report.overall_coverage_rate:.1%} | {'✅ 优秀' if report.overall_coverage_rate >= 0.9 else '🟡 良好' if report.overall_coverage_rate >= 0.7 else '🔴 需改进'} |",
            "",
            f"**摘要**: {report.summary}",
            "",
            "---",
            "",
            "## 多维度评分",
            "",
            f"| 维度 | 得分 | 权重 | 状态 |",
            f"|------|------|------|------|",
        ]

        for dim in report.dimension_scores:
            lines.append(
                f"| {dim['dimension_name']} | {dim['score_display']} | {dim['weight_display']} | "
                f"{'✅ 通过' if dim['status'] == '通过' else '⚠️ 需改进' if dim['status'] == '需改进' else '❌ 不通过'} |"
            )

        lines.extend([
            "",
            "---",
            "",
            "## 类别覆盖率",
            "",
            f"| 类别 | 覆盖率 | 检查项 | 状态 |",
            f"|------|--------|--------|------|",
        ])

        for cat in report.category_coverages:
            lines.append(
                f"| {cat['category_name']} | {cat['rate_display']} | {cat['covered_items']}/{cat['total_items']} | "
                f"{'✅ 通过' if cat['status'] == '通过' else '⚠️ 需改进' if cat['status'] == '需改进' else '❌ 不通过'} |"
            )

        if report.missing_items:
            lines.extend([
                "",
                "---",
                "",
                "## 缺失项清单",
                "",
                f"| 优先级 | 严重程度 | 缺失项 | 法规依据 |",
                f"|--------|----------|--------|----------|",
            ])

            for item in report.missing_items[:15]:  # 最多显示15项
                lines.append(
                    f"| {item['priority']} | {item['severity_label']} | {item['title']} | {item['legal_basis']} |"
                )

        if report.critical_gaps:
            lines.extend([
                "",
                "---",
                "",
                "## 关键缺口",
                "",
            ])
            for gap in report.critical_gaps:
                lines.append(f"- {gap}")

        if report.recommendations:
            lines.extend([
                "",
                "---",
                "",
                "## 改进建议",
                "",
            ])
            for rec in report.recommendations:
                lines.append(f"- {rec}")

        if report.remediation_plan:
            lines.extend([
                "",
                "---",
                "",
                "## 修复计划",
                "",
                f"| 步骤 | 缺失项 | 严重程度 | 建议 |",
                f"|------|--------|----------|------|",
            ])
            for step in report.remediation_plan:
                lines.append(
                    f"| {step['step']} | {step['title']} | "
                    f"{self.SEVERITY_LABELS.get(MissingSeverity(step['severity']), '')} | "
                    f"{'; '.join(step['suggestions'][:2])} |"
                )

        lines.extend([
            "",
            "---",
            "",
            "*报告由病历自辩护生成与审查系统自动生成*",
        ])

        return "\n".join(lines)

    def to_dict(self, report: CoverageReport) -> Dict[str, Any]:
        """
        转换为字典格式

        Args:
            report: 覆盖率报告

        Returns:
            字典格式报告
        """
        return {
            "report_date": report.report_date.isoformat(),
            "medical_record_id": report.medical_record_id,
            "overall_score": report.overall_score,
            "overall_coverage_rate": report.overall_coverage_rate,
            "summary": report.summary,
            "dimension_scores": report.dimension_scores,
            "category_coverages": report.category_coverages,
            "missing_items": report.missing_items,
            "critical_gaps": report.critical_gaps,
            "recommendations": report.recommendations,
            "remediation_plan": report.remediation_plan,
        }

    def save_report(self, report: CoverageReport, file_path: str,
                   format: str = "markdown") -> None:
        """
        保存报告到文件

        Args:
            report: 覆盖率报告
            file_path: 文件路径
            format: 格式 ('markdown' 或 'json')
        """
        if format == "markdown":
            content = self.to_markdown(report)
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(content)
        elif format == "json":
            import json
            content = self.to_dict(report)
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(content, f, ensure_ascii=False, indent=2)
        else:
            raise ValueError(f"Unsupported format: {format}")


# 便捷函数
def generate_coverage_report(
    medical_record_id: Optional[str],
    coverage_result: CoverageResult,
    metrics: CoverageMetrics,
    missing_items: List[MissingItem]
) -> CoverageReport:
    """
    生成覆盖率报告的便捷函数

    Args:
        medical_record_id: 病历ID
        coverage_result: 覆盖率检查结果
        metrics: 覆盖率指标
        missing_items: 缺失项列表

    Returns:
        合规覆盖率报告
    """
    generator = CoverageReportGenerator()
    return generator.generate_report(medical_record_id, coverage_result, metrics, missing_items)