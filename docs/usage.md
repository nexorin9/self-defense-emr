# 详细使用说明

## 基本概念

### 什么是病历自辩护？

病历自辩护是指在飞行检查或等级评审前，系统根据病历内容和合规规则，自动生成医生视角的"我为什么合规"辩护叙事，同时生成检查官视角的潜在质疑点清单。

### 系统工作流程

```
病历输入 → 规则匹配 → 自辩护生成 → 质疑点生成 → 三轮对话 → 报告输出
```

## 使用方式

### 方式一：Python 脚本直接调用

```bash
# 单病历分析
python scripts/run_analysis.py --input data/sample_records/sample_1.json

# 指定输出格式
python scripts/run_analysis.py --input data/sample_records/sample_1.json --format html

# 指定输出路径
python scripts/run_analysis.py --input data/sample_records/sample_1.json --output report.md
```

### 方式二：CLI 交互模式

```bash
npm run cli -- interactive
```

交互模式提供逐步引导：
1. 输入病历内容（JSON 或文本）
2. 系统分析病历
3. 显示自辩护和质疑点
4. 可调整质疑深度

### 方式三：CLI 批量分析

```bash
npm run cli -- batch --input data/sample_records/
```

### 方式四：Python API 调用

```python
import json
import sys
sys.path.insert(0, 'self-defense-emr')

from llm.client_factory import LLMClientFactory
from rules.rule_loader import RuleLoader
from rules.rule_matcher import RuleMatcher
from parsers.json_parser import JSONParser
from generators.self_defense_generator import SelfDefenseGenerator
from generators.challenge_generator import ChallengeGenerator

# 初始化
llm_client = LLMClientFactory.create(provider="anthropic", api_key="your-key")
rule_loader = RuleLoader("self-defense-emr/data")
rules = rule_loader.get_all_rules()

# 解析病历
with open("data/sample_records/sample_1.json") as f:
    record_data = json.load(f)

parser = JSONParser()
result = parser.parse(json.dumps(record_data))
medical_record = result.medical_record

# 生成自辩护
self_defense_gen = SelfDefenseGenerator(llm_client)
defense = self_defense_gen.generate(medical_record, rules)

# 生成质疑点
challenge_gen = ChallengeGenerator(llm_client, [])
challenges = challenge_gen.generate(medical_record, rules)

print(defense.summary)
print(challenges)
```

## 输入格式

### JSON 格式病历

```json
{
  "patient_id": "P12345",
  "patient_name": "张三",
  "gender": "男",
  "age": 65,
  "age_unit": "岁",
  "department": "心内科",
  "admission_date": "2024-01-15",
  "hospitalization_days": 7,
  "chief_complaint": "胸闷、胸痛3天",
  "diagnoses": [
    {
      "name": "急性心肌梗死",
      "code": "I21.900",
      "diagnosis_type": "primary"
    }
  ],
  "surgeries": [
    {
      "name": "冠状动脉支架置入术",
      "surgery_date": "2024-01-15",
      "surgeon": "李主任",
      "anesthesia": "局麻"
    }
  ],
  "medications": [
    {
      "name": "阿司匹林",
      "dosage": "100mg",
      "route": "口服",
      "frequency": "每日一次"
    }
  ],
  "progress_notes": [
    {
      "note_type": "日常病程",
      "content": "患者胸闷症状缓解，生命体征平稳..."
    }
  ]
}
```

### 纯文本病历

```json
{
  "text": "患者张三，男，65岁，因胸闷、胸痛3天入院..."
}
```

## 输出格式

### Markdown 报告

输出包含：
- **自辩护内容**：病历第一人称辩护叙事
- **质疑点清单**：带风险等级的质疑项列表
- **对话记录**：三轮对话完整交互
- **评分报告**：多维度辩护质量评分

### HTML 报告

可视化增强版本，包含：
- 可折叠内容块
- 颜色编码风险等级
- 对话时间线

### JSON 格式

程序化调用时返回结构化 JSON：

```json
{
  "success": true,
  "action": "analyze",
  "selfDefense": "根据病历内容...",
  "challenges": "1. 🔴 时效性质疑...",
  "scores": {
    "completeness": "85/100",
    "consistency": "78/100",
    "overall": "80/100"
  }
}
```

## 参数配置

### LLM 参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| temperature | 0.7 | 生成温度，0-1之间 |
| max_tokens | 4096 | 最大输出 token 数 |

### 对话参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| rounds | 3 | 对话轮数 |
| max_challenges | 10 | 最大质疑点数量 |

### 报告参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| format | md | 输出格式：md/html/json |
| output | - | 输出文件路径 |

## 适用场景

### 1. 飞行检查前自检

在迎接飞行检查前，使用系统对本科室病历进行自检，提前发现潜在问题。

```bash
python scripts/run_analysis.py --input data/sample_records/ --format html
```

### 2. 等级评审准备

针对等级评审标准，系统生成符合评审要求的自辩护材料。

### 3. 科室自查与整改

定期对病历进行自查，发现问题及时整改。

### 4. 病历质控培训

作为教学工具，帮助年轻医生理解病历书写规范。

## 性能优化

- **缓存**：重复调用时启用 LLM 响应缓存
- **批量处理**：多份病历时使用批量模式
- **并发**：批量处理时可配置并发数

## 注意事项

1. **API 费用**：LLM 调用会产生 API 费用，注意控制调用次数
2. **数据安全**：不要将包含敏感信息的病历上传到第三方 API
3. **结果验证**：系统生成结果仅供参考，最终判断需人工确认
4. **规则更新**：定期更新合规规则库以保持准确性