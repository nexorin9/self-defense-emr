"""Self-defense prompt templates for generating first-person defense narratives."""

from dataclasses import dataclass
from typing import Optional


@dataclass
class SelfDefensePromptConfig:
    """Configuration for self-defense prompt generation."""
    include_legal_basis: bool = True
    include_evidence_list: bool = True
    include_risk_acknowledgment: bool = True
    tone: str = "professional"  # professional, humble, neutral
    max_length: int = 2000


# System prompt for self-defense generation
SELF_DEFENSE_SYSTEM_PROMPT = """你是一位资深医院质量管理专家，擅长从临床角度为病历记录的合规性提供专业辩护。

你的任务是：
1. 仔细阅读提供的病历内容和相关合规规则
2. 从临床实践和医疗规范角度，生成"我为什么合规"的第一人称辩护叙事
3. 辩护内容应基于：
   - 临床诊疗的实际情况
   - 相关法律法规和行业规范
   - 医学指南和专家共识
   - 当时的诊疗条件和客观因素

重要原则：
- 辩护应实事求是，基于客观事实，不夸大不缩小
- 遇到确实存在问题的环节，应诚实指出并说明改进措施
- 语言专业、客观、理性，避免情绪化表述
- 辩护不是狡辩，而是基于专业知识的合理解释

输出格式为结构化的辩护报告，包含：合规要点、依据说明、补充解释三个部分。"""


def build_self_defense_prompt(
    medical_record_summary: str,
    compliance_rules: list[dict],
    challenge_points: Optional[list[str]] = None,
) -> str:
    """Build self-defense prompt from medical record and compliance rules.

    Args:
        medical_record_summary: Summary of the medical record
        compliance_rules: List of compliance rules that may be relevant
        challenge_points: Optional list of specific challenges to address

    Returns:
        Formatted prompt string
    """
    prompt_parts = []

    prompt_parts.append("## 病历内容摘要")
    prompt_parts.append("---")
    prompt_parts.append(medical_record_summary)
    prompt_parts.append("")

    prompt_parts.append("## 相关合规规则")
    prompt_parts.append("---")
    for i, rule in enumerate(compliance_rules, 1):
        prompt_parts.append(f"### 规则{i}：{rule.get('title', '未命名规则')}")
        prompt_parts.append(f"- 规则ID：{rule.get('id', 'N/A')}")
        prompt_parts.append(f"- 风险等级：{rule.get('risk_level', 'unknown')}")
        prompt_parts.append(f"- 法规依据：{rule.get('legal_basis', '未标注')}")
        prompt_parts.append(f"- 规则描述：{rule.get('description', '无描述')}")
        if 'key_points' in rule:
            prompt_parts.append("- 关键要点：")
            for point in rule['key_points']:
                prompt_parts.append(f"  * {point}")
        prompt_parts.append("")

    if challenge_points:
        prompt_parts.append("## 需要回应的质疑点")
        prompt_parts.append("---")
        for i, challenge in enumerate(challenge_points, 1):
            prompt_parts.append(f"{i}. {challenge}")
        prompt_parts.append("")
        prompt_parts.append("请针对以上质疑点，提供针对性的辩护说明。")

    prompt_parts.append("## 辩护要求")
    prompt_parts.append("---")
    prompt_parts.append("""请生成第一人称辩护叙事，结构如下：

### 一、合规要点总结
概述本病历在哪些方面符合规范要求

### 二、规则依据说明
针对相关合规规则，逐条说明病历是如何满足要求的
- 引用具体的法规条款和行业规范
- 说明临床操作与规则的对应关系

### 三、特殊情况说明（如有）
如存在客观因素或特殊情况影响了病历记录，应如实说明：
- 当时的客观条件和诊疗环境
- 患者病情的特殊性和紧急性
- 无法抗拒的外力因素

### 四、持续改进措施
如有任何不足之处，说明已经或将要采取的改进措施

请确保辩护内容：
1. 基于客观事实，不夸大、不缩小
2. 语言专业、理性，避免情绪化
3. 引用具体法规条款和临床依据
4. 实事求是，有一说一""")

    return "\n".join(prompt_parts)


def build_simple_self_defense_prompt(
    medical_record_text: str,
    rule_id: str,
    rule_title: str,
    rule_description: str,
) -> str:
    """Build a simpler focused self-defense prompt for a single rule.

    Args:
        medical_record_text: Raw or summarized medical record text
        rule_id: ID of the compliance rule
        rule_title: Title of the compliance rule
        rule_description: Description of what the rule requires

    Returns:
        Formatted prompt string
    """
    return f"""## 任务
请根据以下病历内容，针对这条合规规则生成第一人称辩护说明。

## 合规规则
- 规则ID：{rule_id}
- 规则名称：{rule_title}
- 规则要求：{rule_description}

## 病历内容
---
{medical_record_text}
---

## 要求
1. 用第一人称（"我"）撰写辩护说明
2. 解释病历内容如何满足上述规则要求
3. 如有特殊情况或客观因素影响，如实说明
4. 语言专业、客观、理性
5. 篇幅控制在500字以内

请开始撰写："""


def extract_defense_narrative(llm_response: str) -> dict:
    """Extract structured data from LLM self-defense response.

    Args:
        llm_response: Raw LLM response text

    Returns:
        Dictionary with extracted structured data
    """
    # Simple extraction - in production, could use LLM or regex
    result = {
        "full_text": llm_response,
        "key_points": [],
        "legal_basis": [],
        "special_circumstances": [],
        "improvement_measures": [],
    }

    lines = llm_response.split("\n")
    current_section = None

    for line in lines:
        line = line.strip()
        if not line:
            continue

        # Detect section headers
        lower_line = line.lower()
        if "合规要点" in line or "合规性" in line:
            current_section = "key_points"
        elif "依据" in line or "法规" in line:
            current_section = "legal_basis"
        elif "特殊" in line or "情况" in line or "客观" in line:
            current_section = "special_circumstances"
        elif "改进" in line or "措施" in line or "完善" in line:
            current_section = "improvement_measure"
        elif line.startswith("#") or line.startswith("---"):
            continue
        elif current_section and (line.startswith("-") or line.startswith("*") or line.startswith("•")):
            text = line.lstrip("-*• ").strip()
            if current_section == "improvement_measure":
                result["improvement_measures"].append(text)
            else:
                result[current_section].append(text)

    return result
