import unittest

import numpy as np

from adaptive_signal.intraday import timed_batches
from adaptive_signal.intraday_features import prepare_session, split_masks


class IntradayFeaturesTest(unittest.TestCase):
    def test_future_perturbation_preserves_features_and_mature_labels(self):
        minute = np.arange(210)
        close = np.linspace(100, 111, minute.size)
        kwargs = {"session_open": 0, "session_close": 210}
        base = prepare_session(minute, close, **kwargs)
        cut = 65
        # Change both prices and whether a minute exists from the cutoff onwards.
        keep = minute % 2 == 0
        keep[minute < cut] = True
        changed = prepare_session(minute[keep], np.where(minute < cut, close, 500)[keep], **kwargs)
        known = base.decision <= cut
        np.testing.assert_array_equal(base.features[known], changed.features[known])
        np.testing.assert_array_equal(base.observed_minutes[known], changed.observed_minutes[known])
        matured = (base.maturity != -1) & (base.maturity <= cut)
        np.testing.assert_array_equal(base.target[matured], changed.target[matured])
        self.assertNotEqual(base.target[12], changed.target[12])

        def replay_prefix(rows):
            predictions = []
            total = 0.0
            count = 0
            for clock, decisions, labels in timed_batches(rows.decision, rows.maturity):
                if clock > cut:
                    break
                # A simple expanding-mean control exercises the release order.
                predictions.extend([total / max(1, count)] * decisions.size)
                total += rows.target[labels].sum()
                count += labels.size
            return predictions

        np.testing.assert_array_equal(replay_prefix(base), replay_prefix(changed))
        self.assertEqual(base.decision[-1], 210)
        self.assertEqual(base.maturity[-7], 210)
        self.assertTrue(np.isnan(base.target[-6:]).all())

    def test_exact_features_and_scale_invariance(self):
        minute = np.arange(65, dtype=np.int64)
        price = 100 * np.exp(0.001 * minute)
        kwargs = {"session_open": 0, "session_close": 65}
        base = prepare_session(minute, price, **kwargs)
        scaled = prepare_session(minute, price / 4, **kwargs)
        np.testing.assert_allclose(base.features[6], [0.005, 0.015, 0.03, 0.00015, 35])
        np.testing.assert_allclose(base.features, scaled.features, atol=1e-14)
        np.testing.assert_allclose(base.target, scaled.target, atol=1e-14)

    def test_empty_bin_and_terminal_endpoint(self):
        minute = np.array([4, 9, 14, 19, 29, 33])
        close = np.arange(100, 106, dtype=float)
        kwargs = {"session_open": 0, "session_close": 35}
        base = prepare_session(minute, close, **kwargs)
        terminal = prepare_session(minute, close, terminal_endpoints=True, **kwargs)
        self.assertEqual(base.maturity[0], 35)
        self.assertEqual(terminal.maturity[0], -1)
        self.assertEqual(base.close_age_minutes[-1], 1)
        self.assertTrue(np.isnan(base.features[-1, 1:4]).all())
        self.assertEqual(base.observed_minutes[4], 0)
        np.testing.assert_array_equal(base.features, terminal.features)

    def test_duplicate_and_out_of_session_minutes_are_rejected(self):
        for minutes in ([0, 0], [0, 35], [1, 0]):
            with self.subTest(minutes=minutes), self.assertRaises(ValueError):
                prepare_session(np.array(minutes), np.ones(2), session_open=0, session_close=35)

    def test_split_edges_and_simultaneous_release_order(self):
        decisions = np.array([4, 5, 6, 10, 10, 11, 20])
        maturities = np.array([7, 9, 10, 18, -1, 20, 21])
        train, evaluation = split_masks(
            decisions, maturities, train_start=5, evaluation_start=10, evaluation_end=20
        )
        np.testing.assert_array_equal(np.flatnonzero(train), [1])
        np.testing.assert_array_equal(np.flatnonzero(evaluation), [3])
        _, at_boundary, released = next(
            batch for batch in timed_batches(decisions, maturities) if batch[0] == 10
        )
        np.testing.assert_array_equal(at_boundary, [3, 4])
        np.testing.assert_array_equal(released, [2])
