"""Tests for IO module: record importer, exporter, batch processor, and result merger."""

import json
import tempfile
from datetime import datetime
from pathlib import Path

import pytest

from models.medical_record import (
    MedicalRecord,
    Diagnosis,
    DiagnosisType,
    Surgery,
    SurgeryType,
    Medication,
    ProgressNote,
)
from models.challenge import ChallengeReport, ChallengePoint, ChallengeType, RiskLevel
from generators.defense_argument import DefenseNarrative, DefenseArgument, ArgumentType

from data_io.record_importer import RecordImporter, ImportResult
from data_io.record_exporter import RecordExporter, ExportResult
from data_io.batch_processor import BatchProcessor, BatchImportResult
from data_io.result_merger import ResultMerger, MergedReport


class TestRecordImporter:
    """Tests for RecordImporter class."""

    def test_import_dict_basic(self):
        """Test importing a medical record from dictionary."""
        data = {
            "patient_id": "TEST001",
            "patient_name": "测试患者",
            "gender": "男",
            "age": 50,
            "age_unit": "岁",
            "department": "心内科",
            "chief_complaint": "胸闷3天",
        }

        importer = RecordImporter()
        result = importer.import_dict(data)

        assert result.success is True
        assert result.medical_record is not None
        assert result.medical_record.patient_id == "TEST001"
        assert result.medical_record.patient_name == "测试患者"
        assert result.medical_record.gender == "男"
        assert result.medical_record.age == 50

    def test_import_dict_with_nested_data(self):
        """Test importing with nested structures."""
        data = {
            "patient_id": "TEST002",
            "patient_name": "测试患者2",
            "gender": "女",
            "age": 45,
            "department": "消化内科",
            "diagnoses": [
                {
                    "name": "急性胃炎",
                    "code": "K29.102",
                    "type": "primary",
                }
            ],
            "medications": [
                {
                    "name": "奥美拉唑",
                    "dosage": "20mg",
                    "route": "口服",
                    "frequency": "每日一次",
                }
            ],
        }

        importer = RecordImporter()
        result = importer.import_dict(data)

        assert result.success is True
        assert result.medical_record is not None
        assert len(result.medical_record.diagnoses) == 1
        assert result.medical_record.diagnoses[0].name == "急性胃炎"
        assert len(result.medical_record.medications) == 1
        assert result.medical_record.medications[0].name == "奥美拉唑"

    def test_import_dict_with_datetime(self):
        """Test importing with various datetime formats."""
        data = {
            "patient_id": "TEST003",
            "admission_date": "2024-03-15T09:30:00",
            "discharge_date": "2024-03-20",
        }

        importer = RecordImporter()
        result = importer.import_dict(data)

        assert result.success is True
        assert result.medical_record.admission_date is not None
        assert result.medical_record.admission_date.day == 15
        assert result.medical_record.discharge_date is not None

    def test_import_file(self, tmp_path):
        """Test importing from a JSON file."""
        data = {
            "patient_id": "TEST004",
            "patient_name": "文件测试患者",
            "gender": "男",
            "age": 60,
        }

        file_path = tmp_path / "test_record.json"
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f)

        importer = RecordImporter()
        result = importer.import_file(file_path)

        assert result.success is True
        assert result.medical_record.patient_id == "TEST004"

    def test_import_file_not_found(self):
        """Test importing non-existent file."""
        importer = RecordImporter()
        result = importer.import_file("/nonexistent/path.json")

        assert result.success is False
        assert "不存在" in result.error_message

    def test_import_file_invalid_json(self, tmp_path):
        """Test importing invalid JSON file."""
        file_path = tmp_path / "invalid.json"
        with open(file_path, "w", encoding="utf-8") as f:
            f.write("not valid json {")

        importer = RecordImporter()
        result = importer.import_file(file_path)

        assert result.success is False
        assert "JSON解析失败" in result.error_message

    def test_import_with_surgeries(self):
        """Test importing records with surgeries."""
        data = {
            "patient_id": "TEST005",
            "surgeries": [
                {
                    "name": "阑尾切除术",
                    "code": "47.09001",
                    "surgery_type": "emergency",
                    "surgery_date": "2024-03-15T12:00:00",
                    "surgeon": "李医生",
                    "anesthesia": "全麻",
                    "duration_minutes": 90,
                }
            ],
        }

        importer = RecordImporter()
        result = importer.import_dict(data)

        assert result.success is True
        assert len(result.medical_record.surgeries) == 1
        assert result.medical_record.surgeries[0].name == "阑尾切除术"
        assert result.medical_record.surgeries[0].surgery_type == SurgeryType.EMERGENCY


class TestRecordExporter:
    """Tests for RecordExporter class."""

    def test_export_medical_record(self, tmp_path):
        """Test exporting a medical record to JSON."""
        record = MedicalRecord(
            patient_id="EXPORT001",
            patient_name="导出测试",
            gender="女",
            age=55,
            department="呼吸内科",
        )

        exporter = RecordExporter(pretty_print=True)
        output_path = tmp_path / "exported_record.json"

        result = exporter.export_medical_record(record, output_path)

        assert result.success is True
        assert Path(output_path).exists()

        # Verify content
        with open(output_path, "r", encoding="utf-8") as f:
            loaded = json.load(f)
        assert loaded["patient_id"] == "EXPORT001"
        assert loaded["patient_name"] == "导出测试"

    def test_export_analysis_result(self, tmp_path):
        """Test exporting complete analysis result."""
        record = MedicalRecord(patient_id="EXPORT002")
        defense = DefenseNarrative(
            narrative_id="N001",
            summary="测试辩护摘要",
            overall_strength_score=0.75,
        )
        challenge = ChallengeReport(
            report_id="R001",
            total_challenges=2,
            critical_count=1,
            high_count=1,
            overall_risk_score=0.6,
        )

        output_path = tmp_path / "analysis_result.json"
        exporter = RecordExporter()

        result = exporter.export_analysis_result(
            record, defense, challenge, None, output_path
        )

        assert result.success is True
        assert Path(output_path).exists()

        with open(output_path, "r", encoding="utf-8") as f:
            loaded = json.load(f)

        assert loaded["medical_record"]["patient_id"] == "EXPORT002"
        assert loaded["self_defense"]["narrative_id"] == "N001"
        assert loaded["challenge_report"]["report_id"] == "R001"

    def test_export_batch_results(self, tmp_path):
        """Test exporting batch results."""
        results = [
            {"patient_id": "BATCH001", "summary": "结果1"},
            {"patient_id": "BATCH002", "summary": "结果2"},
        ]

        exporter = RecordExporter()
        output_path = tmp_path / "batch.json"

        result = exporter.export_batch_results(results, output_path)

        assert result.success is True
        with open(output_path, "r", encoding="utf-8") as f:
            loaded = json.load(f)
        assert loaded["total_records"] == 2

    def test_export_without_pretty_print(self, tmp_path):
        """Test exporting without pretty printing."""
        record = MedicalRecord(patient_id="NOPRETYY")
        exporter = RecordExporter(pretty_print=False)
        output_path = tmp_path / "compact.json"

        result = exporter.export_medical_record(record, output_path)

        assert result.success is True
        # Verify file is valid JSON but not pretty printed
        with open(output_path, "r", encoding="utf-8") as f:
            content = f.read()
        assert "\n" not in content or content.count("\n") < 3


class TestBatchProcessor:
    """Tests for BatchProcessor class."""

    def test_import_from_directory(self, tmp_path):
        """Test batch importing from directory."""
        # Create test files
        for i in range(3):
            data = {"patient_id": f"BATCH{i:03d}", "patient_name": f"患者{i}"}
            file_path = tmp_path / f"record_{i}.json"
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(data, f)

        processor = BatchProcessor()
        result = processor.import_from_directory(tmp_path)

        assert result.total_files == 3
        assert result.successful_imports == 3
        assert result.failed_imports == 0
        assert len(result.medical_records) == 3

    def test_import_from_directory_with_subdirs(self, tmp_path):
        """Test batch importing with recursive subdirectory search."""
        subdir = tmp_path / "subdir"
        subdir.mkdir()

        data1 = {"patient_id": "PARENT", "patient_name": "父"}
        data2 = {"patient_id": "SUBDIR", "patient_name": "子"}

        with open(tmp_path / "r1.json", "w", encoding="utf-8") as f:
            json.dump(data1, f)
        with open(subdir / "r2.json", "w", encoding="utf-8") as f:
            json.dump(data2, f)

        processor = BatchProcessor()
        result = processor.import_from_directory(tmp_path, recursive=True)

        assert result.successful_imports == 2

    def test_import_nonexistent_directory(self):
        """Test importing from non-existent directory."""
        processor = BatchProcessor()
        result = processor.import_from_directory("/nonexistent/directory")

        assert result.total_files == 0
        assert result.has_errors() is True

    def test_filter_records_by_department(self):
        """Test filtering records by department."""
        records = [
            MedicalRecord(patient_id="1", department="心内科"),
            MedicalRecord(patient_id="2", department="消化内科"),
            MedicalRecord(patient_id="3", department="心内科"),
        ]

        processor = BatchProcessor()
        filtered = processor.filter_records_by_department(records, "心内科")

        assert len(filtered) == 2
        assert all(r.department == "心内科" for r in filtered)

    def test_get_record_by_patient_id(self):
        """Test finding record by patient ID."""
        records = [
            MedicalRecord(patient_id="P001"),
            MedicalRecord(patient_id="P002"),
        ]

        processor = BatchProcessor()
        found = processor.get_record_by_patient_id(records, "P001")

        assert found is not None
        assert found.patient_id == "P001"

    def test_get_record_by_patient_id_not_found(self):
        """Test finding non-existent record."""
        records = [MedicalRecord(patient_id="P001")]
        processor = BatchProcessor()

        found = processor.get_record_by_patient_id(records, "P999")
        assert found is None


class TestResultMerger:
    """Tests for ResultMerger class."""

    def test_merge_single_record_result(self):
        """Test merging single record result."""
        record = MedicalRecord(
            patient_id="MERGE001",
            patient_name="合并测试",
            department="心内科",
        )
        defense = DefenseNarrative(
            narrative_id="N001",
            summary="辩护摘要",
            overall_strength_score=0.8,
        )
        challenge = ChallengeReport(
            report_id="R001",
            total_challenges=3,
            critical_count=1,
            high_count=1,
            medium_count=1,
            overall_risk_score=0.65,
        )

        merger = ResultMerger()
        result = merger.merge_single_record_result(record, defense, challenge)

        assert result.total_records == 1
        assert result.total_challenges == 3
        assert result.critical_count == 1
        assert result.average_risk_score == 0.65
        assert result.records_with_challenges == 1

    def test_merge_multiple_results(self):
        """Test merging multiple record results."""
        results = []

        for i in range(3):
            record = MedicalRecord(patient_id=f"MULTI{i}", department="内科")
            defense = DefenseNarrative(
                narrative_id=f"N{i}",
                overall_strength_score=0.5 + i * 0.1,
            )
            challenge = ChallengeReport(
                report_id=f"R{i}",
                total_challenges=i + 1,
                overall_risk_score=0.3 + i * 0.1,
            )
            results.append({
                "record": record,
                "defense_narrative": defense,
                "challenge_report": challenge,
            })

        merger = ResultMerger()
        merged = merger.merge_multiple_results(results)

        assert merged.total_records == 3
        assert merged.total_challenges == 6  # 1+2+3
        assert merged.average_risk_score > 0

    def test_merge_by_department(self):
        """Test merging results grouped by department."""
        results = [
            {
                "record": MedicalRecord(patient_id="D1", department="心内科"),
                "defense_narrative": DefenseNarrative(narrative_id="N1"),
                "challenge_report": ChallengeReport(report_id="R1", total_challenges=2),
            },
            {
                "record": MedicalRecord(patient_id="D2", department="消化内科"),
                "defense_narrative": DefenseNarrative(narrative_id="N2"),
                "challenge_report": ChallengeReport(report_id="R2", total_challenges=1),
            },
            {
                "record": MedicalRecord(patient_id="D3", department="心内科"),
                "defense_narrative": DefenseNarrative(narrative_id="N3"),
                "challenge_report": ChallengeReport(report_id="R3", total_challenges=3),
            },
        ]

        merger = ResultMerger()
        by_dept = merger.merge_by_department(results)

        assert "心内科" in by_dept
        assert "消化内科" in by_dept
        assert by_dept["心内科"].total_records == 2
        assert by_dept["消化内科"].total_records == 1

    def test_merge_by_risk_level(self):
        """Test grouping results by risk level."""
        results = [
            {
                "record": MedicalRecord(patient_id="RISK1"),
                "defense_narrative": DefenseNarrative(narrative_id="N1"),
                "challenge_report": ChallengeReport(
                    report_id="R1",
                    total_challenges=2,
                    critical_count=2,
                ),
            },
            {
                "record": MedicalRecord(patient_id="RISK2"),
                "defense_narrative": DefenseNarrative(narrative_id="N2"),
                "challenge_report": ChallengeReport(
                    report_id="R2",
                    total_challenges=1,
                    low_count=1,
                ),
            },
        ]

        merger = ResultMerger()
        by_risk = merger.merge_by_risk_level(results)

        assert len(by_risk["critical"]) == 1
        assert len(by_risk["low"]) == 1


class TestImportExportRoundTrip:
    """Test round-trip import and export."""

    def test_record_round_trip(self, tmp_path):
        """Test that a record can be exported and imported back."""
        original = MedicalRecord(
            patient_id="ROUND001",
            patient_name="往返测试",
            gender="男",
            age=65,
            department="神经内科",
        )
        original.diagnoses.append(
            Diagnosis(
                name="脑梗死",
                code="I63.902",
                diagnosis_type=DiagnosisType.PRIMARY,
            )
        )

        # Export
        exporter = RecordExporter()
        export_path = tmp_path / "roundtrip.json"
        exporter.export_medical_record(original, export_path)

        # Import
        importer = RecordImporter()
        result = importer.import_file(export_path)

        assert result.success is True
        imported = result.medical_record
        assert imported.patient_id == original.patient_id
        assert imported.patient_name == original.patient_name
        assert len(imported.diagnoses) == 1
        assert imported.diagnoses[0].name == "脑梗死"