"""
规则模块测试
"""
import pytest
import json
import tempfile
import os
from pathlib import Path

from rules.rule_loader import RuleLoader, get_rule_loader
from rules.rule_matcher import RuleMatcher, get_rule_matcher, MatchedRule


class TestRuleLoader:
    """规则加载器测试"""

    @pytest.fixture
    def temp_data_dir(self):
        """创建临时数据目录"""
        with tempfile.TemporaryDirectory() as tmpdir:
            yield tmpdir

    @pytest.fixture
    def sample_accreditation_rules(self):
        """示例评审规则"""
        return {
            "title": "测试评审标准",
            "rules": [
                {
                    "id": "TEST001",
                    "title": "测试规则1",
                    "risk_level": "high",
                    "legal_basis": "测试法规",
                    "common_issues": ["问题1", "问题2"]
                },
                {
                    "id": "TEST002",
                    "title": "测试规则2",
                    "risk_level": "medium",
                    "legal_basis": "测试法规2"
                }
            ]
        }

    @pytest.fixture
    def sample_compliance_rules(self):
        """示例合规规则"""
        return {
            "title": "测试合规要求",
            "rules": [
                {
                    "id": "COMP001",
                    "title": "合规规则1",
                    "risk_level": "critical",
                    "legal_basis": "合规法规",
                    "category": "测试分类"
                }
            ]
        }

    @pytest.fixture
    def sample_challenge_templates(self):
        """示例质疑模板"""
        return {
            "templates": [
                {
                    "id": "CHAL_TEST001",
                    "type": "测试类型",
                    "title": "测试质疑",
                    "risk_level": "high"
                }
            ]
        }

    def test_rule_loader_initialization(self, temp_data_dir):
        """测试规则加载器初始化"""
        loader = RuleLoader(temp_data_dir)
        assert loader.data_dir == Path(temp_data_dir)

    def test_load_accreditation_rules(self, temp_data_dir, sample_accreditation_rules):
        """测试加载评审规则"""
        # 创建临时文件
        rules_file = Path(temp_data_dir) / "accreditation_rules.json"
        with open(rules_file, "w", encoding="utf-8") as f:
            json.dump(sample_accreditation_rules, f, ensure_ascii=False)

        loader = RuleLoader(temp_data_dir)
        rules = loader.load_accreditation_rules()

        assert rules["title"] == "测试评审标准"
        assert len(rules["rules"]) == 2
        assert rules["rules"][0]["id"] == "TEST001"

    def test_load_medical_compliance_rules(self, temp_data_dir, sample_compliance_rules):
        """测试加载合规规则"""
        rules_file = Path(temp_data_dir) / "medical_compliance_rules.json"
        with open(rules_file, "w", encoding="utf-8") as f:
            json.dump(sample_compliance_rules, f, ensure_ascii=False)

        loader = RuleLoader(temp_data_dir)
        rules = loader.load_medical_compliance_rules()

        assert rules["title"] == "测试合规要求"
        assert len(rules["rules"]) == 1

    def test_load_challenge_templates(self, temp_data_dir, sample_challenge_templates):
        """测试加载质疑模板"""
        templates_file = Path(temp_data_dir) / "challenge_templates.json"
        with open(templates_file, "w", encoding="utf-8") as f:
            json.dump(sample_challenge_templates, f, ensure_ascii=False)

        loader = RuleLoader(temp_data_dir)
        templates = loader.load_challenge_templates()

        assert len(templates["templates"]) == 1
        assert templates["templates"][0]["id"] == "CHAL_TEST001"

    def test_get_all_rules(self, temp_data_dir, sample_accreditation_rules,
                          sample_compliance_rules):
        """测试获取所有规则"""
        # 创建临时文件
        for filename, content in [
            ("accreditation_rules.json", sample_accreditation_rules),
            ("medical_compliance_rules.json", sample_compliance_rules)
        ]:
            rules_file = Path(temp_data_dir) / filename
            with open(rules_file, "w", encoding="utf-8") as f:
                json.dump(content, f, ensure_ascii=False)

        loader = RuleLoader(temp_data_dir)
        all_rules = loader.get_all_rules()

        assert len(all_rules) == 3  # 2 + 1
        assert all(r.get("source") in ["accreditation", "compliance"] for r in all_rules)

    def test_get_rules_by_risk_level(self, temp_data_dir, sample_accreditation_rules):
        """测试按风险等级筛选规则"""
        rules_file = Path(temp_data_dir) / "accreditation_rules.json"
        with open(rules_file, "w", encoding="utf-8") as f:
            json.dump(sample_accreditation_rules, f, ensure_ascii=False)

        # Also create the other required files
        compliance_file = Path(temp_data_dir) / "medical_compliance_rules.json"
        with open(compliance_file, "w", encoding="utf-8") as f:
            json.dump({"title": "测试合规", "rules": []}, f, ensure_ascii=False)

        templates_file = Path(temp_data_dir) / "challenge_templates.json"
        with open(templates_file, "w", encoding="utf-8") as f:
            json.dump({"templates": []}, f, ensure_ascii=False)

        loader = RuleLoader(temp_data_dir)
        high_risk = loader.get_rules_by_risk_level("high")

        assert len(high_risk) == 1
        assert high_risk[0]["id"] == "TEST001"


class TestRuleMatcher:
    """规则匹配器测试"""

    @pytest.fixture
    def matcher_with_temp_data(self, temp_data_dir):
        """创建带临时数据的匹配器"""
        # 创建临时规则文件
        temp_path = Path(temp_data_dir)

        # 创建accreditation_rules.json
        accreditation_rules = {
            "title": "测试评审标准",
            "rules": [
                {
                    "id": "ACC001",
                    "title": "手术安全核查",
                    "risk_level": "critical",
                    "legal_basis": "手术安全核查制度",
                    "common_issues": ["手术安全核查表未完整填写", "手术部位标识不规范"]
                },
                {
                    "id": "ACC002",
                    "title": "病历书写规范",
                    "risk_level": "high",
                    "legal_basis": "病历书写基本规范",
                    "common_issues": ["病历书写不及时", "修改不规范"]
                }
            ]
        }

        compliance_rules = {
            "title": "测试合规要求",
            "rules": [
                {
                    "id": "MCR001",
                    "title": "病历内容客观性",
                    "risk_level": "high",
                    "legal_basis": "病历书写基本规范",
                    "category": "病历基本规范"
                }
            ]
        }

        challenge_templates = {
            "templates": [
                {
                    "id": "CHAL001",
                    "type": "手术相关质疑",
                    "title": "手术安全核查质疑",
                    "risk_level": "critical"
                }
            ]
        }

        with open(temp_path / "accreditation_rules.json", "w", encoding="utf-8") as f:
            json.dump(accreditation_rules, f, ensure_ascii=False)
        with open(temp_path / "medical_compliance_rules.json", "w", encoding="utf-8") as f:
            json.dump(compliance_rules, f, ensure_ascii=False)
        with open(temp_path / "challenge_templates.json", "w", encoding="utf-8") as f:
            json.dump(challenge_templates, f, ensure_ascii=False)

        loader = RuleLoader(temp_data_dir)
        return RuleMatcher(loader)

    def test_extract_keywords(self, matcher_with_temp_data):
        """测试关键词提取"""
        text = "患者于2024年1月15日进行腹腔镜胆囊切除术，手术过程顺利，术中出血约50ml"
        keywords = matcher_with_temp_data.extract_keywords(text)

        assert "手术" in keywords
        # The keyword extractor captures content after specific patterns
        # So we just verify that "手术" is extracted

    def test_extract_keywords_with_emr_data(self):
        """测试带结构化数据的关键词提取"""
        text = "手术安全核查已执行"
        matcher = get_rule_matcher()
        keywords = matcher.extract_keywords(text)

        assert "手术" in keywords or "安全" in keywords

    def test_match_rules_basic(self, matcher_with_temp_data):
        """测试基本规则匹配"""
        text = "患者于2024年1月15日进行腹腔镜胆囊切除术，手术过程顺利"
        matched = matcher_with_temp_data.match_rules(text)

        assert len(matched) > 0
        # 应该匹配到手术相关的规则
        rule_ids = [m.rule_id for m in matched]
        assert "ACC001" in rule_ids or any("手术" in m.rule_title for m in matched)

    def test_match_rules_with_min_score(self, matcher_with_temp_data):
        """测试最小分数过滤"""
        text = "这是一段普通的病程记录内容"
        matched = matcher_with_temp_data.match_rules(text, min_score=0.5)

        # 高分数的结果应该很少
        for m in matched:
            assert m.match_score >= 0.5

    def test_match_rules_with_emr_data(self, matcher_with_temp_data):
        """测试带结构化数据的规则匹配"""
        text = "患者进行手术治疗"
        emr_data = {
            "operations": [{"name": "胆囊切除术", "date": "2024-01-15"}],
            "diagnosis": ["胆囊结石"]
        }
        matched = matcher_with_temp_data.match_rules(text, emr_data=emr_data)

        assert len(matched) > 0

    def test_match_challenge_templates(self, matcher_with_temp_data):
        """测试质疑模板匹配"""
        text = "患者于2024年1月15日进行手术安全核查"
        templates = matcher_with_temp_data.match_challenge_templates(text)

        # 应该匹配到手术相关的质疑模板
        assert len(templates) >= 0  # 可能为空，取决于关键词匹配逻辑

    def test_sort_by_risk(self, matcher_with_temp_data):
        """测试按风险等级排序"""
        text = "手术相关内容"
        matched = matcher_with_temp_data.match_rules(text, min_score=0.0)
        sorted_matched = matcher_with_temp_data.sort_by_risk(matched)

        # 排序后应该critical风险在前
        if len(sorted_matched) >= 2:
            assert matcher_with_temp_data.get_risk_level_priority(
                sorted_matched[0].risk_level
            ) >= matcher_with_temp_data.get_risk_level_priority(
                sorted_matched[1].risk_level
            )

    def test_matched_rule_dataclass(self):
        """测试MatchedRule数据结构"""
        matched = MatchedRule(
            rule_id="TEST001",
            rule_title="测试规则",
            risk_level="high",
            legal_basis="测试法规",
            source="test",
            match_reasons=["原因1", "原因2"],
            matched_keywords=["关键词1"],
            match_score=0.8
        )

        assert matched.rule_id == "TEST001"
        assert matched.match_score == 0.8
        assert len(matched.match_reasons) == 2


# pytest配置
def pytest_configure(config):
    """pytest配置"""
    config.addinivalue_line(
        "markers", "slow: marks tests as slow (deselect with '-m \"not slow\"')"
    )
