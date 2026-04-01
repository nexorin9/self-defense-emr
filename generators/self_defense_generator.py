"""Self-defense generator for creating first-person defense narratives from medical records."""

import uuid
from datetime import datetime
from typing import Optional

from llm.base_client import BaseLLMClient, LLMResponse
from models.medical_record import MedicalRecord
from generators.defense_argument import (
    DefenseArgument,
    DefenseNarrative,
    ArgumentType,
    LegalBasis,
    Evidence,
)
from generators.defense_strength import (
    score_narrative_strength,
    score_argument_strength,
    StrengthReport,
    generate_strength_report,
)
from prompts.self_defense_prompt import (
    SELF_DEFENSE_SYSTEM_PROMPT,
    build_self_defense_prompt,
    build_simple_self_defense_prompt,
)


class SelfDefenseGenerator:
    """Generates first-person self-defense narratives for medical records."""

    def __init__(
        self,
        llm_client: BaseLLMClient,
        enable_structured_output: bool = True,
    ):
        """Initialize self-defense generator.

        Args:
            llm_client: LLM client for generating defense narratives
            enable_structured_output: Whether to enable structured output parsing
        """
        self.llm_client = llm_client
        self.enable_structured_output = enable_structured_output

    def generate(
        self,
        medical_record: MedicalRecord,
        compliance_rules: list[dict],
        challenge_points: Optional[list[str]] = None,
    ) -> DefenseNarrative:
        """Generate self-defense narrative for a medical record.

        Args:
            medical_record: The medical record to defend
            compliance_rules: List of compliance rules to address
            challenge_points: Optional specific challenges to address

        Returns:
            DefenseNarrative with generated defense content
        """
        # Build medical record summary
        record_summary = self._summarize_medical_record(medical_record)

        # Build prompt
        prompt = build_self_defense_prompt(
            medical_record_summary=record_summary,
            compliance_rules=compliance_rules,
            challenge_points=challenge_points,
        )

        # Generate response from LLM
        response = self.llm_client.generate(
            prompt=prompt,
            system_prompt=SELF_DEFENSE_SYSTEM_PROMPT,
        )

        # Create narrative from response
        narrative = self._create_narrative_from_response(
            response=response,
            medical_record=medical_record,
            compliance_rules=compliance_rules,
            challenge_points=challenge_points,
        )

        # Calculate strength scores
        score_narrative_strength(narrative)

        return narrative

    def generate_single_rule(
        self,
        medical_record: MedicalRecord,
        rule: dict,
        medical_record_text: str,
    ) -> DefenseArgument:
        """Generate defense argument for a single compliance rule.

        Args:
            medical_record: The medical record to defend
            rule: The specific compliance rule to address
            medical_record_text: Raw or summarized text of the record

        Returns:
            DefenseArgument for the specific rule
        """
        prompt = build_simple_self_defense_prompt(
            medical_record_text=medical_record_text,
            rule_id=rule.get("id", "UNKNOWN"),
            rule_title=rule.get("title", ""),
            rule_description=rule.get("description", ""),
        )

        response = self.llm_client.generate(
            prompt=prompt,
            system_prompt=SELF_DEFENSE_SYSTEM_PROMPT,
        )

        argument = DefenseArgument(
            argument_id=str(uuid.uuid4())[:8],
            rule_id=rule.get("id", "UNKNOWN"),
            argument_type=self._infer_argument_type(rule),
            content=response.content if not response.is_error else "",
        )

        argument.strength_score = score_argument_strength(argument)
        argument.confidence_level = 0.7

        return argument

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
        if record.patient_name:
            parts.append(f"患者姓名: {record.patient_name}")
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
                if diag.diagnosis_type.value != "primary":
                    diag_str += f" [{diag.diagnosis_type.value}]"
                parts.append(diag_str)
            parts.append("")

        # Surgeries
        if record.surgeries:
            parts.append("【手术/操作】")
            for surg in record.surgeries:
                parts.append(f"- {surg.name}")
                if surg.surgery_date:
                    parts.append(f"  日期: {surg.surgery_date.strftime('%Y-%m-%d')}")
                if surg.surgeon:
                    parts.append(f"  主刀: {surg.surgeon}")
                if surg.anesthesia:
                    parts.append(f"  麻醉: {surg.anesthesia}")
            parts.append("")

        # Medications
        if record.medications:
            parts.append("【用药】")
            for med in record.medications:
                parts.append(f"- {med.name} {med.dosage} {med.route} {med.frequency}")
            parts.append("")

        # Lab results (abnormal only)
        if record.lab_results:
            abnormal_results = [r for r in record.lab_results if r.is_abnormal]
            if abnormal_results:
                parts.append("【异常检验结果】")
                for lab in abnormal_results:
                    parts.append(f"- {lab.test_name}: {lab.value} (参考: {lab.reference_range})")
                parts.append("")

        # Progress notes summary
        if record.progress_notes:
            parts.append(f"【病程记录】共{len(record.progress_notes)}次记录")
            if record.progress_notes:
                latest = record.progress_notes[-1]
                parts.append(f"最新记录: {latest.note_type} - {latest.content[:100]}...")
            parts.append("")

        # Raw text if no structured data
        if record.raw_text and not record.diagnoses and not record.medications:
            parts.append("【原始病历内容】")
            parts.append(record.raw_text[:2000])  # Limit to first 2000 chars

        return "\n".join(parts)

    def _create_narrative_from_response(
        self,
        response: LLMResponse,
        medical_record: MedicalRecord,
        compliance_rules: list[dict],
        challenge_points: Optional[list[str]] = None,
    ) -> DefenseNarrative:
        """Create DefenseNarrative from LLM response.

        Args:
            response: LLM response object
            medical_record: Source medical record
            compliance_rules: Rules that were addressed
            challenge_points: Challenges that were raised

        Returns:
            Structured DefenseNarrative
        """
        narrative = DefenseNarrative(
            narrative_id=str(uuid.uuid4())[:8],
            medical_record_id=medical_record.patient_id,
            total_rules_reviewed=len(compliance_rules),
        )

        if response.is_error:
            narrative.summary = f"生成失败: {response.error}"
            narrative.unaddressed_gaps.append("LLM调用失败")
            return narrative

        narrative.summary = response.content

        # Create a single comprehensive argument
        argument = DefenseArgument(
            argument_id=str(uuid.uuid4())[:8],
            rule_id="COMPREHENSIVE",
            argument_type=ArgumentType.CLINICAL_JUSTIFICATION,
            content=response.content,
            confidence_level=0.8,
        )

        # Add legal basis from rules
        for rule in compliance_rules:
            if "legal_basis" in rule:
                argument.legal_basis.append(
                    LegalBasis(
                        law_name=rule.get("legal_basis", ""),
                        article=rule.get("id", ""),
                        description=rule.get("description", ""),
                    )
                )

        # Add addressed challenges
        if challenge_points:
            argument.addressed_challenge = "\n".join(challenge_points)

        narrative.add_argument(argument)
        narrative.compliance_coverage = len(compliance_rules) / max(len(compliance_rules), 1)

        return narrative

    def _infer_argument_type(self, rule: dict) -> ArgumentType:
        """Infer argument type from rule content.

        Args:
            rule: Compliance rule dictionary

        Returns:
            Inferred ArgumentType
        """
        rule_id = rule.get("id", "").upper()
        category = rule.get("category", "").lower()
        description = rule.get("description", "").lower()

        if "legal" in description or "法规" in description:
            return ArgumentType.LEGAL_BASIS
        if "程序" in description or "流程" in description or "procedural" in category:
            return ArgumentType.PROCEDURAL_COMPLIANCE
        if "证据" in description or "evidence" in category:
            return ArgumentType.EVIDENCE_SUPPORT
        if "特殊" in description or "circumstance" in category:
            return ArgumentType.SPECIAL_CIRCUMSTANCES
        if "改进" in description or "improvement" in category:
            return ArgumentType.IMPROVEMENT_PLAN

        return ArgumentType.CLINICAL_JUSTIFICATION


class BatchSelfDefenseGenerator:
    """Generator for processing multiple medical records in batch."""

    def __init__(self, generator: SelfDefenseGenerator):
        """Initialize batch generator.

        Args:
            generator: SelfDefenseGenerator instance to use
        """
        self.generator = generator

    def generate_batch(
        self,
        records: list[MedicalRecord],
        compliance_rules: list[dict],
        challenge_points_map: Optional[dict[str, list[str]]] = None,
    ) -> list[DefenseNarrative]:
        """Generate self-defense narratives for multiple records.

        Args:
            records: List of medical records to process
            compliance_rules: Compliance rules to address
            challenge_points_map: Optional dict mapping record_id to challenges

        Returns:
            List of DefenseNarrative objects
        """
        narratives = []

        for record in records:
            challenges = None
            if challenge_points_map and record.patient_id:
                challenges = challenge_points_map.get(record.patient_id)

            narrative = self.generator.generate(
                medical_record=record,
                compliance_rules=compliance_rules,
                challenge_points=challenges,
            )
            narratives.append(narrative)

        return narratives
