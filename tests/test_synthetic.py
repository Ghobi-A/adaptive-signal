import numpy as np
import pytest

from adaptive_signal.metrics import weighted_zero_mean_r2
from adaptive_signal.synthetic import SCENARIOS, make_panel


@pytest.mark.parametrize("scenario", SCENARIOS)
def test_shape_order_and_reproducibility(scenario):
    a = make_panel(scenario, n_dates=20, n_symbols=5, n_features=4, seed=1)
    b = make_panel(scenario, n_dates=20, n_symbols=5, n_features=4, seed=1)
    assert a.features.shape == (100, 4)
    assert a.true_beta.shape == (20, 4)
    assert np.all(np.diff(a.date_id) >= 0)
    assert (a.weight > 0).all()
    np.testing.assert_array_equal(a.responder, b.responder)


def test_noise_has_no_signal_and_stationary_is_constant():
    assert not make_panel("noise", seed=0).true_beta.any()
    beta = make_panel("stationary", seed=0).true_beta
    assert np.allclose(beta, beta[0])


def test_abrupt_break_and_gradual_drift_are_concept_drift():
    ab = make_panel("abrupt", n_dates=100, break_frac=0.5, seed=0).true_beta
    assert np.allclose(ab[:50], ab[0]) and np.allclose(ab[50:], ab[50])
    assert abs(ab[0] @ ab[50]) < 1e-9  # orthogonal: the old model is useless after the break
    gr = make_panel("gradual", n_dates=100, seed=0).true_beta
    assert gr[0] @ gr[-1] == pytest.approx(0, abs=1e-9)
    assert np.allclose(np.linalg.norm(gr, axis=1), 1)


def test_oracle_r2_matches_signal_to_noise():
    p = make_panel("stationary", n_dates=2000, n_symbols=10, signal_to_noise=0.05, seed=2)
    oracle = np.einsum("ij,ij->i", p.features, p.true_beta[p.date_id])
    r2 = weighted_zero_mean_r2(p.responder, oracle, p.weight)
    assert r2 == pytest.approx(0.05 / 1.05, abs=0.01)
