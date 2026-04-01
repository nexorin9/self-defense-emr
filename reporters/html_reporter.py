"""HTML report generator for medical record self-defense analysis.

This module provides the HTMLReporter class that generates
interactive HTML reports combining defense narratives, challenge
points, and multi-round dialogue records with collapsible sections,
color-coded risk levels, and timeline visualization.
"""

import os
from datetime import datetime
from pathlib import Path
from typing import Optional

from models.medical_record import MedicalRecord
from models.challenge import ChallengeReport, ChallengePoint, ChallengeType, RiskLevel, ChallengeStatus
from generators.defense_argument import DefenseNarrative, DefenseArgument, ArgumentType
from dialogue.multi_round_manager import MultiRoundDialogueResult

from reporters.components.badge import RiskBadge, RiskLevel as BadgeRiskLevel, ScoreBadge, StatusBadge, ChallengeTypeBadge
from reporters.components.timeline import DialogueTimeline, SummaryTimeline, TimelineNode, TimelineMessage, DialogueRole
from reporters.components.collapse import CollapsibleSection, AccordionSection, TabSection, ExpandableList, render_collapse_script


class HTMLReporterConfig:
    """Configuration for HTML report generation."""

    def __init__(
        self,
        include_header: bool = True,
        include_summary: bool = True,
        include_defense: bool = True,
        include_challenges: bool = True,
        include_dialogue: bool = True,
        include_metadata: bool = True,
        include_donate: bool = True,
        theme: str = "default",
    ):
        self.include_header = include_header
        self.include_summary = include_summary
        self.include_defense = include_defense
        self.include_challenges = include_challenges
        self.include_dialogue = include_dialogue
        self.include_metadata = include_metadata
        self.include_donate = include_donate
        self.theme = theme


class HTMLReporter:
    """Generates interactive HTML reports for self-defense analysis.

    This reporter combines:
    - Medical record metadata
    - Self-defense narrative with expandable arguments
    - Challenge points with color-coded risk levels
    - Multi-round dialogue timeline
    - Collapsible sections for detailed content
    """

    def __init__(self, config: Optional[HTMLReporterConfig] = None):
        """Initialize the HTML reporter.

        Args:
            config: Optional reporter configuration
        """
        self.config = config or HTMLReporterConfig()

    def generate(
        self,
        medical_record: MedicalRecord,
        defense_narrative: DefenseNarrative,
        challenge_report: ChallengeReport,
        dialogue_result: Optional[MultiRoundDialogueResult] = None,
        output_path: Optional[str] = None,
    ) -> str:
        """Generate a complete HTML report.

        Args:
            medical_record: The source medical record
            defense_narrative: Generated self-defense narrative
            challenge_report: Challenge points from inspector
            dialogue_result: Optional multi-round dialogue result
            output_path: Optional path to write the report

        Returns:
            The generated HTML report as a string
        """
        html_parts = []

        # HTML head with CSS
        html_parts.append(self._render_html_head())

        # Report body
        html_parts.append('<body>')
        html_parts.append('<div class="report-container">')

        # Header section
        if self.config.include_header:
            html_parts.append(self._render_header(medical_record))

        # Summary section
        if self.config.include_summary:
            html_parts.append(self._render_summary(challenge_report, dialogue_result))

        # Defense section
        if self.config.include_defense:
            html_parts.append(self._render_defense_section(defense_narrative))

        # Challenge section
        if self.config.include_challenges:
            html_parts.append(self._render_challenge_section(challenge_report))

        # Dialogue section
        if self.config.include_dialogue and dialogue_result:
            html_parts.append(self._render_dialogue_section(dialogue_result))

        # Metadata section
        if self.config.include_metadata:
            html_parts.append(self._render_metadata_section(defense_narrative, dialogue_result))

        # Donate section
        if self.config.include_donate:
            html_parts.append(self._render_donate_section())

        # Footer
        html_parts.append(self._render_footer())

        html_parts.append('</div>')  # report-container
        html_parts.append(render_collapse_script())
        html_parts.append('</body>')
        html_parts.append('</html>')

        report = '\n'.join(html_parts)

        if output_path:
            self._write_report(report, output_path)

        return report

    def generate_from_analysis_result(
        self,
        analysis_result: dict,
        output_path: Optional[str] = None,
    ) -> str:
        """Generate a report from a pre-built analysis result dictionary.

        Args:
            analysis_result: Dictionary containing analysis data
            output_path: Optional path to write the report

        Returns:
            The generated HTML report as a string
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

    def _render_html_head(self) -> str:
        """Render the HTML head section with embedded styles."""
        return '''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>病历自辩护与审查报告</title>
    <style>
/* Medical Record Self-Defense Report Styles */

/* ===== CSS Variables ===== */
:root {
    --primary-color: #2563eb;
    --primary-dark: #1d4ed8;
    --secondary-color: #64748b;
    --success-color: #16a34a;
    --warning-color: #ca8a04;
    --danger-color: #dc2626;
    --info-color: #0891b2;

    --bg-primary: #ffffff;
    --bg-secondary: #f8fafc;
    --bg-tertiary: #f1f5f9;
    --text-primary: #1e293b;
    --text-secondary: #475569;
    --text-muted: #94a3b8;
    --border-color: #e2e8f0;

    --risk-critical: #dc2626;
    --risk-high: #ea580c;
    --risk-medium: #ca8a04;
    --risk-low: #16a34a;

    --font-sans: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
    --font-mono: "SF Mono", Monaco, "Cascadia Code", "Roboto Mono", Consolas, monospace;

    --shadow-sm: 0 1px 2px 0 rgb(0 0 0 / 0.05);
    --shadow-md: 0 4px 6px -1px rgb(0 0 0 / 0.1), 0 2px 4px -2px rgb(0 0 0 / 0.1);
    --shadow-lg: 0 10px 15px -3px rgb(0 0 0 / 0.1), 0 4px 6px -4px rgb(0 0 0 / 0.1);

    --radius-sm: 4px;
    --radius-md: 8px;
    --radius-lg: 12px;
}

/* ===== Base Styles ===== */
* { box-sizing: border-box; margin: 0; padding: 0; }

body {
    font-family: var(--font-sans);
    font-size: 14px;
    line-height: 1.6;
    color: var(--text-primary);
    background-color: var(--bg-secondary);
}

.report-container {
    max-width: 1200px;
    margin: 0 auto;
    padding: 24px;
    background-color: var(--bg-primary);
    box-shadow: var(--shadow-lg);
    min-height: 100vh;
}

/* ===== Header ===== */
.report-header {
    text-align: center;
    padding-bottom: 24px;
    border-bottom: 2px solid var(--border-color);
    margin-bottom: 24px;
}

.report-header h1 {
    font-size: 1.75rem;
    font-weight: 700;
    color: var(--text-primary);
    margin-bottom: 8px;
}

.report-meta {
    display: flex;
    justify-content: center;
    gap: 24px;
    flex-wrap: wrap;
    color: var(--text-secondary);
    font-size: 0.875rem;
}

.report-meta-item { display: flex; align-items: center; gap: 4px; }

/* ===== Summary Section ===== */
.summary-section {
    background-color: var(--bg-secondary);
    border-radius: var(--radius-lg);
    padding: 20px;
    margin-bottom: 24px;
}

.summary-section h2 {
    font-size: 1.25rem;
    margin-bottom: 16px;
    color: var(--text-primary);
}

.summary-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
    gap: 16px;
}

.summary-card {
    background-color: var(--bg-primary);
    border-radius: var(--radius-md);
    padding: 16px;
    box-shadow: var(--shadow-sm);
}

.summary-card-title {
    font-size: 0.75rem;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: var(--text-muted);
    margin-bottom: 4px;
}

.summary-card-value {
    font-size: 1.5rem;
    font-weight: 700;
    color: var(--text-primary);
}

.summary-card-subtitle {
    font-size: 0.75rem;
    color: var(--text-secondary);
    margin-top: 2px;
}

.risk-distribution {
    display: flex;
    gap: 8px;
    margin-top: 12px;
    flex-wrap: wrap;
}

.risk-item {
    display: flex;
    align-items: center;
    gap: 4px;
    padding: 4px 8px;
    border-radius: var(--radius-sm);
    font-size: 0.75rem;
    font-weight: 500;
}

.risk-item.critical { background-color: #fef2f2; color: var(--risk-critical); }
.risk-item.high { background-color: #fff7ed; color: var(--risk-high); }
.risk-item.medium { background-color: #fefce8; color: var(--risk-medium); }
.risk-item.low { background-color: #f0fdf4; color: var(--risk-low); }

/* ===== Section Styles ===== */
.report-section {
    margin-bottom: 32px;
}

.report-section h2 {
    font-size: 1.25rem;
    font-weight: 600;
    color: var(--text-primary);
    padding-bottom: 8px;
    border-bottom: 1px solid var(--border-color);
    margin-bottom: 16px;
}

.report-section h3 {
    font-size: 1rem;
    font-weight: 600;
    color: var(--text-primary);
    margin-bottom: 12px;
}

/* ===== Defense Section ===== */
.defense-summary {
    background-color: var(--bg-secondary);
    border-radius: var(--radius-md);
    padding: 16px;
    margin-bottom: 16px;
}

.defense-metrics {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
    gap: 12px;
    margin-bottom: 16px;
}

.defense-metric {
    text-align: center;
    padding: 12px;
    background-color: var(--bg-primary);
    border-radius: var(--radius-md);
    box-shadow: var(--shadow-sm);
}

.defense-metric-value {
    font-size: 1.25rem;
    font-weight: 700;
    color: var(--primary-color);
}

.defense-metric-label {
    font-size: 0.75rem;
    color: var(--text-secondary);
    margin-top: 4px;
}

.arguments-list {
    display: flex;
    flex-direction: column;
    gap: 12px;
}

.argument-item {
    background-color: var(--bg-secondary);
    border-radius: var(--radius-md);
    padding: 16px;
    border-left: 4px solid var(--primary-color);
}

.argument-header {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    margin-bottom: 8px;
}

.argument-type {
    font-size: 0.75rem;
    font-weight: 500;
    color: var(--primary-color);
    background-color: #eff6ff;
    padding: 2px 8px;
    border-radius: var(--radius-sm);
}

.argument-content {
    color: var(--text-primary);
    line-height: 1.7;
}

.argument-evidence {
    margin-top: 12px;
    padding-top: 12px;
    border-top: 1px solid var(--border-color);
}

.evidence-item {
    display: flex;
    gap: 8px;
    font-size: 0.875rem;
    color: var(--text-secondary);
    margin-bottom: 4px;
}

.evidence-type { font-weight: 500; color: var(--text-primary); }

/* ===== Challenge Section ===== */
.challenges-list {
    display: flex;
    flex-direction: column;
    gap: 16px;
}

.challenge-item {
    background-color: var(--bg-secondary);
    border-radius: var(--radius-md);
    padding: 16px;
    border-left: 4px solid var(--warning-color);
}

.challenge-item.critical { border-left-color: var(--risk-critical); }
.challenge-item.high { border-left-color: var(--risk-high); }
.challenge-item.medium { border-left-color: var(--risk-medium); }
.challenge-item.low { border-left-color: var(--risk-low); }

.challenge-header {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    margin-bottom: 8px;
    gap: 12px;
}

.challenge-title {
    font-weight: 600;
    color: var(--text-primary);
    flex: 1;
}

.challenge-meta {
    display: flex;
    gap: 8px;
    align-items: center;
    flex-wrap: wrap;
}

.challenge-content {
    color: var(--text-secondary);
    margin-bottom: 12px;
    line-height: 1.6;
}

.challenge-legal {
    background-color: var(--bg-primary);
    border-radius: var(--radius-sm);
    padding: 12px;
    margin-bottom: 12px;
}

.legal-reference {
    font-size: 0.875rem;
    margin-bottom: 4px;
}

.legal-law { font-weight: 600; color: var(--text-primary); }

.challenge-evidence {
    font-size: 0.875rem;
    color: var(--text-secondary);
    margin-bottom: 8px;
}

.challenge-guidance {
    background-color: #f0fdf4;
    border-radius: var(--radius-sm);
    padding: 12px;
    margin-top: 12px;
}

.guidance-title {
    font-weight: 600;
    color: var(--success-color);
    margin-bottom: 4px;
    font-size: 0.875rem;
}

/* ===== Badges ===== */
.risk-badge {
    display: inline-flex;
    align-items: center;
    padding: 2px 8px;
    border-radius: var(--radius-sm);
    font-size: 0.75rem;
    font-weight: 500;
    gap: 4px;
}

.risk-badge--critical { background-color: var(--risk-critical); color: white; }
.risk-badge--high { background-color: var(--risk-high); color: white; }
.risk-badge--medium { background-color: var(--risk-medium); color: white; }
.risk-badge--low { background-color: var(--risk-low); color: white; }

.status-badge {
    display: inline-block;
    padding: 2px 8px;
    border-radius: var(--radius-sm);
    font-size: 0.75rem;
    font-weight: 500;
}

.type-badge {
    display: inline-block;
    padding: 2px 8px;
    border-radius: var(--radius-sm);
    font-size: 0.75rem;
    background-color: var(--bg-tertiary);
    color: var(--text-secondary);
    border: 1px solid var(--border-color);
}

/* ===== Timeline ===== */
.timeline { margin: 20px 0; }

.timeline-title {
    font-size: 1rem;
    font-weight: 600;
    color: var(--text-primary);
    margin-bottom: 16px;
}

.timeline-container {
    position: relative;
    padding-left: 30px;
}

.timeline-node {
    position: relative;
    padding-bottom: 24px;
}

.timeline-marker {
    position: absolute;
    left: -30px;
    width: 20px;
    height: 20px;
    border-radius: 50%;
    background-color: var(--bg-primary);
    border: 3px solid var(--primary-color);
    display: flex;
    align-items: center;
    justify-content: center;
    z-index: 1;
}

.timeline-round {
    font-size: 0.625rem;
    font-weight: 700;
    color: var(--primary-color);
}

.timeline-connector {
    position: absolute;
    left: -21px;
    top: 20px;
    width: 2px;
    height: calc(100% - 20px);
    background-color: var(--border-color);
}

.timeline-content {
    background-color: var(--bg-secondary);
    border-radius: var(--radius-md);
    padding: 16px;
}

.timeline-header {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    margin-bottom: 12px;
}

.timeline-challenge-title {
    font-size: 0.875rem;
    font-weight: 600;
    color: var(--text-primary);
    display: flex;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
}

.timeline-status {
    font-size: 0.75rem;
    font-weight: 500;
}

.timeline-body { font-size: 0.875rem; }

.timeline-challenge-content {
    color: var(--text-secondary);
    margin-bottom: 12px;
}

.timeline-challenge-content p { margin: 4px 0 0 0; }

.timeline-scores {
    display: flex;
    gap: 16px;
    flex-wrap: wrap;
    margin-bottom: 12px;
}

.score-item { flex: 1; min-width: 100px; }

.score-indicator { display: flex; flex-direction: column; gap: 2px; }

.score-label {
    font-size: 0.625rem;
    text-transform: uppercase;
    color: var(--text-muted);
}

.score-bar {
    display: inline-block;
    padding: 2px 8px;
    border-radius: var(--radius-sm);
    font-size: 0.75rem;
    font-weight: 500;
    color: white;
}

.timeline-messages { margin-top: 12px; }

.messages-container {
    display: flex;
    flex-direction: column;
    gap: 8px;
}

.message {
    background-color: var(--bg-primary);
    border-radius: var(--radius-md);
    padding: 12px;
}

.message-header {
    display: flex;
    justify-content: space-between;
    margin-bottom: 8px;
}

.message-role {
    font-size: 0.75rem;
    font-weight: 600;
    color: var(--text-secondary);
}

.message-time {
    font-size: 0.625rem;
    color: var(--text-muted);
}

.message-content p {
    color: var(--text-primary);
    font-size: 0.875rem;
    margin: 0;
}

.message--inspector { border-left: 3px solid var(--warning-color); }
.message--defender { border-left: 3px solid var(--primary-color); }
.message--system { border-left: 3px solid var(--secondary-color); }

/* Timeline Summary Table */
.timeline-summary { overflow-x: auto; }

.timeline-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 0.875rem;
}

.timeline-table th,
.timeline-table td {
    padding: 8px 12px;
    text-align: left;
    border-bottom: 1px solid var(--border-color);
}

.timeline-table th {
    background-color: var(--bg-secondary);
    font-weight: 600;
    color: var(--text-secondary);
    font-size: 0.75rem;
    text-transform: uppercase;
}

.cell-round { font-weight: 600; color: var(--primary-color); }
.cell-title {
    color: var(--text-primary);
    max-width: 200px;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
}
.cell-score { font-weight: 500; }
.cell-status { font-weight: 600; }
.mini-score { font-weight: 600; }

/* ===== Metadata Section ===== */
.metadata-section {
    background-color: var(--bg-secondary);
    border-radius: var(--radius-md);
    padding: 16px;
    margin-top: 24px;
    font-size: 0.875rem;
    color: var(--text-secondary);
}

.metadata-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
    gap: 12px;
}

.metadata-item { display: flex; flex-direction: column; }

.metadata-label {
    font-size: 0.75rem;
    color: var(--text-muted);
    margin-bottom: 2px;
}

.metadata-value { font-weight: 500; color: var(--text-primary); }

/* ===== Footer ===== */
.report-footer {
    margin-top: 32px;
    padding-top: 16px;
    border-top: 1px solid var(--border-color);
    text-align: center;
    font-size: 0.75rem;
    color: var(--text-muted);
}

.report-footer .disclaimer {
    margin-top: 8px;
    font-style: italic;
}

/* ===== Donate Section ===== */
.donate-section {
    margin-top: 32px;
    padding: 20px;
    background-color: var(--bg-secondary);
    border-radius: var(--radius-lg);
    text-align: center;
}

.donate-section h3 {
    font-size: 1rem;
    color: var(--text-primary);
    margin-bottom: 12px;
}

.donate-section p {
    font-size: 0.875rem;
    color: var(--text-secondary);
    margin-bottom: 16px;
}

.donate-image {
    max-width: 200px;
    border-radius: var(--radius-md);
    margin-bottom: 16px;
}

.crypto-table {
    margin: 16px auto;
    max-width: 400px;
    font-size: 0.75rem;
}

.crypto-table th,
.crypto-table td {
    padding: 8px;
    text-align: left;
    border-bottom: 1px solid var(--border-color);
}

.crypto-table th { font-weight: 600; color: var(--text-secondary); }

.crypto-table code {
    font-family: var(--font-mono);
    background-color: var(--bg-primary);
    padding: 2px 6px;
    border-radius: var(--radius-sm);
    font-size: 0.7rem;
}

/* ===== Collapsible ===== */
.collapsible { margin-bottom: 8px; }

.collapsible-header {
    display: flex;
    align-items: center;
    gap: 8px;
    width: 100%;
    padding: 12px 16px;
    background-color: var(--bg-secondary);
    border: 1px solid var(--border-color);
    border-radius: var(--radius-md);
    cursor: pointer;
    font-size: 0.875rem;
    font-weight: 600;
    color: var(--text-primary);
    text-align: left;
    transition: background-color 0.2s;
}

.collapsible-header:hover { background-color: var(--bg-tertiary); }

.collapsible-icon {
    font-size: 0.75rem;
    transition: transform 0.2s;
    color: var(--text-muted);
}

.icon-expanded { transform: rotate(0deg); }
.icon-collapsed { transform: rotate(-90deg); }

.collapsible-content {
    display: none;
    padding: 16px;
    background-color: var(--bg-primary);
    border: 1px solid var(--border-color);
    border-top: none;
    border-radius: 0 0 var(--radius-md) var(--radius-md);
}

.collapsible.open .collapsible-content { display: block; }

.collapsible-content-inner {
    font-size: 0.875rem;
    color: var(--text-primary);
}

/* ===== Print Styles ===== */
@media print {
    body { background-color: white; }
    .report-container { box-shadow: none; padding: 0; }
    .collapsible-content { display: block !important; }
    .collapsible-header { cursor: default; }
    .collapsible-icon { display: none; }
    .timeline-connector { display: none; }
    .report-footer { page-break-inside: avoid; }
}

/* ===== Responsive ===== */
@media (max-width: 768px) {
    .report-container { padding: 16px; }
    .summary-grid { grid-template-columns: 1fr; }
    .defense-metrics { grid-template-columns: repeat(2, 1fr); }
    .timeline-scores { flex-direction: column; }
    .tab-buttons { overflow-x: auto; }
    .report-meta { flex-direction: column; gap: 8px; }
}
    </style>
</head>'''

    def _render_header(self, medical_record: MedicalRecord) -> str:
        """Render the header section."""
        generated_at = datetime.now().strftime("%Y-%m-%d %H:%M")
        return f'''
        <header class="report-header">
            <h1>病历自辩护与审查报告</h1>
            <div class="report-meta">
                <span class="report-meta-item">患者ID: {medical_record.patient_id or 'N/A'}</span>
                <span class="report-meta-item">姓名: {medical_record.patient_name or 'N/A'}</span>
                <span class="report-meta-item">科室: {medical_record.department or 'N/A'}</span>
                <span class="report-meta-item">生成时间: {generated_at}</span>
            </div>
        </header>'''

    def _render_summary(
        self,
        challenge_report: ChallengeReport,
        dialogue_result: Optional[MultiRoundDialogueResult],
    ) -> str:
        """Render the summary section."""
        resolution_rate = dialogue_result.resolution_rate if dialogue_result else 0.0
        dialogue_rounds = dialogue_result.total_rounds if dialogue_result else 0

        if resolution_rate >= 0.7:
            resolution_label = "良好"
        elif resolution_rate >= 0.4:
            resolution_label = "一般"
        else:
            resolution_label = "待改进"

        if challenge_report.overall_risk_score >= 0.75:
            overall_risk_label = "高风险"
        elif challenge_report.overall_risk_score >= 0.5:
            overall_risk_label = "中风险"
        elif challenge_report.overall_risk_score >= 0.25:
            overall_risk_label = "低风险"
        else:
            overall_risk_label = "极低"

        return f'''
        <section class="summary-section">
            <h2>执行摘要</h2>
            <div class="summary-grid">
                <div class="summary-card">
                    <div class="summary-card-title">总质疑点</div>
                    <div class="summary-card-value">{challenge_report.total_challenges}</div>
                    <div class="summary-card-subtitle">个潜在问题</div>
                </div>
                <div class="summary-card">
                    <div class="summary-card-title">整体风险</div>
                    <div class="summary-card-value">{overall_risk_label}</div>
                    <div class="summary-card-subtitle">{challenge_report.overall_risk_score:.0%}</div>
                </div>
                <div class="summary-card">
                    <div class="summary-card-title">解决率</div>
                    <div class="summary-card-value">{resolution_label}</div>
                    <div class="summary-card-subtitle">{resolution_rate:.0%}</div>
                </div>
                <div class="summary-card">
                    <div class="summary-card-title">对话轮次</div>
                    <div class="summary-card-value">{dialogue_rounds}</div>
                    <div class="summary-card-subtitle">轮对话</div>
                </div>
            </div>
            <div class="risk-distribution">
                <span class="risk-item critical">🔴 严重 {challenge_report.critical_count}</span>
                <span class="risk-item high">🟠 高 {challenge_report.high_count}</span>
                <span class="risk-item medium">🟡 中 {challenge_report.medium_count}</span>
                <span class="risk-item low">🟢 低 {challenge_report.low_count}</span>
            </div>
        </section>'''

    def _render_defense_section(self, defense_narrative: DefenseNarrative) -> str:
        """Render the defense section."""
        # Render identified risks
        identified_risks_html = ""
        if defense_narrative.identified_risks:
            risks_items = ''.join(f'<li>{risk}</li>' for risk in defense_narrative.identified_risks)
            identified_risks_html = f'''
            <div class="defense-summary" style="background-color: #fef3c7;">
                <h3>识别的风险点</h3>
                <ul>{risks_items}</ul>
            </div>'''

        # Render unaddressed gaps
        unaddressed_gaps_html = ""
        if defense_narrative.unaddressed_gaps:
            gaps_items = ''.join(f'<li>{gap}</li>' for gap in defense_narrative.unaddressed_gaps)
            unaddressed_gaps_html = f'''
            <div class="defense-summary" style="background-color: #fee2e2;">
                <h3>未覆盖的缺口</h3>
                <ul>{gaps_items}</ul>
            </div>'''

        # Render arguments
        arguments_html = ""
        if defense_narrative.arguments:
            arguments_html = '<h3>详细辩护论点</h3><div class="arguments-list">'
            for arg in defense_narrative.arguments:
                arg_type_label = self._get_argument_type_label(arg.argument_type)
                strength_level = self._get_strength_level(arg.strength_score)

                # Render legal basis
                legal_basis_html = ""
                if arg.legal_basis:
                    legal_items = ''.join(
                        f'<div class="evidence-item">'
                        f'<span class="evidence-type">{lb.law_name}</span> {lb.article}: {lb.description}'
                        f'</div>'
                        for lb in arg.legal_basis
                    )
                    legal_basis_html = f'''
                    <div class="argument-evidence">
                        <strong>法律依据:</strong>
                        {legal_items}
                    </div>'''

                # Render evidences
                evidences_html = ""
                if arg.evidences:
                    evidence_items = ''.join(
                        f'<div class="evidence-item">'
                        f'<span class="evidence-type">[{e.evidence_type}]</span> {e.description}'
                        f'</div>'
                        for e in arg.evidences
                    )
                    evidences_html = f'''
                    <div class="argument-evidence">
                        <strong>支持证据:</strong>
                        {evidence_items}
                    </div>'''

                arguments_html += f'''
                <div class="argument-item">
                    <div class="argument-header">
                        <span class="argument-type">{arg_type_label}</span>
                        <span class="risk-badge risk-badge--{strength_level}">{arg.strength_score:.2f}</span>
                    </div>
                    <div class="argument-content">{arg.content}</div>
                    {legal_basis_html}
                    {evidences_html}
                </div>'''
            arguments_html += '</div>'

        return f'''
        <section class="report-section" id="defense-section">
            <h2>自辩护报告</h2>
            <div class="defense-summary">
                <div class="defense-metrics">
                    <div class="defense-metric">
                        <div class="defense-metric-value">{defense_narrative.overall_strength_score:.2f}</div>
                        <div class="defense-metric-label">辩护强度</div>
                    </div>
                    <div class="defense-metric">
                        <div class="defense-metric-value">{defense_narrative.compliance_coverage:.0%}</div>
                        <div class="defense-metric-label">规则覆盖</div>
                    </div>
                    <div class="defense-metric">
                        <div class="defense-metric-value">{defense_narrative.total_arguments_generated}</div>
                        <div class="defense-metric-label">论点数量</div>
                    </div>
                    <div class="defense-metric">
                        <div class="defense-metric-value">{defense_narrative.total_rules_reviewed}</div>
                        <div class="defense-metric-label">审查规则</div>
                    </div>
                </div>
                <p><strong>辩护摘要:</strong> {defense_narrative.summary or '无'}</p>
            </div>
            {identified_risks_html}
            {unaddressed_gaps_html}
            {arguments_html}
        </section>'''

    def _render_challenge_section(self, challenge_report: ChallengeReport) -> str:
        """Render the challenge section."""
        # Render compliance gaps
        compliance_gaps_html = ""
        if challenge_report.compliance_gaps:
            gaps_items = ''.join(f'<li>{gap}</li>' for gap in challenge_report.compliance_gaps)
            compliance_gaps_html = f'''
            <div class="defense-summary" style="background-color: #fef3c7; margin-bottom: 16px;">
                <h3>合规缺口</h3>
                <ul>{gaps_items}</ul>
            </div>'''

        # Render challenges
        challenges_html = ""
        if challenge_report.challenges:
            challenges_html = '<div class="challenges-list">'
            for challenge in challenge_report.challenges:
                challenge_type_label = self._get_challenge_type_label(challenge.challenge_type)
                risk_label = self._get_risk_label(challenge.risk_level)
                risk_level = challenge.risk_level.value
                status_label = self._get_status_label(challenge.status)
                status_color = self._get_status_color(challenge.status)

                # Render legal references
                legal_refs_html = ""
                if challenge.legal_references:
                    ref_items = ''.join(
                        f'<div class="legal-reference">'
                        f'<span class="legal-law">{lr.law_name}</span> {lr.article}: {lr.description}'
                        f'</div>'
                        for lr in challenge.legal_references
                    )
                    legal_refs_html = f'<div class="challenge-legal">{ref_items}</div>'

                # Render evidence requirements
                evidence_html = ""
                if challenge.evidence_requirements:
                    evidence_items = ''.join(f'<li>{e}</li>' for e in challenge.evidence_requirements)
                    evidence_html = f'''
                    <div class="challenge-evidence">
                        <strong>所需证据:</strong>
                        <ul style="margin: 4px 0 0 16px;">{evidence_items}</ul>
                    </div>'''

                # Render response guidance
                guidance_html = ""
                if challenge.response_guidance:
                    guidance_items = ''.join(f'<li>{g}</li>' for g in challenge.response_guidance)
                    guidance_html = f'''
                    <div class="challenge-guidance">
                        <div class="guidance-title">回应建议</div>
                        <ul style="margin: 4px 0 0 16px;">{guidance_items}</ul>
                    </div>'''

                challenges_html += f'''
                <div class="challenge-item {risk_level}">
                    <div class="challenge-header">
                        <span class="challenge-title">{challenge.title}</span>
                        <div class="challenge-meta">
                            <span class="type-badge">{challenge_type_label}</span>
                            <span class="risk-badge risk-badge--{risk_level}">{risk_label}</span>
                            <span class="status-badge" style="background-color: {status_color}; color: white;">{status_label}</span>
                        </div>
                    </div>
                    <div class="challenge-content">{challenge.content}</div>
                    {legal_refs_html}
                    {evidence_html}
                    {guidance_html}
                </div>'''
            challenges_html += '</div>'

        return f'''
        <section class="report-section" id="challenge-section">
            <h2>质疑点清单</h2>
            <p style="margin-bottom: 16px;">
                共识别出 <strong>{challenge_report.total_challenges}</strong> 个潜在质疑点。
                整体风险评分: <strong>{challenge_report.overall_risk_score:.0%}</strong>
            </p>
            {compliance_gaps_html}
            {challenges_html}
        </section>'''

    def _render_dialogue_section(self, dialogue_result: MultiRoundDialogueResult) -> str:
        """Render the dialogue section with timeline."""
        if dialogue_result.resolution_rate >= 0.7:
            verdict_label = "已解决"
        elif dialogue_result.resolution_rate >= 0.4:
            verdict_label = "部分解决"
        else:
            verdict_label = "未解决"

        # Build timeline summary data
        summary_rounds = []
        for round_data in dialogue_result.rounds:
            summary_rounds.append({
                "round_number": round_data.round_number,
                "challenge_title": round_data.challenge_title,
                "defense_strength_score": round_data.defense_strength_score,
                "challenge_strength_score": round_data.challenge_strength_score,
                "rebuttal_strength_score": round_data.rebuttal_strength_score,
                "is_resolved": round_data.is_resolved,
            })

        # Build detailed timeline
        timeline_nodes = []
        for round_data in dialogue_result.rounds:
            messages = []
            for msg in round_data.messages:
                messages.append(TimelineMessage(
                    role=DialogueRole(msg.role.value),
                    content=msg.content,
                    timestamp=msg.timestamp.strftime("%H:%M:%S") if msg.timestamp else "",
                ))

            timeline_nodes.append(TimelineNode(
                round_number=round_data.round_number,
                challenge_title=round_data.challenge_title,
                challenge_content=round_data.challenge_content or "",
                risk_level=round_data.risk_level,
                defense_strength=round_data.defense_strength_score,
                challenge_strength=round_data.challenge_strength_score,
                rebuttal_strength=round_data.rebuttal_strength_score,
                is_resolved=round_data.is_resolved,
                messages=messages,
            ))

        summary_timeline_html = ""
        if summary_rounds:
            summary_timeline = SummaryTimeline(summary_rounds)
            summary_timeline_html = f'<h3>评分概览</h3>{summary_timeline.render()}'

        detail_timeline_html = ""
        if timeline_nodes:
            dialogue_timeline = DialogueTimeline(timeline_nodes, "详细对话记录")
            detail_timeline_html = f'<h3>详细对话记录</h3>{dialogue_timeline.render()}'

        return f'''
        <section class="report-section" id="dialogue-section">
            <h2>三轮对话记录</h2>
            <div class="defense-summary">
                <div class="summary-grid">
                    <div class="summary-card">
                        <div class="summary-card-title">总轮次</div>
                        <div class="summary-card-value">{dialogue_result.total_rounds}</div>
                    </div>
                    <div class="summary-card">
                        <div class="summary-card-title">总消息</div>
                        <div class="summary-card-value">{dialogue_result.total_turns}</div>
                    </div>
                    <div class="summary-card">
                        <div class="summary-card-title">解决率</div>
                        <div class="summary-card-value">{dialogue_result.resolution_rate:.0%}</div>
                    </div>
                    <div class="summary-card">
                        <div class="summary-card-title">最终裁定</div>
                        <div class="summary-card-value">{verdict_label}</div>
                    </div>
                </div>
            </div>
            {summary_timeline_html}
            {detail_timeline_html}
        </section>'''

    def _render_metadata_section(
        self,
        defense_narrative: DefenseNarrative,
        dialogue_result: Optional[MultiRoundDialogueResult],
    ) -> str:
        """Render the metadata section."""
        dialogue_rounds = dialogue_result.total_rounds if dialogue_result else 0
        dialogue_turns = dialogue_result.total_turns if dialogue_result else 0

        return f'''
        <section class="metadata-section">
            <h3>分析元数据</h3>
            <div class="metadata-grid">
                <div class="metadata-item">
                    <span class="metadata-label">审查规则数</span>
                    <span class="metadata-value">{defense_narrative.total_rules_reviewed}</span>
                </div>
                <div class="metadata-item">
                    <span class="metadata-label">生成辩护论点</span>
                    <span class="metadata-value">{defense_narrative.total_arguments_generated}</span>
                </div>
                <div class="metadata-item">
                    <span class="metadata-label">对话轮次</span>
                    <span class="metadata-value">{dialogue_rounds}</span>
                </div>
                <div class="metadata-item">
                    <span class="metadata-label">对话消息数</span>
                    <span class="metadata-value">{dialogue_turns}</span>
                </div>
            </div>
        </section>'''

    def _render_donate_section(self) -> str:
        """Render the donate section."""
        return '''
        <section class="donate-section">
            <h3>支持作者</h3>
            <p>如果您觉得这个项目对您有帮助，欢迎打赏支持！</p>
            <p>Wechat:gdgdmp</p>
            <img src="buymeacoffee.png" alt="Buy Me a Coffee" class="donate-image">
            <p><strong>Buy me a coffee (crypto)</strong></p>
            <table class="crypto-table">
                <thead>
                    <tr>
                        <th>币种</th>
                        <th>地址</th>
                    </tr>
                </thead>
                <tbody>
                    <tr>
                        <td>BTC</td>
                        <td><code>bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd</code></td>
                    </tr>
                    <tr>
                        <td>ETH / USDT</td>
                        <td><code>0x3b7b6c47491e4778157f0756102f134d05070704</code></td>
                    </tr>
                    <tr>
                        <td>SOL</td>
                        <td><code>6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd</code></td>
                    </tr>
                </tbody>
            </table>
        </section>'''

    def _render_footer(self) -> str:
        """Render the footer."""
        return '''
        <footer class="report-footer">
            <p>本报告由病历自辩护生成与审查系统自动生成</p>
            <p class="disclaimer">免责声明: 本报告仅供参考，实际合规性判断应以官方审查结论为准。</p>
        </footer>'''

    def _write_report(self, report: str, output_path: str) -> None:
        """Write the report to a file."""
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(report)

    # Helper methods for labels
    def _get_argument_type_label(self, arg_type: ArgumentType) -> str:
        labels = {
            ArgumentType.LEGAL_BASIS: "法律依据",
            ArgumentType.CLINICAL_JUSTIFICATION: "临床论证",
            ArgumentType.PROCEDURAL_COMPLIANCE: "程序合规",
            ArgumentType.SPECIAL_CIRCUMSTANCES: "特殊情况",
            ArgumentType.EVIDENCE_SUPPORT: "证据支持",
            ArgumentType.IMPROVEMENT_PLAN: "改进计划",
        }
        return labels.get(arg_type, arg_type.value)

    def _get_strength_level(self, score: float) -> str:
        if score >= 0.8:
            return "low"
        elif score >= 0.6:
            return "medium"
        elif score >= 0.4:
            return "high"
        return "critical"

    def _get_challenge_type_label(self, challenge_type: ChallengeType) -> str:
        labels = {
            ChallengeType.TIMELINESS: "时效性",
            ChallengeType.COMPLETENESS: "完整性",
            ChallengeType.CONSISTENCY: "一致性",
            ChallengeType.REASONABLENESS: "合理性",
            ChallengeType.COMPLIANCE: "合规性",
            ChallengeType.SIGNATURE: "签名",
            ChallengeType.DRG: "DRG",
            ChallengeType.CONSENT: "知情同意",
            ChallengeType.CRITICAL_VALUE: "危急值",
            ChallengeType.TRANSFUSION: "输血",
            ChallengeType.FORMATTED: "格式化",
            ChallengeType.OTHER: "其他",
        }
        return labels.get(challenge_type, challenge_type.value)

    def _get_risk_label(self, risk_level: RiskLevel) -> str:
        labels = {
            RiskLevel.CRITICAL: "严重",
            RiskLevel.HIGH: "高风险",
            RiskLevel.MEDIUM: "中风险",
            RiskLevel.LOW: "低风险",
        }
        return labels.get(risk_level, risk_level.value)

    def _get_status_label(self, status: ChallengeStatus) -> str:
        labels = {
            ChallengeStatus.OPEN: "待回应",
            ChallengeStatus.ADDRESSED: "已回应",
            ChallengeStatus.RESOLVED: "已解决",
            ChallengeStatus.UNRESOLVED: "未解决",
        }
        return labels.get(status, status.value)

    def _get_status_color(self, status: ChallengeStatus) -> str:
        colors = {
            ChallengeStatus.OPEN: "#6b7280",
            ChallengeStatus.ADDRESSED: "#2563eb",
            ChallengeStatus.RESOLVED: "#16a34a",
            ChallengeStatus.UNRESOLVED: "#dc2626",
        }
        return colors.get(status, "#6b7280")

    # Dict conversion methods
    def _dict_to_medical_record(self, data: dict) -> MedicalRecord:
        """Convert dictionary to MedicalRecord."""
        from models.medical_record import MedicalRecord
        return MedicalRecord(**{k: v for k, v in data.items() if k != "__class__"})

    def _dict_to_defense_narrative(self, data: dict) -> DefenseNarrative:
        """Convert dictionary to DefenseNarrative."""
        from generators.defense_argument import DefenseNarrative, DefenseArgument, ArgumentType, LegalBasis, Evidence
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

        for arg_data in data.get("arguments", []):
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

            for msg_data in round_data.get("messages", []):
                msg = DialogueMessage(
                    role=DialogueRole(msg_data["role"]),
                    content=msg_data["content"],
                    timestamp=datetime.fromisoformat(msg_data["timestamp"]) if msg_data.get("timestamp") else datetime.now(),
                    metadata=msg_data.get("metadata", {}),
                )
                round_obj.messages.append(msg)

            rounds.append(round_obj)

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