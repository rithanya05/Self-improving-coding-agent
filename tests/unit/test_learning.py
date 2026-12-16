"""Unit: learning loop — precision over feedback rounds."""

from agent_core.storage import connect
from agent_learning import calibrated_confidence, precision_over_rounds, record_feedback


def test_precision_curve(db_path):
    conn = connect(db_path)
    record_feedback(conn, "RULE001", "accept")
    record_feedback(conn, "RULE001", "reject")
    curve = precision_over_rounds(conn)
    assert [c["precision"] for c in curve] == [1.0, 0.5]
    conn.close()


def test_calibration_pulls_confidence_down(db_path):
    conn = connect(db_path)
    assert calibrated_confidence(conn, "RULE001", 0.93) == 0.93
    record_feedback(conn, "RULE001", "accept")
    record_feedback(conn, "RULE001", "reject")
    # precision 0.5 -> 0.93 * 0.75, below the auto-fix threshold
    assert calibrated_confidence(conn, "RULE001", 0.93) < 0.85
    conn.close()
