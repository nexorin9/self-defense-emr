# 安装指南

## 系统要求

- **Python**: 3.10+
- **Node.js**: 18.0+
- **npm**: 9.0+ (随 Node.js 一起安装)

## 安装步骤

### 1. 克隆项目

```bash
git clone <repository-url>
cd self-defense-emr
```

### 2. 安装 Python 依赖

推荐使用虚拟环境：

```bash
# 创建虚拟环境（可选但推荐）
python -m venv venv

# 激活虚拟环境
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt
```

### 3. 安装 Node.js 依赖

```bash
npm install
```

### 4. 编译 TypeScript

```bash
npm run build
```

### 5. 配置环境变量

```bash
# 复制环境变量模板
cp .env.example .env

# 编辑 .env 文件，填入您的 API 密钥
```

编辑 `.env` 文件：

```env
# LLM Provider: anthropic 或 openai
LLM_PROVIDER=anthropic

# Anthropic API Key (用于 Claude 模型)
ANTHROPIC_API_KEY=your-anthropic-api-key-here

# OpenAI API Key (用于 GPT-4 模型)
OPENAI_API_KEY=your-openai-api-key-here
```

## 验证安装

### 检查 Python 后端

```bash
python scripts/run_analysis.py --help
```

### 检查 CLI

```bash
npm run cli -- --help
```

### 运行测试

```bash
# Python 测试
pytest

# 或指定测试目录
pytest tests/

# Node.js 测试
npm test
```

## Docker 部署（可选）

如需 Docker 部署，可创建 `Dockerfile`：

```dockerfile
FROM python:3.10-slim

WORKDIR /app

# 安装 Node.js
RUN apt-get update && apt-get install -y nodejs npm

# 复制依赖文件
COPY requirements.txt .
RUN pip install -r requirements.txt

# 复制项目文件
COPY . .

# 编译 TypeScript
RUN npm install && npm run build

CMD ["python", "scripts/run_analysis.py"]
```

## 常见问题

### 1. 依赖安装失败

如果 `pip install` 失败，尝试更新 pip：

```bash
pip install --upgrade pip
```

### 2. TypeScript 编译错误

确保 Node.js 版本 >= 18：

```bash
node --version
npm --version
```

### 3. API 密钥问题

确保 `.env` 文件中填入了有效的 API 密钥，且没有多余的空格或引号。

### 4. 权限问题（Linux/macOS）

如果遇到权限问题：

```bash
chmod +x scripts/run_analysis.py
```