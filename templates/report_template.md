# 病历自辩护与审查报告

---

## 基本信息

- **患者ID**: {{patient_id}}
- **患者姓名**: {{patient_name}}
- **科室**: {{department}}
- **生成时间**: {{generated_at}}

---

## 执行摘要

本报告对病历进行了全面的自辩护生成与质疑审查，识别出 **{{total_challenges}}** 个潜在质疑点。

### 风险分布

| 风险等级 | 数量 |
|---------|------|
| 🔴 严重 (Critical) | {{critical_count}} |
| 🟠 高 (High) | {{high_count}} |
| 🟡 中 (Medium) | {{medium_count}} |
| 🟢 低 (Low) | {{low_count}} |

### 综合评估

- **整体风险等级**: {{risk_label}} ({{overall_risk_score}})
- **质疑解决率**: {{resolution_label}} ({{resolution_rate}})

---

## 自辩护报告

**辩护ID**: {{narrative_id}}
**生成时间**: {{narrative_created_at}}

### 辩护摘要

{{defense_summary}}

### 辩护强度评分

- **综合评分**: {{overall_strength_score}}
- **规则覆盖率**: {{compliance_coverage}}
- **论点总数**: {{total_arguments}}

### 详细辩护论点

{{defense_arguments}}

---

## 质疑点清单

**报告ID**: {{challenge_report_id}}
**生成时间**: {{challenge_report_created_at}}

共识别出 **{{total_challenges}}** 个潜在质疑点：
- 🔴 严重: {{critical_count}} 个
- 🟠 高: {{high_count}} 个
- 🟡 中: {{medium_count}} 个
- 🟢 低: {{low_count}} 个

**整体风险评分**: {{overall_risk_score}}

### 合规缺口

{{compliance_gaps}}

### 质疑点详情

{{challenge_details}}

---

## 三轮对话记录

**对话ID**: {{dialogue_id}}

### 对话摘要

- **总轮次**: {{total_rounds}}
- **总消息数**: {{total_turns}}
- **解决率**: {{resolution_rate}}
- **最终裁定**: {{final_verdict}}
- **裁定理由**: {{final_verdict_reason}}

### 评分概览

| 轮次 | 质疑标题 | 辩护强度 | 质疑强度 | 反驳强度 | 结果 |
|------|----------|---------|---------|---------|------|

### 详细对话记录

{{dialogue_details}}

---

## 分析元数据

- **审查规则数**: {{total_rules_reviewed}}
- **生成辩护论点**: {{total_arguments_generated}}
- **对话轮次**: {{dialogue_rounds}}

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |

---

*本报告由病历自辩护生成与审查系统自动生成*

**免责声明**: 本报告仅供参考，实际合规性判断应以官方审查结论为准。
