"""Score staggered frozen fits on matched observations in development only."""

import argparse
import json
from pathlib import Path

import numpy as np

from adaptive_signal.development_replay import DISCOUNT, FEATURE_SCALE
from adaptive_signal.intraday import timed_batches
from adaptive_signal.intraday_features import FEATURE_NAMES
from adaptive_signal.metrics import DailySums, block_bootstrap_delta_r2, delta_r2
from adaptive_signal.run_development import EVALUATION_STARTS, prepare_panel

AGE_BANDS = ((1, 10), (11, 20), (21, 40), (41, 60))


def frozen_weights(x, target, decision, maturity, cutoffs):
    """Capture each initial state before any releases at the cutoff clock."""
    ridge = np.eye(x.shape[1])
    gram = np.zeros_like(ridge)
    rhs = np.zeros(x.shape[1])
    snapshots = []
    for clock, _, released in timed_batches(decision, maturity):
        while len(snapshots) < len(cutoffs) and cutoffs[len(snapshots)] <= clock:
            snapshots.append(np.linalg.solve(gram + ridge, rhs))
        if len(snapshots) == len(cutoffs):
            return np.array(snapshots)
        if released.size:
            batch = x[released]
            gram = DISCOUNT * gram + batch.T @ batch
            rhs = DISCOUNT * rhs + batch.T @ target[released]
    raise ValueError("snapshot cutoff follows replay clock")


def matched_losses(x, target, sessions, snapshot_sessions, snapshots):
    """Average squared errors within each row and age band."""
    sums = np.zeros((len(x), len(AGE_BANDS)))
    counts = np.zeros_like(sums, dtype=np.int64)
    for start, weights in zip(snapshot_sessions, snapshots, strict=True):
        for i, (lo, hi) in enumerate(AGE_BANDS):
            left, right = sessions.searchsorted([start + lo - 1, start + hi])
            losses = (target[left:right] - x[left:right] @ weights) ** 2
            sums[left:right, i] += losses
            counts[left:right, i] += 1
    matched = (counts > 0).all(axis=1)
    return matched, sums[matched] / counts[matched]


def analyze(panel, calendar):
    labelled = panel.dropna(subset=[*FEATURE_NAMES, "target"]).sort_values("session")
    x = np.column_stack((np.ones(len(labelled)), labelled[list(FEATURE_NAMES)] / FEATURE_SCALE))
    y = labelled.target.to_numpy()
    day = labelled.session.to_numpy()
    first = int(calendar.searchsorted(EVALUATION_STARTS[0].isoformat()))
    starts = np.arange(first, len(calendar) - 59, 10)
    if not starts.size:
        raise ValueError("no snapshot has 60 scheduled follow-up sessions")
    # New York midnight precedes every decision and maturity of its session.
    cutoffs = calendar[starts].tz_localize("America/New_York").as_unit("ns").asi8 // 60_000_000_000
    decision = labelled.decision.to_numpy()
    weights = frozen_weights(x, y, decision, labelled.maturity.to_numpy(), cutoffs)
    matched, losses = matched_losses(x, y, day, starts, weights)
    scored = day[matched]
    if not scored.size:
        raise ValueError("age bands have no shared scored rows")
    # Include empty scheduled positions inside the matched calendar interval.
    dates = np.arange(starts[0] + AGE_BANDS[-1][0] - 1, starts[-1] + AGE_BANDS[0][1])
    positions = scored - dates[0]
    sse = [np.bincount(positions, weights=band, minlength=len(dates)) for band in losses.T]
    energy = np.bincount(positions, weights=y[matched] ** 2, minlength=len(dates))
    paired = DailySums(dates, sse[0], sse[-1], energy)
    intervals = {}
    for block in (1, 5, 10, 20):
        draws = block_bootstrap_delta_r2(paired, block, 4999, 17)
        intervals[str(block)] = np.quantile(draws, [0.025, 0.975]).tolist()
    return {
        "snapshot_count": len(starts),
        "snapshot_cutoffs": calendar[starts].strftime("%Y-%m-%d").tolist(),
        "matched_start": calendar[dates[0]].date().isoformat(),
        "matched_end": calendar[dates[-1]].date().isoformat(),
        "scored_sessions": len(np.unique(scored)),
        "scored_rows": len(scored),
        "r2_by_age": {
            f"{lo}-{hi}": float(1 - band.sum() / energy.sum())
            for (lo, hi), band in zip(AGE_BANDS, sse, strict=True)
        },
        "delta_r2_oldest_minus_youngest": delta_r2(paired),
        "interval95_by_block_sessions": intervals,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input_dir", type=Path)
    parser.add_argument("--sensitivity", action="store_true")
    args = parser.parse_args()
    panel, calendar, manifest = prepare_panel(args.input_dir, sensitivity=args.sensitivity)
    result = analyze(panel, calendar)
    result["bounded_input_sha256"] = {
        ticker: entry["bounded_input_sha256"] for ticker, entry in manifest["inputs"].items()
    }
    result["calendar_version"] = manifest["versions"]["exchange-calendars"]
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
