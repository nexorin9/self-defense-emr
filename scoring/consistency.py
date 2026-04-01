"""Consistency scoring dimension.

Evaluates internal logical consistency of defense arguments:
- Tone consistency (hedging vs certainty language)
- Statement consistency across the argument
- Temporal consistency (dates, sequence of events)
- Cross-reference consistency (between legal basis and claims)
"""

from dataclasses import dataclass
from typing import Optional
import re

from generators.defense_argument import DefenseArgument


@dataclass
class ConsistencyFactors:
    """Detailed consistency factors."""
    tone_score: float           # Confidence vs hedging language balance
    structure_score: float       # Well-organized vs rambling
    claim_support_score: float   # Claims are supported by evidence
    internal_logic_score: float  # No internal contradictions
    temporal_score: float        # Timeline consistency

    def to_dict(self) -> dict:
        return {
            "tone_score": self.tone_score,
            "structure_score": self.structure_score,
            "claim_support_score": self.claim_support_score,
            "internal_logic_score": self.internal_logic_score,
            "temporal_score": self.temporal_score,
        }


@dataclass
class ConsistencyScore:
    """Consistency score breakdown."""
    factors: ConsistencyFactors
    total_score: float
    inconsistencies: list[str]
    warnings: list[str]

    def to_dict(self) -> dict:
        return {
            "factors": self.factors.to_dict(),
            "total_score": self.total_score,
            "inconsistencies": self.inconsistencies,
            "warnings": self.warnings,
        }


class ConsistencyScorer:
    """Scores consistency of defense arguments."""

    # Hedging words that reduce confidence
    HEDGING_WORDS = [
        "可能", "也许", "大致", "应该", "似乎", "好像", "估计",
        "大概", "可能", "或许", "一般来说", "通常情况", "一般情况下",
    ]

    # Certainty words that increase confidence
    CERTAINTY_WORDS = [
        "明确", "确定", "确实", "完全", "充分", "无疑", "肯定",
        "准确", "具体", "严格", "规范", "完整", "清晰", "显然",
    ]

    # Logical connectors
    LOGICAL_CONNECTORS = [
        "因此", "所以", "故", "由于", "基于", "按照", "根据",
        "可见", "说明", "表明", "证明", "得出", "推断",
    ]

    # Contradiction patterns (simple detection)
    CONTRADICTION_PATTERNS = [
        (r"不存在", r"存在"),  # Existence contradiction
        (r"未进行", r"已进行"),  # Action contradiction
        (r"无", r"有"),  # Presence contradiction
    ]

    def score(self, argument: DefenseArgument) -> ConsistencyScore:
        """Score consistency of a defense argument.

        Args:
            argument: Defense argument to score

        Returns:
            ConsistencyScore with detailed breakdown
        """
        content = argument.content.lower() if argument.content else ""
        inconsistencies = []
        warnings = []

        # 1. Tone score (hedging vs certainty)
        tone_score = self._score_tone(content)

        # 2. Structure score
        structure_score = self._score_structure(content)

        # 3. Claim-support score
        claim_support_score = self._score_claim_support(content, argument)

        # 4. Internal logic score
        internal_logic_score = self._score_internal_logic(content)
        if internal_logic_score < 0.5:
            inconsistencies.append("内容存在逻辑矛盾或前后不一致")

        # 5. Temporal score
        temporal_score = self._score_temporal_consistency(content)
        if temporal_score < 0.5:
            warnings.append("时间线描述可能存在不一致")

        factors = ConsistencyFactors(
            tone_score=tone_score,
            structure_score=structure_score,
            claim_support_score=claim_support_score,
            internal_logic_score=internal_logic_score,
            temporal_score=temporal_score,
        )

        # Calculate weighted total
        weights = {
            "tone": 0.20,
            "structure": 0.15,
            "claim_support": 0.30,
            "internal_logic": 0.25,
            "temporal": 0.10,
        }
        total = (
            tone_score * weights["tone"] +
            structure_score * weights["structure"] +
            claim_support_score * weights["claim_support"] +
            internal_logic_score * weights["internal_logic"] +
            temporal_score * weights["temporal"]
        )

        return ConsistencyScore(
            factors=factors,
            total_score=round(min(max(total, 0.0), 1.0), 3),
            inconsistencies=inconsistencies,
            warnings=warnings,
        )

    def _score_tone(self, content: str) -> float:
        """Score tone consistency (hedging vs certainty)."""
        hedging_count = sum(1 for w in self.HEDGING_WORDS if w in content)
        certainty_count = sum(1 for w in self.CERTAINTY_WORDS if w in content)

        # Base score
        score = 0.5
        # Add certainty points
        score += certainty_count * 0.08
        # Subtract hedging points
        score -= hedging_count * 0.06

        return min(max(score, 0.0), 1.0)

    def _score_structure(self, content: str) -> float:
        """Score structural organization."""
        if not content:
            return 0.0

        # Check for structure indicators
        has_paragraphs = content.count("\n") > 2
        has_lists = bool(re.search(r"^\s*[\d一二三四五六七八九十]、", content, re.MULTILINE))
        has_connections = sum(1 for c in self.LOGICAL_CONNECTORS if c in content) >= 2

        score = 0.3  # Base
        if has_paragraphs:
            score += 0.2
        if has_lists:
            score += 0.25
        if has_connections:
            score += 0.25

        return min(score, 1.0)

    def _score_claim_support(
        self,
        content: str,
        argument: DefenseArgument,
    ) -> float:
        """Score whether claims are supported by evidence."""
        if not content:
            return 0.0

        # Check evidence citations in content
        evidence_indicators = ["根据", "依据", "记录", "显示", "报告", "《"]
        has_evidence_ref = any(ind in content for ind in evidence_indicators)

        # Bonus if argument has explicit evidence
        has_explicit_evidence = bool(argument.evidences)

        # Bonus if has legal basis references
        has_legal_ref = bool(argument.legal_basis)

        score = 0.3  # Base
        if has_evidence_ref:
            score += 0.25
        if has_explicit_evidence:
            score += 0.25
        if has_legal_ref:
            score += 0.2

        return min(score, 1.0)

    def _score_internal_logic(self, content: str) -> float:
        """Score internal logical consistency."""
        if not content:
            return 0.5

        # Check for contradictions
        contradictions_found = 0
        for pattern_a, pattern_b in self.CONTRADICTION_PATTERNS:
            has_a = bool(re.search(pattern_a, content))
            has_b = bool(re.search(pattern_b, content))
            if has_a and has_b:
                contradictions_found += 1

        # Penalty for contradictions
        score = max(0.5 - contradictions_found * 0.2, 0.0)

        # Bonus for logical connectors
        connector_count = sum(1 for c in self.LOGICAL_CONNECTORS if c in content)
        score += min(connector_count * 0.05, 0.3)

        return min(score, 1.0)

    def _score_temporal_consistency(self, content: str) -> float:
        """Score temporal consistency of dates and events."""
        if not content:
            return 0.5

        # Look for date patterns
        date_patterns = [
            r"\d{4}年\d{1,2}月\d{1,2}日",
            r"\d{4}-\d{2}-\d{2}",
            r"\d{4}/\d{2}/\d{2}",
        ]

        dates_found = []
        for pattern in date_patterns:
            dates_found.extend(re.findall(pattern, content))

        # If multiple dates, check they don't contradict
        if len(dates_found) >= 2:
            # Simple check: if dates are mentioned, score them as consistent
            return 0.7

        # If no dates, neutral score
        return 0.6

    def score_narrative_consistency(
        self,
        arguments: list[DefenseArgument],
    ) -> ConsistencyScore:
        """Score consistency across an entire narrative.

        Args:
            arguments: List of defense arguments

        Returns:
            Aggregated ConsistencyScore
        """
        if not arguments:
            return ConsistencyScore(
                factors=ConsistencyFactors(0.0, 0.0, 0.0, 0.0, 0.0),
                total_score=0.0,
                inconsistencies=["没有任何论点"],
                warnings=[],
            )

        scores = [self.score(arg) for arg in arguments]

        # Average all factors
        avg_factors = ConsistencyFactors(
            tone_score=sum(s.factors.tone_score for s in scores) / len(scores),
            structure_score=sum(s.factors.structure_score for s in scores) / len(scores),
            claim_support_score=sum(s.factors.claim_support_score for s in scores) / len(scores),
            internal_logic_score=sum(s.factors.internal_logic_score for s in scores) / len(scores),
            temporal_score=sum(s.factors.temporal_score for s in scores) / len(scores),
        )

        # Collect all inconsistencies
        all_inconsistencies = []
        all_warnings = []
        for s in scores:
            all_inconsistencies.extend(s.inconsistencies)
            all_warnings.extend(s.warnings)

        total = sum(s.total_score for s in scores) / len(scores)

        return ConsistencyScore(
            factors=avg_factors,
            total_score=round(total, 3),
            inconsistencies=list(set(all_inconsistencies)),
            warnings=list(set(all_warnings)),
        )