"""Main defense scorer module.

Provides the main DefenseScorer class that orchestrates
all scoring dimensions and provides a unified interface.
"""

from typing import Optional, Union

from generators.defense_argument import DefenseArgument, DefenseNarrative
from scoring.overall_score import OverallScorer, OverallScore
from scoring.completeness import CompletenessScorer, CompletenessScore
from scoring.consistency import ConsistencyScorer, ConsistencyScore
from scoring.explainability import ExplainabilityScorer, ExplainabilityScore
from scoring.score_formatter import ScoreFormatter


class DefenseScorer:
    """Main scorer for evaluating defense quality.

    Orchestrates all scoring dimensions and provides
    a unified interface for scoring defense arguments
    and narratives.
    """

    def __init__(self):
        self.overall_scorer = OverallScorer()
        self.completeness_scorer = CompletenessScorer()
        self.consistency_scorer = ConsistencyScorer()
        self.explainability_scorer = ExplainabilityScorer()

    def score_argument(self, argument: DefenseArgument) -> OverallScore:
        """Score a single defense argument.

        Args:
            argument: Defense argument to score

        Returns:
            OverallScore with complete breakdown
        """
        return self.overall_scorer.score_argument(argument)

    def score_narrative(self, narrative: DefenseNarrative) -> OverallScore:
        """Score a complete defense narrative.

        Args:
            narrative: Defense narrative to score

        Returns:
            OverallScore with complete breakdown
        """
        return self.overall_scorer.score(narrative)

    def score(
        self,
        defense: Union[DefenseArgument, DefenseNarrative],
    ) -> OverallScore:
        """Score a defense argument or narrative.

        Args:
            defense: Defense argument or narrative to score

        Returns:
            OverallScore with complete breakdown
        """
        if isinstance(defense, DefenseNarrative):
            return self.score_narrative(defense)
        else:
            return self.score_argument(defense)

    def get_completeness(
        self,
        defense: Union[DefenseArgument, DefenseNarrative],
    ) -> Union[CompletenessScore, list[CompletenessScore]]:
        """Get completeness score(s).

        Args:
            defense: Defense argument or narrative

        Returns:
            CompletenessScore or list of scores
        """
        if isinstance(defense, DefenseNarrative):
            return self.completeness_scorer.score_narrative_completeness(
                arguments=defense.arguments,
                total_rules=defense.total_rules_reviewed,
            )
        return self.completeness_scorer.score(defense)

    def get_consistency(
        self,
        defense: Union[DefenseArgument, DefenseNarrative],
    ) -> Union[ConsistencyScore, ConsistencyScore]:
        """Get consistency score.

        Args:
            defense: Defense argument or narrative

        Returns:
            ConsistencyScore
        """
        if isinstance(defense, DefenseNarrative):
            return self.consistency_scorer.score_narrative_consistency(
                arguments=defense.arguments,
            )
        return self.consistency_scorer.score(defense)

    def get_explainability(
        self,
        defense: Union[DefenseArgument, DefenseNarrative],
    ) -> Union[ExplainabilityScore, ExplainabilityScore]:
        """Get explainability score.

        Args:
            defense: Defense argument or narrative

        Returns:
            ExplainabilityScore
        """
        if isinstance(defense, DefenseNarrative):
            return self.explainability_scorer.score_narrative_explainability(
                arguments=defense.arguments,
            )
        return self.explainability_scorer.score(defense)

    def format_report(
        self,
        defense: Union[DefenseArgument, DefenseNarrative],
        format: str = "text",
    ) -> str:
        """Format score as a report.

        Args:
            defense: Defense argument or narrative
            format: Output format ("text", "markdown", "html")

        Returns:
            Formatted report string
        """
        score = self.score(defense)
        formatter = ScoreFormatter(score)

        if format == "text":
            return formatter.format_text()
        elif format == "markdown":
            return formatter.format_markdown()
        elif format == "html":
            return formatter.format_html()
        elif format == "json":
            return formatter.format_json()
        else:
            raise ValueError(f"Unknown format: {format}")


def score_argument(argument: DefenseArgument) -> OverallScore:
    """Convenience function to score a single argument.

    Args:
        argument: Defense argument to score

    Returns:
        OverallScore
    """
    scorer = DefenseScorer()
    return scorer.score_argument(argument)


def score_narrative(narrative: DefenseNarrative) -> OverallScore:
    """Convenience function to score a narrative.

    Args:
        narrative: Defense narrative to score

    Returns:
        OverallScore
    """
    scorer = DefenseScorer()
    return scorer.score_narrative(narrative)