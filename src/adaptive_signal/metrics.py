"""Evaluation metrics.

The competition metric is sample-weighted, zero-mean R^2:

    R2_w = 1 - sum_i w_i (y_i - yhat_i)^2 / sum_i w_i y_i^2

Its reference predictor is zero, not the mean. Predicting zero everywhere scores
exactly 0; negative scores are worse than predicting zero.

Daily R^2 values must not be averaged to recover the overall metric. The overall
metric is a ratio of sums, so all aggregation here works on per-day sums.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import ArrayLike, NDArray


def _as_float(a: ArrayLike) -> NDArray[np.float64]:
    return np.asarray(a, dtype=np.float64)


def weighted_zero_mean_r2(y: ArrayLike, y_hat: ArrayLike, w: ArrayLike) -> float:
    """Return sample-weighted zero-mean R^2.

    Raises:
        ValueError: on shape mismatch, negative or non-finite inputs, or a
            non-positive denominator (the metric is undefined there).
    """
    y_, p_, w_ = _as_float(y), _as_float(y_hat), _as_float(w)
    if not (y_.shape == p_.shape == w_.shape):
        raise ValueError("y, y_hat and w must have the same shape")
    if not (np.isfinite(y_).all() and np.isfinite(p_).all() and np.isfinite(w_).all()):
        raise ValueError("inputs must be finite")
    if (w_ < 0).any():
        raise ValueError("weights must be non-negative")
    denom = float(np.sum(w_ * y_**2))
    if denom <= 0:
        raise ValueError("denominator sum(w * y^2) must be positive")
    return 1.0 - float(np.sum(w_ * (y_ - p_) ** 2)) / denom


@dataclass(frozen=True)
class DailySums:
    """Per-day sufficient statistics for paired comparison of two predictors.

    Attributes:
        dates: sorted unique date ids.
        sse_a: per-day weighted squared error of predictor A.
        sse_b: per-day weighted squared error of predictor B.
        energy: per-day weighted target energy sum(w * y^2), shared by A and B.
    """

    dates: NDArray[np.int64]
    sse_a: NDArray[np.float64]
    sse_b: NDArray[np.float64]
    energy: NDArray[np.float64]


def daily_sums(
    session_id: ArrayLike, y: ArrayLike, pred_a: ArrayLike, pred_b: ArrayLike, w: ArrayLike
) -> DailySums:
    """Collapse row-level predictions of A and B on the same rows into per-day sums."""
    d = np.asarray(session_id, dtype=np.int64)
    y_, a_, b_, w_ = _as_float(y), _as_float(pred_a), _as_float(pred_b), _as_float(w)
    if not (d.shape == y_.shape == a_.shape == b_.shape == w_.shape):
        raise ValueError("all inputs must have the same shape")
    dates, inv = np.unique(d, return_inverse=True)
    n = len(dates)
    return DailySums(
        dates=dates,
        sse_a=np.bincount(inv, w_ * (y_ - a_) ** 2, minlength=n),
        sse_b=np.bincount(inv, w_ * (y_ - b_) ** 2, minlength=n),
        energy=np.bincount(inv, w_ * y_**2, minlength=n),
    )


def delta_r2(s: DailySums, idx: NDArray[np.intp] | None = None) -> float:
    """Return R2_w(B) - R2_w(A) = sum_d D_d / sum_d energy_d.

    D_d = sse_a[d] - sse_b[d] is the paired loss improvement of B over A. ``idx``
    selects (possibly repeated) days, used by the block bootstrap.
    """
    if idx is None:
        idx = np.arange(len(s.dates))
    denom = float(s.energy[idx].sum())
    if denom <= 0:
        raise ValueError("resampled denominator must be positive")
    return float((s.sse_a[idx] - s.sse_b[idx]).sum()) / denom


def block_bootstrap_delta_r2(
    s: DailySums, block_len: int, n_boot: int, seed: int
) -> NDArray[np.float64]:
    """Moving-block bootstrap of delta R^2 over contiguous days of stored errors.

    Days are resampled in contiguous blocks, so dependence within a block is kept.
    All symbols in a day move together, which keeps cross-sectional dependence.
    Only stored prediction errors are resampled: no model is retrained. This
    measures evaluation-period uncertainty only; training-seed sensitivity is a
    separate experiment.
    """
    n = len(s.dates)
    if not 1 <= block_len <= n:
        raise ValueError("block_len must be between 1 and the number of days")
    rng = np.random.default_rng(seed)
    n_blocks = -(-n // block_len)
    starts = rng.integers(0, n - block_len + 1, size=(n_boot, n_blocks))
    offsets = np.arange(block_len)
    out = np.empty(n_boot)
    for b in range(n_boot):
        idx = (starts[b][:, None] + offsets[None, :]).ravel()[:n]
        out[b] = delta_r2(s, idx)
    return out
