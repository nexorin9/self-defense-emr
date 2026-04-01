"""
合规覆盖率模块测试
"""
import pytest
from datetime import datetime
from unittest.mock import Mock, patch

from models.medical_record import (
    MedicalRecord, Diagnosis, Surgery, Medication, Procedure,
    LabResult, PhysicalExamination, ProgressNote, DiagnosisType
)
from compliance.coverage_checker import (
    CoverageChecker, CoverageResult, CoverageItem, CoverageLevel,
    ComplianceCategory
)
from compliance.coverage_metrics import (
    CoverageMetricsCalculator, CoverageMetrics, CoverageDimension, DimensionScore
)
from compliance.missing_detector import (
    MissingDetector, MissingItem, MissingSeverity
)
from compliance.coverage_report import CoverageReportGenerator


class TestCoverageChecker:
    """覆盖率检查器测试"""

    @pytest.fixture
    def sample_medical_record(self) -> MedicalRecord:
        """创建示例病历"""
        mr = MedicalRecord()
        mr.patient_id = "P001"
        mr.patient_name = "张三"
        mr.gender = "男"
        mr.age = 55
        mr.age_unit = "岁"
        mr.admission_date = datetime(2024, 1, 15)
        mr.discharge_date = datetime(2024, 1, 22)
        mr.hospitalization_days = 7
        mr.department = "心内科"

        # 诊断
        diag = Diagnosis(
            name="急性心肌梗死",
            code="I21.9",
            diagnosis_type=DiagnosisType.PRIMARY
        )
        mr.diagnoses.append(diag)

        # 手术
        surgery = Surgery(
            name="冠状动脉支架植入术",
            code="36.06",
            surgery_date=datetime(2024, 1, 16)
        )
        mr.surgeries.append(surgery)

        # 用药
        med = Medication(
            name="阿司匹林",
            dosage="100mg",
            route="口服",
            frequency="每日一次"
        )
        mr.medications.append(med)

        # 检验结果
        lab = LabResult(
            test_name="肌钙蛋白",
            value="0.8",
            unit="ng/mL",
            is_abnormal=True
        )
        mr.lab_results.append(lab)

        # 体格检查
        mr.physical_examination = PhysicalExamination(
            temperature=36.8,
            pulse=78,
            respiration=18,
            blood_pressure_systolic=130,
            blood_pressure_diastolic=85
        )

        # 病程记录
        note1 = ProgressNote(
            note_type="日常病程",
            content="患者胸闷症状缓解，生命体征平稳，继续当前治疗方案。",
            author="李医生"
        )
        note2 = ProgressNote(
            note_type="日常病程",
            content="患者一般情况可，无胸闷胸痛，心肺无异常。",
            author="李医生"
        )
        note3 = ProgressNote(
            note_type="日常病程",
            content="患者恢复良好，准予明日出院。",
            author="李医生"
        )
        mr.progress_notes.append(note1)
        mr.progress_notes.append(note2)
        mr.progress_notes.append(note3)

        mr.admission_diagnosis = "急性心肌梗死"
        mr.discharge_diagnosis = "急性心肌梗死"

        mr.raw_text = """
        主诉：胸闷、胸痛2小时
        现病史：患者于2小时前无明显诱因出现胸闷、胸痛，呈压榨样，伴大汗淋漓
        既往史：高血压病史10年，糖尿病史5年
        个人史：吸烟20年，已戒5年
        家族史：父亲有冠心病史

        入院后行急诊PCI，冠状动脉造影示左前降支中段狭窄95%，置入支架1枚
        术后患者胸闷缓解，生命体征平稳

        手术知情同意书已签署
        """

        return mr

    @pytest.fixture
    def minimal_medical_record(self) -> MedicalRecord:
        """创建最小病历"""
        mr = MedicalRecord()
        mr.patient_id = "P002"
        mr.patient_name = "李四"
        return mr

    def test_check_basic_info_coverage(self, sample_medical_record):
        """测试基本信息覆盖率检查"""
        checker = CoverageChecker()
        item = checker._check_basic_info_coverage(sample_medical_record)

        assert item.rule_id == "COV001"
        assert item.category == ComplianceCategory.BASIC_INFO
        assert item.coverage_level in [CoverageLevel.FULL, CoverageLevel.PARTIAL, CoverageLevel.MISSING]

    def test_check_diagnosis_coverage(self, sample_medical_record):
        """测试诊断覆盖率检查"""
        checker = CoverageChecker()
        item = checker._check_diagnosis_coverage(sample_medical_record)

        assert item.rule_id == "COV002"
        assert item.category == ComplianceCategory.DIAGNOSIS
        assert item.coverage_level == CoverageLevel.FULL
        assert item.coverage_rate >= 0.5

    def test_check_treatment_coverage_with_surgery(self, sample_medical_record):
        """测试治疗覆盖率检查（有手术）"""
        checker = CoverageChecker()
        item = checker._check_treatment_coverage(sample_medical_record)

        assert item.rule_id == "COV003"
        assert item.category == ComplianceCategory.TREATMENT
        assert item.coverage_level == CoverageLevel.FULL

    def test_check_treatment_coverage_without_surgery(self, minimal_medical_record):
        """测试治疗覆盖率检查（无手术）"""
        checker = CoverageChecker()
        item = checker._check_treatment_coverage(minimal_medical_record)

        assert item.coverage_level == CoverageLevel.NOT_APPLICABLE

    def test_check_consent_coverage(self, sample_medical_record):
        """测试知情同意覆盖率检查"""
        checker = CoverageChecker()
        item = checker._check_consent_coverage(sample_medical_record)

        assert item.rule_id == "COV005"
        assert item.category == ComplianceCategory.CONSENT

    def test_check_progress_note_coverage(self, sample_medical_record):
        """测试病程记录覆盖率检查"""
        checker = CoverageChecker()
        item = checker._check_progress_note_coverage(sample_medical_record)

        assert item.rule_id == "COV009"
        assert item.category == ComplianceCategory.PROGRESS_NOTE
        assert item.coverage_level == CoverageLevel.FULL

    def test_check_progress_note_coverage_missing(self, minimal_medical_record):
        """测试病程记录缺失"""
        checker = CoverageChecker()
        item = checker._check_progress_note_coverage(minimal_medical_record)

        assert item.coverage_level == CoverageLevel.MISSING
        assert len(item.missing_reasons) > 0

    def test_check_coverage_full_record(self, sample_medical_record):
        """测试完整病历覆盖率检查"""
        checker = CoverageChecker()
        result = checker.check_coverage(sample_medical_record)

        assert isinstance(result, CoverageResult)
        assert result.total_rules > 0
        assert result.overall_coverage_rate >= 0
        assert result.overall_coverage_rate <= 1
        assert len(result.category_coverages) > 0

    def test_check_coverage_minimal_record(self, minimal_medical_record):
        """测试最小病历覆盖率检查"""
        checker = CoverageChecker()
        result = checker.check_coverage(minimal_medical_record)

        assert result.overall_coverage_rate < 1.0
        assert result.missing_rules > 0


class TestCoverageMetrics:
    """覆盖率指标测试"""

    @pytest.fixture
    def sample_coverage_result(self) -> CoverageResult:
        """创建示例覆盖率结果"""
        return CoverageResult(
            medical_record_id="P001",
            overall_coverage_rate=0.75,
            total_rules=20,
            covered_rules=12,
            partial_rules=4,
            missing_rules=4,
            category_coverages=[],
            items=[
                CoverageItem(
                    rule_id="TEST001",
                    category=ComplianceCategory.BASIC_INFO,
                    title="测试项",
                    description="测试描述",
                    coverage_level=CoverageLevel.FULL,
                    coverage_rate=1.0,
                    evidence=["证据1"],
                    missing_reasons=[],
                    suggestions=[]
                )
            ],
            high_risk_missing=[],
            medium_risk_missing=[]
        )

    def test_calculate_completeness(self, sample_coverage_result):
        """测试完整性维度计算"""
        calculator = CoverageMetricsCalculator(sample_coverage_result)
        score = calculator.calculate_completeness()

        assert isinstance(score, DimensionScore)
        assert score.dimension == CoverageDimension.COMPLETENESS
        assert score.score >= 0
        assert score.score <= 1

    def test_calculate_consistency(self, sample_coverage_result):
        """测试一致性维度计算"""
        calculator = CoverageMetricsCalculator(sample_coverage_result)
        score = calculator.calculate_consistency()

        assert isinstance(score, DimensionScore)
        assert score.dimension == CoverageDimension.CONSISTENCY

    def test_calculate_compliance(self, sample_coverage_result):
        """测试合规性维度计算"""
        calculator = CoverageMetricsCalculator(sample_coverage_result)
        score = calculator.calculate_compliance()

        assert isinstance(score, DimensionScore)
        assert score.dimension == CoverageDimension.COMPLIANCE

    def test_calculate_all_metrics(self, sample_coverage_result):
        """测试所有指标计算"""
        calculator = CoverageMetricsCalculator(sample_coverage_result)
        metrics = calculator.calculate_all()

        assert isinstance(metrics, CoverageMetrics)
        assert metrics.overall_score >= 0
        assert metrics.overall_score <= 1
        assert len(metrics.dimension_scores) == 5  # 5个维度
        assert len(metrics.critical_gaps) >= 0
        assert len(metrics.recommendations) >= 0


class TestMissingDetector:
    """缺失项检测器测试"""

    @pytest.fixture
    def sample_medical_record(self) -> MedicalRecord:
        """创建示例病历"""
        mr = MedicalRecord()
        mr.patient_id = "P001"
        mr.patient_name = "王五"
        mr.gender = "女"
        mr.age = 60
        mr.admission_date = datetime(2024, 1, 10)

        # 手术
        surgery = Surgery(
            name="腹腔镜胆囊切除术",
            code="51.23",
            surgery_date=datetime(2024, 1, 12)
        )
        mr.surgeries.append(surgery)

        mr.raw_text = """
        患者因胆囊结石伴胆囊炎入院
        入院后完善检查，行腹腔镜胆囊切除术
        手术顺利，术后恢复良好
        """

        return mr

    def test_detect_missing_consent(self, sample_medical_record):
        """测试检测缺失知情同意"""
        detector = MissingDetector()
        items = detector.detect_missing_items(sample_medical_record)

        # 应该检测到手术知情同意缺失
        consent_missing = any(
            item.item_id == "surgery_consent" for item in items
        )
        assert consent_missing

    def test_detect_missing_progress_note(self, sample_medical_record):
        """测试检测缺失病程记录"""
        detector = MissingDetector()
        items = detector.detect_missing_items(sample_medical_record)

        # 应该有缺失项
        assert len(items) > 0

    def test_get_missing_by_severity(self):
        """测试按严重程度分组"""
        detector = MissingDetector()
        items = [
            MissingItem(
                item_id="test1",
                category=ComplianceCategory.BASIC_INFO,
                severity=MissingSeverity.CRITICAL,
                title="测试1",
                description="测试",
                legal_basis="无",
                evidence_required=[],
                suggestions=[],
                priority=1
            ),
            MissingItem(
                item_id="test2",
                category=ComplianceCategory.DIAGNOSIS,
                severity=MissingSeverity.LOW,
                title="测试2",
                description="测试",
                legal_basis="无",
                evidence_required=[],
                suggestions=[],
                priority=4
            )
        ]

        grouped = detector.get_missing_by_severity(items)
        assert MissingSeverity.CRITICAL in grouped
        assert MissingSeverity.LOW in grouped
        assert len(grouped[MissingSeverity.CRITICAL]) == 1
        assert len(grouped[MissingSeverity.LOW]) == 1

    def test_generate_remediation_plan(self):
        """测试生成修复计划"""
        detector = MissingDetector()
        items = [
            MissingItem(
                item_id="test1",
                category=ComplianceCategory.BASIC_INFO,
                severity=MissingSeverity.CRITICAL,
                title="测试项",
                description="测试描述",
                legal_basis="《病历书写基本规范》",
                evidence_required=["证据1", "证据2"],
                suggestions=["建议1", "建议2"],
                priority=1
            )
        ]

        plan = detector.generate_remediation_plan(items)
        assert len(plan) == 1
        assert plan[0]["step"] == 1
        assert plan[0]["title"] == "测试项"


class TestCoverageReportGenerator:
    """覆盖率报告生成器测试"""

    @pytest.fixture
    def sample_report_data(self):
        """创建示例报告数据"""
        coverage_result = CoverageResult(
            medical_record_id="P001",
            overall_coverage_rate=0.75,
            total_rules=20,
            covered_rules=12,
            partial_rules=4,
            missing_rules=4,
            category_coverages=[],
            items=[],
            high_risk_missing=[],
            medium_risk_missing=[]
        )

        metrics = CoverageMetrics(
            overall_score=0.75,
            dimension_scores=[],
            critical_gaps=["高风险缺失1"],
            recommendations=["建议1", "建议2"]
        )

        missing_items = [
            MissingItem(
                item_id="test1",
                category=ComplianceCategory.BASIC_INFO,
                severity=MissingSeverity.HIGH,
                title="测试缺失项",
                description="测试描述",
                legal_basis="《病历书写基本规范》",
                evidence_required=["证据1"],
                suggestions=["建议1"],
                priority=1
            )
        ]

        return coverage_result, metrics, missing_items

    def test_generate_report(self, sample_report_data):
        """测试生成报告"""
        coverage_result, metrics, missing_items = sample_report_data

        generator = CoverageReportGenerator()
        report = generator.generate_report("P001", coverage_result, metrics, missing_items)

        assert report.medical_record_id == "P001"
        assert report.overall_score == 0.75
        assert len(report.missing_items) == 1
        assert len(report.recommendations) == 2

    def test_to_markdown(self, sample_report_data):
        """测试生成Markdown格式"""
        coverage_result, metrics, missing_items = sample_report_data

        generator = CoverageReportGenerator()
        report = generator.generate_report("P001", coverage_result, metrics, missing_items)

        markdown = generator.to_markdown(report)

        assert "# 病历合规覆盖率检查报告" in markdown
        assert "总体评估" in markdown
        assert "多维度评分" in markdown
        assert "缺失项清单" in markdown
        assert "测试缺失项" in markdown

    def test_to_dict(self, sample_report_data):
        """测试转换为字典"""
        coverage_result, metrics, missing_items = sample_report_data

        generator = CoverageReportGenerator()
        report = generator.generate_report("P001", coverage_result, metrics, missing_items)

        data = generator.to_dict(report)

        assert isinstance(data, dict)
        assert data["medical_record_id"] == "P001"
        assert data["overall_score"] == 0.75


if __name__ == "__main__":
    pytest.main([__file__, "-v"])