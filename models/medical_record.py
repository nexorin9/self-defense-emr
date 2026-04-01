"""Medical record data model for structured medical information."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


class DiagnosisType(Enum):
    """Diagnosis type enumeration."""
    PRIMARY = "primary"
    SECONDARY = "secondary"
    ADMISSION = "admission"
    DISCHARGE = "discharge"
    COMPLICATION = "complication"


class SurgeryType(Enum):
    """Surgery type enumeration."""
    EMERGENCY = "emergency"
    ELECTIVE = "elective"
    EXPLORATORY = "exploratory"
    DIAGNOSTIC = "diagnostic"
    THERAPEUTIC = "therapeutic"


@dataclass
class Diagnosis:
    """Diagnosis record."""
    name: str  # 诊断名称
    code: Optional[str] = None  # ICD-10编码
    diagnosis_type: DiagnosisType = DiagnosisType.PRIMARY
    description: Optional[str] = None  # 诊断描述
    onset_date: Optional[datetime] = None  # 发病日期
    department: Optional[str] = None  # 科室


@dataclass
class Surgery:
    """Surgery record."""
    name: str  # 手术名称
    code: Optional[str] = None  # 手术编码
    surgery_type: SurgeryType = SurgeryType.ELECTIVE
    surgery_date: Optional[datetime] = None
    surgeon: Optional[str] = None  # 主刀医生
    assistant: Optional[str] = None  # 助手
    anesthesia: Optional[str] = None  # 麻醉方式
    duration_minutes: Optional[int] = None  # 手术时长
    level: Optional[str] = None  # 手术级别


@dataclass
class Medication:
    """Medication record."""
    name: str  # 药品名称
    dosage: str  # 剂量
    route: str  # 用药途径（口服/静注等）
    frequency: str  # 频次
    specification: Optional[str] = None  # 规格
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    duration_days: Optional[int] = None  # 用药天数
    doctor: Optional[str] = None  # 开嘱医生
    indication: Optional[str] = None  # 用药目的


@dataclass
class Procedure:
    """Medical procedure record."""
    name: str  # 诊疗操作名称
    code: Optional[str] = None  # 操作编码
    procedure_date: Optional[datetime] = None
    performer: Optional[str] = None  # 执行人
    result: Optional[str] = None  # 结果


@dataclass
class LabResult:
    """Laboratory test result."""
    test_name: str  # 检验项目
    value: str  # 检验值
    code: Optional[str] = None  # 检验编码
    unit: Optional[str] = None  # 单位
    reference_range: Optional[str] = None  # 参考值范围
    is_abnormal: bool = False  # 是否异常
    test_date: Optional[datetime] = None


@dataclass
class PhysicalExamination:
    """Physical examination record."""
    temperature: Optional[float] = None  # 体温(℃)
    pulse: Optional[int] = None  # 脉搏(次/分)
    respiration: Optional[int] = None  # 呼吸(次/分)
    blood_pressure_systolic: Optional[int] = None  # 收缩压(mmHg)
    blood_pressure_diastolic: Optional[int] = None  # 舒张压(mmHg)
    general: Optional[str] = None  # 一般情况


@dataclass
class ProgressNote:
    """Progress note record."""
    note_type: str  # 病程记录类型（入院记录/日常病程/上级查房/疑难病例讨论等）
    content: str  # 记录内容
    author: Optional[str] = None  # 记录人
    created_at: Optional[datetime] = None
    department: Optional[str] = None


@dataclass
class MedicalRecord:
    """Complete medical record data model."""
    # 基本信息
    patient_id: Optional[str] = None  # 患者ID
    patient_name: Optional[str] = None  # 患者姓名
    gender: Optional[str] = None  # 性别
    age: Optional[int] = None  # 年龄
    age_unit: str = "岁"  # 年龄单位
    admission_date: Optional[datetime] = None  # 入院日期
    discharge_date: Optional[datetime] = None  # 出院日期
    hospitalization_days: Optional[int] = None  # 住院天数
    department: Optional[str] = None  # 科室
    ward: Optional[str] = None  # 病区
    bed_number: Optional[str] = None  # 床位号
    admission_diagnosis: Optional[str] = None  # 入院诊断
    discharge_diagnosis: Optional[str] = None  # 出院诊断

    # 诊断列表
    diagnoses: list[Diagnosis] = field(default_factory=list)

    # 手术列表
    surgeries: list[Surgery] = field(default_factory=list)

    # 用药列表
    medications: list[Medication] = field(default_factory=list)

    # 诊疗操作列表
    procedures: list[Procedure] = field(default_factory=list)

    # 检验结果列表
    lab_results: list[LabResult] = field(default_factory=list)

    # 体格检查
    physical_examination: Optional[PhysicalExamination] = None

    # 病程记录
    progress_notes: list[ProgressNote] = field(default_factory=list)

    # 主诉
    chief_complaint: Optional[str] = None  # 主诉

    # 现病史
    history_present_illness: Optional[str] = None  # 现病史

    # 既往史
    past_history: Optional[str] = None  # 既往史

    # 个人史
    personal_history: Optional[str] = None  # 个人史

    # 家族史
    family_history: Optional[str] = None  # 家族史

    # 过敏史
    allergy_history: Optional[str] = None  # 过敏史

    # 入院记录
    admission_note: Optional[str] = None

    # 出院记录
    discharge_note: Optional[str] = None

    # 原始文本（保留）
    raw_text: Optional[str] = None

    # 元数据
    record_date: Optional[datetime] = None
    created_at: datetime = field(default_factory=datetime.now)

    def get_primary_diagnosis(self) -> Optional[Diagnosis]:
        """Get primary diagnosis."""
        for diag in self.diagnoses:
            if diag.diagnosis_type == DiagnosisType.PRIMARY:
                return diag
        return self.diagnoses[0] if self.diagnoses else None

    def get_all_medications(self) -> list[Medication]:
        """Get all medications."""
        return self.medications

    def get_surgeries_by_type(self, surgery_type: SurgeryType) -> list[Surgery]:
        """Get surgeries by type."""
        return [s for s in self.surgeries if s.surgery_type == surgery_type]

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "patient_id": self.patient_id,
            "patient_name": self.patient_name,
            "gender": self.gender,
            "age": self.age,
            "age_unit": self.age_unit,
            "admission_date": self.admission_date.isoformat() if self.admission_date else None,
            "discharge_date": self.discharge_date.isoformat() if self.discharge_date else None,
            "hospitalization_days": self.hospitalization_days,
            "department": self.department,
            "chief_complaint": self.chief_complaint,
            "diagnoses": [
                {
                    "name": d.name,
                    "code": d.code,
                    "type": d.diagnosis_type.value,
                    "description": d.description,
                }
                for d in self.diagnoses
            ],
            "surgeries": [
                {
                    "name": s.name,
                    "code": s.code,
                    "surgery_date": s.surgery_date.isoformat() if s.surgery_date else None,
                    "surgeon": s.surgeon,
                }
                for s in self.surgeries
            ],
            "medications": [
                {
                    "name": m.name,
                    "dosage": m.dosage,
                    "route": m.route,
                    "frequency": m.frequency,
                }
                for m in self.medications
            ],
        }