/**
 * JSON消息协议 - 定义CLI与Python后端之间的通信格式
 */

export interface BaseMessage {
  version: string;
  request_id: string;
  timestamp: number;
}

export interface AnalyzeRequest extends BaseMessage {
  action: 'analyze';
  record: RecordContent;
  format?: 'md' | 'html' | 'json';
  rounds?: number;
  temperature?: number;
  output?: string;
}

export interface BatchRequest extends BaseMessage {
  action: 'batch';
  records: RecordContent[];
  format?: 'md' | 'html' | 'json';
  rounds?: number;
  temperature?: number;
  output_dir?: string;
}

export interface HealthRequest extends BaseMessage {
  action: 'health';
}

export type RecordContent = Record<string, unknown>;

export type Request = AnalyzeRequest | BatchRequest | HealthRequest;

export interface SuccessResponse {
  version: string;
  request_id: string;
  success: true;
  action: string;
  output?: string;
  summary?: string;
  results?: unknown[];
  error?: never;
}

export interface ErrorResponse {
  version: string;
  request_id: string;
  success: false;
  action: string;
  error: string;
  details?: string;
  output?: never;
  summary?: never;
  results?: never;
}

export type Response = SuccessResponse | ErrorResponse;

/**
 * 创建请求ID
 */
export function createRequestId(): string {
  return `req_${Date.now()}_${Math.random().toString(36).substring(2, 9)}`;
}

/**
 * 创建基础消息
 */
export function createBaseMessage(): Pick<BaseMessage, 'version' | 'request_id' | 'timestamp'> {
  return {
    version: '1.0',
    request_id: createRequestId(),
    timestamp: Date.now(),
  };
}

/**
 * 序列化消息为JSON行
 */
export function serializeMessage(msg: Request): string {
  return JSON.stringify(msg);
}

/**
 * 反序列化JSON为消息
 */
export function deserializeMessage(data: string): Response {
  try {
    const parsed = JSON.parse(data);
    return parsed as Response;
  } catch {
    throw new Error(`无法解析消息: ${data}`);
  }
}

/**
 * 从stdout提取响应（处理多行输出）
 */
export function extractResponse(stdout: string): Response {
  const lines = stdout.trim().split('\n');
  const lastLine = lines[lines.length - 1];

  try {
    return JSON.parse(lastLine) as Response;
  } catch {
    // 尝试在整个输出中查找JSON对象
    const match = stdout.match(/\{[\s\S]*"success":\s*(true|false)[\s\S]*\}/);
    if (match) {
      try {
        return JSON.parse(match[0]) as Response;
      } catch {
        // fall through to error
      }
    }
    throw new Error(`无法从输出中提取JSON响应: ${stdout.substring(0, 200)}`);
  }
}

/**
 * 验证响应是否成功
 */
export function isSuccessResponse(resp: Response): resp is SuccessResponse {
  return resp.success === true;
}

/**
 * 验证健康检查响应
 */
export function isHealthResponse(resp: Response): boolean {
  return 'action' in resp && resp.action === 'health';
}
