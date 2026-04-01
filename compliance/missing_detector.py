"""
缺失项检测器 - 识别病历中的缺失项并提供修复建议
"""
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Any
from enum import Enum

from models.medical_record import MedicalRecord
from compliance.coverage_checker import CoverageChecker, CoverageLevel, ComplianceCategory


class MissingSeverity(Enum):
    """缺失严重程度"""
    CRITICAL = "critical"   # 关键缺失
    HIGH = "high"          # 高风险缺失
    MEDIUM = "medium"      # 中等缺失
    LOW = "low"            # 低风险缺失
    ADVISORY = "advisory"  # 建议性补充


@dataclass
class MissingItem:
    """缺失项"""
    item_id: str
    category: ComplianceCategory
    severity: MissingSeverity
    title: str
    description: str
    legal_basis: str
    evidence_required: List[str]  # 需要的证据
    suggestions: List[str]  # 修复建议
    priority: int  # 优先级 (1-5, 1最高)


class MissingDetector:
    """缺失项检测器"""

    # 缺失项定义库
    MISSING_DEFINITIONS = {
        "admission_note": {
            "severity": MissingSeverity.CRITICAL,
            "title": "入院记录缺失",
            "description": "缺少入院记录或入院记录不完整",
            "legal_basis": "《病历书写基本规范》第二十二条",
            "evidence_required": ["入院记录", "入院时间", "主诉", "现病史", "既往史"],
            "suggestions": [
                "立即补充完整的入院记录",
                "包含主诉、现病史、既往史、体格检查等",
            ],
            "priority": 1,
        },
        "progress_note": {
            "severity": MissingSeverity.HIGH,
            "title": "病程记录缺失",
            "description": "缺少日常病程记录或记录不足",
            "legal_basis": "《病历书写基本规范》第二十三条",
            "evidence_required": ["日常病程记录", "上级医师查房记录"],
            "suggestions": [
                "补充日常病程记录",
                "确保每天至少一次病程记录",
                "重要病情变化时随时记录",
            ],
            "priority": 2,
        },
        "surgery_consent": {
            "severity": MissingSeverity.CRITICAL,
            "title": "手术知情同意书缺失",
            "description": "存在手术但无知情同意书",
            "legal_basis": "《医疗机构管理条例》第三十三条",
            "evidence_required": ["手术知情同意书", "患者/授权人签名", "医师签名"],
            "suggestions": [
                "立即补充手术知情同意书",
                "如紧急手术无法签署，提供紧急抢救依据",
                "补充授权委托书",
            ],
            "priority": 1,
        },
        "anesthesia_consent": {
            "severity": MissingSeverity.HIGH,
            "title": "麻醉知情同意书缺失",
            "description": "存在麻醉但无知情同意书",
            "legal_basis": "《医疗机构管理条例》第三十三条",
            "evidence_required": ["麻醉知情同意书", "患者/授权人签名"],
            "suggestions": [
                "补充麻醉知情同意书",
                "明确麻醉方式和风险告知",
            ],
            "priority": 2,
        },
        "discharge_note": {
            "severity": MissingSeverity.MEDIUM,
            "title": "出院小结缺失",
            "description": "缺少出院小结或出院记录",
            "legal_basis": "《病历书写基本规范》第二十四条",
            "evidence_required": ["出院小结", "出院诊断", "出院医嘱"],
            "suggestions": [
                "补充完整的出院小结",
                "包含出院诊断、住院经过、出院医嘱等",
            ],
            "priority": 3,
        },
        "vital_signs": {
            "severity": MissingSeverity.MEDIUM,
            "title": "生命体征记录缺失",
            "description": "缺少基本生命体征记录",
            "legal_basis": "《病历书写基本规范》一般要求",
            "evidence_required": ["体温", "脉搏", "呼吸", "血压"],
            "suggestions": [
                "补充入院时生命体征",
                "补充住院期间定期监测记录",
            ],
            "priority": 3,
        },
        "diagnosis_basis": {
            "severity": MissingSeverity.HIGH,
            "title": "诊断依据不充分",
            "description": "主要诊断缺乏充分的检查依据",
            "legal_basis": "《住院病案首页数据填写质量规范》",
            "evidence_required": ["症状描述", "体格检查", "辅助检查结果"],
            "suggestions": [
                "补充诊断依据说明",
                "完善相关检查结果记录",
                "提供鉴别诊断依据",
            ],
            "priority": 2,
        },
        "surgery_record": {
            "severity": MissingSeverity.CRITICAL,
            "title": "手术记录缺失",
            "description": "存在手术但缺少手术记录",
            "legal_basis": "《病历书写基本规范》第二十五条",
            "evidence_required": ["手术记录", "手术日期", "手术方式", "主刀签名"],
            "suggestions": [
                "立即补充手术记录",
                "包含手术日期、手术方式、术中所见、术后诊断等",
                "主刀医师签名",
            ],
            "priority": 1,
        },
        "blood_transfusion_consent": {
            "severity": MissingSeverity.CRITICAL,
            "title": "输血知情同意书缺失",
            "description": "存在输血但无知情同意书",
            "legal_basis": "《医疗机构临床用血管理办法》第二十一条",
            "evidence_required": ["输血知情同意书", "输血前检查结果"],
            "suggestions": [
                "补充输血知情同意书",
                "补充输血前检查（乙肝、丙肝、HIV、梅毒等）",
            ],
            "priority": 1,
        },
        "critical_value_record": {
            "severity": MissingSeverity.HIGH,
            "title": "危急值处理记录缺失",
            "description": "存在危急值但处理记录不完整",
            "legal_basis": "《医疗机构临床实验室管理办法》第二十六条",
            "evidence_required": ["危急值报告时间", "通知时间", "处理时间", "处理结果"],
            "suggestions": [
                "补充危急值处理时间节点",
                "说明处理措施和结果",
                "补充相关病程记录",
            ],
            "priority": 2,
        },
        "nursing_record": {
            "severity": MissingSeverity.LOW,
            "title": "护理记录不完整",
            "description": "护理记录缺失或不完整",
            "legal_basis": "《护理文书书写规范》",
            "evidence_required": ["护理记录", "体温单", "护理措施"],
            "suggestions": [
                "补充护理记录",
                "完善体温单记录",
            ],
            "priority": 4,
        },
        "informed_consent_other": {
            "severity": MissingSeverity.MEDIUM,
            "title": "其他知情同意书缺失",
            "description": "特殊检查或治疗缺少相应知情同意书",
            "legal_basis": "《医疗机构管理条例》第三十三条",
            "evidence_required": ["特殊检查知情同意书", "自费项目知情同意书"],
            "suggestions": [
                "补充相应知情同意书",
                "明确告知内容和要求",
            ],
            "priority": 3,
        },
        "signature": {
            "severity": MissingSeverity.MEDIUM,
            "title": "签名不规范",
            "description": "病历签名缺失或不规范",
            "legal_basis": "《病历书写基本规范》第八条",
            "evidence_required": ["完整签名", "上级医师审核签名"],
            "suggestions": [
                "补充完整签名",
                "进修医师需带教老师审核签名",
                "电子病历需CA签名",
            ],
            "priority": 3,
        },
        "time_logic": {
            "severity": MissingSeverity.MEDIUM,
            "title": "时间逻辑错误",
            "description": "病历记录存在时间逻辑错误",
            "legal_basis": "《病历书写基本规范》基本要求",
            "evidence_required": ["各项记录时间节点"],
            "suggestions": [
                "核实各项记录时间",
                "修正时间逻辑错误",
                "如因抢救无法及时记录，注明原因",
            ],
            "priority": 3,
        },
    }

    def __init__(self, coverage_checker: Optional[CoverageChecker] = None):
        """
        初始化缺失项检测器

        Args:
            coverage_checker: 覆盖率检查器
        """
        self.coverage_checker = coverage_checker or CoverageChecker()

    def detect_missing_items(self, mr: MedicalRecord) -> List[MissingItem]:
        """
        检测病历中的缺失项

        Args:
            mr: 医疗记录对象

        Returns:
            缺失项列表
        """
        missing_items = []

        # 基本信息缺失
        self._check_basic_info(mr, missing_items)

        # 入院记录
        self._check_admission_note(mr, missing_items)

        # 病程记录
        self._check_progress_notes(mr, missing_items)

        # 出院小结
        self._check_discharge_note(mr, missing_items)

        # 手术相关
        self._check_surgery_related(mr, missing_items)

        # 输血相关
        self._check_blood_transfusion(mr, missing_items)

        # 生命体征
        self._check_vital_signs(mr, missing_items)

        # 诊断依据
        self._check_diagnosis_basis(mr, missing_items)

        # 护理记录
        self._check_nursing_record(mr, missing_items)

        # 知情同意
        self._check_consent_forms(mr, missing_items)

        # 签名
        self._check_signatures(mr, missing_items)

        # 按优先级排序
        missing_items.sort(key=lambda x: x.priority)

        return missing_items

    def _check_basic_info(self, mr: MedicalRecord, missing_items: List[MissingItem]) -> None:
        """检查基本信息缺失"""
        required_fields = ["patient_id", "patient_name", "gender", "age", "admission_date", "department"]
        missing_fields = []

        for field in required_fields:
            value = getattr(mr, field, None)
            if value is None or value == "":
                missing_fields.append(field)

        if missing_fields:
            missing_items.append(MissingItem(
                item_id="basic_info",
                category=ComplianceCategory.BASIC_INFO,
                severity=MissingSeverity.HIGH,
                title="基本信息缺失",
                description=f"缺少以下基本信息: {', '.join(missing_fields)}",
                legal_basis="《病历书写基本规范》基本要求",
                evidence_required=missing_fields,
                suggestions=[f"补充字段: {', '.join(missing_fields)}"],
                priority=2,
            ))

    def _check_admission_note(self, mr: MedicalRecord, missing_items: List[MissingItem]) -> None:
        """检查入院记录"""
        if not mr.admission_note and not mr.diagnoses:
            missing_items.append(MissingItem(
                item_id="admission_note",
                category=ComplianceCategory.BASIC_INFO,
                **self.MISSING_DEFINITIONS["admission_note"],
            ))

    def _check_progress_notes(self, mr: MedicalRecord, missing_items: List[MissingItem]) -> None:
        """检查病程记录"""
        if not mr.progress_notes or len(mr.progress_notes) == 0:
            missing_items.append(MissingItem(
                item_id="progress_note",
                category=ComplianceCategory.PROGRESS_NOTE,
                **self.MISSING_DEFINITIONS["progress_note"],
            ))

    def _check_discharge_note(self, mr: MedicalRecord, missing_items: List[MissingItem]) -> None:
        """检查出院小结"""
        if not mr.discharge_note:
            missing_items.append(MissingItem(
                item_id="discharge_note",
                category=ComplianceCategory.DISCHARGE,
                **self.MISSING_DEFINITIONS["discharge_note"],
            ))

    def _check_surgery_related(self, mr: MedicalRecord, missing_items: List[MissingItem]) -> None:
        """检查手术相关"""
        if not mr.surgeries or len(mr.surgeries) == 0:
            return

        # 检查手术记录
        has_surgery_record = mr.raw_text and "手术记录" in mr.raw_text
        if not has_surgery_record:
            missing_items.append(MissingItem(
                item_id="surgery_record",
                category=ComplianceCategory.TREATMENT,
                **self.MISSING_DEFINITIONS["surgery_record"],
            ))

        # 检查手术知情同意
        has_consent = mr.raw_text and any(
            kw in mr.raw_text
            for kw in ["手术知情同意", "手术同意书", "患者已知情"]
        )
        if not has_consent:
            missing_items.append(MissingItem(
                item_id="surgery_consent",
                category=ComplianceCategory.CONSENT,
                **self.MISSING_DEFINITIONS["surgery_consent"],
            ))

    def _check_blood_transfusion(self, mr: MedicalRecord, missing_items: List[MissingItem]) -> None:
        """检查输血相关"""
        if not mr.raw_text or "输血" not in mr.raw_text:
            return

        # 检查输血知情同意
        has_consent = any(
            kw in mr.raw_text
            for kw in ["输血知情同意", "输血同意书", "已告知"]
        )
        if not has_consent:
            missing_items.append(MissingItem(
                item_id="blood_transfusion_consent",
                category=ComplianceCategory.CONSENT,
                **self.MISSING_DEFINITIONS["blood_transfusion_consent"],
            ))

        # 检查输血前检查
        has_pretransfusion = any(
            kw in mr.raw_text
            for kw in ["乙肝", "丙肝", "HIV", "梅毒", "输血前检查"]
        )
        if not has_pretransfusion:
            missing_items.append(MissingItem(
                item_id="blood_transfusion_precheck",
                category=ComplianceCategory.LAB_RESULT,
                severity=MissingSeverity.HIGH,
                title="输血前检查缺失",
                description="存在输血但缺少输血前检查",
                legal_basis="《医疗机构临床用血管理办法》",
                evidence_required=["乙肝", "丙肝", "HIV", "梅毒"],
                suggestions=["补充输血前传染病检查"],
                priority=2,
            ))

    def _check_vital_signs(self, mr: MedicalRecord, missing_items: List[MissingItem]) -> None:
        """检查生命体征"""
        pe = mr.physical_examination
        if not pe:
            missing_items.append(MissingItem(
                item_id="vital_signs",
                category=ComplianceCategory.VITAL_SIGNS,
                **self.MISSING_DEFINITIONS["vital_signs"],
            ))
            return

        missing_vitals = []
        if pe.temperature is None:
            missing_vitals.append("体温")
        if pe.pulse is None:
            missing_vitals.append("脉搏")
        if pe.respiration is None:
            missing_vitals.append("呼吸")
        if pe.blood_pressure_systolic is None:
            missing_vitals.append("血压")

        if len(missing_vitals) >= 2:
            missing_items.append(MissingItem(
                item_id="vital_signs",
                category=ComplianceCategory.VITAL_SIGNS,
                severity=MissingSeverity.MEDIUM,
                title="生命体征不完整",
                description=f"缺少以下生命体征: {', '.join(missing_vitals)}",
                legal_basis="《病历书写基本规范》一般要求",
                evidence_required=missing_vitals,
                suggestions=[f"补充: {', '.join(missing_vitals)}"],
                priority=3,
            ))

    def _check_diagnosis_basis(self, mr: MedicalRecord, missing_items: List[MissingItem]) -> None:
        """检查诊断依据"""
        if not mr.diagnoses or len(mr.diagnoses) == 0:
            return

        # 主要诊断应该有检查依据
        primary = mr.get_primary_diagnosis()
        if not primary:
            return

        # 检查是否有相关症状描述或检查结果
        has_symptoms = mr.chief_complaint or (mr.history_present_illness and len(mr.history_present_illness) > 50)
        has_exams = mr.lab_results and len(mr.lab_results) > 0

        if not has_symptoms and not has_exams:
            missing_items.append(MissingItem(
                item_id="diagnosis_basis",
                category=ComplianceCategory.DIAGNOSIS,
                **self.MISSING_DEFINITIONS["diagnosis_basis"],
            ))

    def _check_nursing_record(self, mr: MedicalRecord, missing_items: List[MissingItem]) -> None:
        """检查护理记录"""
        # 检查是否有护理相关关键词
        if mr.raw_text:
            has_nursing = any(kw in mr.raw_text for kw in ["护理", "体温单", "护理记录"])
            has_vitals = mr.physical_examination is not None

            if not has_nursing and not has_vitals:
                missing_items.append(MissingItem(
                    item_id="nursing_record",
                    category=ComplianceCategory.NURSING,
                    **self.MISSING_DEFINITIONS["nursing_record"],
                ))

    def _check_consent_forms(self, mr: MedicalRecord, missing_items: List[MissingItem]) -> None:
        """检查知情同意书"""
        if mr.raw_text:
            # 检查特殊检查知情同意
            special_procedures = ["内镜", "穿刺", "介入", "CT", "MRI", "增强扫描"]
            for proc in special_procedures:
                if proc in mr.raw_text:
                    has_consent = any(
                        kw in mr.raw_text
                        for kw in [f"{proc}知情", f"{proc}同意", "已告知"]
                    )
                    if not has_consent:
                        missing_items.append(MissingItem(
                            item_id=f"consent_{proc}",
                            category=ComplianceCategory.CONSENT,
                            **self.MISSING_DEFINITIONS["informed_consent_other"],
                        ))

    def _check_signatures(self, mr: MedicalRecord, missing_items: List[MissingItem]) -> None:
        """检查签名"""
        if mr.raw_text:
            # 检查是否有签名相关问题
            signature_issues = []

            if "代签名" in mr.raw_text or "代签" in mr.raw_text:
                signature_issues.append("发现代签名情况")

            if "补签名" in mr.raw_text or "补签" in mr.raw_text:
                signature_issues.append("发现补签名情况")

            if signature_issues:
                missing_items.append(MissingItem(
                    item_id="signature",
                    category=ComplianceCategory.BASIC_INFO,
                    **self.MISSING_DEFINITIONS["signature"],
                ))

    def get_missing_by_severity(
        self, missing_items: List[MissingItem]
    ) -> Dict[MissingSeverity, List[MissingItem]]:
        """按严重程度分组缺失项"""
        grouped: Dict[MissingSeverity, List[MissingItem]] = {
            severity: [] for severity in MissingSeverity
        }
        for item in missing_items:
            grouped[item.severity].append(item)
        return grouped

    def get_critical_missing(
        self, missing_items: List[MissingItem]
    ) -> List[MissingItem]:
        """获取关键缺失项"""
        return [
            item for item in missing_items
            if item.severity in [MissingSeverity.CRITICAL, MissingSeverity.HIGH]
        ]

    def generate_remediation_plan(
        self, missing_items: List[MissingItem]
    ) -> List[Dict[str, Any]]:
        """生成修复计划"""
        plan = []
        for i, item in enumerate(missing_items[:10], 1):  # 最多10项
            plan.append({
                "step": i,
                "item_id": item.item_id,
                "title": item.title,
                "severity": item.severity.value,
                "suggestions": item.suggestions,
                "evidence_required": item.evidence_required,
            })
        return plan


# 全局单例
_default_detector: Optional[MissingDetector] = None


def get_missing_detector() -> MissingDetector:
    """获取全局缺失项检测器单例"""
    global _default_detector
    if _default_detector is None:
        _default_detector = MissingDetector()
    return _default_detector