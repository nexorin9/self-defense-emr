"""Defense argument data models for structured defense reasoning."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


class ArgumentType(Enum):
    """Type of defense argument."""
    LEGAL_BASIS = "legal_basis"           # Based on laws/regulations
    CLINICAL_JUSTIFICATION = "clinical"    # Clinical reasoning
    PROCEDURAL_COMPLIANCE = "procedural" # Process compliance
    SPECIAL_CIRCUMSTANCES = "special"     # Special circumstances
    EVIDENCE_SUPPORT = "evidence"        # Evidence-based support
    IMPROVEMENT_PLAN = "improvement"     # Improvement measures


class RiskLevel(Enum):
    """Risk level of the argument."""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


@dataclass
class LegalBasis:
    """Legal basis reference for an argument."""
    law_name: str
    article: str
    description: str


@dataclass
class Evidence:
    """Evidence supporting a defense argument."""
    evidence_type: str  # "medical_record", "lab_result", "imaging", etc.
    description: str
    source: str  # Where in the medical record this evidence appears
    timestamp: Optional[datetime] = None


@dataclass
class DefenseArgument:
    """Single defense argument with structured data."""
    argument_id: str
    rule_id: str  # Which compliance rule this argument addresses
    argument_type: ArgumentType
    content: str  # The actual defense narrative

    # Strength metrics
    strength_score: float = 0.0  # 0.0-1.0
    confidence_level: float = 0.0  # 0.0-1.0

    # Supporting elements
    legal_basis: list[LegalBasis] = field(default_factory=list)
    evidences: list[Evidence] = field(default_factory=list)
    clinical_rationale: Optional[str] = None

    # Context
    addressed_challenge: Optional[str] = None
    special_circumstances: Optional[str] = None
    improvement_plan: Optional[str] = None

    def to_dict(self) -> dict:
        """Convert to dictionary representation."""
        return {
            "argument_id": self.argument_id,
            "rule_id": self.rule_id,
            "argument_type": self.argument_type.value,
            "content": self.content,
            "strength_score": self.strength_score,
            "confidence_level": self.confidence_level,
            "legal_basis": [
                {
                    "law_name": lb.law_name,
                    "article": lb.article,
                    "description": lb.description,
                }
                for lb in self.legal_basis
            ],
            "evidences": [
                {
                    "evidence_type": e.evidence_type,
                    "description": e.description,
                    "source": e.source,
                }
                for e in self.evidences
            ],
            "addressed_challenge": self.addressed_challenge,
            "special_circumstances": self.special_circumstances,
            "improvement_plan": self.improvement_plan,
        }


@dataclass
class DefenseNarrative:
    """Complete defense narrative for a medical record."""
    narrative_id: str
    created_at: datetime = field(default_factory=datetime.now)

    # Summary
    summary: str = ""  # Overall summary of the defense

    # Component arguments
    arguments: list[DefenseArgument] = field(default_factory=list)

    # Overall metrics
    overall_strength_score: float = 0.0  # 0.0-1.0
    compliance_coverage: float = 0.0  # Percentage of rules addressed (0.0-1.0)

    # Risk assessment
    identified_risks: list[str] = field(default_factory=list)
    unaddressed_gaps: list[str] = field(default_factory=list)

    # Metadata
    medical_record_id: Optional[str] = None
    total_rules_reviewed: int = 0
    total_arguments_generated: int = 0

    def add_argument(self, argument: DefenseArgument) -> None:
        """Add a defense argument to the narrative."""
        self.arguments.append(argument)
        self.total_arguments_generated += 1

    def get_arguments_by_rule(self, rule_id: str) -> list[DefenseArgument]:
        """Get all arguments addressing a specific rule."""
        return [arg for arg in self.arguments if arg.rule_id == rule_id]

    def get_arguments_by_type(self, arg_type: ArgumentType) -> list[DefenseArgument]:
        """Get all arguments of a specific type."""
        return [arg for arg in self.arguments if arg.argument_type == arg_type]

    def calculate_overall_strength(self) -> float:
        """Calculate overall defense strength score."""
        if not self.arguments:
            return 0.0

        total = sum(arg.strength_score for arg in self.arguments)
        count = len(self.arguments)

        # Weight by confidence
        weighted_total = sum(
            arg.strength_score * arg.confidence_level
            for arg in self.arguments
        )
        confidence_sum = sum(arg.confidence_level for arg in self.arguments)

        if confidence_sum == 0:
            return total / count if count > 0 else 0.0

        self.overall_strength_score = weighted_total / confidence_sum
        return self.overall_strength_score

    def to_dict(self) -> dict:
        """Convert to dictionary representation."""
        return {
            "narrative_id": self.narrative_id,
            "created_at": self.created_at.isoformat(),
            "summary": self.summary,
            "arguments": [arg.to_dict() for arg in self.arguments],
            "overall_strength_score": self.overall_strength_score,
            "compliance_coverage": self.compliance_coverage,
            "identified_risks": self.identified_risks,
            "unaddressed_gaps": self.unaddressed_gaps,
            "medical_record_id": self.medical_record_id,
            "total_rules_reviewed": self.total_rules_reviewed,
            "total_arguments_generated": self.total_arguments_generated,
        }
