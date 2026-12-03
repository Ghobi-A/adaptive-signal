import numpy as np
import pytest

from adaptive_signal.development_replay import DISCOUNT, replay_fold


def test_matched_policies_predict_before_same_clock_labels_release():
    features = np.zeros((4, 5))
    decision = np.array([0, 30, 35, 10_000])
    maturity = np.array([30, 60, 65, -1])
    sessions = np.array([0, 0, 0, 20])
    target = np.array([2.0, 4.0, 6.0, np.nan])
    result = replay_fold(features, target, decision, maturity, sessions, evaluation_session=0)
    np.testing.assert_array_equal(result.incremental[:2], [0, 0])
    assert result.incremental[2] == pytest.approx(1)
    assert result.periodic[2] == 0
    expected = (2 * DISCOUNT**2 + 4 * DISCOUNT + 6) / (1 + DISCOUNT**2 + DISCOUNT + 1)
    assert result.incremental[3] == pytest.approx(expected)
    assert result.periodic[3] == pytest.approx(expected)
    assert result.frozen[3] == 0
