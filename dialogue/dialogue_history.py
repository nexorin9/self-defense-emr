"""Dialogue history management for multi-round dialogues."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
from collections import defaultdict

from dialogue.dialogue_round import DialogueRound, DialogueMessage, DialogueRole


@dataclass
class DialogueTurnRecord:
    """Record of a single turn in the dialogue."""
    turn_number: int
    challenge_id: str
    speaker: DialogueRole
    content: str
    timestamp: datetime = field(default_factory=datetime.now)
    evaluation_score: Optional[float] = None
    metadata: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "turn_number": self.turn_number,
            "challenge_id": self.challenge_id,
            "speaker": self.speaker.value,
            "content": self.content,
            "timestamp": self.timestamp.isoformat(),
            "evaluation_score": self.evaluation_score,
            "metadata": self.metadata,
        }


@dataclass
class ChallengeDialogueHistory:
    """Complete dialogue history for a single challenge."""
    challenge_id: str
    dialogue_id: str
    turns: list[DialogueTurnRecord] = field(default_factory=list)

    # Summary statistics
    total_turns: int = 0
    inspector_turns: int = 0
    defender_turns: int = 0
    current_depth: int = 0

    def add_turn(
        self,
        speaker: DialogueRole,
        content: str,
        evaluation_score: Optional[float] = None,
        metadata: Optional[dict] = None,
    ) -> DialogueTurnRecord:
        """Add a turn to the history.

        Args:
            speaker: Who is speaking
            content: Content of the turn
            evaluation_score: Optional evaluation score
            metadata: Optional metadata

        Returns:
            Created turn record
        """
        self.total_turns += 1
        if speaker == DialogueRole.INSPECTOR:
            self.inspector_turns += 1
            self.current_depth += 1
        elif speaker == DialogueRole.DEFENDER:
            self.defender_turns += 1

        turn = DialogueTurnRecord(
            turn_number=self.total_turns,
            challenge_id=self.challenge_id,
            speaker=speaker,
            content=content,
            evaluation_score=evaluation_score,
            metadata=metadata or {},
        )
        self.turns.append(turn)
        return turn

    def get_inspector_turns(self) -> list[DialogueTurnRecord]:
        """Get all inspector turns."""
        return [t for t in self.turns if t.speaker == DialogueRole.INSPECTOR]

    def get_defender_turns(self) -> list[DialogueTurnRecord]:
        """Get all defender turns."""
        return [t for t in self.turns if t.speaker == DialogueRole.DEFENDER]

    def get_last_turn(self) -> Optional[DialogueTurnRecord]:
        """Get the last turn."""
        return self.turns[-1] if self.turns else None

    def get_average_evaluation(self) -> Optional[float]:
        """Get average evaluation score across all turns."""
        scores = [t.evaluation_score for t in self.turns if t.evaluation_score is not None]
        return sum(scores) / len(scores) if scores else None

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "challenge_id": self.challenge_id,
            "dialogue_id": self.dialogue_id,
            "total_turns": self.total_turns,
            "inspector_turns": self.inspector_turns,
            "defender_turns": self.defender_turns,
            "current_depth": self.current_depth,
            "turns": [t.to_dict() for t in self.turns],
        }


@dataclass
class DialogueSessionHistory:
    """Complete history of a multi-round dialogue session."""
    dialogue_id: str
    started_at: datetime = field(default_factory=datetime.now)
    ended_at: Optional[datetime] = None

    # Challenge-specific histories
    challenge_histories: dict[str, ChallengeDialogueHistory] = field(default_factory=dict)

    # Overall statistics
    total_challenges: int = 0
    resolved_challenges: int = 0
    unresolved_challenges: int = 0

    # Cross-challenge metadata
    metadata: dict = field(default_factory=dict)

    def add_challenge_history(self, challenge_id: str) -> ChallengeDialogueHistory:
        """Add a new challenge history.

        Args:
            challenge_id: ID of the challenge

        Returns:
            New ChallengeDialogueHistory
        """
        history = ChallengeDialogueHistory(
            challenge_id=challenge_id,
            dialogue_id=self.dialogue_id,
        )
        self.challenge_histories[challenge_id] = history
        self.total_challenges += 1
        return history

    def get_challenge_history(self, challenge_id: str) -> Optional[ChallengeDialogueHistory]:
        """Get history for a specific challenge.

        Args:
            challenge_id: Challenge ID

        Returns:
            ChallengeDialogueHistory or None
        """
        return self.challenge_histories.get(challenge_id)

    def add_turn_to_challenge(
        self,
        challenge_id: str,
        speaker: DialogueRole,
        content: str,
        evaluation_score: Optional[float] = None,
        metadata: Optional[dict] = None,
    ) -> DialogueTurnRecord:
        """Add a turn to a specific challenge's history.

        Args:
            challenge_id: Challenge ID
            speaker: Who is speaking
            content: Turn content
            evaluation_score: Optional evaluation score
            metadata: Optional metadata

        Returns:
            Created turn record
        """
        # Create challenge history if doesn't exist
        if challenge_id not in self.challenge_histories:
            self.add_challenge_history(challenge_id)

        history = self.challenge_histories[challenge_id]
        return history.add_turn(speaker, content, evaluation_score, metadata)

    def record_resolution(self, challenge_id: str, is_resolved: bool) -> None:
        """Record challenge resolution.

        Args:
            challenge_id: Challenge ID
            is_resolved: Whether it was resolved
        """
        if is_resolved:
            self.resolved_challenges += 1
        else:
            self.unresolved_challenges += 1

    def get_all_turns_for_challenge(self, challenge_id: str) -> list[DialogueTurnRecord]:
        """Get all turns for a challenge.

        Args:
            challenge_id: Challenge ID

        Returns:
            List of turn records
        """
        history = self.challenge_histories.get(challenge_id)
        return history.turns if history else []

    def get_dialogue_summary(self) -> dict:
        """Get a summary of the dialogue session.

        Returns:
            Summary dictionary
        """
        return {
            "dialogue_id": self.dialogue_id,
            "started_at": self.started_at.isoformat(),
            "ended_at": self.ended_at.isoformat() if self.ended_at else None,
            "total_challenges": self.total_challenges,
            "resolved_challenges": self.resolved_challenges,
            "unresolved_challenges": self.unresolved_challenges,
            "resolution_rate": (
                self.resolved_challenges / self.total_challenges
                if self.total_challenges > 0 else 0.0
            ),
            "total_turns": sum(h.total_turns for h in self.challenge_histories.values()),
            "challenge_depths": {
                cid: h.current_depth
                for cid, h in self.challenge_histories.items()
            },
        }

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "dialogue_id": self.dialogue_id,
            "started_at": self.started_at.isoformat(),
            "ended_at": self.ended_at.isoformat() if self.ended_at else None,
            "total_challenges": self.total_challenges,
            "resolved_challenges": self.resolved_challenges,
            "unresolved_challenges": self.unresolved_challenges,
            "challenge_histories": {
                cid: h.to_dict()
                for cid, h in self.challenge_histories.items()
            },
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "DialogueSessionHistory":
        """Create from dictionary.

        Args:
            data: Dictionary data

        Returns:
            DialogueSessionHistory instance
        """
        session = cls(
            dialogue_id=data["dialogue_id"],
            total_challenges=data.get("total_challenges", 0),
            resolved_challenges=data.get("resolved_challenges", 0),
            unresolved_challenges=data.get("unresolved_challenges", 0),
            metadata=data.get("metadata", {}),
        )

        if data.get("started_at"):
            session.started_at = datetime.fromisoformat(data["started_at"])
        if data.get("ended_at"):
            session.ended_at = datetime.fromisoformat(data["ended_at"])

        # Reconstruct challenge histories
        for cid, ch_data in data.get("challenge_histories", {}).items():
            ch = ChallengeDialogueHistory(
                challenge_id=ch_data["challenge_id"],
                dialogue_id=ch_data["dialogue_id"],
                total_turns=ch_data.get("total_turns", 0),
                inspector_turns=ch_data.get("inspector_turns", 0),
                defender_turns=ch_data.get("defender_turns", 0),
                current_depth=ch_data.get("current_depth", 0),
            )
            for turn_data in ch_data.get("turns", []):
                turn = DialogueTurnRecord(
                    turn_number=turn_data["turn_number"],
                    challenge_id=turn_data["challenge_id"],
                    speaker=DialogueRole(turn_data["speaker"]),
                    content=turn_data["content"],
                    timestamp=datetime.fromisoformat(turn_data["timestamp"]),
                    evaluation_score=turn_data.get("evaluation_score"),
                    metadata=turn_data.get("metadata", {}),
                )
                ch.turns.append(turn)
            session.challenge_histories[cid] = ch

        return session


class DialogueHistoryManager:
    """Manager for multiple dialogue session histories."""

    def __init__(self):
        """Initialize history manager."""
        self._sessions: dict[str, DialogueSessionHistory] = defaultdict(DialogueSessionHistory)

    def create_session(self, dialogue_id: str) -> DialogueSessionHistory:
        """Create a new dialogue session history.

        Args:
            dialogue_id: Unique dialogue session ID

        Returns:
            New DialogueSessionHistory
        """
        session = DialogueSessionHistory(dialogue_id=dialogue_id)
        self._sessions[dialogue_id] = session
        return session

    def get_session(self, dialogue_id: str) -> Optional[DialogueSessionHistory]:
        """Get a dialogue session history.

        Args:
            dialogue_id: Dialogue session ID

        Returns:
            DialogueSessionHistory or None
        """
        return self._sessions.get(dialogue_id)

    def end_session(self, dialogue_id: str) -> None:
        """End a dialogue session.

        Args:
            dialogue_id: Dialogue session ID
        """
        session = self._sessions.get(dialogue_id)
        if session and session.ended_at is None:
            session.ended_at = datetime.now()

    def delete_session(self, dialogue_id: str) -> None:
        """Delete a dialogue session history.

        Args:
            dialogue_id: Dialogue session ID
        """
        if dialogue_id in self._sessions:
            del self._sessions[dialogue_id]

    def list_sessions(self, include_ended: bool = True) -> list[str]:
        """List all dialogue session IDs.

        Args:
            include_ended: Whether to include ended sessions

        Returns:
            List of session IDs
        """
        if include_ended:
            return list(self._sessions.keys())

        return [
            sid for sid, session in self._sessions.items()
            if session.ended_at is None
        ]

    def get_all_summaries(self) -> list[dict]:
        """Get summaries of all sessions.

        Returns:
            List of session summaries
        """
        return [
            session.get_dialogue_summary()
            for session in self._sessions.values()
        ]
