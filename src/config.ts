import * as fs from 'fs';
import * as path from 'path';

interface Config {
  apiProvider: 'anthropic' | 'openai';
  apiKey: string | undefined;
  model: string;
  maxTokens: number;
  temperature: number;
  maxRounds: number;
  outputDir: string;
  dataDir: string;
  rulesDir: string;
  verbose: boolean;
  pythonPath: string;
}

const defaultConfig: Config = {
  apiProvider: 'anthropic',
  apiKey: undefined,
  model: 'claude-sonnet-4-20250514',
  maxTokens: 4096,
  temperature: 0.7,
  maxRounds: 3,
  outputDir: 'output',
  dataDir: 'data',
  rulesDir: 'rules',
  verbose: false,
  pythonPath: 'python',
};

class ConfigManager {
  private config: Config = { ...defaultConfig };
  private configPath: string | null = null;

  loadConfig(configPath?: string): void {
    if (configPath) {
      this.configPath = configPath;
      this.loadFromFile(configPath);
    } else {
      // 尝试从默认位置加载
      const defaultPaths = [
        'config.json',
        'config.local.json',
        path.join(process.env.HOME || '', '.sdemr', 'config.json'),
      ];
      for (const p of defaultPaths) {
        if (fs.existsSync(p)) {
          this.configPath = p;
          this.loadFromFile(p);
          break;
        }
      }
    }

    // 环境变量覆盖
    if (process.env.SDEMR_API_PROVIDER) {
      this.config.apiProvider = process.env.SDEMR_API_PROVIDER as 'anthropic' | 'openai';
    }
    if (process.env.SDEMR_API_KEY) {
      this.config.apiKey = process.env.SDEMR_API_KEY;
    }
    if (process.env.SDEMR_MODEL) {
      this.config.model = process.env.SDEMR_MODEL;
    }
    if (process.env.SDEMR_MAX_TOKENS) {
      this.config.maxTokens = parseInt(process.env.SDEMR_MAX_TOKENS, 10);
    }
    if (process.env.SDEMR_TEMPERATURE) {
      this.config.temperature = parseFloat(process.env.SDEMR_TEMPERATURE);
    }
    if (process.env.SDEMR_MAX_ROUNDS) {
      this.config.maxRounds = parseInt(process.env.SDEMR_MAX_ROUNDS, 10);
    }
    if (process.env.SDEMR_OUTPUT_DIR) {
      this.config.outputDir = process.env.SDEMR_OUTPUT_DIR;
    }
    if (process.env.SDEMR_PYTHON_PATH) {
      this.config.pythonPath = process.env.SDEMR_PYTHON_PATH;
    }
  }

  private loadFromFile(filePath: string): void {
    try {
      const content = fs.readFileSync(filePath, 'utf-8');
      const loaded = JSON.parse(content);
      this.config = { ...defaultConfig, ...this.config, ...loaded };
    } catch (e) {
      console.warn(`警告: 无法加载配置文件 ${filePath}: ${e}`);
    }
  }

  get(): Config {
    return { ...this.config };
  }

  getApiKey(): string | undefined {
    return this.config.apiKey;
  }

  getApiProvider(): 'anthropic' | 'openai' {
    return this.config.apiProvider;
  }

  getModel(): string {
    return this.config.model;
  }

  getMaxTokens(): number {
    return this.config.maxTokens;
  }

  getTemperature(): number {
    return this.config.temperature;
  }

  getMaxRounds(): number {
    return this.config.maxRounds;
  }

  getOutputDir(): string {
    return this.config.outputDir;
  }

  getDataDir(): string {
    return this.config.dataDir;
  }

  getRulesDir(): string {
    return this.config.rulesDir;
  }

  getPythonPath(): string {
    return this.config.pythonPath;
  }

  isVerbose(): boolean {
    return this.config.verbose;
  }

  setVerbose(verbose: boolean): void {
    this.config.verbose = verbose;
  }

  saveConfig(filePath?: string): void {
    const targetPath = filePath || this.configPath || 'config.json';
    fs.writeFileSync(targetPath, JSON.stringify(this.config, null, 2), 'utf-8');
  }
}

export const config = new ConfigManager();
export type { Config };
