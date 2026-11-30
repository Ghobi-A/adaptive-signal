import numpy as np
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from adaptive_signal.metrics import (
    block_bootstrap_delta_r2,
    daily_sums,
    delta_r2,
    weighted_zero_mean_r2,
)


def test_hand_computed_value():
    y, p, w = np.array([1.0, -2.0]), np.array([0.5, -1.0]), np.array([1.0, 2.0])
    # SSE = 1*0.25 + 2*1 = 2.25; energy = 1*1 + 2*4 = 9
    assert weighted_zero_mean_r2(y, p, w) == pytest.approx(1 - 2.25 / 9)


def test_zero_prediction_scores_zero_and_perfect_scores_one():
    rng = np.random.default_rng(0)
    y, w = rng.normal(size=50), rng.uniform(0.1, 2, 50)
    assert weighted_zero_mean_r2(y, np.zeros(50), w) == 0.0
    assert weighted_zero_mean_r2(y, y, w) == 1.0


def test_not_mean_centred():
    # Predicting the mean of a shifted target beats zero; mean-centred R^2 would give 0.
    y = np.full(10, 3.0) + np.linspace(-0.1, 0.1, 10)
    assert weighted_zero_mean_r2(y, np.full(10, y.mean()), np.ones(10)) > 0.99


@pytest.mark.parametrize(
    "bad",
    [
        dict(y=[1.0], p=[1.0, 2.0], w=[1.0]),
        dict(y=[1.0], p=[1.0], w=[-1.0]),
        dict(y=[0.0], p=[1.0], w=[1.0]),
        dict(y=[np.nan], p=[1.0], w=[1.0]),
    ],
)
def test_invalid_inputs_raise(bad):
    with pytest.raises(ValueError):
        weighted_zero_mean_r2(bad["y"], bad["p"], bad["w"])


@settings(max_examples=50, deadline=None)
@given(st.integers(min_value=2, max_value=30), st.integers(min_value=0, max_value=10_000))
def test_delta_equals_difference_of_overall_r2(n_days, seed):
    rng = np.random.default_rng(seed)
    d = np.repeat(np.arange(n_days), 5)
    y = rng.normal(size=d.size) + 0.1
    a, b, w = rng.normal(size=d.size), rng.normal(size=d.size), rng.uniform(0.1, 2, d.size)
    s = daily_sums(d, y, a, b, w)
    expected = weighted_zero_mean_r2(y, b, w) - weighted_zero_mean_r2(y, a, w)
    assert delta_r2(s) == pytest.approx(expected, rel=1e-9, abs=1e-12)


def test_averaging_daily_r2_is_not_the_metric():
    # Day 0 has tiny energy and a bad prediction; averaging daily R^2 overweights it.
    d = np.array([0, 0, 1, 1])
    y = np.array([0.01, -0.01, 10.0, -10.0])
    p = np.array([1.0, -1.0, 10.0, -10.0])
    w = np.ones(4)
    overall = weighted_zero_mean_r2(y, p, w)
    daily = np.mean([weighted_zero_mean_r2(y[d == k], p[d == k], w[d == k]) for k in (0, 1)])
    assert overall > 0.99 and daily < -1000


def test_bootstrap_is_reproducible_and_centred():
    rng = np.random.default_rng(1)
    d = np.repeat(np.arange(100), 4)
    y = rng.normal(size=d.size)
    a, b = y + rng.normal(0, 1, d.size), y + rng.normal(0, 0.9, d.size)
    s = daily_sums(d, y, a, b, np.ones(d.size))
    one = block_bootstrap_delta_r2(s, block_len=10, n_boot=300, seed=7)
    two = block_bootstrap_delta_r2(s, block_len=10, n_boot=300, seed=7)
    np.testing.assert_array_equal(one, two)
    assert abs(np.median(one) - delta_r2(s)) < 0.05


def test_bootstrap_rejects_bad_block_length():
    s = daily_sums([0, 1], [1.0, 1.0], [0.0, 0.0], [1.0, 1.0], [1.0, 1.0])
    with pytest.raises(ValueError):
        block_bootstrap_delta_r2(s, block_len=3, n_boot=10, seed=0)
