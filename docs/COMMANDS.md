# NEXUS Command Reference

> Complete reference for all 35+ NEXUS CLI commands. NEXUS v4.0

---

## Research Commands

### `nexus research <query>`
Run the full 7-phase research pipeline on any topic or question.

**Options:**
- `--depth, -d` — `quick` | `explore` | `investigate` | `exhaustive` (default: auto)
- `--persona, -p` — Expert persona: `scientist`, `financial_analyst`, `legal_researcher`, `medical_researcher`, `intelligence_analyst`, `engineer`, `data_scientist`, `journalist`
- `--output, -o` — `text` | `json` | `markdown` (default: text)

**Depth levels:** `quick` (~30s, 3-5 sources), `explore` (~5min, 8-12 sources), `investigate` (~20min, 15-20 sources), `exhaustive` (30min+, 20+ sources).

```bash
nexus research "What is the current population of Tokyo?" --depth quick
nexus research "NVIDIA competitive position in AI chips" --depth investigate --persona financial_analyst
nexus research "Implications of quantum computing for cryptography" --depth exhaustive --output json
```

### `nexus verify <claim>`
Fact-check a claim against 5+ independent sources. Returns a verdict: **CONFIRMED** / **LIKELY TRUE** / **UNCERTAIN** / **LIKELY FALSE** / **DEBUNKED**.
```bash
nexus verify "Coffee consumption reduces the risk of type 2 diabetes"
nexus verify "The Great Wall of China is visible from space"
nexus verify "Global temperatures have risen 1.5C since pre-industrial times"
```

### `nexus compare <item_a> <item_b>`
Structured multi-dimensional comparison. Covers differences, similarities, trade-offs, and contextual recommendations.
```bash
nexus compare "PostgreSQL" "MySQL"
nexus compare "React" "Vue"
nexus compare "Kubernetes" "Docker Swarm"
```

### `nexus hypothesis <claim>`
Scientific hypothesis testing. Searches for confirming AND disconfirming evidence. Verdict spectrum: **STRONGLY SUPPORTED** through **INCONCLUSIVE** to **REFUTED**. Outputs evidence balance sheet, confidence level, and reasoning chain.
```bash
nexus hypothesis "Remote work increases overall employee productivity"
nexus hypothesis "Exercise before sleep improves sleep quality"
nexus hypothesis "Higher minimum wages lead to increased unemployment"
```

### `nexus forecast <question>`
Probabilistic forecasting with scenario planning (Bull / Base / Bear / Black Swan). Each scenario includes probability, description, and key triggering condition. Provides base rates and confidence intervals.
```bash
nexus forecast "Will Bitcoin exceed 100,000 USD by end of 2026?"
nexus forecast "Will AI replace most software engineering jobs by 2030?"
nexus forecast "Probability of a US recession in the next 12 months?"
```

### `nexus debate <topic>`
Multi-perspective adversarial analysis. Generates the 3 strongest opposing viewpoints, steelmanning each position with supporting evidence.
```bash
nexus debate "Nuclear energy as a climate solution"
nexus debate "Universal basic income"
nexus debate "Regulation of large language models"
```

### `nexus critique <text>`
Critical analysis for logical fallacies (12 types), unsupported claims, missing context, and biases. Returns a structured table with type, severity, and explanation.

**Detected fallacies:** Ad Hominem, Straw Man, Appeal to Authority, False Dichotomy, Slippery Slope, Circular Reasoning, Red Herring, Tu Quoque, Hasty Generalization, Appeal to Emotion, Bandwagon, Equivocation.
```bash
nexus critique "Everyone knows organic food is healthier; scientists who disagree are paid by corporations."
nexus critique "Sales increased after the new CEO started, proving she caused the growth."
nexus critique "If we allow remote work, nobody will come to the office and the company will collapse."
```

### `nexus search <query>`
Raw SearXNG meta-search. Displays results in a formatted table without running the full research pipeline.
```bash
nexus search "quantum computing breakthroughs 2026"
nexus search "latest SEC filings NVIDIA"
nexus search "arxiv transformer architecture papers"
```

### `nexus fetch <url>`
Scrape and display content from a URL. Uses the configured method (Jina Reader API or BeautifulSoup). Respects robots.txt.
```bash
nexus fetch "https://arxiv.org/abs/2301.00001"
nexus fetch "https://www.reuters.com/technology/some-article"
nexus fetch "https://en.wikipedia.org/wiki/Quantum_computing"
```

### `nexus report <query>`
Generate a full-length research report using deep pipeline and Jinja2 templates.

**Options:**
- `--output, -o` — File path to save the report (default: stdout)
- `--format, -f` — `md` | `pdf` | `json` (default: md)

```bash
nexus report "State of AI chip manufacturing in 2026"
nexus report "Climate change impact on agriculture" --output ./reports/climate.md
nexus report "Competitive landscape of cloud providers" --format json --output ./reports/cloud.json
```

---

## Session Commands

### `nexus session start <name>`
Begin a new named research session. All subsequent queries and findings are tracked under this session.
```bash
nexus session start "Q1 Market Analysis"
nexus session start "Thesis Literature Review"
```

### `nexus session list`
Display all saved sessions with ID, name, status, query count, and creation timestamp.
```bash
nexus session list
```

### `nexus session resume <id>`
Resume a previously saved session by ID. Restores all prior queries, findings, and context.
```bash
nexus session resume a1b2c3
nexus session resume d4e5f6
```

### `nexus session status`
Show details of the currently active session: name, query count, findings collected, elapsed time.
```bash
nexus session status
```

### `nexus session export`
Export the current session data.

**Options:**
- `--format, -f` — `markdown` | `json` (default: markdown)

```bash
nexus session export
nexus session export --format json
```

---

## Memory Commands

Manage the persistent ChromaDB knowledge base that stores findings from past research.

### `nexus memory status`
Display knowledge base statistics: total entries, unique topics, backend type, and topic preview.
```bash
nexus memory status
```

### `nexus memory recall <topic>`
Search past research by topic or keyword. Returns matching entries with findings, confidence, and date.
```bash
nexus memory recall "quantum computing"
nexus memory recall "NVIDIA financials"
nexus memory recall "climate policy"
```

### `nexus memory stale`
Identify entries older than 30 days that may contain outdated information.
```bash
nexus memory stale
```

### `nexus memory export`
Export the entire knowledge base to stdout for backup or migration.
```bash
nexus memory export
nexus memory export > knowledge_backup.json
```

---

## Feed Commands

Manage RSS/Atom feed subscriptions for continuous monitoring of news, arxiv papers, SEC filings, and more.

### `nexus feeds add <name> <url>`
Add a new RSS or Atom feed to the monitoring list.
```bash
nexus feeds add "ArXiv AI" "https://arxiv.org/rss/cs.AI"
nexus feeds add "Hacker News" "https://hnrss.org/frontpage"
nexus feeds add "SEC NVIDIA" "https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&company=nvidia&type=10-K&output=atom"
```

### `nexus feeds check`
Check all configured feeds for new items since the last check.
```bash
nexus feeds check
```

### `nexus feeds list`
Display all configured feeds with name, URL, and check frequency.
```bash
nexus feeds list
```

### `nexus feeds digest`
Generate a summarized Markdown digest of all new feed items.
```bash
nexus feeds digest
nexus feeds digest > daily_digest.md
```

---

## Alert Commands

Topic monitoring with keyword triggers and change detection.

### `nexus alerts add <topic>`
Add a topic to the monitoring watchlist. NEXUS periodically searches for new developments and notifies via configured channels (console, webhook, or email).
```bash
nexus alerts add "quantum computing breakthroughs"
nexus alerts add "OpenAI product launches"
nexus alerts add "Federal Reserve rate decisions"
```

### `nexus alerts check`
Manually trigger an immediate check of all active alerts.
```bash
nexus alerts check
```

### `nexus alerts list`
Display all active alerts with topic, keywords, and last-checked timestamp.
```bash
nexus alerts list
```

---

## System Commands

### `nexus status`
Full system health check. Tests connectivity to Ollama, SearXNG, and ChromaDB. Reports available models and knowledge base size.
```bash
nexus status
```

### `nexus version`
Display the current NEXUS version.
```bash
nexus version
# Output: NEXUS v4.0 — Local AI Research Agent
```

### `nexus config show`
Display the full active configuration: LLM settings, search config, model router, privacy settings, and all other parameters.
```bash
nexus config show
```

### `nexus config validate`
Validate the config file for syntax errors, missing fields, and invalid values.
```bash
nexus config validate
NEXUS_CONFIG_PATH=./broken.yaml nexus config validate
```

### `nexus benchmark`
Run the built-in research quality benchmark suite.

**Options:**
- `--category, -c` — `factual` | `hallucination` | `contradiction` | `bias` | `source_quality` (default: all)

```bash
nexus benchmark
nexus benchmark --category factual
nexus benchmark -c hallucination
```

### `nexus --help`
Display the top-level help message listing all commands and global options.
```bash
nexus --help
nexus -h
```

---

## Environment Variable Overrides

Any config value can be overridden with `NEXUS_<SECTION>_<KEY>` (uppercase):

| Variable | Overrides | Example |
|----------|-----------|---------|
| `NEXUS_LLM_BASE_URL` | `llm.base_url` | `http://remote-server:11434` |
| `NEXUS_LLM_PRIMARY_MODEL` | `llm.primary_model` | `qwen2.5:72b` |
| `NEXUS_SEARCH_URL` | `search.url` | `http://my-searxng:8080` |
| `NEXUS_RESEARCH_DEFAULT_DEPTH` | `research.default_depth` | `deep` |
| `NEXUS_PRIVACY_OPSEC_MODE` | `privacy.opsec_mode` | `true` |
| `NEXUS_CONFIG_PATH` | Config file path | `./configs/nexus_config.yaml` |

---

## Quick Reference Card

```
RESEARCH
  nexus research <query> [-d DEPTH] [-p PERSONA] [-o FORMAT]
  nexus verify <claim>
  nexus compare <A> <B>
  nexus hypothesis <claim>
  nexus forecast <question>
  nexus debate <topic>
  nexus critique <text>
  nexus search <query>
  nexus fetch <url>
  nexus report <query> [-o PATH] [-f FORMAT]

SESSIONS
  nexus session start <name>
  nexus session list
  nexus session resume <id>
  nexus session status
  nexus session export [-f FORMAT]

MEMORY
  nexus memory status
  nexus memory recall <topic>
  nexus memory stale
  nexus memory export

FEEDS
  nexus feeds add <name> <url>
  nexus feeds check
  nexus feeds list
  nexus feeds digest

ALERTS
  nexus alerts add <topic>
  nexus alerts check
  nexus alerts list

SYSTEM
  nexus status
  nexus version
  nexus config show
  nexus config validate
  nexus benchmark [-c CATEGORY]
  nexus --help
```
