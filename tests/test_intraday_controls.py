import numpy as np

from adaptive_signal.intraday import timed_batches
from adaptive_signal.pilot_controls import evaluate


def test_label_releases_at_exact_maturity_even_when_no_decision_exists():
    decisions = np.array([9, 0, 6, 6])
    maturities = np.array([-1, 6, 12, 12])
    batches = [
        (clock, rows.tolist(), labels.tolist())
        for clock, rows, labels in timed_batches(decisions, maturities)
    ]
    assert batches == [(0, [1], []), (6, [2, 3], [1]), (9, [0], []), (12, [], [2, 3])]


def test_precommitted_controls_detect_aging_and_separate_change_from_noise():
    stationary = evaluate("stationary", 17)
    gradual = evaluate("gradual", 17)
    abrupt = evaluate("abrupt", 17)
    noise = evaluate("noise", 17)
    assert abs(stationary.static_early - stationary.static_late) < 0.1
    assert gradual.static_early - gradual.static_late > 0.2
    assert gradual.lower > 0
    assert abrupt.lower > 0
    assert stationary.lower <= 0
    assert noise.lower <= 0
    assert abs(noise.static_late) < 0.025
