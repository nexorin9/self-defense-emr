/**
 * Visualization output module for CLI integration.
 *
 * Integrates Python visualization module with TypeScript CLI,
 * providing ASCII-based visualizations for challenges, scores,
 * and dialogue flows.
 */

import { spawn } from 'child_process';
import * as path from 'path';

/**
 * Visualization types supported
 */
export type VisualizationType = 'table' | 'tree' | 'score_chart' | 'dialogue_flow';

/**
 * Challenge data structure for visualization
 */
export interface ChallengeData {
  challenge_id: string;
  challenge_type: string;
  title: string;
  content: string;
  risk_level: string;
  status: string;
}

/**
 * Challenge report for visualization
 */
export interface ChallengeReportData {
  report_id: string;
  total_challenges: number;
  critical_count: number;
  high_count: number;
  medium_count: number;
  low_count: number;
  challenges: ChallengeData[];
  overall_risk_score: number;
}

/**
 * Score data for visualization
 */
export interface ScoreData {
  completeness: number;
  consistency: number;
  explainability: number;
  overall: number;
  level: string;
  level_description: string;
}

/**
 * Dialogue message data
 */
export interface DialogueMessageData {
  role: string;
  content: string;
  timestamp: string;
}

/**
 * Dialogue round data
 */
export interface DialogueRoundData {
  round_id: string;
  round_number: number;
  challenge_id: string;
  challenge_title: string;
  challenge_content: string;
  challenge_type: string;
  risk_level: string;
  legal_basis?: string;
  messages: DialogueMessageData[];
  status: string;
  defense_strength_score: number;
  challenge_strength_score: number;
  rebuttal_strength_score: number;
  is_resolved: boolean;
  resolution_notes?: string;
}

/**
 * Defense narrative data
 */
export interface DefenseNarrativeData {
  narrative_id: string;
  summary: string;
  arguments: Array<{
    argument_id: string;
    rule_id: string;
    argument_type: string;
    content: string;
    strength_score: number;
    confidence_level: number;
    legal_basis?: Array<{ law_name: string; article: string; description: string }>;
    evidences?: Array<{ evidence_type: string; description: string; source: string }>;
    clinical_rationale?: string;
  }>;
  overall_strength_score: number;
  compliance_coverage: number;
  total_rules_reviewed: number;
  total_arguments_generated: number;
}

/**
 * Analysis result containing all data for visualization
 */
export interface AnalysisResult {
  success: boolean;
  record_id?: string;
  defense?: DefenseNarrativeData;
  challenges?: ChallengeReportData;
  dialogue_rounds?: DialogueRoundData[];
  scores?: ScoreData;
  error?: string;
}

/**
 * Visualization output module for CLI
 */
export class VisualizationOutput {
  /**
   * Render challenge table visualization
   */
  static async renderChallengeTable(report: ChallengeReportData): Promise<string> {
    return this.callPythonVisualization('table', 'challenge', { report });
  }

  /**
   * Render score table visualization
   */
  static async renderScoreTable(scores: ScoreData): Promise<string> {
    return this.callPythonVisualization('table', 'score', { scores });
  }

  /**
   * Render risk summary
   */
  static async renderRiskSummary(report: ChallengeReportData): Promise<string> {
    return this.callPythonVisualization('table', 'risk_summary', { report });
  }

  /**
   * Render defense tree visualization
   */
  static async renderDefenseTree(narrative: DefenseNarrativeData): Promise<string> {
    return this.callPythonVisualization('tree', 'defense', { narrative });
  }

  /**
   * Render challenge tree visualization
   */
  static async renderChallengeTree(report: ChallengeReportData): Promise<string> {
    return this.callPythonVisualization('tree', 'challenge', { report });
  }

  /**
   * Render compliance tree
   */
  static async renderComplianceTree(coverage: Record<string, boolean>): Promise<string> {
    return this.callPythonVisualization('tree', 'compliance', { coverage });
  }

  /**
   * Render score bar chart
   */
  static async renderScoreChart(scores: ScoreData): Promise<string> {
    return this.callPythonVisualization('score_chart', 'bar', { scores });
  }

  /**
   * Render score comparison chart
   */
  static async renderComparisonChart(
    dimensions: Record<string, number>,
    thresholds?: Record<string, number>
  ): Promise<string> {
    return this.callPythonVisualization('score_chart', 'comparison', { dimensions, thresholds });
  }

  /**
   * Render progress gauge
   */
  static async renderProgressGauge(score: number, label: string = '综合评分'): Promise<string> {
    return this.callPythonVisualization('score_chart', 'gauge', { score, label });
  }

  /**
   * Render dialogue timeline
   */
  static async renderDialogueTimeline(rounds: DialogueRoundData[]): Promise<string> {
    return this.callPythonVisualization('dialogue_flow', 'timeline', { rounds });
  }

  /**
   * Render dialogue flowchart
   */
  static async renderDialogueFlowchart(rounds: DialogueRoundData[]): Promise<string> {
    return this.callPythonVisualization('dialogue_flow', 'flowchart', { rounds });
  }

  /**
   * Render dialogue summary table
   */
  static async renderDialogueSummaryTable(rounds: DialogueRoundData[]): Promise<string> {
    return this.callPythonVisualization('dialogue_flow', 'summary_table', { rounds });
  }

  /**
   * Render complete analysis report (console-friendly)
   */
  static async renderConsoleReport(result: AnalysisResult): Promise<string> {
    if (!result.success) {
      return `分析失败: ${result.error || '未知错误'}`;
    }

    const parts: string[] = [];

    // Header
    parts.push('═'.repeat(60));
    parts.push('病历自辩护分析报告');
    parts.push('═'.repeat(60));

    // Scores section
    if (result.scores) {
      parts.push('\n【辩护强度评分】');
      const scoreChart = await this.renderScoreChart(result.scores);
      parts.push(scoreChart);

      const gauge = await this.renderProgressGauge(result.scores.overall, '辩护强度');
      parts.push('\n' + gauge);
    }

    // Challenges section
    if (result.challenges) {
      parts.push('\n【质疑点分析】');
      parts.push(`共发现 ${result.challenges.total_challenges} 项质疑`);

      const riskSummary = await this.renderRiskSummary(result.challenges);
      parts.push(riskSummary);

      if (result.challenges.total_challenges > 0) {
        const challengeTable = await this.renderChallengeTable(result.challenges);
        parts.push('\n' + challengeTable);
      }
    }

    // Dialogue section
    if (result.dialogue_rounds && result.dialogue_rounds.length > 0) {
      parts.push('\n【三轮对话】');
      const dialogueSummary = await this.renderDialogueSummaryTable(result.dialogue_rounds);
      parts.push(dialogueSummary);

      const timeline = await this.renderDialogueTimeline(result.dialogue_rounds);
      parts.push('\n' + timeline);
    }

    // Defense summary
    if (result.defense) {
      parts.push('\n【辩护结构】');
      const defenseTree = await this.renderDefenseTree(result.defense);
      parts.push(defenseTree);
    }

    parts.push('\n' + '═'.repeat(60));

    return parts.join('\n');
  }

  /**
   * Call Python visualization module
   */
  private static async callPythonVisualization(
    vizType: VisualizationType,
    subType: string,
    data: Record<string, unknown>
  ): Promise<string> {
    return new Promise((resolve) => {
      const scriptPath = path.join(__dirname, '..', '..', 'visualization', 'cli_wrapper.py');

      const pythonProcess = spawn('python', [scriptPath, vizType, subType], {
        stdio: ['pipe', 'pipe', 'pipe'],
        env: { ...process.env, PYTHONUNBUFFERED: '1' },
      });

      let stdout = '';
      let stderr = '';

      pythonProcess.stdout.on('data', (data) => {
        stdout += data.toString();
      });

      pythonProcess.stderr.on('data', (data) => {
        stderr += data.toString();
      });

      pythonProcess.on('close', (_code) => {
        if (stdout.trim()) {
          resolve(stdout);
        } else if (stderr.trim()) {
          // Fallback to simple rendering
          resolve(this.simpleFallback(subType, data));
        } else {
          resolve(this.simpleFallback(subType, data));
        }
      });

      try {
        pythonProcess.stdin.write(JSON.stringify({ vizType, subType, data }));
        pythonProcess.stdin.end();
      } catch {
        resolve(this.simpleFallback(subType, data));
      }
    });
  }

  /**
   * Simple fallback when Python visualization is not available
   */
  private static simpleFallback(subType: string, data: Record<string, unknown>): string {
    switch (subType) {
      case 'score':
      case 'bar': {
        const scores = data.scores as ScoreData | undefined;
        if (!scores) return '(无评分数据)';

        const dims = {
          '完整性': scores.completeness,
          '一致性': scores.consistency,
          '可解释性': scores.explainability,
          '综合评分': scores.overall,
        };

        const lines: string[] = [];
        for (const [label, score] of Object.entries(dims)) {
          const barLen = 20;
          const filled = Math.round(score * barLen);
          const bar = '█'.repeat(filled) + '░'.repeat(barLen - filled);
          lines.push(`${label}: [${bar}] ${(score * 100).toFixed(1)}%`);
        }
        return lines.join('\n');
      }

      case 'challenge': {
        const report = data.report as ChallengeReportData | undefined;
        if (!report) return '(无质疑数据)';

        const lines: string[] = [];
        lines.push(`共 ${report.total_challenges} 项质疑:`);

        report.challenges.slice(0, 10).forEach((c, i) => {
          lines.push(`  ${i + 1}. [${c.risk_level}] ${c.title}`);
        });

        if (report.challenges.length > 10) {
          lines.push(`  ... 还有 ${report.challenges.length - 10} 项`);
        }

        return lines.join('\n');
      }

      case 'risk_summary': {
        const report = data.report as ChallengeReportData | undefined;
        if (!report) return '(无风险数据)';

        const total = Math.max(report.total_challenges, 1);
        const lines: string[] = ['风险分布:'];

        const risks: [string, number][] = [
          ['严重', report.critical_count],
          ['高', report.high_count],
          ['中', report.medium_count],
          ['低', report.low_count],
        ];

        for (const [label, count] of risks) {
          const pct = ((count / total) * 100).toFixed(1);
          lines.push(`  [${label}] ${count}项 (${pct}%)`);
        }

        return lines.join('\n');
      }

      case 'timeline': {
        const rounds = data.rounds as DialogueRoundData[] | undefined;
        if (!rounds || rounds.length === 0) return '(无对话记录)';

        const lines: string[] = ['对话流程:'];
        rounds.forEach((r) => {
          lines.push(`  第${r.round_number}轮: ${r.challenge_title}`);
          lines.push(`    状态: ${r.is_resolved ? '已解决' : '未解决'}`);
        });

        return lines.join('\n');
      }

      default:
        return '(可视化不可用)';
    }
  }
}

/**
 * Console output helpers
 */
export const consoleOutput = {
  /**
   * Print a section header
   */
  section(title: string): void {
    console.log('\n' + '─'.repeat(60));
    console.log(` ${title}`);
    console.log('─'.repeat(60));
  },

  /**
   * Print a subsection header
   */
  subsection(title: string): void {
    console.log(`\n【${title}】`);
  },

  /**
   * Print a key-value pair
   */
  kv(key: string, value: string | number): void {
    console.log(`  ${key}: ${value}`);
  },

  /**
   * Print a list item
   */
  item(text: string, indent: number = 2): void {
    console.log(' '.repeat(indent) + '• ' + text);
  },
};

export default VisualizationOutput;