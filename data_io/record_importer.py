"""Medical record JSON importer for loading and parsing medical records."""

import json
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Optional, Union

from models.medical_record import (
    MedicalRecord,
    Diagnosis,
    DiagnosisType,
    Surgery,
    SurgeryType,
    Medication,
    Procedure,
    LabResult,
    PhysicalExamination,
    ProgressNote,
)


@dataclass
class ImportResult:
    """Result of importing a medical record."""
    success: bool
    medical_record: Optional[MedicalRecord] = None
    error_message: Optional[str] = None
    warnings: list[str] = field(default_factory=list)
    import_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])


class RecordImporter:
    """Importer for medical records in JSON format."""

    def __init__(self, strict_mode: bool = False):
        """Initialize record importer.

        Args:
            strict_mode: If True, raise errors on missing fields;
                        if False, create warnings and use defaults.
        """
        self.strict_mode = strict_mode

    def import_file(self, file_path: Union[str, Path]) -> ImportResult:
        """Import a single medical record from a JSON file.

        Args:
            file_path: Path to the JSON file.

        Returns:
            ImportResult with the imported MedicalRecord or error.
        """
        try:
            path = Path(file_path)
            if not path.exists():
                return ImportResult(
                    success=False,
                    error_message=f"文件不存在: {file_path}",
                )

            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)

            return self.import_dict(data)

        except json.JSONDecodeError as e:
            return ImportResult(
                success=False,
                error_message=f"JSON解析失败: {str(e)}",
            )
        except Exception as e:
            return ImportResult(
                success=False,
                error_message=f"导入失败: {str(e)}",
            )

    def import_dict(self, data: dict) -> ImportResult:
        """Import a medical record from a dictionary.

        Args:
            data: Dictionary containing medical record data.

        Returns:
            ImportResult with the imported MedicalRecord or error.
        """
        warnings = []

        try:
            # Parse basic info
            record = MedicalRecord()

            # Patient info
            record.patient_id = data.get("patient_id")
            record.patient_name = data.get("patient_name")
            record.gender = data.get("gender")
            record.age = data.get("age")
            record.age_unit = data.get("age_unit", "岁")

            # Admission info
            if ad := data.get("admission_date"):
                record.admission_date = self._parse_datetime(ad)
            if dis := data.get("discharge_date"):
                record.discharge_date = self._parse_datetime(dis)
            record.hospitalization_days = data.get("hospitalization_days")
            record.department = data.get("department")
            record.ward = data.get("ward")
            record.bed_number = data.get("bed_number")

            # Diagnoses
            record.admission_diagnosis = data.get("admission_diagnosis")
            record.discharge_diagnosis = data.get("discharge_diagnosis")
            if diagnoses := data.get("diagnoses"):
                for d in diagnoses:
                    diag = self._parse_diagnosis(d)
                    if diag:
                        record.diagnoses.append(diag)

            # Surgeries
            if surgeries := data.get("surgeries"):
                for s in surgeries:
                    surg = self._parse_surgery(s)
                    if surg:
                        record.surgeries.append(surg)

            # Medications
            if medications := data.get("medications"):
                for m in medications:
                    med = self._parse_medication(m)
                    if med:
                        record.medications.append(med)

            # Procedures
            if procedures := data.get("procedures"):
                for p in procedures:
                    proc = self._parse_procedure(p)
                    if proc:
                        record.procedures.append(proc)

            # Lab results
            if lab_results := data.get("lab_results"):
                for lr in lab_results:
                    lab = self._parse_lab_result(lr)
                    if lab:
                        record.lab_results.append(lab)

            # Physical examination
            if pe_data := data.get("physical_examination"):
                record.physical_examination = self._parse_physical_examination(pe_data)

            # Progress notes
            if progress_notes := data.get("progress_notes"):
                for pn in progress_notes:
                    note = self._parse_progress_note(pn)
                    if note:
                        record.progress_notes.append(note)

            # History sections
            record.chief_complaint = data.get("chief_complaint")
            record.history_present_illness = data.get("history_present_illness")
            record.past_history = data.get("past_history")
            record.personal_history = data.get("personal_history")
            record.family_history = data.get("family_history")
            record.allergy_history = data.get("allergy_history")

            # Notes
            record.admission_note = data.get("admission_note")
            record.discharge_note = data.get("discharge_note")

            # Raw text
            record.raw_text = data.get("raw_text")

            # Metadata
            if record_date := data.get("record_date"):
                record.record_date = self._parse_datetime(record_date)

            return ImportResult(
                success=True,
                medical_record=record,
                warnings=warnings,
            )

        except Exception as e:
            return ImportResult(
                success=False,
                error_message=f"数据解析失败: {str(e)}",
                warnings=warnings,
            )

    def _parse_datetime(self, value: Union[str, datetime, None]) -> Optional[datetime]:
        """Parse a datetime value from various formats."""
        if value is None:
            return None
        if isinstance(value, datetime):
            return value
        if isinstance(value, str):
            # Try ISO format first
            for fmt in [
                "%Y-%m-%dT%H:%M:%S",
                "%Y-%m-%dT%H:%M:%S.%f",
                "%Y-%m-%d %H:%M:%S",
                "%Y-%m-%d",
            ]:
                try:
                    return datetime.strptime(value, fmt)
                except ValueError:
                    continue
            # Return current time as fallback with warning
            return None
        return None

    def _parse_diagnosis(self, data: dict) -> Optional[Diagnosis]:
        """Parse a diagnosis from dictionary."""
        if not data:
            return None

        diag_type_str = data.get("type", data.get("diagnosis_type", "primary"))
        diag_type = self._parse_diagnosis_type(diag_type_str)

        onset_date = None
        if od := data.get("onset_date"):
            onset_date = self._parse_datetime(od)

        return Diagnosis(
            name=data.get("name", ""),
            code=data.get("code"),
            diagnosis_type=diag_type,
            description=data.get("description"),
            onset_date=onset_date,
            department=data.get("department"),
        )

    def _parse_diagnosis_type(self, value: str) -> DiagnosisType:
        """Parse diagnosis type from string."""
        mapping = {
            "primary": DiagnosisType.PRIMARY,
            "secondary": DiagnosisType.SECONDARY,
            "admission": DiagnosisType.ADMISSION,
            "discharge": DiagnosisType.DISCHARGE,
            "complication": DiagnosisType.COMPLICATION,
            "主要诊断": DiagnosisType.PRIMARY,
            "次要诊断": DiagnosisType.SECONDARY,
            "入院诊断": DiagnosisType.ADMISSION,
            "出院诊断": DiagnosisType.DISCHARGE,
            "并发症": DiagnosisType.COMPLICATION,
        }
        return mapping.get(value.lower(), DiagnosisType.PRIMARY)

    def _parse_surgery(self, data: dict) -> Optional[Surgery]:
        """Parse a surgery from dictionary."""
        if not data:
            return None

        surg_type_str = data.get("surgery_type", data.get("type", "elective"))
        surg_type = self._parse_surgery_type(surg_type_str)

        surgery_date = None
        if sd := data.get("surgery_date"):
            surgery_date = self._parse_datetime(sd)

        duration = data.get("duration_minutes")
        if isinstance(duration, str):
            try:
                duration = int(duration)
            except ValueError:
                duration = None

        return Surgery(
            name=data.get("name", ""),
            code=data.get("code"),
            surgery_type=surg_type,
            surgery_date=surgery_date,
            surgeon=data.get("surgeon"),
            assistant=data.get("assistant"),
            anesthesia=data.get("anesthesia"),
            duration_minutes=duration,
            level=data.get("level"),
        )

    def _parse_surgery_type(self, value: str) -> SurgeryType:
        """Parse surgery type from string."""
        mapping = {
            "emergency": SurgeryType.EMERGENCY,
            "elective": SurgeryType.ELECTIVE,
            "exploratory": SurgeryType.EXPLORATORY,
            "diagnostic": SurgeryType.DIAGNOSTIC,
            "therapeutic": SurgeryType.THERAPEUTIC,
            "急诊": SurgeryType.EMERGENCY,
            "择期": SurgeryType.ELECTIVE,
            "探查": SurgeryType.EXPLORATORY,
            "诊断": SurgeryType.DIAGNOSTIC,
            "治疗": SurgeryType.THERAPEUTIC,
        }
        return mapping.get(value.lower(), SurgeryType.ELECTIVE)

    def _parse_medication(self, data: dict) -> Optional[Medication]:
        """Parse a medication from dictionary."""
        if not data:
            return None

        start_date = None
        if sd := data.get("start_date"):
            start_date = self._parse_datetime(sd)

        end_date = None
        if ed := data.get("end_date"):
            end_date = self._parse_datetime(ed)

        duration = data.get("duration_days")
        if isinstance(duration, str):
            try:
                duration = int(duration)
            except ValueError:
                duration = None

        return Medication(
            name=data.get("name", ""),
            dosage=data.get("dosage", ""),
            route=data.get("route", ""),
            frequency=data.get("frequency", ""),
            specification=data.get("specification"),
            start_date=start_date,
            end_date=end_date,
            duration_days=duration,
            doctor=data.get("doctor"),
            indication=data.get("indication"),
        )

    def _parse_procedure(self, data: dict) -> Optional[Procedure]:
        """Parse a procedure from dictionary."""
        if not data:
            return None

        procedure_date = None
        if pd := data.get("procedure_date"):
            procedure_date = self._parse_datetime(pd)

        return Procedure(
            name=data.get("name", ""),
            code=data.get("code"),
            procedure_date=procedure_date,
            performer=data.get("performer"),
            result=data.get("result"),
        )

    def _parse_lab_result(self, data: dict) -> Optional[LabResult]:
        """Parse a lab result from dictionary."""
        if not data:
            return None

        test_date = None
        if td := data.get("test_date"):
            test_date = self._parse_datetime(td)

        is_abnormal = data.get("is_abnormal", False)
        if isinstance(is_abnormal, str):
            is_abnormal = is_abnormal.lower() in ("true", "yes", "1", "是")

        return LabResult(
            test_name=data.get("test_name", ""),
            value=data.get("value", ""),
            code=data.get("code"),
            unit=data.get("unit"),
            reference_range=data.get("reference_range"),
            is_abnormal=is_abnormal,
            test_date=test_date,
        )

    def _parse_physical_examination(self, data: dict) -> Optional[PhysicalExamination]:
        """Parse physical examination from dictionary."""
        if not data:
            return None

        temp = data.get("temperature")
        if isinstance(temp, str):
            try:
                temp = float(temp)
            except ValueError:
                temp = None

        pulse = data.get("pulse")
        if isinstance(pulse, str):
            try:
                pulse = int(pulse)
            except ValueError:
                pulse = None

        resp = data.get("respiration")
        if isinstance(resp, str):
            try:
                resp = int(resp)
            except ValueError:
                resp = None

        bp_sys = data.get("blood_pressure_systolic")
        if isinstance(bp_sys, str):
            try:
                bp_sys = int(bp_sys)
            except ValueError:
                bp_sys = None

        bp_dia = data.get("blood_pressure_diastolic")
        if isinstance(bp_dia, str):
            try:
                bp_dia = int(bp_dia)
            except ValueError:
                bp_dia = None

        return PhysicalExamination(
            temperature=temp,
            pulse=pulse,
            respiration=resp,
            blood_pressure_systolic=bp_sys,
            blood_pressure_diastolic=bp_dia,
            general=data.get("general"),
        )

    def _parse_progress_note(self, data: dict) -> Optional[ProgressNote]:
        """Parse a progress note from dictionary."""
        if not data:
            return None

        created_at = None
        if ca := data.get("created_at"):
            created_at = self._parse_datetime(ca)

        return ProgressNote(
            note_type=data.get("note_type", ""),
            content=data.get("content", ""),
            author=data.get("author"),
            created_at=created_at,
            department=data.get("department"),
        )