"""Medical record and analysis result exporter for JSON format."""

import json
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Optional, Union, Any

from models.medical_record import MedicalRecord
from generators.defense_argument import DefenseNarrative
from models.challenge import ChallengeReport
from dialogue.multi_round_manager import MultiRoundDialogueResult


@dataclass
class ExportResult:
    """Result of an export operation."""
    success: bool
    output_path: Optional[str] = None
    error_message: Optional[str] = None
    export_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])


class RecordExporter:
    """Exporter for medical records and analysis results to JSON."""

    def __init__(self, pretty_print: bool = True):
        """Initialize record exporter.

        Args:
            pretty_print: If True, format JSON with indentation.
        """
        self.pretty_print = pretty_print

    def export_medical_record(
        self,
        record: MedicalRecord,
        output_path: Union[str, Path],
    ) -> ExportResult:
        """Export a medical record to JSON file.

        Args:
            record: MedicalRecord to export.
            output_path: Path to output JSON file.

        Returns:
            ExportResult with success status and path.
        """
        try:
            path = Path(output_path)
            data = self._medical_record_to_dict(record)

            with open(path, "w", encoding="utf-8") as f:
                if self.pretty_print:
                    json.dump(data, f, ensure_ascii=False, indent=2)
                else:
                    json.dump(data, f, ensure_ascii=False)

            return ExportResult(
                success=True,
                output_path=str(path),
            )

        except Exception as e:
            return ExportResult(
                success=False,
                error_message=f"导出失败: {str(e)}",
            )

    def export_analysis_result(
        self,
        record: MedicalRecord,
        defense_narrative: DefenseNarrative,
        challenge_report: ChallengeReport,
        dialogue_result: Optional[MultiRoundDialogueResult],
        output_path: Union[str, Path],
    ) -> ExportResult:
        """Export complete analysis result to JSON file.

        Args:
            record: Original medical record.
            defense_narrative: Self-defense narrative.
            challenge_report: Challenge report.
            dialogue_result: Optional dialogue result.
            output_path: Path to output JSON file.

        Returns:
            ExportResult with success status and path.
        """
        try:
            path = Path(output_path)

            data = {
                "export_id": str(uuid.uuid4())[:8],
                "exported_at": datetime.now().isoformat(),
                "medical_record": self._medical_record_to_dict(record),
                "self_defense": self._defense_narrative_to_dict(defense_narrative),
                "challenge_report": self._challenge_report_to_dict(challenge_report),
            }

            if dialogue_result:
                data["dialogue_result"] = self._dialogue_result_to_dict(dialogue_result)

            with open(path, "w", encoding="utf-8") as f:
                if self.pretty_print:
                    json.dump(data, f, ensure_ascii=False, indent=2)
                else:
                    json.dump(data, f, ensure_ascii=False)

            return ExportResult(
                success=True,
                output_path=str(path),
            )

        except Exception as e:
            return ExportResult(
                success=False,
                error_message=f"导出失败: {str(e)}",
            )

    def export_batch_results(
        self,
        results: list[dict],
        output_path: Union[str, Path],
    ) -> ExportResult:
        """Export batch analysis results to JSON file.

        Args:
            results: List of analysis result dictionaries.
            output_path: Path to output JSON file.

        Returns:
            ExportResult with success status and path.
        """
        try:
            path = Path(output_path)

            data = {
                "export_id": str(uuid.uuid4())[:8],
                "exported_at": datetime.now().isoformat(),
                "total_records": len(results),
                "results": results,
            }

            with open(path, "w", encoding="utf-8") as f:
                if self.pretty_print:
                    json.dump(data, f, ensure_ascii=False, indent=2)
                else:
                    json.dump(data, f, ensure_ascii=False)

            return ExportResult(
                success=True,
                output_path=str(path),
            )

        except Exception as e:
            return ExportResult(
                success=False,
                error_message=f"导出失败: {str(e)}",
            )

    def _medical_record_to_dict(self, record: MedicalRecord) -> dict:
        """Convert MedicalRecord to dictionary."""
        def format_datetime(dt):
            return dt.isoformat() if dt and isinstance(dt, datetime) else dt

        return {
            "patient_id": record.patient_id,
            "patient_name": record.patient_name,
            "gender": record.gender,
            "age": record.age,
            "age_unit": record.age_unit,
            "admission_date": format_datetime(record.admission_date),
            "discharge_date": format_datetime(record.discharge_date),
            "hospitalization_days": record.hospitalization_days,
            "department": record.department,
            "ward": record.ward,
            "bed_number": record.bed_number,
            "admission_diagnosis": record.admission_diagnosis,
            "discharge_diagnosis": record.discharge_diagnosis,
            "diagnoses": [
                {
                    "name": d.name,
                    "code": d.code,
                    "type": d.diagnosis_type.value,
                    "description": d.description,
                    "onset_date": format_datetime(d.onset_date),
                    "department": d.department,
                }
                for d in record.diagnoses
            ],
            "surgeries": [
                {
                    "name": s.name,
                    "code": s.code,
                    "surgery_type": s.surgery_type.value,
                    "surgery_date": format_datetime(s.surgery_date),
                    "surgeon": s.surgeon,
                    "assistant": s.assistant,
                    "anesthesia": s.anesthesia,
                    "duration_minutes": s.duration_minutes,
                    "level": s.level,
                }
                for s in record.surgeries
            ],
            "medications": [
                {
                    "name": m.name,
                    "dosage": m.dosage,
                    "route": m.route,
                    "frequency": m.frequency,
                    "specification": m.specification,
                    "start_date": format_datetime(m.start_date),
                    "end_date": format_datetime(m.end_date),
                    "duration_days": m.duration_days,
                    "doctor": m.doctor,
                    "indication": m.indication,
                }
                for m in record.medications
            ],
            "procedures": [
                {
                    "name": p.name,
                    "code": p.code,
                    "procedure_date": format_datetime(p.procedure_date),
                    "performer": p.performer,
                    "result": p.result,
                }
                for p in record.procedures
            ],
            "lab_results": [
                {
                    "test_name": lr.test_name,
                    "value": lr.value,
                    "code": lr.code,
                    "unit": lr.unit,
                    "reference_range": lr.reference_range,
                    "is_abnormal": lr.is_abnormal,
                    "test_date": format_datetime(lr.test_date),
                }
                for lr in record.lab_results
            ],
            "physical_examination": {
                "temperature": record.physical_examination.temperature if record.physical_examination else None,
                "pulse": record.physical_examination.pulse if record.physical_examination else None,
                "respiration": record.physical_examination.respiration if record.physical_examination else None,
                "blood_pressure_systolic": record.physical_examination.blood_pressure_systolic if record.physical_examination else None,
                "blood_pressure_diastolic": record.physical_examination.blood_pressure_diastolic if record.physical_examination else None,
                "general": record.physical_examination.general if record.physical_examination else None,
            } if record.physical_examination else None,
            "progress_notes": [
                {
                    "note_type": pn.note_type,
                    "content": pn.content,
                    "author": pn.author,
                    "created_at": format_datetime(pn.created_at),
                    "department": pn.department,
                }
                for pn in record.progress_notes
            ],
            "chief_complaint": record.chief_complaint,
            "history_present_illness": record.history_present_illness,
            "past_history": record.past_history,
            "personal_history": record.personal_history,
            "family_history": record.family_history,
            "allergy_history": record.allergy_history,
            "admission_note": record.admission_note,
            "discharge_note": record.discharge_note,
            "raw_text": record.raw_text,
            "record_date": format_datetime(record.record_date),
            "created_at": format_datetime(record.created_at),
        }

    def _defense_narrative_to_dict(self, narrative: DefenseNarrative) -> dict:
        """Convert DefenseNarrative to dictionary."""
        return {
            "narrative_id": narrative.narrative_id,
            "created_at": narrative.created_at.isoformat() if narrative.created_at else None,
            "summary": narrative.summary,
            "arguments": [
                {
                    "argument_id": arg.argument_id,
                    "rule_id": arg.rule_id,
                    "argument_type": arg.argument_type.value,
                    "content": arg.content,
                    "strength_score": arg.strength_score,
                    "confidence_level": arg.confidence_level,
                    "legal_basis": [
                        {
                            "law_name": lb.law_name,
                            "article": lb.article,
                            "description": lb.description,
                        }
                        for lb in arg.legal_basis
                    ],
                    "evidences": [
                        {
                            "evidence_type": e.evidence_type,
                            "description": e.description,
                            "source": e.source,
                        }
                        for e in arg.evidences
                    ],
                    "addressed_challenge": arg.addressed_challenge,
                    "special_circumstances": arg.special_circumstances,
                    "improvement_plan": arg.improvement_plan,
                }
                for arg in narrative.arguments
            ],
            "overall_strength_score": narrative.overall_strength_score,
            "compliance_coverage": narrative.compliance_coverage,
            "identified_risks": narrative.identified_risks,
            "unaddressed_gaps": narrative.unaddressed_gaps,
            "medical_record_id": narrative.medical_record_id,
            "total_rules_reviewed": narrative.total_rules_reviewed,
            "total_arguments_generated": narrative.total_arguments_generated,
        }

    def _challenge_report_to_dict(self, report: ChallengeReport) -> dict:
        """Convert ChallengeReport to dictionary."""
        return {
            "report_id": report.report_id,
            "created_at": report.created_at.isoformat() if report.created_at else None,
            "total_challenges": report.total_challenges,
            "risk_breakdown": {
                "critical": report.critical_count,
                "high": report.high_count,
                "medium": report.medium_count,
                "low": report.low_count,
            },
            "challenges": [
                {
                    "challenge_id": c.challenge_id,
                    "challenge_type": c.challenge_type.value,
                    "title": c.title,
                    "content": c.content,
                    "risk_level": c.risk_level.value,
                    "severity_score": c.severity_score,
                    "legal_references": [
                        {
                            "law_name": lr.law_name,
                            "article": lr.article,
                            "description": lr.description,
                        }
                        for lr in c.legal_references
                    ],
                    "related_rules": c.related_rules,
                    "relevant_record_section": c.relevant_record_section,
                    "evidence_requirements": c.evidence_requirements,
                    "response_guidance": c.response_guidance,
                    "status": c.status.value,
                    "addressed_in_round": c.addressed_in_round,
                    "created_at": c.created_at.isoformat() if c.created_at else None,
                }
                for c in report.challenges
            ],
            "overall_risk_score": report.overall_risk_score,
            "compliance_gaps": report.compliance_gaps,
            "medical_record_id": report.medical_record_id,
            "based_on_rules": report.based_on_rules,
        }

    def _dialogue_result_to_dict(self, result: MultiRoundDialogueResult) -> dict:
        """Convert MultiRoundDialogueResult to dictionary."""
        return result.to_dict()