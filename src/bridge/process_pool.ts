/**
 * Python进程池管理 - 管理多个Python进程以支持并发请求
 */

import { PythonBridge, BridgeOptions } from './python_bridge';
import { Request, Response } from './message_protocol';
import { logger } from '../logger';

export interface PoolOptions {
  minSize?: number;
  maxSize?: number;
  idleTimeout?: number;
  bridgeOptions?: BridgeOptions;
}

const DEFAULT_MIN_SIZE = 1;
const DEFAULT_MAX_SIZE = 4;
const DEFAULT_IDLE_TIMEOUT = 60000; // 1分钟

interface PooledBridge {
  bridge: PythonBridge;
  inUse: boolean;
  lastUsed: number;
}

export class ProcessPool {
  private minSize: number;
  private maxSize: number;
  private idleTimeout: number;
  private bridgeOptions: BridgeOptions;
  private pool: PooledBridge[] = [];
  private waitingRequests: Array<{
    request: Request;
    resolve: (resp: Response) => void;
    reject: (err: Error) => void;
  }> = [];

  constructor(options: PoolOptions = {}) {
    this.minSize = options.minSize ?? DEFAULT_MIN_SIZE;
    this.maxSize = options.maxSize ?? DEFAULT_MAX_SIZE;
    this.idleTimeout = options.idleTimeout ?? DEFAULT_IDLE_TIMEOUT;
    this.bridgeOptions = options.bridgeOptions ?? {};
  }

  /**
   * 初始化进程池
   */
  async initialize(): Promise<void> {
    logger.info(`初始化进程池 (min=${this.minSize}, max=${this.maxSize})`);

    // 启动最小数量的进程
    const initPromises: Promise<void>[] = [];
    for (let i = 0; i < this.minSize; i++) {
      initPromises.push(this.createBridge());
    }
    await Promise.all(initPromises);

    // 启动空闲检查
    this.startIdleChecker();
  }

  /**
   * 创建新的桥接进程
   */
  private async createBridge(): Promise<void> {
    const bridge = new PythonBridge(this.bridgeOptions);
    const pooledBridge: PooledBridge = {
      bridge,
      inUse: false,
      lastUsed: Date.now(),
    };
    this.pool.push(pooledBridge);
    logger.debug(`创建新Python进程 (当前池大小: ${this.pool.length})`);
  }

  /**
   * 获取可用的桥接进程
   */
  private async getAvailableBridge(): Promise<PooledBridge> {
    // 1. 找空闲的进程
    for (const pb of this.pool) {
      if (!pb.inUse) {
        pb.inUse = true;
        pb.lastUsed = Date.now();
        return pb;
      }
    }

    // 2. 如果池未满，创建新进程
    if (this.pool.length < this.maxSize) {
      await this.createBridge();
      const newPb = this.pool[this.pool.length - 1];
      newPb.inUse = true;
      newPb.lastUsed = Date.now();
      return newPb;
    }

    // 3. 等待空闲进程
    return new Promise((resolve, reject) => {
      const timeout = setTimeout(() => {
        reject(new Error('获取进程超时'));
      }, 30000);

      this.waitingRequests.push({
        request: {} as Request,
        resolve: (resp) => {
          clearTimeout(timeout);
          resolve(resp as unknown as PooledBridge);
        },
        reject: (err) => {
          clearTimeout(timeout);
          reject(err);
        },
      });
    });
  }

  /**
   * 释放桥接进程回池中
   */
  private releaseBridge(pb: PooledBridge): void {
    pb.inUse = false;
    pb.lastUsed = Date.now();

    // 处理等待中的请求
    if (this.waitingRequests.length > 0) {
      const waiting = this.waitingRequests.shift()!;
      pb.inUse = true;
      pb.lastUsed = Date.now();

      pb.bridge
        .sendRequest(waiting.request)
        .then(waiting.resolve)
        .catch(waiting.reject);
    }
  }

  /**
   * 发送请求到池中任意可用的进程
   */
  async sendRequest(request: Request): Promise<Response> {
    // 如果池未初始化，先初始化
    if (this.pool.length === 0) {
      await this.initialize();
    }

    const pb = await this.getAvailableBridge();

    try {
      const response = await pb.bridge.sendRequest(request);
      this.releaseBridge(pb);
      return response;
    } catch (err) {
      this.releaseBridge(pb);
      throw err;
    }
  }

  /**
   * 启动空闲进程检查器
   */
  private startIdleChecker(): void {
    setInterval(() => {
      const now = Date.now();
      let idleCount = 0;

      for (const pb of this.pool) {
        if (!pb.inUse && now - pb.lastUsed > this.idleTimeout) {
          idleCount++;
        }
      }

      // 只在超过最小数量时才关闭空闲进程
      while (this.pool.length > this.minSize && idleCount > 0) {
        const idx = this.pool.findIndex(
          (pb) => !pb.inUse && now - pb.lastUsed > this.idleTimeout
        );
        if (idx !== -1) {
          this.pool[idx].bridge.close();
          this.pool.splice(idx, 1);
          idleCount--;
          logger.debug(`关闭空闲Python进程 (池大小: ${this.pool.length})`);
        } else {
          break;
        }
      }
    }, this.idleTimeout / 2);
  }

  /**
   * 关闭所有进程
   */
  close(): void {
    logger.info(`关闭进程池 (${this.pool.length} 个进程)`);
    for (const pb of this.pool) {
      pb.bridge.close();
    }
    this.pool = [];
    this.waitingRequests = [];
  }

  /**
   * 获取池状态
   */
  getStatus(): { total: number; inUse: number; idle: number; waiting: number } {
    const inUse = this.pool.filter((pb) => pb.inUse).length;
    return {
      total: this.pool.length,
      inUse,
      idle: this.pool.length - inUse,
      waiting: this.waitingRequests.length,
    };
  }
}

// 单例实例
let poolInstance: ProcessPool | null = null;

export function getProcessPool(options?: PoolOptions): ProcessPool {
  if (!poolInstance) {
    poolInstance = new ProcessPool(options);
  }
  return poolInstance;
}

export function resetProcessPool(): void {
  if (poolInstance) {
    poolInstance.close();
    poolInstance = null;
  }
}
