"""Synthetic-only intraday controls for the HF pilot review."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from adaptive_signal.intraday import timed_batches
from adaptive_signal.metrics import (
    block_bootstrap_delta_r2,
    daily_sums,
    delta_r2,
    weighted_zero_mean_r2,
)
from adaptive_signal.synthetic import SCENARIOS, make_panel

SEEDS = (17, 29, 43, 59, 71)
WARMUP = 40
REFIT = 20
SESSIONS = 160
SLOTS = 24
DECISIONS = 18
DISCOUNT = 0.96


@dataclass(frozen=True)
class Control:
    scenario: str
    seed: int
    static_early: float
    static_late: float
    delta: float
    lower: float
    upper: float


def evaluate(scenario: str, seed: int) -> Control:
    """Compare identical discounted linear fits with distinct update schedules."""
    panel = make_panel(scenario, SESSIONS * DECISIONS, 10, 3, 1.0, 0.53, seed)
    session, slot = np.divmod(panel.step_id, DECISIONS)
    decision = session * SLOTS + slot
    x = panel.features
    rng = np.random.default_rng(seed + 1000)
    # A shared, serially correlated day shock adds cross-sectional dependence.
    shocks = rng.normal(0, 0.3, SESSIONS)
    for day in range(1, SESSIONS):
        shocks[day] += 0.5 * shocks[day - 1]
    y = panel.responder + shocks[session]
    weights = np.ones_like(y)

    gram = np.zeros((x.shape[1], x.shape[1]))
    rhs = np.zeros(x.shape[1])
    ridge = np.eye(x.shape[1])
    batches = []
    periodic = frozen = np.zeros(x.shape[1])
    pred_online, pred_periodic, pred_static = (np.zeros_like(y) for _ in range(3))
    for clock, decisions, released in timed_batches(decision, decision + 6):
        day, step = divmod(clock, SLOTS)
        if len(decisions) and day >= WARMUP:
            online = np.linalg.solve(gram + ridge, rhs)
            if step == 0 and (day - WARMUP) % REFIT == 0:
                # Refit from the same mature sufficient statistics and decay.
                # A fit to the same information must match the online fit.
                batch_xx, batch_xy = (np.stack(values) for values in zip(*batches, strict=True))
                decay = DISCOUNT ** np.arange(len(batches) - 1, -1, -1)
                periodic = np.linalg.solve(
                    ridge + np.einsum("i,ijk->jk", decay, batch_xx), decay @ batch_xy
                )
                np.testing.assert_allclose(periodic, online, atol=1e-12, rtol=1e-12)
                if day == WARMUP:
                    frozen = periodic
            pred_online[decisions] = x[decisions] @ online
            pred_periodic[decisions] = x[decisions] @ periodic
            pred_static[decisions] = x[decisions] @ frozen
        if len(released):
            xx, xy = x[released].T @ x[released], x[released].T @ y[released]
            gram = DISCOUNT * gram + xx
            rhs = DISCOUNT * rhs + xy
            batches.append((xx, xy))

    seen = session >= WARMUP
    early = seen & (session < WARMUP + REFIT)
    late = session >= SESSIONS - REFIT
    paired = daily_sums(
        session[seen], y[seen], pred_periodic[seen], pred_online[seen], weights[seen]
    )
    interval = block_bootstrap_delta_r2(paired, block_len=5, n_boot=999, seed=seed)
    lower, upper = np.quantile(interval, [0.025, 0.975])
    return Control(
        scenario,
        seed,
        weighted_zero_mean_r2(y[early], pred_static[early], weights[early]),
        weighted_zero_mean_r2(y[late], pred_static[late], weights[late]),
        delta_r2(paired),
        float(lower),
        float(upper),
    )


def main() -> None:
    print("scenario,seed,static_early_r2,static_late_r2,online_minus_periodic_r2,lower95,upper95")
    for scenario in SCENARIOS:
        for seed in SEEDS:
            result = evaluate(scenario, seed)
            print(
                f"{scenario},{seed},{result.static_early:.6f},{result.static_late:.6f},"
                f"{result.delta:.6f},{result.lower:.6f},{result.upper:.6f}"
            )


if __name__ == "__main__":
    main()
