"""JSON format medical record parser."""

import json
from datetime import datetime
from typing import Any, Optional

from models.medical_record import (
    Diagnosis,
    DiagnosisType,
    LabResult,
    MedicalRecord,
    Medication,
    PhysicalExamination,
    Procedure,
    ProgressNote,
    Surgery,
    SurgeryType,
)
from .base_parser import BaseParser, ParseResult


class JSONParser(BaseParser):
    """Parser for JSON format medical records."""

    def __init__(self):
        """Initialize JSON parser."""
        super().__init__()

    def parse(self, content: str) -> ParseResult:
        """
        Parse JSON format medical record.

        Args:
            content: JSON string containing medical record data

        Returns:
            ParseResult with parsed MedicalRecord
        """
        import time
        start_time = time.time()

        result = ParseResult(raw_content=content)

        try:
            data = json.loads(content)
        except json.JSONDecodeError as e:
            result.add_error(f"JSON解析失败: {str(e)}")
            result.parse_time_seconds = time.time() - start_time
            return result

        if not isinstance(data, dict):
            result.add_error("JSON根元素必须是对象")
            result.parse_time_seconds = time.time() - start_time
            return result

        try:
            record = self._parse_record(data)
            record.raw_text = content
            result.medical_record = record
            result.success = True
        except Exception as e:
            result.add_error(f"病历数据转换失败: {str(e)}")

        result.parse_time_seconds = time.time() - start_time
        return result

    def _parse_record(self, data: dict) -> MedicalRecord:
        """Parse medical record from dictionary."""
        record = MedicalRecord()

        # 基本信息
        record.patient_id = data.get("patient_id")
        record.patient_name = data.get("patient_name")
        record.gender = data.get("gender")
        record.age = data.get("age")
        record.age_unit = data.get("age_unit", "岁")
        record.department = data.get("department")
        record.ward = data.get("ward")
        record.bed_number = data.get("bed_number")

        # 日期字段
        record.admission_date = self._parse_datetime(data.get("admission_date"))
        record.discharge_date = self._parse_datetime(data.get("discharge_date"))
        record.hospitalization_days = data.get("hospitalization_days")

        # 诊断
        record.diagnoses = self._parse_diagnoses(data.get("diagnoses", []))

        # 手术
        record.surgeries = self._parse_surgeries(data.get("surgeries", []))

        # 用药
        record.medications = self._parse_medications(data.get("medications", []))

        # 诊疗操作
        record.procedures = self._parse_procedures(data.get("procedures", []))

        # 检验结果
        record.lab_results = self._parse_lab_results(data.get("lab_results", []))

        # 体格检查
        record.physical_examination = self._parse_physical_examination(
            data.get("physical_examination")
        )

        # 病程记录
        record.progress_notes = self._parse_progress_notes(data.get("progress_notes", []))

        # 病史信息
        record.chief_complaint = data.get("chief_complaint")
        record.history_present_illness = data.get("history_present_illness")
        record.past_history = data.get("past_history")
        record.personal_history = data.get("personal_history")
        record.family_history = data.get("family_history")
        record.allergy_history = data.get("allergy_history")

        # 入院/出院记录
        record.admission_diagnosis = data.get("admission_diagnosis")
        record.discharge_diagnosis = data.get("discharge_diagnosis")
        record.admission_note = data.get("admission_note")
        record.discharge_note = data.get("discharge_note")

        return record

    def _parse_datetime(self, value: Any) -> Optional[datetime]:
        """Parse datetime from various formats."""
        if value is None:
            return None
        if isinstance(value, datetime):
            return value
        if isinstance(value, str):
            try:
                # 尝试多种日期格式
                formats = [
                    "%Y-%m-%d",
                    "%Y-%m-%d %H:%M:%S",
                    "%Y/%m/%d",
                    "%Y/%m/%d %H:%M:%S",
                    "%Y%m%d",
                ]
                for fmt in formats:
                    try:
                        return datetime.strptime(value, fmt)
                    except ValueError:
                        continue
                return None
            except Exception:
                return None
        return None

    def _parse_diagnoses(self, data: list) -> list[Diagnosis]:
        """Parse diagnosis list."""
        diagnoses = []
        for item in data:
            diag = Diagnosis(
                name=item.get("name", ""),
                code=item.get("code"),
                diagnosis_type=self._parse_diagnosis_type(item.get("type")),
                description=item.get("description"),
            )
            diagnoses.append(diag)
        return diagnoses

    def _parse_diagnosis_type(self, value: str) -> DiagnosisType:
        """Parse diagnosis type."""
        if value is None:
            return DiagnosisType.PRIMARY
        mapping = {
            "primary": DiagnosisType.PRIMARY,
            "secondary": DiagnosisType.SECONDARY,
            "admission": DiagnosisType.ADMISSION,
            "discharge": DiagnosisType.DISCHARGE,
            "complication": DiagnosisType.COMPLICATION,
        }
        return mapping.get(value.lower() if isinstance(value, str) else "", DiagnosisType.PRIMARY)

    def _parse_surgeries(self, data: list) -> list[Surgery]:
        """Parse surgery list."""
        surgeries = []
        for item in data:
            surgery = Surgery(
                name=item.get("name", ""),
                code=item.get("code"),
                surgery_type=self._parse_surgery_type(item.get("type")),
                surgery_date=self._parse_datetime(item.get("surgery_date")),
                surgeon=item.get("surgeon"),
                assistant=item.get("assistant"),
                anesthesia=item.get("anesthesia"),
                duration_minutes=item.get("duration_minutes"),
                level=item.get("level"),
            )
            surgeries.append(surgery)
        return surgeries

    def _parse_surgery_type(self, value: str) -> SurgeryType:
        """Parse surgery type."""
        if value is None:
            return SurgeryType.ELECTIVE
        mapping = {
            "emergency": SurgeryType.EMERGENCY,
            "elective": SurgeryType.ELECTIVE,
            "exploratory": SurgeryType.EXPLORATORY,
            "diagnostic": SurgeryType.DIAGNOSTIC,
            "therapeutic": SurgeryType.THERAPEUTIC,
        }
        return mapping.get(value.lower() if isinstance(value, str) else "", SurgeryType.ELECTIVE)

    def _parse_medications(self, data: list) -> list[Medication]:
        """Parse medication list."""
        medications = []
        for item in data:
            med = Medication(
                name=item.get("name", ""),
                specification=item.get("specification"),
                dosage=item.get("dosage", ""),
                route=item.get("route", ""),
                frequency=item.get("frequency", ""),
                start_date=self._parse_datetime(item.get("start_date")),
                end_date=self._parse_datetime(item.get("end_date")),
                duration_days=item.get("duration_days"),
                doctor=item.get("doctor"),
                indication=item.get("indication"),
            )
            medications.append(med)
        return medications

    def _parse_procedures(self, data: list) -> list[Procedure]:
        """Parse procedure list."""
        procedures = []
        for item in data:
            proc = Procedure(
                name=item.get("name", ""),
                code=item.get("code"),
                procedure_date=self._parse_datetime(item.get("procedure_date")),
                performer=item.get("performer"),
                result=item.get("result"),
            )
            procedures.append(proc)
        return procedures

    def _parse_lab_results(self, data: list) -> list[LabResult]:
        """Parse lab result list."""
        results = []
        for item in data:
            lab = LabResult(
                test_name=item.get("test_name", ""),
                code=item.get("code"),
                value=str(item.get("value", "")),
                unit=item.get("unit"),
                reference_range=item.get("reference_range"),
                is_abnormal=item.get("is_abnormal", False),
                test_date=self._parse_datetime(item.get("test_date")),
            )
            results.append(lab)
        return results

    def _parse_physical_examination(self, data: Optional[dict]) -> Optional[PhysicalExamination]:
        """Parse physical examination."""
        if data is None:
            return None
        return PhysicalExamination(
            temperature=data.get("temperature"),
            pulse=data.get("pulse"),
            respiration=data.get("respiration"),
            blood_pressure_systolic=data.get("blood_pressure_systolic"),
            blood_pressure_diastolic=data.get("blood_pressure_diastolic"),
            general=data.get("general"),
        )

    def _parse_progress_notes(self, data: list) -> list[ProgressNote]:
        """Parse progress note list."""
        notes = []
        for item in data:
            note = ProgressNote(
                note_type=item.get("note_type", ""),
                content=item.get("content", ""),
                author=item.get("author"),
                created_at=self._parse_datetime(item.get("created_at")),
                department=item.get("department"),
            )
            notes.append(note)
        return notes
