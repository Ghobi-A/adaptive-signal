"""Leakage tests. No model is eligible for evaluation unless these pass."""

import numpy as np
import pytest

from adaptive_signal.information import SYNTHETIC_DELAY, LabelStore, LeakageError
from adaptive_signal.replay import RunningRidge, replay
from adaptive_signal.synthetic import Panel, make_panel


def _with_responder(p: Panel, y: np.ndarray) -> Panel:
    return Panel(p.step_id, p.symbol_id, p.weight, p.features, y, p.true_beta)


def test_label_not_readable_before_release():
    store = LabelStore({0: np.array([1.0]), 1: np.array([2.0])})
    store.advance(0)
    with pytest.raises(LeakageError):
        store.get(0)  # same-day label
    store.advance(SYNTHETIC_DELAY)
    assert store.get(0)[0] == 1.0
    with pytest.raises(LeakageError):
        store.get(1)


def test_clock_cannot_go_backwards():
    store = LabelStore({})
    store.advance(5)
    with pytest.raises(LeakageError):
        store.advance(4)


def test_changing_future_labels_cannot_change_earlier_predictions():
    p = make_panel("stationary", n_dates=60, seed=3)
    cut = 40
    y2 = p.responder.copy()
    y2[p.step_id >= cut] = 1e6  # corrupt every label from the cut onwards
    a = replay(p, RunningRidge(p.features.shape[1]))
    b = replay(_with_responder(p, y2), RunningRidge(p.features.shape[1]))
    # Predictions up to and including cut + SYNTHETIC_DELAY - 1 cannot have seen corrupted labels.
    safe = p.step_id < cut + SYNTHETIC_DELAY
    np.testing.assert_array_equal(a[safe], b[safe])
    assert not np.array_equal(a[~safe], b[~safe])  # the test is sensitive at all


def test_same_day_label_change_does_not_change_that_days_prediction():
    p = make_panel("stationary", n_dates=30, seed=4)
    for day in (0, 10, 29):
        y2 = p.responder.copy()
        y2[p.step_id == day] *= -50
        a = replay(p, RunningRidge(p.features.shape[1]))
        b = replay(_with_responder(p, y2), RunningRidge(p.features.shape[1]))
        np.testing.assert_array_equal(a[p.step_id <= day], b[p.step_id <= day])


def test_permuted_labels_remove_signal():
    from adaptive_signal.metrics import weighted_zero_mean_r2

    p = make_panel("stationary", n_dates=300, signal_to_noise=0.2, seed=5)
    rng = np.random.default_rng(0)
    permuted = _with_responder(p, rng.permutation(p.responder))
    late = p.step_id >= 100
    real = replay(p, RunningRidge(p.features.shape[1]))
    perm = replay(permuted, RunningRidge(p.features.shape[1]))
    r_real = weighted_zero_mean_r2(p.responder[late], real[late], p.weight[late])
    r_perm = weighted_zero_mean_r2(permuted.responder[late], perm[late], p.weight[late])
    assert r_real > 0.05
    assert r_perm < 0.01
