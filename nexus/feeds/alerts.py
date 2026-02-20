"""
NEXUS Alert & Notification System

Monitors topics for changes and new developments,
with keyword triggers and file/webhook notifications.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


@dataclass
class Alert:
    """A topic monitoring alert."""

    topic: str
    keywords: List[str] = field(default_factory=list)
    last_checked: str = ""
    matches: List[Dict[str, Any]] = field(default_factory=list)


class AlertSystem:
    """Manages topic monitoring alerts with keyword triggers."""

    def __init__(self, data_dir: str = "./nexus_alerts") -> None:
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self._config_path = self.data_dir / "alerts_config.json"

    def add_watch(self, topic: str, keywords: Optional[List[str]] = None) -> dict:
        """Add a new topic to monitor."""
        alerts = self._load_alerts()
        alert_entry = {
            "topic": topic,
            "keywords": keywords or [topic],
            "created_at": datetime.now(timezone.utc).isoformat(),
            "last_checked": "",
            "match_count": 0,
        }
        alerts[topic] = alert_entry
        self._save_alerts(alerts)
        return alert_entry

    def check_watch(self, topic: str, search=None) -> List[Dict[str, Any]]:
        """Check a specific alert topic for new matches."""
        alerts = self._load_alerts()
        if topic not in alerts:
            raise ValueError(f"Alert '{topic}' not found.")

        alert = alerts[topic]
        keywords = alert.get("keywords", [topic])
        matches: List[Dict[str, Any]] = []

        if search:
            for keyword in keywords:
                try:
                    results = search.search(keyword, max_results=5, time_range="week")
                    for r in results:
                        matches.append({
                            "title": r.title,
                            "url": r.url,
                            "snippet": r.snippet,
                            "keyword": keyword,
                            "found_at": datetime.now(timezone.utc).isoformat(),
                        })
                except Exception as exc:
                    logger.warning("Alert search failed for '%s': %s", keyword, exc)

        alert["last_checked"] = datetime.now(timezone.utc).isoformat()
        alert["match_count"] = alert.get("match_count", 0) + len(matches)
        alerts[topic] = alert
        self._save_alerts(alerts)

        if matches:
            self._notify(topic, matches)

        return matches

    def check_all(self, search=None) -> Dict[str, List[Dict[str, Any]]]:
        """Check all configured alerts."""
        alerts = self._load_alerts()
        results: Dict[str, List[Dict[str, Any]]] = {}
        for topic in alerts:
            results[topic] = self.check_watch(topic, search=search)
        return results

    def list_alerts(self) -> List[dict]:
        """List all configured alerts."""
        alerts = self._load_alerts()
        return [
            {"topic": topic, **config}
            for topic, config in alerts.items()
        ]

    def remove_alert(self, topic: str) -> bool:
        """Remove an alert."""
        alerts = self._load_alerts()
        if topic in alerts:
            del alerts[topic]
            self._save_alerts(alerts)
            return True
        return False

    def _notify(self, topic: str, matches: List[Dict[str, Any]], method: str = "file") -> None:
        """Send notification about alert matches."""
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        notification = {
            "topic": topic,
            "timestamp": timestamp,
            "match_count": len(matches),
            "matches": matches,
        }

        # File notification (always)
        notif_path = self.data_dir / f"notification_{timestamp}_{topic.replace(' ', '_')}.json"
        with open(notif_path, "w") as f:
            json.dump(notification, f, indent=2)

        logger.info("Alert: %d matches for '%s' — saved to %s", len(matches), topic, notif_path)

    def _load_alerts(self) -> Dict[str, Any]:
        if self._config_path.exists():
            with open(self._config_path, "r") as f:
                return json.load(f)
        return {}

    def _save_alerts(self, alerts: Dict[str, Any]) -> None:
        with open(self._config_path, "w") as f:
            json.dump(alerts, f, indent=2)
