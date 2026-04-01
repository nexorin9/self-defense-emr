import { Command } from 'commander';
import * as readline from 'readline';
import { spawn } from 'child_process';
import * as path from 'path';
import { logger } from '../logger';

export const interactiveCommand = new Command('interactive')
  .description('启动交互式CLI模式，逐步输入病历并查看分析结果')
  .option('-t, --type <type>', '病历类型: generic(通用), emr(电子病历), prescription(处方)', 'generic')
  .option('-r, --rounds <n>', '对话轮次 (默认: 3)', '3')
  .option('--save-history', '保存交互历史到文件', false)
  .action(async (opts) => {
    try {
      logger.info('启动交互式模式...');
      await runInteractive(opts);
    } catch (error) {
      logger.error(`交互模式出错: ${error}`);
      process.exit(1);
    }
  });

interface InteractiveOptions {
  type: string;
  rounds: number;
  saveHistory: boolean;
}

async function runInteractive(options: InteractiveOptions): Promise<void> {
  const rl = readline.createInterface({
    input: process.stdin,
    output: process.stdout,
  });

  const prompt = (question: string): Promise<string> => {
    return new Promise((resolve) => rl.question(question, resolve));
  };

  console.log('\n========== 病历自辩护交互系统 ==========\n');
  console.log('提示: 输入病历文本后，系统将生成自辩护报告和质疑点');
  console.log('      支持多轮对话，输入空行或 "quit" 退出\n');

  const historyLines: string[] = [];
  const sessionId = Date.now();

  const pythonScript = path.join(__dirname, '..', '..', 'scripts', 'run_analysis.py');

  while (true) {
    console.log('\n--- 请输入病历文本 (输入空行结束) ---');

    const lines: string[] = [];
    let lineCount = 0;

    // 多行输入
    while (true) {
      const input = await prompt(`> `);
      if (input.trim() === '' || input.toLowerCase() === 'quit') {
        if (lines.length > 0) break;
        continue;
      }
      if (input.toLowerCase() === 'exit') {
        console.log('\n退出交互模式，再见！');
        rl.close();
        return;
      }
      lines.push(input);
      lineCount++;
    }

    if (lines.length === 0) {
      console.log('未输入内容，请重新输入');
      continue;
    }

    const recordText = lines.join('\n');
    historyLines.push(`[病历输入]\n${recordText}\n`);

    console.log('\n正在分析病历，请稍候...\n');

    try {
      const result = await callPythonInteractive({
        action: 'analyze',
        record: { text: recordText, type: options.type },
        rounds: options.rounds,
        format: 'md',
      });

      if (result.success) {
        console.log('\n========== 自辩护报告 ==========\n');
        console.log(result.selfDefense || '无');
        console.log('\n========== 质疑点清单 ==========\n');
        console.log(result.challenges || '无');
        console.log('\n========== 对话轮次 ==========\n');
        console.log(result.dialogue || '无');

        historyLines.push(
          `[分析结果]\n自辩护报告:\n${result.selfDefense || '无'}\n\n质疑点:\n${result.challenges || '无'}\n\n对话:\n${result.dialogue || '无'}\n`
        );

        if (result.scores) {
          console.log('\n========== 辩护评分 ==========\n');
          console.log(`完整性: ${result.scores.completeness || 'N/A'}`);
          console.log(`一致性: ${result.scores.consistency || 'N/A'}`);
          console.log(`解释力: ${result.scores.explainability || 'N/A'}`);
          console.log(`综合评分: ${result.scores.overall || 'N/A'}`);
        }
      } else {
        console.error(`\n分析失败: ${result.error}`);
        historyLines.push(`[分析失败]\n${result.error}\n`);
      }
    } catch (err) {
      console.error(`\n调用出错: ${err}`);
      historyLines.push(`[调用出错]\n${err}\n`);
    }

    const again = await prompt('\n是否继续分析下一个病历? (y/n): ');
    if (again.toLowerCase() !== 'y') {
      break;
    }
  }

  rl.close();

  // 保存历史
  if (options.saveHistory && historyLines.length > 0) {
    const historyFile = path.join('output', `session_${sessionId}.txt`);
    const fs = await import('fs');
    fs.mkdirSync(path.dirname(historyFile), { recursive: true });
    fs.writeFileSync(historyFile, historyLines.join('\n---\n'));
    console.log(`\n交互历史已保存至: ${historyFile}`);
  }

  console.log('\n感谢使用，再见！');
}

async function callPythonInteractive(params: {
  action: string;
  record: object;
  rounds: number;
  format: string;
}): Promise<{
  success: boolean;
  selfDefense?: string;
  challenges?: string;
  dialogue?: string;
  scores?: { completeness?: string; consistency?: string; explainability?: string; overall?: string };
  error?: string;
}> {
  return new Promise((resolve) => {
    const pythonScript = path.join(__dirname, '..', '..', 'scripts', 'run_analysis.py');
    const pythonProcess = spawn('python', [pythonScript], {
      stdio: ['pipe', 'pipe', 'pipe'],
    });

    let stdout = '';
    let stderr = '';

    pythonProcess.stdout.on('data', (data) => { stdout += data.toString(); });
    pythonProcess.stderr.on('data', (data) => { stderr += data.toString(); });

    pythonProcess.on('close', (code) => {
      if (code !== 0) {
        resolve({ success: false, error: stderr || `进程退出码: ${code}` });
        return;
      }

      try {
        const lines = stdout.trim().split('\n');
        const lastLine = lines[lines.length - 1];
        const result = JSON.parse(lastLine);
        resolve(result);
      } catch {
        resolve({ success: false, error: stdout || '解析响应失败' });
      }
    });

    pythonProcess.stdin.write(JSON.stringify(params));
    pythonProcess.stdin.end();
  });
}
