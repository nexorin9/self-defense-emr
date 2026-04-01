"""Standardized Electronic Medical Record (EMR) field extractor."""

import re
import time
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


class EMRExtractor(BaseParser):
    """
    Extractor for standardized Electronic Medical Record formats.

    Handles common EMR systems' export formats including:
    - HIS (Hospital Information System) exports
    - LIS (Laboratory Information System) integration
    - PACS (Picture Archiving and Communication System) reports
    - Standardized Chinese hospital EMR formats
    """

    # EMR field mappings (system-specific to standard)
    FIELD_MAPPINGS = {
        # Basic patient info
        "PATIENT_ID": "patient_id",
        "NAME": "patient_name",
        "PATIENT_NAME": "patient_name",
        "SEX": "gender",
        "GENDER": "gender",
        "AGE": "age",
        "BIRTH_DATE": "birth_date",
        "DEPT": "department",
        "DEPARTMENT": "department",
        "WARD": "ward",
        "BED": "bed_number",
        "BED_NO": "bed_number",
        # Admission info
        "IN_DATE": "admission_date",
        "IN_TIME": "admission_date",
        "ADMISSION_TIME": "admission_date",
        "OUT_DATE": "discharge_date",
        "OUT_TIME": "discharge_date",
        "DISCHARGE_TIME": "discharge_date",
        "DAYS": "hospitalization_days",
        # Clinical info
        "CHIEF_COMPLAINT": "chief_complaint",
        "PRESENT_ILLNESS": "history_present_illness",
        "PAST_HISTORY": "past_history",
        "PERSONAL_HISTORY": "personal_history",
        "FAMILY_HISTORY": "family_history",
        "ALLERGY": "allergy_history",
        # Diagnosis
        "DIAGNOSIS": "diagnoses",
        "DIAG": "diagnoses",
        "ADMISSION_DIAG": "admission_diagnosis",
        "DISCHARGE_DIAG": "discharge_diagnosis",
        # Surgery
        "OPERATION": "surgeries",
        "SURGERY": "surgeries",
        "PROC": "procedures",
        # Medication
        "ORDER": "medications",
        "PRESCRIPTION": "medications",
        "DRUG": "medications",
        "MEDICATION": "medications",
        # Lab
        "LAB": "lab_results",
        "LAB_RESULT": "lab_results",
        "TEST": "lab_results",
        # Physical exam
        "VITALS": "physical_examination",
        "PHYSICAL_EXAM": "physical_examination",
        # Progress notes
        "NOTE": "progress_notes",
        "PROGRESS_NOTE": "progress_notes",
        "RECORD": "progress_notes",
    }

    def __init__(self):
        """Initialize EMR extractor."""
        super().__init__()
        self.name = "EMRExtractor"

    def parse(self, content: str) -> ParseResult:
        """
        Parse standardized EMR content.

        Args:
            content: EMR content in various formats (JSON, XML, CSV-like)

        Returns:
            ParseResult with parsed MedicalRecord
        """
        start_time = time.time()
        result = ParseResult(raw_content=content)

        if not self.validate_content(content):
            result.add_error("内容为空或无效")
            result.parse_time_seconds = time.time() - start_time
            return result

        # Detect format and parse accordingly
        content = content.strip()

        if content.startswith("{") or content.startswith("["):
            # JSON format
            result = self._parse_json(content, start_time)
        elif content.startswith("<"):
            # XML format
            result = self._parse_xml(content, start_time)
        else:
            # Key-value or CSV-like format
            result = self._parse_key_value(content, start_time)

        result.parse_time_seconds = time.time() - start_time
        return result

    def validate_content(self, content: str) -> bool:
        """Check if content appears to be EMR data."""
        if not content or not content.strip():
            return False

        # Check for EMR field patterns
        emr_indicators = [
            "PATIENT_ID", "patient_id", "姓名", "住院号",
            "入院日期", "入院时间", "ADMISSION",
            "DIAGNOSIS", "diagnosis", "诊断",
        ]
        return any(indicator in content for indicator in emr_indicators)

    def _parse_json(self, content: str, start_time: float) -> ParseResult:
        """Parse JSON format EMR."""
        import json

        result = ParseResult(raw_content=content)

        try:
            data = json.loads(content)
        except json.JSONDecodeError as e:
            result.add_error(f"JSON解析失败: {str(e)}")
            return result

        # Handle both dict and list formats
        if isinstance(data, list):
            # List of records - process first record
            if data:
                data = data[0]
            else:
                result.add_error("空数据列表")
                return result

        record = MedicalRecord()
        record.raw_text = content

        # Map standard fields
        self._map_standard_fields(record, data)

        # Map nested structures
        self._map_diagnoses(record, data.get("diagnoses", data.get("DIAGNOSIS", [])))
        self._map_surgeries(record, data.get("surgeries", data.get("OPERATIONS", [])))
        self._map_medications(record, data.get("medications", data.get("ORDERS", [])))
        self._map_lab_results(record, data.get("lab_results", data.get("LAB_RESULTS", [])))
        self._map_procedures(record, data.get("procedures", data.get("PROCEDURES", [])))
        self._map_progress_notes(record, data.get("progress_notes", data.get("NOTES", [])))
        self._map_physical_examination(record, data.get("physical_examination", data.get("VITALS", {})))

        result.medical_record = record
        result.success = True
        return result

    def _parse_xml(self, content: str, start_time: float) -> ParseResult:
        """Parse XML format EMR."""
        result = ParseResult(raw_content=content)

        try:
            import xml.etree.ElementTree as ET
            root = ET.fromstring(content)
        except Exception as e:
            result.add_error(f"XML解析失败: {str(e)}")
            return result

        record = MedicalRecord()
        record.raw_text = content

        # Parse XML elements
        for elem in root.iter():
            tag_name = elem.tag.upper()
            field_name = self.FIELD_MAPPINGS.get(tag_name)

            if field_name and elem.text:
                value = elem.text.strip()
                self._set_field_value(record, field_name, value)

        result.medical_record = record
        result.success = True
        return result

    def _parse_key_value(self, content: str, start_time: float) -> ParseResult:
        """Parse key-value or CSV-like format."""
        result = ParseResult(raw_content=content)

        record = MedicalRecord()
        record.raw_text = content

        # Split by newlines
        lines = content.split("\n")

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # Try different separators
            for sep in ["：", ":", "=", "\t"]:
                if sep in line:
                    parts = line.split(sep, 1)
                    if len(parts) == 2:
                        key = parts[0].strip().upper()
                        value = parts[1].strip()

                        field_name = self.FIELD_MAPPINGS.get(key)
                        if field_name:
                            self._set_field_value(record, field_name, value)
                    break

        result.medical_record = record
        result.success = True
        return result

    def _map_standard_fields(self, record: MedicalRecord, data: dict):
        """Map standard fields to medical record."""
        # Extended mapping including uppercase versions
        mapping = {
            "patient_id": "patient_id",
            "patient_name": "patient_name",
            "name": "patient_name",
            "gender": "gender",
            "sex": "gender",
            "age": "age",
            "department": "department",
            "dept": "department",
            "ward": "ward",
            "bed_number": "bed_number",
            "bed": "bed_number",
            "admission_date": "admission_date",
            "admission_date": "admission_date",
            "discharge_date": "discharge_date",
            "hospitalization_days": "hospitalization_days",
            "days": "hospitalization_days",
            "chief_complaint": "chief_complaint",
            "history_present_illness": "history_present_illness",
            "past_history": "past_history",
            "personal_history": "personal_history",
            "family_history": "family_history",
            "allergy_history": "allergy_history",
            "admission_diagnosis": "admission_diagnosis",
            "discharge_diagnosis": "discharge_diagnosis",
        }

        for src_key, field_name in mapping.items():
            # Check exact key first, then uppercase version
            value = data.get(src_key)
            if value is None:
                value = data.get(src_key.upper())
            if value is None:
                value = data.get(src_key.lower())
            if value is not None:
                self._set_field_value(record, field_name, value)

    def _map_diagnoses(self, record: MedicalRecord, data: Any):
        """Map diagnosis data."""
        if not data:
            return

        diagnoses = []
        items = data if isinstance(data, list) else [data]

        for item in items:
            if isinstance(item, dict):
                diag = Diagnosis(
                    name=item.get("name", item.get("diagnosis", "")),
                    code=item.get("code", item.get("icd")),
                    diagnosis_type=self._parse_diagnosis_type(
                        item.get("type", item.get("diagnosis_type"))
                    ),
                )
            else:
                diag = Diagnosis(name=str(item))

            diagnoses.append(diag)

        record.diagnoses = diagnoses

    def _map_surgeries(self, record: MedicalRecord, data: Any):
        """Map surgery data."""
        if not data:
            return

        surgeries = []
        items = data if isinstance(data, list) else [data]

        for item in items:
            if isinstance(item, dict):
                surgery = Surgery(
                    name=item.get("name", item.get("surgery", "")),
                    code=item.get("code"),
                    surgery_date=self._parse_datetime(item.get("date")),
                    surgeon=item.get("surgeon"),
                    anesthesia=item.get("anesthesia"),
                    duration_minutes=item.get("duration"),
                )
            else:
                surgery = Surgery(name=str(item))

            surgeries.append(surgery)

        record.surgeries = surgeries

    def _map_medications(self, record: MedicalRecord, data: Any):
        """Map medication data."""
        if not data:
            return

        medications = []
        items = data if isinstance(data, list) else [data]

        for item in items:
            if isinstance(item, dict):
                med = Medication(
                    name=item.get("name", item.get("drug", "")),
                    specification=item.get("specification"),
                    dosage=item.get("dosage", item.get("dose", "")),
                    route=item.get("route", item.get("way")),
                    frequency=item.get("frequency", item.get("freq")),
                    start_date=self._parse_datetime(item.get("start_date")),
                    end_date=self._parse_datetime(item.get("end_date")),
                    duration_days=item.get("duration_days"),
                    doctor=item.get("doctor"),
                    indication=item.get("indication"),
                )
            else:
                med = Medication(name=str(item))

            medications.append(med)

        record.medications = medications

    def _map_lab_results(self, record: MedicalRecord, data: Any):
        """Map lab result data."""
        if not data:
            return

        lab_results = []
        items = data if isinstance(data, list) else [data]

        for item in items:
            if isinstance(item, dict):
                lab = LabResult(
                    test_name=item.get("test_name", item.get("item", "")),
                    code=item.get("code"),
                    value=str(item.get("value", item.get("result", ""))),
                    unit=item.get("unit"),
                    reference_range=item.get("reference_range"),
                    is_abnormal=item.get("is_abnormal", False),
                )
            else:
                lab = LabResult(test_name=str(item))

            lab_results.append(lab)

        record.lab_results = lab_results

    def _map_procedures(self, record: MedicalRecord, data: Any):
        """Map procedure data."""
        if not data:
            return

        procedures = []
        items = data if isinstance(data, list) else [data]

        for item in items:
            if isinstance(item, dict):
                proc = Procedure(
                    name=item.get("name", item.get("procedure", "")),
                    code=item.get("code"),
                    procedure_date=self._parse_datetime(item.get("date")),
                    performer=item.get("performer"),
                    result=item.get("result"),
                )
            else:
                proc = Procedure(name=str(item))

            procedures.append(proc)

        record.procedures = procedures

    def _map_progress_notes(self, record: MedicalRecord, data: Any):
        """Map progress note data."""
        if not data:
            return

        notes = []
        items = data if isinstance(data, list) else [data]

        for item in items:
            if isinstance(item, dict):
                note = ProgressNote(
                    note_type=item.get("note_type", item.get("type", "")),
                    content=item.get("content", item.get("text", "")),
                    author=item.get("author"),
                    created_at=self._parse_datetime(item.get("created_at")),
                )
            else:
                note = ProgressNote(note_type="病程记录", content=str(item))

            notes.append(note)

        record.progress_notes = notes

    def _map_physical_examination(self, record: MedicalRecord, data: Any):
        """Map physical examination data."""
        if not data:
            return

        if isinstance(data, dict):
            record.physical_examination = PhysicalExamination(
                temperature=data.get("temperature"),
                pulse=data.get("pulse"),
                respiration=data.get("respiration"),
                blood_pressure_systolic=data.get("blood_pressure_systolic"),
                blood_pressure_diastolic=data.get("blood_pressure_diastolic"),
                general=data.get("general"),
            )

    def _set_field_value(self, record: MedicalRecord, field_name: str, value: Any):
        """Set field value on medical record."""
        if not hasattr(record, field_name):
            return

        # Parse datetime fields
        if "date" in field_name and isinstance(value, str):
            parsed = self._parse_datetime(value)
            if parsed:
                setattr(record, field_name, parsed)
                return

        # Parse age as int
        if field_name == "age" and value:
            try:
                value = int(value)
            except (ValueError, TypeError):
                return

        # Parse gender
        if field_name == "gender" and value:
            if value in ["男", "M", "Male", "male"]:
                value = "男"
            elif value in ["女", "F", "Female", "female"]:
                value = "女"

        setattr(record, field_name, value)

    def _parse_datetime(self, value: Any) -> Optional[datetime]:
        """Parse datetime from string."""
        if value is None:
            return None
        if isinstance(value, datetime):
            return value

        if not isinstance(value, str):
            return None

        # Standardize separators
        value = value.replace("年", "-").replace("月", "-").replace("日", "").replace("/", "-")

        formats = [
            "%Y-%m-%d",
            "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%d %H:%M",
            "%Y%m%d",
            "%Y%m%d%H%M%S",
        ]

        for fmt in formats:
            try:
                return datetime.strptime(value, fmt)
            except ValueError:
                continue

        return None

    def _parse_diagnosis_type(self, value: Any) -> DiagnosisType:
        """Parse diagnosis type."""
        if value is None:
            return DiagnosisType.PRIMARY

        value_str = str(value).lower()
        mapping = {
            "primary": DiagnosisType.PRIMARY,
            "main": DiagnosisType.PRIMARY,
            "1": DiagnosisType.PRIMARY,
            "secondary": DiagnosisType.SECONDARY,
            "2": DiagnosisType.SECONDARY,
            "admission": DiagnosisType.ADMISSION,
            "discharge": DiagnosisType.DISCHARGE,
            "complication": DiagnosisType.COMPLICATION,
        }

        return mapping.get(value_str, DiagnosisType.PRIMARY)
