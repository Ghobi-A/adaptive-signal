import numpy as np

from adaptive_signal.model_ageing import frozen_weights, matched_losses


def test_snapshot_excludes_label_maturing_at_cutoff():
    x = np.ones((2, 1))
    weights = frozen_weights(
        x, np.array([8.0, 20.0]), np.array([0, 10]), np.array([10, 20]), np.array([10, 11])
    )
    np.testing.assert_allclose(weights.ravel(), [0, 4])


def test_matching_and_averaging_losses_across_snapshots():
    starts = np.arange(0, 51, 10)
    weights = np.arange(6).reshape(-1, 1)
    mask, losses = matched_losses(np.ones((2, 1)), np.zeros(2), np.array([20, 50]), starts, weights)
    np.testing.assert_array_equal(mask, [False, True])
    np.testing.assert_allclose(losses, [[25, 16, (4 + 9) / 2, (0 + 1) / 2]])
