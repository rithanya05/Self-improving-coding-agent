"""agent_core/feature_flags — feature toggles for the agent.

Public API: FeatureFlags (the four switches) and FLAGS (the
process-wide instance read from AGENT_ENABLE_* env vars).
"""

from __future__ import annotations

from .flags import FLAGS, FeatureFlags

__all__ = ["FeatureFlags", "FLAGS"]
