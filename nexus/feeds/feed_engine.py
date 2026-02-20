"""
NEXUS RSS/Atom Feed Ingestion Engine

Ingests, filters, classifies, and deduplicates feed items
for continuous research monitoring.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


@dataclass
class FeedItem:
    """A single item from an RSS/Atom feed."""

    title: str = ""
    url: str = ""
    summary: str = ""
    published: str = ""
    feed_name: str = ""
    tags: List[str] = field(default_factory=list)
    seen: bool = False


class FeedEngine:
    """Manages RSS/Atom feed ingestion and monitoring."""

    def __init__(self, data_dir: str = "./nexus_feeds") -> None:
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self._config_path = self.data_dir / "feeds_config.json"
        self._seen_path = self.data_dir / "seen_items.json"

    def add_feed(
        self,
        name: str,
        url: str,
        keywords: Optional[List[str]] = None,
        check_frequency: str = "daily",
    ) -> dict:
        """Add a new feed to monitor."""
        feeds = self._load_feeds()
        feed_entry = {
            "name": name,
            "url": url,
            "keywords": keywords or [],
            "check_frequency": check_frequency,
            "added_at": datetime.now(timezone.utc).isoformat(),
        }
        feeds[name] = feed_entry
        self._save_feeds(feeds)
        return feed_entry

    def check_feed(self, name: str) -> List[FeedItem]:
        """Check a specific feed for new items."""
        feeds = self._load_feeds()
        if name not in feeds:
            raise ValueError(f"Feed '{name}' not found.")

        feed_config = feeds[name]
        url = feed_config["url"]
        keywords = feed_config.get("keywords", [])
        seen = self._load_seen()

        try:
            import feedparser
            parsed = feedparser.parse(url)
        except ImportError:
            logger.error("feedparser not installed. Run: pip install feedparser")
            return []

        items: List[FeedItem] = []
        for entry in parsed.entries:
            item_url = getattr(entry, "link", "")
            if item_url in seen:
                continue

            title = getattr(entry, "title", "")
            summary = getattr(entry, "summary", getattr(entry, "description", ""))
            published = getattr(entry, "published", "")

            # Keyword filtering
            if keywords:
                text = f"{title} {summary}".lower()
                if not any(kw.lower() in text for kw in keywords):
                    continue

            items.append(FeedItem(
                title=title,
                url=item_url,
                summary=summary[:500],
                published=published,
                feed_name=name,
            ))

            seen[item_url] = datetime.now(timezone.utc).isoformat()

        self._save_seen(seen)
        return items

    def check_all(self) -> Dict[str, List[FeedItem]]:
        """Check all configured feeds."""
        feeds = self._load_feeds()
        results: Dict[str, List[FeedItem]] = {}
        for name in feeds:
            try:
                results[name] = self.check_feed(name)
            except Exception as exc:
                logger.error("Failed to check feed '%s': %s", name, exc)
                results[name] = []
        return results

    def generate_digest(self, llm=None) -> str:
        """Generate a summary digest of all new feed items."""
        all_items = self.check_all()
        total = sum(len(items) for items in all_items.values())

        if total == 0:
            return "No new items across all feeds."

        lines = [f"# Feed Digest — {datetime.now(timezone.utc).strftime('%Y-%m-%d')}\n"]
        lines.append(f"**{total} new items** across {len(all_items)} feeds\n")

        for feed_name, items in all_items.items():
            if items:
                lines.append(f"\n## {feed_name} ({len(items)} new)")
                for item in items[:10]:
                    lines.append(f"- **{item.title}** — {item.summary[:150]}...")
                    lines.append(f"  [{item.url}]({item.url})")

        return "\n".join(lines)

    def list_feeds(self) -> List[dict]:
        """List all configured feeds."""
        feeds = self._load_feeds()
        return [
            {"name": name, **config}
            for name, config in feeds.items()
        ]

    def remove_feed(self, name: str) -> bool:
        """Remove a feed."""
        feeds = self._load_feeds()
        if name in feeds:
            del feeds[name]
            self._save_feeds(feeds)
            return True
        return False

    def _load_feeds(self) -> Dict[str, Any]:
        if self._config_path.exists():
            with open(self._config_path, "r") as f:
                return json.load(f)
        return {}

    def _save_feeds(self, feeds: Dict[str, Any]) -> None:
        with open(self._config_path, "w") as f:
            json.dump(feeds, f, indent=2)

    def _load_seen(self) -> Dict[str, str]:
        if self._seen_path.exists():
            with open(self._seen_path, "r") as f:
                return json.load(f)
        return {}

    def _save_seen(self, seen: Dict[str, str]) -> None:
        with open(self._seen_path, "w") as f:
            json.dump(seen, f, indent=2)
