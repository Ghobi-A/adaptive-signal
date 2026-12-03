"""Run the approved primary development comparison and emit aggregate JSON."""

import argparse
import json
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from adaptive_signal.data.hf_development import (
    DEVELOPMENT_END,
    EXCLUDED_SESSION,
    SENSITIVITY_OMISSIONS,
    read_development_bars,
)
from adaptive_signal.data.hf_pilot import audit_bars, session_grid
from adaptive_signal.data.pilot_config import CONFIG, load_pilot_config
from adaptive_signal.development_replay import replay_fold
from adaptive_signal.intraday_features import FEATURE_NAMES, prepare_session
from adaptive_signal.metrics import DailySums, block_bootstrap_delta_r2, daily_sums, delta_r2

EVALUATION_STARTS = (date(2025, 1, 1), date(2025, 7, 1), date(2026, 1, 1))


def _clock(stamps: pd.DatetimeIndex) -> np.ndarray:
    return stamps.as_unit("ns").asi8 // 60_000_000_000


def prepare_panel(input_dir: Path, *, sensitivity: bool) -> tuple[pd.DataFrame, pd.DatetimeIndex]:
    pilot = load_pilot_config(CONFIG)
    grid = session_grid({**pilot, "end_exclusive": DEVELOPMENT_END})
    grid = grid.loc[grid.day != pd.Timestamp(EXCLUDED_SESSION)]
    sessions = pd.DatetimeIndex(grid.day.unique())
    bounds = [_clock(minutes.index[[0, -1]]) for _, minutes in grid.groupby("day", sort=True)]
    tickers = [ticker for group in pilot["candidates"].values() for ticker in group]
    if sensitivity:
        tickers = [ticker for ticker in tickers if ticker not in SENSITIVITY_OMISSIONS]

    frames = []
    for ticker in tickers:
        bars = read_development_bars(
            input_dir, ticker, start=pilot["start"], end_exclusive=DEVELOPMENT_END
        )
        _, _, valid = audit_bars(bars, grid)
        close = bars.loc[~bars.index.duplicated(), "close"].reindex(valid)
        clock = _clock(close.index)
        ticker_frames = []
        for ordinal, (start, last) in enumerate(bounds):
            left, right = clock.searchsorted([start, last + 1])
            rows = prepare_session(
                clock[left:right],
                close.iloc[left:right].to_numpy(),
                session_open=int(start),
                session_close=int(last + 1),
            )
            frame = pd.DataFrame(rows.features, columns=FEATURE_NAMES)
            frame["decision"] = rows.decision
            frame["maturity"] = rows.maturity
            frame["target"] = rows.target
            frame["session"] = ordinal
            ticker_frames.append(frame)
        frames.append(pd.concat(ticker_frames, ignore_index=True).assign(ticker=ticker))
    return pd.concat(frames, ignore_index=True), sessions


def evaluate_fold(panel: pd.DataFrame, sessions: pd.DatetimeIndex, start: date, end: date) -> dict:
    first, stop = sessions.searchsorted(pd.to_datetime([start, end]))
    eligible = panel.loc[panel.session < stop]
    rows = eligible.dropna(subset=list(FEATURE_NAMES))
    evaluation = rows.session.to_numpy() >= first
    # Targets cannot cross a session boundary. Both split boundaries are at
    # session boundaries and the reader has already excluded holdout sessions.
    if not ((~evaluation) & rows.target.notna().to_numpy()).any():
        raise ValueError("development fold has no mature training labels")
    forecast = replay_fold(
        rows[list(FEATURE_NAMES)].to_numpy(),
        rows.target.to_numpy(),
        rows.decision.to_numpy(),
        rows.maturity.to_numpy(),
        rows.session.to_numpy(),
        evaluation_session=int(first),
    )
    scored = evaluation & rows.target.notna().to_numpy()
    target = rows.target.to_numpy()[scored]
    weights = np.ones(len(target))
    sums = daily_sums(
        rows.session.to_numpy()[scored],
        target,
        forecast.periodic[scored],
        forecast.incremental[scored],
        weights,
    )
    dates = np.arange(first, stop)
    padded = [
        pd.Series(array, index=sums.dates).reindex(dates, fill_value=0).to_numpy()
        for array in (sums.sse_a, sums.sse_b, sums.energy)
    ]
    paired = DailySums(dates, *padded)
    energy = paired.energy.sum()
    if energy <= 0:
        raise ValueError("development fold has no positive scored target energy")
    interval = block_bootstrap_delta_r2(paired, block_len=5, n_boot=4999, seed=17)
    return {
        "start": start.isoformat(),
        "end_exclusive": end.isoformat(),
        "scheduled_sessions": len(dates),
        "scored_sessions": len(sums.dates),
        "grid_rows": int((eligible.session >= first).sum()),
        "forecast_rows": int(evaluation.sum()),
        "scored_rows": int(scored.sum()),
        "r2_frozen": float(1 - np.sum((target - forecast.frozen[scored]) ** 2) / energy),
        "r2_periodic": float(1 - paired.sse_a.sum() / energy),
        "r2_incremental": float(1 - paired.sse_b.sum() / energy),
        "delta_r2": delta_r2(paired),
        "interval95_block5": np.quantile(interval, [0.025, 0.975]).tolist(),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input_dir", type=Path)
    parser.add_argument("--sensitivity", action="store_true")
    args = parser.parse_args()
    panel, sessions = prepare_panel(args.input_dir, sensitivity=args.sensitivity)
    ends = (*EVALUATION_STARTS[1:], DEVELOPMENT_END)
    folds = [
        evaluate_fold(panel, sessions, start, end)
        for start, end in zip(EVALUATION_STARTS, ends, strict=True)
    ]
    print(json.dumps({"sensitivity": args.sensitivity, "folds": folds}, indent=2))


if __name__ == "__main__":
    main()
