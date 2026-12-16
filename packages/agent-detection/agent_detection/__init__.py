"""agent_detection — two-tier detection (module 2).

Public API: the rule registry (RULES, get_rule, all_rules) and the
per-rule check() functions in agent_detection/rules.
"""

from __future__ import annotations

from .registry import RULES, all_rules, get_rule

__all__ = ["RULES", "get_rule", "all_rules"]
