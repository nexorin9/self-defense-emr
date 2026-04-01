"""Challenge generator for creating inspector-level questions from medical records."""

import uuid
from datetime import datetime
from typing import Optional

from llm.base_client import BaseLLMClient, LLMResponse
from models.challenge import (
    ChallengePoint,
    ChallengeReport,
    ChallengeType,
    RiskLevel,
    ChallengeStatus,
    LegalReference,
)
from models.medical_record import MedicalRecord
from prompts.challenge_prompt import (
    CHALLENGE_SYSTEM_PROMPT,
    build_challenge_prompt,
    build_single_rule_challenge_prompt,
    extract_challenges_from_response,
)


class ChallengeGenerator:
    """Generates inspector-level challenges for medical records."""

    def __init__(
        self,
        llm_client: BaseLLMClient,
        challenge_templates: list[dict],
        enable_structured_output: bool = True,
    ):
        """Initialize challenge generator.

        Args:
            llm_client: LLM client for generating challenges
            challenge_templates: List of challenge templates from JSON
            enable_structured_output: Whether to enable structured output parsing
        """
        self.llm_client = llm_client
        self.challenge_templates = challenge_templates
        self.enable_structured_output = enable_structured_output

    def generate(
        self,
        medical_record: MedicalRecord,
        compliance_rules: list[dict],
        self_defense_content: Optional[str] = None,
        max_challenges: int = 10,
    ) -> ChallengeReport:
        """Generate challenge report for a medical record.

        Args:
            medical_record: The medical record to challenge
            compliance_rules: List of compliance rules to check
            self_defense_content: Optional self-defense narrative
            max_challenges: Maximum number of challenges to generate

        Returns:
            ChallengeReport with generated challenges
        """
        # Build medical record summary
        record_summary = self._summarize_medical_record(medical_record)

        # Build prompt
        prompt = build_challenge_prompt(
            medical_record_summary=record_summary,
            compliance_rules=compliance_rules,
            self_defense_content=self_defense_content,
            max_challenges=max_challenges,
        )

        # Generate response from LLM
        response = self.llm_client.generate(
            prompt=prompt,
            system_prompt=CHALLENGE_SYSTEM_PROMPT,
        )

        # Create challenge report from response
        report = self._create_report_from_response(
            response=response,
            medical_record=medical_record,
            compliance_rules=compliance_rules,
        )

        return report

    def generate_for_single_rule(
        self,
        medical_record: MedicalRecord,
        rule: dict,
        medical_record_text: str,
    ) -> list[ChallengePoint]:
        """Generate challenges for a single compliance rule.

        Args:
            medical_record: The medical record
            rule: The specific compliance rule
            medical_record_text: Raw or summarized text of the record

        Returns:
            List of ChallengePoint objects for the rule
        """
        # Find matching template if any
        template = self._find_matching_template(rule)

        prompt = build_single_rule_challenge_prompt(
            medical_record_text=medical_record_text,
            rule=rule,
            challenge_template=template,
        )

        response = self.llm_client.generate(
            prompt=prompt,
            system_prompt=CHALLENGE_SYSTEM_PROMPT,
        )

        challenges = self._parse_challenges_from_response(response, rule)

        return challenges

    def generate_follow_up(
        self,
        original_challenge: ChallengePoint,
        defense_response: str,
        round_number: int,
    ) -> str:
        """Generate follow-up question based on defense response.

        Args:
            original_challenge: The original challenge
            defense_response: The response to the challenge
            round_number: Current dialogue round

        Returns:
            Follow-up question text
        """
        from prompts.challenge_prompt import build_rebuttal_challenge_prompt

        prompt = build_rebuttal_challenge_prompt(
            original_challenge=original_challenge.content,
            defense_response=defense_response,
            round_number=round_number,
        )

        response = self.llm_client.generate(
            prompt=prompt,
            system_prompt=CHALLENGE_SYSTEM_PROMPT,
        )

        return response.content if not response.is_error else ""

    def _summarize_medical_record(self, record: MedicalRecord) -> str:
        """Create a text summary of the medical record for prompt.

        Args:
            record: Medical record to summarize

        Returns:
            Formatted summary text
        """
        parts = []

        # Basic info
        parts.append("【基本信息】")
        if record.patient_id:
            parts.append(f"患者ID: {record.patient_id}")
        if record.gender and record.age:
            parts.append(f"性别/年龄: {record.gender}/{record.age}{record.age_unit}")
        if record.department:
            parts.append(f"科室: {record.department}")
        if record.admission_date:
            parts.append(f"入院日期: {record.admission_date.strftime('%Y-%m-%d')}")
        if record.hospitalization_days:
            parts.append(f"住院天数: {record.hospitalization_days}天")
        parts.append("")

        # Chief complaint
        if record.chief_complaint:
            parts.append("【主诉】")
            parts.append(record.chief_complaint)
            parts.append("")

        # Diagnoses
        if record.diagnoses:
            parts.append("【诊断】")
            for diag in record.diagnoses:
                diag_str = f"- {diag.name}"
                if diag.code:
                    diag_str += f" (ICD-10: {diag.code})"
                parts.append(diag_str)
            parts.append("")

        # Surgeries
        if record.surgeries:
            parts.append("【手术/操作】")
            for surg in record.surgeries:
                parts.append(f"- {surg.name}")
                if surg.surgery_date:
                    parts.append(f"  日期: {surg.surgery_date.strftime('%Y-%m-%d')}")
                if surg.anesthesia:
                    parts.append(f"  麻醉: {surg.anesthesia}")
            parts.append("")

        # Medications
        if record.medications:
            parts.append("【用药】")
            for med in record.medications:
                parts.append(f"- {med.name} {med.dosage} {med.route} {med.frequency}")
            parts.append("")

        # Progress notes
        if record.progress_notes:
            parts.append(f"【病程记录】共{len(record.progress_notes)}次")
            for note in record.progress_notes[:3]:  # First 3 notes
                parts.append(f"- {note.note_type}: {note.content[:100]}...")
            parts.append("")

        # Lab results
        if record.lab_results:
            abnormal = [r for r in record.lab_results if r.is_abnormal]
            if abnormal:
                parts.append("【异常检验】")
                for lab in abnormal[:5]:
                    parts.append(f"- {lab.test_name}: {lab.value}")
                parts.append("")

        # Physical examination
        if record.physical_examination:
            parts.append("【体格检查】")
            pe = record.physical_examination
            if pe.temperature:
                parts.append(f"体温: {pe.temperature}℃")
            if pe.blood_pressure_systolic and pe.blood_pressure_diastolic:
                parts.append(f"血压: {pe.blood_pressure_systolic}/{pe.blood_pressure_diastolic}mmHg")
            parts.append("")

        # Raw text if no structured data
        if record.raw_text and not record.diagnoses and not record.medications:
            parts.append("【原始病历内容】")
            parts.append(record.raw_text[:2000])

        return "\n".join(parts)

    def _create_report_from_response(
        self,
        response: LLMResponse,
        medical_record: MedicalRecord,
        compliance_rules: list[dict],
    ) -> ChallengeReport:
        """Create ChallengeReport from LLM response.

        Args:
            response: LLM response object
            medical_record: Source medical record
            compliance_rules: Rules that were checked

        Returns:
            Structured ChallengeReport
        """
        report = ChallengeReport(
            report_id=str(uuid.uuid4())[:8],
            medical_record_id=medical_record.patient_id,
        )

        if response.is_error:
            report.compliance_gaps.append(f"生成失败: {response.error}")
            return report

        # Extract challenges from response
        parsed_challenges = extract_challenges_from_response(response.content)

        for parsed in parsed_challenges:
            challenge = self._create_challenge_from_parsed(
                parsed=parsed,
                compliance_rules=compliance_rules,
            )
            if challenge:
                report.add_challenge(challenge)
                report.based_on_rules.extend(challenge.related_rules)

        # Calculate overall risk
        report.calculate_overall_risk()

        # Identify compliance gaps
        for challenge in report.get_open_challenges():
            if challenge.risk_level in [RiskLevel.CRITICAL, RiskLevel.HIGH]:
                report.compliance_gaps.append(
                    f"{challenge.challenge_type.value}: {challenge.title}"
                )

        report.based_on_rules = list(set(report.based_on_rules))

        return report

    def _create_challenge_from_parsed(
        self,
        parsed: dict,
        compliance_rules: list[dict],
    ) -> Optional[ChallengePoint]:
        """Create ChallengePoint from parsed response data.

        Args:
            parsed: Parsed challenge dictionary
            compliance_rules: Available compliance rules

        Returns:
            ChallengePoint object or None
        """
        # Map challenge type string to enum
        type_mapping = {
            "时效性": ChallengeType.TIMELINESS,
            "timeliness": ChallengeType.TIMELINESS,
            "完整性": ChallengeType.COMPLETENESS,
            "completeness": ChallengeType.COMPLETENESS,
            "一致性": ChallengeType.CONSISTENCY,
            "consistency": ChallengeType.CONSISTENCY,
            "合理性": ChallengeType.REASONABLENESS,
            "reasonableness": ChallengeType.REASONABLENESS,
            "合规性": ChallengeType.COMPLIANCE,
            "compliance": ChallengeType.COMPLIANCE,
            "签名": ChallengeType.SIGNATURE,
            "signature": ChallengeType.SIGNATURE,
            "drg": ChallengeType.DRG,
            "DRG": ChallengeType.DRG,
            "知情同意": ChallengeType.CONSENT,
            "consent": ChallengeType.CONSENT,
            "危急值": ChallengeType.CRITICAL_VALUE,
            "critical_value": ChallengeType.CRITICAL_VALUE,
            "输血": ChallengeType.TRANSFUSION,
            "transfusion": ChallengeType.TRANSFUSION,
            "格式化": ChallengeType.FORMATTED,
            "formatted": ChallengeType.FORMATTED,
        }

        # Map risk level string to enum
        risk_mapping = {
            "critical": RiskLevel.CRITICAL,
            "高": RiskLevel.HIGH,
            "high": RiskLevel.HIGH,
            "中": RiskLevel.MEDIUM,
            "medium": RiskLevel.MEDIUM,
            "低": RiskLevel.LOW,
            "low": RiskLevel.LOW,
        }

        challenge_type_str = parsed.get("challenge_type", "")
        challenge_type = type_mapping.get(challenge_type_str, ChallengeType.OTHER)

        risk_level_str = parsed.get("risk_level", "medium")
        risk_level = risk_mapping.get(risk_level_str, RiskLevel.MEDIUM)

        # Parse legal references
        legal_refs = []
        legal_basis = parsed.get("legal_basis", "")
        if legal_basis:
            # Try to extract law name and article
            if "《" in legal_basis and "》" in legal_basis:
                start = legal_basis.find("《")
                end = legal_basis.find("》") + 1
                law_name = legal_basis[start:end]
                article = legal_basis[end:].strip() if end < len(legal_basis) else ""
                legal_refs.append(LegalReference(
                    law_name=law_name,
                    article=article,
                    description=parsed.get("content", ""),
                ))

        # Calculate severity based on risk level
        severity_map = {
            RiskLevel.CRITICAL: 0.9,
            RiskLevel.HIGH: 0.7,
            RiskLevel.MEDIUM: 0.5,
            RiskLevel.LOW: 0.3,
        }
        severity = severity_map.get(risk_level, 0.5)

        challenge = ChallengePoint(
            challenge_id=str(uuid.uuid4())[:8],
            challenge_type=challenge_type,
            title=parsed.get("title", "未命名质疑"),
            content=parsed.get("content", ""),
            risk_level=risk_level,
            severity_score=severity,
            legal_references=legal_refs,
            response_guidance=[parsed.get("response_guidance", "")] if parsed.get("response_guidance") else [],
        )

        return challenge

    def _parse_challenges_from_response(
        self,
        response: LLMResponse,
        rule: dict,
    ) -> list[ChallengePoint]:
        """Parse challenges from LLM response for a single rule.

        Args:
            response: LLM response object
            rule: The compliance rule being checked

        Returns:
            List of ChallengePoint objects
        """
        if response.is_error:
            return []

        parsed_list = extract_challenges_from_response(response.content)
        challenges = []

        for parsed in parsed_list:
            challenge = self._create_challenge_from_parsed(parsed, [rule])
            if challenge:
                challenge.related_rules = [rule.get("id", "")]
                challenges.append(challenge)

        return challenges

    def _find_matching_template(self, rule: dict) -> Optional[dict]:
        """Find a matching challenge template for a rule.

        Args:
            rule: Compliance rule dictionary

        Returns:
            Matching template or None
        """
        rule_id = rule.get("id", "").lower()
        category = rule.get("category", "").lower()

        for template in self.challenge_templates:
            template_type = template.get("type", "").lower()
            title = template.get("title", "").lower()

            # Simple matching logic
            if "timeliness" in template_type and "时效" in title:
                if "time" in rule_id or "time" in category:
                    return template
            if "completeness" in template_type or "完整" in title:
                if "complete" in rule_id or "缺失" in title:
                    return template
            if "consent" in template_type or "知情" in title:
                if "consent" in rule_id or "同意" in title:
                    return template

        return None


class BatchChallengeGenerator:
    """Generator for processing multiple medical records for challenges."""

    def __init__(self, generator: ChallengeGenerator):
        """Initialize batch generator.

        Args:
            generator: ChallengeGenerator instance to use
        """
        self.generator = generator

    def generate_batch(
        self,
        records: list[MedicalRecord],
        compliance_rules: list[dict],
        self_defense_contents: Optional[dict[str, str]] = None,
    ) -> list[ChallengeReport]:
        """Generate challenge reports for multiple records.

        Args:
            records: List of medical records to process
            compliance_rules: Compliance rules to check against
            self_defense_contents: Optional dict mapping record_id to self-defense

        Returns:
            List of ChallengeReport objects
        """
        reports = []

        for record in records:
            defense_content = None
            if self_defense_contents and record.patient_id:
                defense_content = self_defense_contents.get(record.patient_id)

            report = self.generator.generate(
                medical_record=record,
                compliance_rules=compliance_rules,
                self_defense_content=defense_content,
            )
            reports.append(report)

        return reports