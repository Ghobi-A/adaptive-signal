"""Run the approved primary development comparison and emit aggregate JSON."""

import argparse
import hashlib
import json
from datetime import date
from importlib.metadata import version
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa

from adaptive_signal.data.gate import require_ingestion_approved
from adaptive_signal.data.hf_development import (
    DEVELOPMENT_END,
    EXCLUDED_SESSION,
    SENSITIVITY_OMISSIONS,
    raw_export_path,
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


def bounded_input_sha256(bars: pd.DataFrame) -> str:
    """Fingerprint the bounded OHLCV projection without hashing source-file bytes."""
    table = pa.Table.from_pandas(bars, preserve_index=True).replace_schema_metadata(None)
    sink = pa.BufferOutputStream()
    with pa.ipc.new_stream(sink, table.schema) as writer:
        writer.write_table(table)
    return hashlib.sha256(sink.getvalue()).hexdigest()


def prepare_panel(
    input_dir: Path, *, sensitivity: bool
) -> tuple[pd.DataFrame, pd.DatetimeIndex, dict]:
    require_ingestion_approved(scope="hf_development")
    pilot = load_pilot_config(CONFIG)
    tickers = [ticker for group in pilot["candidates"].values() for ticker in group]
    if sensitivity:
        tickers = [ticker for ticker in tickers if ticker not in SENSITIVITY_OMISSIONS]
    missing = [ticker for ticker in tickers if not raw_export_path(input_dir, ticker).is_file()]
    if missing:
        raise FileNotFoundError(
            f"Missing {len(missing)} of {len(tickers)} Raw one-minute Parquet exports "
            f"in {input_dir}: {', '.join(missing)}"
        )

    grid = session_grid({**pilot, "end_exclusive": DEVELOPMENT_END})
    grid = grid.loc[grid.day != pd.Timestamp(EXCLUDED_SESSION)]
    sessions = pd.DatetimeIndex(grid.day.unique())
    bounds = [_clock(minutes.index[[0, -1]]) for _, minutes in grid.groupby("day", sort=True)]
    inputs = {}
    frames = []
    for ticker in tickers:
        bars = read_development_bars(
            input_dir, ticker, start=pilot["start"], end_exclusive=DEVELOPMENT_END
        )
        _, quality, valid = audit_bars(bars, grid)
        inputs[ticker] = {
            "filename": bars.attrs["filename"],
            "bounded_input_sha256": bounded_input_sha256(bars),
            "valid_core_minutes": len(valid),
            "quality_counts": quality,
        }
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
    manifest = {
        "start": pilot["start"].isoformat(),
        "end_exclusive": DEVELOPMENT_END.isoformat(),
        "excluded_session": EXCLUDED_SESSION.isoformat(),
        "fingerprint_format": "Arrow IPC stream of bounded projection",
        "versions": {
            package: version(package) for package in ("pyarrow", "pandas", "exchange-calendars")
        },
        "inputs": inputs,
    }
    return pd.concat(frames, ignore_index=True), sessions, manifest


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
    intervals = {}
    for block_len in (1, 5, 10, 20):
        if block_len <= len(dates):
            draws = block_bootstrap_delta_r2(paired, block_len=block_len, n_boot=4999, seed=17)
            intervals[str(block_len)] = np.quantile(draws, [0.025, 0.975]).tolist()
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
        "interval95_block5": intervals["5"],
        "interval95_by_block_sessions": intervals,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input_dir", type=Path)
    parser.add_argument("--sensitivity", action="store_true")
    parser.add_argument("--provider-revision", help="Provider revision or export identifier")
    parser.add_argument("--retrieved-on", type=date.fromisoformat, help="Export retrieval date")
    args = parser.parse_args()
    try:
        panel, sessions, manifest = prepare_panel(args.input_dir, sensitivity=args.sensitivity)
    except FileNotFoundError as exc:
        parser.exit(status=1, message=f"{exc}\n")
    manifest["provider_revision"] = args.provider_revision
    manifest["retrieved_on"] = args.retrieved_on.isoformat() if args.retrieved_on else None
    ends = (*EVALUATION_STARTS[1:], DEVELOPMENT_END)
    folds = [
        evaluate_fold(panel, sessions, start, end)
        for start, end in zip(EVALUATION_STARTS, ends, strict=True)
    ]
    print(
        json.dumps(
            {"sensitivity": args.sensitivity, "manifest": manifest, "folds": folds}, indent=2
        )
    )


if __name__ == "__main__":
    main()
