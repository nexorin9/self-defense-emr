"""
交互式CLI模式 Python支持模块

提供：
- record_input: 病历内容交互式输入
- progressive_output: 渐进式结果展示
- depth_adjuster: 质疑深度调整器
- history_manager: 交互历史管理
"""

from .record_input import RecordInputManager
from .progressive_output import ProgressiveOutput
from .depth_adjuster import DepthAdjuster
from .history_manager import HistoryManager

__all__ = [
    "RecordInputManager",
    "ProgressiveOutput",
    "DepthAdjuster",
    "HistoryManager",
]