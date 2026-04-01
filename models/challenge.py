"""Challenge point data model for inspector-level questioning."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


class ChallengeType(Enum):
    """Type of challenge/question from inspector."""
    TIMELINESS = "timeliness"           # Time-related issues
    COMPLETENESS = "completeness"       # Missing documentation
    CONSISTENCY = "consistency"         # Internal contradictions
    REASONABLENESS = "reasonableness"   # Clinical reasonableness
    COMPLIANCE = "compliance"          # Regulatory compliance
    SIGNATURE = "signature"             # Signature/specimen issues
    DRG = "drg"                         # DRG-related issues
    CONSENT = "consent"                 # Informed consent issues
    CRITICAL_VALUE = "critical_value"   # Critical value handling
    TRANSFUSION = "transfusion"         # Blood transfusion compliance
    FORMATTED = "formatted"             # Template-formatted notes
    OTHER = "other"                     # Other issues


class RiskLevel(Enum):
    """Risk level of the challenge."""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class ChallengeStatus(Enum):
    """Status of challenge in dialogue."""
    OPEN = "open"                       # Not yet addressed
    ADDRESSED = "addressed"            # Defense has been provided
    RESOLVED = "resolved"              # Satisfactorily resolved
    UNRESOLVED = "unresolved"          # Not satisfactorily addressed


@dataclass
class LegalReference:
    """Legal/regulatory reference for a challenge."""
    law_name: str                       # e.g., "《病历书写基本规范》"
    article: str                        # e.g., "第七条"
    description: str                    # Brief description


@dataclass
class ChallengePoint:
    """Single challenge/question from inspector perspective."""
    challenge_id: str
    challenge_type: ChallengeType
    title: str                          # Short title
    content: str                        # Full challenge question

    # Risk assessment
    risk_level: RiskLevel
    severity_score: float = 0.0         # 0.0-1.0, calculated severity

    # Legal/regulatory basis
    legal_references: list[LegalReference] = field(default_factory=list)
    related_rules: list[str] = field(default_factory=list)  # Rule IDs

    # Context
    relevant_record_section: Optional[str] = None  # Which part of record
    evidence_requirements: list[str] = field(default_factory=list)

    # Response guidance
    response_guidance: list[str] = field(default_factory=list)

    # Dialogue status
    status: ChallengeStatus = ChallengeStatus.OPEN
    addressed_in_round: Optional[int] = None  # Which round addressed

    # Metadata
    created_at: datetime = field(default_factory=datetime.now)
    template_id: Optional[str] = None  # Source template ID if from template

    def to_dict(self) -> dict:
        """Convert to dictionary representation."""
        return {
            "challenge_id": self.challenge_id,
            "challenge_type": self.challenge_type.value,
            "title": self.title,
            "content": self.content,
            "risk_level": self.risk_level.value,
            "severity_score": self.severity_score,
            "legal_references": [
                {
                    "law_name": lr.law_name,
                    "article": lr.article,
                    "description": lr.description,
                }
                for lr in self.legal_references
            ],
            "related_rules": self.related_rules,
            "relevant_record_section": self.relevant_record_section,
            "evidence_requirements": self.evidence_requirements,
            "response_guidance": self.response_guidance,
            "status": self.status.value,
            "addressed_in_round": self.addressed_in_round,
            "created_at": self.created_at.isoformat(),
            "template_id": self.template_id,
        }


@dataclass
class ChallengeReport:
    """Complete challenge report for a medical record."""
    report_id: str
    created_at: datetime = field(default_factory=datetime.now)

    # Summary
    total_challenges: int = 0
    critical_count: int = 0
    high_count: int = 0
    medium_count: int = 0
    low_count: int = 0

    # Individual challenges
    challenges: list[ChallengePoint] = field(default_factory=list)

    # Overall risk assessment
    overall_risk_score: float = 0.0     # 0.0-1.0
    compliance_gaps: list[str] = field(default_factory=list)

    # Metadata
    medical_record_id: Optional[str] = None
    based_on_rules: list[str] = field(default_factory=list)  # Rule IDs used
    based_on_templates: list[str] = field(default_factory=list)  # Template IDs used

    def add_challenge(self, challenge: ChallengePoint) -> None:
        """Add a challenge to the report."""
        self.challenges.append(challenge)
        self.total_challenges += 1

        # Update counts
        if challenge.risk_level == RiskLevel.CRITICAL:
            self.critical_count += 1
        elif challenge.risk_level == RiskLevel.HIGH:
            self.high_count += 1
        elif challenge.risk_level == RiskLevel.MEDIUM:
            self.medium_count += 1
        elif challenge.risk_level == RiskLevel.LOW:
            self.low_count += 1

    def get_challenges_by_risk(self, risk_level: RiskLevel) -> list[ChallengePoint]:
        """Get all challenges of a specific risk level."""
        return [c for c in self.challenges if c.risk_level == risk_level]

    def get_challenges_by_type(self, challenge_type: ChallengeType) -> list[ChallengePoint]:
        """Get all challenges of a specific type."""
        return [c for c in self.challenges if c.challenge_type == challenge_type]

    def get_open_challenges(self) -> list[ChallengePoint]:
        """Get all unresolved/open challenges."""
        return [c for c in self.challenges if c.status == ChallengeStatus.OPEN]

    def calculate_overall_risk(self) -> float:
        """Calculate overall risk score based on challenges."""
        if not self.challenges:
            return 0.0

        # Weight by risk level
        weights = {
            RiskLevel.CRITICAL: 1.0,
            RiskLevel.HIGH: 0.75,
            RiskLevel.MEDIUM: 0.5,
            RiskLevel.LOW: 0.25,
        }

        total_weight = sum(weights.get(c.risk_level, 0.25) for c in self.challenges)
        max_weight = len(self.challenges)

        self.overall_risk_score = total_weight / max_weight if max_weight > 0 else 0.0
        return self.overall_risk_score

    def to_dict(self) -> dict:
        """Convert to dictionary representation."""
        return {
            "report_id": self.report_id,
            "created_at": self.created_at.isoformat(),
            "total_challenges": self.total_challenges,
            "risk_breakdown": {
                "critical": self.critical_count,
                "high": self.high_count,
                "medium": self.medium_count,
                "low": self.low_count,
            },
            "challenges": [c.to_dict() for c in self.challenges],
            "overall_risk_score": self.overall_risk_score,
            "compliance_gaps": self.compliance_gaps,
            "medical_record_id": self.medical_record_id,
            "based_on_rules": self.based_on_rules,
            "based_on_templates": self.based_on_templates,
        }