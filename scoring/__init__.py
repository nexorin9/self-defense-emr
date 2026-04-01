"""Scoring module for evaluating defense quality and persuasiveness.

This module provides multi-dimensional scoring for medical record self-defense:
- Completeness: How complete the defense is
- Consistency: Internal logical consistency
- Explainability: How well the defense explains the medical decisions
- Overall: Weighted combination of all dimensions
"""

from scoring.defense_scorer import DefenseScorer
from scoring.defense_argument_scoring import score_argument
from scoring.narrative_scoring import score_narrative
from scoring.completeness import CompletenessScorer, ScoreDimension as CompletenessDimension
from scoring.consistency import ConsistencyScorer, ConsistencyFactors
from scoring.explainability import ExplainabilityScorer, ExplainabilityFactors
from scoring.overall_score import OverallScore, OverallScorer
from scoring.score_formatter import ScoreFormatter, format_score, get_score_color, get_score_badge

__all__ = [
    # Main scorer
    "DefenseScorer",
    # Individual scoring functions
    "score_argument",
    "score_narrative",
    # Completeness
    "CompletenessScorer",
    "CompletenessDimension",
    # Consistency
    "ConsistencyScorer",
    "ConsistencyFactors",
    # Explainability
    "ExplainabilityScorer",
    "ExplainabilityFactors",
    # Overall
    "OverallScore",
    "OverallScorer",
    # Formatter
    "ScoreFormatter",
    "format_score",
    "get_score_color",
    "get_score_badge",
]