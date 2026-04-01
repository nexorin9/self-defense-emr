import { Command } from 'commander';
import * as readline from 'readline';
import * as fs from 'fs';
import * as path from 'path';
import { spawn } from 'child_process';
import { logger } from '../logger';
import { config } from '../config';

export const analyzeCommand = new Command('analyze')
  .description('分析单个病历文本，生成自辩护报告和质疑点')
  .requiredOption('-i, --input <path>', '病历文件路径 (JSON或TXT)')
  .option('-o, --output <path>', '输出报告路径 (默认: output/报告时间戳.md)')
  .option('-f, --format <format>', '报告格式: md, html, json', 'md')
  .option('-r, --rounds <n>', '对话轮次 (默认: 3)', '3')
  .option('-t, --temperature <n>', 'LLM温度参数 (默认: 0.7)', '0.7')
  .action(async (opts) => {
    try {
      logger.info(`开始分析病历: ${opts.input}`);

      // 验证输入文件存在
      if (!fs.existsSync(opts.input)) {
        logger.error(`输入文件不存在: ${opts.input}`);
        process.exit(1);
      }

      // 读取病历文件
      const inputContent = fs.readFileSync(opts.input, 'utf-8');
      let recordData: object;

      if (opts.input.endsWith('.json')) {
        try {
          recordData = JSON.parse(inputContent);
        } catch (e) {
          logger.error('病历文件JSON格式解析失败');
          process.exit(1);
        }
      } else {
        // 纯文本病历，传给Python后端处理
        recordData = { text: inputContent };
      }

      // 确定输出路径
      const outputDir = path.dirname(opts.output || '');
      const outputFilename = opts.output || path.join(
        outputDir || 'output',
        `report_${Date.now()}.${opts.format}`
      );

      // 调用Python后端
      logger.info('调用病历分析后端...');
      const result = await callPythonBackend({
        action: 'analyze',
        record: recordData,
        format: opts.format,
        rounds: parseInt(opts.rounds, 10),
        temperature: parseFloat(opts.temperature),
        output: outputFilename,
      });

      if (result.success) {
        logger.success(`分析完成！报告已保存至: ${result.output || outputFilename}`);
        if (result.summary) {
          console.log('\n=== 分析摘要 ===');
          console.log(result.summary);
        }
      } else {
        logger.error(`分析失败: ${result.error}`);
        process.exit(1);
      }
    } catch (error) {
      logger.error(`分析过程出错: ${error}`);
      process.exit(1);
    }
  });

async function callPythonBackend(params: {
  action: string;
  record: object;
  format?: string;
  rounds?: number;
  temperature?: number;
  output?: string;
}): Promise<{
  success: boolean;
  output?: string;
  summary?: string;
  error?: string;
}> {
  return new Promise((resolve) => {
    const pythonScript = path.join(__dirname, '..', '..', 'scripts', 'run_analysis.py');
    const pythonProcess = spawn('python', [pythonScript], {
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

    pythonProcess.on('close', (code) => {
      if (code !== 0) {
        logger.error(`Python后端错误: ${stderr}`);
        resolve({ success: false, error: stderr || `进程退出码: ${code}` });
        return;
      }

      try {
        // 尝试解析多行JSON输出（最后一行为完整JSON）
        const lines = stdout.trim().split('\n');
        const lastLine = lines[lines.length - 1];
        const result = JSON.parse(lastLine);
        resolve(result);
      } catch (e) {
        // 如果不是JSON格式，检查是否包含成功/失败标记
        if (stdout.includes('"success": true') || stdout.includes('"success":true')) {
          try {
            const match = stdout.match(/\{[\s\S]*"success":\s*(true|false)[\s\S]*\}/);
            if (match) {
              resolve(JSON.parse(match[0]));
            }
          } catch {}
        }
        resolve({ success: false, error: stdout || '未知错误' });
      }
    });

    // 发送输入数据给Python
    pythonProcess.stdin.write(JSON.stringify(params));
    pythonProcess.stdin.end();
  });
}
