"""Unit: each detection rule fires on its snippet, clean code is quiet."""

import ast

import pytest

from agent_detection import all_rules
from tests.fixtures.snippets import BUGGY, CLEAN


@pytest.mark.parametrize("rule_id,snippet", sorted(BUGGY.items()))
def test_rule_fires(rule_id, snippet):
    rule = next(r for r in all_rules() if r.RULE_ID == rule_id)
    findings = rule.check(ast.parse(snippet), "snippet.py")
    assert findings, f"{rule_id} did not fire"
    assert all(f.rule_id == rule_id for f in findings)


def test_clean_code_no_findings():
    tree = ast.parse(CLEAN)
    for rule in all_rules():
        assert rule.check(tree, "clean.py") == [], rule.RULE_ID


def test_twelve_rules_registered():
    assert [r.RULE_ID for r in all_rules()] == [
        f"RULE{n:03d}" for n in range(1, 13)]
