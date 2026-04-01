# Python API 参考

## 核心模块

### 病历解析器 (parsers)

#### JSONParser

解析 JSON 格式的病历数据。

```python
from parsers.json_parser import JSONParser

parser = JSONParser()
result = parser.parse(json_string)
medical_record = result.medical_record
```

**方法：**

| 方法 | 参数 | 返回值 | 说明 |
|------|------|--------|------|
| parse(json_str) | json_str: str | ParseResult | 解析 JSON 病历 |

#### TextParser

解析纯文本病历（使用正则和 LLM 提取结构）。

```python
from parsers.text_parser import TextParser

parser = TextParser()
result = parser.parse(text_content)
medical_record = result.medical_record
```

#### EMRExtractor

标准化电子病历字段提取器。

```python
from parsers.emr_extractor import EMRExtractor

extractor = EMRExtractor()
result = extractor.extract(raw_emr_data)
```

---

### 规则引擎 (rules)

#### RuleLoader

加载合规规则。

```python
from rules.rule_loader import RuleLoader

loader = RuleLoader("path/to/rules_dir")
all_rules = loader.get_all_rules()
rules_by_category = loader.get_rules_by_category("timeliness")
rule = loader.get_rule_by_id("RULE_001")
```

**方法：**

| 方法 | 参数 | 返回值 | 说明 |
|------|------|--------|------|
| get_all_rules() | - | list[dict] | 获取所有规则 |
| get_rules_by_category(category) | category: str | list[dict] | 按类别获取规则 |
| get_rule_by_id(rule_id) | rule_id: str | dict | 按 ID 获取规则 |
| reload() | - | None | 重新加载规则 |

#### RuleMatcher

根据病历内容匹配相关规则。

```python
from rules.rule_matcher import RuleMatcher

matcher = RuleMatcher(compliance_rules)
matched = matcher.match(medical_record)
```

**方法：**

| 方法 | 参数 | 返回值 | 说明 |
|------|------|--------|------|
| match(medical_record) | MedicalRecord | list[dict] | 匹配相关规则 |

---

### LLM 客户端 (llm)

#### LLMClientFactory

创建 LLM 客户端。

```python
from llm.client_factory import LLMClientFactory

# 创建 Anthropic/Claude 客户端
client = LLMClientFactory.create(
    provider="anthropic",
    api_key="your-api-key",
    temperature=0.7
)

# 创建 OpenAI/GPT-4 客户端
client = LLMClientFactory.create(
    provider="openai",
    api_key="your-api-key",
    temperature=0.7
)
```

**参数：**

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| provider | str | "anthropic" | 提供商：anthropic/openai |
| api_key | str | 环境变量 | API 密钥 |
| temperature | float | 0.7 | 生成温度 |
| max_tokens | int | 4096 | 最大 token 数 |

#### BaseLLMClient

LLM 客户端基类。

```python
response = client.generate(
    prompt="你的问题",
    system_prompt="系统提示词",
    max_tokens=2048
)
print(response.content)
print(response.is_error)
```

---

### 生成器 (generators)

#### SelfDefenseGenerator

生成病历自辩护叙事。

```python
from generators.self_defense_generator import SelfDefenseGenerator

generator = SelfDefenseGenerator(llm_client)
narrative = generator.generate(
    medical_record=medical_record,
    compliance_rules=matched_rules,
    challenge_points=["质疑点1", "质疑点2"]
)

print(narrative.summary)
print(narrative.overall_strength_score)
print(narrative.dimension_scores)
```

**返回属性：**

| 属性 | 类型 | 说明 |
|------|------|------|
| summary | str | 自辩护摘要 |
| arguments | list[DefenseArgument] | 辩护论据列表 |
| overall_strength_score | float | 综合评分 (0-100) |
| dimension_scores | dict | 各维度评分 |
| compliance_coverage | float | 合规覆盖率 |

#### ChallengeGenerator

生成检查官质疑点。

```python
from generators.challenge_generator import ChallengeGenerator

generator = ChallengeGenerator(
    llm_client=llm_client,
    challenge_templates=[]
)

report = generator.generate(
    medical_record=medical_record,
    compliance_rules=matched_rules,
    self_defense_content=narrative.summary,
    max_challenges=10
)

print(report.challenges)
print(report.overall_risk)
print(report.compliance_gaps)
```

**返回属性：**

| 属性 | 类型 | 说明 |
|------|------|------|
| challenges | list[ChallengePoint] | 质疑点列表 |
| overall_risk | RiskLevel | 整体风险等级 |
| compliance_gaps | list[str] | 合规缺口列表 |
| based_on_rules | list[str] | 依据规则列表 |

#### ChallengePrioritizer

质疑点优先级排序。

```python
from generators.challenge_prioritizer import ChallengePrioritizer

prioritizer = ChallengePrioritizer()
sorted_challenges = prioritizer.prioritize(challenges)
```

---

### 对话管理 (dialogue)

#### MultiRoundManager

多轮对话管理器。

```python
from dialogue.multi_round_manager import MultiRoundManager

manager = MultiRoundManager(llm_client, max_rounds=3)
manager.start_dialogue(challenges)

# 获取对话状态
state = manager.get_state()
print(state.phase)
print(state.current_round)

# 获取对话历史
history = manager.get_history()
```

**方法：**

| 方法 | 参数 | 返回值 | 说明 |
|------|------|--------|------|
| start_dialogue(challenges) | list[ChallengePoint] | None | 开始对话 |
| get_state() | - | DialogueState | 获取当前状态 |
| get_history() | - | DialogueHistory | 获取对话历史 |
| get_dialogue_summary() | - | dict | 获取对话摘要 |

#### SingleRoundManager

单轮对话管理器。

```python
from dialogue.single_round_manager import SingleRoundManager

manager = SingleRoundManager(llm_client)
result = manager.process_round(challenge, defense_response)
```

---

### 报告生成 (reporters)

#### MarkdownReporter

生成 Markdown 报告。

```python
from reporters.md_reporter import MarkdownReporter

reporter = MarkdownReporter()
report_content = reporter.generate(
    medical_record=medical_record,
    defense_narrative=narrative,
    challenge_report=challenge_report,
    dialogue_result=dialogue_result
)

# 保存到文件
with open("report.md", "w", encoding="utf-8") as f:
    f.write(report_content)
```

#### HTMLReporter

生成 HTML 可视化报告。

```python
from reporters.html_reporter import HTMLReporter

reporter = HTMLReporter()
html_content = reporter.generate(
    medical_record=medical_record,
    defense_narrative=narrative,
    challenge_report=challenge_report,
    dialogue_result=dialogue_result
)

with open("report.html", "w", encoding="utf-8") as f:
    f.write(html_content)
```

---

### 数据导入导出 (data_io)

#### RecordImporter

病历 JSON 导入器。

```python
from data_io.record_importer import RecordImporter

importer = RecordImporter()
records = importer.import_file("path/to/records.json")
records = importer.import_directory("path/to/records_dir")
```

#### RecordExporter

分析结果导出器。

```python
from data_io.record_exporter import RecordExporter

exporter = RecordExporter()
exporter.export_results(results, "output.json")
exporter.export_batch(results, "output_dir/")
```

#### BatchProcessor

批量处理管理器。

```python
from data_io.batch_processor import BatchProcessor

processor = BatchProcessor(
    llm_client=llm_client,
    max_concurrent=3
)
results = processor.process_batch(records, rules)
```

---

### 评分系统 (scoring)

#### DefenseScorer

辩护强度评分器。

```python
from scoring.defense_scorer import DefenseScorer

scorer = DefenseScorer()
scores = scorer.score(
    defense_narrative=narrative,
    medical_record=medical_record,
    challenges=challenges
)

print(scores.completeness)
print(scores.consistency)
print(scores.overall)
```

**评分维度：**

| 维度 | 说明 |
|------|------|
| completeness | 完整性 - 病历内容是否完整 |
| consistency | 一致性 - 病历内部是否一致 |
| explainability | 解释力 - 辩护是否有说服力 |
| overall | 综合评分 |

---

### 合规覆盖率 (compliance)

#### CoverageChecker

合规覆盖率检查器。

```python
from compliance.coverage_checker import CoverageChecker

checker = CoverageChecker()
coverage = checker.check(
    medical_record=medical_record,
    rules=compliance_rules
)

print(coverage.covered_rules)
print(coverage.missing_rules)
print(coverage.coverage_rate)
```

---

## 数据模型

### MedicalRecord

病历数据模型。

```python
from models.medical_record import MedicalRecord

record = MedicalRecord(
    patient_id="P12345",
    patient_name="张三",
    gender="男",
    age=65,
    age_unit="岁",
    department="心内科",
    admission_date=datetime(2024, 1, 15),
    hospitalization_days=7,
    chief_complaint="胸闷、胸痛3天",
    diagnoses=[Diagnosis(...)],
    surgeries=[Surgery(...)],
    medications=[Medication(...)],
    progress_notes=[ProgressNote(...)],
    lab_results=[LabResult(...)],
    physical_examination=PhysicalExamination(...)
)
```

### ChallengePoint

质疑点数据模型。

```python
from models.challenge import ChallengePoint, ChallengeType, RiskLevel

challenge = ChallengePoint(
    challenge_id="C001",
    challenge_type=ChallengeType.TIMELINESS,
    title="病程记录时效性质疑",
    content="病程记录应在24小时内完成...",
    risk_level=RiskLevel.HIGH,
    severity_score=0.8,
    legal_references=[LegalReference(...)],
    response_guidance=["说明当时情况...", "提供客观证据..."]
)
```

### DefenseNarrative

自辩护叙事数据模型。

```python
from generators.defense_argument import DefenseNarrative, DefenseArgument

narrative = DefenseNarrative(
    narrative_id="N001",
    medical_record_id="P12345",
    summary="根据病历记录...",
    arguments=[DefenseArgument(...)],
    compliance_coverage=0.85,
    overall_strength_score=80.5
)
```

---

## 异常处理

### 自定义异常类

```python
from exceptions import (
    ParserError,        # 解析错误
    RuleError,          # 规则错误
    LLMError,           # LLM 调用错误
    ValidationError,    # 验证错误
    ExportError         # 导出错误
)

try:
    result = parser.parse(content)
except ParserError as e:
    print(f"解析失败: {e}")
```

---

## 示例代码

### 完整分析流程

```python
import json
import sys
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent))

from llm.client_factory import LLMClientFactory
from rules.rule_loader import RuleLoader
from rules.rule_matcher import RuleMatcher
from parsers.json_parser import JSONParser
from generators.self_defense_generator import SelfDefenseGenerator
from generators.challenge_generator import ChallengeGenerator
from generators.challenge_prioritizer import ChallengePrioritizer
from dialogue.multi_round_manager import MultiRoundManager
from reporters.md_reporter import MarkdownReporter

# 1. 初始化
llm_client = LLMClientFactory.create(
    provider="anthropic",
    api_key="your-api-key"
)
rule_loader = RuleLoader("self-defense-emr/data")
rules = rule_loader.get_all_rules()

# 2. 解析病历
with open("data/sample_records/sample_1.json") as f:
    record_data = json.load(f)

parser = JSONParser()
result = parser.parse(json.dumps(record_data))
medical_record = result.medical_record

# 3. 规则匹配
matcher = RuleMatcher(rules)
matched_rules = matcher.match(medical_record)

# 4. 生成自辩护
self_defense_gen = SelfDefenseGenerator(llm_client)
defense = self_defense_gen.generate(
    medical_record=medical_record,
    compliance_rules=matched_rules
)

# 5. 生成质疑点
challenge_gen = ChallengeGenerator(llm_client, [])
challenges = challenge_gen.generate(
    medical_record=medical_record,
    compliance_rules=matched_rules,
    self_defense_content=defense.summary
)

# 6. 质疑点排序
prioritizer = ChallengePrioritizer()
sorted_challenges = prioritizer.prioritize(challenges.get_open_challenges())

# 7. 多轮对话
dialogue_mgr = MultiRoundManager(llm_client, max_rounds=3)
dialogue_mgr.start_dialogue(sorted_challenges[:3])

# 8. 生成报告
reporter = MarkdownReporter()
report = reporter.generate(
    medical_record=medical_record,
    defense_narrative=defense,
    challenge_report=challenges,
    dialogue_result=dialogue_mgr.get_dialogue_summary()
)

# 保存报告
with open("analysis_report.md", "w", encoding="utf-8") as f:
    f.write(report)

print("分析完成！")
```