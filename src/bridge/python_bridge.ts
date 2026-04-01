/**
 * Python进程管理 - 负责启动、管理Python子进程
 */

import { spawn, ChildProcess } from 'child_process';
import * as path from 'path';
import { logger } from '../logger';
import { config } from '../config';
import {
  Request,
  Response,
  serializeMessage,
  extractResponse,
  isSuccessResponse,
} from './message_protocol';

export interface BridgeOptions {
  pythonPath?: string;
  scriptPath?: string;
  timeout?: number;
  env?: Record<string, string>;
}

const DEFAULT_TIMEOUT = 120000; // 2分钟

export class PythonBridge {
  private pythonPath: string;
  private scriptPath: string;
  private process: ChildProcess | null = null;
  private timeout: number;
  private customEnv: Record<string, string>;

  constructor(options: BridgeOptions = {}) {
    this.pythonPath = options.pythonPath || config.getPythonPath() || 'python';
    this.scriptPath =
      options.scriptPath ||
      path.join(__dirname, '..', '..', 'scripts', 'run_analysis.py');
    this.timeout = options.timeout || DEFAULT_TIMEOUT;
    this.customEnv = options.env || {};
  }

  /**
   * 检查Python环境是否可用
   */
  async checkHealth(): Promise<boolean> {
    try {
      const resp = await this.sendRequest({
        version: '1.0',
        request_id: `health_${Date.now()}`,
        timestamp: Date.now(),
        action: 'health',
      });
      return resp.success === true && resp.action === 'health';
    } catch {
      return false;
    }
  }

  /**
   * 发送请求到Python后端并获取响应
   */
  async sendRequest(request: Request): Promise<Response> {
    // 确保进程正在运行
    await this.ensureRunning();

    return new Promise((resolve, reject) => {
      let stdout = '';
      let stderr = '';
      let timeoutId: NodeJS.Timeout;

      const cleanup = () => {
        if (timeoutId) clearTimeout(timeoutId);
      };

      // 设置超时
      timeoutId = setTimeout(() => {
        cleanup();
        logger.error(`请求超时 (${this.timeout}ms): ${request.request_id}`);
        reject(new Error(`请求超时: ${request.request_id}`));
      }, this.timeout);

      this.process!.stdout!.on('data', (data) => {
        stdout += data.toString();
      });

      this.process!.stderr!.on('data', (data) => {
        stderr += data.toString();
      });

      this.process!.on('error', (err) => {
        cleanup();
        logger.error(`Python进程错误: ${err.message}`);
        this.process = null;
        reject(err);
      });

      this.process!.on('close', (code) => {
        cleanup();
        if (code !== 0 && stdout.length === 0) {
          logger.error(`Python后端错误: ${stderr || `进程退出码: ${code}`}`);
          reject(new Error(stderr || `进程退出码: ${code}`));
          return;
        }

        try {
          const response = extractResponse(stdout);
          resolve(response);
        } catch (err) {
          reject(err);
        }
      });

      // 发送请求
      logger.debug(`发送请求: ${request.action} (${request.request_id})`);
      this.process!.stdin!.write(serializeMessage(request));
      this.process!.stdin!.end();
    });
  }

  /**
   * 确保Python进程正在运行
   */
  private async ensureRunning(): Promise<void> {
    if (this.process && !this.process.killed) {
      return;
    }

    return new Promise((resolve, reject) => {
      logger.info(`启动Python后端: ${this.scriptPath}`);

      const env = {
        ...process.env,
        PYTHONUNBUFFERED: '1',
        ...this.customEnv,
      };

      this.process = spawn(this.pythonPath, [this.scriptPath], {
        stdio: ['pipe', 'pipe', 'pipe'],
        env,
        cwd: path.dirname(this.scriptPath),
      });

      let stderr = '';

      this.process.stderr!.on('data', (data) => {
        stderr += data.toString();
      });

      this.process.on('error', (err) => {
        logger.error(`无法启动Python进程: ${err.message}`);
        this.process = null;
        reject(err);
      });

      // 等待进程就绪（简单等待一小段时间让进程启动）
      setTimeout(() => {
        if (this.process && !this.process.killed) {
          logger.debug('Python后端已启动');
          resolve();
        } else {
          reject(new Error(`Python进程启动失败: ${stderr}`));
        }
      }, 500);
    });
  }

  /**
   * 关闭Python进程
   */
  close(): void {
    if (this.process && !this.process.killed) {
      logger.debug('关闭Python后端');
      this.process.kill();
      this.process = null;
    }
  }

  /**
   * 发送分析请求的便捷方法
   */
  async analyze(params: {
    record: Record<string, unknown>;
    format?: string;
    rounds?: number;
    temperature?: number;
    output?: string;
  }): Promise<{ success: boolean; output?: string; summary?: string; error?: string }> {
    try {
      const request: Request = {
        version: '1.0',
        request_id: `analyze_${Date.now()}`,
        timestamp: Date.now(),
        action: 'analyze',
        record: params.record,
        format: (params.format as 'md' | 'html' | 'json') || 'md',
        rounds: params.rounds,
        temperature: params.temperature,
        output: params.output,
      };

      const resp = await this.sendRequest(request);

      if (isSuccessResponse(resp)) {
        return {
          success: true,
          output: resp.output,
          summary: resp.summary,
        };
      } else {
        return {
          success: false,
          error: resp.error,
        };
      }
    } catch (err) {
      return {
        success: false,
        error: err instanceof Error ? err.message : String(err),
      };
    }
  }
}

// 单例实例
let bridgeInstance: PythonBridge | null = null;

export function getPythonBridge(): PythonBridge {
  if (!bridgeInstance) {
    bridgeInstance = new PythonBridge();
  }
  return bridgeInstance;
}

export function resetPythonBridge(): void {
  if (bridgeInstance) {
    bridgeInstance.close();
    bridgeInstance = null;
  }
}
