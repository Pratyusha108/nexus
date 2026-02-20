"""
NEXUS CLI — Main command-line interface

A polished Click-based CLI with Rich formatting for the NEXUS research agent.
"""

from __future__ import annotations

import json
import sys
import time
from typing import Optional

import click
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.table import Table

from nexus import __version__

console = Console()


def _get_config():
    from nexus.config import get_config
    return get_config()


def _get_agent():
    from nexus.core.agent import NexusAgent
    config = _get_config()
    return NexusAgent(config)


def _confidence_color(confidence: str) -> str:
    colors = {"HIGH": "green", "MEDIUM": "yellow", "LOW": "red"}
    return colors.get(confidence.upper(), "white")


# ═══════════════════════════════════════════════════════
# Main CLI Group
# ═══════════════════════════════════════════════════════

@click.group(invoke_without_command=True)
@click.option("--help", "-h", is_flag=True, help="Show help message")
@click.pass_context
def cli(ctx, help):
    """NEXUS — Local AI Research Agent

    Commercial-grade AI research. Zero API costs. Full privacy.
    """
    if help or ctx.invoked_subcommand is None:
        click.echo(ctx.get_help())


# ═══════════════════════════════════════════════════════
# Research Commands
# ═══════════════════════════════════════════════════════

@cli.command()
@click.argument("query")
@click.option("--depth", "-d", type=click.Choice(["quick", "explore", "investigate", "exhaustive"]), default=None)
@click.option("--persona", "-p", default=None, help="Expert persona to use")
@click.option("--output", "-o", type=click.Choice(["text", "json", "markdown"]), default="text")
def research(query: str, depth: Optional[str], persona: Optional[str], output: str):
    """Run a research query with the full 7-phase pipeline."""
    console.print(Panel(f"[bold]Researching:[/bold] {query}", title="NEXUS", border_style="blue"))

    agent = _get_agent()
    depth_map = {"quick": 1, "explore": 2, "investigate": 3, "exhaustive": 4}
    depth_level = depth_map.get(depth) if depth else None

    with console.status("[bold blue]Running research pipeline..."):
        result = agent.research(query, depth="auto" if not depth else depth, persona=persona)

    if output == "json":
        if hasattr(result, "__dict__"):
            console.print_json(json.dumps(result.__dict__, default=str, indent=2))
        else:
            console.print_json(json.dumps(result, default=str, indent=2))
    elif output == "markdown":
        findings = result.findings if hasattr(result, "findings") else str(result)
        console.print(Markdown(findings))
    else:
        findings = result.findings if hasattr(result, "findings") else str(result)
        confidence = result.confidence if hasattr(result, "confidence") else "MEDIUM"
        duration = result.duration if hasattr(result, "duration") else 0
        sources = result.sources if hasattr(result, "sources") else []

        console.print(Panel(
            Markdown(findings),
            title=f"Research Results — Confidence: [{_confidence_color(confidence)}]{confidence}[/]",
            border_style="green",
        ))

        if sources:
            table = Table(title="Sources")
            table.add_column("Title", style="cyan")
            table.add_column("URL", style="blue")
            for s in sources[:10]:
                title = s.get("title", "Unknown") if isinstance(s, dict) else str(s)
                url = s.get("url", "") if isinstance(s, dict) else ""
                table.add_row(title[:60], url[:80])
            console.print(table)

        console.print(f"\n[dim]Completed in {duration:.1f}s | {len(sources)} sources[/dim]")


@cli.command()
@click.argument("claim")
def verify(claim: str):
    """Fact-check a specific claim."""
    console.print(Panel(f"[bold]Verifying:[/bold] {claim}", title="Fact Check", border_style="yellow"))
    agent = _get_agent()
    with console.status("[bold yellow]Checking claim..."):
        result = agent.research(claim, depth="deep")
    findings = result.findings if hasattr(result, "findings") else str(result)
    console.print(Panel(Markdown(findings), title="Verification Result", border_style="green"))


@cli.command()
@click.argument("item_a")
@click.argument("item_b")
def compare(item_a: str, item_b: str):
    """Structured comparison of two items."""
    query = f"Compare {item_a} vs {item_b}: differences, similarities, trade-offs"
    console.print(Panel(f"[bold]Comparing:[/bold] {item_a} vs {item_b}", title="Comparison", border_style="magenta"))
    agent = _get_agent()
    with console.status("[bold magenta]Analyzing..."):
        result = agent.research(query, depth="deep")
    findings = result.findings if hasattr(result, "findings") else str(result)
    console.print(Panel(Markdown(findings), title=f"{item_a} vs {item_b}", border_style="green"))


@cli.command()
@click.argument("claim")
def hypothesis(claim: str):
    """Test a hypothesis with evidence for and against."""
    console.print(Panel(f"[bold]Testing:[/bold] {claim}", title="Hypothesis Test", border_style="cyan"))
    try:
        from nexus.analysis.hypothesis import HypothesisTester
        config = _get_config()
        from nexus.core.llm import OllamaLLM
        from nexus.core.search import SearXNGSearch
        llm = OllamaLLM(base_url=config.llm.base_url, default_model=config.llm.primary_model)
        search = SearXNGSearch(base_url=config.search.url)
        tester = HypothesisTester(search=search, llm=llm)
        with console.status("[bold cyan]Testing hypothesis..."):
            result = tester.test(claim)
        color = _confidence_color(result.confidence)
        console.print(Panel(
            f"**Verdict**: [{color}]{result.verdict}[/]\n"
            f"**Confidence**: [{color}]{result.confidence}[/]\n\n"
            f"**Reasoning**: {result.reasoning}\n\n"
            f"**Evidence For**: {len(result.evidence_for)} items\n"
            f"**Evidence Against**: {len(result.evidence_against)} items",
            title="Hypothesis Result",
            border_style=color,
        ))
    except Exception as exc:
        console.print(f"[red]Error: {exc}[/red]")


@cli.command()
@click.argument("question")
def forecast(question: str):
    """Generate a probabilistic forecast."""
    console.print(Panel(f"[bold]Forecasting:[/bold] {question}", title="Forecast", border_style="blue"))
    try:
        from nexus.analysis.forecaster import Forecaster
        config = _get_config()
        from nexus.core.llm import OllamaLLM
        from nexus.core.search import SearXNGSearch
        llm = OllamaLLM(base_url=config.llm.base_url, default_model=config.llm.primary_model)
        search = SearXNGSearch(base_url=config.search.url)
        forecaster = Forecaster(search=search, llm=llm)
        with console.status("[bold blue]Building forecast..."):
            result = forecaster.forecast(question)

        table = Table(title="Scenario Analysis")
        table.add_column("Scenario", style="cyan")
        table.add_column("Probability", style="yellow")
        table.add_column("Description")
        table.add_column("Key Condition", style="dim")
        for s in result.scenarios:
            table.add_row(s.name, f"{s.probability:.0%}", s.description, s.key_condition)
        console.print(table)
        console.print(f"\n[bold]Base Rate:[/bold] {result.base_rate}")
        console.print(f"[bold]Central Estimate:[/bold] {result.central_estimate}")
    except Exception as exc:
        console.print(f"[red]Error: {exc}[/red]")


@cli.command()
@click.argument("topic")
def debate(topic: str):
    """Multi-perspective analysis of a topic."""
    query = f"Present 3 strongest opposing viewpoints on: {topic}"
    console.print(Panel(f"[bold]Debating:[/bold] {topic}", title="Debate", border_style="red"))
    agent = _get_agent()
    with console.status("[bold red]Generating perspectives..."):
        result = agent.research(query, depth="deep")
    findings = result.findings if hasattr(result, "findings") else str(result)
    console.print(Panel(Markdown(findings), title="Multi-Perspective Analysis", border_style="green"))


@cli.command()
@click.argument("text")
def critique(text: str):
    """Critical analysis of text, claim, or article."""
    console.print(Panel(f"[bold]Critiquing...[/bold]", title="Critique", border_style="yellow"))
    try:
        from nexus.analysis.fallacy_detector import FallacyDetector
        detector = FallacyDetector()
        fallacies = detector.detect(text)
        if fallacies:
            table = Table(title="Detected Issues")
            table.add_column("Type", style="red")
            table.add_column("Severity", style="yellow")
            table.add_column("Explanation")
            for f in fallacies:
                table.add_row(f.type, f.severity, f.explanation)
            console.print(table)
        else:
            console.print("[green]No logical fallacies detected.[/green]")
    except Exception as exc:
        console.print(f"[red]Error: {exc}[/red]")


# ═══════════════════════════════════════════════════════
# Search Commands
# ═══════════════════════════════════════════════════════

@cli.command()
@click.argument("query")
def search(query: str):
    """Quick web search via SearXNG."""
    config = _get_config()
    from nexus.core.search import SearXNGSearch
    searcher = SearXNGSearch(base_url=config.search.url)
    with console.status("[bold blue]Searching..."):
        results = searcher.search(query)
    table = Table(title=f"Search: {query}")
    table.add_column("#", style="dim", width=3)
    table.add_column("Title", style="cyan")
    table.add_column("URL", style="blue")
    for i, r in enumerate(results, 1):
        table.add_row(str(i), r.title[:60], r.url[:80])
    console.print(table)


@cli.command()
@click.argument("url")
def fetch(url: str):
    """Fetch and display content from a URL."""
    config = _get_config()
    from nexus.core.scraper import WebScraper
    scraper = WebScraper()
    with console.status("[bold blue]Fetching page..."):
        result = scraper.fetch(url)
    console.print(Panel(
        result.text[:3000] if hasattr(result, "text") else str(result),
        title=getattr(result, "title", url),
        border_style="green",
    ))


# ═══════════════════════════════════════════════════════
# Session Commands
# ═══════════════════════════════════════════════════════

@cli.group()
def session():
    """Research session management."""


@session.command("start")
@click.argument("name")
def session_start(name: str):
    """Start a new research session."""
    from nexus.memory.session import SessionManager
    mgr = SessionManager()
    s = mgr.start(name)
    console.print(f"[green]Session started:[/green] {s.name} (ID: {s.id})")


@session.command("list")
def session_list():
    """List all saved sessions."""
    from nexus.memory.session import SessionManager
    mgr = SessionManager()
    sessions = mgr.list_sessions()
    if not sessions:
        console.print("[dim]No sessions found.[/dim]")
        return
    table = Table(title="Research Sessions")
    table.add_column("ID", style="cyan")
    table.add_column("Name", style="bold")
    table.add_column("Status")
    table.add_column("Queries")
    table.add_column("Started")
    for s in sessions:
        table.add_row(s["id"], s["name"], s["status"], str(s["queries_count"]), s["started_at"][:19])
    console.print(table)


@session.command("resume")
@click.argument("session_id")
def session_resume(session_id: str):
    """Resume a saved session."""
    from nexus.memory.session import SessionManager
    mgr = SessionManager()
    s = mgr.resume(session_id)
    console.print(f"[green]Resumed session:[/green] {s.name} ({len(s.queries)} queries, {len(s.findings)} findings)")


@session.command("status")
def session_status():
    """Show current session status."""
    console.print("[dim]No active session. Start one with: nexus session start <name>[/dim]")


@session.command("export")
@click.option("--format", "-f", type=click.Choice(["markdown", "json"]), default="markdown")
def session_export(format: str):
    """Export current session."""
    console.print(f"[dim]Export format: {format}. Start a session first.[/dim]")


# ═══════════════════════════════════════════════════════
# Memory Commands
# ═══════════════════════════════════════════════════════

@cli.group()
def memory():
    """Knowledge base management."""


@memory.command("status")
def memory_status():
    """Show knowledge base statistics."""
    from nexus.memory.knowledge_base import KnowledgeBase
    config = _get_config()
    kb = KnowledgeBase(persist_dir=config.knowledge_base.persist_dir)
    stats = kb.stats()
    console.print(Panel(
        f"Total entries: {stats['total_entries']}\n"
        f"Unique topics: {stats['unique_topics']}\n"
        f"Backend: {stats.get('backend', 'unknown')}\n"
        f"Topics: {', '.join(stats.get('topics', [])[:10]) or 'None'}",
        title="Knowledge Base",
        border_style="blue",
    ))


@memory.command("recall")
@click.argument("query")
def memory_recall(query: str):
    """Search past research."""
    from nexus.memory.knowledge_base import KnowledgeBase
    config = _get_config()
    kb = KnowledgeBase(persist_dir=config.knowledge_base.persist_dir)
    entries = kb.recall(query)
    if not entries:
        console.print("[dim]No matching entries found.[/dim]")
        return
    for e in entries:
        console.print(Panel(
            f"[bold]{e.topic}[/bold]\n{e.findings[:300]}...\n\n[dim]Confidence: {e.confidence} | Date: {e.date_researched[:10]}[/dim]",
            border_style="cyan",
        ))


@memory.command("stale")
def memory_stale():
    """Show stale knowledge base entries."""
    from nexus.memory.knowledge_base import KnowledgeBase
    config = _get_config()
    kb = KnowledgeBase(persist_dir=config.knowledge_base.persist_dir)
    stale = kb.find_stale()
    if not stale:
        console.print("[green]No stale entries found.[/green]")
        return
    table = Table(title="Stale Entries (>30 days)")
    table.add_column("Topic", style="yellow")
    table.add_column("Date", style="dim")
    for e in stale:
        table.add_row(e.topic, e.date_researched[:10])
    console.print(table)


@memory.command("export")
def memory_export():
    """Export the knowledge base."""
    from nexus.memory.knowledge_base import KnowledgeBase
    config = _get_config()
    kb = KnowledgeBase(persist_dir=config.knowledge_base.persist_dir)
    output = kb.export_all()
    console.print(output)


# ═══════════════════════════════════════════════════════
# Feed Commands
# ═══════════════════════════════════════════════════════

@cli.group()
def feeds():
    """RSS/Atom feed management."""


@feeds.command("add")
@click.argument("name")
@click.argument("url")
def feeds_add(name: str, url: str):
    """Add a new feed to monitor."""
    from nexus.feeds.feed_engine import FeedEngine
    engine = FeedEngine()
    entry = engine.add_feed(name, url)
    console.print(f"[green]Feed added:[/green] {name} -> {url}")


@feeds.command("check")
def feeds_check():
    """Check all feeds for new items."""
    from nexus.feeds.feed_engine import FeedEngine
    engine = FeedEngine()
    with console.status("[bold blue]Checking feeds..."):
        results = engine.check_all()
    total = sum(len(items) for items in results.values())
    console.print(f"[bold]{total} new items[/bold] across {len(results)} feeds")
    for name, items in results.items():
        if items:
            console.print(f"\n[cyan]{name}[/cyan] — {len(items)} new")
            for item in items[:5]:
                console.print(f"  - {item.title}")


@feeds.command("list")
def feeds_list():
    """List configured feeds."""
    from nexus.feeds.feed_engine import FeedEngine
    engine = FeedEngine()
    feed_list = engine.list_feeds()
    if not feed_list:
        console.print("[dim]No feeds configured.[/dim]")
        return
    table = Table(title="Configured Feeds")
    table.add_column("Name", style="cyan")
    table.add_column("URL", style="blue")
    table.add_column("Frequency")
    for f in feed_list:
        table.add_row(f["name"], f.get("url", "")[:60], f.get("check_frequency", "daily"))
    console.print(table)


@feeds.command("digest")
def feeds_digest():
    """Generate a digest of new feed items."""
    from nexus.feeds.feed_engine import FeedEngine
    engine = FeedEngine()
    digest = engine.generate_digest()
    console.print(Markdown(digest))


# ═══════════════════════════════════════════════════════
# Alert Commands
# ═══════════════════════════════════════════════════════

@cli.group()
def alerts():
    """Alert & topic monitoring."""


@alerts.command("add")
@click.argument("topic")
def alerts_add(topic: str):
    """Add a topic to monitor."""
    from nexus.feeds.alerts import AlertSystem
    system = AlertSystem()
    entry = system.add_watch(topic)
    console.print(f"[green]Alert added:[/green] {topic}")


@alerts.command("check")
def alerts_check():
    """Check all alerts now."""
    from nexus.feeds.alerts import AlertSystem
    system = AlertSystem()
    console.print("[dim]Alert check requires search engine. Use --with-search.[/dim]")


@alerts.command("list")
def alerts_list():
    """List active alerts."""
    from nexus.feeds.alerts import AlertSystem
    system = AlertSystem()
    alert_list = system.list_alerts()
    if not alert_list:
        console.print("[dim]No alerts configured.[/dim]")
        return
    table = Table(title="Active Alerts")
    table.add_column("Topic", style="cyan")
    table.add_column("Keywords", style="blue")
    table.add_column("Last Checked", style="dim")
    for a in alert_list:
        keywords = ", ".join(a.get("keywords", []))
        table.add_row(a["topic"], keywords[:40], a.get("last_checked", "Never")[:19])
    console.print(table)


# ═══════════════════════════════════════════════════════
# System Commands
# ═══════════════════════════════════════════════════════

@cli.command()
def version():
    """Show NEXUS version."""
    console.print(f"[bold]NEXUS[/bold] v{__version__} — Local AI Research Agent")


@cli.command()
def status():
    """System health check."""
    config = _get_config()
    console.print(Panel("[bold]System Status[/bold]", border_style="blue"))

    # Check Ollama
    try:
        from nexus.core.llm import OllamaLLM
        llm = OllamaLLM(base_url=config.llm.base_url)
        available = llm.is_available()
        if available:
            models = llm.list_models()
            console.print(f"  [green]Ollama[/green]: Connected ({len(models)} models)")
        else:
            console.print(f"  [red]Ollama[/red]: Not available at {config.llm.base_url}")
    except Exception as exc:
        console.print(f"  [red]Ollama[/red]: Error — {exc}")

    # Check SearXNG
    try:
        from nexus.core.search import SearXNGSearch
        search = SearXNGSearch(base_url=config.search.url)
        if search.is_available():
            console.print(f"  [green]SearXNG[/green]: Connected at {config.search.url}")
        else:
            console.print(f"  [red]SearXNG[/red]: Not available at {config.search.url}")
    except Exception as exc:
        console.print(f"  [red]SearXNG[/red]: Error — {exc}")

    # Check Knowledge Base
    try:
        from nexus.memory.knowledge_base import KnowledgeBase
        kb = KnowledgeBase(persist_dir=config.knowledge_base.persist_dir)
        stats = kb.stats()
        console.print(f"  [green]Knowledge Base[/green]: {stats['total_entries']} entries ({stats.get('backend', 'unknown')})")
    except Exception as exc:
        console.print(f"  [yellow]Knowledge Base[/yellow]: {exc}")


@cli.command()
@click.option("--category", "-c", default=None, help="Run specific benchmark category")
def benchmark(category: Optional[str]):
    """Run research quality benchmarks."""
    console.print(Panel("[bold]Running Benchmarks...[/bold]", border_style="yellow"))
    console.print("[dim]Benchmarks require a running Ollama + SearXNG instance.[/dim]")
    console.print("[dim]Run: pytest tests/benchmarks/ -v[/dim]")


@cli.group()
def config():
    """Configuration management."""


@config.command("show")
def config_show():
    """Show current configuration."""
    cfg = _get_config()
    console.print(Panel(
        f"LLM Provider: {cfg.llm.provider}\n"
        f"LLM Base URL: {cfg.llm.base_url}\n"
        f"Primary Model: {cfg.llm.primary_model}\n"
        f"Fast Model: {cfg.llm.fast_model}\n"
        f"Reasoning Model: {cfg.llm.reasoning_model}\n"
        f"Search URL: {cfg.search.url}\n"
        f"Max Results: {cfg.search.max_results}\n"
        f"Knowledge Base: {cfg.knowledge_base.persist_dir}\n"
        f"Default Depth: {cfg.research.default_depth}\n"
        f"OPSEC Mode: {cfg.privacy.opsec_mode}\n"
        f"Telemetry: {'Disabled' if cfg.privacy.no_telemetry else 'Enabled'}",
        title="NEXUS Configuration",
        border_style="blue",
    ))


@config.command("validate")
def config_validate():
    """Validate the configuration file."""
    try:
        cfg = _get_config()
        console.print("[green]Configuration is valid.[/green]")
    except Exception as exc:
        console.print(f"[red]Configuration error: {exc}[/red]")


@cli.command()
@click.argument("query")
@click.option("--output", "-o", default=None, help="Output file path")
@click.option("--format", "-f", "fmt", type=click.Choice(["md", "pdf", "json"]), default="md")
def report(query: str, output: Optional[str], fmt: str):
    """Generate and save a full research report."""
    console.print(Panel(f"[bold]Generating Report:[/bold] {query}", title="Report", border_style="green"))
    agent = _get_agent()
    with console.status("[bold green]Researching and generating report..."):
        result = agent.research(query, depth="deep")

    from nexus.export.formatter import OutputFormatter
    formatter = OutputFormatter()
    report_text = formatter.reformat(result, "technical")

    if output:
        with open(output, "w", encoding="utf-8") as f:
            f.write(report_text)
        console.print(f"[green]Report saved to:[/green] {output}")
    else:
        console.print(Markdown(report_text))


if __name__ == "__main__":
    cli()
