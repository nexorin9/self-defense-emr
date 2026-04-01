"""Interactive session history manager.

Tracks the full history of interactive CLI sessions including:
- Input records
- Analysis results
- Dialogue exchanges
- Errors and corrections

Supports session persistence, retrieval, and export.
"""

import json
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Optional, Any


class EntryType(Enum):
    """Types of history entries."""
    INPUT = "input"
    ANALYSIS_RESULT = "analysis_result"
    DIALOGUE_EXCHANGE = "dialogue_exchange"
    ERROR = "error"
    USER_COMMAND = "user_command"
    SYSTEM_MESSAGE = "system_message"


@dataclass
class HistoryEntry:
    """Single entry in the history log."""
    entry_id: str
    timestamp: datetime
    entry_type: EntryType
    content: Any
    metadata: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "entry_id": self.entry_id,
            "timestamp": self.timestamp.isoformat(),
            "entry_type": self.entry_type.value,
            "content": self.content,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "HistoryEntry":
        """Create from dictionary."""
        return cls(
            entry_id=data["entry_id"],
            timestamp=datetime.fromisoformat(data["timestamp"]),
            entry_type=EntryType(data["entry_type"]),
            content=data["content"],
            metadata=data.get("metadata", {}),
        )


@dataclass
class InteractiveSession:
    """Represents a complete interactive session."""
    session_id: str
    started_at: datetime
    ended_at: Optional[datetime] = None
    entries: list[HistoryEntry] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)

    def add_entry(
        self,
        entry_type: EntryType,
        content: Any,
        metadata: Optional[dict] = None,
    ) -> HistoryEntry:
        """Add an entry to the session.

        Args:
            entry_type: Type of entry
            content: Entry content
            metadata: Optional metadata

        Returns:
            Created HistoryEntry
        """
        entry = HistoryEntry(
            entry_id=str(uuid.uuid4())[:8],
            timestamp=datetime.now(),
            entry_type=entry_type,
            content=content,
            metadata=metadata or {},
        )
        self.entries.append(entry)
        return entry

    def get_entries_by_type(self, entry_type: EntryType) -> list[HistoryEntry]:
        """Get all entries of a specific type.

        Args:
            entry_type: Type to filter by

        Returns:
            List of matching entries
        """
        return [e for e in self.entries if e.entry_type == entry_type]

    def get_input_entries(self) -> list[HistoryEntry]:
        """Get all input entries."""
        return self.get_entries_by_type(EntryType.INPUT)

    def get_analysis_results(self) -> list[HistoryEntry]:
        """Get all analysis result entries."""
        return self.get_entries_by_type(EntryType.ANALYSIS_RESULT)

    def get_dialogue_exchanges(self) -> list[HistoryEntry]:
        """Get all dialogue exchange entries."""
        return self.get_entries_by_type(EntryType.DIALOGUE_EXCHANGE)

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "session_id": self.session_id,
            "started_at": self.started_at.isoformat(),
            "ended_at": self.ended_at.isoformat() if self.ended_at else None,
            "entries": [e.to_dict() for e in self.entries],
            "metadata": self.metadata,
            "total_entries": len(self.entries),
        }

    @classmethod
    def from_dict(cls, data: dict) -> "InteractiveSession":
        """Create from dictionary."""
        session = cls(
            session_id=data["session_id"],
            started_at=datetime.fromisoformat(data["started_at"]),
            ended_at=datetime.fromisoformat(data["ended_at"]) if data.get("ended_at") else None,
            metadata=data.get("metadata", {}),
        )
        session.entries = [HistoryEntry.from_dict(e) for e in data.get("entries", [])]
        return session

    def export_to_text(self) -> str:
        """Export session to human-readable text format.

        Returns:
            Formatted text representation
        """
        lines = []
        lines.append("=" * 60)
        lines.append(f"交互会话记录 - ID: {self.session_id}")
        lines.append(f"开始时间: {self.started_at.strftime('%Y-%m-%d %H:%M:%S')}")
        if self.ended_at:
            lines.append(f"结束时间: {self.ended_at.strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append("=" * 60)
        lines.append("")

        for entry in self.entries:
            lines.append(f"[{entry.timestamp.strftime('%H:%M:%S')}] {entry.entry_type.value.upper()}")
            if isinstance(entry.content, str):
                lines.append(entry.content)
            else:
                lines.append(json.dumps(entry.content, ensure_ascii=False, indent=2))
            if entry.metadata:
                lines.append(f"  元数据: {entry.metadata}")
            lines.append("-" * 40)

        return "\n".join(lines)


class HistoryManager:
    """Manages interactive session history.

    Supports:
    - Creating new sessions
    - Recording entries
    - Saving/loading sessions to disk
    - Session export
    """

    def __init__(self, storage_dir: Optional[str] = None):
        """Initialize the history manager.

        Args:
            storage_dir: Directory for persisting sessions
        """
        self.storage_dir = Path(storage_dir) if storage_dir else None
        self._current_session: Optional[InteractiveSession] = None
        self._session_cache: dict[str, InteractiveSession] = {}

        if self.storage_dir:
            self.storage_dir.mkdir(parents=True, exist_ok=True)

    def start_session(
        self,
        session_id: Optional[str] = None,
        metadata: Optional[dict] = None,
    ) -> InteractiveSession:
        """Start a new interactive session.

        Args:
            session_id: Optional session ID (generated if not provided)
            metadata: Optional session metadata

        Returns:
            New InteractiveSession
        """
        self._current_session = InteractiveSession(
            session_id=session_id or str(uuid.uuid4())[:8],
            started_at=datetime.now(),
            metadata=metadata or {},
        )
        self._session_cache[self._current_session.session_id] = self._current_session
        return self._current_session

    def end_session(self) -> Optional[InteractiveSession]:
        """End the current session.

        Returns:
            The ended session, or None if no session was active
        """
        if self._current_session:
            self._current_session.ended_at = datetime.now()
            session = self._current_session
            self._current_session = None
            return session
        return None

    def get_current_session(self) -> Optional[InteractiveSession]:
        """Get the current active session.

        Returns:
            Current session, or None
        """
        return self._current_session

    def add_entry(
        self,
        entry_type: EntryType,
        content: Any,
        metadata: Optional[dict] = None,
    ) -> Optional[HistoryEntry]:
        """Add an entry to the current session.

        Args:
            entry_type: Type of entry
            content: Entry content
            metadata: Optional metadata

        Returns:
            Created entry, or None if no active session
        """
        if self._current_session:
            return self._current_session.add_entry(entry_type, content, metadata)
        return None

    def record_input(self, record_content: str, metadata: Optional[dict] = None) -> Optional[HistoryEntry]:
        """Convenience method to record an input entry.

        Args:
            record_content: The input content
            metadata: Optional metadata

        Returns:
            Created entry, or None if no active session
        """
        return self.add_entry(EntryType.INPUT, record_content, metadata)

    def record_analysis_result(
        self,
        result: dict,
        metadata: Optional[dict] = None,
    ) -> Optional[HistoryEntry]:
        """Convenience method to record an analysis result.

        Args:
            result: Analysis result dictionary
            metadata: Optional metadata

        Returns:
            Created entry, or None if no active session
        """
        return self.add_entry(EntryType.ANALYSIS_RESULT, result, metadata)

    def record_dialogue_exchange(
        self,
        exchange: dict,
        metadata: Optional[dict] = None,
    ) -> Optional[HistoryEntry]:
        """Convenience method to record a dialogue exchange.

        Args:
            exchange: Dialogue exchange content
            metadata: Optional metadata

        Returns:
            Created entry, or None if no active session
        """
        return self.add_entry(EntryType.DIALOGUE_EXCHANGE, exchange, metadata)

    def record_error(
        self,
        error_message: str,
        metadata: Optional[dict] = None,
    ) -> Optional[HistoryEntry]:
        """Convenience method to record an error.

        Args:
            error_message: Error message
            metadata: Optional metadata

        Returns:
            Created entry, or None if no active session
        """
        return self.add_entry(EntryType.ERROR, error_message, metadata)

    def save_session(self, session_id: Optional[str] = None) -> bool:
        """Save a session to disk.

        Args:
            session_id: Session to save (current if not specified)

        Returns:
            True if saved successfully
        """
        if not self.storage_dir:
            return False

        session = None
        if session_id:
            session = self._session_cache.get(session_id)
        else:
            session = self._current_session

        if not session:
            return False

        filepath = self.storage_dir / f"session_{session.session_id}.json"
        try:
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(session.to_dict(), f, ensure_ascii=False, indent=2)
            return True
        except IOError:
            return False

    def load_session(self, session_id: str) -> Optional[InteractiveSession]:
        """Load a session from disk.

        Args:
            session_id: Session ID to load

        Returns:
            Loaded session, or None if not found
        """
        if not self.storage_dir:
            return None

        filepath = self.storage_dir / f"session_{session_id}.json"
        if not filepath.exists():
            return None

        try:
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
            session = InteractiveSession.from_dict(data)
            self._session_cache[session_id] = session
            return session
        except (IOError, json.JSONDecodeError, KeyError):
            return None

    def list_saved_sessions(self) -> list[dict]:
        """List all saved sessions on disk.

        Returns:
            List of session summaries
        """
        if not self.storage_dir:
            return []

        sessions = []
        for filepath in self.storage_dir.glob("session_*.json"):
            try:
                with open(filepath, "r", encoding="utf-8") as f:
                    data = json.load(f)
                sessions.append({
                    "session_id": data.get("session_id"),
                    "started_at": data.get("started_at"),
                    "ended_at": data.get("ended_at"),
                    "total_entries": data.get("total_entries", 0),
                })
            except (IOError, json.JSONDecodeError):
                continue

        return sorted(sessions, key=lambda s: s.get("started_at", ""), reverse=True)

    def delete_session(self, session_id: str) -> bool:
        """Delete a saved session from disk.

        Args:
            session_id: Session ID to delete

        Returns:
            True if deleted successfully
        """
        if not self.storage_dir:
            return False

        filepath = self.storage_dir / f"session_{session_id}.json"
        if filepath.exists():
            try:
                filepath.unlink()
                if session_id in self._session_cache:
                    del self._session_cache[session_id]
                return True
            except IOError:
                return False
        return False

    def export_session_text(
        self,
        session_id: Optional[str] = None,
        output_path: Optional[str] = None,
    ) -> Optional[str]:
        """Export a session to text format.

        Args:
            session_id: Session to export (current if not specified)
            output_path: Optional path to write to

        Returns:
            Exported text, or None if failed
        """
        session = None
        if session_id:
            session = self._session_cache.get(session_id)
        else:
            session = self._current_session

        if not session:
            return None

        text = session.export_to_text()

        if output_path:
            try:
                Path(output_path).write_text(text, encoding="utf-8")
            except IOError:
                return None

        return text

    def get_session_summary(self) -> dict:
        """Get summary of current session.

        Returns:
            Summary dictionary
        """
        if not self._current_session:
            return {"status": "no_active_session"}

        entries_by_type = {}
        for entry_type in EntryType:
            entries_by_type[entry_type.value] = len(
                self._current_session.get_entries_by_type(entry_type)
            )

        return {
            "session_id": self._current_session.session_id,
            "status": "active",
            "started_at": self._current_session.started_at.isoformat(),
            "total_entries": len(self._current_session.entries),
            "entries_by_type": entries_by_type,
            "metadata": self._current_session.metadata,
        }


def create_history_manager(storage_dir: Optional[str] = None) -> HistoryManager:
    """Factory function to create a history manager.

    Args:
        storage_dir: Optional directory for session persistence

    Returns:
        HistoryManager instance
    """
    return HistoryManager(storage_dir=storage_dir)
