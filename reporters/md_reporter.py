"""Markdown report generator for medical record self-defense analysis.

This module provides the main MarkdownReporter class that generates
comprehensive Markdown reports combining defense narratives, challenge
points, and multi-round dialogue records.
"""

import os
from datetime import datetime
from pathlib import Path
from typing import Optional

from models.medical_record import MedicalRecord
from models.challenge import ChallengeReport
from generators.defense_argument import DefenseNarrative
from dialogue.multi_round_manager import MultiRoundDialogueResult

from reporters.report_section import (
    HeaderSection,
    SummarySection,
    MetadataSection,
)
from reporters.defense_section import DefenseSection, DefenseSectionConfig
from reporters.challenge_section import ChallengeSection, ChallengeSectionConfig
from reporters.dialogue_section import DialogueSection, DialogueSectionConfig


class MarkdownReporterConfig:
    """Configuration for Markdown report generation."""

    def __init__(
        self,
        include_header: bool = True,
        include_summary: bool = True,
        include_defense: bool = True,
        include_challenges: bool = True,
        include_dialogue: bool = True,
        include_metadata: bool = True,
        defense_config: Optional[DefenseSectionConfig] = None,
        challenge_config: Optional[ChallengeSectionConfig] = None,
        dialogue_config: Optional[DialogueSectionConfig] = None,
    ):
        self.include_header = include_header
        self.include_summary = include_summary
        self.include_defense = include_defense
        self.include_challenges = include_challenges
        self.include_dialogue = include_dialogue
        self.include_metadata = include_metadata
        self.defense_config = defense_config or DefenseSectionConfig()
        self.challenge_config = challenge_config or ChallengeSectionConfig()
        self.dialogue_config = dialogue_config or DialogueSectionConfig()


class MarkdownReporter:
    """Generates comprehensive Markdown reports for self-defense analysis.

    This reporter combines:
    - Medical record metadata
    - Self-defense narrative
    - Challenge points from inspector perspective
    - Multi-round dialogue records
    - Overall analysis summary
    """

    def __init__(self, config: Optional[MarkdownReporterConfig] = None):
        """Initialize the Markdown reporter.

        Args:
            config: Optional reporter configuration
        """
        self.config = config or MarkdownReporterConfig()

    def generate(
        self,
        medical_record: MedicalRecord,
        defense_narrative: DefenseNarrative,
        challenge_report: ChallengeReport,
        dialogue_result: Optional[MultiRoundDialogueResult] = None,
        output_path: Optional[str] = None,
    ) -> str:
        """Generate a complete Markdown report.

        Args:
            medical_record: The source medical record
            defense_narrative: Generated self-defense narrative
            challenge_report: Challenge points from inspector
            dialogue_result: Optional multi-round dialogue result
            output_path: Optional path to write the report

        Returns:
            The generated Markdown report as a string
        """
        sections = []

        # Header section
        if self.config.include_header:
            header = HeaderSection(
                report_title="病历自辩护与审查报告",
                patient_id=medical_record.patient_id,
                patient_name=medical_record.patient_name,
                department=medical_record.department,
                generated_at=datetime.now(),
            )
            sections.append(header.render())

        # Summary section
        if self.config.include_summary:
            summary = SummarySection(
                total_challenges=challenge_report.total_challenges,
                critical_count=challenge_report.critical_count,
                high_count=challenge_report.high_count,
                medium_count=challenge_report.medium_count,
                low_count=challenge_report.low_count,
                overall_risk_score=challenge_report.overall_risk_score,
                resolution_rate=dialogue_result.resolution_rate if dialogue_result else 0.0,
            )
            sections.append(summary.render())

        # Defense section
        if self.config.include_defense:
            defense_section = DefenseSection(
                defense_narrative=defense_narrative,
                medical_record=medical_record,
                config=self.config.defense_config,
            )
            sections.append(defense_section.render())

        # Challenge section
        if self.config.include_challenges:
            challenge_section = ChallengeSection(
                challenge_report=challenge_report,
                config=self.config.challenge_config,
            )
            sections.append(challenge_section.render())

        # Dialogue section
        if self.config.include_dialogue and dialogue_result:
            dialogue_section = DialogueSection(
                dialogue_result=dialogue_result,
                config=self.config.dialogue_config,
            )
            sections.append(dialogue_section.render())

        # Metadata section
        if self.config.include_metadata:
            metadata = MetadataSection(
                total_rules_reviewed=defense_narrative.total_rules_reviewed,
                total_arguments=defense_narrative.total_arguments_generated,
                dialogue_rounds=dialogue_result.total_rounds if dialogue_result else 0,
            )
            sections.append(metadata.render())

        # Footer
        sections.append(self._render_footer())

        # Combine sections
        report = "\n\n".join(sections)

        # Write to file if path provided
        if output_path:
            self._write_report(report, output_path)

        return report

    def generate_from_analysis_result(
        self,
        analysis_result: dict,
        output_path: Optional[str] = None,
    ) -> str:
        """Generate a report from a pre-built analysis result dictionary.

        This method allows generating reports from serialized/dict representations
        of the analysis objects.

        Args:
            analysis_result: Dictionary containing:
                - medical_record: dict or MedicalRecord
                - defense_narrative: dict or DefenseNarrative
                - challenge_report: dict or ChallengeReport
                - dialogue_result: dict or MultiRoundDialogueResult (optional)
            output_path: Optional path to write the report

        Returns:
            The generated Markdown report as a string
        """
        # Parse medical record
        if isinstance(analysis_result.get("medical_record"), dict):
            medical_record = self._dict_to_medical_record(analysis_result["medical_record"])
        else:
            medical_record = analysis_result["medical_record"]

        # Parse defense narrative
        if isinstance(analysis_result.get("defense_narrative"), dict):
            defense_narrative = self._dict_to_defense_narrative(
                analysis_result["defense_narrative"]
            )
        else:
            defense_narrative = analysis_result["defense_narrative"]

        # Parse challenge report
        if isinstance(analysis_result.get("challenge_report"), dict):
            challenge_report = self._dict_to_challenge_report(
                analysis_result["challenge_report"]
            )
        else:
            challenge_report = analysis_result["challenge_report"]

        # Parse dialogue result
        dialogue_result = None
        if analysis_result.get("dialogue_result"):
            if isinstance(analysis_result["dialogue_result"], dict):
                dialogue_result = self._dict_to_dialogue_result(
                    analysis_result["dialogue_result"]
                )
            else:
                dialogue_result = analysis_result["dialogue_result"]

        return self.generate(
            medical_record=medical_record,
            defense_narrative=defense_narrative,
            challenge_report=challenge_report,
            dialogue_result=dialogue_result,
            output_path=output_path,
        )

    def _render_footer(self) -> str:
        """Render the report footer."""
        return """---

*本报告由病历自辩护生成与审查系统自动生成*

**免责声明**: 本报告仅供参考，实际合规性判断应以官方审查结论为准。
"""

    def _write_report(self, report: str, output_path: str) -> None:
        """Write the report to a file.

        Args:
            report: The Markdown report content
            output_path: Path to write to
        """
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(report)

    def _dict_to_medical_record(self, data: dict) -> MedicalRecord:
        """Convert dictionary to MedicalRecord."""
        from models.medical_record import MedicalRecord
        return MedicalRecord(**{k: v for k, v in data.items() if k != "__class__"})

    def _dict_to_defense_narrative(self, data: dict) -> DefenseNarrative:
        """Convert dictionary to DefenseNarrative."""
        from generators.defense_argument import DefenseNarrative, DefenseArgument
        from datetime import datetime

        narrative = DefenseNarrative(
            narrative_id=data["narrative_id"],
            created_at=datetime.fromisoformat(data["created_at"]) if "created_at" in data else datetime.now(),
        )
        narrative.summary = data.get("summary", "")
        narrative.overall_strength_score = data.get("overall_strength_score", 0.0)
        narrative.compliance_coverage = data.get("compliance_coverage", 0.0)
        narrative.identified_risks = data.get("identified_risks", [])
        narrative.unaddressed_gaps = data.get("unaddressed_gaps", [])
        narrative.medical_record_id = data.get("medical_record_id")
        narrative.total_rules_reviewed = data.get("total_rules_reviewed", 0)
        narrative.total_arguments_generated = data.get("total_arguments_generated", 0)

        # Reconstruct arguments if present
        for arg_data in data.get("arguments", []):
            from generators.defense_argument import ArgumentType, LegalBasis, Evidence
            from datetime import datetime

            arg = DefenseArgument(
                argument_id=arg_data["argument_id"],
                rule_id=arg_data["rule_id"],
                argument_type=ArgumentType(arg_data["argument_type"]),
                content=arg_data["content"],
                strength_score=arg_data.get("strength_score", 0.0),
                confidence_level=arg_data.get("confidence_level", 0.0),
            )
            for lb_data in arg_data.get("legal_basis", []):
                arg.legal_basis.append(LegalBasis(**lb_data))
            for ev_data in arg_data.get("evidences", []):
                arg.evidences.append(Evidence(**ev_data))
            arg.addressed_challenge = arg_data.get("addressed_challenge")
            arg.special_circumstances = arg_data.get("special_circumstances")
            arg.improvement_plan = arg_data.get("improvement_plan")
            narrative.add_argument(arg)

        return narrative

    def _dict_to_challenge_report(self, data: dict) -> ChallengeReport:
        """Convert dictionary to ChallengeReport."""
        from models.challenge import ChallengeReport, ChallengePoint, ChallengeType, RiskLevel, ChallengeStatus, LegalReference
        from datetime import datetime

        report = ChallengeReport(
            report_id=data["report_id"],
            created_at=datetime.fromisoformat(data["created_at"]) if "created_at" in data else datetime.now(),
        )
        report.total_challenges = data.get("total_challenges", 0)
        report.critical_count = data.get("risk_breakdown", {}).get("critical", 0)
        report.high_count = data.get("risk_breakdown", {}).get("high", 0)
        report.medium_count = data.get("risk_breakdown", {}).get("medium", 0)
        report.low_count = data.get("risk_breakdown", {}).get("low", 0)
        report.overall_risk_score = data.get("overall_risk_score", 0.0)
        report.compliance_gaps = data.get("compliance_gaps", [])
        report.medical_record_id = data.get("medical_record_id")
        report.based_on_rules = data.get("based_on_rules", [])
        report.based_on_templates = data.get("based_on_templates", [])

        # Reconstruct challenges
        for challenge_data in data.get("challenges", []):
            challenge = ChallengePoint(
                challenge_id=challenge_data["challenge_id"],
                challenge_type=ChallengeType(challenge_data["challenge_type"]),
                title=challenge_data["title"],
                content=challenge_data["content"],
                risk_level=RiskLevel(challenge_data["risk_level"]),
                severity_score=challenge_data.get("severity_score", 0.0),
            )
            for lr_data in challenge_data.get("legal_references", []):
                challenge.legal_references.append(LegalReference(**lr_data))
            challenge.related_rules = challenge_data.get("related_rules", [])
            challenge.relevant_record_section = challenge_data.get("relevant_record_section")
            challenge.evidence_requirements = challenge_data.get("evidence_requirements", [])
            challenge.response_guidance = challenge_data.get("response_guidance", [])
            challenge.status = ChallengeStatus(challenge_data.get("status", "open"))
            challenge.addressed_in_round = challenge_data.get("addressed_in_round")
            challenge.template_id = challenge_data.get("template_id")
            report.add_challenge(challenge)

        return report

    def _dict_to_dialogue_result(self, data: dict) -> MultiRoundDialogueResult:
        """Convert dictionary to MultiRoundDialogueResult."""
        from dialogue.multi_round_manager import MultiRoundDialogueResult
        from dialogue.dialogue_round import DialogueRound, DialogueMessage, DialogueRole, RoundStatus
        from datetime import datetime

        # Reconstruct rounds first
        rounds = []
        for round_data in data.get("rounds", []):
            round_obj = DialogueRound(
                round_id=round_data["round_id"],
                round_number=round_data["round_number"],
                challenge_id=round_data["challenge_id"],
                challenge_title=round_data["challenge_title"],
                challenge_content=round_data["challenge_content"],
                challenge_type=round_data["challenge_type"],
                risk_level=round_data["risk_level"],
                legal_basis=round_data.get("legal_basis"),
            )
            round_obj.status = RoundStatus(round_data.get("status", "pending"))
            round_obj.started_at = datetime.fromisoformat(round_data["started_at"]) if round_data.get("started_at") else None
            round_obj.completed_at = datetime.fromisoformat(round_data["completed_at"]) if round_data.get("completed_at") else None
            round_obj.defense_strength_score = round_data.get("defense_strength_score", 0.0)
            round_obj.challenge_strength_score = round_data.get("challenge_strength_score", 0.0)
            round_obj.rebuttal_strength_score = round_data.get("rebuttal_strength_score", 0.0)
            round_obj.is_resolved = round_data.get("is_resolved", False)
            round_obj.resolution_notes = round_data.get("resolution_notes")

            # Reconstruct messages
            for msg_data in round_data.get("messages", []):
                msg = DialogueMessage(
                    role=DialogueRole(msg_data["role"]),
                    content=msg_data["content"],
                    timestamp=datetime.fromisoformat(msg_data["timestamp"]) if msg_data.get("timestamp") else datetime.now(),
                    metadata=msg_data.get("metadata", {}),
                )
                round_obj.messages.append(msg)

            rounds.append(round_obj)

        # Reconstruct evaluations
        evaluations = []
        for eval_data in data.get("evaluations", []):
            from dialogue.response_evaluator import EvaluationResult
            evaluations.append(EvaluationResult(**eval_data))

        result = MultiRoundDialogueResult(
            dialogue_id=data["dialogue_id"],
            is_successful=data.get("is_successful", False),
            resolution_rate=data.get("resolution_rate", 0.0),
            total_rounds=data.get("total_rounds", 0),
            total_turns=data.get("total_turns", 0),
            final_verdict=data.get("final_verdict", "unresolved"),
            final_verdict_reason=data.get("final_verdict_reason", ""),
            summary=data.get("summary", {}),
            rounds=rounds,
            evaluations=evaluations,
        )
        result.started_at = datetime.fromisoformat(data["started_at"]) if data.get("started_at") else datetime.now()
        result.ended_at = datetime.fromisoformat(data["ended_at"]) if data.get("ended_at") else None

        return result
