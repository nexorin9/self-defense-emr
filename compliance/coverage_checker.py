"""
合规覆盖率检查器 - 评估病历内容对各合规条款的覆盖程度
"""
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Any
from enum import Enum

from models.medical_record import MedicalRecord
from rules.rule_loader import RuleLoader, get_rule_loader
from rules.rule_matcher import RuleMatcher, get_rule_matcher


class CoverageLevel(Enum):
    """覆盖率等级"""
    FULL = "full"           # 完全覆盖
    PARTIAL = "partial"     # 部分覆盖
    MISSING = "missing"     # 完全缺失
    NOT_APPLICABLE = "n/a"  # 不适用


class ComplianceCategory(Enum):
    """合规类别"""
    BASIC_INFO = "basic_info"           # 基本信息
    DIAGNOSIS = "diagnosis"             # 诊断
    TREATMENT = "treatment"              # 治疗
    MEDICATION = "medication"           # 用药
    PROCEDURE = "procedure"             # 操作/手术
    CONSENT = "consent"                 # 知情同意
    NURSING = "nursing"                 # 护理
    LAB_RESULT = "lab_result"           # 检验结果
    VITAL_SIGNS = "vital_signs"         # 生命体征
    PROGRESS_NOTE = "progress_note"     # 病程记录
    DISCHARGE = "discharge"             # 出院


@dataclass
class CoverageItem:
    """覆盖率检查项"""
    rule_id: str
    category: ComplianceCategory
    title: str
    description: str
    coverage_level: CoverageLevel
    coverage_rate: float  # 0.0 - 1.0
    evidence: List[str]   # 支持证据
    missing_reasons: List[str]  # 缺失原因
    suggestions: List[str]  # 改进建议


@dataclass
class CategoryCoverage:
    """类别覆盖率"""
    category: ComplianceCategory
    category_name: str
    total_items: int
    covered_items: int
    coverage_rate: float
    items: List[CoverageItem]


@dataclass
class CoverageResult:
    """覆盖率检查结果"""
    medical_record_id: Optional[str]
    overall_coverage_rate: float
    total_rules: int
    covered_rules: int
    partial_rules: int
    missing_rules: int
    category_coverages: List[CategoryCoverage]
    items: List[CoverageItem]
    high_risk_missing: List[CoverageItem]  # 高风险缺失项
    medium_risk_missing: List[CoverageItem]  # 中风险缺失项


class CoverageChecker:
    """合规覆盖率检查器"""

    # 合规项与病历字段的映射关系
    COMPLIANCE_FIELD_MAP = {
        # 基本信息
        "basic_info": {
            "required_fields": ["patient_id", "patient_name", "gender", "age", "admission_date", "department"],
            "optional_fields": ["ward", "bed_number", "hospitalization_days"],
        },
        # 诊断
        "diagnosis": {
            "required_fields": ["diagnoses"],
            "required_content": ["admission_diagnosis", "discharge_diagnosis"],
            "min_count": 1,
        },
        # 治疗/手术
        "treatment": {
            "check_fields": ["surgeries"],
            "evidence_fields": ["手术记录", "手术名称", "手术日期", "主刀"],
        },
        # 用药
        "medication": {
            "check_fields": ["medications"],
            "evidence_fields": ["药品名称", "剂量", "用法", "频次"],
        },
        # 知情同意
        "consent": {
            "evidence_keywords": ["知情同意", "同意书", "委托书", "授权"],
            "required_for_procedures": True,
        },
        # 护理
        "nursing": {
            "evidence_keywords": ["护理", "体温", "血压", "脉搏", "护理记录"],
        },
        # 检验结果
        "lab_result": {
            "check_fields": ["lab_results"],
            "evidence_keywords": ["检验", "检查", "报告"],
        },
        # 生命体征
        "vital_signs": {
            "check_fields": ["physical_examination"],
            "evidence_keywords": ["体温", "脉搏", "呼吸", "血压"],
        },
        # 病程记录
        "progress_note": {
            "check_fields": ["progress_notes"],
            "min_count": 1,
            "evidence_keywords": ["病程记录", "查房", "日常病程"],
        },
        # 出院
        "discharge": {
            "required_fields": ["discharge_date", "discharge_note", "出院记录"],
            "evidence_keywords": ["出院小结", "出院医嘱", "离院方式"],
        },
    }

    # 高风险规则ID列表
    HIGH_RISK_RULES = {
        "ACC001", "ACC002", "ACC004", "ACC005", "ACC008", "ACC009",
        "MCR001", "MCR002", "MCR003", "MCR004", "MCR005", "MCR006", "MCR007", "MCR009",
    }

    # 中等风险规则ID列表
    MEDIUM_RISK_RULES = {
        "ACC003", "ACC006", "ACC007", "ACC010",
        "MCR008", "MCR010",
    }

    def __init__(self, rule_loader: Optional[RuleLoader] = None,
                 rule_matcher: Optional[RuleMatcher] = None):
        """
        初始化覆盖率检查器

        Args:
            rule_loader: 规则加载器
            rule_matcher: 规则匹配器
        """
        self.rule_loader = rule_loader or get_rule_loader()
        self.rule_matcher = rule_matcher or get_rule_matcher()
        self._rules_cache: Optional[List[Dict]] = None

    def _get_all_rules(self) -> List[Dict]:
        """获取所有规则"""
        if self._rules_cache is None:
            self._rules_cache = self.rule_loader.get_all_rules()
        return self._rules_cache

    def _check_basic_info_coverage(self, mr: MedicalRecord) -> CoverageItem:
        """检查基本信息覆盖"""
        field_map = self.COMPLIANCE_FIELD_MAP["basic_info"]
        covered_fields = []
        missing_fields = []

        for field in field_map["required_fields"]:
            value = getattr(mr, field, None)
            if value is not None and value != "":
                covered_fields.append(field)
            else:
                missing_fields.append(field)

        coverage_rate = len(covered_fields) / len(field_map["required_fields"])
        if coverage_rate >= 1.0:
            level = CoverageLevel.FULL
        elif coverage_rate > 0:
            level = CoverageLevel.PARTIAL
        else:
            level = CoverageLevel.MISSING

        return CoverageItem(
            rule_id="COV001",
            category=ComplianceCategory.BASIC_INFO,
            title="病历基本信息完整性",
            description="检查病历基本信息的完整程度",
            coverage_level=level,
            coverage_rate=coverage_rate,
            evidence=[f"已填写的字段: {', '.join(covered_fields)}"] if covered_fields else [],
            missing_reasons=[f"缺失字段: {', '.join(missing_fields)}"] if missing_fields else [],
            suggestions=["补充缺失的基本信息字段"] if missing_fields else [],
        )

    def _check_diagnosis_coverage(self, mr: MedicalRecord) -> CoverageItem:
        """检查诊断覆盖"""
        field_map = self.COMPLIANCE_FIELD_MAP["diagnosis"]
        covered_content = []
        missing_content = []

        # 检查是否有诊断
        has_diagnosis = mr.diagnoses and len(mr.diagnoses) > 0

        # 检查入院诊断
        if mr.admission_diagnosis:
            covered_content.append("入院诊断")
        elif has_diagnosis:
            covered_content.append("诊断列表（可推导入院诊断）")
        else:
            missing_content.append("入院诊断")

        # 检查出院诊断
        if mr.discharge_diagnosis:
            covered_content.append("出院诊断")
        elif has_diagnosis:
            covered_content.append("诊断列表（可推导出院诊断）")
        else:
            missing_content.append("出院诊断")

        # 主要诊断必须有ICD编码或名称
        primary_diag = mr.get_primary_diagnosis()
        if primary_diag:
            covered_content.append(f"主要诊断: {primary_diag.name}")
        else:
            missing_content.append("主要诊断")

        coverage_rate = len(covered_content) / (len(covered_content) + len(missing_content)) if (len(covered_content) + len(missing_content)) > 0 else 0

        if coverage_rate >= 1.0:
            level = CoverageLevel.FULL
        elif coverage_rate > 0:
            level = CoverageLevel.PARTIAL
        else:
            level = CoverageLevel.MISSING

        return CoverageItem(
            rule_id="COV002",
            category=ComplianceCategory.DIAGNOSIS,
            title="诊断信息完整性",
            description="检查诊断信息的完整性和准确性",
            coverage_level=level,
            coverage_rate=coverage_rate,
            evidence=[f"已记录: {', '.join(covered_content)}"] if covered_content else [],
            missing_reasons=[f"缺失: {', '.join(missing_content)}"] if missing_content else [],
            suggestions=["补充完整诊断信息，包括主要诊断和其他诊断"] if missing_content else [],
        )

    def _check_treatment_coverage(self, mr: MedicalRecord) -> CoverageItem:
        """检查治疗/手术覆盖"""
        field_map = self.COMPLIANCE_FIELD_MAP["treatment"]
        evidence = []
        missing_reasons = []

        if mr.surgeries and len(mr.surgeries) > 0:
            evidence.append(f"手术记录: {len(mr.surgeries)}项")
            for surgery in mr.surgeries:
                evidence.append(f"  - {surgery.name} ({surgery.surgery_date})")
            coverage_rate = 1.0
            level = CoverageLevel.FULL
        else:
            evidence.append("无手术记录（可能为非手术患者）")
            coverage_rate = 0.5  # 不确定是缺失还是本来就没有
            level = CoverageLevel.NOT_APPLICABLE

        return CoverageItem(
            rule_id="COV003",
            category=ComplianceCategory.TREATMENT,
            title="手术/治疗记录",
            description="检查手术或有创治疗的记录完整性",
            coverage_level=level,
            coverage_rate=coverage_rate,
            evidence=evidence,
            missing_reasons=missing_reasons,
            suggestions=["如有手术，应补充手术记录"] if not mr.surgeries else [],
        )

    def _check_medication_coverage(self, mr: MedicalRecord) -> CoverageItem:
        """检查用药覆盖"""
        evidence = []
        missing_reasons = []

        if mr.medications and len(mr.medications) > 0:
            evidence.append(f"用药记录: {len(mr.medications)}项")
            for med in mr.medications[:5]:  # 最多显示5个
                evidence.append(f"  - {med.name} {med.dosage} {med.route} {med.frequency}")
            if len(mr.medications) > 5:
                evidence.append(f"  ... 共{len(mr.medications)}项用药")
            coverage_rate = 1.0
            level = CoverageLevel.FULL
        else:
            evidence.append("无用药记录")
            coverage_rate = 0.5
            level = CoverageLevel.NOT_APPLICABLE

        return CoverageItem(
            rule_id="COV004",
            category=ComplianceCategory.MEDICATION,
            title="用药记录完整性",
            description="检查用药医嘱和执行的完整性",
            coverage_level=level,
            coverage_rate=coverage_rate,
            evidence=evidence,
            missing_reasons=missing_reasons,
            suggestions=[],
        )

    def _check_consent_coverage(self, mr: MedicalRecord) -> CoverageItem:
        """检查知情同意覆盖"""
        field_map = self.COMPLIANCE_FIELD_MAP["consent"]
        evidence = []
        missing_reasons = []
        suggestions = []

        # 检查是否有手术（需要知情同意）
        has_surgeries = mr.surgeries and len(mr.surgeries) > 0

        # 检查知情同意相关关键词
        consent_keywords = ["知情同意", "同意书", "委托书", "授权"]
        has_consent_mention = False

        # 检查各种文本字段
        text_fields = [mr.raw_text, mr.admission_note, mr.discharge_note]
        for field in text_fields:
            if field:
                for kw in consent_keywords:
                    if kw in field:
                        has_consent_mention = True
                        evidence.append(f"在文本中发现: {kw}")
                        break

        # 检查progress_notes
        for note in mr.progress_notes:
            for kw in consent_keywords:
                if kw in note.content:
                    has_consent_mention = True
                    evidence.append(f"在病程记录中发现: {kw}")

        if has_surgeries and not has_consent_mention:
            missing_reasons.append("存在手术记录但未发现知情同意相关内容")
            suggestions.append("补充手术知情同意书")
            coverage_rate = 0.3
            level = CoverageLevel.PARTIAL
        elif has_consent_mention:
            coverage_rate = 0.8
            level = CoverageLevel.PARTIAL
            evidence.append("发现知情同意相关记录")
        else:
            coverage_rate = 0.5
            level = CoverageLevel.NOT_APPLICABLE
            evidence.append("未发现特殊检查/手术，可能不需要知情同意")

        return CoverageItem(
            rule_id="COV005",
            category=ComplianceCategory.CONSENT,
            title="知情同意书完整性",
            description="检查各类知情同意书的签署情况",
            coverage_level=level,
            coverage_rate=coverage_rate,
            evidence=evidence,
            missing_reasons=missing_reasons,
            suggestions=suggestions,
        )

    def _check_nursing_coverage(self, mr: MedicalRecord) -> CoverageItem:
        """检查护理记录覆盖"""
        evidence = []
        missing_reasons = []

        # 检查是否有护理相关关键词
        nursing_keywords = ["护理", "体温", "血压", "脉搏", "呼吸", "护理记录"]
        has_nursing = False

        if mr.physical_examination:
            has_nursing = True
            evidence.append("存在体格检查记录")
            if mr.physical_examination.temperature:
                evidence.append(f"体温: {mr.physical_examination.temperature}℃")
            if mr.physical_examination.pulse:
                evidence.append(f"脉搏: {mr.physical_examination.pulse}次/分")
            if mr.physical_examination.blood_pressure_systolic:
                evidence.append(f"血压: {mr.physical_examination.blood_pressure_systolic}/{mr.physical_examination.blood_pressure_diastolic}mmHg")

        for note in mr.progress_notes:
            for kw in nursing_keywords:
                if kw in note.content:
                    has_nursing = True
                    evidence.append(f"病程记录中发现: {kw}")
                    break

        if has_nursing:
            coverage_rate = 0.8
            level = CoverageLevel.PARTIAL
        else:
            coverage_rate = 0.5
            level = CoverageLevel.NOT_APPLICABLE
            evidence.append("未发现明显护理记录")

        return CoverageItem(
            rule_id="COV006",
            category=ComplianceCategory.NURSING,
            title="护理文书完整性",
            description="检查护理记录的完整性",
            coverage_level=level,
            coverage_rate=coverage_rate,
            evidence=evidence,
            missing_reasons=missing_reasons,
            suggestions=[],
        )

    def _check_lab_result_coverage(self, mr: MedicalRecord) -> CoverageItem:
        """检查检验结果覆盖"""
        evidence = []
        missing_reasons = []

        if mr.lab_results and len(mr.lab_results) > 0:
            evidence.append(f"检验记录: {len(mr.lab_results)}项")
            for lab in mr.lab_results[:5]:
                abnormal_marker = " [异常]" if lab.is_abnormal else ""
                evidence.append(f"  - {lab.test_name}: {lab.value} {lab.unit or ''}{abnormal_marker}")
            if len(mr.lab_results) > 5:
                evidence.append(f"  ... 共{len(mr.lab_results)}项检验")
            coverage_rate = 1.0
            level = CoverageLevel.FULL
        else:
            coverage_rate = 0.5
            level = CoverageLevel.NOT_APPLICABLE
            evidence.append("未发现检验记录")

        return CoverageItem(
            rule_id="COV007",
            category=ComplianceCategory.LAB_RESULT,
            title="检验结果完整性",
            description="检查检验结果的完整性和异常标注",
            coverage_level=level,
            coverage_rate=coverage_rate,
            evidence=evidence,
            missing_reasons=missing_reasons,
            suggestions=[],
        )

    def _check_vital_signs_coverage(self, mr: MedicalRecord) -> CoverageItem:
        """检查生命体征覆盖"""
        evidence = []
        missing_reasons = []

        if mr.physical_examination:
            pe = mr.physical_examination
            if pe.temperature is not None:
                evidence.append(f"体温: {pe.temperature}℃")
            if pe.pulse is not None:
                evidence.append(f"脉搏: {pe.pulse}次/分")
            if pe.respiration is not None:
                evidence.append(f"呼吸: {pe.respiration}次/分")
            if pe.blood_pressure_systolic is not None:
                evidence.append(f"血压: {pe.blood_pressure_systolic}/{pe.blood_pressure_diastolic}mmHg")

            if len(evidence) >= 3:
                coverage_rate = 1.0
                level = CoverageLevel.FULL
            elif len(evidence) > 0:
                coverage_rate = len(evidence) / 4  # 4项基本生命体征
                level = CoverageLevel.PARTIAL
            else:
                coverage_rate = 0
                level = CoverageLevel.MISSING
        else:
            coverage_rate = 0
            level = CoverageLevel.MISSING
            missing_reasons.append("缺少体格检查记录")

        return CoverageItem(
            rule_id="COV008",
            category=ComplianceCategory.VITAL_SIGNS,
            title="生命体征记录",
            description="检查基本生命体征的记录",
            coverage_level=level,
            coverage_rate=coverage_rate,
            evidence=evidence,
            missing_reasons=missing_reasons,
            suggestions=["补充完整生命体征记录"] if missing_reasons else [],
        )

    def _check_progress_note_coverage(self, mr: MedicalRecord) -> CoverageItem:
        """检查病程记录覆盖"""
        evidence = []
        missing_reasons = []

        if mr.progress_notes and len(mr.progress_notes) > 0:
            evidence.append(f"病程记录: {len(mr.progress_notes)}条")
            note_types = set(note.note_type for note in mr.progress_notes)
            evidence.append(f"记录类型: {', '.join(note_types)}")

            # 检查是否有日常病程
            daily_notes = [n for n in mr.progress_notes if "日常" in n.note_type or "病程" in n.note_type]
            if daily_notes:
                evidence.append(f"日常病程记录: {len(daily_notes)}条")

            coverage_rate = min(1.0, len(mr.progress_notes) / 3)  # 假设至少3条病程记录
            level = CoverageLevel.FULL if coverage_rate >= 0.7 else CoverageLevel.PARTIAL
        else:
            coverage_rate = 0
            level = CoverageLevel.MISSING
            missing_reasons.append("缺少病程记录")

        return CoverageItem(
            rule_id="COV009",
            category=ComplianceCategory.PROGRESS_NOTE,
            title="病程记录完整性",
            description="检查病程记录的完整性和及时性",
            coverage_level=level,
            coverage_rate=coverage_rate,
            evidence=evidence,
            missing_reasons=missing_reasons,
            suggestions=["补充病程记录"] if missing_reasons else [],
        )

    def _check_discharge_coverage(self, mr: MedicalRecord) -> CoverageItem:
        """检查出院记录覆盖"""
        field_map = self.COMPLIANCE_FIELD_MAP["discharge"]
        evidence = []
        missing_reasons = []

        if mr.discharge_date:
            evidence.append(f"出院日期: {mr.discharge_date.strftime('%Y-%m-%d')}")
        else:
            missing_reasons.append("出院日期")

        if mr.discharge_note:
            evidence.append("存在出院小结")
        else:
            missing_reasons.append("出院小结")

        if mr.hospitalization_days:
            evidence.append(f"住院天数: {mr.hospitalization_days}天")

        coverage_rate = 1.0 - (len(missing_reasons) / 2) if len(missing_reasons) <= 2 else 0.3

        if coverage_rate >= 1.0:
            level = CoverageLevel.FULL
        elif coverage_rate > 0:
            level = CoverageLevel.PARTIAL
        else:
            level = CoverageLevel.MISSING

        return CoverageItem(
            rule_id="COV010",
            category=ComplianceCategory.DISCHARGE,
            title="出院记录完整性",
            description="检查出院小结和离院相关记录的完整性",
            coverage_level=level,
            coverage_rate=coverage_rate,
            evidence=evidence,
            missing_reasons=missing_reasons,
            suggestions=["补充出院记录"] if missing_reasons else [],
        )

    def _check_rules_coverage(self, mr: MedicalRecord) -> List[CoverageItem]:
        """基于合规规则检查覆盖情况"""
        items = []
        all_rules = self._get_all_rules()

        # 将病历转换为文本用于规则匹配
        text_parts = []
        if mr.raw_text:
            text_parts.append(mr.raw_text)
        if mr.admission_note:
            text_parts.append(mr.admission_note)
        if mr.discharge_note:
            text_parts.append(mr.discharge_note)
        if mr.chief_complaint:
            text_parts.append(mr.chief_complaint)
        if mr.history_present_illness:
            text_parts.append(mr.history_present_illness)

        for note in mr.progress_notes:
            text_parts.append(note.content)
        text = "\n".join(text_parts)

        # 匹配相关规则
        matched = self.rule_matcher.match_rules(text, min_score=0.2)

        for rule in all_rules:
            rule_id = rule.get("id", "")

            # 检查该规则是否被匹配
            is_covered = any(m.rule_id == rule_id for m in matched)

            if is_covered:
                level = CoverageLevel.FULL
                coverage_rate = 1.0
                evidence = [f"病历内容涉及: {rule.get('title', '')}"]
                missing_reasons = []
            else:
                # 根据规则类型和病历内容判断是否应该覆盖
                level, coverage_rate, evidence, missing_reasons = self._assess_rule_coverage(
                    rule, mr, text
                )

            item = CoverageItem(
                rule_id=rule_id,
                category=self._get_rule_category(rule),
                title=rule.get("title", ""),
                description=rule.get("description", ""),
                coverage_level=level,
                coverage_rate=coverage_rate,
                evidence=evidence,
                missing_reasons=missing_reasons,
                suggestions=self._generate_suggestions(rule, level),
            )
            items.append(item)

        return items

    def _assess_rule_coverage(self, rule: Dict, mr: MedicalRecord,
                              text: str) -> tuple:
        """评估单条规则的覆盖情况"""
        rule_id = rule.get("id", "")
        level = CoverageLevel.NOT_APPLICABLE
        coverage_rate = 0.0
        evidence = []
        missing_reasons = []

        # 根据规则ID进行特定检查
        if rule_id == "ACC002":  # 病历书写基本规范
            if mr.progress_notes and len(mr.progress_notes) > 0:
                level = CoverageLevel.FULL
                coverage_rate = 1.0
                evidence.append("有病程记录")
            else:
                level = CoverageLevel.MISSING
                coverage_rate = 0.0
                missing_reasons.append("缺少病程记录")

        elif rule_id == "ACC004":  # 手术安全核查
            if mr.surgeries and len(mr.surgeries) > 0:
                if "手术安全核查" in text or "Time-out" in text:
                    level = CoverageLevel.FULL
                    coverage_rate = 1.0
                    evidence.append("发现手术安全核查记录")
                else:
                    level = CoverageLevel.PARTIAL
                    coverage_rate = 0.5
                    missing_reasons.append("存在手术但未发现安全核查记录")
            else:
                level = CoverageLevel.NOT_APPLICABLE
                coverage_rate = 1.0
                evidence.append("无手术记录")

        elif rule_id == "ACC005":  # 危急值管理
            if "危急值" in text:
                level = CoverageLevel.FULL
                coverage_rate = 1.0
                evidence.append("发现危急值相关记录")
            else:
                level = CoverageLevel.NOT_APPLICABLE
                coverage_rate = 1.0
                evidence.append("未发现危急值")

        elif rule_id == "ACC008":  # 输血
            if mr.raw_text and "输血" in mr.raw_text:
                if "输血前检查" in text or "乙肝" in text:
                    level = CoverageLevel.FULL
                    coverage_rate = 1.0
                    evidence.append("发现输血前检查记录")
                else:
                    level = CoverageLevel.PARTIAL
                    coverage_rate = 0.5
                    missing_reasons.append("存在输血但未发现完整输血前检查")
            else:
                level = CoverageLevel.NOT_APPLICABLE
                coverage_rate = 1.0
                evidence.append("无输血记录")

        elif rule_id == "MCR001":  # 病历内容客观性
            if mr.raw_text and len(mr.raw_text) > 100:
                level = CoverageLevel.FULL
                coverage_rate = 1.0
                evidence.append(f"病历文本长度: {len(mr.raw_text)}字符")
            else:
                level = CoverageLevel.PARTIAL
                coverage_rate = 0.5
                missing_reasons.append("病历内容过少")

        elif rule_id == "MCR002":  # 病历时效性
            if mr.admission_date and mr.record_date:
                level = CoverageLevel.FULL
                coverage_rate = 1.0
                evidence.append("有时间戳记录")
            else:
                level = CoverageLevel.PARTIAL
                coverage_rate = 0.5
                missing_reasons.append("时间记录不完整")

        elif rule_id == "MCR005":  # 知情同意
            consent_keywords = ["知情同意", "同意书", "委托书", "授权"]
            has_consent = any(kw in text for kw in consent_keywords)
            if mr.surgeries and len(mr.surgeries) > 0:
                if has_consent:
                    level = CoverageLevel.FULL
                    coverage_rate = 1.0
                    evidence.append("发现知情同意记录")
                else:
                    level = CoverageLevel.MISSING
                    coverage_rate = 0.0
                    missing_reasons.append("有手术但无知情同意记录")
            else:
                level = CoverageLevel.NOT_APPLICABLE
                coverage_rate = 1.0
                evidence.append("无手术/特殊操作")

        elif rule_id == "MCR006":  # 医保费用合规
            if mr.medications and len(mr.medications) > 0:
                level = CoverageLevel.FULL
                coverage_rate = 1.0
                evidence.append(f"有用药记录: {len(mr.medications)}项")
            else:
                level = CoverageLevel.NOT_APPLICABLE
                coverage_rate = 1.0
                evidence.append("无用药记录")

        else:
            # 默认处理
            level = CoverageLevel.PARTIAL
            coverage_rate = 0.5
            evidence.append("规则需要人工审核")

        return level, coverage_rate, evidence, missing_reasons

    def _get_rule_category(self, rule: Dict) -> ComplianceCategory:
        """获取规则对应的合规类别"""
        rule_id = rule.get("id", "")
        title = rule.get("title", "").lower()
        category = rule.get("category", "").lower()

        if "诊断" in title or "诊断" in category:
            return ComplianceCategory.DIAGNOSIS
        elif "手术" in title or "手术" in category:
            return ComplianceCategory.TREATMENT
        elif "用药" in title or "药" in category:
            return ComplianceCategory.MEDICATION
        elif "知情" in title or "同意" in title:
            return ComplianceCategory.CONSENT
        elif "护理" in title or "护理" in category:
            return ComplianceCategory.NURSING
        elif "检验" in title or "检验" in category:
            return ComplianceCategory.LAB_RESULT
        elif "生命体征" in title or "体征" in category:
            return ComplianceCategory.VITAL_SIGNS
        elif "病程" in title or "病程" in category:
            return ComplianceCategory.PROGRESS_NOTE
        elif "出院" in title or "出院" in category:
            return ComplianceCategory.DISCHARGE
        else:
            return ComplianceCategory.BASIC_INFO

    def _generate_suggestions(self, rule: Dict, level: CoverageLevel) -> List[str]:
        """生成改进建议"""
        suggestions = []

        if level == CoverageLevel.MISSING:
            suggestions.append(f"补充: {rule.get('title', '相关记录')}")
            for issue in rule.get("common_issues", [])[:2]:
                suggestions.append(f"常见问题: {issue}")
        elif level == CoverageLevel.PARTIAL:
            suggestions.append("建议完善相关记录")
            suggestions.append(f"法规依据: {rule.get('legal_basis', '参见相关规定')}")

        return suggestions

    def check_coverage(self, mr: MedicalRecord) -> CoverageResult:
        """
        检查病历的合规覆盖率

        Args:
            mr: 医疗记录对象

        Returns:
            覆盖率检查结果
        """
        # 执行各维度检查
        items = []

        # 基本信息
        items.append(self._check_basic_info_coverage(mr))
        # 诊断
        items.append(self._check_diagnosis_coverage(mr))
        # 治疗/手术
        items.append(self._check_treatment_coverage(mr))
        # 用药
        items.append(self._check_medication_coverage(mr))
        # 知情同意
        items.append(self._check_consent_coverage(mr))
        # 护理
        items.append(self._check_nursing_coverage(mr))
        # 检验结果
        items.append(self._check_lab_result_coverage(mr))
        # 生命体征
        items.append(self._check_vital_signs_coverage(mr))
        # 病程记录
        items.append(self._check_progress_note_coverage(mr))
        # 出院记录
        items.append(self._check_discharge_coverage(mr))

        # 基于规则的检查
        rule_items = self._check_rules_coverage(mr)
        items.extend(rule_items)

        # 计算各类别覆盖率
        category_map: Dict[ComplianceCategory, List[CoverageItem]] = {}
        for item in items:
            if item.category not in category_map:
                category_map[item.category] = []
            category_map[item.category].append(item)

        category_coverages = []
        for cat, cat_items in category_map.items():
            total = len(cat_items)
            covered = sum(1 for i in cat_items if i.coverage_level == CoverageLevel.FULL)
            partial = sum(1 for i in cat_items if i.coverage_level == CoverageLevel.PARTIAL)
            rate = (covered + partial * 0.5) / total if total > 0 else 0

            category_coverages.append(CategoryCoverage(
                category=cat,
                category_name=cat.value,
                total_items=total,
                covered_items=covered,
                coverage_rate=rate,
                items=cat_items,
            ))

        # 按覆盖率降序排列
        category_coverages.sort(key=lambda x: x.coverage_rate)

        # 统计
        total_rules = len(items)
        covered_rules = sum(1 for i in items if i.coverage_level == CoverageLevel.FULL)
        partial_rules = sum(1 for i in items if i.coverage_level == CoverageLevel.PARTIAL)
        missing_rules = sum(1 for i in items if i.coverage_level == CoverageLevel.MISSING)

        overall_rate = (covered_rules + partial_rules * 0.5) / total_rules if total_rules > 0 else 0

        # 高风险和中风险缺失项
        high_risk_missing = [
            i for i in items
            if i.coverage_level == CoverageLevel.MISSING and i.rule_id in self.HIGH_RISK_RULES
        ]
        medium_risk_missing = [
            i for i in items
            if i.coverage_level == CoverageLevel.MISSING and i.rule_id in self.MEDIUM_RISK_RULES
        ]

        return CoverageResult(
            medical_record_id=mr.patient_id,
            overall_coverage_rate=overall_rate,
            total_rules=total_rules,
            covered_rules=covered_rules,
            partial_rules=partial_rules,
            missing_rules=missing_rules,
            category_coverages=category_coverages,
            items=items,
            high_risk_missing=high_risk_missing,
            medium_risk_missing=medium_risk_missing,
        )


# 全局单例
_default_checker: Optional[CoverageChecker] = None


def get_coverage_checker() -> CoverageChecker:
    """获取全局覆盖率检查器单例"""
    global _default_checker
    if _default_checker is None:
        _default_checker = CoverageChecker()
    return _default_checker