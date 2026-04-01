"""Progressive output module for displaying analysis results incrementally.

Provides staged output display as analysis progresses through
multiple phases: parsing -> rule matching -> self-defense generation
-> challenge generation -> dialogue rounds -> scoring.
"""

import sys
import time
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional, Any


class OutputPhase(Enum):
    """Analysis pipeline phases for progressive output."""
    INITIALIZING = ("初始化", 0)
    PARSING = ("解析病历", 1)
    RULE_MATCHING = ("规则匹配", 2)
    SELF_DEFENSE = ("生成自辩护", 3)
    CHALLENGE = ("生成质疑点", 4)
    DIALOGUE = ("对话生成", 5)
    SCORING = ("计算评分", 6)
    COMPLETE = ("分析完成", 7)

    def __init__(self, label: str, order: int):
        self._label = label
        self._order = order

    @property
    def label(self) -> str:
        return self._label

    @property
    def order(self) -> int:
        return self._order


@dataclass
class PhaseResult:
    """Result from a completed phase."""
    phase: OutputPhase
    started_at: datetime
    completed_at: Optional[datetime] = None
    content: Optional[str] = None
    metadata: dict = field(default_factory=dict)
    is_error: bool = False
    error_message: Optional[str] = None

    @property
    def duration_ms(self) -> Optional[float]:
        """Get phase duration in milliseconds."""
        if self.completed_at and self.started_at:
            delta = self.completed_at - self.started_at
            return delta.total_seconds() * 1000
        return None

    def to_dict(self) -> dict:
        return {
            "phase": self.phase.label,
            "phase_order": self.phase.order,
            "started_at": self.started_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "duration_ms": self.duration_ms,
            "content_length": len(self.content) if self.content else 0,
            "metadata": self.metadata,
            "is_error": self.is_error,
            "error_message": self.error_message,
        }


@dataclass
class ProgressiveOutput:
    """Manages progressive output display during analysis.

    Supports multiple output modes:
    - console: Direct print to stdout with ANSI color codes
    - structured: Structured data output for programmatic consumption
    - quiet: Minimal output, only errors and final results
    """

    # ANSI color codes
    COLOR_RESET = "\033[0m"
    COLOR_BOLD = "\033[1m"
    COLOR_DIM = "\033[2m"
    COLOR_GREEN = "\033[92m"
    COLOR_YELLOW = "\033[93m"
    COLOR_BLUE = "\033[94m"
    COLOR_MAGENTA = "\033[95m"
    COLOR_CYAN = "\033[96m"
    COLOR_RED = "\033[91m"

    # Phase color mapping
    PHASE_COLORS = {
        OutputPhase.INITIALIZING: COLOR_DIM,
        OutputPhase.PARSING: COLOR_BLUE,
        OutputPhase.RULE_MATCHING: COLOR_CYAN,
        OutputPhase.SELF_DEFENSE: COLOR_GREEN,
        OutputPhase.CHALLENGE: COLOR_YELLOW,
        OutputPhase.DIALOGUE: COLOR_MAGENTA,
        OutputPhase.SCORING: COLOR_CYAN,
        OutputPhase.COMPLETE: COLOR_GREEN,
    }

    def __init__(
        self,
        mode: str = "console",
        show_timing: bool = True,
        show_progress_bar: bool = True,
        stream: Optional[Any] = None,
    ):
        """Initialize progressive output.

        Args:
            mode: Output mode ("console", "structured", "quiet")
            show_timing: Whether to show timing information
            show_progress_bar: Whether to show ASCII progress bar
            stream: Output stream (defaults to sys.stdout)
        """
        self.mode = mode
        self.show_timing = show_timing
        self.show_progress_bar = show_progress_bar
        self.stream = stream or sys.stdout

        self._phase_results: list[PhaseResult] = []
        self._current_phase: Optional[OutputPhase] = None
        self._phase_start_time: Optional[datetime] = None
        self._is_muted = False

    def start_phase(self, phase: OutputPhase) -> None:
        """Mark the start of a new phase.

        Args:
            phase: The phase being started
        """
        self._current_phase = phase
        self._phase_start_time = datetime.now()

        if self.mode == "quiet":
            return

        if self.mode == "console":
            self._print_phase_start(phase)

    def complete_phase(
        self,
        phase: OutputPhase,
        content: Optional[str] = None,
        metadata: Optional[dict] = None,
    ) -> PhaseResult:
        """Mark a phase as complete.

        Args:
            phase: The phase that completed
            content: Optional content from the phase
            metadata: Optional metadata from the phase

        Returns:
            PhaseResult object
        """
        completed_at = datetime.now()

        result = PhaseResult(
            phase=phase,
            started_at=self._phase_start_time or completed_at,
            completed_at=completed_at,
            content=content,
            metadata=metadata or {},
        )

        self._phase_results.append(result)
        self._current_phase = None
        self._phase_start_time = None

        if self.mode == "quiet" and not result.is_error:
            return result

        if self.mode == "console":
            self._print_phase_complete(result)

        return result

    def report_error(self, phase: OutputPhase, error: str) -> PhaseResult:
        """Report an error in a phase.

        Args:
            phase: The phase where error occurred
            error: Error message

        Returns:
            PhaseResult with error flag set
        """
        result = PhaseResult(
            phase=phase,
            started_at=self._phase_start_time or datetime.now(),
            completed_at=datetime.now(),
            is_error=True,
            error_message=error,
        )

        self._phase_results.append(result)

        if self.mode != "quiet":
            self._print_error(phase, error)

        return result

    def set_muted(self, muted: bool) -> None:
        """Mute or unmute all output.

        Args:
            muted: Whether to mute output
        """
        self._is_muted = muted

    def get_summary(self) -> dict:
        """Get summary of all phases.

        Returns:
            Summary dictionary
        """
        total_duration = sum(
            r.duration_ms for r in self._phase_results if r.duration_ms
        )

        return {
            "total_phases": len(self._phase_results),
            "completed_phases": sum(1 for r in self._phase_results if r.completed_at),
            "failed_phases": sum(1 for r in self._phase_results if r.is_error),
            "total_duration_ms": total_duration,
            "phases": [r.to_dict() for r in self._phase_results],
        }

    def print_final_results(self, results: dict) -> None:
        """Print final results summary.

        Args:
            results: Dictionary of final results
        """
        if self._is_muted or self.mode == "quiet":
            return

        self._print_divider()
        self._print_line(self.COLOR_BOLD + "分析结果摘要" + self.COLOR_RESET)

        if "self_defense" in results:
            self._print_section("自辩护报告", results["self_defense"])
        if "challenges" in results:
            self._print_section("质疑点清单", results["challenges"])
        if "dialogue" in results:
            self._print_section("对话记录", results["dialogue"])
        if "scores" in results:
            self._print_scores(results["scores"])

    def _print_phase_start(self, phase: OutputPhase) -> None:
        """Print phase start indicator."""
        color = self.PHASE_COLORS.get(phase, self.COLOR_RESET)
        spinner = self._get_spinner()
        msg = f"{color}[{spinner}] {phase.label}...{self.COLOR_RESET}"
        self._print(msg, end="", flush=True)

    def _print_phase_complete(self, result: PhaseResult) -> None:
        """Print phase completion."""
        phase = result.phase
        color = self.PHASE_COLORS.get(phase, self.COLOR_RESET)

        if result.is_error:
            return

        duration_str = ""
        if self.show_timing and result.duration_ms:
            duration_str = f" ({result.duration_ms:.0f}ms)"

        check = self.COLOR_GREEN + "✓" + self.COLOR_RESET
        self._print(f"\r{color}{check} {phase.label}{duration_str}{self.COLOR_RESET}")

    def _print_error(self, phase: OutputPhase, error: str) -> None:
        """Print error message."""
        cross = self.COLOR_RED + "✗" + self.COLOR_RESET
        self._print(f"\r{cross} {phase.label} 错误: {error}")

    def _print_section(self, title: str, content: str) -> None:
        """Print a content section."""
        if not content:
            return
        self._print_line(f"\n{self.COLOR_BOLD}## {title}{self.COLOR_RESET}")
        # Truncate very long content for display
        display_content = content[:1000] + "..." if len(content) > 1000 else content
        self._print_line(display_content)

    def _print_scores(self, scores: dict) -> None:
        """Print score summary."""
        self._print_line(f"\n{self.COLOR_BOLD}## 评分{self.COLOR_RESET}")
        for key, value in scores.items():
            self._print_line(f"  {key}: {value}")

    def _print_divider(self) -> None:
        """Print a divider line."""
        self._print_line("\n" + "=" * 50)

    def _print_line(self, msg: str) -> None:
        """Print a line to the stream."""
        if not self._is_muted:
            print(msg, file=self.stream)

    def _get_spinner(self) -> str:
        """Get current spinner character."""
        spinners = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧"]
        idx = int(time.time() * 10) % len(spinners)
        return spinners[idx]

    def _print_progress_bar(self, current: int, total: int) -> None:
        """Print ASCII progress bar.

        Args:
            current: Current progress
            total: Total steps
        """
        if not self.show_progress_bar:
            return

        width = 30
        filled = int(width * current / total) if total > 0 else 0
        bar = "█" * filled + "░" * (width - filled)
        percentage = int(100 * current / total) if total > 0 else 0

        self._print(f"\r[{bar}] {percentage}%", end="", flush=True)


def create_progressive_output(
    mode: str = "console",
    show_timing: bool = True,
) -> ProgressiveOutput:
    """Factory to create a progressive output handler.

    Args:
        mode: Output mode
        show_timing: Whether to show timing

    Returns:
        ProgressiveOutput instance
    """
    return ProgressiveOutput(mode=mode, show_timing=show_timing)
