"""Medical record data models."""
from .medical_record import (
    MedicalRecord,
    Diagnosis,
    Surgery,
    Medication,
    Procedure,
    ProgressNote,
    LabResult,
    PhysicalExamination,
)
from .challenge import (
    ChallengePoint,
    ChallengeReport,
    ChallengeType,
    RiskLevel,
    ChallengeStatus,
    LegalReference,
)

__all__ = [
    "MedicalRecord",
    "Diagnosis",
    "Surgery",
    "Medication",
    "Procedure",
    "ProgressNote",
    "LabResult",
    "PhysicalExamination",
    "ChallengePoint",
    "ChallengeReport",
    "ChallengeType",
    "RiskLevel",
    "ChallengeStatus",
    "LegalReference",
]