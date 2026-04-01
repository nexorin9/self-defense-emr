"""Result merger for combining analysis results from multiple medical records."""

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Any

from models.medical_record import MedicalRecord
from generators.defense_argument import DefenseNarrative
from models.challenge import ChallengeReport, RiskLevel
from dialogue.multi_round_manager import MultiRoundDialogueResult


@dataclass
class MergedReport:
    """Merged analysis report from multiple medical records."""
    report_id: str
    created_at: datetime = field(default_factory=datetime.now)

    # Summary statistics
    total_records: int = 0
    total_challenges: int = 0
    total_defense_arguments: int = 0

    # Risk breakdown
    critical_count: int = 0
    high_count: int = 0
    medium_count: int = 0
    low_count: int = 0

    # Compliance summary
    records_with_challenges: int = 0
    records_without_challenges: int = 0
    average_risk_score: float = 0.0
    average_defense_strength: float = 0.0

    # Per-record results
    record_summaries: list[dict] = field(default_factory=list)

    # Aggregated data
    all_compliance_gaps: list[str] = field(default_factory=list)
    all_challenge_types: list[str] = field(default_factory=list)

    # Dialogues
    dialogue_results: list[dict] = field(default_factory=list)

    def to_dict(self) -> dict:
        """Convert to dictionary representation."""
        return {
            "report_id": self.report_id,
            "created_at": self.created_at.isoformat(),
            "total_records": self.total_records,
            "total_challenges": self.total_challenges,
            "total_defense_arguments": self.total_defense_arguments,
            "risk_breakdown": {
                "critical": self.critical_count,
                "high": self.high_count,
                "medium": self.medium_count,
                "low": self.low_count,
            },
            "compliance_summary": {
                "records_with_challenges": self.records_with_challenges,
                "records_without_challenges": self.records_without_challenges,
                "average_risk_score": self.average_risk_score,
                "average_defense_strength": self.average_defense_strength,
            },
            "record_summaries": self.record_summaries,
            "all_compliance_gaps": self.all_compliance_gaps,
            "all_challenge_types": self.all_challenge_types,
            "dialogue_results": self.dialogue_results,
        }


class ResultMerger:
    """Merger for combining analysis results from multiple medical records."""

    def merge_single_record_result(
        self,
        record: MedicalRecord,
        defense_narrative: DefenseNarrative,
        challenge_report: ChallengeReport,
        dialogue_result: Optional[MultiRoundDialogueResult] = None,
    ) -> MergedReport:
        """Create a merged report for a single record.

        Args:
            record: Medical record.
            defense_narrative: Self-defense narrative.
            challenge_report: Challenge report.
            dialogue_result: Optional dialogue result.

        Returns:
            MergedReport for the single record.
        """
        report = MergedReport(
            report_id=str(uuid.uuid4())[:8],
            total_records=1,
            total_challenges=challenge_report.total_challenges,
            total_defense_arguments=defense_narrative.total_arguments_generated,
            critical_count=challenge_report.critical_count,
            high_count=challenge_report.high_count,
            medium_count=challenge_report.medium_count,
            low_count=challenge_report.low_count,
            records_with_challenges=1 if challenge_report.total_challenges > 0 else 0,
            records_without_challenges=1 if challenge_report.total_challenges == 0 else 0,
            average_risk_score=challenge_report.overall_risk_score,
            average_defense_strength=defense_narrative.overall_strength_score,
            all_compliance_gaps=challenge_report.compliance_gaps.copy(),
            record_summaries=[self._create_record_summary(
                record, defense_narrative, challenge_report
            )],
        )

        # Add challenge types
        for challenge in challenge_report.challenges:
            ct = challenge.challenge_type.value
            if ct not in report.all_challenge_types:
                report.all_challenge_types.append(ct)

        # Add dialogue result
        if dialogue_result:
            report.dialogue_results.append(dialogue_result.to_dict())

        return report

    def merge_multiple_results(
        self,
        results: list[dict],
    ) -> MergedReport:
        """Merge multiple analysis results into a single report.

        Args:
            results: List of result dictionaries, each containing:
                - record: MedicalRecord
                - defense_narrative: DefenseNarrative
                - challenge_report: ChallengeReport
                - dialogue_result: Optional[MultiRoundDialogueResult]

        Returns:
            MergedReport with aggregated statistics.
        """
        report = MergedReport(
            report_id=str(uuid.uuid4())[:8],
            total_records=len(results),
        )

        total_risk = 0.0
        total_strength = 0.0

        for result in results:
            record = result.get("record")
            defense = result.get("defense_narrative")
            challenges = result.get("challenge_report")
            dialogue = result.get("dialogue_result")

            if not all([record, defense, challenges]):
                continue

            # Update counts
            report.total_challenges += challenges.total_challenges
            report.total_defense_arguments += defense.total_arguments_generated
            report.critical_count += challenges.critical_count
            report.high_count += challenges.high_count
            report.medium_count += challenges.medium_count
            report.low_count += challenges.low_count

            # Track risk and strength
            total_risk += challenges.overall_risk_score
            total_strength += defense.overall_strength_score

            # Compliance tracking
            if challenges.total_challenges > 0:
                report.records_with_challenges += 1
            else:
                report.records_without_challenges += 1

            # Collect compliance gaps
            for gap in challenges.compliance_gaps:
                if gap not in report.all_compliance_gaps:
                    report.all_compliance_gaps.append(gap)

            # Collect challenge types
            for challenge in challenges.challenges:
                ct = challenge.challenge_type.value
                if ct not in report.all_challenge_types:
                    report.all_challenge_types.append(ct)

            # Add record summary
            report.record_summaries.append(self._create_record_summary(
                record, defense, challenges
            ))

            # Add dialogue result
            if dialogue:
                report.dialogue_results.append(dialogue.to_dict())

        # Calculate averages
        if results:
            report.average_risk_score = total_risk / len(results)
            report.average_defense_strength = total_strength / len(results)

        return report

    def _create_record_summary(
        self,
        record: MedicalRecord,
        defense: DefenseNarrative,
        challenges: ChallengeReport,
    ) -> dict:
        """Create a summary dictionary for a single record.

        Args:
            record: Medical record.
            defense: Defense narrative.
            challenges: Challenge report.

        Returns:
            Summary dictionary.
        """
        return {
            "patient_id": record.patient_id,
            "patient_name": record.patient_name,
            "department": record.department,
            "admission_date": (
                record.admission_date.isoformat()
                if record.admission_date else None
            ),
            "discharge_date": (
                record.discharge_date.isoformat()
                if record.discharge_date else None
            ),
            "challenge_summary": {
                "total": challenges.total_challenges,
                "critical": challenges.critical_count,
                "high": challenges.high_count,
                "medium": challenges.medium_count,
                "low": challenges.low_count,
                "risk_score": challenges.overall_risk_score,
            },
            "defense_summary": {
                "narrative_id": defense.narrative_id,
                "strength_score": defense.overall_strength_score,
                "arguments_count": defense.total_arguments_generated,
                "compliance_coverage": defense.compliance_coverage,
            },
            "compliance_gaps": challenges.compliance_gaps,
        }

    def merge_by_department(
        self,
        results: list[dict],
    ) -> dict[str, MergedReport]:
        """Merge results grouped by department.

        Args:
            results: List of result dictionaries.

        Returns:
            Dictionary mapping department to MergedReport.
        """
        department_results: dict[str, list[dict]] = {}

        for result in results:
            record = result.get("record")
            if not record or not record.department:
                continue

            dept = record.department
            if dept not in department_results:
                department_results[dept] = []
            department_results[dept].append(result)

        merged_by_dept = {}
        for dept, dept_results in department_results.items():
            merged_by_dept[dept] = self.merge_multiple_results(dept_results)

        return merged_by_dept

    def merge_by_risk_level(
        self,
        results: list[dict],
    ) -> dict[str, list[dict]]:
        """Group results by risk level.

        Args:
            results: List of result dictionaries.

        Returns:
            Dictionary mapping risk level to list of result summaries.
        """
        grouped: dict[str, list[dict]] = {
            "critical": [],
            "high": [],
            "medium": [],
            "low": [],
            "none": [],
        }

        for result in results:
            challenges = result.get("challenge_report")
            if not challenges:
                continue

            record = result.get("record")
            summary = self._create_record_summary(
                record,
                result.get("defense_narrative"),
                challenges,
            )

            if challenges.critical_count > 0:
                grouped["critical"].append(summary)
            elif challenges.high_count > 0:
                grouped["high"].append(summary)
            elif challenges.medium_count > 0:
                grouped["medium"].append(summary)
            elif challenges.low_count > 0:
                grouped["low"].append(summary)
            else:
                grouped["none"].append(summary)

        return grouped