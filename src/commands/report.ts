import { Command } from 'commander';
import * as fs from 'fs';
import * as path from 'path';
import { logger } from '../logger';

export const reportCommand = new Command('report')
  .description('基于已有分析结果生成报告')
  .requiredOption('-i, --input <path>', '分析结果文件路径 (JSON)')
  .option('-o, --output <path>', '输出报告路径')
  .option('-f, --format <format>', '报告格式: md, html, json', 'md')
  .option('--template <path>', '自定义报告模板路径')
  .action(async (opts) => {
    try {
      logger.info(`生成报告: ${opts.input}`);

      if (!fs.existsSync(opts.input)) {
        logger.error(`输入文件不存在: ${opts.input}`);
        process.exit(1);
      }

      const inputContent = fs.readFileSync(opts.input, 'utf-8');
      let analysisResult: object;

      try {
        analysisResult = JSON.parse(inputContent);
      } catch {
        logger.error('输入文件JSON格式解析失败');
        process.exit(1);
      }

      const outputPath =
        opts.output ||
        opts.input.replace(/\.json$/, `.${opts.format}`);

      // 生成报告
      const reportContent = await generateReport(analysisResult, opts.format, opts.template);

      fs.mkdirSync(path.dirname(outputPath), { recursive: true });
      fs.writeFileSync(outputPath, reportContent, 'utf-8');

      logger.success(`报告已生成: ${outputPath}`);
    } catch (error) {
      logger.error(`报告生成出错: ${error}`);
      process.exit(1);
    }
  });

async function generateReport(
  data: object,
  format: string,
  templatePath?: string
): Promise<string> {
  if (format === 'json') {
    return JSON.stringify(data, null, 2);
  }

  if (templatePath && fs.existsSync(templatePath)) {
    const template = fs.readFileSync(templatePath, 'utf-8');
    return fillTemplate(template, data as Record<string, unknown>);
  }

  if (format === 'html') {
    return generateHtmlReport(data as Record<string, unknown>);
  }

  // Markdown格式
  return generateMarkdownReport(data as Record<string, unknown>);
}

function generateMarkdownReport(data: Record<string, unknown>): string {
  const sections: string[] = [];

  sections.push('# 病历自辩护分析报告\n');
  sections.push(`> 生成时间: ${new Date().toLocaleString('zh-CN')}\n`);

  if (data.selfDefense) {
    sections.push('## 自辩护报告\n');
    sections.push(`${data.selfDefense}\n`);
  }

  if (data.challenges) {
    sections.push('## 质疑点清单\n');
    sections.push(`${data.challenges}\n`);
  }

  if (data.dialogue) {
    sections.push('## 三轮对话记录\n');
    sections.push(`${data.dialogue}\n`);
  }

  if (data.scores) {
    sections.push('## 辩护评分\n');
    const scores = data.scores as Record<string, unknown>;
    for (const [key, value] of Object.entries(scores)) {
      sections.push(`- **${key}**: ${value}\n`);
    }
  }

  if (data.compliance) {
    sections.push('## 合规覆盖率\n');
    sections.push(`${data.compliance}\n`);
  }

  return sections.join('\n');
}

function generateHtmlReport(data: Record<string, unknown>): string {
  const html = `<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>病历自辩护分析报告</title>
  <style>
    body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
           max-width: 900px; margin: 0 auto; padding: 20px; background: #f5f5f5; }
    .card { background: white; border-radius: 8px; padding: 20px; margin-bottom: 16px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
    h1 { color: #1a73e8; border-bottom: 2px solid #1a73e8; padding-bottom: 10px; }
    h2 { color: #333; margin-top: 0; }
    .meta { color: #666; font-size: 14px; margin-bottom: 20px; }
    .badge { display: inline-block; padding: 4px 12px; border-radius: 12px; font-size: 12px;
             font-weight: 600; margin-right: 8px; }
    .badge-high { background: #fde7e7; color: #c5221f; }
    .badge-medium { background: #fef7e0; color: #e37400; }
    .badge-low { background: #e6f4ea; color: #1e8e3e; }
    pre { background: #f8f8f8; padding: 16px; border-radius: 8px; overflow-x: auto;
          border-left: 4px solid #1a73e8; }
    .dialogue { border-left: 4px solid #9334e6; }
    .score { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 12px; }
    .score-item { background: #f8f9fa; padding: 16px; border-radius: 8px; text-align: center; }
    .score-value { font-size: 28px; font-weight: 700; color: #1a73e8; }
    .score-label { color: #666; font-size: 14px; margin-top: 4px; }
  </style>
</head>
<body>
  <div class="card">
    <h1>病历自辩护分析报告</h1>
    <div class="meta">生成时间: ${new Date().toLocaleString('zh-CN')}</div>
  </div>`;

  let body = html;

  if (data.selfDefense) {
    body += `
  <div class="card">
    <h2>自辩护报告</h2>
    <pre>${escapeHtml(String(data.selfDefense))}</pre>
  </div>`;
  }

  if (data.challenges) {
    body += `
  <div class="card">
    <h2>质疑点清单</h2>
    <pre>${escapeHtml(String(data.challenges))}</pre>
  </div>`;
  }

  if (data.dialogue) {
    body += `
  <div class="card dialogue">
    <h2>三轮对话记录</h2>
    <pre>${escapeHtml(String(data.dialogue))}</pre>
  </div>`;
  }

  if (data.scores) {
    const scores = data.scores as Record<string, unknown>;
    body += `
  <div class="card">
    <h2>辩护评分</h2>
    <div class="score">`;
    for (const [key, value] of Object.entries(scores)) {
      const label = { completeness: '完整性', consistency: '一致性', explainability: '解释力', overall: '综合评分' }[key] || key;
      body += `
      <div class="score-item">
        <div class="score-value">${value}</div>
        <div class="score-label">${label}</div>
      </div>`;
    }
    body += `
    </div>
  </div>`;
  }

  body += `
</body>
</html>`;

  return body;
}

function fillTemplate(template: string, data: Record<string, unknown>): string {
  let result = template;
  for (const [key, value] of Object.entries(data)) {
    const placeholder = new RegExp(`\\{\\{${key}\\}\\}`, 'g');
    result = result.replace(placeholder, String(value));
  }
  return result;
}

function escapeHtml(text: string): string {
  return text
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#039;');
}
