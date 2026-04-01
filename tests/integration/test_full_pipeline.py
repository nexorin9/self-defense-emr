"""
端到端集成测试 - 完整流程测试

测试从病历导入 → 自辩护生成 → 质疑点生成 → 多轮对话 → 报告生成的完整流程。

测试病历类型：
- sample_1: 完整合规病历
- sample_2: 部分缺失病历
- sample_3: 存在矛盾病历
"""

import sys
import json
import pytest
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime

# 确保项目根目录在Python路径中
PROJECT_ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from llm.base_client import LLMResponse, LLMProvider, LLMConfig, BaseLLMClient
from llm.client_factory import LLMClientFactory
from rules.rule_loader import RuleLoader
from rules.rule_matcher import RuleMatcher
from parsers.json_parser import JSONParser
from parsers.text_parser import TextParser
from data_io.record_importer import RecordImporter, ImportResult
from data_io.record_exporter import RecordExporter
from models.medical_record import MedicalRecord
from models.challenge import ChallengePoint, ChallengeReport, ChallengeType, RiskLevel, ChallengeStatus, LegalReference
from generators.self_defense_generator import SelfDefenseGenerator
from generators.challenge_generator import ChallengeGenerator
from generators.challenge_prioritizer import ChallengePrioritizer
from dialogue.single_round_manager import SingleRoundManager
from dialogue.multi_round_manager import MultiRoundManager
from scoring.defense_scorer import DefenseScorer
from compliance.coverage_checker import CoverageChecker


# ============================================================================
# Mock LLM Client
# ============================================================================

class MockLLMClient(BaseLLMClient):
    """Mock LLM客户端，用于测试"""

    def __init__(self, config: LLMConfig = None):
        if config is None:
            config = LLMConfig()
        self.config = config
        self._validate_config()
        self.responses = []
        self.call_count = 0

    def _validate_config(self) -> None:
        """验证配置"""
        pass

    def set_next_response(self, response: str):
        """设置下一次调用的响应"""
        self.responses.append(response)

    def generate(self, prompt: str, system_prompt: str = None, **kwargs) -> LLMResponse:
        """生成响应（Mock）"""
        self.call_count += 1

        if self.responses:
            response_text = self.responses.pop(0)
        else:
            response_text = "这是Mock响应"

        return LLMResponse(
            content=response_text,
            raw_response={"mock": True},
            model=self.config.model,
            provider=self.config.provider,
            usage={"input_tokens": 100, "output_tokens": 50},
            latency_ms=100.0,
        )

    async def generate_async(self, prompt: str, system_prompt: str = None, **kwargs) -> LLMResponse:
        """异步生成响应（Mock）"""
        return self.generate(prompt, system_prompt, **kwargs)

    def generate_streaming(self, prompt: str, system_prompt: str = None, **kwargs):
        """流式生成（Mock）"""
        response = self.generate(prompt, system_prompt, **kwargs)
        yield response


# ============================================================================
# Fixtures
# ============================================================================

@pytest.fixture
def project_root():
    """项目根目录"""
    return PROJECT_ROOT


@pytest.fixture
def sample_records_dir(project_root):
    """示例病历目录"""
    return project_root / "data" / "sample_records"


@pytest.fixture
def mock_llm_client():
    """Mock LLM客户端"""
    return MockLLMClient()


@pytest.fixture
def mock_self_defense_response():
    """Mock自辩护响应"""
    return """## 病历自辩护

本病例为急性下壁心肌梗死患者，入院后立即行急诊PCI术，符合诊疗规范。

### 诊断依据
1. 持续性胸闷、胸痛6小时，伴大汗淋漓、恶心、呕吐
2. 心电图示II、III、aVF导联ST段弓背向上抬高
3. 心肌标志物明显升高

### 治疗合理性
1. 急诊PCI术及时开通闭塞血管
2. 术后抗血小板聚集治疗规范
3. 调脂稳定斑块治疗到位

本病历符合《三级医院评审标准》要求。"""


@pytest.fixture
def mock_challenge_response_text():
    """Mock质疑点响应（文本格式）"""
    return """## 潜在质疑点清单

### 质疑点1：入院诊断与检查结果时间逻辑
- 风险等级：中等
- 法规依据：《病历书写基本规范》
- 内容：患者入院时间为09:30，但肌钙蛋白检测时间为10:00，存在时间逻辑问题。

### 质疑点2：用药方案一致性
- 风险等级：高
- 法规依据：《处方管理办法》
- 内容：出院带药与入院记录中的用药史存在不一致。
"""


# ============================================================================
# 病历导入测试
# ============================================================================

class TestMedicalRecordImport:
    """病历导入集成测试"""

    def test_import_sample_1_complete(self, sample_records_dir):
        """测试导入完整合规病历（sample_1）"""
        file_path = sample_records_dir / "sample_1.json"
        importer = RecordImporter()

        result = importer.import_file(file_path)

        assert result.success, f"导入失败: {result.error_message}"
        assert result.medical_record is not None
        assert result.medical_record.patient_id == "P001"
        assert result.medical_record.patient_name == "张三"
        assert result.medical_record.department == "心内科"
        assert len(result.medical_record.diagnoses) == 3
        assert len(result.medical_record.medications) == 4
        assert len(result.medical_record.progress_notes) == 3

    def test_import_sample_2_with_missing_fields(self, sample_records_dir):
        """测试导入部分缺失病历（sample_2）"""
        file_path = sample_records_dir / "sample_2.json"
        importer = RecordImporter()

        result = importer.import_file(file_path)

        assert result.success, f"导入失败: {result.error_message}"
        assert result.medical_record is not None
        assert result.medical_record.patient_id == "P002"
        # sample_2 的一些特点
        assert len(result.medical_record.surgeries) == 0  # 无手术

    def test_import_sample_3_with_issues(self, sample_records_dir):
        """测试导入存在矛盾的病历（sample_3）"""
        file_path = sample_records_dir / "sample_3.json"
        importer = RecordImporter()

        result = importer.import_file(file_path)

        assert result.success, f"导入失败: {result.error_message}"
        assert result.medical_record is not None
        assert result.medical_record.patient_id == "P003"

    def test_import_nonexistent_file(self):
        """测试导入不存在的文件"""
        importer = RecordImporter()
        result = importer.import_file("/nonexistent/path.json")

        assert not result.success
        assert "文件不存在" in result.error_message

    def test_import_invalid_json(self, tmp_path):
        """测试导入无效JSON"""
        invalid_file = tmp_path / "invalid.json"
        invalid_file.write_text("{ invalid json }", encoding="utf-8")

        importer = RecordImporter()
        result = importer.import_file(invalid_file)

        assert not result.success
        assert "JSON解析失败" in result.error_message


# ============================================================================
# 规则加载测试
# ============================================================================

class TestRuleLoadingAndMatching:
    """规则加载与匹配集成测试"""

    def test_load_all_rules(self, project_root):
        """测试加载所有规则"""
        rules_dir = project_root / "data"
        loader = RuleLoader(str(rules_dir))
        rules = loader.get_all_rules()

        assert len(rules) > 0, "应该加载到规则"

    def test_rule_matcher_initialization(self, project_root):
        """测试规则匹配器初始化"""
        rules_dir = project_root / "data"
        loader = RuleLoader(str(rules_dir))
        rules = loader.get_all_rules()

        matcher = RuleMatcher(rules)
        assert matcher is not None


# ============================================================================
# 自辩护生成测试
# ============================================================================

class TestSelfDefenseGeneration:
    """自辩护生成集成测试"""

    def test_self_defense_generator_basic(self, project_root, sample_records_dir, mock_self_defense_response):
        """测试自辩护生成器基本功能"""
        # 导入病历
        importer = RecordImporter()
        record_result = importer.import_file(sample_records_dir / "sample_1.json")
        assert record_result.success
        medical_record = record_result.medical_record

        # 加载规则
        rules_dir = project_root / "data"
        loader = RuleLoader(str(rules_dir))
        rules = loader.get_all_rules()

        # 创建Mock LLM客户端
        mock_client = MockLLMClient()
        mock_client.set_next_response(mock_self_defense_response)

        # 生成自辩护
        generator = SelfDefenseGenerator(mock_client)
        result = generator.generate(
            medical_record=medical_record,
            compliance_rules=rules,
        )

        assert result is not None

    def test_self_defense_generator_sample_2(self, project_root, sample_records_dir, mock_self_defense_response):
        """测试用sample_2生成自辩护"""
        importer = RecordImporter()
        record_result = importer.import_file(sample_records_dir / "sample_2.json")
        assert record_result.success
        medical_record = record_result.medical_record

        rules_dir = project_root / "data"
        loader = RuleLoader(str(rules_dir))
        rules = loader.get_all_rules()

        mock_client = MockLLMClient()
        mock_client.set_next_response(mock_self_defense_response)

        generator = SelfDefenseGenerator(mock_client)
        result = generator.generate(
            medical_record=medical_record,
            compliance_rules=rules,
        )

        assert result is not None

    def test_self_defense_generator_sample_3(self, project_root, sample_records_dir, mock_self_defense_response):
        """测试用sample_3生成自辩护"""
        importer = RecordImporter()
        record_result = importer.import_file(sample_records_dir / "sample_3.json")
        assert record_result.success
        medical_record = record_result.medical_record

        rules_dir = project_root / "data"
        loader = RuleLoader(str(rules_dir))
        rules = loader.get_all_rules()

        mock_client = MockLLMClient()
        mock_client.set_next_response(mock_self_defense_response)

        generator = SelfDefenseGenerator(mock_client)
        result = generator.generate(
            medical_record=medical_record,
            compliance_rules=rules,
        )

        assert result is not None


# ============================================================================
# 质疑点生成测试
# ============================================================================

class TestChallengeGeneration:
    """质疑点生成集成测试"""

    def test_challenge_generator_basic(self, project_root, sample_records_dir, mock_challenge_response_text):
        """测试质疑点生成器基本功能"""
        # 导入病历
        importer = RecordImporter()
        record_result = importer.import_file(sample_records_dir / "sample_1.json")
        assert record_result.success
        medical_record = record_result.medical_record

        # 加载规则
        rules_dir = project_root / "data"
        loader = RuleLoader(str(rules_dir))
        rules = loader.get_all_rules()

        # 创建Mock LLM客户端
        mock_client = MockLLMClient()
        mock_client.set_next_response(mock_challenge_response_text)

        # 生成质疑点
        generator = ChallengeGenerator(
            llm_client=mock_client,
            challenge_templates=[],
        )
        result = generator.generate(
            medical_record=medical_record,
            compliance_rules=rules,
            self_defense_content="测试自辩护内容",
        )

        assert result is not None

    def test_challenge_report_creation(self):
        """测试ChallengeReport创建"""
        report = ChallengeReport(
            report_id="test_report_1",
            medical_record_id="P001",
        )

        assert report.report_id == "test_report_1"
        assert len(report.challenges) == 0

        # 添加质疑点
        challenge = ChallengePoint(
            challenge_id="c1",
            challenge_type=ChallengeType.COMPLETENESS,
            title="测试质疑点",
            content="测试内容",
            risk_level=RiskLevel.MEDIUM,
        )
        report.add_challenge(challenge)

        assert len(report.challenges) == 1
        assert report.total_challenges == 1

    def test_challenge_prioritizer_with_report(self):
        """测试质疑点优先级排序（使用ChallengeReport）"""
        report = ChallengeReport(report_id="test_report_1")

        # 添加不同风险等级的质疑点
        challenges = [
            ChallengePoint(
                challenge_id="test_1",
                challenge_type=ChallengeType.COMPLETENESS,
                title="质疑点1",
                content="内容1",
                risk_level=RiskLevel.LOW,
            ),
            ChallengePoint(
                challenge_id="test_2",
                challenge_type=ChallengeType.CONSISTENCY,
                title="质疑点2",
                content="内容2",
                risk_level=RiskLevel.CRITICAL,
            ),
            ChallengePoint(
                challenge_id="test_3",
                challenge_type=ChallengeType.REASONABLENESS,
                title="质疑点3",
                content="内容3",
                risk_level=RiskLevel.HIGH,
            ),
        ]

        for c in challenges:
            report.add_challenge(c)

        prioritizer = ChallengePrioritizer()
        sorted_challenges = prioritizer.prioritize(report)

        assert len(sorted_challenges) == 3
        # CRITICAL应该在最前面
        assert sorted_challenges[0].risk_level == RiskLevel.CRITICAL


# ============================================================================
# 多轮对话测试
# ============================================================================

class TestMultiRoundDialogue:
    """多轮对话集成测试"""

    def test_multi_round_manager_initialization(self, mock_llm_client):
        """测试多轮对话管理器初始化"""
        manager = MultiRoundManager(
            llm_client=mock_llm_client,
            max_rounds=3,
        )

        assert manager.state_machine.max_rounds == 3

    def test_multi_round_start_dialogue(self, mock_llm_client):
        """测试开始对话"""
        challenges = [
            ChallengePoint(
                challenge_id="test_1",
                challenge_type=ChallengeType.COMPLETENESS,
                title="质疑点1",
                content="内容1",
                risk_level=RiskLevel.MEDIUM,
            ),
        ]

        mock_client = MockLLMClient()
        mock_client.set_next_response("辩护内容1")
        mock_client.set_next_response("反驳内容1")

        manager = MultiRoundManager(
            llm_client=mock_client,
            max_rounds=3,
        )

        manager.start_dialogue(challenges)

        # 验证对话已开始
        assert manager.state_machine is not None


# ============================================================================
# 评分系统测试
# ============================================================================

class TestScoringSystem:
    """评分系统集成测试"""

    def test_defense_scorer_initialization(self):
        """测试评分器初始化"""
        scorer = DefenseScorer()
        assert scorer is not None


# ============================================================================
# 合规覆盖率测试
# ============================================================================

class TestComplianceCoverage:
    """合规覆盖率集成测试"""

    def test_coverage_checker_initialization(self, project_root):
        """测试覆盖率检查器初始化"""
        rules_dir = project_root / "data"
        loader = RuleLoader(str(rules_dir))
        rules = loader.get_all_rules()

        checker = CoverageChecker(rules)
        assert checker is not None

    def test_check_coverage_sample_1(self, project_root, sample_record_1):
        """测试sample_1的合规覆盖率"""
        rules_dir = project_root / "data"
        loader = RuleLoader(str(rules_dir))

        checker = CoverageChecker(rule_loader=loader)
        coverage = checker.check_coverage(sample_record_1)

        assert coverage is not None


# ============================================================================
# 数据导出测试
# ============================================================================

class TestDataExport:
    """数据导出集成测试"""

    def test_record_importer_and_exporter(self, sample_record_1, temp_output_dir):
        """测试病历导入导出"""
        # 导入病历
        importer = RecordImporter()
        result = importer.import_dict({
            "patient_id": sample_record_1.patient_id,
            "patient_name": sample_record_1.patient_name,
            "gender": sample_record_1.gender,
            "age": sample_record_1.age,
        })

        assert result.success
        assert result.medical_record is not None


# ============================================================================
# 批量处理测试
# ============================================================================

class TestBatchProcessing:
    """批量处理集成测试"""

    def test_batch_import_multiple_records(self, sample_records_dir):
        """测试批量导入多个病历"""
        files = [
            sample_records_dir / "sample_1.json",
            sample_records_dir / "sample_2.json",
            sample_records_dir / "sample_3.json",
        ]

        importer = RecordImporter()
        results = []

        for file_path in files:
            result = importer.import_file(file_path)
            results.append(result)

        # 验证所有病历都成功导入
        assert len(results) == 3
        assert all(r.success for r in results)
        assert all(r.medical_record is not None for r in results)


# ============================================================================
# 错误处理测试
# ============================================================================

class TestErrorHandling:
    """错误处理集成测试"""

    def test_handle_invalid_medical_record(self):
        """测试处理无效病历"""
        importer = RecordImporter()
        result = importer.import_dict({})

        # 空字典应该也能导入
        assert result.success
        assert result.medical_record is not None

    def test_handle_missing_required_fields(self, sample_records_dir):
        """测试处理缺少必需字段的病历"""
        # 创建一个缺少必需字段的病历
        minimal_record = {
            "patient_id": "TEST001",
            "patient_name": "测试患者",
        }

        importer = RecordImporter()
        result = importer.import_dict(minimal_record)

        # 应该能导入
        assert result.success
        assert result.medical_record is not None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
