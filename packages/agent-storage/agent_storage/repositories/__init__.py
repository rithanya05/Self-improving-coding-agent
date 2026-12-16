"""agent_storage.repositories — data access, one class per table.

The repository pattern keeps SQL out of the graph/API: nodes call
FindingRepository.save(...), never a query. Semantics mirror the
demo functions in agent_core.storage exactly (same return shapes),
so swapping SQLite-demo for SQLAlchemy-production changes the
import, not the callers.

DATABASE_URL decides the engine: sqlite:///agent.db for the demo,
postgresql+psycopg://... in production.
"""

from __future__ import annotations

import os
from contextlib import contextmanager

from agent_core.models import Finding
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from ..models import Base, EvalRunRecord, FeedbackRecord, FindingRecord, RuleStatsRecord

__all__ = [
    "make_session_factory",
    "session_scope",
    "FindingRepository",
    "FeedbackRepository",
    "EvalRepository",
]


def make_session_factory(database_url: str | None = None):
    """Engine + session factory; creates tables if missing (demo).
    In production Alembic owns the schema — create_all is a no-op
    against migrated tables."""
    url = database_url or os.environ.get("DATABASE_URL", "sqlite:///agent.db")
    engine = create_engine(url)
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine, expire_on_commit=False)


@contextmanager
def session_scope(factory):
    session: Session = factory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


class FindingRepository:
    def __init__(self, session: Session):
        self.session = session

    def save(self, finding: Finding, repo: str = "") -> int:
        record = FindingRecord(
            rule_id=finding.rule_id,
            rule_name=finding.rule_name,
            file=finding.file,
            line=finding.line,
            col=finding.col,
            severity=finding.severity,
            confidence=finding.confidence,
            message=finding.message,
            snippet=finding.snippet,
            suggested_fix=finding.suggested_fix,
            action=finding.action,
            status=finding.status,
            llm_provider=finding.llm_provider,
            repo=repo,
        )
        self.session.add(record)
        self.session.flush()
        return record.id

    def list(self, repo: str | None = None, limit: int = 200) -> list[dict]:
        stmt = select(FindingRecord).order_by(FindingRecord.id.desc())
        if repo is not None:
            stmt = stmt.where(FindingRecord.repo == repo)
        rows = self.session.scalars(stmt.limit(limit)).all()
        return [
            {c.name: getattr(r, c.name) for c in FindingRecord.__table__.columns}
            for r in rows
        ]


class FeedbackRepository:
    def __init__(self, session: Session):
        self.session = session

    def record(
        self,
        rule_id: str,
        verdict: str,
        finding_id: int | None = None,
        comment: str = "",
    ) -> dict:
        """Record accept/reject and update per-rule precision stats."""
        if verdict not in ("accept", "reject"):
            raise ValueError(f"verdict must be 'accept' or 'reject', got {verdict!r}")
        self.session.add(
            FeedbackRecord(
                finding_id=finding_id, rule_id=rule_id, verdict=verdict, comment=comment
            )
        )
        stats = self.session.get(RuleStatsRecord, rule_id)
        if stats is None:
            stats = RuleStatsRecord(rule_id=rule_id, accepted=0, rejected=0, total=0)
            self.session.add(stats)
        if verdict == "accept":
            stats.accepted += 1
        else:
            stats.rejected += 1
        stats.total += 1
        self.session.flush()
        return self._stats_dict(stats)

    def rule_stats(self, rule_id: str) -> dict:
        stats = self.session.get(RuleStatsRecord, rule_id)
        if stats is None:
            return {
                "rule_id": rule_id,
                "accepted": 0,
                "rejected": 0,
                "total": 0,
                "precision": None,
            }
        return self._stats_dict(stats)

    def all_rule_stats(self) -> list[dict]:
        rows = self.session.scalars(
            select(RuleStatsRecord).order_by(RuleStatsRecord.rule_id)
        ).all()
        return [self._stats_dict(r) for r in rows]

    @staticmethod
    def _stats_dict(stats: RuleStatsRecord) -> dict:
        return {
            "rule_id": stats.rule_id,
            "accepted": stats.accepted,
            "rejected": stats.rejected,
            "total": stats.total,
            "precision": stats.precision,
        }


class EvalRepository:
    def __init__(self, session: Session):
        self.session = session

    def save_run(self, repo: str, metrics: dict) -> int:
        record = EvalRunRecord(
            repo=repo,
            precision=metrics["precision"],
            recall=metrics["recall"],
            f1=metrics["f1"],
            tp=metrics["tp"],
            fp=metrics["fp"],
            fn=metrics["fn"],
            total_findings=metrics["total_findings"],
        )
        self.session.add(record)
        self.session.flush()
        return record.id

    def latest(self, repo: str | None = None) -> dict | None:
        stmt = select(EvalRunRecord).order_by(EvalRunRecord.id.desc())
        if repo is not None:
            stmt = stmt.where(EvalRunRecord.repo == repo)
        row = self.session.scalars(stmt.limit(1)).first()
        if row is None:
            return None
        return {c.name: getattr(row, c.name) for c in EvalRunRecord.__table__.columns}
