"""apps/dashboard/app.py — Streamlit dashboard.

Run:  streamlit run apps/dashboard/app.py   (http://localhost:8501)

Shows findings, repo health, per-rule precision and the learning
curve from agent.db. Seed demo data first: python scripts/seed.py
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for pkg in (ROOT / "packages").glob("agent-*"):
    if str(pkg) not in sys.path:
        sys.path.insert(0, str(pkg))

import streamlit as st  # noqa: E402
from agent_analytics import health_score  # noqa: E402
from agent_core.models import Finding  # noqa: E402
from agent_core.storage import connect, list_findings  # noqa: E402
from agent_learning import learning_summary  # noqa: E402

DB_PATH = os.environ.get("AGENT_DB_PATH", str(ROOT / "agent.db"))

st.set_page_config(page_title="Self Improving Coding Agent", layout="wide")
st.title("Self Improving Coding Agent")
st.caption("Self-hosted — your code never leaves your infrastructure.")

conn = connect(DB_PATH)
rows = list_findings(conn, limit=500)
summary = learning_summary(conn)
conn.close()

if not rows:
    st.info("No findings yet. Run a scan or seed demo data: `python scripts/seed.py`")
    st.stop()

findings = [
    Finding(**{k: v for k, v in r.items() if k in Finding.__dataclass_fields__})
    for r in rows
]
health = health_score(findings)

col1, col2, col3, col4 = st.columns(4)
col1.metric("Health score", f"{health['health_score']}/100")
col2.metric("Findings", len(rows))
col3.metric("Auto-fix", sum(1 for r in rows if r["action"] == "auto-fix"))
col4.metric("Notify", sum(1 for r in rows if r["action"] == "notify"))

st.subheader("Findings")
st.dataframe(
    [
        {
            k: r[k]
            for k in (
                "rule_id",
                "severity",
                "file",
                "line",
                "confidence",
                "action",
                "status",
            )
        }
        for r in rows
    ],
    use_container_width=True,
)

st.subheader("Learning loop — precision over feedback rounds")
curve = summary.get("precision_curve") or []
if curve:
    st.line_chart({"precision": [c["precision"] for c in curve]})
else:
    st.write(
        "No feedback recorded yet — accept/reject a fix via "
        "`POST /feedback` or the CLI to start the curve."
    )

st.subheader("Per-rule precision")
st.json(summary.get("per_rule", summary))
