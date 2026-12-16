"""agent_storage — production storage (SQLAlchemy + Alembic).

`from agent_storage import make_session_factory, FindingRepository`
is the entry point. Same schema and return shapes as the demo
SQLite storage in agent_core; DATABASE_URL picks the engine.
"""

from .models import (Base, EvalRunRecord, FeedbackRecord, FindingRecord,
                     RuleStatsRecord)
from .repositories import (EvalRepository, FeedbackRepository,
                           FindingRepository, make_session_factory,
                           session_scope)

__all__ = [
    "make_session_factory",
    "session_scope",
    "FindingRepository",
    "FeedbackRepository",
    "EvalRepository",
    "Base",
    "FindingRecord",
    "FeedbackRecord",
    "RuleStatsRecord",
    "EvalRunRecord",
]
