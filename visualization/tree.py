"""Tree visualization for CLI output.

Provides ASCII-based tree formatting for displaying
hierarchical data structures like argument trees and
challenge categorizations.
"""

from typing import Optional, Any


class TreeVisualizer:
    """ASCII tree visualizer for CLI output."""

    # Tree characters
    VERTICAL = "│"
    VERTICAL_RIGHT = "├"
    HORIZONTAL = "──"
    CORNER = "└"
    SPACE = "  "

    def __init__(self):
        pass

    def _make_branch(
        self,
        prefix: str,
        is_last: bool,
        label: str,
    ) -> tuple[str, str]:
        """Create a branch line and new prefix.

        Args:
            prefix: Current prefix string
            is_last: Whether this is the last sibling
            label: Branch label

        Returns:
            Tuple of (line, new_prefix)
        """
        if is_last:
            line = f"{prefix}{self.CORNER}{self.HORIZONTAL} {label}"
            new_prefix = prefix + self.SPACE
        else:
            line = f"{prefix}{self.VERTICAL_RIGHT}{self.HORIZONTAL} {label}"
            new_prefix = prefix + self.VERTICAL + " "
        return line, new_prefix

    def render_defense_tree(
        self,
        narrative: Any,
        max_depth: int = 3,
    ) -> str:
        """Render defense narrative as a tree structure.

        Args:
            narrative: DefenseNarrative object
            max_depth: Maximum tree depth

        Returns:
            Formatted tree string
        """
        lines = []
        lines.append("📋 辩护结构")
        lines.append("")

        if not narrative.arguments:
            lines.append("  (无辩护论点)")
            return "\n".join(lines)

        lines.append(f"└── 辩护论点概览 ({len(narrative.arguments)}条)")

        # Group arguments by type
        type_groups: dict = {}
        for arg in narrative.arguments:
            arg_type = arg.argument_type.value if hasattr(arg.argument_type, 'value') else str(arg.argument_type)
            if arg_type not in type_groups:
                type_groups[arg_type] = []
            type_groups[arg_type].append(arg)

        # Type labels
        TYPE_LABELS = {
            "legal_basis": "法律依据",
            "clinical": "临床理由",
            "procedural": "程序合规",
            "special": "特殊情况",
            "evidence": "证据支持",
            "improvement": "改进措施",
        }

        prefix = "    "
        type_items = list(type_groups.items())
        for i, (arg_type, args) in enumerate(type_items):
            is_last_type = i == len(type_items) - 1
            type_label = TYPE_LABELS.get(arg_type, arg_type)

            # Type header
            if is_last_type:
                lines.append(f"{prefix}{self.CORNER}{self.HORIZONTAL} [{type_label}] {len(args)}条")
                new_prefix = prefix + self.SPACE
            else:
                lines.append(f"{prefix}{self.VERTICAL_RIGHT}{self.HORIZONTAL} [{type_label}] {len(args)}条")
                new_prefix = prefix + self.VERTICAL + " "

            # Arguments under this type
            for j, arg in enumerate(args[:5]):  # Limit to 5 per type
                is_last_arg = j == len(args[:5]) - 1
                arg_label = arg.content[:40] + "…" if len(arg.content) > 40 else arg.content

                if is_last_arg and is_last_type:
                    lines.append(f"{new_prefix}{self.CORNER}{self.HORIZONTAL} {arg_label}")
                elif is_last_arg:
                    lines.append(f"{new_prefix}{self.CORNER}{self.HORIZONTAL} {arg_label}")
                else:
                    lines.append(f"{new_prefix}{self.VERTICAL_RIGHT}{self.HORIZONTAL} {arg_label}")

            if len(args) > 5:
                lines.append(f"{new_prefix}  ... 还有 {len(args) - 5} 条")

        return "\n".join(lines)

    def render_challenge_tree(
        self,
        report: Any,
        max_depth: int = 2,
    ) -> str:
        """Render challenge report as a tree structure.

        Args:
            report: ChallengeReport object
            max_depth: Maximum tree depth

        Returns:
            Formatted tree string
        """
        lines = []
        lines.append("🔍 质疑点分类")
        lines.append("")

        if not report.challenges:
            lines.append("  (无质疑点)")
            return "\n".join(lines)

        lines.append(f"└── 质疑点概览 ({report.total_challenges}项)")

        # Group by type
        type_groups: dict = {}
        for challenge in report.challenges:
            challenge_type = challenge.challenge_type.value if hasattr(challenge.challenge_type, 'value') else str(challenge.challenge_type)
            if challenge_type not in type_groups:
                type_groups[challenge_type] = []
            type_groups[challenge_type].append(challenge)

        TYPE_LABELS = {
            "timeliness": "时效性",
            "completeness": "完整性",
            "consistency": "一致性",
            "reasonableness": "合理性",
            "compliance": "合规性",
            "signature": "签名/资质",
            "drg": "DRG相关",
            "consent": "知情同意",
            "critical_value": "危急值",
            "transfusion": "输血合规",
            "formatted": "格式规范",
            "other": "其他",
        }

        RISK_SYMBOLS = {
            "critical": "⚠",
            "high": "▲",
            "medium": "●",
            "low": "○",
        }

        prefix = "    "
        type_items = list(type_groups.items())

        for i, (challenge_type, challenges) in enumerate(type_items):
            is_last_type = i == len(type_items) - 1
            type_label = TYPE_LABELS.get(challenge_type, challenge_type)

            # Count by risk
            risk_counts = {}
            for c in challenges:
                risk = c.risk_level.value if hasattr(c.risk_level, 'value') else str(c.risk_level)
                risk_counts[risk] = risk_counts.get(risk, 0) + 1

            risk_str = " ".join([f"{RISK_SYMBOLS.get(r, '●')}[{risk_counts[r]}]" for r in risk_counts])

            if is_last_type:
                lines.append(f"{prefix}{self.CORNER}{self.HORIZONTAL} [{type_label}] {risk_str}")
                new_prefix = prefix + self.SPACE
            else:
                lines.append(f"{prefix}{self.VERTICAL_RIGHT}{self.HORIZONTAL} [{type_label}] {risk_str}")
                new_prefix = prefix + self.VERTICAL + " "

            # Show top challenges under each type (limited)
            for j, challenge in enumerate(challenges[:3]):
                is_last_ch = j == len(challenges[:3]) - 1
                title = challenge.title[:35] + "…" if len(challenge.title) > 35 else challenge.title

                risk_sym = RISK_SYMBOLS.get(
                    challenge.risk_level.value if hasattr(challenge.risk_level, 'value') else str(challenge.risk_level),
                    "●"
                )

                if is_last_ch and is_last_type:
                    lines.append(f"{new_prefix}{self.CORNER}{self.HORIZONTAL} {risk_sym} {title}")
                else:
                    lines.append(f"{new_prefix}{self.VERTICAL_RIGHT}{self.HORIZONTAL} {risk_sym} {title}")

            if len(challenges) > 3:
                lines.append(f"{new_prefix}  ... 还有 {len(challenges) - 3} 项")

        return "\n".join(lines)

    def render_argument_detail(
        self,
        argument: Any,
        depth: int = 0,
    ) -> list[str]:
        """Render a single defense argument as a tree.

        Args:
            argument: DefenseArgument object
            depth: Current indentation depth

        Returns:
            List of formatted lines
        """
        lines = []
        indent = "  " * depth

        # Main content
        lines.append(f"{indent}• {argument.content}")

        # Legal basis
        if argument.legal_basis:
            lines.append(f"{indent}  法律依据:")
            for lb in argument.legal_basis:
                lines.append(f"{indent}    - {lb.law_name} {lb.article}")

        # Evidence
        if argument.evidences:
            lines.append(f"{indent}  证据:")
            for ev in argument.evidences:
                lines.append(f"{indent}    - [{ev.evidence_type}] {ev.description}")

        # Clinical rationale
        if argument.clinical_rationale:
            lines.append(f"{indent}  临床理由: {argument.clinical_rationale[:50]}...")

        return lines

    def render_compliance_tree(
        self,
        coverage_data: dict,
        max_items: int = 10,
    ) -> str:
        """Render compliance coverage as a tree.

        Args:
            coverage_data: Dict with rule_id -> covered (bool)
            max_items: Maximum items to show

        Returns:
            Formatted tree string
        """
        lines = []
        lines.append("📊 合规覆盖率")
        lines.append("")

        if not coverage_data:
            lines.append("  (无合规数据)")
            return "\n".join(lines)

        covered = sum(1 for v in coverage_data.values() if v)
        total = len(coverage_data)
        coverage_rate = covered / total if total > 0 else 0

        lines.append(f"└── 覆盖率: {coverage_rate * 100:.1f}% ({covered}/{total})")

        # Coverage bar
        bar_len = 20
        filled = int(coverage_rate * bar_len)
        bar = "█" * filled + "░" * (bar_len - filled)
        lines.append(f"    [{bar}]")

        # Individual rules (limited)
        items = list(coverage_data.items())[:max_items]
        prefix = "    "

        for i, (rule_id, is_covered) in enumerate(items):
            is_last = i == len(items) - 1
            status = "✓" if is_covered else "✗"
            status_text = "已覆盖" if is_covered else "未覆盖"

            if is_last:
                lines.append(f"{prefix}{self.CORNER}{self.HORIZONTAL} {status} {rule_id}: {status_text}")
            else:
                lines.append(f"{prefix}{self.VERTICAL_RIGHT}{self.HORIZONTAL} {status} {rule_id}: {status_text}")

        if len(coverage_data) > max_items:
            lines.append(f"{prefix}  ... 还有 {len(coverage_data) - max_items} 项")

        return "\n".join(lines)