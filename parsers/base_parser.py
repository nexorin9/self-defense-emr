"""Base parser for medical records."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional

from models.medical_record import MedicalRecord


@dataclass
class ParseResult:
    """Result of parsing a medical record."""
    success: bool = False
    medical_record: Optional[MedicalRecord] = None
    raw_content: str = ""
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    parse_time_seconds: float = 0.0

    def add_warning(self, message: str):
        """Add a warning message."""
        self.warnings.append(message)

    def add_error(self, message: str):
        """Add an error message."""
        self.errors.append(message)

    def is_valid(self) -> bool:
        """Check if parse result is valid."""
        return self.success and self.medical_record is not None


class BaseParser(ABC):
    """Base class for medical record parsers."""

    def __init__(self):
        """Initialize parser."""
        self.name = self.__class__.__name__

    @abstractmethod
    def parse(self, content: str) -> ParseResult:
        """
        Parse medical record content.

        Args:
            content: Raw medical record content (text or JSON string)

        Returns:
            ParseResult containing parsed medical record
        """
        pass

    def validate_content(self, content: str) -> bool:
        """
        Validate if content can be parsed.

        Args:
            content: Content to validate

        Returns:
            True if content appears to be valid for this parser
        """
        if not content or not content.strip():
            return False
        return True

    def create_empty_record(self, raw_content: str = "") -> MedicalRecord:
        """Create an empty medical record."""
        return MedicalRecord(raw_text=raw_content)