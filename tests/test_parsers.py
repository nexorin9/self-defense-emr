"""Tests for medical record parsers."""

import json
import pytest
from datetime import datetime

from models.medical_record import MedicalRecord, Diagnosis, DiagnosisType, Surgery, SurgeryType, Medication
from parsers.base_parser import BaseParser, ParseResult
from parsers.json_parser import JSONParser
from parsers.text_parser import TextParser, LLMAssistedTextParser
from parsers.emr_extractor import EMRExtractor


class TestBaseParser:
    """Test base parser functionality."""

    def test_parse_result_creation(self):
        """Test ParseResult creation."""
        result = ParseResult()
        assert result.success is False
        assert result.medical_record is None
        assert len(result.warnings) == 0
        assert len(result.errors) == 0

    def test_parse_result_add_warning(self):
        """Test adding warnings."""
        result = ParseResult()
        result.add_warning("Test warning")
        assert "Test warning" in result.warnings

    def test_parse_result_add_error(self):
        """Test adding errors."""
        result = ParseResult()
        result.add_error("Test error")
        assert "Test error" in result.errors

    def test_parse_result_is_valid(self):
        """Test validity check."""
        result = ParseResult()
        assert result.is_valid() is False

        result.medical_record = MedicalRecord()
        assert result.is_valid() is False

        result.success = True
        assert result.is_valid() is True


class TestJSONParser:
    """Test JSON format medical record parser."""

    @pytest.fixture
    def json_parser(self):
        """Create JSON parser instance."""
        return JSONParser()

    @pytest.fixture
    def valid_json_content(self):
        """Create valid JSON content."""
        return json.dumps({
            "patient_id": "H123456",
            "patient_name": "张三",
            "gender": "男",
            "age": 65,
            "age_unit": "岁",
            "department": "心内科",
            "admission_date": "2024-01-15",
            "discharge_date": "2024-01-22",
            "hospitalization_days": 7,
            "chief_complaint": "胸闷、心悸3天",
            "diagnoses": [
                {
                    "name": "冠心病",
                    "code": "I25.103",
                    "type": "primary",
                    "description": "冠状动脉粥样硬化性心脏病"
                }
            ],
            "surgeries": [
                {
                    "name": "冠状动脉造影术",
                    "code": "88.5501",
                    "surgery_date": "2024-01-16",
                    "surgeon": "李医生"
                }
            ],
            "medications": [
                {
                    "name": "阿司匹林肠溶片",
                    "dosage": "100mg",
                    "route": "口服",
                    "frequency": "1次/天"
                }
            ]
        }, ensure_ascii=False)

    def test_parse_valid_json(self, json_parser, valid_json_content):
        """Test parsing valid JSON content."""
        result = json_parser.parse(valid_json_content)

        assert result.success is True
        assert result.medical_record is not None
        assert result.medical_record.patient_id == "H123456"
        assert result.medical_record.patient_name == "张三"
        assert result.medical_record.gender == "男"
        assert result.medical_record.age == 65
        assert len(result.medical_record.diagnoses) == 1
        assert result.medical_record.diagnoses[0].name == "冠心病"

    def test_parse_invalid_json(self, json_parser):
        """Test parsing invalid JSON content."""
        result = json_parser.parse("{ invalid json }")
        assert result.success is False
        assert len(result.errors) > 0

    def test_parse_empty_content(self, json_parser):
        """Test parsing empty content."""
        result = json_parser.parse("")
        assert result.success is False

    def test_parse_json_diagnoses(self, json_parser):
        """Test parsing diagnosis list."""
        json_content = json.dumps({
            "diagnoses": [
                {"name": "主要诊断", "type": "primary"},
                {"name": "次要诊断", "type": "secondary"},
                {"name": "入院诊断", "type": "admission"},
            ]
        })

        result = json_parser.parse(json_content)
        assert len(result.medical_record.diagnoses) == 3
        assert result.medical_record.diagnoses[0].diagnosis_type == DiagnosisType.PRIMARY
        assert result.medical_record.diagnoses[1].diagnosis_type == DiagnosisType.SECONDARY

    def test_parse_json_surgeries(self, json_parser):
        """Test parsing surgery list."""
        json_content = json.dumps({
            "surgeries": [
                {"name": "手术1", "type": "emergency", "duration_minutes": 120},
                {"name": "手术2", "type": "elective"},
            ]
        })

        result = json_parser.parse(json_content)
        assert len(result.medical_record.surgeries) == 2
        assert result.medical_record.surgeries[0].surgery_type == SurgeryType.EMERGENCY
        assert result.medical_record.surgeries[0].duration_minutes == 120

    def test_parse_json_medications(self, json_parser):
        """Test parsing medication list."""
        json_content = json.dumps({
            "medications": [
                {"name": "药物A", "dosage": "100mg", "route": "口服", "frequency": "1次/天"},
                {"name": "药物B", "dosage": "50mg", "route": "静注", "frequency": "2次/天"},
            ]
        })

        result = json_parser.parse(json_content)
        assert len(result.medical_record.medications) == 2
        assert result.medical_record.medications[0].route == "口服"
        assert result.medical_record.medications[1].route == "静注"


class TestTextParser:
    """Test plain text medical record parser."""

    @pytest.fixture
    def text_parser(self):
        """Create text parser instance."""
        return TextParser()

    @pytest.fixture
    def valid_text_content(self):
        """Create valid text content."""
        return """
        姓名：张三
        住院号：H123456
        性别：男
        年龄：65岁
        科别：心内科
        病区：心内科一病区
        床位：01
        入院日期：2024-01-15
        出院日期：2024-01-22
        住院天数：7天

        主诉：胸闷、心悸3天
        现病史：患者3天前无明显诱因出现胸闷、心悸，
               伴有气短，无胸痛，无恶心呕吐。
        既往史：高血压病史10年，糖尿病史5年
        个人史：吸烟20年，每日约20支
        家族史：父亲有冠心病史
        过敏史：无食物及药物过敏史

        入院诊断：冠心病
        出院诊断：冠心病
        """

    def test_parse_valid_text(self, text_parser, valid_text_content):
        """Test parsing valid text content."""
        result = text_parser.parse(valid_text_content)

        assert result.success is True
        assert result.medical_record is not None
        assert result.medical_record.patient_name == "张三"
        assert result.medical_record.patient_id == "H123456"
        assert result.medical_record.gender == "男"
        assert result.medical_record.age == 65
        assert result.medical_record.department == "心内科"

    def test_parse_empty_content(self, text_parser):
        """Test parsing empty content."""
        result = text_parser.parse("")
        assert result.success is False

    def test_validate_content(self, text_parser):
        """Test content validation."""
        valid = "姓名：张三，性别：男，年龄：65岁，入院诊断：冠心病"
        invalid = "This is not a medical record"

        assert text_parser.validate_content(valid) is True
        assert text_parser.validate_content(invalid) is False

    def test_extract_patient_name(self, text_parser):
        """Test patient name extraction."""
        content = "姓名：张三"
        name = text_parser._extract_field(content, "patient_name")
        assert name == "张三"

    def test_extract_gender(self, text_parser):
        """Test gender extraction."""
        content = "性别：男"
        gender = text_parser._extract_field(content, "gender")
        assert gender == "男"

    def test_extract_age(self, text_parser):
        """Test age extraction."""
        content = "年龄：65岁"
        age = text_parser._extract_field(content, "age")
        assert age == "65岁"

    def test_parse_date(self, text_parser):
        """Test date parsing."""
        date_str = "2024-01-15"
        parsed = text_parser._parse_date(date_str)
        assert parsed == datetime(2024, 1, 15)

        date_str2 = "2024年1月15日"
        parsed2 = text_parser._parse_date(date_str2)
        assert parsed2 == datetime(2024, 1, 15)


class TestEMRExtractor:
    """Test standardized EMR field extractor."""

    @pytest.fixture
    def emr_extractor(self):
        """Create EMR extractor instance."""
        return EMRExtractor()

    @pytest.fixture
    def valid_emr_json(self):
        """Create valid EMR JSON content."""
        return json.dumps({
            "PATIENT_ID": "H123456",
            "NAME": "李四",
            "SEX": "女",
            "AGE": 58,
            "DEPT": "呼吸内科",
            "IN_DATE": "2024-02-01",
            "OUT_DATE": "2024-02-10",
            "DAYS": 9,
            "DIAGNOSIS": [
                {"name": "肺炎", "type": "primary"},
                {"name": "高血压", "type": "secondary"},
            ],
            "SURGERY": [
                {"name": "支气管镜检查", "date": "2024-02-03"},
            ],
            "ORDER": [
                {"name": "头孢曲松", "dosage": "2g", "route": "静滴", "frequency": "1次/天"},
            ],
        }, ensure_ascii=False)

    def test_parse_valid_emr_json(self, emr_extractor, valid_emr_json):
        """Test parsing valid EMR JSON content."""
        result = emr_extractor.parse(valid_emr_json)

        assert result.success is True
        assert result.medical_record is not None
        assert result.medical_record.patient_id == "H123456"
        assert result.medical_record.patient_name == "李四"
        assert result.medical_record.gender == "女"
        assert result.medical_record.age == 58
        assert result.medical_record.department == "呼吸内科"
        assert len(result.medical_record.diagnoses) == 2

    def test_parse_key_value_format(self, emr_extractor):
        """Test parsing key-value format."""
        content = """
        PATIENT_ID: H123456
        NAME: 王五
        SEX: 男
        AGE: 70
        DEPT: 神经内科
        IN_DATE: 2024-03-01
        """

        result = emr_extractor.parse(content)
        assert result.success is True
        assert result.medical_record.patient_name == "王五"
        assert result.medical_record.gender == "男"
        assert result.medical_record.age == 70

    def test_validate_emr_content(self, emr_extractor):
        """Test EMR content validation."""
        valid = "PATIENT_ID=H123456, NAME=张三, ADMISSION_DATE=2024-01-15"
        invalid = "This is not EMR data"

        assert emr_extractor.validate_content(valid) is True
        assert emr_extractor.validate_content(invalid) is False

    def test_field_mappings(self, emr_extractor):
        """Test field name mappings."""
        assert emr_extractor.FIELD_MAPPINGS["PATIENT_ID"] == "patient_id"
        assert emr_extractor.FIELD_MAPPINGS["NAME"] == "patient_name"
        assert emr_extractor.FIELD_MAPPINGS["SEX"] == "gender"


class TestMedicalRecordModel:
    """Test medical record data model."""

    def test_medical_record_creation(self):
        """Test creating a medical record."""
        record = MedicalRecord(
            patient_id="H123456",
            patient_name="张三",
            gender="男",
            age=65,
        )

        assert record.patient_id == "H123456"
        assert record.patient_name == "张三"
        assert record.gender == "男"
        assert record.age == 65

    def test_get_primary_diagnosis(self):
        """Test getting primary diagnosis."""
        record = MedicalRecord()
        record.diagnoses = [
            Diagnosis(name="次要诊断", diagnosis_type=DiagnosisType.SECONDARY),
            Diagnosis(name="主要诊断", diagnosis_type=DiagnosisType.PRIMARY),
        ]

        primary = record.get_primary_diagnosis()
        assert primary is not None
        assert primary.name == "主要诊断"

    def test_get_primary_diagnosis_empty(self):
        """Test getting primary diagnosis when none exists."""
        record = MedicalRecord()
        primary = record.get_primary_diagnosis()
        assert primary is None

    def test_get_all_medications(self):
        """Test getting all medications."""
        record = MedicalRecord()
        record.medications = [
            Medication(name="药物A", dosage="100mg", route="口服", frequency="1次/天"),
            Medication(name="药物B", dosage="50mg", route="静注", frequency="2次/天"),
        ]

        meds = record.get_all_medications()
        assert len(meds) == 2

    def test_get_surgeries_by_type(self):
        """Test filtering surgeries by type."""
        record = MedicalRecord()
        record.surgeries = [
            Surgery(name="急诊手术", surgery_type=SurgeryType.EMERGENCY),
            Surgery(name="择期手术", surgery_type=SurgeryType.ELECTIVE),
        ]

        emergency = record.get_surgeries_by_type(SurgeryType.EMERGENCY)
        assert len(emergency) == 1
        assert emergency[0].name == "急诊手术"

    def test_to_dict(self):
        """Test converting record to dictionary."""
        record = MedicalRecord(
            patient_id="H123456",
            patient_name="张三",
        )
        record.diagnoses = [
            Diagnosis(name="冠心病", code="I25.103"),
        ]

        data = record.to_dict()
        assert data["patient_id"] == "H123456"
        assert data["patient_name"] == "张三"
        assert len(data["diagnoses"]) == 1


if __name__ == "__main__":
    pytest.main([__file__, "-v"])