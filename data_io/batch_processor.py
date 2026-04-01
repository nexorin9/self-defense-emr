"""Batch processor for handling multiple medical records."""

import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional, Union, Callable

from data_io.record_importer import RecordImporter, ImportResult
from models.medical_record import MedicalRecord


@dataclass
class BatchImportResult:
    """Result of batch import operation."""
    total_files: int = 0
    successful_imports: int = 0
    failed_imports: int = 0
    medical_records: list[MedicalRecord] = field(default_factory=list)
    errors: list[dict] = field(default_factory=list)
    batch_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])

    def get_successful_records(self) -> list[MedicalRecord]:
        """Get list of successfully imported records."""
        return self.medical_records

    def get_failed_count(self) -> int:
        """Get count of failed imports."""
        return self.failed_imports

    def has_errors(self) -> bool:
        """Check if any imports failed or errors occurred."""
        return self.failed_imports > 0 or len(self.errors) > 0


class BatchProcessor:
    """Processor for batch importing and analyzing multiple medical records."""

    def __init__(self, strict_mode: bool = False):
        """Initialize batch processor.

        Args:
            strict_mode: If True, raise errors on missing fields;
                        if False, use defaults with warnings.
        """
        self.strict_mode = strict_mode
        self.importer = RecordImporter(strict_mode=strict_mode)

    def import_from_directory(
        self,
        directory: Union[str, Path],
        file_pattern: str = "*.json",
        recursive: bool = True,
        progress_callback: Optional[Callable[[int, int], None]] = None,
    ) -> BatchImportResult:
        """Import all medical records from a directory.

        Args:
            directory: Directory containing JSON files.
            file_pattern: Glob pattern for matching files.
            recursive: If True, search subdirectories.
            progress_callback: Optional callback(current, total) for progress.

        Returns:
            BatchImportResult with all import results.
        """
        path = Path(directory)
        if not path.exists():
            return BatchImportResult(
                total_files=0,
                errors=[{"error": f"目录不存在: {directory}"}],
            )

        # Find all matching files
        if recursive:
            files = list(path.rglob(file_pattern))
        else:
            files = list(path.glob(file_pattern))

        result = BatchImportResult(total_files=len(files))

        for i, file_path in enumerate(files):
            if progress_callback:
                progress_callback(i + 1, len(files))

            import_result = self.importer.import_file(file_path)

            if import_result.success and import_result.medical_record:
                result.medical_records.append(import_result.medical_record)
                result.successful_imports += 1
            else:
                result.failed_imports += 1
                result.errors.append({
                    "file": str(file_path),
                    "error": import_result.error_message or "Unknown error",
                })

        return result

    def import_from_file_list(
        self,
        file_paths: list[Union[str, Path]],
        progress_callback: Optional[Callable[[int, int], None]] = None,
    ) -> BatchImportResult:
        """Import medical records from a list of file paths.

        Args:
            file_paths: List of JSON file paths.
            progress_callback: Optional callback(current, total) for progress.

        Returns:
            BatchImportResult with all import results.
        """
        result = BatchImportResult(total_files=len(file_paths))

        for i, file_path in enumerate(file_paths):
            if progress_callback:
                progress_callback(i + 1, len(file_paths))

            import_result = self.importer.import_file(file_path)

            if import_result.success and import_result.medical_record:
                result.medical_records.append(import_result.medical_record)
                result.successful_imports += 1
            else:
                result.failed_imports += 1
                result.errors.append({
                    "file": str(file_path),
                    "error": import_result.error_message or "Unknown error",
                })

        return result

    def import_from_single_file(
        self,
        file_path: Union[str, Path],
    ) -> BatchImportResult:
        """Import a single medical record file.

        Args:
            file_path: Path to JSON file.

        Returns:
            BatchImportResult with single import result.
        """
        result = BatchImportResult(total_files=1)
        import_result = self.importer.import_file(file_path)

        if import_result.success and import_result.medical_record:
            result.medical_records.append(import_result.medical_record)
            result.successful_imports += 1
        else:
            result.failed_imports += 1
            result.errors.append({
                "file": str(file_path),
                "error": import_result.error_message or "Unknown error",
            })

        return result

    def get_record_by_patient_id(
        self,
        records: list[MedicalRecord],
        patient_id: str,
    ) -> Optional[MedicalRecord]:
        """Find a medical record by patient ID.

        Args:
            records: List of medical records.
            patient_id: Patient ID to search for.

        Returns:
            MedicalRecord if found, None otherwise.
        """
        for record in records:
            if record.patient_id == patient_id:
                return record
        return None

    def filter_records_by_department(
        self,
        records: list[MedicalRecord],
        department: str,
    ) -> list[MedicalRecord]:
        """Filter records by department.

        Args:
            records: List of medical records.
            department: Department name to filter by.

        Returns:
            Filtered list of MedicalRecords.
        """
        return [r for r in records if r.department == department]

    def filter_records_by_date_range(
        self,
        records: list[MedicalRecord],
        start_date=None,
        end_date=None,
    ) -> list[MedicalRecord]:
        """Filter records by admission date range.

        Args:
            records: List of medical records.
            start_date: Start date (inclusive).
            end_date: End date (inclusive).

        Returns:
            Filtered list of MedicalRecords.
        """
        from datetime import datetime

        filtered = []
        for record in records:
            if not record.admission_date:
                continue

            if start_date and record.admission_date < start_date:
                continue
            if end_date and record.admission_date > end_date:
                continue

            filtered.append(record)

        return filtered