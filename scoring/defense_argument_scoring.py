"""Defense argument scoring module.

Provides standalone functions for scoring individual
defense arguments outside of the main DefenseScorer class.
"""

from typing import Optional

from generators.defense_argument import DefenseArgument, ArgumentType
from scoring.completeness import CompletenessScorer, CompletenessScore
from scoring.consistency import ConsistencyScorer, ConsistencyScore
from scoring.explainability import ExplainabilityScorer, ExplainabilityScore
from scoring.overall_score import OverallScorer, OverallScore


# Module-level scorer instances for efficiency
_completeness_scorer = CompletenessScorer()
_consistency_scorer = ConsistencyScorer()
_explainability_scorer = ExplainabilityScorer()
_overall_scorer = OverallScorer()


def score_argument(argument: DefenseArgument) -> OverallScore:
    """Score a single defense argument across all dimensions.

    Args:
        argument: Defense argument to score

    Returns:
        OverallScore with complete breakdown
    """
    return _overall_scorer.score_argument(argument)


def score_argument_completeness(argument: DefenseArgument) -> CompletenessScore:
    """Score completeness of a defense argument.

    Args:
        argument: Defense argument to score

    Returns:
        CompletenessScore with detailed breakdown
    """
    return _completeness_scorer.score(argument)


def score_argument_consistency(argument: DefenseArgument) -> ConsistencyScore:
    """Score consistency of a defense argument.

    Args:
        argument: Defense argument to score

    Returns:
        ConsistencyScore with detailed breakdown
    """
    return _consistency_scorer.score(argument)


def score_argument_explainability(argument: DefenseArgument) -> ExplainabilityScore:
    """Score explainability of a defense argument.

    Args:
        argument: Defense argument to score

    Returns:
        ExplainabilityScore with detailed breakdown
    """
    return _explainability_scorer.score(argument)


def get_argument_type_confidence(arg_type: ArgumentType) -> float:
    """Get expected confidence level for an argument type.

    Different argument types have different inherent confidence levels:
    - LEGAL_BASIS: High confidence (0.8)
    - PROCEDURAL_COMPLIANCE: Medium-high (0.75)
    - EVIDENCE_SUPPORT: Medium (0.7)
    - CLINICAL_JUSTIFICATION: Medium (0.65)
    - SPECIAL_CIRCUMSTANCES: Lower (0.5)
    - IMPROVEMENT_PLAN: Medium-low (0.6)

    Args:
        arg_type: Type of defense argument

    Returns:
        Expected confidence score (0.0-1.0)
    """
    confidence_map = {
        ArgumentType.LEGAL_BASIS: 0.8,
        ArgumentType.PROCEDURAL_COMPLIANCE: 0.75,
        ArgumentType.EVIDENCE_SUPPORT: 0.7,
        ArgumentType.CLINICAL_JUSTIFICATION: 0.65,
        ArgumentType.SPECIAL_CIRCUMSTANCES: 0.5,
        ArgumentType.IMPROVEMENT_PLAN: 0.6,
    }
    return confidence_map.get(arg_type, 0.5)


def compare_arguments(
    argument1: DefenseArgument,
    argument2: DefenseArgument,
) -> dict[str, float]:
    """Compare two arguments and return relative scores.

    Args:
        argument1: First defense argument
        argument2: Second defense argument

    Returns:
        Dictionary with relative comparison scores
    """
    score1 = score_argument(argument1)
    score2 = score_argument(argument2)

    # Calculate relative differences
    diff = score1.overall - score2.overall

    return {
        "argument1_score": score1.overall,
        "argument2_score": score2.overall,
        "difference": diff,
        "argument1_wins": diff > 0,
        "argument2_wins": diff < 0,
        "tie": abs(diff) < 0.01,
        # Dimension comparisons
        "completeness_diff": score1.completeness.total_score - score2.completeness.total_score,
        "consistency_diff": score1.consistency.total_score - score2.consistency.total_score,
        "explainability_diff": score1.explainability.total_score - score2.explainability.total_score,
    }


def rank_arguments(arguments: list[DefenseArgument]) -> list[tuple[DefenseArgument, float]]:
    """Rank arguments by overall score.

    Args:
        arguments: List of defense arguments

    Returns:
        Sorted list of (argument, score) tuples, highest score first
    """
    scored = [(arg, score_argument(arg).overall) for arg in arguments]
    return sorted(scored, key=lambda x: x[1], reverse=True)


def get_top_arguments(
    arguments: list[DefenseArgument],
    n: int = 3,
) -> list[tuple[DefenseArgument, float]]:
    """Get top N arguments by score.

    Args:
        arguments: List of defense arguments
        n: Number of top arguments to return

    Returns:
        List of top N (argument, score) tuples
    """
    ranked = rank_arguments(arguments)
    return ranked[:n]