"""
NEXUS Plugin Loader

Auto-discovers and loads plugins from configured directories.
"""

from __future__ import annotations

import importlib.util
import logging
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

from nexus.plugins.base import PluginInterface

logger = logging.getLogger(__name__)


class PluginLoader:
    """Discovers, loads, and manages NEXUS plugins."""

    def __init__(self, plugin_dirs: Optional[List[str]] = None) -> None:
        self.plugin_dirs: List[Path] = []
        for d in (plugin_dirs or ["./plugins"]):
            p = Path(d)
            if p.exists():
                self.plugin_dirs.append(p)

        self._plugins: Dict[str, PluginInterface] = {}
        self._load_builtins()

    def _load_builtins(self) -> None:
        """Load built-in plugins."""
        try:
            from nexus.plugins.builtin.patent_search import PatentSearchPlugin
            plugin = PatentSearchPlugin()
            self._plugins[plugin.name] = plugin
        except Exception as exc:
            logger.debug("Could not load patent_search plugin: %s", exc)

        try:
            from nexus.plugins.builtin.sentiment import SentimentPlugin
            plugin = SentimentPlugin()
            self._plugins[plugin.name] = plugin
        except Exception as exc:
            logger.debug("Could not load sentiment plugin: %s", exc)

    def discover(self) -> List[str]:
        """Discover plugin files in configured directories."""
        discovered: List[str] = []
        for directory in self.plugin_dirs:
            for py_file in directory.glob("*.py"):
                if py_file.name.startswith("_"):
                    continue
                discovered.append(str(py_file))
        return discovered

    def load_all(self) -> Dict[str, PluginInterface]:
        """Load all discovered plugins."""
        for filepath in self.discover():
            try:
                self._load_file(filepath)
            except Exception as exc:
                logger.warning("Failed to load plugin %s: %s", filepath, exc)
        return self._plugins

    def _load_file(self, filepath: str) -> None:
        """Load a single plugin file."""
        path = Path(filepath)
        module_name = f"nexus_plugin_{path.stem}"

        spec = importlib.util.spec_from_file_location(module_name, path)
        if spec is None or spec.loader is None:
            return

        module = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = module
        spec.loader.exec_module(module)

        # Find PluginInterface subclasses in the module
        for attr_name in dir(module):
            attr = getattr(module, attr_name)
            if (
                isinstance(attr, type)
                and issubclass(attr, PluginInterface)
                and attr is not PluginInterface
            ):
                try:
                    plugin = attr()
                    plugin.initialize()
                    self._plugins[plugin.name] = plugin
                    logger.info("Loaded plugin: %s v%s", plugin.name, plugin.version)
                except Exception as exc:
                    logger.warning("Failed to instantiate plugin %s: %s", attr_name, exc)

    def get_plugin(self, name: str) -> Optional[PluginInterface]:
        """Get a loaded plugin by name."""
        return self._plugins.get(name)

    def list_plugins(self) -> List[dict]:
        """List all loaded plugins."""
        return [
            {
                "name": p.name,
                "description": p.description,
                "version": p.version,
                "type": p.plugin_type,
                "triggers": p.triggers,
            }
            for p in self._plugins.values()
        ]

    def execute(self, name: str, input_data: Any, context: Optional[Dict] = None) -> Any:
        """Execute a plugin by name."""
        plugin = self.get_plugin(name)
        if not plugin:
            raise ValueError(f"Plugin '{name}' not found.")
        return plugin.execute(input_data, context)

    def create_template(self, name: str, plugin_type: str = "analysis") -> str:
        """Generate a template plugin file."""
        return f'''"""
NEXUS Plugin: {name}
Type: {plugin_type}
"""

from nexus.plugins.base import PluginInterface
from typing import Any, Dict, List, Optional


class {name.title().replace("_", "")}Plugin(PluginInterface):
    @property
    def name(self) -> str:
        return "{name}"

    @property
    def description(self) -> str:
        return "Description of {name} plugin"

    @property
    def version(self) -> str:
        return "1.0.0"

    @property
    def plugin_type(self) -> str:
        return "{plugin_type}"

    @property
    def triggers(self) -> List[str]:
        return ["/{name}"]

    def execute(self, input_data: Any, context: Optional[Dict[str, Any]] = None) -> Any:
        # Your plugin logic here
        return {{"result": "processed", "input": str(input_data)[:100]}}
'''
