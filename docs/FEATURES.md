# NEXUS Features

Complete feature documentation for the NEXUS Local AI Research Agent. Every capability is described with a usage example demonstrating the CLI command or Python API.

---

## Research Engine

### 7-Phase Research Pipeline

NEXUS executes every research query through a rigorous 7-phase pipeline modeled on professional intelligence methodology. Phase 0 (Reasoning) builds an internal reasoning chain to understand the user's true intent and plan the approach. Phase 1 (Decomposition) breaks the query into atomic sub-questions with a search strategy. Phase 2 (Search) executes multi-source searches with varied query formulations across SearXNG. Phase 3 (Validation) cross-references claims across independent sources, deduplicates by URL, and applies the 3-source rule. Phase 4 (Synthesis) uses the LLM to integrate findings into a coherent narrative with inline citations. Phase 5 (Formatting) structures the output based on detected query type (factual, comparative, trend, investigative, academic, analytical). Phase 6 (Self-Critique) is an adversarial review that checks completeness, steel-mans opposing views, audits source diversity, scans for blind spots, and applies the "So What?" test.

```bash
nexus research "What are the economic implications of central bank digital currencies?" --depth investigate
```

### Adaptive Depth System

The system supports 4 research depth levels that control the breadth and rigor of investigation. Level 1 (scan/quick) performs a fast surface-level lookup with 2 search queries and up to 5 sources. Level 2 (explore/standard) is the default balanced mode with 5 queries and 10 sources. Level 3 (investigate/deep) runs 10 queries across 20 sources with full cross-referencing. Level 4 (exhaustive/chain) is maximum depth with full decomposition, the highest source count, and mandatory self-critique. When set to "auto", the agent analyzes the query's word count and complexity markers to select the appropriate depth.

```bash
# Automatic depth selection
nexus research "What is CRISPR?"

# Explicit depth
nexus research "Compare the long-term fiscal sustainability of universal basic income versus negative income tax" --depth exhaustive
```

### Multi-Language Research

When enabled in configuration, NEXUS searches and synthesizes across multiple languages. This broadens the source base for topics where non-English sources provide important perspectives, such as regional policy analysis, international market research, or cultural studies.

```yaml
# nexus_config.yaml
research:
  enable_multi_language: true
```

### Smart Context Management

NEXUS manages the LLM's context window intelligently. Source content is truncated to 2000 characters per page, with a maximum of 15 sources fed to the synthesis phase. The system tracks total words scraped, applies configurable max_length limits on scraped content (default 50,000 characters), and respects the configured max_context token limit (default 8192). This prevents context overflow while maximizing information density.

```yaml
# nexus_config.yaml
llm:
  max_context: 8192
scraping:
  max_length: 50000
```

### Research Cost and Time Estimation

Every research result includes a `duration` field measuring wall-clock time from start to finish. The `ResearchPlan` generated during Phase 1 provides `estimated_sources` (calculated as sub-questions multiplied by 3) and `estimated_depth`, giving the user a preview of the expected workload before the full pipeline executes.

```bash
nexus research "History of quantum computing" --output json
# Output includes: "duration": 12.4, "depth_level": 3, "sources": [...]
```

### Research Failure Recovery

The pipeline is built with comprehensive error handling at every phase. If search fails for a sub-question, the system logs a warning and continues with remaining sub-questions. If the LLM is unavailable during synthesis, it falls back to concatenating source snippets. If scraping fails, the agent proceeds with search snippets alone. If the self-critique phase errors out, the findings are returned without critique. Each failure is recorded in the audit trail for transparency.

```python
from nexus.core.researcher import Researcher

researcher = Researcher(llm=llm, search=search)
result = researcher.research("emerging battery technologies")
# Check the audit trail for any phase failures
for entry in result.audit_trail:
    print(f"Phase {entry.get('phase')}: {entry}")
```

### Research Quality Self-Scoring

Research quality is assessed across multiple dimensions. The confidence level (HIGH/MEDIUM/LOW) is determined by source count (5+ sources = HIGH, 2-4 = MEDIUM, 0-1 = LOW). The self-critique in Phase 6 evaluates completeness, steel-man strength, source diversity, blind spot coverage, and practical usefulness. Each source is individually scored on 6 reliability dimensions. The audit trail provides timestamps and metadata for every phase, enabling full quality traceability.

```bash
nexus research "Is intermittent fasting effective for weight loss?" --output json
# JSON output includes confidence, audit_trail, and per-source scores
```

---

## Analysis Engines

### Source Reliability Scoring

Every source encountered during research is scored on a 1-10 scale using 6 weighted factors. Publisher Authority (25%) evaluates the domain against a 4-tier reputation database. Author Expertise (15%) detects expert markers like "Dr.", "Professor", "Ph.D" in the content. Evidence Basis (20%) scans for research indicators such as "study", "peer-reviewed", "meta-analysis", "et al", and statistical markers. Recency (15%) scores based on publication age (under 7 days = 10.0, over 2 years = 3.5). Corroboration (15%) measures cross-source confirmation. Bias Transparency (10%) checks for disclosure language like "conflict of interest", "funded by", and "limitation". The final score is a weighted average clamped to the 1.0-10.0 range.

```python
from nexus.analysis.source_scorer import SourceScorer

scorer = SourceScorer()
score = scorer.score(
    url="https://nature.com/articles/example",
    title="CRISPR Gene Editing Advances",
    snippet="A peer-reviewed study by Dr. Smith et al. found that...",
    published_date="2026-01-15"
)
print(f"Overall: {score.overall_score}/10")
print(f"Publisher: {score.publisher_authority}, Evidence: {score.evidence_basis}")
```

### Domain Tier System

Sources are classified into 4 reputation tiers that feed into the publisher authority score. Tier 1 (score 9.0) includes .gov, .edu, .mil domains plus peer-reviewed publishers like nature.com, science.org, pubmed.ncbi.nlm.nih.gov, and institutional sites like who.int, nih.gov, sec.gov, and supremecourt.gov. Tier 2 (score 7.5) covers major news organizations such as Reuters, BBC, WSJ, Bloomberg, NYT, and top medical journals like NEJM, The Lancet, and BMJ. Tier 3 (score 6.5) includes quality industry publications like TechCrunch, Wired, Ars Technica, HBR, Foreign Affairs, Brookings, Pew Research, and RAND. Tier 4 (score 3.5) covers blogs and social media: Medium, Substack, Reddit, Quora, Twitter/X, YouTube, and TikTok. Unknown domains receive a default score of 4.0.

```python
from nexus.analysis.source_scorer import DOMAIN_TIERS

# Check a domain's tier score
print(DOMAIN_TIERS.get("nature.com"))   # 9.0 (Tier 1)
print(DOMAIN_TIERS.get("bbc.com"))      # 7.5 (Tier 2)
print(DOMAIN_TIERS.get("wired.com"))    # 6.5 (Tier 3)
print(DOMAIN_TIERS.get("medium.com"))   # 3.5 (Tier 4)
```

### Hypothesis Testing Framework

The HypothesisTester applies the scientific method to any claim by actively searching for both confirming and disconfirming evidence. For supporting evidence it searches with queries like "[claim] evidence", "[claim] research confirms", and "[claim] study supports". For opposing evidence it uses "[claim] criticism", "[claim] evidence against", "[claim] debunked", and "[claim] limitations problems". Each piece of evidence is optionally scored for reliability. The framework then weighs the balance and returns one of 6 verdicts: SUPPORTED, PARTIALLY_SUPPORTED, INCONCLUSIVE, PARTIALLY_REFUTED, REFUTED, or IT_DEPENDS. When an LLM is available, it performs nuanced qualitative analysis rather than simple count-based heuristics.

```bash
nexus hypothesis "Remote work increases productivity"
# Output:
# Verdict: PARTIALLY_SUPPORTED (MEDIUM confidence)
# Evidence For: 12 items | Evidence Against: 7 items
# Reasoning: Studies show mixed results depending on role type...
```

### Contradiction Detection

The ContradictionDetector actively hunts for contradictions across research findings and classifies them into 5 types. Factual contradictions are direct disagreements on verifiable facts. Statistical contradictions involve conflicting numbers or percentages. Framing contradictions present the same facts with different interpretive spin. Temporal contradictions arise from time-dependent changes. Expert-vs-popular contradictions occur when professional consensus diverges from public belief. The detector uses 12 negation pairs (increase/decrease, safe/dangerous, effective/ineffective, etc.) for heuristic detection and can escalate to LLM-powered analysis for nuanced cases.

```python
from nexus.analysis.contradiction import ContradictionDetector

detector = ContradictionDetector(llm=llm)
findings = [
    {"claim": "Study shows coffee increases heart disease risk", "source": "source_a.com"},
    {"claim": "Research confirms coffee decreases cardiovascular risk", "source": "source_b.com"},
]
contradictions = detector.detect(findings, sources=[])
for c in contradictions:
    print(f"[{c.type}] {c.claim_a} vs {c.claim_b} -- {c.analysis}")
```

### Logical Fallacy Detection

The FallacyDetector scans text for 12 common logical fallacies using keyword pattern matching with optional LLM-powered analysis. Detected fallacy types include: ad_hominem, appeal_to_authority, cherry_picking, correlation_causation, survivorship_bias, false_dichotomy, straw_man, anchoring, bandwagon, slippery_slope, texas_sharpshooter, and ecological_fallacy. Each detection returns the fallacy type, a quote from the source text, an explanation, an impact assessment, and a severity rating (LOW/MEDIUM/HIGH). The pattern engine uses type-specific keyword lists, while the LLM mode provides contextual analysis that catches subtle instances.

```bash
nexus critique "Everyone is switching to this diet so it must be the healthiest option. Studies show it leads to guaranteed weight loss."
# Detected Issues:
# | bandwagon | MEDIUM | Claiming popularity equals truth |
# | correlation_causation | HIGH | Assuming correlation implies causation |
```

### Probabilistic Forecasting

The Forecaster generates structured probabilistic forecasts for forward-looking questions. It gathers context by searching for historical data, predictions, and trends. It identifies historical base rates using reference class forecasting. It then builds 4 scenarios -- Bull (optimistic, ~20%), Base (most likely, ~50%), Bear (pessimistic, ~25%), and Black Swan (extreme unexpected, ~5%) -- each with a probability, description, and key condition. The output also includes key assumptions the forecast depends on and update triggers that would cause forecast revision.

```bash
nexus forecast "Will electric vehicles exceed 50% of new car sales in the US by 2030?"
# Scenario Analysis:
# | Bull       | 25% | EV adoption accelerates with policy support    | Federal incentives expand |
# | Base       | 45% | Steady growth continues at current trajectory   | Current trends persist    |
# | Bear       | 25% | Adoption slows due to infrastructure gaps       | Charging network lags     |
# | Black Swan |  5% | Battery breakthrough makes EVs cheaper than ICE | Solid-state breakthrough  |
```

### Bayesian Evidence Weighting

The hypothesis testing and source scoring engines implement a form of Bayesian reasoning by updating confidence based on incoming evidence quality. The HypothesisTester weighs evidence proportionally -- a ratio of 80%+ supporting evidence yields SUPPORTED, while 40-60% yields INCONCLUSIVE. Source reliability scores serve as priors: a Tier 1 source with a 9.0 reliability score carries more weight than a Tier 4 source at 3.5. When the LLM is available, it performs explicit reasoning about how each new piece of evidence should update the probability of the hypothesis.

```python
from nexus.analysis.hypothesis import HypothesisTester
from nexus.analysis.source_scorer import SourceScorer

tester = HypothesisTester(search=search, llm=llm, source_scorer=SourceScorer())
result = tester.test("Microplastics in drinking water cause health problems")
# Evidence is weighted by source reliability scores
print(f"Verdict: {result.verdict}, Confidence: {result.confidence}")
```

---

## Expert Personas

NEXUS provides 8 domain-specific expert personas that change search strategies, source priorities, evaluation criteria, and analytical frameworks. Each persona injects specialized instructions into the system prompt.

### Scientist

Focuses on peer-reviewed literature, systematic reviews, and pre-registered studies. Evaluates sample size adequacy, study design (RCT > observational), effect size magnitude, and replication status. Red flags include p-hacking, HARKing, small sample sizes, predatory journals, and missing confidence intervals.

```bash
nexus research "What is the current evidence on neuroplasticity in adult brains?" --persona scientist
```

### Financial Analyst

Prioritizes SEC filings (10-K, 10-Q, 8-K), earnings transcripts, and central bank publications. Evaluates revenue quality, cash flow sustainability, competitive moat, and valuation methodology. Looks for variant perception versus consensus. Red flags include pro-forma metrics, adjusted EBITDA, and cherry-picked timeframes.

```bash
nexus research "Analyze Tesla's competitive position in the EV market" --persona financial_analyst
```

### Legal Researcher

Searches court opinions, statutory text, regulatory filings, and legal treatises. Evaluates controlling authority, jurisdictional relevance, current validity, and procedural history. Red flags include outdated case law, wrong jurisdiction, and dicta presented as holding.

```bash
nexus research "What are the legal implications of AI-generated content under copyright law?" --persona legal_researcher
```

### Medical Researcher

Prioritizes Cochrane Reviews, NICE/WHO guidelines, and top medical journals (NEJM, Lancet, BMJ, JAMA). Evaluates evidence hierarchy level, absolute risk reduction, number needed to treat, and clinical significance. Red flags include relative risk without absolute, in-vitro extrapolated to clinical, and industry-funded studies without disclosure.

```bash
nexus research "What is the evidence for GLP-1 agonists in treating obesity?" --persona medical_researcher
```

### Intelligence Analyst

Uses OSINT methodology with primary documents and multiple independent sources. Applies timeline analysis and checks for information operations. Evaluates source reliability ratings, information freshness, and adversary motivation. Key question: "Who benefits from this narrative?"

```bash
nexus research "Analyze the geopolitical implications of rare earth mineral supply chains" --persona intelligence_analyst
```

### Engineer

Searches official documentation, benchmarks, GitHub repositories, RFCs, and practitioner blogs. Evaluates production readiness, scalability evidence, failure modes, and maintenance burden. Red flags include vendor benchmarks only, vaporware, and demos without production evidence.

```bash
nexus research "Compare Kafka vs Pulsar for high-throughput event streaming" --persona engineer
```

### Data Scientist

Prioritizes methodology papers, dataset documentation, and reproducibility reports. Evaluates data quality, assumption validity, train/test methodology, and baseline comparisons. Red flags include data leakage, overfitting indicators, misleading visualizations, and inappropriate statistical tests.

```bash
nexus research "What are best practices for evaluating large language model benchmarks?" --persona data_scientist
```

### Investigative Journalist

Follows the money through court records, financial filings, and FOIA responses. Corroborates whistleblower accounts. Evaluates document trail strength, on-the-record vs off-the-record sources, and public interest. Red flags include anonymous unverified claims, planted stories, and PR-driven narratives.

```bash
nexus research "Investigate the lobbying expenditures of major pharmaceutical companies" --persona investigative_journalist
```

---

## Knowledge Base and Memory

### ChromaDB Persistent Vector Storage

The knowledge base uses ChromaDB with persistent storage and cosine similarity for semantic search. All research findings are embedded and stored locally, enabling fast semantic retrieval across past research. If ChromaDB is not installed, the system automatically falls back to an in-memory dictionary with substring search, ensuring the agent always functions.

```bash
nexus memory status
# Knowledge Base:
# Total entries: 47
# Unique topics: 12
# Backend: chromadb
```

### Store, Recall, and Delete Entries

Research findings can be stored with rich metadata including topic, confidence level, tags, related topics, open questions, and source lists. The recall function performs semantic search (via ChromaDB) or substring matching (in-memory fallback) to find relevant past research. Entries can be deleted by ID.

```python
from nexus.memory.knowledge_base import KnowledgeBase

kb = KnowledgeBase()
entry_id = kb.store(
    topic="Quantum Computing Progress",
    findings="Recent breakthroughs in error correction...",
    sources=["https://nature.com/article1"],
    confidence="HIGH",
    tags=["quantum", "computing", "error-correction"],
    related_topics=["Cryptography", "Materials Science"],
    open_questions=["When will fault-tolerant QC be achieved?"]
)

# Recall past research
results = kb.recall("quantum error correction", n_results=5)
```

### Staleness Detection

The knowledge base automatically flags entries older than a configurable threshold (default 30 days). This ensures researchers are aware when stored findings may be outdated and need refreshing, which is critical for fast-moving topics.

```bash
nexus memory stale
# Stale Entries (>30 days):
# | Quantum Computing Progress | 2025-12-01 |
# | Supply Chain Analysis      | 2025-11-15 |
```

### Knowledge Map

The `get_knowledge_map()` method provides an overview of all stored research topics, their interconnections, research counts, tags, and latest research dates. This enables users to visualize the breadth of accumulated knowledge and identify gaps.

```python
kb = KnowledgeBase()
topic_map = kb.get_knowledge_map()
for topic, info in topic_map.items():
    print(f"{topic}: {info['research_count']} entries, related: {info['related_topics']}")
```

### Cross-Pollination Across Topics

Related topics are tracked explicitly via the `related_topics` field on every knowledge entry. When recalling research on a topic, the system can surface findings from related domains. This enables serendipitous discovery of connections between research areas.

```python
entry_id = kb.store(
    topic="mRNA Vaccine Technology",
    findings="...",
    related_topics=["Cancer Immunotherapy", "Gene Therapy", "Drug Delivery"]
)
# Future recall for "Cancer Immunotherapy" can surface mRNA vaccine findings
```

### Export in JSON and Markdown

The entire knowledge base can be exported in either JSON (structured data) or Markdown (human-readable document) format. JSON export preserves all metadata fields. Markdown export generates a formatted document with headers, dates, confidence levels, and findings.

```bash
nexus memory export
# Outputs the full knowledge base in JSON format

# Programmatic export in Markdown
kb = KnowledgeBase()
markdown_output = kb.export_all(format="markdown")
```

---

## Session Management

### Named Research Sessions

Sessions provide a container for grouping related research queries, findings, sources, and open questions under a single named investigation. Each session receives a unique 8-character hex ID and timestamps.

```bash
nexus session start "AI Regulation Analysis"
# Session started: AI Regulation Analysis (ID: a3f2b1c9)
```

### Save and Resume Sessions

Sessions are persisted as JSON files in the `nexus_sessions/` directory. They can be resumed at any time, restoring the full context of queries, findings, sources, and open questions. The session status transitions between active, paused, and completed.

```bash
nexus session list
# | a3f2b1c9 | AI Regulation Analysis | active | 5 queries | 2026-02-20T10:00:00 |

nexus session resume a3f2b1c9
# Resumed session: AI Regulation Analysis (5 queries, 12 findings)
```

### Branch Sessions

Forking creates a new session that inherits all queries, findings, sources, and open questions from the parent. This lets researchers explore a tangential line of inquiry without polluting the original investigation.

```python
from nexus.memory.session import SessionManager

mgr = SessionManager()
original = mgr.resume("a3f2b1c9")
branched = mgr.branch(original, "AI Regulation - EU Focus")
# branched inherits all data from original but has its own ID
```

### Merge Sessions

Two sessions can be combined into a unified session. Queries and sources are deduplicated, findings are concatenated, and open questions are merged. This is useful when parallel research tracks converge.

```python
session_a = mgr.resume("a3f2b1c9")
session_b = mgr.resume("b4e1d2f8")
merged = mgr.merge(session_a, session_b, "AI Regulation - Complete Analysis")
```

### Session Timeline and Progress Tracking

Each session tracks the chronological list of queries issued, the number of findings accumulated, the count of unique sources consulted, and a list of open questions remaining. The `list_sessions()` method provides a summary view sorted by most recent.

```bash
nexus session list
# Research Sessions:
# | ID       | Name                   | Status | Queries | Started             |
# | a3f2b1c9 | AI Regulation Analysis | active |       5 | 2026-02-20T10:00:00 |
```

### Export Sessions as Structured Documents

Sessions can be exported as Markdown or JSON documents. The Markdown export includes the session name, ID, status, a numbered list of queries, structured findings, a sources section, and open questions.

```bash
nexus session export --format markdown
```

---

## Feed System

### RSS/Atom Feed Ingestion

The FeedEngine ingests RSS and Atom feeds using the `feedparser` library. Feeds are configured with a name, URL, optional keyword filters, and a check frequency. Feed configuration and seen-item state are persisted as JSON files in the `nexus_feeds/` directory.

```bash
nexus feeds add "AI Research" "https://arxiv.org/rss/cs.AI"
nexus feeds add "SEC Filings" "https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&type=10-K&output=atom"
```

### Keyword Filtering

Each feed can be configured with a list of keywords. When checking a feed, only items whose title or summary contain at least one keyword are returned. This eliminates noise and focuses monitoring on relevant developments.

```python
from nexus.feeds.feed_engine import FeedEngine

engine = FeedEngine()
engine.add_feed(
    name="AI Safety",
    url="https://arxiv.org/rss/cs.AI",
    keywords=["alignment", "safety", "interpretability", "RLHF"]
)
```

### Deduplication of Seen Items

The feed engine maintains a persistent record of every URL it has seen, stored in `seen_items.json`. When checking feeds, previously seen URLs are automatically skipped. This prevents duplicate notifications and ensures only genuinely new items are surfaced.

```bash
nexus feeds check
# 3 new items across 2 feeds (previously seen items are excluded)
```

### Digest Generation

The `generate_digest()` method checks all configured feeds and generates a formatted Markdown summary of new items, grouped by feed name. Each item includes its title, a truncated summary, and a link. The digest header shows the date and total new item count.

```bash
nexus feeds digest
# Feed Digest -- 2026-02-20
# **7 new items** across 3 feeds
#
# ## AI Research (4 new)
# - **Scaling Laws for Neural Language Models** -- We study empirical...
```

### Configurable Check Frequency

Each feed can be assigned a check frequency (e.g., "hourly", "daily", "weekly") that is stored in the feed configuration. The alert system's `check_interval` setting (default 3600 seconds) controls automated polling.

```yaml
# nexus_config.yaml
alert:
  check_interval: 1800  # Check every 30 minutes
```

---

## Alert System

### Topic Watch with Keyword Matching

The AlertSystem monitors topics by searching for configured keywords at regular intervals. When new matches are found, they are recorded with the title, URL, snippet, matched keyword, and timestamp. The system tracks match counts and last-checked timestamps for each alert.

```bash
nexus alerts add "CRISPR regulation"
nexus alerts add "quantum computing breakthrough"
```

### Automatic Notifications

When alert checks find new matches, the system automatically generates notification files in JSON format, stored in the `nexus_alerts/` directory. Each notification includes the topic, timestamp, match count, and full match details. The notification is also logged for console visibility.

```bash
nexus alerts check
# Alert: 3 matches for 'CRISPR regulation' -- saved to notification_20260220_143000_CRISPR_regulation.json
```

### SearXNG-Powered Monitoring

Alert checks are powered by the same SearXNG search infrastructure used for research. Each keyword triggers a search with `time_range="week"` to focus on recent developments. This ensures monitoring uses the same private, self-hosted search backend as the rest of the system.

```python
from nexus.feeds.alerts import AlertSystem
from nexus.core.search import SearXNGSearch

alert_system = AlertSystem()
search = SearXNGSearch(base_url="http://localhost:8080")
matches = alert_system.check_all(search=search)
```

---

## Plugin Architecture

### ABC Base Class

All NEXUS plugins implement the `PluginInterface` abstract base class. This enforces a standard contract: every plugin must define a `name`, `description`, `version`, `plugin_type`, and an `execute()` method. Plugins can optionally declare CLI `triggers` and an `initialize()` method for setup.

```python
from nexus.plugins.base import PluginInterface
from typing import Any, Dict, Optional

class MyPlugin(PluginInterface):
    @property
    def name(self) -> str:
        return "my_plugin"

    @property
    def description(self) -> str:
        return "Custom analysis plugin"

    @property
    def version(self) -> str:
        return "1.0.0"

    @property
    def plugin_type(self) -> str:
        return "analysis"

    def execute(self, input_data: Any, context: Optional[Dict[str, Any]] = None) -> Any:
        return {"result": "processed"}
```

### Auto-Discovery from Plugin Directories

The PluginLoader scans configured directories for Python files, dynamically imports them, and discovers any classes that subclass `PluginInterface`. Each discovered plugin is instantiated, initialized, and registered by name. Built-in plugins are loaded automatically on startup.

```python
from nexus.plugins.loader import PluginLoader

loader = PluginLoader(plugin_dirs=["./plugins", "./custom_plugins"])
plugins = loader.load_all()
for p in loader.list_plugins():
    print(f"{p['name']} v{p['version']} ({p['type']})")
```

### Built-in Plugins

NEXUS ships with two built-in plugins. **Patent Search** searches patent databases and returns structured results including patent numbers, titles, and abstracts. **Sentiment Analysis** analyzes text for emotional tone, returning polarity and key sentiment indicators.

```python
loader = PluginLoader()
result = loader.execute("patent_search", "solar cell efficiency improvements")
result = loader.execute("sentiment", "This product exceeded all expectations")
```

### Plugin Types

Plugins are categorized into 4 types that determine how they integrate with the system. **search** plugins provide additional search providers beyond SearXNG. **analysis** plugins add new analytical capabilities. **formatter** plugins provide custom output formats. **connector** plugins integrate with external data sources.

```python
# Plugin type determines integration point
class MarketDataPlugin(PluginInterface):
    @property
    def plugin_type(self) -> str:
        return "connector"  # Integrates as a data source
```

### Template Generation

The PluginLoader can generate a complete template file for new plugins, pre-populated with the correct class structure, imports, and abstract method implementations. This accelerates plugin development.

```python
loader = PluginLoader()
template = loader.create_template("market_data", plugin_type="connector")
print(template)
# Outputs a ready-to-edit Python file with the PluginInterface boilerplate
```

---

## Export and Bibliography

### 8 Output Formats

The OutputFormatter transforms research results into 8 distinct formats. **briefing** generates an executive briefing with a BLUF (Bottom Line Up Front) and key findings. **technical** produces a full technical report with methodology, findings, and sources. **email** creates a professional email summary. **slides** generates a slide-by-slide outline. **thread** formats findings as a numbered social media thread. **abstract** produces an academic-style abstract. **zettel** creates a Zettelkasten note with YAML frontmatter. **json** outputs raw structured data.

```bash
nexus report "Impact of AI on healthcare diagnostics" --format md

# Programmatic usage
from nexus.export.formatter import OutputFormatter
formatter = OutputFormatter()
briefing = formatter.reformat(result, "briefing")
slides = formatter.reformat(result, "slides")
zettel = formatter.reformat(result, "zettel")
```

### 7 Citation Formats

The BibliographyGenerator produces formatted bibliographies from source lists in 7 standard citation styles. **APA** (7th edition) for psychology and social sciences. **MLA** (9th edition) for humanities. **Chicago** for history and publishing. **IEEE** for engineering and computer science with numbered references. **Harvard** for general academic use. **BibTeX** for LaTeX integration. **RIS** for import into reference managers like Zotero and Mendeley.

```python
from nexus.export.bibliography import BibliographyGenerator

bib = BibliographyGenerator()
sources = [
    {"title": "Advances in NLP", "url": "https://arxiv.org/abs/example", "author": "Smith et al.", "date": "2026"},
    {"title": "Transformer Architecture", "url": "https://nature.com/example", "author": "Jones, A.", "date": "2025"},
]
print(bib.generate(sources, format="apa"))
print(bib.generate(sources, format="bibtex"))
print(bib.generate(sources, format="ieee"))
```

### Jinja2 Templates

Output generation supports Jinja2 templates for customizable report, briefing, and email layouts. The OutputFormatter looks for templates in a configurable `template_dir`, enabling organizations to brand and customize research outputs.

```python
formatter = OutputFormatter(template_dir="./my_templates")
output = formatter.reformat(result, "briefing")
```

---

## Trust and Transparency

### Anti-Hallucination Protocol

NEXUS enforces 5 strict rules to prevent fabricated information. (1) Source-Claim Binding: every factual claim must have a traceable source. (2) Fabrication Tripwire: verify every cited source was actually found in search results. (3) Numerical Precision: never round without disclosure, preserve hedging language. (4) Quote Integrity: only quote what can be verified, otherwise paraphrase. (5) The "I Don't Know" Requirement: if confidence is insufficient, state it explicitly rather than fabricating an answer.

```bash
nexus research "What is the exact GDP of Liechtenstein in 2025?"
# If data is uncertain, NEXUS explicitly states:
# "I could not verify the exact 2025 GDP figure. The most recent confirmed data is..."
```

### Source Network Analysis

The research pipeline tracks the provenance of every source, enabling citation tracing and detection of circular citations. When multiple sources trace back to the same original report or press release, this is flagged. The URL-based deduplication in Phase 2 prevents the same source from being counted multiple times.

```python
result = researcher.research("new cancer treatment breakthrough")
# Audit trail tracks every source's origin and cross-references
for entry in result.audit_trail:
    if entry.get("phase") == 2:
        print(f"Unique sources after dedup: {entry['results_count']}")
```

### Semantic Deduplication

Beyond URL-based deduplication, the search phase detects when multiple results point to the same underlying information -- such as press release echoes or wire service redistribution. URLs are normalized (trailing slashes stripped, lowercased) before deduplication. This prevents a single piece of information from being over-weighted in synthesis.

```python
# Built into the researcher's Phase 2
# URLs are normalized and deduplicated:
# "https://example.com/article/" and "https://Example.com/article" are treated as the same source
```

### Research Audit Trail

Every research execution generates a complete audit trail with timestamped entries for each phase. The trail records the detected depth, query type, reasoning output, decomposition plan, search result counts, validation counts, synthesis length, and critique output. This provides full transparency into the research process.

```bash
nexus research "Climate change impact on agriculture" --output json
# The "audit_trail" field contains:
# [{"phase": "setup", "depth": 3, "query_type": "analytical", "timestamp": ...},
#  {"phase": 0, "reasoning": "...", "timestamp": ...},
#  {"phase": 1, "plan": ["sub-question 1", ...], "timestamp": ...},
#  ...]
```

### Quality Benchmarking

Research quality can be validated against 5 categories through the benchmark system: factual accuracy (verifiable claims), source diversity (multiple independent sources), analytical depth (synthesis quality), completeness (all aspects addressed), and citation integrity (all claims traced to sources). Benchmarks are run via pytest.

```bash
pytest tests/benchmarks/ -v
# Or via CLI:
nexus benchmark
```

---

## Privacy and Security

### Fully Local Processing

Every component of NEXUS runs on local infrastructure. The LLM runs via Ollama on your hardware. Search is routed through a self-hosted SearXNG instance. The knowledge base uses a local ChromaDB instance. No data leaves your network unless you explicitly configure external endpoints.

```bash
docker compose up -d
# Starts: Ollama (port 11434), SearXNG (port 8888), ChromaDB (port 8001), Open WebUI (port 3000)
```

### OPSEC Mode

When enabled, OPSEC mode forces all traffic through local-only services and blocks external API calls. This is designed for sensitive research where operational security is critical. Toggle it in configuration or via environment variable.

```yaml
# nexus_config.yaml
privacy:
  opsec_mode: true
```

```bash
# Or via environment variable
export NEXUS_PRIVACY_OPSECMODE=true
nexus research "sensitive topic"
```

### Zero Telemetry

NEXUS ships with telemetry disabled by default (`no_telemetry: true`). No usage data, analytics, or crash reports are collected or transmitted. The setting is explicit and auditable in the configuration.

```yaml
# nexus_config.yaml (default)
privacy:
  no_telemetry: true
```

### Self-Hosted Search via SearXNG

All web searches are routed through your own SearXNG instance, which aggregates results from multiple engines (Google, DuckDuckGo, Brave by default) without exposing your queries to any single search provider. SearXNG runs as a Docker container on your infrastructure.

```yaml
# docker-compose.yml includes:
# searxng:
#   image: searxng/searxng:latest
#   ports: "8888:8080"
```

### No API Keys Required

NEXUS does not require any API keys for its core functionality. Ollama provides free local LLM inference. SearXNG provides free meta-search. ChromaDB provides free vector storage. The entire stack can be deployed and operated without purchasing any API access.

```bash
# Full setup with zero API keys:
docker compose up -d
ollama pull llama3
nexus research "your query here"
```

---

## Interoperability

### MCP Protocol Support

NEXUS is designed to integrate with the Model Context Protocol (MCP) for connecting to external knowledge sources. This enables integration with Obsidian vaults for note-taking, Notion databases for project management, Google Drive for document access, and Git repositories for code-aware research.

```yaml
# nexus_config.yaml
# MCP integrations can be configured to extend the agent's data sources
```

### A2A Protocol for Agent-to-Agent Delegation

The Agent-to-Agent (A2A) protocol support enables NEXUS to delegate specialized sub-tasks to other AI agents and receive structured results back. This is useful in multi-agent architectures where different agents have different specializations.

```python
# A2A delegation enables task distribution across agent networks
agent = NexusAgent()
# Can delegate sub-tasks to specialized agents via A2A protocol
```

### Docker Compose Deployment

The complete NEXUS infrastructure is defined in a single `docker-compose.yml` that orchestrates 4 services. **Ollama** (port 11434) provides GPU-accelerated local LLM inference. **SearXNG** (port 8888) provides private meta-search. **ChromaDB** (port 8001) provides persistent vector storage. **Open WebUI** (port 3000) provides a browser-based chat interface connected to Ollama and SearXNG.

```bash
docker compose up -d

# Verify all services are running:
nexus status
# Ollama:    ONLINE (3 models)
# SearXNG:   ONLINE at http://localhost:8888
# Knowledge: 47 entries (chromadb)
```

### CLI with Rich Formatting

The NEXUS CLI is built with Click and Rich, providing a polished terminal experience with colored output, formatted tables, Markdown rendering, progress spinners, and panel-based result display. All major features are accessible through intuitive subcommands.

```bash
# Research commands
nexus research "query" --depth explore --persona scientist --output json
nexus verify "claim to fact-check"
nexus compare "item A" "item B"
nexus hypothesis "testable claim"
nexus forecast "forward-looking question"
nexus debate "controversial topic"
nexus critique "text to analyze"

# Search and fetch
nexus search "quick web search"
nexus fetch "https://example.com/article"

# Session management
nexus session start "Project Name"
nexus session list
nexus session resume <id>

# Memory management
nexus memory status
nexus memory recall "search query"
nexus memory stale
nexus memory export

# Feed management
nexus feeds add "name" "url"
nexus feeds check
nexus feeds list
nexus feeds digest

# Alert management
nexus alerts add "topic"
nexus alerts check
nexus alerts list

# System
nexus status
nexus version
nexus config show
nexus config validate
nexus report "query" --format md --output report.md
nexus benchmark
```
