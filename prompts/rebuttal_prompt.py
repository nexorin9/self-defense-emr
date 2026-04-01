"""Rebuttal prompt templates for defense response evaluation."""

from dataclasses import dataclass
from typing import Optional


@dataclass
class RebuttalPromptConfig:
    """Configuration for rebuttal prompt generation."""
    max_length: int = 1500
    include_evidence_requirements: bool = True
    tone: str = "professional"  # professional, strict, balanced
    focus_on_weaknesses: bool = True


# System prompt for rebuttal generation
REBUTTAL_SYSTEM_PROMPT = """你是一位资深医院等级评审专家和医保合规检查官，拥有丰富的飞行检查和等级评审经验。

你的任务是：
1. 仔细评估被检查方提供的辩护回复
2. 识别回复中的 strengths（有效辩护点）和 weaknesses（薄弱环节）
3. 针对薄弱环节提出精准的反驳/追问
4. 评估整体辩护的说服力

评估原则：
- 客观公正，既要认可合理的辩护，也要指出不足
- 关注证据链的完整性和逻辑性
- 追问应有建设性，旨在查明事实而非刁难
- 引用具体法规条款进行论证

输出格式为结构化的评估报告，包含：评估摘要、Strengths、Weaknesses、反驳内容四部分。"""


def build_rebuttal_prompt(
    original_challenge: str,
    defense_response: str,
    challenge_type: str,
    risk_level: str,
    legal_basis: Optional[str] = None,
) -> str:
    """Build rebuttal prompt for evaluating defense response.

    Args:
        original_challenge: The original challenge content
        defense_response: The defense response to evaluate
        challenge_type: Type of challenge
        risk_level: Risk level of the challenge
        legal_basis: Optional legal basis for the challenge

    Returns:
        Formatted prompt string
    """
    prompt_parts = []

    prompt_parts.append("## 原始质疑")
    prompt_parts.append("---")
    prompt_parts.append(f"**质疑类型**：{challenge_type}")
    prompt_parts.append(f"**风险等级**：{risk_level}")
    if legal_basis:
        prompt_parts.append(f"**法规依据**：{legal_basis}")
    prompt_parts.append("")
    prompt_parts.append(original_challenge)
    prompt_parts.append("")

    prompt_parts.append("## 医方辩护回复")
    prompt_parts.append("---")
    prompt_parts.append(defense_response)
    prompt_parts.append("")

    prompt_parts.append("## 评估要求")
    prompt_parts.append("---")
    prompt_parts.append("""请对上述辩护回复进行结构化评估：

### 一、评估摘要
简要说明辩护回复的整体质量（有效/部分有效/不充分）

### 二、有效辩护点（Strengths）
列出辩护回复中合理、充分的论证：
- 具体说明哪些论点站得住脚
- 引用回复中的具体内容作为证据

### 三、薄弱环节（Weaknesses）
指出辩护回复中不充分或需要进一步说明的点：
- 哪些问题没有正面回应
- 哪些证据不够充分
- 哪些解释不够合理

### 四、反驳/追问内容（如有）
基于薄弱环节，提出精准的反驳或追问：
- 针对每个薄弱点提出具体问题
- 明确需要补充什么证据
- 引用相关法规条款作为依据

评估要求：
1. 客观公正，既肯定合理之处，也指出不足
2. 反驳应有建设性，旨在促进规范而非刁难
3. 关注证据链的完整性和逻辑性""")

    return "\n".join(prompt_parts)


def build_simple_rebuttal_prompt(
    challenge_content: str,
    defense_content: str,
) -> str:
    """Build a simpler focused rebuttal prompt.

    Args:
        challenge_content: The challenge question
        defense_content: The defense response

    Returns:
        Formatted prompt string
    """
    return f"""## 任务
评估以下辩护回复对质疑的回应是否充分。

## 原始质疑
{challenge_content}

## 医方回复
{defense_content}

## 要求
1. 判断回复是否充分回应了质疑
2. 如不充分，指出具体需要补充的内容
3. 用检查官的专业视角进行评估

请开始评估："""


def build_final_verdict_prompt(
    original_challenge: str,
    defense_response: str,
    rebuttal: str,
    round_number: int,
) -> str:
    """Build final verdict prompt for concluding a dialogue round.

    Args:
        original_challenge: Original challenge content
        defense_response: Defense response
        rebuttal: Rebuttal/follow-up content
        round_number: Current round number

    Returns:
        Formatted prompt string
    """
    return f"""## 背景
这是第 {round_number} 轮对话的最终评估。

### 原始质疑
{original_challenge}

### 医方回复
{defense_response}

### 检查官追问/反驳
{rebuttal}

## 任务
请对该质疑-辩护对话给出最终评估结论：

### 结论
- [ ] 已解决（Satisfactory）：医方回复充分解答了质疑
- [ ] 部分解决（Partial）：存在轻微不足，但整体可接受
- [ ] 未解决（Unsatisfactory）：质疑未得到有效回应

### 理由
说明给出该结论的具体理由

### 建议（如需要）
如需进一步改进，应采取什么措施

请给出最终结论。"""


def extract_rebuttal_from_response(llm_response: str) -> dict:
    """Extract structured data from LLM rebuttal response.

    Args:
        llm_response: Raw LLM response text

    Returns:
        Dictionary with extracted structured data
    """
    result = {
        "full_text": llm_response,
        "summary": "",
        "strengths": [],
        "weaknesses": [],
        "rebuttal_content": "",
        "verdict": None,
        "verdict_reason": "",
    }

    lines = llm_response.split("\n")
    current_section = None

    for line in lines:
        line = line.strip()
        if not line:
            continue

        # Detect section headers (but not content that looks like a header)
        lower_line = line.lower()
        if lower_line.startswith("###") or lower_line.startswith("##"):
            # This is a section header
            if "摘要" in line or "总结" in line or "overview" in lower_line:
                current_section = "summary"
            elif "strength" in lower_line or "有效" in line or "优点" in line:
                current_section = "strengths"
            elif "weakness" in lower_line or "不足" in line or "薄弱" in line:
                current_section = "weaknesses"
            elif "反驳" in line or "追问" in line or "rebuttal" in lower_line:
                current_section = "rebuttal"
            elif "结论" in line or "verdict" in lower_line:
                current_section = "verdict"
                # Check for specific verdict
                if "已解决" in line or "satisfactory" in lower_line:
                    result["verdict"] = "resolved"
                elif "部分" in line or "partial" in lower_line:
                    result["verdict"] = "partial"
                elif "未解决" in line or "unsatisfactory" in lower_line:
                    result["verdict"] = "unresolved"
        elif current_section and (line.startswith("-") or line.startswith("*") or line.startswith("•")):
            text = line.lstrip("-*• ").strip()
            if current_section == "summary":
                result["summary"] += text + " "
            elif current_section == "strengths":
                result["strengths"].append(text)
            elif current_section == "weaknesses":
                result["weaknesses"].append(text)
            elif current_section == "rebuttal":
                result["rebuttal_content"] += text + " "
            elif current_section == "verdict":
                result["verdict_reason"] += text + " "
        elif current_section == "rebuttal" and line:
            # Handle numbered lists and regular text in rebuttal section
            if line[0].isdigit() and ". " in line[:5]:
                # Numbered list item like "1. 请提供..."
                text = line.split(". ", 1)[-1].strip()
                result["rebuttal_content"] += text + " "
            elif not line.startswith("#"):
                # Regular text content
                result["rebuttal_content"] += line + " "
        elif current_section == "summary" and line and not line.startswith("#"):
            # Handle regular text content in summary section
            result["summary"] += line + " "
        elif current_section in ("strengths", "weaknesses") and line:
            # Handle numbered lists in strengths/weaknesses section
            if line[0].isdigit() and ". " in line[:5]:
                text = line.split(". ", 1)[-1].strip()
                if current_section == "strengths":
                    result["strengths"].append(text)
                else:
                    result["weaknesses"].append(text)

    result["rebuttal_content"] = result["rebuttal_content"].strip()
    result["summary"] = result["summary"].strip()

    return result