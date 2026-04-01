"""
规则匹配器 - 根据病历内容匹配相关合规规则
"""
import re
from typing import Dict, List, Any, Optional, Set
from dataclasses import dataclass

from rules.rule_loader import RuleLoader, get_rule_loader


@dataclass
class MatchedRule:
    """匹配的规则结果"""
    rule_id: str
    rule_title: str
    risk_level: str
    legal_basis: str
    source: str
    match_reasons: List[str]
    matched_keywords: List[str]
    match_score: float


class RuleMatcher:
    """规则匹配器，根据病历内容匹配相关规则"""

    # 关键词到规则类别的映射
    KEYWORD_CATEGORY_MAP = {
        "病历书写": ["MCR001", "MCR002", "MCR008", "MCR009", "MCR010"],
        "知情同意": ["MCR005"],
        "手术": ["ACC004", "MCR001", "MCR003"],
        "输血": ["ACC008", "MCR012"],
        "危急值": ["ACC005", "CHAL010"],
        "诊断": ["MCR003", "MCR006", "CHAL006"],
        "医嘱": ["MCR004", "MCR007"],
        "医保": ["MCR006", "MCR007", "CHAL007", "CHAL009"],
        "DRG": ["MCR007", "CHAL009"],
        "感染": ["ACC009"],
        "护理": ["ACC006"],
        "处方": ["ACC007"],
        "输血前": ["MCR012", "CHAL012"],
        "手术安全核查": ["ACC004", "CHAL005"],
        "修改": ["ACC003", "MCR001"],
        "签名": ["MCR008", "CHAL008"],
        "时效": ["MCR002", "CHAL001"],
        "完整": ["CHAL002"],
        "矛盾": ["CHAL003"],
        "合理": ["CHAL004"],
        "格式": ["CHAL011"],
    }

    # 风险等级优先级
    RISK_LEVEL_PRIORITY = {
        "critical": 4,
        "high": 3,
        "medium": 2,
        "low": 1,
    }

    def __init__(self, rule_loader: Optional[RuleLoader] = None):
        """
        初始化规则匹配器

        Args:
            rule_loader: 规则加载器实例
        """
        self.rule_loader = rule_loader or get_rule_loader()
        self._rules_cache: Optional[List[Dict]] = None
        self._templates_cache: Optional[List[Dict]] = None

    def _get_all_rules(self) -> List[Dict]:
        """获取所有规则（带缓存）"""
        if self._rules_cache is None:
            self._rules_cache = self.rule_loader.get_all_rules()
        return self._rules_cache

    def _get_all_templates(self) -> List[Dict]:
        """获取所有模板（带缓存）"""
        if self._templates_cache is None:
            self._templates_cache = self.rule_loader.get_all_challenge_templates()
        return self._templates_cache

    def extract_keywords(self, text: str) -> Set[str]:
        """
        从文本中提取关键词

        Args:
            text: 病历文本内容

        Returns:
            提取的关键词集合
        """
        keywords = set()

        # 中文关键词模式
        chinese_patterns = [
            r"手术[日期时间]?[为]?\d{4}[年]\d{1,2}[月]\d{1,2}",
            r"手术名称?[：:]?(.+?)(?=,|。|\n|$)",
            r"诊断[：:]?(.+?)(?=,|。|\n|$)",
            r"治疗[方案]?[：:]?(.+?)(?=,|。|\n|$)",
            r"用药[：:]?(.+?)(?=,|。|\n|$)",
            r"知情同意",
            r"手术安全核查",
            r"危急值",
            r"病程记录",
            r"入院记录",
            r"出院记录",
            r"死亡讨论",
            r"输血",
            r"麻醉",
            r"抗菌药物",
            r"辅助用药",
            r"超说明书",
            r"病历修改",
            r"补记",
            r"签名",
            r"授权委托",
            r"自费",
            r"医保",
            r"DRG",
            r"DIP",
            r"主要诊断",
            r"其他诊断",
            r"手术操作",
            r"离院方式",
            r"感染",
            r"医院感染",
        ]

        for pattern in chinese_patterns:
            matches = re.findall(pattern, text)
            if matches:
                keywords.update(matches)

        # 添加基本关键词
        basic_keywords = ["手术", "输血", "诊断", "医嘱", "病程", "知情", "同意",
                         "麻醉", "急救", "抢救", "会诊", "出院", "入院", "体温",
                         "血压", "心率", "护理", "用药", "检查", "检验", "影像",
                         "超声", "CT", "MRI", "X线", "病历", "签名", "修改"]
        for kw in basic_keywords:
            if kw in text:
                keywords.add(kw)

        return keywords

    def calculate_match_score(self, rule: Dict, keywords: Set[str],
                            emr_data: Dict) -> float:
        """
        计算规则与病历的匹配分数

        Args:
            rule: 规则字典
            keywords: 病历关键词集合
            emr_data: 病历结构化数据

        Returns:
            匹配分数 0.0-1.0
        """
        score = 0.0
        match_reasons = []

        # 检查规则中的常见问题是否与关键词匹配
        common_issues = rule.get("common_issues", [])
        for issue in common_issues:
            issue_keywords = self.extract_keywords(issue)
            overlap = keywords.intersection(issue_keywords)
            if overlap:
                score += 0.2 * len(overlap)
                match_reasons.extend(overlap)

        # 检查病历数据中的关键字段
        if emr_data:
            # 诊断相关
            if "diagnosis" in emr_data and rule.get("category") in ["诊断与医嘱", "医保合规"]:
                score += 0.3

            # 手术相关
            if "operations" in emr_data and rule.get("id") in ["ACC004", "MCR001"]:
                if emr_data["operations"]:
                    score += 0.5

            # 知情同意相关
            if "consents" in emr_data and "知情" in str(rule):
                score += 0.3

            # 输血相关
            if "transfusions" in emr_data and rule.get("id") in ["ACC008", "MCR012"]:
                if emr_data.get("transfusions"):
                    score += 0.5

        # 限制分数上限
        return min(score, 1.0)

    def match_rules(self, text: str, emr_data: Optional[Dict] = None,
                   min_score: float = 0.1) -> List[MatchedRule]:
        """
        匹配与病历内容相关的规则

        Args:
            text: 病历文本内容
            emr_data: 病历结构化数据（可选）
            min_score: 最小匹配分数阈值

        Returns:
            匹配的规则列表，按分数降序排列
        """
        if emr_data is None:
            emr_data = {}

        keywords = self.extract_keywords(text)
        all_rules = self._get_all_rules()

        matched_rules = []
        for rule in all_rules:
            score = self.calculate_match_score(rule, keywords, emr_data)
            if score >= min_score:
                matched = MatchedRule(
                    rule_id=rule.get("id", ""),
                    rule_title=rule.get("title", ""),
                    risk_level=rule.get("risk_level", "medium"),
                    legal_basis=rule.get("legal_basis", ""),
                    source=rule.get("source", "unknown"),
                    match_reasons=[],
                    matched_keywords=[],
                    match_score=score,
                )
                matched_rules.append(matched)

        # 按分数降序排列
        matched_rules.sort(key=lambda x: x.match_score, reverse=True)

        return matched_rules

    def match_challenge_templates(self, text: str,
                                  risk_level_filter: Optional[str] = None) -> List[Dict]:
        """
        匹配适用的质疑模板

        Args:
            text: 病历文本内容
            risk_level_filter: 风险等级过滤（可选）

        Returns:
            匹配的质疑模板列表
        """
        keywords = self.extract_keywords(text)
        all_templates = self._get_all_templates()

        matched_templates = []
        for template in all_templates:
            # 风险等级过滤
            if risk_level_filter and template.get("risk_level") != risk_level_filter:
                continue

            # 检查模板类型是否与关键词匹配
            template_type = template.get("type", "")
            type_keywords = self.extract_keywords(template_type)
            if type_keywords.intersection(keywords):
                matched_templates.append(template)
            elif keywords:  # 有关键词但没有精确匹配
                # 检查模板ID是否在KEYWORD_CATEGORY_MAP中
                template_id = template.get("id")
                if template_id in self.KEYWORD_CATEGORY_MAP.values():
                    matched_templates.append(template)

        return matched_templates

    def get_risk_level_priority(self, risk_level: str) -> int:
        """获取风险等级优先级"""
        return self.RISK_LEVEL_PRIORITY.get(risk_level.lower(), 0)

    def sort_by_risk(self, matched_rules: List[MatchedRule]) -> List[MatchedRule]:
        """按风险等级排序"""
        return sorted(
            matched_rules,
            key=lambda x: (self.get_risk_level_priority(x.risk_level), x.match_score),
            reverse=True
        )


# 全局单例
_default_matcher: Optional[RuleMatcher] = None


def get_rule_matcher(rule_loader: Optional[RuleLoader] = None) -> RuleMatcher:
    """获取全局规则匹配器单例"""
    global _default_matcher
    if _default_matcher is None:
        _default_matcher = RuleMatcher(rule_loader)
    return _default_matcher
