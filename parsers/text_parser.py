"""Plain text medical record parser using regex and LLM."""

import re
import time
from datetime import datetime
from typing import Optional

from models.medical_record import (
    Diagnosis,
    DiagnosisType,
    MedicalRecord,
    Medication,
    ProgressNote,
    Surgery,
    SurgeryType,
)
from .base_parser import BaseParser, ParseResult


class TextParser(BaseParser):
    """Parser for plain text medical records using regex patterns."""

    # 正则表达式模式
    PATTERNS = {
        # 基本信息
        "patient_name": r"姓名[：:]\s*(\S+)",
        "patient_id": r"住院号[：:]\s*(\S+)",
        "gender": r"性别[：:]\s*([男女])",
        "age": r"年龄[：:]\s*(\d+\s*(?:岁|个月|月))",
        "department": r"科别[：:]\s*(\S+)",
        "ward": r"病区[：:]\s*(\S+)",
        "bed_number": r"床位[：:]\s*(\S+)",
        "admission_date": r"入院日期[：:]\s*(\d{4}[-/年]\d{1,2}[-/月]\d{1,2})",
        "discharge_date": r"出院日期[：:]\s*(\d{4}[-/年]\d{1,2}[-/月]\d{1,2})",
        "hospitalization_days": r"住院天数[：:]\s*(\d+)\s*天",

        # 主诉和病史
        "chief_complaint": r"主诉[：:]\s*(.+?)(?=现病史|既往史|个人史|家族史|入院诊断|$)",
        "history_present_illness": r"现病史[：:]\s*(.+?)(?=既往史|个人史|家族史|入院诊断|体格检查|$)",
        "past_history": r"既往史[：:]\s*(.+?)(?=个人史|家族史|过敏史|体格检查|$)",
        "personal_history": r"个人史[：:]\s*(.+?)(?=家族史|过敏史|体格检查|$)",
        "family_history": r"家族史[：:]\s*(.+?)(?=过敏史|体格检查|入院诊断|$)",
        "allergy_history": r"过敏史[：:]\s*(.+?)(?=体格检查|入院诊断|病程记录|$)",

        # 诊断
        "primary_diagnosis": r"入院诊断[：:]\s*(.+?)(?=出院诊断|手术|治疗|病程记录|$)",
        "discharge_diagnosis": r"出院诊断[：:]\s*(.+?)(?=手术|治疗|病程记录|$)",

        # 手术
        "surgery": r"手术[名称名]?[：:]\s*(\S+.+?)(?=麻醉|手术日期|主刀|助手|住院|$)",

        # 用药
        "medication": r"(\S+)\s+(\d+[mg/ml/g/片/支]+)\s+(口服|静注|静滴|肌注|皮下|外用|雾化|含化)\s+(\d+[次/天/日]+)\s*(\d+)?天?",
    }

    def __init__(self):
        """Initialize text parser."""
        super().__init__()
        self.name = "TextParser"

    def parse(self, content: str) -> ParseResult:
        """
        Parse plain text medical record.

        Args:
            content: Plain text medical record content

        Returns:
            ParseResult with parsed MedicalRecord
        """
        start_time = time.time()
        result = ParseResult(raw_content=content)

        if not self.validate_content(content):
            result.add_error("内容为空或无效")
            result.parse_time_seconds = time.time() - start_time
            return result

        try:
            record = self._parse_text(content)
            result.medical_record = record
            result.success = True
        except Exception as e:
            result.add_error(f"文本解析失败: {str(e)}")

        result.parse_time_seconds = time.time() - start_time
        return result

    def validate_content(self, content: str) -> bool:
        """Check if content appears to be a medical record."""
        if not content or not content.strip():
            return False
        # 检查是否包含常见病历关键词
        keywords = ["姓名", "性别", "年龄", "入院", "诊断", "主诉", "病历", "住院"]
        return any(kw in content for kw in keywords)

    def _parse_text(self, content: str) -> MedicalRecord:
        """Parse text content into MedicalRecord."""
        record = MedicalRecord(raw_text=content)

        # 提取基本信息
        record.patient_name = self._extract_field(content, "patient_name")
        record.patient_id = self._extract_field(content, "patient_id")
        record.gender = self._extract_field(content, "gender")
        record.department = self._extract_field(content, "department")
        record.ward = self._extract_field(content, "ward")
        record.bed_number = self._extract_field(content, "bed_number")

        # 提取年龄
        age_str = self._extract_field(content, "age")
        if age_str:
            age_match = re.search(r"(\d+)\s*(岁|个月)", age_str)
            if age_match:
                record.age = int(age_match.group(1))
                record.age_unit = age_match.group(2)

        # 提取日期
        admission_date_str = self._extract_field(content, "admission_date")
        if admission_date_str:
            record.admission_date = self._parse_date(admission_date_str)

        discharge_date_str = self._extract_field(content, "discharge_date")
        if discharge_date_str:
            record.discharge_date = self._parse_date(discharge_date_str)

        days_str = self._extract_field(content, "hospitalization_days")
        if days_str:
            try:
                record.hospitalization_days = int(days_str)
            except ValueError:
                pass

        # 提取病史
        record.chief_complaint = self._extract_field(content, "chief_complaint")
        record.history_present_illness = self._extract_field(content, "history_present_illness")
        record.past_history = self._extract_field(content, "past_history")
        record.personal_history = self._extract_field(content, "personal_history")
        record.family_history = self._extract_field(content, "family_history")
        record.allergy_history = self._extract_field(content, "allergy_history")

        # 提取诊断
        primary_diag = self._extract_field(content, "primary_diagnosis")
        if primary_diag:
            record.admission_diagnosis = primary_diag
            record.diagnoses.append(
                Diagnosis(
                    name=primary_diag,
                    diagnosis_type=DiagnosisType.ADMISSION,
                )
            )

        discharge_diag = self._extract_field(content, "discharge_diagnosis")
        if discharge_diag:
            record.discharge_diagnosis = discharge_diag
            record.diagnoses.append(
                Diagnosis(
                    name=discharge_diag,
                    diagnosis_type=DiagnosisType.DISCHARGE,
                )
            )

        # 提取手术
        record.surgeries = self._extract_surgeries(content)

        # 提取用药
        record.medications = self._extract_medications(content)

        # 提取病程记录
        record.progress_notes = self._extract_progress_notes(content)

        return record

    def _extract_field(self, content: str, field_name: str) -> Optional[str]:
        """Extract a field using regex pattern."""
        pattern = self.PATTERNS.get(field_name)
        if not pattern:
            return None

        match = re.search(pattern, content, re.DOTALL)
        if match:
            value = match.group(1).strip()
            # 清理多余空白
            value = re.sub(r"\s+", " ", value)
            return value
        return None

    def _parse_date(self, date_str: str) -> Optional[datetime]:
        """Parse date string to datetime."""
        if not date_str:
            return None

        # 标准化分隔符
        date_str = date_str.replace("年", "-").replace("月", "-").replace("日", "")

        formats = [
            "%Y-%m-%d",
            "%Y/%m/%d",
            "%Y-%m-%d %H:%M:%S",
        ]

        for fmt in formats:
            try:
                return datetime.strptime(date_str, fmt)
            except ValueError:
                continue
        return None

    def _extract_surgeries(self, content: str) -> list[Surgery]:
        """Extract surgery records from text."""
        surgeries = []

        # 查找手术相关段落
        surgery_section = re.search(
            r"(?:手术|手术治疗|手术情况)(.+?)(?=麻醉|病程|住院|$)",
            content,
            re.DOTALL,
        )

        if surgery_section:
            section_text = surgery_section.group(1)
            # 查找多个手术
            surgery_matches = re.finditer(
                r"(\d{4}[-/年]\d{1,2}[-/月]\d{1,2})\s+(\S+?)\s*(?:手术|治疗)",
                section_text,
            )
            for match in surgery_matches:
                surgery = Surgery(
                    name=match.group(2).strip(),
                    surgery_date=self._parse_date(match.group(1)),
                    surgery_type=SurgeryType.ELECTIVE,
                )
                surgeries.append(surgery)

        return surgeries

    def _extract_medications(self, content: str) -> list[Medication]:
        """Extract medication records from text."""
        medications = []

        # 查找用药相关段落
        med_section = re.search(
            r"(?:用药|药物治疗|医嘱)(.+?)(?=手术|病程|住院|$)",
            content,
            re.DOTALL,
        )

        if med_section:
            section_text = med_section.group(1)
            # 匹配用药模式: 药品名 剂量 途径 频次 [天数]天
            med_pattern = r"(\S+)\s+(\d+[mg/ml/g/片/支/单位]+)\s+(口服|静注|静滴|肌注|皮下|外用|雾化|含化)\s+(\d+[次/天/日/小时]+)\s*(\d+)?天?"
            med_matches = re.finditer(med_pattern, section_text)

            for match in med_matches:
                med = Medication(
                    name=match.group(1),
                    dosage=match.group(2),
                    route=match.group(3),
                    frequency=match.group(4),
                    duration_days=int(match.group(5)) if match.group(5) else None,
                )
                medications.append(med)

        return medications

    def _extract_progress_notes(self, content: str) -> list[ProgressNote]:
        """Extract progress notes from text."""
        notes = []

        # 查找病程记录段落
        note_sections = re.finditer(
            r"(入院记录|日常病程|上级查房|疑难病例讨论|交班记录|接班记录)[：:]\s*(.+?)(?=入院记录|日常病程|上级查房|疑难病例讨论|交班记录|接班记录|出院|$)",
            content,
            re.DOTALL,
        )

        for match in note_sections:
            note = ProgressNote(
                note_type=match.group(1),
                content=match.group(2).strip(),
            )
            notes.append(note)

        return notes


class LLMAssistedTextParser(TextParser):
    """
    Text parser that uses LLM for complex field extraction.
    This is used when regex patterns are insufficient.
    """

    def __init__(self, llm_client=None):
        """
        Initialize LLM-assisted parser.

        Args:
            llm_client: LLM client for complex extraction
        """
        super().__init__()
        self.name = "LLMAssistedTextParser"
        self.llm_client = llm_client

    def parse_with_llm(self, content: str, fields_to_extract: list[str]) -> dict:
        """
        Use LLM to extract specific fields from text.

        Args:
            content: Medical record text
            fields_to_extract: List of field names to extract

        Returns:
            Dictionary of extracted fields
        """
        if not self.llm_client:
            return {}

        prompt = f"""从以下病历文本中提取信息，返回JSON格式：

病历文本：
{content}

需要提取的字段：{', '.join(fields_to_extract)}

请以JSON格式返回，字段名为英文：
- patient_name: 患者姓名
- gender: 性别
- age: 年龄
- diagnosis: 诊断
- surgeries: 手术列表
- medications: 用药列表

如果某字段不存在或无法提取，请返回null。"""

        try:
            response = self.llm_client.generate(prompt)
            # 解析LLM响应
            import json
            start = response.find("{")
            end = response.rfind("}") + 1
            if start >= 0 and end > start:
                return json.loads(response[start:end])
        except Exception:
            pass

        return {}
