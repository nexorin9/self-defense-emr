"""
规则加载器 - 从JSON文件加载合规规则和质疑模板
"""
import json
import os
from pathlib import Path
from typing import Dict, List, Any, Optional


class RuleLoader:
    """规则加载器，支持从JSON文件加载规则"""

    def __init__(self, data_dir: Optional[str] = None):
        """
        初始化规则加载器

        Args:
            data_dir: 数据目录路径，默认为项目根目录下的data文件夹
        """
        if data_dir is None:
            # 获取项目根目录
            current_file = Path(__file__).resolve()
            project_root = current_file.parent.parent
            data_dir = project_root / "data"
        else:
            data_dir = Path(data_dir)

        self.data_dir = data_dir
        self._accreditation_rules: Optional[Dict] = None
        self._medical_compliance_rules: Optional[Dict] = None
        self._challenge_templates: Optional[Dict] = None

    def load_accreditation_rules(self) -> Dict:
        """加载三级医院评审标准规则"""
        if self._accreditation_rules is None:
            rules_path = self.data_dir / "accreditation_rules.json"
            with open(rules_path, "r", encoding="utf-8") as f:
                self._accreditation_rules = json.load(f)
        return self._accreditation_rules

    def load_medical_compliance_rules(self) -> Dict:
        """加载病历书写规范与医保合规要求"""
        if self._medical_compliance_rules is None:
            rules_path = self.data_dir / "medical_compliance_rules.json"
            with open(rules_path, "r", encoding="utf-8") as f:
                self._medical_compliance_rules = json.load(f)
        return self._medical_compliance_rules

    def load_challenge_templates(self) -> Dict:
        """加载质疑点模板库"""
        if self._challenge_templates is None:
            templates_path = self.data_dir / "challenge_templates.json"
            with open(templates_path, "r", encoding="utf-8") as f:
                self._challenge_templates = json.load(f)
        return self._challenge_templates

    def get_all_rules(self) -> List[Dict[str, Any]]:
        """获取所有规则（合并 accreditation 和 compliance）"""
        accreditation = self.load_accreditation_rules()
        compliance = self.load_medical_compliance_rules()

        all_rules = []
        for rule in accreditation.get("rules", []):
            rule["source"] = "accreditation"
            all_rules.append(rule)
        for rule in compliance.get("rules", []):
            rule["source"] = "compliance"
            all_rules.append(rule)

        return all_rules

    def get_challenge_template(self, template_id: str) -> Optional[Dict]:
        """根据ID获取质疑模板"""
        templates = self.load_challenge_templates()
        for template in templates.get("templates", []):
            if template.get("id") == template_id:
                return template
        return None

    def get_all_challenge_templates(self) -> List[Dict]:
        """获取所有质疑模板"""
        templates = self.load_challenge_templates()
        return templates.get("templates", [])

    def get_rules_by_category(self, category: str) -> List[Dict[str, Any]]:
        """根据类别获取规则"""
        all_rules = self.get_all_rules()
        return [r for r in all_rules if r.get("category") == category]

    def get_rules_by_risk_level(self, risk_level: str) -> List[Dict[str, Any]]:
        """根据风险等级获取规则"""
        all_rules = self.get_all_rules()
        return [r for r in all_rules if r.get("risk_level") == risk_level]

    def reload(self) -> None:
        """重新加载所有规则（清除缓存）"""
        self._accreditation_rules = None
        self._medical_compliance_rules = None
        self._challenge_templates = None


# 全局单例
_default_loader: Optional[RuleLoader] = None


def get_rule_loader(data_dir: Optional[str] = None) -> RuleLoader:
    """获取全局规则加载器单例"""
    global _default_loader
    if _default_loader is None:
        _default_loader = RuleLoader(data_dir)
    return _default_loader


def reload_rules() -> None:
    """重新加载所有规则"""
    global _default_loader
    if _default_loader is not None:
        _default_loader.reload()
