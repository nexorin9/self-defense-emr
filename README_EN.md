# Medical Record Self-Defense Generation and Review System

## Project Overview

**Self-Defense Medical Record (Medical Record Self-Defense Review System)**

After inputting medical record text, the LLM automatically generates a first-person self-defense report for the record, while simultaneously generating a checklist of potential challenges from an inspector's perspective, supporting a three-round dialogue of challenge → defense → rebuttal. Helps doctors anticipate potential challenges before spot inspections/grade reviews, changing from "passively being inspected" to "proactively proving compliance."

## Core Features

- **Self-Defense Generation**: Medical records generate a first-person "why I am compliant" defense narrative
- **Challenge Point Extraction**: Generate potential challenge checklists from an inspector's perspective based on compliance rules
- **Three-Round Dialogue**: Support multi-round in-depth dialogue of challenge → defense → rebuttal
- **Multi-Format Reports**: Output complete analysis reports in Markdown and HTML formats

## Tech Stack

- **Python**: Data processing, compliance rule engine, LLM calls
- **TypeScript/Node.js**: CLI command-line interface
- **LLM**: Supports Claude/GPT-4

## Quick Start

### Installation

```bash
# Clone the project
git clone <repository-url>
cd self-defense-emr

# Install Python dependencies
pip install -r requirements.txt

# Install Node.js dependencies
npm install

# Compile TypeScript
npm run build
```

### Configuration

```bash
# Copy environment variable template
cp .env.example .env

# Edit .env to fill in API keys
ANTHROPIC_API_KEY=your-key-here
OPENAI_API_KEY=your-key-here
```

### Usage

```bash
# Single medical record analysis
python scripts/run_analysis.py --input data/sample_records/sample_1.json

# CLI interactive mode
npm run cli -- interactive

# Batch analysis
npm run cli -- batch --input data/sample_records/
```

## Project Structure

```
self-defense-emr/
├── src/                    # TypeScript CLI source code
├── data/                   # Medical record data and rule library
│   ├── sample_records/    # Sample medical records
│   └── rules/            # Compliance rule files
├── rules/                  # Python rule engine
├── parsers/                # Medical record parsers
├── llm/                    # LLM clients
├── generators/             # Self-defense and challenge generators
├── dialogue/               # Dialogue manager
├── reporters/              # Report generators
├── docs/                   # Detailed documentation
│   ├── installation.md    # Installation guide
│   ├── usage.md           # Detailed usage instructions
│   ├── cli_commands.md    # CLI command reference
│   ├── api_reference.md   # Python API reference
│   └── examples.md        # Usage examples
└── tests/                  # Test suite
```

## Compliance Rules

The system includes compliance rules based on the following standards:

- Three-Level Hospital Review Standards
- Basic Medical Record Writing Standards
- Medical Insurance Compliance Requirements

## Sample Output

The system outputs reports containing:

1. **Self-Defense Report**: Medical record explains compliance reasons in first person
2. **Challenge Points List**: Potential challenge items from an inspector's perspective
3. **Dialogue Records**: Complete interactions from three rounds of dialogue
4. **Defense Strength Score**: Multi-dimensional evaluation of defense quality

## Applicable Scenarios

- Pre-inspection self-check before spot inspections
- Grade review material preparation
- Department self-inspection and rectification
- Medical record quality control training

## Detailed Documentation

Detailed documentation is located in the `docs/` directory:

- [Installation Guide](docs/installation.md) - Complete installation and environment configuration instructions
- [Detailed Usage Instructions](docs/usage.md) - Various usage methods and parameter configurations
- [CLI Command Reference](docs/cli_commands.md) - Complete command list for command-line tools
- [Python API Reference](docs/api_reference.md) - Detailed Python API documentation
- [Usage Examples](docs/examples.md) - Common usage scenarios and code examples

---

## Support the Author

If you find this project helpful, feel free to buy me a coffee! ☕

![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Chain | Address |
|-------|---------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
