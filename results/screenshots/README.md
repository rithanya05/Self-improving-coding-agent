# Self Improving Coding Agent — result screenshots

All images are rendered from real runs (no mocked numbers). Terminal
shots are the exact captured stdout of the command in the title bar,
rendered in terminal style by `scripts/screenshots.py` from the raw
captures written by `scripts/results.py`. Charts are drawn from
`results/demo_results.json` and the eval metrics.

| File | What it shows | Source command / data |
|---|---|---|
| `01_cli_scan.png` | Scan of the seeded repo: 12 findings, rule / severity / confidence / action | `scripts/results.py` scan capture |
| `02_demo_run.png` | Demo summary: findings, calibrated actions, health score | `scripts/results.py` demo capture |
| `03_pytest.png` | Test suite result | `python -m pytest -q` |
| `04_eval_metrics.png` | Eval precision / recall / F1 with the 0.80 gate line | `agent_eval` on `ml/eval-datasets` (8 labelled cases) |
| `05_learning_loop.png` | Learning loop: precision over feedback rounds | accept then reject feedback on one rule |

Raw captured outputs sit next to the images (`cli_scan.txt`,
`run_demo.txt`, `pytest.txt`) so every picture can be checked
against the real output.

Notes, stated honestly in the report too:
- Demo numbers (12/12 bugs, precision/recall/F1 1.0) are on the
  seeded 12-bug repo only, not arbitrary code.
- Eval numbers (precision 0.857, recall 1.0, F1 0.923) are on the
  8 labelled eval cases; the one false positive is a known label
  gap in eval-003, not a rule bug.
- LLM in these runs is the labelled rule-based fallback unless a
  real backend was reachable — `demo_results.json` records which
  provider actually ran. No real LLM inference is claimed.
- RAG backend is recorded in `demo_results.json` (Chroma with local
  hashed embeddings, or the labelled TF-IDF fallback).
- No Streamlit dashboard screenshot yet: that needs a browser photo
  from a machine running `streamlit run app.py`.
