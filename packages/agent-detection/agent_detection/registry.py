"""Rule registry — the single place that knows every detection rule.

Each rule is one module in rules/ exporting a `check(tree, filename)`
function that returns a list of findings. To add a rule, write the module
and add one line to _RULE_MODULES; nothing else needs to change.

A rule module that does not exist yet is skipped, so the package
imports while rules are still being written one by one. A broken
import *inside* an existing rule module still raises — only a
missing file is skipped.
"""

import importlib

_RULE_MODULES = {
    "RULE001": "RULE001",
    "RULE002": "RULE002",
    "RULE003": "RULE003",
    "RULE004": "RULE004",
    "RULE005": "RULE005",
    "RULE006": "RULE006",
    "RULE007": "RULE007",
    "RULE008": "RULE008",
    "RULE009": "RULE009",
    "RULE010": "RULE010",
    "RULE011": "RULE011",
    "RULE012": "RULE012",
}


def _load():
    rules = {}
    for rule_id, module_name in _RULE_MODULES.items():
        try:
            rules[rule_id] = importlib.import_module(
                f"agent_detection.rules.{module_name}"
            )
        except ModuleNotFoundError as e:
            if e.name != f"agent_detection.rules.{module_name}":
                raise
            continue
    return rules


RULES = _load()


def get_rule(rule_id):
    """Return the rule module for a rule id, or None if unknown."""
    return RULES.get(rule_id)


def all_rules():
    """Return every registered rule, in id order."""
    return [RULES[rule_id] for rule_id in sorted(RULES)]
