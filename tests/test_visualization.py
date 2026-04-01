"""Tests for visualization module."""

import pytest
from visualization.table import TableVisualizer
from visualization.tree import TreeVisualizer
from visualization.score_chart import ScoreChartVisualizer
from visualization.dialogue_flow import DialogueFlowVisualizer


class TestTableVisualizer:
    """Tests for TableVisualizer."""

    def setup_method(self):
        """Set up test fixtures."""
        self.viz = TableVisualizer()

    def test_format_cell_left_align(self):
        """Test left-aligned cell formatting."""
        result = self.viz._format_cell("文本", 10, "left")
        # Content is 2 chars, padding fills to width=10
        assert len(result) == 10
        assert result.startswith("文本")

    def test_format_cell_right_align(self):
        """Test right-aligned cell formatting."""
        result = self.viz._format_cell("文本", 10, "right")
        assert len(result) == 10
        assert result.endswith("文本")

    def test_format_cell_center_align(self):
        """Test center-aligned cell formatting."""
        result = self.viz._format_cell("文", 10, "center")
        assert len(result) == 10
        # Content should be roughly centered
        assert result[4] == "文"

    def test_format_cell_truncate(self):
        """Test cell content truncation."""
        result = self.viz._format_cell("这是一个很长的文本内容", 8, "left")
        assert len(result) == 8
        assert result.endswith("…")

    def test_create_row(self):
        """Test row creation."""
        from visualization.table import TableColumn

        columns = [
            TableColumn("序号", 4, "center"),
            TableColumn("名称", 10, "left"),
        ]
        values = ["1", "测试"]

        result = self.viz._create_row(columns, values)
        assert "1" in result
        assert "测试" in result

    def test_score_bar(self):
        """Test score bar generation."""
        result = self.viz._score_bar(0.5, 10)
        assert len(result) == 10
        assert "█" in result
        assert "░" in result

        result = self.viz._score_bar(0.0, 10)
        assert result == "░" * 10

        result = self.viz._score_bar(1.0, 10)
        assert result == "█" * 10


class TestTreeVisualizer:
    """Tests for TreeVisualizer."""

    def setup_method(self):
        """Set up test fixtures."""
        self.viz = TreeVisualizer()

    def test_make_branch_not_last(self):
        """Test branch creation when not last."""
        line, new_prefix = self.viz._make_branch("    ", False, "Item")
        assert "├" in line
        assert "Item" in line

    def test_make_branch_is_last(self):
        """Test branch creation when last."""
        line, new_prefix = self.viz._make_branch("    ", True, "Item")
        assert "└" in line
        assert "Item" in line

    def test_render_empty_defense_tree(self):
        """Test rendering empty defense tree."""
        from generators.defense_argument import DefenseNarrative

        narrative = DefenseNarrative(narrative_id="test")
        result = self.viz.render_defense_tree(narrative)
        assert "(无辩护论点)" in result

    def test_render_defense_tree_with_arguments(self):
        """Test rendering defense tree with arguments."""
        from generators.defense_argument import DefenseNarrative, DefenseArgument, ArgumentType

        narrative = DefenseNarrative(narrative_id="test")
        arg = DefenseArgument(
            argument_id="arg1",
            rule_id="rule1",
            argument_type=ArgumentType.LEGAL_BASIS,
            content="这是一个测试辩护内容",
        )
        narrative.add_argument(arg)

        result = self.viz.render_defense_tree(narrative)
        assert "辩护论点概览" in result
        assert "法律依据" in result

    def test_render_empty_challenge_tree(self):
        """Test rendering empty challenge tree."""
        from models.challenge import ChallengeReport

        report = ChallengeReport(report_id="test")
        result = self.viz.render_challenge_tree(report)
        assert "(无质疑点)" in result

    def test_render_challenge_tree_with_challenges(self):
        """Test rendering challenge tree with challenges."""
        from models.challenge import ChallengeReport, ChallengePoint, ChallengeType, RiskLevel

        report = ChallengeReport(report_id="test")
        challenge = ChallengePoint(
            challenge_id="c1",
            challenge_type=ChallengeType.COMPLETENESS,
            title="测试质疑标题",
            content="测试质疑内容",
            risk_level=RiskLevel.HIGH,
        )
        report.add_challenge(challenge)

        result = self.viz.render_challenge_tree(report)
        assert "质疑点概览" in result

    def test_render_compliance_tree(self):
        """Test compliance tree rendering."""
        coverage = {
            "rule1": True,
            "rule2": False,
            "rule3": True,
        }

        result = self.viz.render_compliance_tree(coverage)
        assert "合规覆盖率" in result
        assert "66.7%" in result or "67%" in result  # 2/3 coverage


class TestScoreChartVisualizer:
    """Tests for ScoreChartVisualizer."""

    def setup_method(self):
        """Set up test fixtures."""
        self.viz = ScoreChartVisualizer()

    def test_horizontal_bar_chart(self):
        """Test horizontal bar chart rendering."""
        data = {
            "完整性": 0.8,
            "一致性": 0.6,
            "可解释性": 0.4,
        }

        result = self.viz.horizontal_bar_chart(data)
        assert "完整性" in result
        assert "80.0%" in result
        assert "60.0%" in result
        assert "40.0%" in result

    def test_horizontal_bar_chart_no_labels(self):
        """Test horizontal bar chart without labels."""
        data = {"Score": 0.75}
        result = self.viz.horizontal_bar_chart(data, show_labels=False)
        assert "75.0%" in result

    def test_horizontal_bar_chart_no_values(self):
        """Test horizontal bar chart without values."""
        data = {"Score": 0.75}
        result = self.viz.horizontal_bar_chart(data, show_values=False)
        assert "Score" in result
        assert "%" not in result

    def test_vertical_bar_chart(self):
        """Test vertical bar chart rendering."""
        data = {"A": 0.5, "B": 0.75}
        result = self.viz.vertical_bar_chart(data, height=5)
        # Should produce multiple lines
        lines = result.split("\n")
        assert len(lines) > 5

    def test_vertical_bar_chart_empty(self):
        """Test vertical bar chart with no data."""
        result = self.viz.vertical_bar_chart({})
        assert "(无数据)" in result

    def test_score_comparison_chart(self):
        """Test score comparison chart."""
        dimensions = {
            "完整性": 0.8,
            "一致性": 0.6,
        }
        thresholds = {
            "完整性": 0.7,
            "一致性": 0.5,
        }

        result = self.viz.score_comparison_chart(dimensions, thresholds)
        assert "辩护强度评分" in result
        assert "完整性" in result

    def test_progress_gauge(self):
        """Test progress gauge rendering."""
        result = self.viz.progress_gauge(0.75, "测试评分")
        assert "测试评分" in result
        assert "75.0%" in result

    def test_progress_gauge_strong(self):
        """Test progress gauge for strong score."""
        result = self.viz.progress_gauge(0.9)
        assert "强" in result

    def test_progress_gauge_weak(self):
        """Test progress gauge for weak score."""
        result = self.viz.progress_gauge(0.3)
        assert "很弱" in result

    def test_comparison_legend(self):
        """Test legend generation."""
        result = self.viz.comparison_legend()
        assert "图例" in result
        assert "░" in result


class TestDialogueFlowVisualizer:
    """Tests for DialogueFlowVisualizer."""

    def setup_method(self):
        """Set up test fixtures."""
        self.viz = DialogueFlowVisualizer()

    def test_truncate(self):
        """Test text truncation."""
        result = self.viz._truncate("这是一个很长的文本内容", 8)
        assert len(result) <= 8
        assert "…" in result

    def test_truncate_short(self):
        """Test that short text is not truncated."""
        text = "短"
        result = self.viz._truncate(text, 10)
        assert result == text

    def test_get_status_indicator_completed_resolved(self):
        """Test status indicator for resolved round."""
        from dialogue.dialogue_round import DialogueRound, RoundStatus

        round_obj = DialogueRound(
            round_id="r1",
            round_number=1,
            challenge_id="c1",
            challenge_title="Test",
            challenge_content="Test content",
            challenge_type="test",
            risk_level="medium",
            status=RoundStatus.COMPLETED,
        )
        round_obj.is_resolved = True

        result = self.viz._get_status_indicator(round_obj)
        assert "已解决" in result

    def test_get_status_indicator_pending(self):
        """Test status indicator for pending round."""
        from dialogue.dialogue_round import DialogueRound, RoundStatus

        round_obj = DialogueRound(
            round_id="r1",
            round_number=1,
            challenge_id="c1",
            challenge_title="Test",
            challenge_content="Test content",
            challenge_type="test",
            risk_level="medium",
            status=RoundStatus.PENDING,
        )

        result = self.viz._get_status_indicator(round_obj)
        assert "待处理" in result

    def test_render_empty_timeline(self):
        """Test rendering empty timeline."""
        result = self.viz.render_dialogue_timeline([])
        assert "(无对话记录)" in result

    def test_render_timeline_with_rounds(self):
        """Test rendering timeline with dialogue rounds."""
        from dialogue.dialogue_round import DialogueRound, DialogueMessage, DialogueRole, RoundStatus

        round_obj = DialogueRound(
            round_id="r1",
            round_number=1,
            challenge_id="c1",
            challenge_title="测试质疑",
            challenge_content="这是一个测试质疑内容",
            challenge_type="completeness",
            risk_level="high",
            status=RoundStatus.COMPLETED,
        )
        round_obj.add_message(DialogueRole.DEFENDER, "这是辩护内容")
        round_obj.is_resolved = True

        result = self.viz.render_dialogue_timeline([round_obj])
        assert "质疑" in result
        assert "辩护" in result

    def test_render_summary_table_empty(self):
        """Test rendering empty summary table."""
        result = self.viz.render_summary_table([])
        assert "(无对话记录)" in result

    def test_render_summary_table_with_rounds(self):
        """Test rendering summary table with rounds."""
        from dialogue.dialogue_round import DialogueRound, RoundStatus

        round_obj = DialogueRound(
            round_id="r1",
            round_number=1,
            challenge_id="c1",
            challenge_title="测试",
            challenge_content="测试内容",
            challenge_type="test",
            risk_level="medium",
            status=RoundStatus.COMPLETED,
        )
        round_obj.is_resolved = True
        round_obj.defense_strength_score = 0.8

        result = self.viz.render_summary_table([round_obj])
        assert "对话摘要表" in result
        assert "已解决" in result

    def test_render_message_thread_empty(self):
        """Test rendering empty message thread."""
        result = self.viz.render_message_thread([])
        assert "(无消息)" in result

    def test_render_message_thread_with_messages(self):
        """Test rendering message thread with messages."""
        from dialogue.dialogue_round import DialogueMessage, DialogueRole

        messages = [
            DialogueMessage(role=DialogueRole.INSPECTOR, content="质疑内容"),
            DialogueMessage(role=DialogueRole.DEFENDER, content="辩护内容"),
        ]

        result = self.viz.render_message_thread(messages)
        assert "质疑内容" in result
        assert "辩护内容" in result


class TestVisualizationIntegration:
    """Integration tests for visualization module."""

    def test_all_viz_types_importable(self):
        """Test that all visualization types can be imported."""
        from visualization import (
            TableVisualizer,
            TreeVisualizer,
            ScoreChartVisualizer,
            DialogueFlowVisualizer,
        )

        assert TableVisualizer is not None
        assert TreeVisualizer is not None
        assert ScoreChartVisualizer is not None
        assert DialogueFlowVisualizer is not None

    def test_table_visualizer_instantiation(self):
        """Test TableVisualizer can be instantiated."""
        viz = TableVisualizer()
        assert hasattr(viz, "render_challenge_table")
        assert hasattr(viz, "render_score_table")
        assert hasattr(viz, "render_risk_summary")

    def test_tree_visualizer_instantiation(self):
        """Test TreeVisualizer can be instantiated."""
        viz = TreeVisualizer()
        assert hasattr(viz, "render_defense_tree")
        assert hasattr(viz, "render_challenge_tree")
        assert hasattr(viz, "render_compliance_tree")

    def test_score_chart_visualizer_instantiation(self):
        """Test ScoreChartVisualizer can be instantiated."""
        viz = ScoreChartVisualizer()
        assert hasattr(viz, "horizontal_bar_chart")
        assert hasattr(viz, "progress_gauge")
        assert hasattr(viz, "comparison_legend")

    def test_dialogue_flow_visualizer_instantiation(self):
        """Test DialogueFlowVisualizer can be instantiated."""
        viz = DialogueFlowVisualizer()
        assert hasattr(viz, "render_dialogue_timeline")
        assert hasattr(viz, "render_summary_table")
        assert hasattr(viz, "render_message_thread")