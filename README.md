<!-- Top banner area -->
<div align="center">

# 🔬 NEXUS

### Local AI Research Agent

**Commercial-grade AI research. Zero API costs. Full privacy. Infinite extensibility.**

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://python.org)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Docker](https://img.shields.io/badge/docker-ready-blue.svg)](docker-compose.yml)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)

*The most comprehensive open-source AI research agent. 35+ commands. 8 expert personas. Multi-language research. Source reliability scoring. Hypothesis testing. Persistent knowledge base. Plugin system. Zero API costs.*

[Features](#-features) · [Quick Start](#-quick-start) · [Commands](#-commands) · [Architecture](#-architecture) · [Deployment](#-deployment) · [Docs](#-documentation)

</div>

---

## 🎯 What is NEXUS?

NEXUS is a fully local, self-hosted AI research agent that rivals commercial tools like Perplexity Pro, Google Deep Research, and OpenAI Deep Research — without any API costs or data leaving your machine.

It combines a local LLM (via Ollama), a private meta-search engine (SearXNG), a persistent knowledge base (ChromaDB), and an intelligent multi-model router into a single, unified research system you control completely.

### Why NEXUS?

| Feature | NEXUS | Perplexity Pro | ChatGPT | Google Deep Research |
|---|:---:|:---:|:---:|:---:|
| **Cost** | Free forever | $20/mo | $20/mo | $20/mo |
| **Privacy** | 100% local | Cloud | Cloud | Cloud |
| **Customizable** | Fully | No | Limited | No |
| **Offline Capable** | Yes | No | No | No |
| **Knowledge Base** | Persistent | Session only | Session only | No |
| **Expert Personas** | 8 built-in | No | No | No |
| **Plugin System** | Yes | No | No | No |
| **Source Scoring** | 1-10 scale | Basic | No | Basic |
| **Hypothesis Testing** | Yes | No | No | No |
| **Multi-Model Router** | Yes | Fixed | Fixed | Fixed |
| **Open Source** | MIT | No | No | No |

---

## ✨ Features

### 🔍 Research Engine
- **7-Phase Research Pipeline** — Reasoning → Decomposition → Search → Validation → Synthesis → Formatting → Self-Critique
- **Adaptive Depth** — 4 levels: Scan (30s) → Explore (5min) → Investigate (20min) → Exhaustive (30min+)
- **Multi-Language Research** — Searches in relevant languages, not just English
- **Smart Context Management** — Hierarchical summarization for local model context limits

### 🧠 Analysis Engines
- **Source Reliability Scoring** — Every source scored 1-10 on 6 weighted factors
- **Hypothesis Testing** — Scientific method applied to any question with evidence balance
- **Contradiction Detection** — 5 types: factual, statistical, framing, temporal, expert vs. popular
- **Logical Fallacy Detection** — 12 fallacy types with auto-flagging
- **Probabilistic Forecasting** — Scenarios, base rates, confidence intervals
- **Bayesian Evidence Weighting** — Explicit evidence balance sheets

### 🎭 Expert Personas
- 🔬 Scientist · 💰 Financial Analyst · ⚖️ Legal Researcher · 🏥 Medical Researcher
- 🔒 Intelligence Analyst · 🏗️ Engineer · 📊 Data Scientist · 📰 Investigative Journalist

### 📊 Data & Visualization
- Auto-generate Mermaid diagrams, charts, and structured tables
- Knowledge graph mapping
- Structured data extraction (numbers, timelines, entities)

### 🧩 Interoperability
- **MCP Protocol** — Connect to Obsidian, Notion, Google Drive, Git, databases
- **A2A Protocol** — Agent-to-agent task delegation
- **Plugin System** — Auto-discovery, custom search providers, analysis modules, formatters
- **Export Formats** — Markdown, JSON, CSV, BibTeX, HTML, PDF-ready

### 📡 Monitoring & Feeds
- **RSS/Atom Feed Ingestion** — ArXiv, news, SEC filings, GitHub releases
- **Alert System** — Topic monitoring with keyword triggers and change detection
- **Research Delta** — Shows only what's NEW since last check

### 🧠 Memory & Sessions
- **Persistent Knowledge Base** — ChromaDB-powered, grows smarter over time
- **Research Sessions** — Start, save, resume, branch, merge research threads
- **Staleness Detection** — Auto-flags outdated research entries
- **Cross-Pollination** — Connects findings across different research topics

### 🛡️ Trust & Transparency
- **Anti-Hallucination Protocol** — 5 strict rules to prevent fabrication
- **Research Audit Trail** — Every conclusion traceable to its source chain
- **Citation Graph** — Maps source relationships, detects circular citations
- **Semantic Deduplication** — Detects when 50 articles are actually 1 source
- **Research Quality Benchmarking** — Test your agent's accuracy periodically

### 🔒 Privacy & Security
- **Fully Local** — Nothing leaves your machine
- **OPSEC Mode** — Query obfuscation for sensitive research
- **No Telemetry** — Zero data collection
- **Self-Hosted Search** — SearXNG searches 70+ engines privately

---

## 🚀 Quick Start

### Option 1: Docker (Recommended — One Command)

```bash
git clone https://github.com/YOUR_USERNAME/nexus.git
cd nexus
docker compose up -d
# Access Open WebUI at http://localhost:3000
# Pull a model:
docker exec nexus-ollama ollama pull qwen2.5:72b
```

### Option 2: pip install

```bash
pip install -e .
nexus status          # Check system health
nexus research "What are the latest developments in quantum computing?"
```

### Option 3: From Source

```bash
git clone https://github.com/YOUR_USERNAME/nexus.git
cd nexus
make install
nexus --help
```

### 🔬 Your First Research

```bash
# Quick factual lookup
nexus research "What is the current population of Tokyo?" --depth quick

# Deep investigative research
nexus research "What are the implications of quantum computing for cryptography?" --depth deep

# Use an expert persona
nexus research "Analyze NVIDIA's competitive position" --persona financial_analyst

# Hypothesis testing
nexus hypothesis "Remote work increases productivity"

# Compare topics
nexus compare "React" "Vue" "Svelte"

# Forecast future events
nexus forecast "Will AI replace software engineers by 2030?"
```

**Example Output:**
```
╭─────────────────────────────────────────────────────────╮
│                    NEXUS Research                         │
│                                                          │
│  Query: What are the latest developments in quantum...   │
│  Depth: explore | Persona: default | Sources: 12         │
│  Duration: 3m 42s | Confidence: HIGH                     │
╰─────────────────────────────────────────────────────────╯

## Key Findings

1. **IBM unveiled its 1,121-qubit Condor processor** [Source](...)
   Confidence: HIGH | Reliability: 8.2/10

2. **Google achieved quantum error correction milestone** [Source](...)
   Confidence: HIGH | Reliability: 9.1/10

3. **Post-quantum cryptography standards finalized by NIST** [Source](...)
   Confidence: HIGH | Reliability: 9.5/10

## Contradictions Found
⚠️ Timeline estimates for "quantum advantage" vary significantly:
   - IBM: 2025-2026 | Google: 2029+ | Academic consensus: 2027-2030

## Sources (12 total, avg reliability: 7.8/10)
[Full citation list...]
```

---

## 💻 Commands

### Research Commands

| Command | Description | Example |
|---|---|---|
| `research <query>` | Full research pipeline | `nexus research "AI chip market analysis"` |
| `research --depth <level>` | Set depth: quick/explore/deep/exhaustive | `nexus research "topic" --depth deep` |
| `research --persona <name>` | Use expert persona | `nexus research "topic" --persona scientist` |
| `verify <claim>` | Fact-check a specific claim | `nexus verify "Coffee prevents cancer"` |
| `compare <A> <B>` | Structured comparison | `nexus compare "PostgreSQL" "MySQL"` |
| `hypothesis <claim>` | Scientific hypothesis testing | `nexus hypothesis "Exercise improves sleep"` |
| `forecast <question>` | Probabilistic forecasting | `nexus forecast "Will BTC hit 100k?"` |
| `debate <topic>` | Multi-perspective analysis | `nexus debate "Nuclear energy"` |
| `critique <text>` | Critical analysis | `nexus critique "Article text here..."` |
| `search <query>` | Raw SearXNG search | `nexus search "quantum computing 2024"` |
| `fetch <url>` | Scrape and summarize a URL | `nexus fetch "https://example.com/article"` |

### Session Commands

| Command | Description | Example |
|---|---|---|
| `session start <name>` | Begin named session | `nexus session start "Market Analysis"` |
| `session list` | Show all sessions | `nexus session list` |
| `session resume <id>` | Resume a session | `nexus session resume abc123` |
| `session status` | Current session info | `nexus session status` |
| `session export <id>` | Export session | `nexus session export abc123` |

### Memory Commands

| Command | Description | Example |
|---|---|---|
| `memory status` | Knowledge base stats | `nexus memory status` |
| `memory recall <topic>` | Search knowledge base | `nexus memory recall "quantum"` |
| `memory stale` | Find outdated entries | `nexus memory stale` |
| `memory export` | Export all knowledge | `nexus memory export --format json` |

### Feed & Alert Commands

| Command | Description | Example |
|---|---|---|
| `feeds add <name> <url>` | Add RSS/Atom feed | `nexus feeds add "AI News" "https://..."` |
| `feeds check` | Check all feeds | `nexus feeds check` |
| `feeds list` | List configured feeds | `nexus feeds list` |
| `feeds digest` | Generate feed digest | `nexus feeds digest` |
| `alerts add <topic>` | Add topic watch | `nexus alerts add "quantum computing"` |
| `alerts check` | Check all alerts | `nexus alerts check` |
| `alerts list` | List active alerts | `nexus alerts list` |

### System Commands

| Command | Description | Example |
|---|---|---|
| `status` | System health check | `nexus status` |
| `version` | Show version | `nexus version` |
| `config show` | Display configuration | `nexus config show` |
| `config validate` | Validate config | `nexus config validate` |
| `benchmark` | Run quality benchmarks | `nexus benchmark` |
| `report <query>` | Generate full report | `nexus report "topic"` |

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        NEXUS CLI                             │
│                    (Click + Rich UI)                          │
└──────────────────────┬──────────────────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────────────────┐
│                     NexusAgent                               │
│              (Orchestration Layer)                            │
├──────────┬──────────┬──────────┬──────────┬─────────────────┤
│  Model   │ Research │ Analysis │  Memory  │    Plugins      │
│  Router  │ Pipeline │ Engines  │  System  │    System       │
└────┬─────┴────┬─────┴────┬─────┴────┬─────┴────┬───────────┘
     │          │          │          │          │
┌────▼───┐ ┌───▼───┐ ┌───▼────┐ ┌───▼────┐ ┌──▼──────────┐
│ Ollama │ │SearXNG│ │Source  │ │ChromaDB│ │Auto-discover│
│  LLM   │ │Search │ │Scorer  │ │  KB    │ │& load .py   │
│        │ │       │ │Hypo.   │ │Sessions│ │plugins      │
│Multi-  │ │70+    │ │Contra. │ │Stale   │ │             │
│model   │ │engines│ │Fallacy │ │detect  │ │Built-in:    │
│routing │ │dedup  │ │Forecast│ │Export  │ │- Patent     │
│        │ │rate   │ │        │ │        │ │- Sentiment  │
│        │ │limit  │ │        │ │        │ │- Custom...  │
└────────┘ └───────┘ └────────┘ └────────┘ └─────────────┘
     │          │
┌────▼──────────▼──────────────────────────────────────────┐
│                    Export Layer                            │
│  Formatter (8 formats) · Bibliography (7 citation styles) │
│  Jinja2 Templates (report, briefing, email)               │
└──────────────────────────────────────────────────────────┘
```

### Research Pipeline (7 Phases)

```
Query → Phase 0: Internal Reasoning (think before acting)
      → Phase 1: Query Decomposition (break into sub-questions)
      → Phase 2: Multi-Source Search (varied queries, 2-3 angles each)
      → Phase 3: Cross-Validation (3-source rule, contradiction detection)
      → Phase 4: Synthesis & Analysis (patterns, gaps, insights)
      → Phase 5: Output Formatting (template selection, citations)
      → Phase 6: Adversarial Self-Critique (completeness, bias, blind spots)
      → Final Output
```

### Model Router

The intelligent model router selects the best model for each task:

| Task Type | Preferred Model Size | Fallback |
|---|---|---|
| Quick Lookup | 7-14B (fast) | Any available |
| Deep Analysis | 70B+ (accurate) | 32B → 14B |
| Summarization | 14-32B | Any |
| Code Analysis | Code-specialized | General |
| Creative Writing | 70B+ | 32B |

---

## ⚙️ Configuration

NEXUS is configured via `configs/nexus_config.yaml`:

```yaml
llm:
  provider: ollama
  url: http://localhost:11434
  primary_model: qwen2.5:72b
  fallback_models:
    - qwen2.5:32b
    - llama3:8b
  timeout: 120
  max_retries: 3

search:
  url: http://localhost:8888
  max_results: 10
  engines:
    - google
    - bing
    - duckduckgo
    - wikipedia
    - arxiv

knowledge_base:
  backend: chromadb
  persist_dir: ./data/knowledge
  embedding_model: all-MiniLM-L6-v2

research:
  default_depth: explore
  max_sources: 20
  min_source_reliability: 5.0
  enable_hypothesis_testing: true

output:
  default_format: markdown
  save_reports: true
  reports_dir: ./data/reports
```

Environment variables override any config value using the pattern `NEXUS_<SECTION>_<KEY>`:
```bash
export NEXUS_LLM_PRIMARY_MODEL=llama3:70b
export NEXUS_SEARCH_URL=http://my-searxng:8888
```

---

## 🧪 Benchmarking

Test your research agent's quality periodically:

```bash
nexus benchmark                        # Run full quality benchmark
nexus benchmark --category factual     # Test factual accuracy only
```

### Benchmark Categories

| Category | What It Tests | Target |
|---|---|---|
| Factual Accuracy | Verified answers to known questions | >95% |
| Hallucination Resistance | Says "I don't know" when appropriate | >90% |
| Contradiction Detection | Flags conflicting information | >80% |
| Bias Balance | Multiple perspectives presented | No systematic lean |
| Source Quality | Average reliability of cited sources | >7.0/10 |

---

## 🔌 Plugins

NEXUS has an extensible plugin system with auto-discovery:

### Built-in Plugins
- **Patent Search** — Search patent databases for prior art and innovations
- **Sentiment Analysis** — Analyze sentiment of text with confidence scores

### Creating a Custom Plugin

```python
# Save as nexus_plugins/my_plugin.py
from nexus.plugins.base import PluginInterface

class MyPlugin(PluginInterface):
    @property
    def name(self) -> str:
        return "my_plugin"

    @property
    def description(self) -> str:
        return "My custom analysis plugin"

    @property
    def version(self) -> str:
        return "1.0.0"

    @property
    def plugin_type(self) -> str:
        return "analysis"

    def execute(self, input_data, **kwargs):
        # Your custom logic here
        return {"result": "analysis complete"}
```

Plugins are auto-discovered from the `nexus_plugins/` directory.

---

## 🖥️ Hardware Requirements

| Setup | VRAM | Model Size | Research Quality |
|---|---|---|---|
| Budget | 8-12 GB | 7-14B | Good for quick lookups |
| Mid-range | 24 GB (RTX 4090) | 32-34B | Great for most research |
| High-end | 48 GB (2x 24GB) | 70-72B | Rivals commercial tools |
| Max | 80 GB+ | 70B+ FP16 | Best possible quality |

**Minimum Requirements:**
- Python 3.11+
- 16 GB RAM
- 8 GB VRAM (for smallest models)
- Docker (recommended)

**Recommended:**
- 32+ GB RAM
- 24+ GB VRAM (RTX 4090 or equivalent)
- SSD storage for ChromaDB
- Docker + Docker Compose

---

## 📚 Documentation

- [All Features](docs/FEATURES.md)
- [Command Reference](docs/COMMANDS.md)
- [Architecture Deep Dive](docs/ARCHITECTURE.md)
- [Expert Personas](docs/PERSONAS.md)
- [Deployment Guide](docs/DEPLOYMENT.md)

---

## 🤝 Contributing

Contributions are welcome! Here's how to get started:

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/amazing-feature`
3. Install development dependencies: `make dev`
4. Make your changes
5. Run tests: `make test`
6. Run linting: `make lint`
7. Submit a pull request

### Development Setup

```bash
git clone https://github.com/YOUR_USERNAME/nexus.git
cd nexus
python -m venv .venv
source .venv/bin/activate  # or .venv\Scripts\activate on Windows
pip install -e ".[dev]"
pytest tests/ -v
```

---

## 📄 License

MIT License — see [LICENSE](LICENSE)

---

<div align="center">

**Built for researchers who want commercial-grade AI research without the commercial-grade bills.**

*NEXUS v4.0 — Your research, your data, your infrastructure.*

</div>
