"""
NEXUS Plugin Base Class

Abstract interface that all NEXUS plugins must implement.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional


class PluginInterface(ABC):
    """Abstract base class for NEXUS plugins."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Unique plugin name."""

    @property
    @abstractmethod
    def description(self) -> str:
        """Human-readable description."""

    @property
    @abstractmethod
    def version(self) -> str:
        """Plugin version string."""

    @property
    @abstractmethod
    def plugin_type(self) -> str:
        """Type: 'search', 'analysis', 'formatter', 'connector'."""

    @property
    def triggers(self) -> List[str]:
        """CLI triggers that activate this plugin (e.g. ['/patent'])."""
        return []

    def initialize(self, config: Optional[Dict[str, Any]] = None) -> bool:
        """Initialize the plugin with optional configuration. Returns True on success."""
        return True

    @abstractmethod
    def execute(self, input_data: Any, context: Optional[Dict[str, Any]] = None) -> Any:
        """Execute the plugin's main functionality."""

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(name={self.name!r}, version={self.version!r})"
