#!/usr/bin/env python3
"""CLI wrapper for Python visualization module.

This script provides a command-line interface to the visualization
module, allowing TypeScript/Node.js to call Python visualization functions.
"""

import json
import sys


def render_table_viz(viz_type: str, data: dict) -> str:
    """Render table visualization."""
    from visualization.table import TableVisualizer

    viz = TableVisualizer()

    if viz_type == "challenge":
        from models.challenge import ChallengeReport, ChallengePoint, RiskLevel, ChallengeType, LegalReference

        # Reconstruct challenge report from data
        report = ChallengeReport(
            report_id=data["report"]["report_id"],
            total_challenges=data["report"]["total_challenges"],
            challenges=[],
        )

        for c_data in data["report"].get("challenges", []):
            challenge = ChallengePoint(
                challenge_id=c_data["challenge_id"],
                challenge_type=ChallengeType(c_data["challenge_type"]),
                title=c_data["title"],
                content=c_data["content"],
                risk_level=RiskLevel(c_data["risk_level"]),
            )
            report.challenges.append(challenge)
            report.add_challenge(challenge)

        return viz.render_challenge_table(report)

    elif viz_type == "score":
        scores = data["scores"]
        return viz.render_score_table(
            completeness=scores["completeness"],
            consistency=scores["consistency"],
            explainability=scores["explainability"],
            overall=scores["overall"],
            level=scores["level"],
        )

    elif viz_type == "risk_summary":
        from models.challenge import ChallengeReport, ChallengePoint, RiskLevel, ChallengeType

        report = ChallengeReport(
            report_id=data["report"]["report_id"],
            total_challenges=data["report"]["total_challenges"],
            challenges=[],
        )

        for c_data in data["report"].get("challenges", []):
            challenge = ChallengePoint(
                challenge_id=c_data["challenge_id"],
                challenge_type=ChallengeType(c_data["challenge_type"]),
                title=c_data["title"],
                content=c_data["content"],
                risk_level=RiskLevel(c_data["risk_level"]),
            )
            report.challenges.append(challenge)
            report.add_challenge(challenge)

        return viz.render_risk_summary(report)

    return "(未知表格类型)"


def render_tree_viz(viz_type: str, data: dict) -> str:
    """Render tree visualization."""
    from visualization.tree import TreeVisualizer

    viz = TreeVisualizer()

    if viz_type == "defense":
        from generators.defense_argument import DefenseNarrative, DefenseArgument, ArgumentType

        narrative = DefenseNarrative(
            narrative_id=data["narrative"]["narrative_id"],
            summary=data["narrative"].get("summary", ""),
            arguments=[],
        )

        for arg_data in data["narrative"].get("arguments", []):
            arg = DefenseArgument(
                argument_id=arg_data["argument_id"],
                rule_id=arg_data["rule_id"],
                argument_type=ArgumentType(arg_data["argument_type"]),
                content=arg_data["content"],
                strength_score=arg_data.get("strength_score", 0.0),
                confidence_level=arg_data.get("confidence_level", 0.0),
            )
            narrative.arguments.append(arg)

        return viz.render_defense_tree(narrative)

    elif viz_type == "challenge":
        from models.challenge import ChallengeReport, ChallengePoint, RiskLevel, ChallengeType

        report = ChallengeReport(
            report_id=data["report"]["report_id"],
            total_challenges=data["report"]["total_challenges"],
            challenges=[],
        )

        for c_data in data["report"].get("challenges", []):
            challenge = ChallengePoint(
                challenge_id=c_data["challenge_id"],
                challenge_type=ChallengeType(c_data["challenge_type"]),
                title=c_data["title"],
                content=c_data["content"],
                risk_level=RiskLevel(c_data["risk_level"]),
            )
            report.challenges.append(challenge)
            report.add_challenge(challenge)

        return viz.render_challenge_tree(report)

    elif viz_type == "compliance":
        coverage = data.get("coverage", {})
        return viz.render_compliance_tree(coverage)

    return "(未知树类型)"


def render_score_chart_viz(viz_type: str, data: dict) -> str:
    """Render score chart visualization."""
    from visualization.score_chart import ScoreChartVisualizer

    viz = ScoreChartVisualizer()

    if viz_type == "bar":
        scores = data["scores"]
        dims = {
            "完整性": scores.get("completeness", 0),
            "一致性": scores.get("consistency", 0),
            "可解释性": scores.get("explainability", 0),
            "综合评分": scores.get("overall", 0),
        }
        return viz.horizontal_bar_chart(dims)

    elif viz_type == "comparison":
        dims = data.get("dimensions", {})
        thresholds = data.get("thresholds")
        return viz.score_comparison_chart(dims, thresholds)

    elif viz_type == "gauge":
        score = data.get("score", 0)
        label = data.get("label", "综合评分")
        return viz.progress_gauge(score, label)

    return "(未知图表类型)"


def render_dialogue_flow_viz(viz_type: str, data: dict) -> str:
    """Render dialogue flow visualization."""
    from visualization.dialogue_flow import DialogueFlowVisualizer
    from dialogue.dialogue_round import DialogueRound, DialogueMessage, DialogueRole, RoundStatus

    viz = DialogueFlowVisualizer()

    rounds = []
    for round_data in data.get("rounds", []):
        round_obj = DialogueRound(
            round_id=round_data["round_id"],
            round_number=round_data["round_number"],
            challenge_id=round_data["challenge_id"],
            challenge_title=round_data["challenge_title"],
            challenge_content=round_data["challenge_content"],
            challenge_type=round_data["challenge_type"],
            risk_level=round_data["risk_level"],
            legal_basis=round_data.get("legal_basis"),
            status=RoundStatus(round_data["status"]),
        )

        for msg_data in round_data.get("messages", []):
            msg = DialogueMessage(
                role=DialogueRole(msg_data["role"]),
                content=msg_data["content"],
            )
            round_obj.messages.append(msg)

        round_obj.defense_strength_score = round_data.get("defense_strength_score", 0)
        round_obj.challenge_strength_score = round_data.get("challenge_strength_score", 0)
        round_obj.rebuttal_strength_score = round_data.get("rebuttal_strength_score", 0)
        round_obj.is_resolved = round_data.get("is_resolved", False)
        round_obj.resolution_notes = round_data.get("resolution_notes")

        rounds.append(round_obj)

    if viz_type == "timeline":
        return viz.render_dialogue_timeline(rounds)
    elif viz_type == "flowchart":
        return viz.render_dialogue_flowchart(rounds)
    elif viz_type == "summary_table":
        return viz.render_summary_table(rounds)

    return "(未知对话类型)"


def main():
    """Main entry point for CLI wrapper."""
    try:
        # Read input from stdin
        input_data = json.load(sys.stdin)

        viz_type = input_data.get("vizType")
        sub_type = input_data.get("subType")
        data = input_data.get("data", {})

        if viz_type == "table":
            result = render_table_viz(sub_type, data)
        elif viz_type == "tree":
            result = render_tree_viz(sub_type, data)
        elif viz_type == "score_chart":
            result = render_score_chart_viz(sub_type, data)
        elif viz_type == "dialogue_flow":
            result = render_dialogue_flow_viz(sub_type, data)
        else:
            result = f"(未知可视化类型: {viz_type})"

        print(result)

    except Exception as e:
        print(f"错误: {str(e)}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()