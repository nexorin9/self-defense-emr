"""Data models for single dialogue round."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


class DialogueRole(Enum):
    """Role in dialogue."""
    INSPECTOR = "inspector"      # The challenging party (inspector/checker)
    DEFENDER = "defender"         # The defending party (medical staff)
    SYSTEM = "system"            # System evaluator


class RoundStatus(Enum):
    """Status of a dialogue round."""
    PENDING = "pending"          # Round not started
    IN_PROGRESS = "in_progress"  # Round in progress
    COMPLETED = "completed"      # Round completed
    EXPIRED = "expired"          # Round expired without response


@dataclass
class DialogueMessage:
    """Single message in dialogue."""
    role: DialogueRole
    content: str
    timestamp: datetime = field(default_factory=datetime.now)
    metadata: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        """Convert to dictionary representation."""
        return {
            "role": self.role.value,
            "content": self.content,
            "timestamp": self.timestamp.isoformat(),
            "metadata": self.metadata,
        }


@dataclass
class DialogueRound:
    """Complete dialogue round structure."""
    round_id: str
    round_number: int           # 1-indexed round number
    challenge_id: str           # ID of the challenge being addressed
    challenge_title: str        # Short title of the challenge
    challenge_content: str       # Full challenge content
    challenge_type: str         # Type of challenge
    risk_level: str             # Risk level
    legal_basis: Optional[str] = None  # Legal basis for challenge

    # Dialogue messages
    messages: list[DialogueMessage] = field(default_factory=list)

    # Round status
    status: RoundStatus = RoundStatus.PENDING
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    # Evaluation results
    defense_strength_score: float = 0.0   # 0.0-1.0
    challenge_strength_score: float = 0.0 # 0.0-1.0
    rebuttal_strength_score: float = 0.0  # 0.0-1.0

    # Resolution
    is_resolved: bool = False
    resolution_notes: Optional[str] = None

    def add_message(
        self,
        role: DialogueRole,
        content: str,
        metadata: Optional[dict] = None,
    ) -> DialogueMessage:
        """Add a message to the round.

        Args:
            role: Who is speaking
            content: Message content
            metadata: Optional metadata

        Returns:
            Created DialogueMessage
        """
        message = DialogueMessage(
            role=role,
            content=content,
            metadata=metadata or {},
        )
        self.messages.append(message)

        if role == DialogueRole.DEFENDER and self.status == RoundStatus.PENDING:
            self.status = RoundStatus.IN_PROGRESS
            self.started_at = datetime.now()

        return message

    def get_messages_by_role(self, role: DialogueRole) -> list[DialogueMessage]:
        """Get all messages by a specific role.

        Args:
            role: Role to filter by

        Returns:
            List of messages
        """
        return [msg for msg in self.messages if msg.role == role]

    def get_defender_messages(self) -> list[DialogueMessage]:
        """Get all defender messages."""
        return self.get_messages_by_role(DialogueRole.DEFENDER)

    def get_inspector_messages(self) -> list[DialogueMessage]:
        """Get all inspector messages."""
        return self.get_messages_by_role(DialogueRole.INSPECTOR)

    def complete_round(
        self,
        is_resolved: bool,
        resolution_notes: Optional[str] = None,
    ) -> None:
        """Mark the round as completed.

        Args:
            is_resolved: Whether the challenge was resolved
            resolution_notes: Optional notes about resolution
        """
        self.status = RoundStatus.COMPLETED
        self.completed_at = datetime.now()
        self.is_resolved = is_resolved
        self.resolution_notes = resolution_notes

    def to_dict(self) -> dict:
        """Convert to dictionary representation."""
        return {
            "round_id": self.round_id,
            "round_number": self.round_number,
            "challenge_id": self.challenge_id,
            "challenge_title": self.challenge_title,
            "challenge_content": self.challenge_content,
            "challenge_type": self.challenge_type,
            "risk_level": self.risk_level,
            "legal_basis": self.legal_basis,
            "messages": [msg.to_dict() for msg in self.messages],
            "status": self.status.value,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "defense_strength_score": self.defense_strength_score,
            "challenge_strength_score": self.challenge_strength_score,
            "rebuttal_strength_score": self.rebuttal_strength_score,
            "is_resolved": self.is_resolved,
            "resolution_notes": self.resolution_notes,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "DialogueRound":
        """Create from dictionary representation.

        Args:
            data: Dictionary data

        Returns:
            DialogueRound instance
        """
        round_obj = cls(
            round_id=data["round_id"],
            round_number=data["round_number"],
            challenge_id=data["challenge_id"],
            challenge_title=data["challenge_title"],
            challenge_content=data["challenge_content"],
            challenge_type=data["challenge_type"],
            risk_level=data["risk_level"],
            legal_basis=data.get("legal_basis"),
        )

        # Restore messages
        for msg_data in data.get("messages", []):
            msg = DialogueMessage(
                role=DialogueRole(msg_data["role"]),
                content=msg_data["content"],
                timestamp=datetime.fromisoformat(msg_data["timestamp"]),
                metadata=msg_data.get("metadata", {}),
            )
            round_obj.messages.append(msg)

        # Restore status
        if data.get("status"):
            round_obj.status = RoundStatus(data["status"])

        # Restore timestamps
        if data.get("started_at"):
            round_obj.started_at = datetime.fromisoformat(data["started_at"])
        if data.get("completed_at"):
            round_obj.completed_at = datetime.fromisoformat(data["completed_at"])

        # Restore scores
        round_obj.defense_strength_score = data.get("defense_strength_score", 0.0)
        round_obj.challenge_strength_score = data.get("challenge_strength_score", 0.0)
        round_obj.rebuttal_strength_score = data.get("rebuttal_strength_score", 0.0)
        round_obj.is_resolved = data.get("is_resolved", False)
        round_obj.resolution_notes = data.get("resolution_notes")

        return round_obj