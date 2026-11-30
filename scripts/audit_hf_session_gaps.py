"""Describe shared missing-minute gaps using Raw timestamps only."""

import argparse
from pathlib import Path

import exchange_calendars as xc
import pandas as pd
import pyarrow.parquet as pq

from adaptive_signal.data.gate import require_ingestion_approved
from adaptive_signal.data.hf_pilot import longest_gap, read_core_window, session_grid
from adaptive_signal.data.pilot_config import CONFIG, load_pilot_config


def timestamp_gaps(input_dir: Path) -> pd.DataFrame:
    require_ingestion_approved(scope="hf_pilot")
    config = load_pilot_config(CONFIG)
    grid = session_grid(config)
    tickers = [ticker for group in config["candidates"].values() for ticker in group]
    rows = []
    for ticker in tickers:
        portal = input_dir / f"{ticker}_raw_1min.parquet"
        path = portal if portal.is_file() else input_dir / f"{ticker}_raw.parquet"
        stamps = read_core_window(path, config, pq.ParquetFile(path), ()).index
        core = grid.assign(observed=grid.index.isin(stamps))
        sessions = core.groupby("day")["observed"].agg(["size", "sum", longest_gap])
        sessions["gap_pct"] = 100 * (1 - sessions["sum"] / sessions["size"])
        rows.append(sessions.assign(ticker=ticker))
    print(f"{config['calendar']} via exchange-calendars {xc.__version__}")
    print(grid.loc["2024-12-23":"2024-12-24"].groupby("day").minute.agg("size").to_string())
    return pd.concat(rows).reset_index()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input_dir", type=Path)
    parser.add_argument("--exclude", type=pd.Timestamp)
    args = parser.parse_args()
    rows = timestamp_gaps(args.input_dir)
    maxima = rows.groupby("ticker").longest_gap.transform("max")
    at_max = rows[rows.longest_gap.eq(maxima)]
    print("Sessions at a ticker's Raw maximum (including ties):")
    print(at_max.groupby("day").ticker.size().sort_values(ascending=False).to_string())
    daily = rows.groupby("day").agg(
        mean_gap_pct=("gap_pct", "mean"), max_gap_min=("longest_gap", "max")
    )
    print(daily.nlargest(5, "max_gap_min").to_string())
    print("All sessions:")
    print(daily.describe(percentiles=[0.50, 0.95, 0.99]).to_string())
    if args.exclude is not None:
        print(f"Without {args.exclude.date()}:")
        print(daily.drop(args.exclude).describe(percentiles=[0.50, 0.95, 0.99]).to_string())


if __name__ == "__main__":
    main()
