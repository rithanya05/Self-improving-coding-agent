"""agent_core/feature_flags/flags.py — feature toggles.

One small dataclass, four switches, no other logic. Each flag maps
to one behaviour in the architecture:

- llm: Tier 2 LLM triage on/off (off = deterministic rules only).
- rag: RAG retrieval on/off (off = rules judge on code alone).
- sandbox: Docker sandbox verification on/off (off = compile-only).
- auto_fix: master kill switch for auto-fix PRs (off = notify/log only).

Flags come from AGENT_ENABLE_* environment variables, with defaults
matching dev.yaml. from_dict() exists for the config loader, so the
same flags can later come from YAML instead of env vars.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, fields


@dataclass
class FeatureFlags:
    llm: bool = True
    rag: bool = True
    sandbox: bool = False
    auto_fix: bool = True

    @classmethod
    def from_env(cls, prefix: str = "AGENT_ENABLE_") -> "FeatureFlags":
        """Build flags from the environment, e.g. AGENT_ENABLE_LLM=0."""

        def _bool(name: str, default: bool) -> bool:
            raw = os.environ.get(prefix + name)
            if raw is None:
                return default
            return raw.strip().lower() in ("1", "true", "yes", "on")

        return cls(
            llm=_bool("LLM", True),
            rag=_bool("RAG", True),
            sandbox=_bool("SANDBOX", False),
            auto_fix=_bool("AUTO_FIX", True),
        )

    @classmethod
    def from_dict(cls, values: dict) -> "FeatureFlags":
        """Build flags from a mapping (e.g. the config loader). Unknown
        keys are ignored, so a YAML file can carry extra settings."""
        known = {f.name for f in fields(cls)}
        return cls(**{k: bool(v) for k, v in values.items() if k in known})

    def is_enabled(self, name: str) -> bool:
        """True when the named flag is on; unknown names are off."""
        return bool(getattr(self, name, False))


# The process-wide flags, read once at import from the environment.
FLAGS = FeatureFlags.from_env()
