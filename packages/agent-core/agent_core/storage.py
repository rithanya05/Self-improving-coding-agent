"""agent_core/storage.py — SQLite storage: findings, feedback, eval runs.

No Postgres required for the mini-project demo. In production the same
schema maps to PostgreSQL + pgvector. Unchanged from the reference
build's storage, except the unused `json` import is dropped and the
Finding import now comes from the models package.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Optional

from .models import Finding

SCHEMA = """
CREATE TABLE IF NOT EXISTS findings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    rule_id TEXT, rule_name TEXT, file TEXT, line INTEGER, col INTEGER,
    severity TEXT, confidence REAL, message TEXT, snippet TEXT,
    suggested_fix TEXT, action TEXT, status TEXT, llm_provider TEXT,
    repo TEXT, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS feedback (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    finding_id INTEGER, rule_id TEXT, verdict TEXT,  -- accept | reject
    comment TEXT, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS rule_stats (
    rule_id TEXT PRIMARY KEY, accepted INTEGER DEFAULT 0,
    rejected INTEGER DEFAULT 0, total INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS eval_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    repo TEXT, precision REAL, recall REAL, f1 REAL,
    tp INTEGER, fp INTEGER, fn INTEGER, total_findings INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
"""


def connect(db_path: str | Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    conn.commit()
    return conn


def save_finding(conn: sqlite3.Connection, f: Finding, repo: str = "") -> int:
    cur = conn.execute(
        """INSERT INTO findings (rule_id, rule_name, file, line, col, severity,
               confidence, message, snippet, suggested_fix, action, status,
               llm_provider, repo)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (
            f.rule_id,
            f.rule_name,
            f.file,
            f.line,
            f.col,
            f.severity,
            f.confidence,
            f.message,
            f.snippet,
            f.suggested_fix,
            f.action,
            f.status,
            f.llm_provider,
            repo,
        ),
    )
    conn.commit()
    return cur.lastrowid


def list_findings(conn: sqlite3.Connection, limit: int = 500) -> list[dict]:
    rows = conn.execute(
        "SELECT * FROM findings ORDER BY id DESC LIMIT ?", (limit,)
    ).fetchall()
    return [dict(r) for r in rows]


def record_feedback(
    conn: sqlite3.Connection,
    rule_id: str,
    verdict: str,
    finding_id: Optional[int] = None,
    comment: str = "",
) -> dict:
    """Record accept/reject feedback and update per-rule precision stats."""
    assert verdict in ("accept", "reject"), "verdict must be accept or reject"
    conn.execute(
        "INSERT INTO feedback (finding_id, rule_id, verdict, comment) VALUES (?,?,?,?)",
        (finding_id, rule_id, verdict, comment),
    )
    conn.execute("INSERT OR IGNORE INTO rule_stats (rule_id) VALUES (?)", (rule_id,))
    col = "accepted" if verdict == "accept" else "rejected"
    conn.execute(
        f"UPDATE rule_stats SET {col} = {col} + 1, total = total + 1 WHERE rule_id = ?",
        (rule_id,),
    )
    conn.commit()
    return get_rule_stats(conn, rule_id)


def get_rule_stats(conn: sqlite3.Connection, rule_id: str) -> dict:
    row = conn.execute(
        "SELECT * FROM rule_stats WHERE rule_id = ?", (rule_id,)
    ).fetchone()
    if row is None:
        return {
            "rule_id": rule_id,
            "accepted": 0,
            "rejected": 0,
            "total": 0,
            "precision": None,
        }
    d = dict(row)
    d["precision"] = round(d["accepted"] / d["total"], 3) if d["total"] else None
    return d


def get_all_rule_stats(conn: sqlite3.Connection) -> list[dict]:
    rows = conn.execute("SELECT * FROM rule_stats ORDER BY rule_id").fetchall()
    out = []
    for r in rows:
        d = dict(r)
        d["precision"] = round(d["accepted"] / d["total"], 3) if d["total"] else None
        out.append(d)
    return out


def save_eval_run(conn: sqlite3.Connection, repo: str, metrics: dict) -> int:
    cur = conn.execute(
        "INSERT INTO eval_runs (repo, precision, recall, f1, tp, fp, fn, total_findings)"
        " VALUES (?,?,?,?,?,?,?,?)",
        (
            repo,
            metrics["precision"],
            metrics["recall"],
            metrics["f1"],
            metrics["tp"],
            metrics["fp"],
            metrics["fn"],
            metrics["total_findings"],
        ),
    )
    conn.commit()
    return cur.lastrowid
