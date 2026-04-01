"""
合规覆盖率检查模块 - 评估病历内容对各合规条款的覆盖程度
"""

from compliance.coverage_checker import CoverageChecker, CoverageResult
from compliance.coverage_metrics import CoverageMetrics, CoverageDimension
from compliance.missing_detector import MissingDetector, MissingItem
from compliance.coverage_report import CoverageReportGenerator

__all__ = [
    "CoverageChecker",
    "CoverageResult",
    "CoverageMetrics",
    "CoverageDimension",
    "MissingDetector",
    "MissingItem",
    "CoverageReportGenerator",
]