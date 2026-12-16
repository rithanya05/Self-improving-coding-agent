"""plugins.sdk — the plugin API: load community rules from the registry.

Core rules RULE001-RULE012 ship in agent-detection. Plugins add
rules without touching core code:

  1. Drop a folder under plugins/ (see plugins/examples/example-rule).
  2. Its __init__.py defines RULE_ID ("RULE101" and up, so plugin IDs
     never collide with core) and check(tree, filename) -> list[Finding]
     — the same contract as a core rule module. A plugin with several
     rules defines RULES = [(rule_id, check), ...] instead.
  3. Add an entry to plugins/registry.yaml with enabled: true.

load_plugins() reads the registry, loads every enabled plugin by
file path (folder names may contain hyphens, so they are not always
importable packages), and returns rule objects shaped like the core
registry's modules — anything with .check works with the detect node.
A broken plugin is skipped with a warning, never a crashed scan.
"""
from __future__ import annotations

import importlib
import importlib.util
import sys
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType

__all__ = ["PluginRule", "load_registry", "load_plugins"]


@dataclass
class PluginRule:
    rule_id: str
    plugin: str
    check: object  # callable(tree, filename) -> list[Finding]


def load_registry(registry_path: str | Path) -> list[dict]:
    """Read plugins/registry.yaml; returns the plugin entries."""
    import yaml  # PyYAML, already a core dependency
    data = yaml.safe_load(Path(registry_path).read_text(encoding="utf-8"))
    return (data or {}).get("plugins", [])


def _load_module(entry: dict, root: Path) -> ModuleType | None:
    path = entry.get("path")
    if path:
        init = root / path / "__init__.py"
        if not init.exists():
            print(f"[plugins] {entry.get('name')}: {init} not found, skipped")
            return None
        name = f"agent_plugin_{entry.get('name', 'plugin').replace('-', '_')}"
        spec = importlib.util.spec_from_file_location(name, init)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
        return module
    entry_point = entry.get("entry_point")
    if entry_point:
        return importlib.import_module(entry_point)
    print(f"[plugins] {entry.get('name')}: no path or entry_point, skipped")
    return None


def load_plugins(registry_path: str | Path = "plugins/registry.yaml",
                 root: str | Path = ".") -> list[PluginRule]:
    """Load every enabled plugin's rules from the registry."""
    root = Path(root)
    rules: list[PluginRule] = []
    for entry in load_registry(registry_path):
        if not entry.get("enabled"):
            continue
        try:
            module = _load_module(entry, root)
        except Exception as e:
            print(f"[plugins] {entry.get('name')} failed to load ({e}), skipped")
            continue
        if module is None:
            continue
        if hasattr(module, "RULES"):
            for rule_id, check in module.RULES:
                rules.append(PluginRule(rule_id, entry["name"], check))
        elif hasattr(module, "RULE_ID") and hasattr(module, "check"):
            rules.append(PluginRule(module.RULE_ID, entry["name"],
                                    module.check))
        else:
            print(f"[plugins] {entry.get('name')}: no RULE_ID/check, skipped")
    return rules
