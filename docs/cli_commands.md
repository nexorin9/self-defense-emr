# CLI 命令参考

## 概述

本系统提供 TypeScript/Node.js CLI 和 Python 后端两种接口。

## Node.js CLI

### 基本用法

```bash
npm run cli -- <command> [options]
```

或直接使用编译后的版本：

```bash
node dist/cli/index.js <command> [options]
```

### 命令列表

#### 1. analyze - 单病历分析

分析单个病历文件。

```bash
npm run cli -- analyze [options]
```

**选项：**

| 选项 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| -i, --input | string | - | 输入病历文件路径（JSON 格式） |
| -o, --output | string | report.md | 输出报告文件路径 |
| -f, --format | string | md | 输出格式：md/html/json |
| -r, --rounds | number | 3 | 对话轮数 |
| -t, --temperature | number | 0.7 | LLM 温度参数 |
| --no-dialogue | boolean | false | 跳过对话生成 |

**示例：**

```bash
# 基本用法
npm run cli -- analyze -i data/sample_records/sample_1.json

# 指定输出格式和路径
npm run cli -- analyze -i data/sample_records/sample_1.json -f html -o output/report.html

# 跳过对话生成（更快）
npm run cli -- analyze -i data/sample_records/sample_1.json --no-dialogue
```

#### 2. batch - 批量分析

批量分析多个病历文件。

```bash
npm run cli -- batch [options]
```

**选项：**

| 选项 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| -i, --input | string | - | 输入目录路径 |
| -o, --output-dir | string | output | 输出目录路径 |
| -f, --format | string | md | 输出格式 |
| -r, --rounds | number | 3 | 对话轮数 |
| -c, --concurrent | number | 3 | 并发处理数 |

**示例：**

```bash
# 基本用法
npm run cli -- batch -i data/sample_records/

# 指定输出目录和并发数
npm run cli -- batch -i data/sample_records/ -o reports/ -c 5
```

#### 3. interactive - 交互模式

启动交互式分析会话。

```bash
npm run cli -- interactive [options]
```

**选项：**

| 选项 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| -r, --rounds | number | 3 | 对话轮数 |
| -t, --temperature | number | 0.7 | LLM 温度参数 |
| --depth | string | medium | 质疑深度：low/medium/high |

**示例：**

```bash
# 基本用法
npm run cli -- interactive

# 高质疑深度
npm run cli -- interactive --depth high
```

**交互模式操作：**

```
欢迎使用病历自辩护审查系统 - 交互模式

1. 输入病历（粘贴 JSON 或输入文件路径）
2. 查看分析结果
3. 调整质疑深度
4. 导出报告
5. 退出

请选择操作：
```

#### 4. report - 报告生成

从已有分析结果生成报告。

```bash
npm run cli -- report [options]
```

**选项：**

| 选项 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| -i, --input | string | - | 输入结果文件（JSON） |
| -o, --output | string | - | 输出报告文件 |
| -f, --format | string | md | 输出格式 |

**示例：**

```bash
npm run cli -- report -i output/result.json -f html -o report.html
```

#### 5. health - 健康检查

检查系统状态。

```bash
npm run cli -- health
```

**示例输出：**

```
✓ Python 后端运行正常
✓ 已加载 15 条合规规则
✓ LLM 客户端已就绪
```

## Python CLI

### 直接调用分析脚本

```bash
python scripts/run_analysis.py [--input PATH] [--format FORMAT] [--output PATH]
```

**选项：**

| 选项 | 说明 |
|------|------|
| --input PATH | 输入病历文件路径 |
| --format FORMAT | 输出格式：md/html/json |
| --output PATH | 输出文件路径 |
| --rounds N | 对话轮数 |
| --temperature T | LLM 温度参数 |

**示例：**

```bash
# 基本用法
python scripts/run_analysis.py --input data/sample_records/sample_1.json

# 指定输出格式
python scripts/run_analysis.py --input data/sample_records/sample_1.json --format html --output report.html
```

### JSON-RPC 通信

Python 后端通过 stdin/stdout 与 Node.js CLI 通信：

**请求格式：**

```json
{
  "version": "1.0",
  "request_id": "unique-id",
  "timestamp": 1234567890,
  "action": "analyze",
  "record": {...},
  "format": "md",
  "rounds": 3,
  "temperature": 0.7
}
```

**响应格式：**

```json
{
  "version": "1.0",
  "request_id": "unique-id",
  "success": true,
  "action": "analyze",
  "selfDefense": "...",
  "challenges": "...",
  "dialogue": "...",
  "scores": {...}
}
```

## 退出码

| 退出码 | 说明 |
|--------|------|
| 0 | 成功 |
| 1 | 失败（错误信息见 stderr） |
| 2 | 参数错误 |
| 3 | API 密钥未配置 |
| 4 | 文件不存在 |

## 环境变量

| 变量 | 说明 |
|------|------|
| LLM_PROVIDER | LLM 提供商：anthropic/openai |
| ANTHROPIC_API_KEY | Anthropic API 密钥 |
| OPENAI_API_KEY | OpenAI API 密钥 |
| HTTP_PROXY | HTTP 代理（可选） |
| HTTPS_PROXY | HTTPS 代理（可选） |