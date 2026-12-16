"""Unit: calibrated action thresholds + proof-of-exploit gate."""

from agent_action.calibration import action_for, is_auto_fixable


def test_thresholds():
    assert action_for(0.85) == "auto-fix"
    assert action_for(0.84) == "notify"
    assert action_for(0.60) == "notify"
    assert action_for(0.59) == "log"


def test_proof_of_exploit_gate():
    assert is_auto_fixable(0.95, verified=True)
    assert not is_auto_fixable(0.95, verified=False)
    assert not is_auto_fixable(0.70, verified=True)
