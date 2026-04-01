"""Defense narrative scoring module.

Provides standalone functions for scoring complete
defense narratives (collections of arguments).
"""

from typing import Optional

from generators.defense_argument import DefenseNarrative, DefenseArgument
from scoring.overall_score import OverallScorer, OverallScore
from scoring.completeness import CompletenessScorer, CompletenessScore
from scoring.consistency import ConsistencyScorer, ConsistencyScore
from scoring.explainability import ExplainabilityScorer, ExplainabilityScore


# Module-level scorer instances for efficiency
_completeness_scorer = CompletenessScorer()
_consistency_scorer = ConsistencyScorer()
_explainability_scorer = ExplainabilityScorer()
_overall_scorer = OverallScorer()


def score_narrative(narrative: DefenseNarrative) -> OverallScore:
    """Score a complete defense narrative.

    Args:
        narrative: Defense narrative to score

    Returns:
        OverallScore with complete breakdown
    """
    return _overall_scorer.score(narrative)


def score_narrative_completeness(narrative: DefenseNarrative) -> CompletenessScore:
    """Score completeness of a defense narrative.

    Args:
        narrative: Defense narrative to score

    Returns:
        CompletenessScore with detailed breakdown
    """
    return _completeness_scorer.score_narrative_completeness(
        arguments=narrative.arguments,
        total_rules=narrative.total_rules_reviewed,
    )


def score_narrative_consistency(narrative: DefenseNarrative) -> ConsistencyScore:
    """Score consistency of a defense narrative.

    Args:
        narrative: Defense narrative to score

    Returns:
        ConsistencyScore with detailed breakdown
    """
    return _consistency_scorer.score_narrative_consistency(
        arguments=narrative.arguments,
    )


def score_narrative_explainability(narrative: DefenseNarrative) -> ExplainabilityScore:
    """Score explainability of a defense narrative.

    Args:
        narrative: Defense narrative to score

    Returns:
        ExplainabilityScore with detailed breakdown
    """
    return _explainability_scorer.score_narrative_explainability(
        arguments=narrative.arguments,
    )


def calculate_argument_diversity(narrative: DefenseNarrative) -> float:
    """Calculate diversity of argument types in narrative.

    Args:
        narrative: Defense narrative

    Returns:
        Diversity score (0.0-1.0)
    """
    if not narrative.arguments:
        return 0.0

    unique_types = len(set(arg.argument_type for arg in narrative.arguments))
    total_possible = len(set(DefenseArgument.__dataclass_fields__.get('argument_type').type.__members__.keys()))

    return min(unique_types / max(total_possible, 1), 1.0)


def calculate_rule_coverage(narrative: DefenseNarrative) -> float:
    """Calculate how many compliance rules are addressed.

    Args:
        narrative: Defense narrative

    Returns:
        Coverage ratio (0.0-1.0)
    """
    if narrative.total_rules_reviewed == 0:
        return 0.0

    addressed_rules = len(set(
        arg.rule_id for arg in narrative.arguments
        if arg.rule_id != "COMPREHENSIVE"
    ))

    return min(addressed_rules / narrative.total_rules_reviewed, 1.0)


def get_narrative_summary(narrative: DefenseNarrative) -> dict:
    """Get a summary of narrative scoring metrics.

    Args:
        narrative: Defense narrative

    Returns:
        Dictionary with summary metrics
    """
    overall = score_narrative(narrative)
    completeness = score_narrative_completeness(narrative)
    consistency = score_narrative_consistency(narrative)
    explainability = score_narrative_explainability(narrative)

    return {
        "overall_score": overall.overall,
        "level": overall.level,
        "level_description": overall.level_description,
        "dimensions": {
            "completeness": completeness.total_score,
            "consistency": consistency.total_score,
            "explainability": explainability.total_score,
        },
        "coverage": calculate_rule_coverage(narrative),
        "argument_count": len(narrative.arguments),
        "argument_types": list(set(arg.argument_type for arg in narrative.arguments)),
        "top_issues": (
            completeness.missing_elements[:2] +
            consistency.inconsistencies[:2] +
            explainability.issues[:2]
        )[:5],
        "priority_fixes": overall.priority_fixes,
        "recommendations": overall.recommendations[:3],
    }


def compare_narratives(
    narrative1: DefenseNarrative,
    narrative2: DefenseNarrative,
) -> dict:
    """Compare two narratives and return relative analysis.

    Args:
        narrative1: First defense narrative
        narrative2: Second defense narrative

    Returns:
        Dictionary with comparison results
    """
    score1 = score_narrative(narrative1)
    score2 = score_narrative(narrative2)

    return {
        "narrative1_score": score1.overall,
        "narrative2_score": score2.overall,
        "difference": score1.overall - score2.overall,
        "winner": "narrative1" if score1.overall > score2.overall else "narrative2" if score2.overall > score1.overall else "tie",
        "dimensions": {
            "completeness": {
                "narrative1": score1.completeness.total_score,
                "narrative2": score2.completeness.total_score,
                "diff": score1.completeness.total_score - score2.completeness.total_score,
            },
            "consistency": {
                "narrative1": score1.consistency.total_score,
                "narrative2": score2.consistency.total_score,
                "diff": score1.consistency.total_score - score2.consistency.total_score,
            },
            "explainability": {
                "narrative1": score1.explainability.total_score,
                "narrative2": score2.explainability.total_score,
                "diff": score1.explainability.total_score - score2.explainability.total_score,
            },
        },
    }


def rank_narratives(narratives: list[DefenseNarrative]) -> list[tuple[DefenseNarrative, float]]:
    """Rank narratives by overall score.

    Args:
        narratives: List of defense narratives

    Returns:
        Sorted list of (narrative, score) tuples, highest score first
    """
    scored = [(narr, score_narrative(narr).overall) for narr in narratives]
    return sorted(scored, key=lambda x: x[1], reverse=True)


def get_weakest_arguments(
    narrative: DefenseNarrative,
    n: int = 3,
) -> list[tuple[DefenseArgument, float]]:
    """Get the weakest N arguments in a narrative.

    Args:
        narrative: Defense narrative
        n: Number of weakest arguments to return

    Returns:
        List of (argument, score) tuples, lowest score first
    """
    from scoring.defense_argument_scoring import score_argument

    scored = [(arg, score_argument(arg).overall) for arg in narrative.arguments]
    return sorted(scored, key=lambda x: x[1])[:n]