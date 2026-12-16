# Rules catalogue

Tier 1 is deterministic AST analysis — one file per rule in
`packages/agent-detection/agent_detection/rules/`. Ruff diagnostics
that match a rule are imported as the same rule; style codes are
skipped. Plugin rules start at RULE101 (`plugins/registry.yaml`).

| Rule | Name | Severity | Confidence |
|---|---|---|---|
| RULE001 | undefined-name | high | 0.93 |
| RULE002 | eval-exec | high | 0.88 |
| RULE003 | bare-except | medium | 0.90 |
| RULE004 | unused-import | low | 0.95 |
| RULE005 | mutable-default | high | 0.92 |
| RULE006 | shell-true | high | 0.87 |
| RULE007 | unused-variable | low | 0.80 |
| RULE008 | division-by-zero | critical | 0.98 |
| RULE009 | sql-injection-concat | critical | 0.86 |
| RULE010 | hardcoded-secret | critical | 0.90 |
| RULE011 | unclosed-file | medium | 0.85 |
| RULE012 | broad-except | medium | 0.70 |

RULE000 is a syntax error reported by the detect node, not a rule
file. Confidence feeds calibrated action: >= 0.85 auto-fix (when
verified), 0.60–0.84 notify, below 0.60 log. Feedback calibrates a
rule's confidence over time: `base * (0.5 + 0.5 * precision)`.

Adding a rule: copy a rule file, keep the contract
(`RULE_ID`, `RULE_NAME`, `check(tree, filename) -> list[Finding]`),
add a seeded bug to `sample_repos/buggy_calc/ground_truth.json`,
and a labelled case to `ml/eval-datasets/eval_cases.json`.
