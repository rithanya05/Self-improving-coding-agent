"""agent_detection/rules — one module per deterministic detection rule.

Each rule module exports a `check(tree, filename)` function returning
a list of findings, and is registered in agent_detection/registry.py.
"""
