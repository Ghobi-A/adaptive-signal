"""Synthetic financial panels with known ground truth.

Every scenario returns a date x symbol panel shaped like the competition data
(date_id, symbol_id, weight, features, responder). The true coefficients are
returned too, so methods can be validated against a known mechanism. Synthetic
results say nothing about real markets.

Scenarios:
    stationary: fixed coefficients. Adaptation should give no systematic gain.
    gradual:    coefficients rotate slowly. Forgetting may help.
    abrupt:     coefficients jump at a break date. Adaptation should recover faster.
    noise:      no signal. Every model's R2_w should be <= ~0 out of sample.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

import numpy as np
from numpy.typing import NDArray

Scenario = Literal["stationary", "gradual", "abrupt", "noise"]
SCENARIOS: tuple[Scenario, ...] = ("stationary", "gradual", "abrupt", "noise")


@dataclass(frozen=True)
class Panel:
    """Flat, row-ordered panel. Rows are sorted by (date_id, symbol_id)."""

    date_id: NDArray[np.int64]
    symbol_id: NDArray[np.int64]
    weight: NDArray[np.float64]
    features: NDArray[np.float64]
    responder: NDArray[np.float64]
    true_beta: NDArray[np.float64]
    """Shape (n_dates, n_features): the coefficient vector in force on each date."""


def _betas(
    scenario: Scenario, n_dates: int, n_feat: int, rng: np.random.Generator, break_frac: float
) -> NDArray[np.float64]:
    b0 = rng.normal(0, 1, n_feat)
    b0 /= np.linalg.norm(b0)
    if scenario == "noise":
        return np.zeros((n_dates, n_feat))
    if scenario == "stationary":
        return np.tile(b0, (n_dates, 1))
    b1 = rng.normal(0, 1, n_feat)
    b1 -= b1 @ b0 * b0  # orthogonal to b0, so the change is a genuine concept drift
    b1 /= np.linalg.norm(b1)
    if scenario == "gradual":
        theta = np.linspace(0, np.pi / 2, n_dates)[:, None]
        return np.cos(theta) * b0 + np.sin(theta) * b1
    t_break = int(n_dates * break_frac)
    out = np.tile(b0, (n_dates, 1))
    out[t_break:] = b1
    return out


def make_panel(
    scenario: Scenario,
    n_dates: int = 200,
    n_symbols: int = 10,
    n_features: int = 8,
    signal_to_noise: float = 0.05,
    break_frac: float = 0.5,
    seed: int = 0,
) -> Panel:
    """Generate a synthetic panel.

    ``signal_to_noise`` is the variance ratio Var(x @ beta) / Var(noise). The
    default (0.05) gives an oracle R^2 of about 0.05, a deliberately weak signal.
    """
    if scenario not in SCENARIOS:
        raise ValueError(f"unknown scenario {scenario!r}")
    rng = np.random.default_rng(seed)
    betas = _betas(scenario, n_dates, n_features, rng, break_frac)
    n = n_dates * n_symbols
    date_id = np.repeat(np.arange(n_dates, dtype=np.int64), n_symbols)
    symbol_id = np.tile(np.arange(n_symbols, dtype=np.int64), n_dates)
    x = rng.normal(0, 1, (n, n_features))
    signal = np.einsum("ij,ij->i", x, betas[date_id])
    noise = rng.normal(0, np.sqrt(1 / signal_to_noise), n)
    y = np.clip(signal + noise, -5 / np.sqrt(signal_to_noise), 5 / np.sqrt(signal_to_noise))
    w = rng.gamma(2.0, 1.0, n)
    return Panel(date_id, symbol_id, w, x, y, betas)
