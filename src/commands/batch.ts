import { Command } from 'commander';
import * as fs from 'fs';
import * as path from 'path';
import { spawn } from 'child_process';
import { logger } from '../logger';

export const batchCommand = new Command('batch')
  .description('批量分析多个病历文件')
  .requiredOption('-d, --dir <path>', '病历文件目录路径')
  .requiredOption('-p, --pattern <pattern>', '文件匹配模式 (如 *.json, *.txt)', '*.json')
  .option('-o, --output <path>', '输出目录 (默认: output/batch_时间戳/)')
  .option('-f, --format <format>', '报告格式: md, html, json', 'md')
  .option('-r, --rounds <n>', '对话轮次 (默认: 3)', '3')
  .option('-t, --temperature <n>', 'LLM温度参数 (默认: 0.7)', '0.7')
  .option('--parallel <n>', '并行处理数量 (默认: 2)', '2')
  .option('--continue-on-error', '遇到错误继续处理后续文件', false)
  .action(async (opts) => {
    try {
      logger.info(`开始批量分析: ${opts.dir}`);
      logger.info(`文件匹配模式: ${opts.pattern}`);
      logger.info(`并行数量: ${opts.parallel}`);

      // 检查目录
      if (!fs.existsSync(opts.dir)) {
        logger.error(`目录不存在: ${opts.dir}`);
        process.exit(1);
      }

      // 收集匹配的文件
      const files = collectFiles(opts.dir, opts.pattern);
      if (files.length === 0) {
        logger.warn(`没有找到匹配的文件: ${opts.pattern}`);
        process.exit(0);
      }

      logger.info(`找到 ${files.length} 个文件待处理`);

      // 创建输出目录
      const outputDir = opts.output || path.join('output', `batch_${Date.now()}`);
      fs.mkdirSync(outputDir, { recursive: true });

      // 批量处理
      const results = await batchProcess(files, {
        outputDir,
        format: opts.format,
        rounds: parseInt(opts.rounds, 10),
        temperature: parseFloat(opts.temperature),
        parallel: parseInt(opts.parallel, 10),
        continueOnError: opts.continueOnError,
      });

      // 输出汇总
      printBatchSummary(results, outputDir);
    } catch (error) {
      logger.error(`批量处理出错: ${error}`);
      process.exit(1);
    }
  });

function collectFiles(dir: string, pattern: string): string[] {
  const files: string[] = [];
  const patternExt = pattern.replace('*', '');

  const entries = fs.readdirSync(dir, { withFileTypes: true });
  for (const entry of entries) {
    const fullPath = path.join(dir, entry.name);
    if (entry.isFile() && (pattern === '*' || entry.name.endsWith(patternExt))) {
      files.push(fullPath);
    } else if (entry.isDirectory()) {
      files.push(...collectFiles(fullPath, pattern));
    }
  }

  return files.sort();
}

interface BatchOptions {
  outputDir: string;
  format: string;
  rounds: number;
  temperature: number;
  parallel: number;
  continueOnError: boolean;
}

interface BatchResult {
  file: string;
  success: boolean;
  output?: string;
  error?: string;
  duration: number;
}

async function batchProcess(
  files: string[],
  options: BatchOptions
): Promise<BatchResult[]> {
  const results: BatchResult[] = [];
  let index = 0;

  // 并行处理控制
  const runners: Promise<void>[] = [];

  const runNext = (): Promise<void> => {
    if (index >= files.length) return Promise.resolve();

    const file = files[index++];
    const startTime = Date.now();
    const outputFile = path.join(
      options.outputDir,
      `${path.basename(file, path.extname(file))}.${options.format}`
    );

    logger.info(`[${index}/${files.length}] 处理中: ${path.basename(file)}`);

    return processFile(file, outputFile, options)
      .then((result) => {
        results.push({ file, ...result, duration: Date.now() - startTime });
        if (result.success) {
          logger.success(`[${index}/${files.length}] 完成: ${path.basename(file)}`);
        } else {
          logger.error(`[${index}/${files.length}] 失败: ${path.basename(file)} - ${result.error}`);
        }
      })
      .catch((err) => {
        results.push({
          file,
          success: false,
          error: String(err),
          duration: Date.now() - startTime,
        });
        if (!options.continueOnError) {
          logger.error(`处理中断: ${err}`);
        }
      })
      .then(() => runNext());
  };

  // 启动并行任务
  for (let i = 0; i < Math.min(options.parallel, files.length); i++) {
    runners.push(runNext());
  }

  await Promise.all(runners);
  return results;
}

async function processFile(
  file: string,
  outputFile: string,
  options: BatchOptions
): Promise<{ success: boolean; output?: string; error?: string }> {
  return new Promise((resolve) => {
    const content = fs.readFileSync(file, 'utf-8');
    let recordData: object;

    if (file.endsWith('.json')) {
      try {
        recordData = JSON.parse(content);
      } catch {
        resolve({ success: false, error: 'JSON解析失败' });
        return;
      }
    } else {
      recordData = { text: content };
    }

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
        if (result.success && result.output) {
          // 移动输出文件到目标目录
          const finalOutput = outputFile;
          fs.mkdirSync(path.dirname(finalOutput), { recursive: true });
          resolve({ success: true, output: finalOutput });
        } else {
          resolve({ success: false, error: result.error || '未知错误' });
        }
      } catch {
        resolve({ success: false, error: stdout || '解析响应失败' });
      }
    });

    pythonProcess.stdin.write(JSON.stringify({
      action: 'analyze',
      record: recordData,
      format: options.format,
      rounds: options.rounds,
      temperature: options.temperature,
      output: outputFile,
    }));
    pythonProcess.stdin.end();
  });
}

function printBatchSummary(results: BatchResult[], outputDir: string): void {
  const successCount = results.filter((r) => r.success).length;
  const failCount = results.length - successCount;
  const totalDuration = results.reduce((sum, r) => sum + r.duration, 0);

  console.log('\n========== 批量处理汇总 ==========');
  console.log(`总计: ${results.length} 个文件`);
  console.log(`成功: ${successCount} 个`);
  console.log(`失败: ${failCount} 个`);
  console.log(`总耗时: ${(totalDuration / 1000).toFixed(1)}s`);
  console.log(`平均耗时: ${(totalDuration / results.length / 1000).toFixed(1)}s/文件`);
  console.log(`输出目录: ${outputDir}`);

  if (failCount > 0) {
    console.log('\n失败文件列表:');
    results
      .filter((r) => !r.success)
      .forEach((r) => {
        console.log(`  - ${path.basename(r.file)}: ${r.error}`);
      });
  }
}
