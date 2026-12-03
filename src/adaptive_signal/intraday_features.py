"""Pure, in-memory preparation of validated minute bars for one ticker/session."""

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

FEATURE_NAMES = ("return_5m", "return_15m", "return_30m", "variation_30m", "minutes_from_open")


@dataclass(frozen=True)
class SessionRows:
    """Five-minute grid, including rows without a forecast or eventual label."""

    decision: NDArray[np.int64]
    features: NDArray[np.float64]
    observed_minutes: NDArray[np.int64]
    close_age_minutes: NDArray[np.float64]
    target: NDArray[np.float64]
    maturity: NDArray[np.int64]


def prepare_session(
    minute: NDArray[np.int64],
    close: NDArray[np.float64],
    *,
    session_open: int,
    session_close: int,
    terminal_endpoints: bool = False,
) -> SessionRows:
    """Use UTC epoch minutes and prevalidated, unique minute-start bars.

    Each completed bin is available at its right edge. Empty bins stay missing.
    The terminal sensitivity requires both label endpoints to have a print in
    the last minute of their bins. It leaves the feature construction identical.
    """
    duration = session_close - session_open
    if session_open < 0 or duration <= 0 or duration % 5:
        raise ValueError("session must have positive length divisible by five minutes")
    if minute.ndim != 1 or minute.shape != close.shape or minute.dtype.kind not in "iu":
        raise ValueError("minute and close must be equal-length vectors of valid bars")
    if (
        (minute[1:] <= minute[:-1]).any()
        or (minute < session_open).any()
        or (minute >= session_close).any()
        or not np.isfinite(close).all()
        or (close <= 0).any()
    ):
        raise ValueError("expected ordered unique in-session timestamps and positive closes")

    offsets = minute.astype(np.int64) - session_open
    bins = offsets // 5
    size = duration // 5
    decision = session_open + 5 * np.arange(1, size + 1, dtype=np.int64)
    observed = np.bincount(bins, minlength=size)
    prices = np.full(size, np.nan)
    age = np.full(size, np.nan)
    if minute.size:
        last = np.r_[bins[1:] != bins[:-1], True]
        prices[bins[last]] = close[last]
        age[bins[last]] = decision[bins[last]] - minute[last] - 1

    log_close = np.log(prices)
    features = np.full((size, len(FEATURE_NAMES)), np.nan)
    features[:, 4] = decision - session_open
    for column, lag in enumerate((1, 3, 6)):
        if size > lag:
            window = np.lib.stride_tricks.sliding_window_view(log_close, lag + 1)
            valid = np.isfinite(window).all(axis=1)
            features[lag:, column] = np.where(valid, window[:, -1] - window[:, 0], np.nan)
    if size > 6:
        returns = np.diff(log_close)
        features[6:, 3] = (np.lib.stride_tricks.sliding_window_view(returns, 6) ** 2).sum(axis=1)

    target = np.full(size, np.nan)
    maturity = np.full(size, -1, dtype=np.int64)
    if size > 6:
        endpoints = np.where(age == 0, log_close, np.nan) if terminal_endpoints else log_close
        target[:-6] = endpoints[6:] - endpoints[:-6]
        maturity[:-6] = np.where(np.isfinite(target[:-6]), decision[6:], -1)
    return SessionRows(decision, features, observed, age, target, maturity)


def split_masks(
    decision: NDArray[np.int64],
    maturity: NDArray[np.int64],
    *,
    train_start: int,
    evaluation_start: int,
    evaluation_end: int,
) -> tuple[NDArray[np.bool_], NDArray[np.bool_]]:
    """Use half-open clock intervals and purge labels touching either boundary."""
    if not 0 <= train_start < evaluation_start < evaluation_end:
        raise ValueError("expected chronological split boundaries")
    if decision.ndim != 1 or decision.shape != maturity.shape:
        raise ValueError("decision and maturity must be equally sized vectors")
    labelled = maturity != -1
    if (decision < 0).any() or (maturity[labelled] <= decision[labelled]).any():
        raise ValueError("a label must mature strictly after its decision")
    train = labelled & (decision >= train_start) & (maturity < evaluation_start)
    evaluation = labelled & (decision >= evaluation_start) & (maturity < evaluation_end)
    return train, evaluation
