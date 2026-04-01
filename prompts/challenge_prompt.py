"""Challenge prompt templates for generating inspector-level questioning."""

from dataclasses import dataclass
from typing import Optional


@dataclass
class ChallengePromptConfig:
    """Configuration for challenge prompt generation."""
    max_challenges: int = 10
    include_legal_basis: bool = True
    include_response_guidance: bool = True
    focus_areas: list[str] = None  # Specific areas to focus on
    exclude_types: list[str] = None  # Challenge types to exclude
    risk_threshold: str = "medium"  # minimum risk level to include


# System prompt for challenge generation
CHALLENGE_SYSTEM_PROMPT = """你是一位资深医院等级评审专家和医保合规检查官，拥有丰富的飞行检查和等级评审经验。

你的任务是：
1. 仔细阅读提供的病历内容和合规规则
2. 从检查官的视角，识别病历中可能存在的潜在质疑点
3. 针对每个质疑点，提供：
   - 具体的质疑内容
   - 相关的法规条款依据
   - 需要补充的证据或说明

质疑风格要求：
- 专业、犀利、直击要害
- 依据具体法规条款，不做无端猜测
- 关注病历的真实性、完整性、规范性
- 考虑临床实践的合理性

输出格式为结构化的质疑点清单，包含质疑类型、风险等级、法规依据三个部分。"""


def build_challenge_prompt(
    medical_record_summary: str,
    compliance_rules: list[dict],
    self_defense_content: Optional[str] = None,
    max_challenges: int = 10,
) -> str:
    """Build challenge prompt from medical record and compliance rules.

    Args:
        medical_record_summary: Summary of the medical record
        compliance_rules: List of compliance rules to check against
        self_defense_content: Optional self-defense narrative to check against
        max_challenges: Maximum number of challenges to generate

    Returns:
        Formatted prompt string
    """
    prompt_parts = []

    prompt_parts.append("## 病历内容摘要")
    prompt_parts.append("---")
    prompt_parts.append(medical_record_summary)
    prompt_parts.append("")

    if self_defense_content:
        prompt_parts.append("## 医方自辩护内容")
        prompt_parts.append("---")
        prompt_parts.append(self_defense_content)
        prompt_parts.append("")
        prompt_parts.append("请针对上述自辩护内容，验证其是否充分、是否有遗漏或薄弱的环节。")
        prompt_parts.append("")

    prompt_parts.append("## 相关合规规则")
    prompt_parts.append("---")
    prompt_parts.append(f"共{len(compliance_rules)}条规则，请逐条检查病历是否符合要求：")
    prompt_parts.append("")

    for i, rule in enumerate(compliance_rules, 1):
        prompt_parts.append(f"### 规则{i}：{rule.get('title', '未命名规则')}")
        prompt_parts.append(f"- 规则ID：{rule.get('id', 'N/A')}")
        prompt_parts.append(f"- 风险等级：{rule.get('risk_level', 'unknown')}")
        prompt_parts.append(f"- 法规依据：{rule.get('legal_basis', '未标注')}")
        prompt_parts.append(f"- 规则描述：{rule.get('description', '无描述')}")
        if 'common_issues' in rule:
            prompt_parts.append("- 常见问题：")
            for issue in rule['common_issues']:
                prompt_parts.append(f"  * {issue}")
        prompt_parts.append("")

    prompt_parts.append("## 质疑点生成要求")
    prompt_parts.append("---")
    prompt_parts.append(f"""请生成{ max_challenges }个以内的质疑点，格式如下：

### 质疑点1：[简短标题]
- **质疑类型**：[时效性/完整性/一致性/合理性/合规性/签名规范/DRG/知情同意/危急值/输血合规等]
- **风险等级**：[critical/high/medium/low]
- **质疑内容**：[具体质疑的问题]
- **法规依据**：[引用的具体法规条款]
- **需要补充的证据**：[需要提供什么材料]
- **回复建议**：[给被检查方的回复建议]

质疑点筛选原则：
1. 优先标注风险等级为 critical 和 high 的问题
2. 关注病历中实际存在的漏洞或薄弱环节
3. 引用具体法规条款，不做无端质疑
4. 质疑应具有建设性，旨在促进规范而非刁难""")

    return "\n".join(prompt_parts)


def build_single_rule_challenge_prompt(
    medical_record_text: str,
    rule: dict,
    challenge_template: Optional[dict] = None,
) -> str:
    """Build a focused challenge prompt for a single compliance rule.

    Args:
        medical_record_text: Raw or summarized medical record text
        rule: The compliance rule to check against
        challenge_template: Optional challenge template to follow

    Returns:
        Formatted prompt string
    """
    prompt_parts = []

    prompt_parts.append("## 任务")
    prompt_parts.append("从检查官视角，针对以下合规规则对病历提出具体质疑。")
    prompt_parts.append("")

    prompt_parts.append("## 合规规则")
    prompt_parts.append(f"- 规则ID：{rule.get('id', 'N/A')}")
    prompt_parts.append(f"- 规则名称：{rule.get('title', '')}")
    prompt_parts.append(f"- 风险等级：{rule.get('risk_level', 'unknown')}")
    prompt_parts.append(f"- 法规依据：{rule.get('legal_basis', '未标注')}")
    prompt_parts.append(f"- 规则描述：{rule.get('description', '无描述')}")

    if 'common_issues' in rule:
        prompt_parts.append("- 常见问题：")
        for issue in rule['common_issues']:
            prompt_parts.append(f"  * {issue}")
    prompt_parts.append("")

    if challenge_template:
        prompt_parts.append("## 质疑模板参考")
        prompt_parts.append(f"模板类型：{challenge_template.get('type', '未分类')}")
        prompt_parts.append(f"模板内容：{challenge_template.get('template', '')}")
        prompt_parts.append("")

    prompt_parts.append("## 病历内容")
    prompt_parts.append("---")
    prompt_parts.append(medical_record_text)
    prompt_parts.append("---")
    prompt_parts.append("")

    prompt_parts.append("## 质疑要求")
    prompt_parts.append("""请生成质疑点，格式如下：

### 质疑点
- **类型**：[根据规则类型填写]
- **风险等级**：[critical/high/medium/low]
- **具体质疑**：[用检查官的口吻提出质疑]
- **法规依据**：[引用具体条款]
- **需要补充**：[需要什么证据材料]
- **回复建议**：[给被检查方的建议]

要求：
1. 质疑应具体、可操作
2. 引用具体法规条款
3. 关注临床实践的合理性和规范性""")

    return "\n".join(prompt_parts)


def build_rebuttal_challenge_prompt(
    original_challenge: str,
    defense_response: str,
    round_number: int,
) -> str:
    """Build a follow-up challenge prompt based on defense response.

    Args:
        original_challenge: The original challenge content
        defense_response: The defense response to the challenge
        round_number: Current dialogue round number

    Returns:
        Formatted prompt string for follow-up challenge
    """
    return f"""## 背景
作为检查官，你提出了以下质疑：

### 原质疑
{original_challenge}

被检查方提供了以下回复：

### 医方回复
{defense_response}

## 任务
这是第 {round_number} 轮对话，请根据医方回复进行深度追问。

追问原则：
1. 不接受简单敷衍的回复
2. 要求提供具体证据和时间节点
3. 指出回复中仍然存在的漏洞
4. 必要时可要求补充材料或说明

请生成追问内容，格式如下：

### 追问内容
- **追问重点**：[指出回复中需要进一步澄清的点]
- **具体质疑**：[进一步的质疑]
- **需要的证据**：[需要补充什么证据]
- **法规依据**：[引用相关条款]

请确保追问具有建设性，旨在查明事实真相。"""


def extract_challenges_from_response(llm_response: str) -> list[dict]:
    """Extract structured challenge data from LLM response.

    Args:
        llm_response: Raw LLM response text

    Returns:
        List of dictionaries with extracted challenge data
    """
    challenges = []
    current_challenge = None
    lines = llm_response.split("\n")

    for line in lines:
        line = line.strip()

        # Detect new challenge section
        if line.startswith("### 质疑点") or line.startswith("### 追问"):
            if current_challenge:
                challenges.append(current_challenge)
            # Extract title after "质疑点" or "追问"
            title = line.split("：", 1)[-1] if "：" in line else line.split("]", 1)[-1]
            current_challenge = {
                "title": title.strip(),
                "raw_section": [],
            }
        elif current_challenge is not None:
            if line.startswith("- **") or line.startswith("- "):
                current_challenge["raw_section"].append(line)
            elif line and not line.startswith("#") and not line.startswith("---"):
                # Continuation of previous content
                if current_challenge["raw_section"]:
                    current_challenge["raw_section"][-1] += " " + line

    if current_challenge:
        challenges.append(current_challenge)

    # Parse each challenge
    parsed_challenges = []
    for ch in challenges:
        parsed = _parse_challenge_section(ch.get("raw_section", []), ch.get("title", ""))
        if parsed:
            parsed_challenges.append(parsed)

    return parsed_challenges


def _parse_challenge_section(lines: list, default_title: str = "") -> dict:
    """Parse a challenge section from raw lines.

    Args:
        lines: Raw lines from the challenge section
        default_title: Default title if not found

    Returns:
        Parsed challenge dictionary
    """
    result = {
        "title": default_title,
        "challenge_type": "",
        "risk_level": "",
        "content": "",
        "legal_basis": "",
        "evidence_needed": "",
        "response_guidance": "",
    }

    for line in lines:
        line = line.strip().lstrip("- *")
        if line.startswith("**"):
            line = line.strip("* ")

        if "类型" in line or "challenge_type" in line.lower():
            result["challenge_type"] = line.split("：", 1)[-1].strip()
        elif "风险等级" in line or "risk_level" in line.lower():
            result["risk_level"] = line.split("：", 1)[-1].strip().lower()
        elif "质疑内容" in line or "具体质疑" in line or "追问重点" in line:
            result["content"] = line.split("：", 1)[-1].strip()
        elif "法规依据" in line or "依据" in line:
            result["legal_basis"] = line.split("：", 1)[-1].strip()
        elif "证据" in line or "补充" in line or "需要的证据" in line:
            result["evidence_needed"] = line.split("：", 1)[-1].strip()
        elif "建议" in line or "回复建议" in line:
            result["response_guidance"] = line.split("：", 1)[-1].strip()

    return result if result.get("content") or result.get("title") else None