#!/usr/bin/env python3
"""
Python分析后端入口脚本 - 通过stdin/stdout与Node.js CLI通信

接收JSON格式请求，调用病历分析模块，输出JSON格式结果。

协议：
- 输入：从stdin读取JSON请求
- 输出：向stdout输出JSON响应
- 错误：向stderr输出错误信息
"""

import sys
import json
import os
import traceback
from pathlib import Path
from typing import Any, Optional

# 添加项目根目录到Python路径
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

# 导入分析模块
from llm.client_factory import LLMClientFactory
from rules.rule_loader import RuleLoader
from rules.rule_matcher import RuleMatcher
from parsers.json_parser import JSONParser
from parsers.text_parser import TextParser
from models.medical_record import MedicalRecord
from generators.self_defense_generator import SelfDefenseGenerator
from generators.challenge_generator import ChallengeGenerator
from generators.challenge_prioritizer import ChallengePrioritizer
from dialogue.multi_round_manager import MultiRoundManager


def get_project_paths() -> dict[str, Path]:
    """获取项目路径字典"""
    return {
        "project_root": PROJECT_ROOT,
        "data_dir": PROJECT_ROOT / "data",
        "rules_dir": PROJECT_ROOT / "data",  # JSON files are in data/
    }


def load_compliance_rules() -> list[dict]:
    """加载合规规则"""
    paths = get_project_paths()
    rule_loader = RuleLoader(str(paths["rules_dir"]))
    rules = rule_loader.get_all_rules()
    return rules


def parse_medical_record(record_data: dict, text_content: Optional[str] = None) -> MedicalRecord:
    """解析病历数据

    Args:
        record_data: 病历数据（JSON格式或包含text字段）
        text_content: 纯文本病历内容

    Returns:
        MedicalRecord对象
    """
    # 检查是否有结构化数据
    if "patient_id" in record_data or "diagnoses" in record_data:
        # JSON格式病历
        parser = JSONParser()
        result = parser.parse(json.dumps(record_data))
        if result.medical_record:
            return result.medical_record
        raise ValueError(f"JSON解析失败: {result.errors}")
    elif "text" in record_data:
        # 纯文本病历
        parser = TextParser()
        result = parser.parse(record_data["text"])
        if result.medical_record:
            return result.medical_record
        raise ValueError(f"文本解析失败: {result.errors}")
    elif text_content:
        # 通过text_content参数传入
        parser = TextParser()
        return parser.parse(text_content)
    else:
        raise ValueError("无法解析病历数据：缺少必要字段")


def create_response(
    success: bool,
    action: str,
    request_id: str,
    output: Optional[str] = None,
    summary: Optional[str] = None,
    results: Optional[list] = None,
    error: Optional[str] = None,
    details: Optional[str] = None,
    # Interactive-specific fields
    self_defense: Optional[str] = None,
    challenges: Optional[str] = None,
    dialogue: Optional[str] = None,
    scores: Optional[dict] = None,
) -> dict:
    """创建标准响应格式

    Args:
        success: 是否成功
        action: 操作类型
        request_id: 请求ID
        output: 输出路径或内容
        summary: 摘要信息
        results: 批量结果
        error: 错误信息
        details: 详细错误
        self_defense: 自辩护内容（interactive模式）
        challenges: 质疑点内容（interactive模式）
        dialogue: 对话记录（interactive模式）
        scores: 评分结果（interactive模式）
    """
    resp = {
        "version": "1.0",
        "request_id": request_id,
        "success": success,
        "action": action,
    }
    if success:
        if output:
            resp["output"] = output
        if summary:
            resp["summary"] = summary
        if results is not None:
            resp["results"] = results
        # Interactive-specific fields
        if self_defense is not None:
            resp["selfDefense"] = self_defense
        if challenges is not None:
            resp["challenges"] = challenges
        if dialogue is not None:
            resp["dialogue"] = dialogue
        if scores is not None:
            resp["scores"] = scores
    else:
        resp["error"] = error or "未知错误"
        if details:
            resp["details"] = details
    return resp


def handle_health_check(request_id: str) -> dict:
    """处理健康检查请求"""
    try:
        # 检查Python环境和必要模块
        rules = load_compliance_rules()
        return create_response(
            success=True,
            action="health",
            request_id=request_id,
            summary=f"Python后端正常运行，已加载{len(rules)}条合规规则",
        )
    except Exception as e:
        return create_response(
            success=False,
            action="health",
            request_id=request_id,
            error=f"健康检查失败: {str(e)}",
        )


def handle_analyze(request: dict) -> dict:
    """处理病历分析请求

    请求格式：
    {
        "version": "1.0",
        "request_id": "xxx",
        "timestamp": 1234567890,
        "action": "analyze",
        "record": {...} 或 {"text": "..."},
        "format": "md" | "html" | "json",
        "rounds": 3,
        "temperature": 0.7,
        "output": "path/to/output.md"
    }
    """
    request_id = request.get("request_id", "unknown")
    record_data = request.get("record", {})
    output_format = request.get("format", "md")
    max_rounds = request.get("rounds", 3)
    temperature = request.get("temperature", 0.7)
    output_path = request.get("output", "")

    try:
        # 初始化LLM客户端
        llm_client = LLMClientFactory.create(
            provider=os.environ.get("LLM_PROVIDER", "anthropic"),
            api_key=os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("OPENAI_API_KEY"),
            temperature=temperature,
        )

        # 解析病历
        medical_record = parse_medical_record(record_data)

        # 加载合规规则
        compliance_rules = load_compliance_rules()

        # 规则匹配
        rule_matcher = RuleMatcher(compliance_rules)
        matched_rules = rule_matcher.match(medical_record)

        # 生成自辩护
        self_defense_gen = SelfDefenseGenerator(llm_client)
        defense_narrative = self_defense_gen.generate(
            medical_record=medical_record,
            compliance_rules=matched_rules,
        )

        # 生成质疑点
        challenge_gen = ChallengeGenerator(
            llm_client=llm_client,
            challenge_templates=[],
        )
        challenge_report = challenge_gen.generate(
            medical_record=medical_record,
            compliance_rules=matched_rules,
            self_defense_content=defense_narrative.summary,
        )

        # 质疑点排序
        prioritizer = ChallengePrioritizer()
        sorted_challenges = prioritizer.prioritize(challenge_report.get_open_challenges())

        # 多轮对话
        multi_round_mgr = MultiRoundManagerFactory = type(
            "MultiRoundManagerFactory", (), {
                "create_default": lambda llm, max_rounds=3: __import__(
                    "dialogue.multi_round_manager", fromlist=["MultiRoundManager"]
                ).MultiRoundManager(llm, max_rounds=max_rounds)
            }
        ).create_default(llm_client, max_rounds=max_rounds)

        multi_round_mgr.start_dialogue(sorted_challenges[:max_rounds])

        # 构建交互模式响应内容
        self_defense_text = defense_narrative.summary if hasattr(defense_narrative, 'summary') else str(defense_narrative)
        challenges_text = _format_challenges_text(sorted_challenges)
        dialogue_text = _generate_dialogue_summary(multi_round_mgr)
        scores_data = _extract_scores(defense_narrative)

        # 生成报告
        report_content = generate_report(
            medical_record=medical_record,
            defense_narrative=defense_narrative,
            challenge_report=challenge_report,
            dialogue_result=None,  # 简化处理
            output_format=output_format,
            output_path=output_path,
        )

        return create_response(
            success=True,
            action="analyze",
            request_id=request_id,
            output=output_path or report_content.get("output_path", ""),
            summary=report_content.get("summary", ""),
            # Interactive-specific fields
            self_defense=self_defense_text,
            challenges=challenges_text,
            dialogue=dialogue_text,
            scores=scores_data,
        )

    except Exception as e:
        tb = traceback.format_exc()
        return create_response(
            success=False,
            action="analyze",
            request_id=request_id,
            error=str(e),
            details=tb,
        )


def handle_batch(request: dict) -> dict:
    """处理批量分析请求

    请求格式：
    {
        "version": "1.0",
        "request_id": "xxx",
        "timestamp": 1234567890,
        "action": "batch",
        "records": [...],
        "format": "md" | "html" | "json",
        "rounds": 3,
        "temperature": 0.7,
        "output_dir": "path/to/output"
    }
    """
    request_id = request.get("request_id", "unknown")
    records_data = request.get("records", [])
    output_format = request.get("format", "md")
    max_rounds = request.get("rounds", 3)
    temperature = request.get("temperature", 0.7)
    output_dir = request.get("output_dir", "output")

    results = []
    errors = []

    try:
        # 创建输出目录
        Path(output_dir).mkdir(parents=True, exist_ok=True)

        # 初始化LLM客户端
        llm_client = LLMClientFactory.create(
            provider=os.environ.get("LLM_PROVIDER", "anthropic"),
            api_key=os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("OPENAI_API_KEY"),
            temperature=temperature,
        )

        # 加载合规规则
        compliance_rules = load_compliance_rules()

        for i, record_data in enumerate(records_data):
            try:
                # 解析病历
                medical_record = parse_medical_record(record_data)

                # 规则匹配
                rule_matcher = RuleMatcher(compliance_rules)
                matched_rules = rule_matcher.match(medical_record)

                # 生成自辩护
                self_defense_gen = SelfDefenseGenerator(llm_client)
                defense_narrative = self_defense_gen.generate(
                    medical_record=medical_record,
                    compliance_rules=matched_rules,
                )

                # 生成质疑点
                challenge_gen = ChallengeGenerator(
                    llm_client=llm_client,
                    challenge_templates=[],
                )
                challenge_report = challenge_gen.generate(
                    medical_record=medical_record,
                    compliance_rules=matched_rules,
                    self_defense_content=defense_narrative.summary,
                )

                # 生成报告
                output_path = f"{output_dir}/report_{i + 1}.{output_format}"
                report_content = generate_report(
                    medical_record=medical_record,
                    defense_narrative=defense_narrative,
                    challenge_report=challenge_report,
                    dialogue_result=None,
                    output_format=output_format,
                    output_path=output_path,
                )

                results.append({
                    "index": i,
                    "patient_id": medical_record.patient_id,
                    "output": output_path,
                    "challenges_count": len(challenge_report.get_open_challenges()),
                })

            except Exception as e:
                errors.append({
                    "index": i,
                    "error": str(e),
                })

        return create_response(
            success=len(errors) == 0,
            action="batch",
            request_id=request_id,
            results=results,
            summary=f"处理完成：成功{len(results)}个，失败{len(errors)}个",
        )

    except Exception as e:
        tb = traceback.format_exc()
        return create_response(
            success=False,
            action="batch",
            request_id=request_id,
            error=str(e),
            details=tb,
        )


def _format_challenges_text(challenges: list) -> str:
    """Format challenges list as readable text.

    Args:
        challenges: List of challenge objects

    Returns:
        Formatted text string
    """
    if not challenges:
        return "（无质疑点）"

    lines = []
    for i, challenge in enumerate(challenges[:10], 1):  # 最多显示10个
        risk = "🔴" if hasattr(challenge, 'risk_level') and str(challenge.risk_level) == "CRITICAL" else \
               "🟠" if hasattr(challenge, 'risk_level') and str(challenge.risk_level) == "HIGH" else \
               "🟡" if hasattr(challenge, 'risk_level') and str(challenge.risk_level) == "MEDIUM" else "🟢"
        title = challenge.title if hasattr(challenge, 'title') else f"质疑点{i}"
        lines.append(f"{i}. {risk} {title}")
        if hasattr(challenge, 'content') and challenge.content:
            content_preview = challenge.content[:200] + "..." if len(challenge.content) > 200 else challenge.content
            lines.append(f"   {content_preview}")
    return "\n".join(lines)


def _generate_dialogue_summary(multi_round_mgr) -> str:
    """Generate dialogue summary text.

    Args:
        multi_round_mgr: MultiRoundManager instance

    Returns:
        Dialogue summary text
    """
    try:
        summary = multi_round_mgr.get_dialogue_summary()
        if not summary:
            return "（无对话记录）"

        state_info = summary.get("state", {})
        history_info = summary.get("history", {})

        lines = []
        lines.append(f"对话状态: {state_info.get('phase', 'unknown')}")

        challenge_ids = state_info.get("challenges_being_discussed", [])
        if challenge_ids:
            lines.append(f"当前讨论质疑点: {len(challenge_ids)}个")

        return "\n".join(lines) if lines else "（无对话详情）"
    except Exception:
        return "（对话生成中）"


def _extract_scores(defense_narrative) -> dict:
    """Extract scores from defense narrative.

    Args:
        defense_narrative: Defense narrative object

    Returns:
        Dictionary of scores
    """
    scores = {
        "completeness": "N/A",
        "consistency": "N/A",
        "explainability": "N/A",
        "overall": "N/A",
    }

    if not defense_narrative:
        return scores

    # Extract overall strength score
    if hasattr(defense_narrative, 'overall_strength_score'):
        try:
            scores["overall"] = f"{defense_narrative.overall_strength_score:.1f}/100"
        except (ValueError, TypeError):
            pass

    # Extract dimension scores if available
    if hasattr(defense_narrative, 'dimension_scores'):
        dim_scores = defense_narrative.dimension_scores
        if isinstance(dim_scores, dict):
            scores["completeness"] = dim_scores.get("completeness", "N/A")
            scores["consistency"] = dim_scores.get("consistency", "N/A")
            scores["explainability"] = dim_scores.get("explainability", "N/A")

    return scores


def generate_report(
    medical_record: MedicalRecord,
    defense_narrative,
    challenge_report,
    dialogue_result,
    output_format: str,
    output_path: str,
) -> dict:
    """生成分析报告

    Args:
        medical_record: 病历对象
        defense_narrative: 自辩护对象
        challenge_report: 质疑点报告
        dialogue_result: 对话结果
        output_format: 输出格式
        output_path: 输出路径

    Returns:
        包含output_path和summary的字典
    """
    from datetime import datetime

    # 生成报告内容
    lines = []
    lines.append("# 病历自辩护分析报告")
    lines.append("")
    lines.append(f"**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append("")

    # 病历摘要
    lines.append("## 病历摘要")
    lines.append("")
    if medical_record.patient_id:
        lines.append(f"- 患者ID: {medical_record.patient_id}")
    if medical_record.patient_name:
        lines.append(f"- 患者姓名: {medical_record.patient_name}")
    if medical_record.gender and medical_record.age:
        lines.append(f"- 性别/年龄: {medical_record.gender}/{medical_record.age}{medical_record.age_unit}")
    if medical_record.department:
        lines.append(f"- 科室: {medical_record.department}")
    lines.append("")

    # 自辩护内容
    lines.append("## 自辩护内容")
    lines.append("")
    if defense_narrative and hasattr(defense_narrative, 'summary'):
        lines.append(defense_narrative.summary)
    else:
        lines.append("（未能生成自辩护内容）")
    lines.append("")

    # 质疑点
    lines.append("## 潜在质疑点")
    lines.append("")
    if challenge_report and hasattr(challenge_report, 'challenges'):
        for challenge in challenge_report.challenges[:10]:  # 最多显示10个
            risk_emoji = {"CRITICAL": "🔴", "HIGH": "🟠", "MEDIUM": "🟡", "LOW": "🟢"}.get(
                challenge.risk_level.value if hasattr(challenge.risk_level, 'value') else str(challenge.risk_level),
                "⚪"
            )
            lines.append(f"### {risk_emoji} {challenge.title}")
            lines.append("")
            lines.append(challenge.content)
            lines.append("")
    else:
        lines.append("（无质疑点）")
    lines.append("")

    # 辩护强度评分
    if defense_narrative and hasattr(defense_narrative, 'overall_strength_score'):
        lines.append("## 辩护强度评分")
        lines.append("")
        score = defense_narrative.overall_strength_score
        lines.append(f"- 综合评分: {score:.1f}/100")
        lines.append("")

    report_content = "\n".join(lines)

    # 保存报告
    if output_path:
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(report_content)

    return {
        "output_path": output_path,
        "summary": f"分析完成：{len(challenge_report.challenges) if challenge_report and hasattr(challenge_report, 'challenges') else 0}个质疑点",
    }


def main():
    """主函数：读取请求、处理、输出响应"""
    try:
        # 读取stdin中的JSON请求
        input_data = sys.stdin.read().strip()

        if not input_data:
            print(json.dumps(create_response(
                success=False,
                action="unknown",
                request_id="",
                error="未收到输入数据",
            ), ensure_ascii=False))
            sys.exit(1)

        # 解析请求
        try:
            request = json.loads(input_data)
        except json.JSONDecodeError as e:
            print(json.dumps(create_response(
                success=False,
                action="unknown",
                request_id="",
                error=f"JSON解析失败: {str(e)}",
            ), ensure_ascii=False))
            sys.exit(1)

        # 验证请求版本
        version = request.get("version", "1.0")
        if version != "1.0":
            print(json.dumps(create_response(
                success=False,
                action=request.get("action", "unknown"),
                request_id=request.get("request_id", ""),
                error=f"不支持的协议版本: {version}",
            ), ensure_ascii=False))
            sys.exit(1)

        # 根据action处理请求
        action = request.get("action", "")

        if action == "health":
            response = handle_health_check(request.get("request_id", ""))
        elif action == "analyze":
            response = handle_analyze(request)
        elif action == "batch":
            response = handle_batch(request)
        else:
            response = create_response(
                success=False,
                action=action,
                request_id=request.get("request_id", ""),
                error=f"未知的action: {action}",
            )

        # 输出响应
        print(json.dumps(response, ensure_ascii=False), flush=True)

    except Exception as e:
        error_response = create_response(
            success=False,
            action="unknown",
            request_id="",
            error=f"后端错误: {str(e)}",
            details=traceback.format_exc(),
        )
        print(json.dumps(error_response, ensure_ascii=False), flush=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
