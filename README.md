# 病历自辩护生成与审查系统

## 项目概述

**Self-Defense Medical Record (病历自辩护审查系统)**

输入病历文本后，LLM自动生成病历第一人称自辩护报告，同时生成检查官视角的质疑点清单，并支持质疑→辩护→反驳的三轮对话。帮助医生在飞行检查/等级评审前预知潜在质疑点，从"被动被查"变为"主动自证"。

## 核心功能

- **自辩护生成**：病历以第一人称生成"我为什么合规"的辩护叙事
- **质疑点提取**：基于合规规则库生成检查官视角的潜在质疑清单
- **三轮对话**：支持质疑→辩护→反驳的多轮深度对话
- **多格式报告**：输出Markdown和HTML格式的完整分析报告

## 技术栈

- **Python**：数据处理、合规规则引擎、LLM调用
- **TypeScript/Node.js**：CLI命令行界面
- **LLM**：支持Claude/GPT-4

## 快速开始

### 安装

```bash
# 克隆项目
git clone <repository-url>
cd self-defense-emr

# 安装Python依赖
pip install -r requirements.txt

# 安装Node.js依赖
npm install

# 编译TypeScript
npm run build
```

### 配置

```bash
# 复制环境变量模板
cp .env.example .env

# 编辑.env填入API密钥
ANTHROPIC_API_KEY=your-key-here
OPENAI_API_KEY=your-key-here
```

### 使用

```bash
# 单病历分析
python scripts/run_analysis.py --input data/sample_records/sample_1.json

# CLI交互模式
npm run cli -- interactive

# 批量分析
npm run cli -- batch --input data/sample_records/
```

## 项目结构

```
self-defense-emr/
├── src/                    # TypeScript CLI源代码
├── data/                   # 病历数据和规则库
│   ├── sample_records/    # 示例病历
│   └── rules/            # 合规规则文件
├── rules/                  # Python规则引擎
├── parsers/                # 病历解析器
├── llm/                    # LLM客户端
├── generators/             # 自辩护和质疑生成器
├── dialogue/               # 对话管理器
├── reporters/              # 报告生成器
├── docs/                   # 详细文档
│   ├── installation.md    # 安装指南
│   ├── usage.md           # 详细使用说明
│   ├── cli_commands.md    # CLI命令参考
│   ├── api_reference.md   # Python API参考
│   └── examples.md        # 使用示例
└── tests/                  # 测试套件
```

## 合规规则

系统内置基于以下标准的合规规则：

- 《三级医院评审标准》
- 病历书写基本规范
- 医保合规要求

## 示例输出

系统输出的报告包含：

1. **自辩护报告**：病历以第一人称阐述合规理由
2. **质疑点清单**：检查官视角的潜在质疑项
3. **对话记录**：三轮对话的完整交互
4. **辩护强度评分**：多维度评估辩护质量

## 适用场景

- 飞行检查前自检
- 等级评审材料准备
- 科室自查与整改
- 病历质控培训

## 详细文档

详细文档位于 `docs/` 目录：

- [安装指南](docs/installation.md) - 完整的安装和环境配置说明
- [详细使用说明](docs/usage.md) - 各种使用方式和参数配置
- [CLI命令参考](docs/cli_commands.md) - 命令行工具完整命令列表
- [Python API参考](docs/api_reference.md) - Python API详细文档
- [使用示例](docs/examples.md) - 常见使用场景和代码示例

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
