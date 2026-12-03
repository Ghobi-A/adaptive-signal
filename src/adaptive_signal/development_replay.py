"""Primary matched linear comparison for a prepared development fold."""

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from adaptive_signal.intraday import timed_batches

REFIT_SESSIONS = 20
# The frozen discount has a half-life of 1,440 nonempty release batches.
DISCOUNT = 2 ** (-1 / (REFIT_SESSIONS * 72))
FEATURE_SCALE = np.array([0.001, 0.001, 0.001, 0.00001, 390.0])


@dataclass(frozen=True)
class Forecasts:
    incremental: NDArray[np.float64]
    periodic: NDArray[np.float64]
    frozen: NDArray[np.float64]


def replay_fold(
    features: NDArray[np.float64],
    target: NDArray[np.float64],
    decision: NDArray[np.int64],
    maturity: NDArray[np.int64],
    session: NDArray[np.int64],
    *,
    evaluation_session: int,
) -> Forecasts:
    """Replay complete-feature rows using scheduled session ordinals.

    Pass only one fold's training and evaluation rows. Unavailable labels use
    maturity -1. Session ordinals stay contiguous across scheduled sessions.
    """
    if (
        features.shape != (decision.size, FEATURE_SCALE.size)
        or target.shape != decision.shape
        or session.shape != decision.shape
        or not np.isfinite(features).all()
        or not np.isfinite(target[maturity >= 0]).all()
    ):
        raise ValueError("expected aligned complete-feature rows and finite released labels")

    x = np.column_stack((np.ones(decision.size), features / FEATURE_SCALE))
    ridge = np.eye(x.shape[1])
    gram = np.zeros_like(ridge)
    rhs = np.zeros(x.shape[1])
    output = Forecasts(*(np.full(decision.size, np.nan) for _ in range(3)))
    last_refit_bucket = -1
    for _, decisions, released in timed_batches(decision, maturity):
        if decisions.size:
            day = int(session[decisions[0]])
            if np.any(session[decisions] != day):
                raise ValueError("a clock batch crossed session ordinals")
            if day >= evaluation_session:
                weights = np.linalg.solve(ridge + gram, rhs)
                bucket = (day - evaluation_session) // REFIT_SESSIONS
                if bucket != last_refit_bucket:
                    periodic = weights
                    if last_refit_bucket == -1:
                        frozen = weights
                    last_refit_bucket = bucket
                output.incremental[decisions] = x[decisions] @ weights
                output.periodic[decisions] = x[decisions] @ periodic
                output.frozen[decisions] = x[decisions] @ frozen
        if released.size:
            batch = x[released]
            gram = DISCOUNT * gram + batch.T @ batch
            rhs = DISCOUNT * rhs + batch.T @ target[released]
    return output
