"""apps/dashboard/app.py - Streamlit dashboard.
Run: streamlit run apps/dashboard/app.py (http://localhost:8501)
Shows findings, where to correct each error, health, learning curve.
"""
from __future__ import annotations
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for pkg in (ROOT / "packages").glob("agent-*"):
    if str(pkg) not in sys.path:
        sys.path.insert(0, str(pkg))

import streamlit as st
from agent_analytics import health_score
from agent_core.models import Finding
from agent_core.storage import connect, list_findings
from agent_learning import learning_summary

DB_PATH = os.environ.get("AGENT_DB_PATH", str(ROOT / "agent.db"))

def code_context(file, line, radius=3):
    try:
        lines = Path(file).read_text(errors="replace").splitlines()
    except OSError:
        return ""
    start = max(1, line - radius)
    end = min(len(lines), line + radius)
    out = []
    for n in range(start, end + 1):
        marker = ">>>" if n == line else "   "
        out.append(f"{marker} {n:4d} | {lines[n - 1]}")
    return "\n".join(out)

st.set_page_config(page_title="Self Improving Coding Agent", layout="wide")
st.title("Self Improving Coding Agent")
st.caption("Self-hosted - your code never leaves your infrastructure.")

conn = connect(DB_PATH)
rows = list_findings(conn, limit=500)
summary = learning_summary(conn)
conn.close()

if not rows:
    st.info("No findings yet. Run a scan first.")
    st.stop()

findings = [Finding(**{k: v for k, v in r.items()
                       if k in Finding.__dataclass_fields__})
            for r in rows]
health = health_score(findings)

col1, col2, col3, col4 = st.columns(4)
col1.metric("Health score", f"{health['health_score']}/100")
col2.metric("Findings", len(rows))
col3.metric("Auto-fix", sum(1 for r in rows if r["action"] == "auto-fix"))
col4.metric("Notify", sum(1 for r in rows if r["action"] == "notify"))

st.subheader("Findings")
st.dataframe(
    [{k: r[k] for k in ("rule_id", "severity", "file", "line",
                        "confidence", "action", "status")}
     for r in rows],
    use_container_width=True)

st.subheader("Where to correct each error")
st.caption("Open a finding to see the exact line, the code around it, and the suggested correction.")
for r in sorted(rows, key=lambda x: -x["confidence"]):
    where = f"{Path(r['file']).name}:{r['line']}"
    title = f"[{r['action']}] {r['rule_id']} {r['severity']} - {where} (conf {r['confidence']})"
    with st.expander(title):
        st.write(f"**File:** `{r['file']}`  **Line:** {r['line']}")
        if r.get("message"):
            st.write(f"**Problem:** {r['message']}")
        context = code_context(r["file"], r["line"])
        if context:
            st.code(context, language="python")
        elif r.get("snippet"):
            st.code(r["snippet"], language="python")
        lines = []
        try:
            lines = Path(r["file"]).read_text(errors="replace").splitlines()
        except OSError:
            pass
        if lines and 1 <= r["line"] <= len(lines):
            st.write("**Error line (before):**")
            st.code("- " + lines[r["line"] - 1].strip(), language="python")
        if r.get("suggested_fix"):
            st.write("**Fixed line (after):**")
            st.code("+ " + r["suggested_fix"], language="python")
        st.write(f"**Status:** {r['status']} - " +
                 ("fix already applied on a copy and verified"
                  if r["status"] == "fixed"
                  else "needs a human to apply the correction"))

st.subheader("Learning loop - precision over feedback rounds")
curve = summary.get("precision_curve") or []
if curve:
    st.line_chart({"precision": [c["precision"] for c in curve]})
else:
    st.write("No feedback recorded yet.")

st.subheader("Per-rule precision")
st.json(summary.get("per_rule", summary))

