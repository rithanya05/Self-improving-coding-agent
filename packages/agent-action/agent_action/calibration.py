"""agent_action/calibration.py — the calibrated-action decision.

One function, one job: turn a finding's confidence into an action.
Thresholds are the agreed 0.85 / 0.60, passed in so config (or the
nightly eval) can tune them without a code change — the defaults here
are the values from config/dev.yaml.
"""
from __future__ import annotations

AUTO_FIX_THRESHOLD = 0.85
NOTIFY_THRESHOLD = 0.60

ACTIONS = ("auto-fix", "notify", "log")


def action_for(confidence: float,
               auto_fix_threshold: float = AUTO_FIX_THRESHOLD,
               notify_threshold: float = NOTIFY_THRESHOLD) -> str:
    """Route one confidence to its action.

    >= 0.85 -> "auto-fix": open a fix PR.
    0.60-0.84 -> "notify": tell a human, do not touch the code.
    < 0.60 -> "log": silent log only.
    """
    if confidence >= auto_fix_threshold:
        return "auto-fix"
    if confidence >= notify_threshold:
        return "notify"
    return "log"


def is_auto_fixable(confidence: float, verified: bool) -> bool:
    """Proof-of-exploit gate: only reproducible findings qualify for an
    auto-fix PR, however high the confidence. An unverified finding
    falls back to notify, even at 0.99."""
    return verified and action_for(confidence) == "auto-fix"
