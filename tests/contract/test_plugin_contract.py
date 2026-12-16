"""Contract: plugin interface + Finding shape other code relies on."""

import ast
from pathlib import Path

from agent_core.models import Finding

ROOT = Path(__file__).resolve().parents[2]


def test_example_plugin_contract():
    import importlib.util
    path = ROOT / "plugins" / "examples" / "example-rule" / "__init__.py"
    spec = importlib.util.spec_from_file_location("example_rule", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module.RULE_ID == "RULE101"
    findings = module.check(ast.parse("print('hi')\n"), "x.py")
    assert len(findings) == 1 and findings[0].rule_id == "RULE101"


def test_finding_dict_shape():
    f = Finding(rule_id="RULE001", rule_name="undefined-name",
                severity="high", file="a.py", line=1,
                message="m", confidence=0.9)
    d = f.to_dict()
    for key in ("rule_id", "file", "line", "severity", "confidence",
                "action", "status"):
        assert key in d
    assert f.key() == ("a.py", "RULE001")
