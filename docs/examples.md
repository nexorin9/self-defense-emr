# 使用示例

## 示例 1：完整合规病历分析

### 输入病历 (sample_1.json)

```json
{
  "patient_id": "P2024001",
  "patient_name": "李明",
  "gender": "男",
  "age": 58,
  "age_unit": "岁",
  "department": "消化内科",
  "admission_date": "2024-01-15",
  "hospitalization_days": 5,
  "chief_complaint": "上腹部疼痛伴黑便2天",
  "diagnoses": [
    {
      "name": "胃溃疡伴出血",
      "code": "K25.400",
      "diagnosis_type": "primary"
    },
    {
      "name": "轻度贫血",
      "code": "D64.900",
      "diagnosis_type": "secondary"
    }
  ],
  "surgeries": [],
  "medications": [
    {
      "name": "奥美拉唑",
      "dosage": "40mg",
      "route": "静脉滴注",
      "frequency": "每日一次"
    },
    {
      "name": "云南白药",
      "dosage": "0.5g",
      "route": "口服",
      "frequency": "每日三次"
    }
  ],
  "progress_notes": [
    {
      "note_type": "日常病程",
      "note_date": "2024-01-15",
      "content": "患者因上腹部疼痛入院，胃镜检查示胃溃疡伴出血，给予抑酸、止血治疗，病情稳定。"
    },
    {
      "note_type": "日常病程",
      "note_date": "2024-01-17",
      "content": "患者腹痛明显缓解，无黑便，复查血红蛋白较前上升，病情好转。"
    }
  ]
}
```

### 运行分析

```bash
python scripts/run_analysis.py --input data/sample_records/sample_1.json --format md --output report_sample1.md
```

### 预期输出摘要

**自辩护内容（部分）：**

> 根据该患者病历记录，胃溃疡伴出血诊断明确，依据《中国胃溃疡诊疗指南》制定了抑酸、止血治疗方案。药物使用符合《医疗机构药事管理规定》，奥美拉唑用法用量符合规范...
>
> 病程记录按时完成，记录内容与检查结果相符，输血适应征把握准确...

**质疑点（低风险）：**

> 🟡 时效性质疑：部分体温记录时间略有延迟，但不影响诊疗判断
>
> 🟢 完整性：无明显缺失

---

## 示例 2：部分缺失病历分析

### 输入病历 (sample_2.json)

```json
{
  "patient_id": "P2024002",
  "patient_name": "王芳",
  "gender": "女",
  "age": 45,
  "age_unit": "岁",
  "department": "妇产科",
  "admission_date": "2024-01-20",
  "hospitalization_days": 3,
  "chief_complaint": "阴道不规则出血半月",
  "diagnoses": [
    {
      "name": "功能失调性子宫出血",
      "code": "N93.900",
      "diagnosis_type": "primary"
    }
  ],
  "medications": [
    {
      "name": "黄体酮",
      "dosage": "10mg",
      "route": "肌注",
      "frequency": "每日一次"
    }
  ],
  "progress_notes": [
    {
      "note_type": "日常病程",
      "note_date": "2024-01-20",
      "content": "患者阴道不规则出血入院，给予黄体酮治疗..."
    }
  ]
}
```

### 运行分析

```bash
python scripts/run_analysis.py --input data/sample_records/sample_2.json --format html --output report_sample2.html
```

### 预期输出摘要

**自辩护内容（部分）：**

> 功能失调性子宫出血诊断依据充分，药物治疗符合《妇产科诊疗规范》...

**质疑点（中风险）：**

> 🟠 完整性缺失：缺少必要的专科检查记录（如妇科检查）
>
> 🟠 时效性质疑：入院记录未在24小时内完成
>
> 🟡 签名缺失：部分病程记录缺少上级医师签名

---

## 示例 3：使用 CLI 批量分析

### 目录结构

```
data/sample_records/
├── sample_1.json
├── sample_2.json
└── sample_3.json
```

### 运行批量分析

```bash
npm run cli -- batch -i data/sample_records/ -o reports/ -f html
```

### 预期输出

```
正在分析病历...
[1/3] P2024001 - 完成
[2/3] P2024002 - 完成
[3/3] P2024003 - 完成

分析完成：成功 3 个，失败 0 个
报告已保存至 reports/ 目录
```

### 生成的文件

```
reports/
├── P2024001.html
├── P2024002.html
└── P2024003.html
```

---

## 示例 4：交互模式使用

### 启动交互模式

```bash
npm run cli -- interactive
```

### 交互流程

```
欢迎使用病历自辩护审查系统 - 交互模式
========================================

1. 输入病历（粘贴 JSON 或输入文件路径）
2. 查看分析结果
3. 调整质疑深度
4. 导出报告
5. 历史记录
6. 退出

请选择操作：1

请输入病历（粘贴 JSON 或文件路径）：
> data/sample_records/sample_1.json

正在分析病历 P2024001...
[████████████████████] 完成

========== 分析结果 ==========

【自辩护摘要】
综合评分: 85/100
辩护强度: 良好

【质疑点】
- 🟡 时效性质疑：体温记录略有延迟
- 🟢 完整性：无明显缺失

【下一步操作】
1. 查看详细自辩护
2. 查看质疑点详情
3. 开始对话
4. 导出报告
5. 返回主菜单

请选择：3

========== 对话开始 ==========

【质疑点 1】病程记录时效性
> 病程记录应在24小时内完成，您能在2天内完成是否影响诊疗？

【辩护回应】
> 根据病历记录，患者入院后立即进行了急诊胃镜检查...

【追问 1】
> 既然进行了急诊检查，为何不同时完成病程记录？

【辩护回应】
> 急诊情况下，优先保障患者安全，检查完成后...
```

---

## 示例 5：Python API 集成

### 在其他项目中调用

```python
import json
from self_defense_emr import (
    MedicalRecord,
    SelfDefenseGenerator,
    ChallengeGenerator,
    LLMClientFactory
)

# 初始化客户端
client = LLMClientFactory.create(provider="anthropic")

# 创建生成器
self_defense_gen = SelfDefenseGenerator(client)
challenge_gen = ChallengeGenerator(client)

def analyze_record(record_path: str):
    """分析单个病历"""
    # 加载病历
    with open(record_path) as f:
        data = json.load(f)

    # 解析
    record = MedicalRecord.from_dict(data)

    # 生成辩护
    defense = self_defense_gen.generate(record)

    # 生成质疑
    challenges = challenge_gen.generate(record)

    return {
        "patient_id": record.patient_id,
        "defense": defense.summary,
        "challenges": [c.to_dict() for c in challenges.challenges],
        "score": defense.overall_strength_score
    }

# 使用
result = analyze_record("data/sample_records/sample_1.json")
print(json.dumps(result, ensure_ascii=False, indent=2))
```

---

## 示例 6：自定义合规规则

### 创建自定义规则文件

```json
// data/custom_rules.json
[
  {
    "id": "CUSTOM_001",
    "category": "知情同意",
    "title": "特殊检查知情同意",
    "description": "胃镜检查前需签署知情同意书",
    "legal_basis": "《医疗事故处理条例》第十条",
    "risk_level": "HIGH"
  },
  {
    "id": "CUSTOM_002",
    "category": "病历书写",
    "title": "抢救记录时限",
    "description": "抢救结束后6小时内据实补记抢救过程",
    "legal_basis": "《病历书写基本规范》第二十二条",
    "risk_level": "MEDIUM"
  }
]
```

### 使用自定义规则

```python
from rules.rule_loader import RuleLoader

loader = RuleLoader("self-defense-emr/data")
standard_rules = loader.get_all_rules()

# 加载自定义规则
with open("data/custom_rules.json") as f:
    custom_rules = json.load(f)

all_rules = standard_rules + custom_rules

# 继续分析流程
matcher = RuleMatcher(all_rules)
matched = matcher.match(medical_record)
```

---

## 示例 7：自定义报告模板

### 修改 Markdown 模板

创建 `templates/custom_report.md`：

```markdown
# {{title}}

## 患者信息
- 患者ID: {{patient_id}}
- 姓名: {{patient_name}}
- 科室: {{department}}

## 自辩护分析
{{self_defense}}

## 质疑点清单
{{challenges}}

## 对话记录
{{dialogue}}

---
*本报告由病历自辩护生成与审查系统自动生成*
```

### 使用自定义模板

```python
from reporters.md_reporter import MarkdownReporter

reporter = MarkdownReporter(template_path="templates/custom_report.md")
report = reporter.generate(
    medical_record=record,
    defense_narrative=defense,
    challenge_report=challenges,
    dialogue_result=dialogue
)
```