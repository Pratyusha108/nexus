# NEXUS Architecture

## System Overview

NEXUS is a modular, local-first AI research agent designed for autonomous
intelligence gathering, analysis, and report generation. It runs entirely on
local infrastructure (Ollama for LLM inference, SearXNG for web search) and
requires zero external API keys or cloud accounts.

The system is organised into eight interconnected layers:

| Layer               | Responsibility                                         |
|---------------------|--------------------------------------------------------|
| **CLI Layer**       | User interaction via Click commands and Rich rendering |
| **Orchestration**   | `NexusAgent` wires and coordinates all components      |
| **Core Services**   | `OllamaLLM`, `SearXNGSearch`, `WebScraper`             |
| **Model Router**    | `ModelRouter` selects the optimal model per task type  |
| **Research Pipeline** | `Researcher` executes the 7-phase methodology        |
| **Analysis Engines** | Source scoring, hypothesis testing, contradiction and fallacy detection, forecasting |
| **Memory System**   | `KnowledgeBase` (ChromaDB) and `SessionManager` (JSON) |
| **Plugin System**   | `PluginLoader` with auto-discovery and built-in plugins |
| **Export Layer**    | `OutputFormatter`, `BibliographyGenerator`, Jinja2 templates |

Every component is loosely coupled through constructor injection and can be
swapped or tested independently.

---

## Component Diagram

```
 User
  |
  v
+-----------------------------------------------------------+
|                  CLI Layer  (Click + Rich)                 |
|  research | verify | compare | hypothesis | forecast      |
|  debate | critique | search | fetch | session | memory    |
|  feeds | alerts | report | status | config | benchmark    |
+-----------------------------+-----------------------------+
                              |
                              v
+-----------------------------------------------------------+
|                NexusAgent  (Orchestrator)                  |
|  Depth presets: quick / standard / deep                   |
|  Personas: analyst, journalist, academic, strategist      |
+-----+-----------+------------+------------+---------------+
      |           |            |            |
      v           v            v            v
+----------+ +-----------+ +----------+ +--------------+
| OllamaLLM| |SearXNG    | |WebScraper| | ModelRouter  |
| (httpx)  | |Search     | |(Jina/BS4)| | (task-type   |
|          | |(+dedup,   | |          | |  routing +   |
|          | | rate-lim) | |          | |  fallback)   |
+----------+ +-----------+ +----------+ +--------------+
      |           |            |
      v           v            v
+-----------------------------------------------------------+
|            Researcher  (7-Phase Pipeline)                  |
|  0: Internal Reasoning   3: Cross-Validation              |
|  1: Query Decomposition  4: Synthesis & Analysis          |
|  2: Multi-Source Search  5: Output Formatting              |
|                          6: Adversarial Self-Critique      |
+-----+---------+-----------+-----------+-------------------+
      |         |           |           |
      v         v           v           v
+----------+ +----------+ +-----------+ +----------+
|Source     | |Hypothesis| |Contradict.| |Fallacy   |
|Scorer    | |Tester    | |Detector   | |Detector  |
|(6-factor)| |          | |(5 types)  | |(12 pat.) |
+----------+ +----------+ +-----------+ +----------+
      |
      v
+-----------------------------------------------------------+
| Forecaster (scenario planning, base rates, intervals)     |
+-----------------------------------------------------------+
      |
      v
+-----------------------------------------------------------+
|                     Memory System                         |
|  KnowledgeBase (ChromaDB)     |  SessionManager (JSON)    |
|  - PersistentClient           |  - Start / resume         |
|  - In-memory fallback         |  - Branch / merge         |
|  - Cosine similarity search   |  - Export                 |
+-----------------------------------------------------------+
      |
      v
+-----------------------------------------------------------+
|                     Plugin System                         |
|  PluginLoader       PluginInterface (ABC)   Built-ins:    |
|  (auto-discover +   name, version, type,    patent_search |
|   dynamic import)   triggers, execute()     sentiment     |
+-----------------------------------------------------------+
      |
      v
+-----------------------------------------------------------+
|                     Export Layer                           |
|  OutputFormatter (8 formats)  BibliographyGenerator (7)   |
|  Jinja2 templates: briefing.md.j2, report.md.j2,         |
|                     email.md.j2                           |
+-----------------------------------------------------------+
```

---

## Data Flow

A typical research request passes through the system as follows:

1. **CLI parsing** -- The user invokes a command (e.g. `nexus research "query"`).
   Click parses arguments and options; Rich displays a status spinner.
2. **Agent initialisation** -- `NexusAgent.__init__` constructs `OllamaLLM`,
   `SearXNGSearch`, `WebScraper`, and `ModelRouter` from `NexusConfig`.
3. **Research pipeline** -- The `Researcher` executes its 7-phase pipeline.
   Each phase may call the LLM, the search engine, or both.
4. **LLM generation** -- `OllamaLLM.generate()` sends prompts to the local
   Ollama server over HTTP (httpx). The `ModelRouter` selects the best model
   for each sub-task and handles fallback if a model is unavailable.
5. **Web search** -- `SearXNGSearch.search()` queries the local SearXNG
   instance. Results are deduplicated by URL and rate-limited.
6. **Analysis** -- `SourceScorer` assigns reliability ratings,
   `ContradictionDetector` flags conflicting claims, `FallacyDetector` scans
   for logical errors, and `HypothesisTester` weighs evidence.
7. **Memory storage** -- Findings are persisted to `KnowledgeBase` (ChromaDB).
   Session state is saved by `SessionManager` as JSON files.
8. **Output rendering** -- `OutputFormatter` converts the result into the
   requested format. `BibliographyGenerator` produces citations. Rich renders
   the final output with panels, tables, and Markdown formatting.

---

## Model Router

The `ModelRouter` (`nexus/core/router.py`) provides intelligent task-to-model
mapping so that lightweight tasks use a fast model while demanding tasks use a
reasoning-optimised model.

### TaskType Enum (9 types)

| TaskType         | Default Tier | Use Case                    |
|------------------|--------------|-----------------------------|
| SEARCH_QUERY     | fast         | Formulating search queries  |
| DEEP_REASONING   | reasoning    | Complex analysis            |
| DATA_ANALYSIS    | reasoning    | Statistical / data work     |
| REPORT_WRITING   | primary      | General report synthesis    |
| CODE_EXECUTION   | primary      | Code generation / debugging |
| FACT_CHECK       | reasoning    | Claim verification          |
| TRANSLATION      | fast         | Language translation        |
| CLASSIFICATION   | fast         | Topic / sentiment labelling |
| SUMMARIZATION    | primary      | Content summarisation       |

### Routing Mechanics

1. **Classification** -- Regex keyword patterns (pre-compiled) score the prompt
   against each `TaskType`. The highest-scoring type wins; ties default to
   `REPORT_WRITING`.
2. **Model selection** -- The router maps the `TaskType` to a tier
   (`fast` / `primary` / `reasoning`), then resolves the tier to an actual
   model name from `LLMConfig`.
3. **Fallback chain** -- If the preferred model is unavailable on the Ollama
   server, the router walks a fallback chain: preferred tier, then the
   configured fallback tier, then all remaining tiers.
4. **Performance tracking** -- Every routed request is logged in an in-memory
   history. `get_routing_stats()` returns total requests, average latency,
   model usage counts, and task distribution.

---

## Research Pipeline (7 Phases)

The `Researcher` class (`nexus/core/researcher.py`) implements a structured
seven-phase pipeline. Depth levels 1--4 control how many phases are fully
activated and how many sources are consulted.

### Phase 0 -- Internal Reasoning
The LLM thinks step-by-step about the query before any external action.
It considers surface vs. deeper intent, assumptions, domain-expert priorities,
potential pitfalls, and optimal strategy.

### Phase 1 -- Query Decomposition
The original query is broken into multiple sub-questions (up to `depth + 1`,
maximum 5). A search strategy is generated alongside the decomposition.

### Phase 2 -- Multi-Source Search
Each sub-question is searched independently via SearXNG. Results are
deduplicated by normalised URL. The number of results per sub-question scales
with depth (`max(3, depth * 2)`).

### Phase 3 -- Cross-Validation
Collected sources are filtered and scored. The target is at least 3 independent
sources corroborating each major claim (the "3-source rule"). Contradiction
detection flags conflicting information.

### Phase 4 -- Synthesis & Analysis
The LLM synthesises validated sources into a coherent response with inline
citations, contradiction notes, and confidence assessment. The prompt
distinguishes between facts, analysis, and speculation.

### Phase 5 -- Output Formatting
The synthesised text is formatted according to the detected query type:
`factual`, `comparative`, `trend`, `investigative`, `academic`, or `analytical`.

### Phase 6 -- Adversarial Self-Critique
Activated only at depth >= 3. The LLM evaluates its own output across five
dimensions: completeness, steel-man of opposing views, source diversity, blind
spots, and practical utility ("so what?").

---

## Knowledge Base Design

The `KnowledgeBase` class (`nexus/memory/knowledge_base.py`) provides persistent
research memory.

- **Storage backend** -- ChromaDB `PersistentClient` with cosine similarity
  metric. Falls back to an in-memory dictionary if ChromaDB is unavailable.
- **Data model** -- `KnowledgeEntry`: `id`, `topic`, `findings`, `sources`,
  `confidence` (HIGH/MEDIUM/LOW), `tags`, `related_topics`, `open_questions`,
  `date_researched`.
- **Recall** -- `recall(query)` performs vector similarity search (ChromaDB)
  or substring match (in-memory fallback), returning the top-N entries.
- **Staleness detection** -- `find_stale(days_threshold=30)` identifies entries
  older than the threshold so they can be refreshed.
- **Knowledge mapping** -- `get_knowledge_map()` returns topic overviews with
  research counts, latest dates, related topics, and tags.
- **Export** -- `export_all()` serialises the knowledge base to JSON or Markdown.

---

## Configuration System

All settings are defined in `nexus/config.py` using a Pydantic `BaseModel`
hierarchy.

### Model Hierarchy

```
NexusConfig
  +-- LLMConfig          (provider, base_url, models, temperature, context, timeout)
  +-- SearchConfig        (url, default_engines, max_results, rate_limit)
  +-- ScrapingConfig      (method, jina_url, max_length, respect_robots_txt)
  +-- KnowledgeBaseConfig (persist_dir, collection_name)
  +-- ResearchConfig      (default_depth, max_sources, max_pages_per_source)
  +-- AlertConfig         (check_interval, notification_methods)
  +-- RouterConfig        (model_map, fallback_model)
  +-- OutputConfig        (default_format, save_dir)
  +-- PrivacyConfig       (opsec_mode, no_telemetry)
```

### Resolution Order

1. Explicit path passed to `get_config(config_path=...)`.
2. `NEXUS_CONFIG_PATH` environment variable.
3. Well-known filenames in the working directory: `nexus_config.yaml`,
   `nexus_config.yml`, `config.yaml`, `config.yml`.
4. Pure defaults (no file required).

### Environment Variable Overrides

Any setting can be overridden via `NEXUS_<SECTION>_<KEY>` (uppercase).
For example, `NEXUS_LLM_BASE_URL` overrides `llm.base_url`. Boolean, integer,
and float coercion is handled automatically.

---

## Plugin Architecture

Plugins extend NEXUS without modifying core code. The system lives in
`nexus/plugins/`.

- **`PluginInterface`** (`base.py`) -- Abstract base class requiring: `name`,
  `description`, `version`, `plugin_type` (search/analysis/formatter/connector),
  `triggers` (CLI activation patterns), `initialize()`, and `execute()`.
- **Auto-discovery** -- `PluginLoader` scans configured directories for `.py`
  files, dynamically imports them with `importlib.util`, finds all
  `PluginInterface` subclasses, instantiates them, and calls `initialize()`.
- **Built-in plugins** -- Loaded from `nexus/plugins/builtin/`:
  `PatentSearchPlugin` and `SentimentPlugin`.
- **Template generation** -- `PluginLoader.create_template(name, plugin_type)`
  produces a ready-to-use plugin scaffold file.

---

## Directory Structure

```
nexus/
+-- configs/
|   +-- nexus_config.yaml          # Default configuration file
|   +-- searxng/                   # SearXNG Docker config
+-- docs/
|   +-- images/                    # Documentation assets
|   +-- ARCHITECTURE.md            # This file
+-- nexus/                         # Main Python package
|   +-- __init__.py
|   +-- __main__.py                # python -m nexus entry point
|   +-- cli.py                     # Click CLI with Rich formatting
|   +-- config.py                  # Pydantic configuration system
|   +-- core/
|   |   +-- agent.py               # NexusAgent orchestrator
|   |   +-- llm.py                 # OllamaLLM client (httpx)
|   |   +-- researcher.py          # 7-phase research pipeline
|   |   +-- router.py              # Intelligent model router
|   |   +-- scraper.py             # WebScraper (Jina / BS4)
|   |   +-- search.py              # SearXNGSearch client
|   +-- analysis/
|   |   +-- source_scorer.py       # 6-factor source reliability scoring
|   |   +-- hypothesis.py          # Hypothesis testing framework
|   |   +-- contradiction.py       # Cross-source contradiction detection
|   |   +-- fallacy_detector.py    # 12-pattern logical fallacy scanner
|   |   +-- forecaster.py          # Probabilistic scenario forecasting
|   +-- memory/
|   |   +-- knowledge_base.py      # ChromaDB vector knowledge store
|   |   +-- session.py             # JSON-based session manager
|   +-- plugins/
|   |   +-- base.py                # PluginInterface ABC
|   |   +-- loader.py              # Auto-discovery plugin loader
|   |   +-- builtin/
|   |       +-- patent_search.py   # Patent search plugin
|   |       +-- sentiment.py       # Sentiment analysis plugin
|   +-- export/
|   |   +-- formatter.py           # Multi-format output formatter
|   |   +-- bibliography.py        # 7-style citation generator
|   |   +-- templates/
|   |       +-- briefing.md.j2     # Briefing template
|   |       +-- report.md.j2       # Technical report template
|   |       +-- email.md.j2        # Email summary template
|   +-- feeds/
|   |   +-- feed_engine.py         # RSS/Atom feed monitoring
|   |   +-- alerts.py              # Topic alert system
|   +-- personas/
|   |   +-- personas.py            # Research persona definitions
|   +-- prompts/
|       +-- system_prompt.py       # System prompt templates
+-- plugins/                       # User-defined external plugins
+-- tests/
|   +-- test_analysis.py
|   +-- test_cli.py
|   +-- test_memory.py
|   +-- test_router.py
|   +-- test_search.py
|   +-- benchmarks/                # Research quality benchmarks
+-- docker-compose.yml             # Ollama + SearXNG service stack
+-- Dockerfile
+-- Makefile
+-- pyproject.toml
+-- requirements.txt
+-- setup.py
+-- LICENSE
```
