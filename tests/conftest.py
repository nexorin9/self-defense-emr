"""
pytest配置文件 - 全局fixtures和测试配置

提供测试所需的通用fixtures，包括：
- 示例病历数据
- Mock LLM客户端
- 规则加载器
- 各种测试辅助函数
"""

import sys
import json
import pytest
from pathlib import Path
from unittest.mock import Mock, MagicMock, patch
from datetime import datetime

# 确保项目根目录在Python路径中
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from llm.base_client import BaseLLMClient, LLMConfig, LLMResponse, LLMProvider
from llm.client_factory import LLMClientFactory
from rules.rule_loader import RuleLoader
from rules.rule_matcher import RuleMatcher
from parsers.json_parser import JSONParser
from parsers.text_parser import TextParser
from data_io.record_importer import RecordImporter
from models.medical_record import MedicalRecord
from models.challenge import ChallengePoint, ChallengeReport, ChallengeType, RiskLevel, ChallengeStatus, LegalReference


# ============================================================================
# 路径 Fixtures
# ============================================================================

@pytest.fixture
def project_root():
    """项目根目录"""
    return PROJECT_ROOT


@pytest.fixture
def data_dir(project_root):
    """数据目录"""
    return project_root / "data"


@pytest.fixture
def sample_records_dir(data_dir):
    """示例病历数据目录"""
    return data_dir / "sample_records"


@pytest.fixture
def rules_dir(data_dir):
    """规则文件目录"""
    return data_dir


# ============================================================================
# 示例病历 Fixtures
# ============================================================================

@pytest.fixture
def sample_record_1_data(sample_records_dir):
    """完整合规病历数据（sample_1）"""
    file_path = sample_records_dir / "sample_1.json"
    with open(file_path, "r", encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture
def sample_record_2_data(sample_records_dir):
    """部分缺失病历数据（sample_2）"""
    file_path = sample_records_dir / "sample_2.json"
    with open(file_path, "r", encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture
def sample_record_3_data(sample_records_dir):
    """存在矛盾病历数据（sample_3）"""
    file_path = sample_records_dir / "sample_3.json"
    with open(file_path, "r", encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture
def sample_record_1(sample_record_1_data):
    """完整合规病历（MedicalRecord对象）"""
    importer = RecordImporter()
    result = importer.import_dict(sample_record_1_data)
    assert result.success, f"导入病历1失败: {result.error_message}"
    return result.medical_record


@pytest.fixture
def sample_record_2(sample_record_2_data):
    """部分缺失病历（MedicalRecord对象）"""
    importer = RecordImporter()
    result = importer.import_dict(sample_record_2_data)
    assert result.success, f"导入病历2失败: {result.error_message}"
    return result.medical_record


@pytest.fixture
def sample_record_3(sample_record_3_data):
    """存在矛盾病历（MedicalRecord对象）"""
    importer = RecordImporter()
    result = importer.import_dict(sample_record_3_data)
    assert result.success, f"导入病历3失败: {result.error_message}"
    return result.medical_record


# ============================================================================
# Mock LLM Fixtures
# ============================================================================

class MockLLMClient(BaseLLMClient):
    """Mock LLM客户端，用于测试"""

    def __init__(self, config: LLMConfig = None):
        self.config = config or LLMConfig()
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


@pytest.fixture
def mock_llm_client():
    """Mock LLM客户端"""
    return MockLLMClient()


@pytest.fixture
def mock_llm_response():
    """Mock LLM响应"""
    return LLMResponse(
        content="这是测试响应内容",
        raw_response={"test": True},
        model="claude-3-5-sonnet-20241022",
        provider=LLMProvider.ANTHROPIC,
        usage={"input_tokens": 100, "output_tokens": 50},
        latency_ms=100.0,
    )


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
def mock_challenge_response():
    """Mock质疑点响应"""
    return [
        ChallengePoint(
            challenge_id="test_challenge_1",
            challenge_type=ChallengeType.TIMELINESS,
            title="质疑点1：入院诊断与检查结果时间逻辑",
            content="患者入院时间为09:30，但肌钙蛋白检测时间为10:00，存在时间逻辑问题。",
            risk_level=RiskLevel.MEDIUM,
            legal_references=[
                LegalReference(
                    law_name="《病历书写基本规范》",
                    article="第七条",
                    description="病历记录应当及时"
                )
            ],
        ),
        ChallengePoint(
            challenge_id="test_challenge_2",
            challenge_type=ChallengeType.COMPLIANCE,
            title="质疑点2：用药方案一致性",
            content="出院带药与入院记录中的用药史存在不一致。",
            risk_level=RiskLevel.HIGH,
            legal_references=[
                LegalReference(
                    law_name="《处方管理办法》",
                    article="第三十六条",
                    description="处方管理规定"
                )
            ],
        ),
    ]


# ============================================================================
# 规则 Fixtures
# ============================================================================

@pytest.fixture
def rule_loader(rules_dir):
    """规则加载器"""
    return RuleLoader(str(rules_dir))


@pytest.fixture
def all_rules(rule_loader):
    """所有加载的规则"""
    return rule_loader.get_all_rules()


@pytest.fixture
def rule_matcher(all_rules):
    """规则匹配器"""
    return RuleMatcher(all_rules)


# ============================================================================
# 解析器 Fixtures
# ============================================================================

@pytest.fixture
def json_parser():
    """JSON解析器"""
    return JSONParser()


@pytest.fixture
def text_parser():
    """文本解析器"""
    return TextParser()


@pytest.fixture
def record_importer():
    """病历导入器"""
    return RecordImporter()


# ============================================================================
# 分析组件 Fixtures
# ============================================================================

@pytest.fixture
def self_defense_generator(mock_llm_client, mock_self_defense_response):
    """自辩护生成器（带Mock）"""
    from generators.self_defense_generator import SelfDefenseGenerator

    generator = SelfDefenseGenerator(mock_llm_client)
    mock_llm_client.set_next_response(mock_self_defense_response)
    return generator


@pytest.fixture
def challenge_generator(mock_llm_client, mock_challenge_response):
    """质疑点生成器（带Mock）"""
    from generators.challenge_generator import ChallengeGenerator

    generator = ChallengeGenerator(
        llm_client=mock_llm_client,
        challenge_templates=[],
    )
    return generator


# ============================================================================
# 辅助函数 Fixtures
# ============================================================================

@pytest.fixture
def temp_output_dir(tmp_path):
    """临时输出目录"""
    output_dir = tmp_path / "output"
    output_dir.mkdir()
    return output_dir


@pytest.fixture
def temp_data_dir(tmp_path):
    """临时数据目录"""
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    return data_dir


# ============================================================================
# 测试标记
# ============================================================================

def pytest_configure(config):
    """注册自定义标记"""
    config.addinivalue_line(
        "markers", "integration: 集成测试标记"
    )
    config.addinivalue_line(
        "markers", "e2e: 端到端测试标记"
    )
    config.addinivalue_line(
        "markers", "slow: 慢速测试标记"
    )


# ============================================================================
# Pytest Hooks
# ============================================================================

def pytest_collection_modifyitems(config, items):
    """修改测试收集"""
    for item in items:
        # 为集成测试添加标记
        if "integration" in item.nodeid:
            item.add_marker(pytest.mark.integration)
        # 为端到端测试添加标记
        if "e2e" in item.nodeid or "full_pipeline" in item.nodeid:
            item.add_marker(pytest.mark.e2e)
            item.add_marker(pytest.mark.slow)
