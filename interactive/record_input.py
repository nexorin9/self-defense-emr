"""Interactive record input manager for collecting medical record text.

Supports multi-line input with delimiters, field-by-field input mode,
and incremental editing. Provides a structured way to collect medical
record content before analysis.
"""

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


class InputMode(Enum):
    """Input mode for medical record collection."""
    MULTI_LINE = "multi_line"  # 多行整体输入
    FIELD_BY_FIELD = "field_by_field"  # 字段逐个输入
    INCREMENTAL = "incremental"  # 增量追加模式


class RecordField(Enum):
    """Medical record fields that can be collected."""
    PATIENT_ID = "patient_id"
    PATIENT_NAME = "patient_name"
    GENDER = "gender"
    AGE = "age"
    DEPARTMENT = "department"
    ADMISSION_DATE = "admission_date"
    CHIEF_COMPLAINT = "chief_complaint"
    HISTORY_PRESENT_ILLNESS = "history_present_illness"
    DIAGNOSES = "diagnoses"
    MEDICATIONS = "medications"
    SURGERIES = "surgeries"
    LAB_RESULTS = "lab_results"
    PROGRESS_NOTES = "progress_notes"
    DISCHARGE_NOTE = "discharge_note"


@dataclass
class InputSession:
    """Represents a single input session."""
    session_id: str
    mode: InputMode
    started_at: datetime = field(default_factory=datetime.now)
    completed_fields: dict = field(default_factory=dict)
    raw_lines: list[str] = field(default_factory=list)
    current_field: Optional[RecordField] = None

    def is_field_complete(self, field: RecordField) -> bool:
        """Check if a field has been completed."""
        return field.value in self.completed_fields

    def get_field_content(self, field: RecordField) -> Optional[str]:
        """Get content for a specific field."""
        return self.completed_fields.get(field.value)

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "session_id": self.session_id,
            "mode": self.mode.value,
            "started_at": self.started_at.isoformat(),
            "completed_fields": self.completed_fields,
            "raw_lines": self.raw_lines,
            "current_field": self.current_field.value if self.current_field else None,
        }


class RecordInputManager:
    """Manages interactive medical record input.

    Provides multiple input modes to accommodate different
    user preferences and record formats.
    """

    # Default field order for field-by-field mode
    DEFAULT_FIELD_ORDER = [
        RecordField.PATIENT_ID,
        RecordField.PATIENT_NAME,
        RecordField.GENDER,
        RecordField.AGE,
        RecordField.DEPARTMENT,
        RecordField.ADMISSION_DATE,
        RecordField.CHIEF_COMPLAINT,
        RecordField.HISTORY_PRESENT_ILLNESS,
        RecordField.DIAGNOSES,
        RecordField.MEDICATIONS,
        RecordField.SURGERIES,
        RecordField.PROGRESS_NOTES,
    ]

    # Multi-line input terminators
    TERMINATORS = ["", "EOF", "END"]

    def __init__(
        self,
        mode: InputMode = InputMode.MULTI_LINE,
        field_order: Optional[list[RecordField]] = None,
    ):
        """Initialize the input manager.

        Args:
            mode: Default input mode
            field_order: Custom field order for field-by-field mode
        """
        self.mode = mode
        self.field_order = field_order or self.DEFAULT_FIELD_ORDER
        self._current_session: Optional[InputSession] = None

    def start_session(self, session_id: Optional[str] = None) -> InputSession:
        """Start a new input session.

        Args:
            session_id: Optional session ID (generated if not provided)

        Returns:
            New InputSession object
        """
        self._current_session = InputSession(
            session_id=session_id or str(uuid.uuid4())[:8],
            mode=self.mode,
        )
        return self._current_session

    def end_session(self) -> Optional[InputSession]:
        """End current session and return it.

        Returns:
            The ended session, or None if no session was active
        """
        session = self._current_session
        self._current_session = None
        return session

    def add_line(self, line: str) -> None:
        """Add a line to current session.

        Args:
            line: Line of text to add
        """
        if self._current_session:
            self._current_session.raw_lines.append(line)

    def add_lines(self, lines: list[str]) -> None:
        """Add multiple lines to current session.

        Args:
            lines: Lines of text to add
        """
        if self._current_session:
            self._current_session.raw_lines.extend(lines)

    def set_field(self, field: RecordField, content: str) -> None:
        """Set content for a specific field.

        Args:
            field: The field to set
            content: The content value
        """
        if self._current_session:
            self._current_session.completed_fields[field.value] = content

    def get_text_content(self) -> str:
        """Get all raw lines joined as single text.

        Returns:
            All raw lines joined with newlines
        """
        if not self._current_session:
            return ""
        return "\n".join(self._current_session.raw_lines)

    def is_complete(self) -> bool:
        """Check if required fields are complete.

        Returns:
            True if critical fields have content
        """
        if not self._current_session:
            return False
        # Check if at least some content exists
        return len(self._current_session.raw_lines) > 0 or len(self._current_session.completed_fields) > 0

    def get_completion_status(self) -> dict:
        """Get field completion status.

        Returns:
            Dictionary mapping field names to completion status
        """
        if not self._current_session:
            return {}

        status = {}
        for field in self.field_order:
            status[field.value] = self._current_session.is_field_complete(field)
        return status

    def get_progress(self) -> float:
        """Get input progress as a percentage.

        Returns:
            Progress percentage (0.0 - 100.0)
        """
        if not self._current_session:
            return 0.0

        completed = len(self._current_session.completed_fields)
        total = len(self.field_order)

        if total == 0:
            return 100.0

        return (completed / total) * 100.0

    def get_session_summary(self) -> dict:
        """Get a summary of current session.

        Returns:
            Session summary dictionary
        """
        if not self._current_session:
            return {"status": "no_active_session"}

        return {
            "session_id": self._current_session.session_id,
            "mode": self._current_session.mode.value,
            "lines_count": len(self._current_session.raw_lines),
            "fields_completed": len(self._current_session.completed_fields),
            "total_fields": len(self.field_order),
            "progress": self.get_progress(),
            "started_at": self._current_session.started_at.isoformat(),
            "is_complete": self.is_complete(),
        }

    def build_record_dict(self) -> dict:
        """Build a record dictionary from session data.

        Returns:
            Dictionary suitable for passing to analysis pipeline
        """
        if not self._current_session:
            return {}

        record = {}

        # Add field-by-field content
        record.update(self._current_session.completed_fields)

        # Add raw text content
        if self._current_session.raw_lines:
            record["text"] = self.get_text_content()

        return record

    def reset_session(self) -> None:
        """Reset the current session, clearing all data."""
        self._current_session = None


def create_input_manager(
    mode: str = "multi_line",
    field_order: Optional[list[str]] = None,
) -> RecordInputManager:
    """Factory function to create an input manager.

    Args:
        mode: Input mode string ("multi_line", "field_by_field", "incremental")
        field_order: Optional list of field names

    Returns:
        Configured RecordInputManager instance
    """
    input_mode = InputMode.MULTI_LINE
    if mode == "field_by_field":
        input_mode = InputMode.FIELD_BY_FIELD
    elif mode == "incremental":
        input_mode = InputMode.INCREMENTAL

    parsed_fields = None
    if field_order:
        try:
            parsed_fields = [RecordField(f) for f in field_order]
        except ValueError:
            parsed_fields = None

    return RecordInputManager(mode=input_mode, field_order=parsed_fields)
