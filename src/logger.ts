type LogLevel = 'debug' | 'info' | 'warn' | 'error' | 'success';

const LEVEL_PRIORITY: Record<LogLevel, number> = {
  debug: 0,
  info: 1,
  warn: 2,
  error: 3,
  success: 4,
};

class Logger {
  private verbose: boolean = false;
  private quiet: boolean = false;

  setVerbose(verbose: boolean): void {
    this.verbose = verbose;
  }

  setQuiet(quiet: boolean): void {
    this.quiet = quiet;
  }

  private shouldPrint(level: LogLevel): boolean {
    if (this.quiet && (level === 'error' || level === 'success')) return true;
    if (level === 'debug' && !this.verbose) return false;
    return !this.quiet;
  }

  private formatMessage(level: LogLevel, message: string): string {
    const timestamp = new Date().toLocaleTimeString('zh-CN', {
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit',
      hour12: false,
    });

    const levelTag = {
      debug: '[DEBUG]',
      info: '[INFO]',
      warn: '[WARN]',
      error: '[ERROR]',
      success: '[ OK ]',
    }[level];

    return `${timestamp} ${levelTag} ${message}`;
  }

  debug(message: string, ...args: unknown[]): void {
    if (!this.shouldPrint('debug')) return;
    const formatted = this.formatMessage('debug', message);
    if (args.length > 0) {
      console.log(formatted, ...args);
    } else {
      console.log(formatted);
    }
  }

  info(message: string, ...args: unknown[]): void {
    if (!this.shouldPrint('info')) return;
    const formatted = this.formatMessage('info', message);
    if (args.length > 0) {
      console.log(formatted, ...args);
    } else {
      console.log(formatted);
    }
  }

  warn(message: string, ...args: unknown[]): void {
    if (!this.shouldPrint('warn')) return;
    const formatted = this.formatMessage('warn', message);
    if (args.length > 0) {
      console.warn(formatted, ...args);
    } else {
      console.warn(formatted);
    }
  }

  error(message: string, ...args: unknown[]): void {
    if (!this.shouldPrint('error')) return;
    const formatted = this.formatMessage('error', message);
    if (args.length > 0) {
      console.error(formatted, ...args);
    } else {
      console.error(formatted);
    }
  }

  success(message: string, ...args: unknown[]): void {
    if (!this.shouldPrint('success')) return;
    const formatted = this.formatMessage('success', message);
    if (args.length > 0) {
      console.log(formatted, ...args);
    } else {
      console.log(formatted);
    }
  }

  // 格式化输出（不被quiet模式屏蔽）
  log(message: string, ...args: unknown[]): void {
    if (args.length > 0) {
      console.log(message, ...args);
    } else {
      console.log(message);
    }
  }

  // 分隔线
  divider(): void {
    if (!this.quiet) {
      console.log('─'.repeat(60));
    }
  }

  // 进度输出
  progress(current: number, total: number, message?: string): void {
    const barLength = 30;
    const filled = Math.round((current / total) * barLength);
    const bar = '█'.repeat(filled) + '░'.repeat(barLength - filled);
    const percent = Math.round((current / total) * 100);
    const prefix = `[${bar}] ${percent}%`;
    if (message) {
      console.log(`${prefix} ${message}`);
    } else {
      console.log(prefix);
    }
  }
}

export const logger = new Logger();
