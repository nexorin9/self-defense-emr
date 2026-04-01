"""
覆盖率指标计算模块 - 提供多维度覆盖率指标计算
"""
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set
from enum import Enum

from compliance.coverage_checker import (
    CoverageChecker, CoverageResult, CoverageItem, CoverageLevel,
    CategoryCoverage, ComplianceCategory
)


class CoverageDimension(Enum):
    """覆盖率维度"""
    COMPLETENESS = "completeness"      # 完整性
    CONSISTENCY = "consistency"        # 一致性
    TIMELINESS = "timeliness"          # 时效性
    COMPLIANCE = "compliance"          # 合规性
    TRACEABILITY = "traceability"     # 可追溯性


@dataclass
class DimensionScore:
    """维度评分"""
    dimension: CoverageDimension
    score: float  # 0.0 - 1.0
    weight: float  # 权重
    details: str
    suggestions: List[str] = field(default_factory=list)


@dataclass
class CoverageMetrics:
    """覆盖率指标汇总"""
    overall_score: float
    dimension_scores: List[DimensionScore]
    critical_gaps: List[str]  # 关键缺口
    recommendations: List[str]  # 改进建议
    benchmark_comparison: Optional[Dict] = None  # 与标准对比


class CoverageMetricsCalculator:
    """覆盖率指标计算器"""

    # 各维度权重配置
    DIMENSION_WEIGHTS = {
        CoverageDimension.COMPLETENESS: 0.30,   # 完整性权重
        CoverageDimension.CONSISTENCY: 0.20,    # 一致性权重
        CoverageDimension.TIMELINESS: 0.15,     # 时效性权重
        CoverageDimension.COMPLIANCE: 0.25,     # 合规性权重
        CoverageDimension.TRACEABILITY: 0.10,   # 可追溯性权重
    }

    # 各维度重要性等级
    RISK_WEIGHTS = {
        "critical": 1.0,
        "high": 0.8,
        "medium": 0.5,
        "low": 0.2,
    }

    def __init__(self, coverage_result: CoverageResult):
        """
        初始化指标计算器

        Args:
            coverage_result: 覆盖率检查结果
        """
        self.result = coverage_result

    def calculate_completeness(self) -> DimensionScore:
        """计算完整性维度得分"""
        # 完整性 = 已覆盖项 / 总项数
        total = self.result.total_rules
        covered = self.result.covered_rules
        partial = self.result.partial_rules

        if total == 0:
            score = 0.0
        else:
            score = (covered + partial * 0.5) / total

        details_parts = [
            f"完全覆盖: {covered}/{total}",
            f"部分覆盖: {partial}/{total}",
            f"完全缺失: {self.result.missing_rules}/{total}",
        ]

        suggestions = []
        if self.result.missing_rules > 0:
            suggestions.append(f"存在 {self.result.missing_rules} 项完全缺失的内容")

        missing_categories = [
            cat for cat in self.result.category_coverages
            if cat.coverage_rate < 0.5
        ]
        if missing_categories:
            suggestions.append(
                f"以下类别覆盖率较低: {', '.join(c.category_name for c in missing_categories)}"
            )

        return DimensionScore(
            dimension=CoverageDimension.COMPLETENESS,
            score=score,
            weight=self.DIMENSION_WEIGHTS[CoverageDimension.COMPLETENESS],
            details="; ".join(details_parts),
            suggestions=suggestions,
        )

    def calculate_consistency(self) -> DimensionScore:
        """计算一致性维度得分"""
        # 一致性检查：病历内部各部分是否协调
        # 简化实现：基于类别间的一致性
        if not self.result.category_coverages:
            score = 0.0
            details = "类别覆盖率方差: N/A (无类别数据)"
        else:
            # 计算各类别覆盖率的方差
            rates = [cat.coverage_rate for cat in self.result.category_coverages]
            avg_rate = sum(rates) / len(rates)
            variance = sum((r - avg_rate) ** 2 for r in rates) / len(rates)

            # 方差越小，一致性越高
            # 将方差转换为得分 (1 - variance * 2)，限制在 0-1 之间
            score = max(0.0, min(1.0, 1.0 - variance * 2))
            details = f"类别覆盖率方差: {variance:.3f}"

        suggestions = []
        if self.result.category_coverages:
            max_diff = max(cat.coverage_rate for cat in self.result.category_coverages) - \
                      min(cat.coverage_rate for cat in self.result.category_coverages)
            if max_diff > 0.5:
                suggestions.append("部分类别覆盖率显著高于其他类别，建议均衡完善")

        return DimensionScore(
            dimension=CoverageDimension.CONSISTENCY,
            score=score,
            weight=self.DIMENSION_WEIGHTS[CoverageDimension.CONSISTENCY],
            details=details,
            suggestions=suggestions,
        )

    def calculate_timeliness(self) -> DimensionScore:
        """计算时效性维度得分"""
        # 时效性主要关注：入院记录、手术记录、病程记录等的时间要求
        # 简化实现：基于病程记录数量和住院天数比例
        timeliness_items = [
            item for item in self.result.items
            if "时效" in item.title or "时间" in item.description
        ]

        if not timeliness_items:
            # 估算
            score = 0.7  # 默认70%
            details = "基于住院时长估算"
        else:
            covered = sum(
                1 for item in timeliness_items
                if item.coverage_level in [CoverageLevel.FULL, CoverageLevel.PARTIAL]
            )
            score = covered / len(timeliness_items) if timeliness_items else 0

        suggestions = []
        # 检查是否有高风险时效性问题
        for item in self.result.high_risk_missing:
            if "时效" in item.title.lower() or "时间" in item.description.lower():
                suggestions.append(f"高风险: {item.title}")
                break

        return DimensionScore(
            dimension=CoverageDimension.TIMELINESS,
            score=score,
            weight=self.DIMENSION_WEIGHTS[CoverageDimension.TIMELINESS],
            details=f"时效性相关项: {len(timeliness_items)}, 满足: {int(score * len(timeliness_items)) if timeliness_items else 0}",
            suggestions=suggestions,
        )

    def calculate_compliance(self) -> DimensionScore:
        """计算合规性维度得分"""
        # 合规性 = 基于规则匹配和高风险项的合规程度
        high_risk_items = self.result.high_risk_missing
        medium_risk_items = self.result.medium_risk_missing

        # 计算风险加权得分
        total_risk_weight = sum(
            self.RISK_WEIGHTS.get("critical", 1.0) for _ in high_risk_items
        ) + sum(
            self.RISK_WEIGHTS.get("medium", 0.5) for _ in medium_risk_items
        )

        # 最高风险权重
        max_risk = (
            self.RISK_WEIGHTS["critical"] * 5 +  # 假设最多5个高风险项
            self.RISK_WEIGHTS["medium"] * 5
        )

        if total_risk_weight == 0:
            score = 1.0
        else:
            score = max(0.0, 1.0 - total_risk_weight / max_risk)

        details_parts = [
            f"高风险缺失: {len(high_risk_items)}项",
            f"中风险缺失: {len(medium_risk_items)}项",
        ]

        suggestions = []
        if high_risk_items:
            suggestions.append("高风险缺失项需要优先处理:")
            for item in high_risk_items[:3]:
                suggestions.append(f"  - {item.rule_id}: {item.title}")

        return DimensionScore(
            dimension=CoverageDimension.COMPLIANCE,
            score=score,
            weight=self.DIMENSION_WEIGHTS[CoverageDimension.COMPLIANCE],
            details="; ".join(details_parts),
            suggestions=suggestions,
        )

    def calculate_traceability(self) -> DimensionScore:
        """计算可追溯性维度得分"""
        # 可追溯性：诊疗过程是否有完整的时间线和记录链
        # 简化实现：基于关键记录的存在性
        trace_items = [
            item for item in self.result.items
            if any(kw in item.title.lower() for kw in ["记录", "报告", "小结"])
        ]

        if not trace_items:
            score = 0.5  # 默认
        else:
            covered = sum(
                1 for item in trace_items
                if item.coverage_level in [CoverageLevel.FULL, CoverageLevel.PARTIAL]
            )
            score = covered / len(trace_items)

        details = f"可追溯性相关项: {len(trace_items)}, 满足: {int(score * len(trace_items)) if trace_items else 0}"

        suggestions = []
        # 检查关键链路是否完整
        has_diagnosis = any(
            item.coverage_level != CoverageLevel.MISSING
            for item in self.result.items
            if "诊断" in item.title
        )
        has_treatment = any(
            item.coverage_level != CoverageLevel.MISSING
            for item in self.result.items
            if "手术" in item.title or "治疗" in item.title
        )
        has_discharge = any(
            item.coverage_level != CoverageLevel.MISSING
            for item in self.result.items
            if "出院" in item.title
        )

        missing_chain = []
        if not has_diagnosis:
            missing_chain.append("诊断")
        if not has_treatment:
            missing_chain.append("治疗")
        if not has_discharge:
            missing_chain.append("出院")

        if missing_chain:
            suggestions.append(f"诊疗链路不完整: 缺少{'、'.join(missing_chain)}记录")

        return DimensionScore(
            dimension=CoverageDimension.TRACEABILITY,
            score=score,
            weight=self.DIMENSION_WEIGHTS[CoverageDimension.TRACEABILITY],
            details=details,
            suggestions=suggestions,
        )

    def calculate_all(self) -> CoverageMetrics:
        """计算所有维度的指标"""
        dimension_scores = [
            self.calculate_completeness(),
            self.calculate_consistency(),
            self.calculate_timeliness(),
            self.calculate_compliance(),
            self.calculate_traceability(),
        ]

        # 计算加权总分
        overall = sum(
            ds.score * ds.weight for ds in dimension_scores
        )

        # 收集所有建议
        all_suggestions = []
        for ds in dimension_scores:
            all_suggestions.extend(ds.suggestions)

        # 收集关键缺口
        critical_gaps = []
        for item in self.result.high_risk_missing:
            critical_gaps.append(f"[高风险] {item.rule_id}: {item.title}")
        for item in self.result.medium_risk_missing:
            critical_gaps.append(f"[中风险] {item.rule_id}: {item.title}")

        # 去重
        critical_gaps = list(dict.fromkeys(critical_gaps))

        # 限制建议数量
        recommendations = all_suggestions[:10]

        return CoverageMetrics(
            overall_score=overall,
            dimension_scores=dimension_scores,
            critical_gaps=critical_gaps[:5],
            recommendations=recommendations,
        )

    def get_benchmark_comparison(self) -> Dict:
        """与标准Benchmark对比"""
        # 标准医院评审要求的各维度最低分数
        benchmarks = {
            "overall": 0.80,
            CoverageDimension.COMPLETENESS: 0.85,
            CoverageDimension.CONSISTENCY: 0.75,
            CoverageDimension.TIMELINESS: 0.80,
            CoverageDimension.COMPLIANCE: 0.90,
            CoverageDimension.TRACEABILITY: 0.70,
        }

        metrics = self.calculate_all()

        comparison = {
            "benchmark": benchmarks,
            "actual": {
                "overall": metrics.overall_score,
                **{ds.dimension: ds.score for ds in metrics.dimension_scores}
            },
            "status": {}
        }

        # 计算状态
        comparison["status"]["overall"] = (
            "pass" if metrics.overall_score >= benchmarks["overall"]
            else "warning" if metrics.overall_score >= benchmarks["overall"] - 0.1
            else "fail"
        )

        for dim in CoverageDimension:
            actual = comparison["actual"].get(dim, 0)
            bench = benchmarks.get(dim, 0)
            comparison["status"][dim.value] = (
                "pass" if actual >= bench
                else "warning" if actual >= bench - 0.1
                else "fail"
            )

        return comparison


def calculate_coverage_metrics(coverage_result: CoverageResult) -> CoverageMetrics:
    """
    便捷函数：计算覆盖率指标

    Args:
        coverage_result: 覆盖率检查结果

    Returns:
        覆盖率指标汇总
    """
    calculator = CoverageMetricsCalculator(coverage_result)
    return calculator.calculate_all()