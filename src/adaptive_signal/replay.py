"""Minimal prequential replay: predict first, then learn from released labels.

This is the evaluation loop every adaptation policy runs through. It is kept
deliberately small for v1; checkpointing and latency measurement come in Phase 5.
"""

from __future__ import annotations

from typing import Protocol

import numpy as np
from numpy.typing import NDArray

from adaptive_signal.information import LabelStore
from adaptive_signal.synthetic import Panel


class OnlinePredictor(Protocol):
    """Interface for anything the replay can drive."""

    def predict(self, x: NDArray[np.float64]) -> NDArray[np.float64]: ...

    def update(
        self, x: NDArray[np.float64], y: NDArray[np.float64], w: NDArray[np.float64]
    ) -> None: ...


class RunningRidge:
    """Reference online predictor: weighted ridge on accumulated sufficient stats.

    Used only to exercise the replay and leakage tests. It is not a research model.
    """

    def __init__(self, n_features: int, alpha: float = 1.0) -> None:
        self._xtx = alpha * np.eye(n_features)
        self._xty = np.zeros(n_features)

    def predict(self, x: NDArray[np.float64]) -> NDArray[np.float64]:
        return x @ np.linalg.solve(self._xtx, self._xty)

    def update(
        self, x: NDArray[np.float64], y: NDArray[np.float64], w: NDArray[np.float64]
    ) -> None:
        self._xtx += (x * w[:, None]).T @ x
        self._xty += x.T @ (w * y)


def replay(panel: Panel, model: OnlinePredictor) -> NDArray[np.float64]:
    """Run the prequential loop over ``panel`` and return row-aligned predictions.

    On each date: advance the clock, learn from labels released *now*, then predict
    the current date. Labels are read only through ``LabelStore``, which raises on
    any premature access.
    """
    dates = np.unique(panel.date_id)
    rows = {int(d): np.flatnonzero(panel.date_id == d) for d in dates}
    store = LabelStore({d: panel.responder[r] for d, r in rows.items()})
    preds = np.empty_like(panel.responder)
    for d in dates:
        store.advance(int(d))
        for released in store.newly_released():
            r = rows[released]
            model.update(panel.features[r], store.get(released), panel.weight[r])
        r = rows[int(d)]
        preds[r] = model.predict(panel.features[r])
    return preds
