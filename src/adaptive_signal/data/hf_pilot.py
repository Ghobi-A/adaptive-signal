"""Audit HF Data Library Raw/Clean exports within the frozen quality window."""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import date
from pathlib import Path

import exchange_calendars as xc
import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from adaptive_signal.data.gate import require_ingestion_approved
from adaptive_signal.data.pilot_config import CONFIG, load_pilot_config

NY = "America/New_York"
VERSIONS = ("raw", "clean")


def session_grid(config: dict) -> pd.DataFrame:
    schedule = xc.get_calendar(config["calendar"]).schedule
    schedule = schedule.loc[str(config["start"]) : str(config["end_exclusive"])]
    schedule = schedule[schedule.index < pd.Timestamp(config["end_exclusive"])]
    grids = []
    for day, row in schedule.iterrows():
        minutes = pd.date_range(row.open, row.close, freq="min", inclusive="left")
        grids.append(
            pd.DataFrame(
                {"day": day, "minute": np.arange(len(minutes))}, index=minutes.tz_convert(NY)
            )
        )
    return pd.concat(grids)


def read_core_window(
    path: Path, config: dict, parquet: pq.ParquetFile, columns: tuple[str, ...]
) -> pd.DataFrame:
    """Apply bounds in the file's timestamp zone before materialising data."""
    names = {name.lower(): name for name in parquet.schema_arrow.names}
    fields = [names[name] for name in ("datetime", *columns)]
    timestamp_type = parquet.schema_arrow.field(fields[0]).type
    if not pa.types.is_timestamp(timestamp_type):
        raise ValueError(f"{path.name}: expected a Parquet timestamp, got {timestamp_type}")
    bounds = [
        pd.Timestamp(config[name], tz=NY).tz_convert(timestamp_type.tz or config["naive_timezone"])
        for name in ("start", "end_exclusive")
    ]
    if not timestamp_type.tz:
        bounds = [value.tz_localize(None) for value in bounds]
    frame = pq.read_table(
        path, columns=fields, filters=[(fields[0], ">=", bounds[0]), (fields[0], "<", bounds[1])]
    ).to_pandas(ignore_metadata=True)
    frame.columns = frame.columns.str.lower()
    timestamps = pd.DatetimeIndex(frame.pop("datetime"))
    if timestamps.tz is None:
        frame.index = timestamps.tz_localize(
            config["naive_timezone"], ambiguous="NaT", nonexistent="NaT"
        ).tz_convert(NY)
    else:
        frame.index = timestamps.tz_convert(NY)
    return frame


def read_window(path: Path, config: dict) -> tuple[pd.DataFrame, dict]:
    """Read OHLCV for the quality pilot and record file provenance."""
    parquet = pq.ParquetFile(path)
    frame = read_core_window(
        path, config, parquet, ("open", "high", "low", "close", "volume", "source")
    )
    datetime_field = next(name for name in parquet.schema.names if name.lower() == "datetime")
    timestamp_type = parquet.schema_arrow.field(datetime_field).type
    column = parquet.schema.names.index(datetime_field)
    counts = [
        parquet.metadata.row_group(i).column(column).statistics
        for i in range(parquet.num_row_groups)
    ]
    nulls = (
        sum(stat.null_count for stat in counts)
        if all(stat is not None and stat.has_null_count for stat in counts)
        else None
    )
    with path.open("rb") as handle:
        sha256 = hashlib.file_digest(handle, "sha256").hexdigest()
    return frame, {
        "file": path.name,
        "sha256": sha256,
        "timestamp_type": str(timestamp_type),
        "file_timestamp_nulls": nulls,
    }


def audit_bars(
    bars: pd.DataFrame, grid: pd.DataFrame
) -> tuple[pd.DataFrame, dict, pd.DatetimeIndex]:
    """Count observed minutes and distinguish data integrity from absent prints."""
    timestamp = bars.index
    on_minute = timestamp == timestamp.floor("min", ambiguous="NaT", nonexistent="NaT")
    core = timestamp.isin(grid.index)
    local_day = timestamp.normalize().tz_localize(None)
    schedule_day = local_day.isin(grid.day.unique())
    regular_clock = (timestamp.hour * 60 + timestamp.minute >= 570) & (timestamp.hour < 16)
    prices = bars[["open", "high", "low", "close"]]
    iex = bars.source.eq("iex").fillna(False)
    valid = (
        np.isfinite(prices).all(axis=1)
        & prices.gt(0).all(axis=1)
        & prices.ge(bars.low, axis=0).all(axis=1)
        & prices.le(bars.high, axis=0).all(axis=1)
        & np.isfinite(bars.volume)
        & bars.volume.gt(0)
        & iex
    )
    duplicates = timestamp.duplicated(keep=False)
    # Exact duplicate copies add no information. Conflicting copies at a core
    # timestamp are all discarded, independent of file order.
    unique = bars.loc[core].reset_index(names="timestamp").drop_duplicates()
    conflicts = unique.loc[unique.timestamp.duplicated(keep=False), "timestamp"].unique()
    observed = bars.loc[core & valid & ~timestamp.isin(conflicts)]
    observed = observed.loc[~observed.index.duplicated()].sort_index()
    quality = {
        "rows_in_window": len(bars),
        "off_minute_rows": int((~on_minute & timestamp.notna()).sum()),
        "unlocalizable_timestamps": int(timestamp.isna().sum()),
        "backward_timestamp_rows": int((timestamp[1:] < timestamp[:-1]).sum()),
        "rows_on_closed_days": int((timestamp.notna() & ~schedule_day).sum()),
        "outside_0930_1600_rows": int((timestamp.notna() & ~regular_clock).sum()),
        "rows_after_early_close": int((schedule_day & regular_clock & on_minute & ~core).sum()),
        "duplicate_rows": int(duplicates.sum()),
        "conflicting_core_minutes": len(conflicts),
        "invalid_core_rows": int((core & ~valid).sum()),
        "non_iex_rows": int((~iex).sum()),
    }
    days = grid.assign(
        observed=grid.index.isin(observed.index),
        dollars=(observed.close * observed.volume).reindex(grid.index, fill_value=0),
    )
    by_day = days.groupby("day")
    daily = by_day.agg(
        expected=("observed", "size"),
        observed=("observed", "sum"),
        iex_dollars=("dollars", "sum"),
        longest_gap=("observed", longest_gap),
    )
    bins = days.groupby([days.day, days.minute // 5])["observed"].any().groupby(level=0)
    daily["expected_five_minute_bins"] = bins.size()
    daily["observed_five_minute_bins"] = bins.sum()
    daily["first_half_hour_coverage"] = days[days.minute < 30].groupby("day")["observed"].mean()
    closing = days.minute >= by_day.minute.transform("max") - 29
    daily["last_half_hour_coverage"] = days[closing].groupby("day")["observed"].mean()
    daily["gap_rate"] = 1 - daily.observed / daily.expected
    # Event checks and SPY conditions require near-endpoint observations.
    aligned = grid.join(observed[["open", "close"]])
    daily["edge_open"] = aligned[aligned.minute < 5].groupby("day").open.first()
    closing = days.minute >= by_day.minute.transform("max") - 4
    daily["edge_close"] = aligned[closing].groupby("day").close.last()
    return daily, quality, observed.index


def longest_gap(observed: pd.Series) -> int:
    # Sentinels include gaps at the session edges and entirely empty sessions.
    positions = np.flatnonzero(observed)
    return int(np.diff(np.r_[-1, positions, len(observed)]).max() - 1)


def screen(daily: pd.DataFrame, config: dict) -> dict:
    metrics = {
        "session_coverage": float(daily.observed.gt(0).mean()),
        "minute_coverage": float(daily.observed.sum() / daily.expected.sum()),
        "five_minute_coverage": float(
            daily.observed_five_minute_bins.sum() / daily.expected_five_minute_bins.sum()
        ),
        "longest_gap": int(daily.longest_gap.max()),
        "p95_gap": int(daily.longest_gap.quantile(0.95, interpolation="higher")),
        "median_daily_iex_dollars_proxy": float(daily.iex_dollars.median()),
    }
    checks = {
        "session_coverage": metrics["session_coverage"] >= config["min_session_coverage"],
        "minute_coverage": metrics["minute_coverage"] >= config["min_minute_coverage"],
        "five_minute_coverage": metrics["five_minute_coverage"]
        >= config["min_five_minute_coverage"],
        "p95_gap": metrics["p95_gap"] <= config["max_p95_gap_minutes"],
        "median_daily_iex_dollars_proxy": (
            metrics["median_daily_iex_dollars_proxy"]
            >= config["min_median_daily_iex_dollar_volume"]
        ),
    }
    return {
        **metrics,
        "failed_checks": ", ".join(key for key, passed in checks.items() if not passed),
    }


def market_conditions(spy: pd.DataFrame) -> pd.Series:
    move = np.abs(np.log(spy.edge_close / spy.edge_open))
    threshold = move.quantile(0.75)
    labels = np.where(move.isna(), "unclassified", np.where(move > threshold, "high", "other"))
    return pd.Series(labels, index=spy.index, name="spy_session_move")


def condition_effect(daily: pd.DataFrame) -> dict:
    """Compare higher-move and other sessions with whole-session block resampling."""
    panel = daily.groupby(["day", "spy_session_move"]).gap_rate.mean().reset_index()
    gaps = panel.gap_rate.to_numpy()
    high = panel.spy_session_move.eq("high").to_numpy()
    other = panel.spy_session_move.eq("other").to_numpy()
    result = {
        "high_sessions": int(high.sum()),
        "other_sessions": int(other.sum()),
        "unclassified_sessions": int((~(high | other)).sum()),
    }
    if not high.any() or not other.any():
        return result
    result["gap_difference_pp"] = float(100 * (gaps[high].mean() - gaps[other].mean()))
    length = 5
    if len(gaps) < length:
        return result
    rng = np.random.default_rng(351)
    starts = rng.integers(0, len(gaps) - length + 1, size=(1999, -(-len(gaps) // length)))
    samples = (starts[:, :, None] + np.arange(length)).reshape(len(starts), -1)[:, : len(gaps)]
    sampled_high, sampled_other = high[samples], other[samples]
    valid = sampled_high.any(axis=1) & sampled_other.any(axis=1)
    sampled_gaps = gaps[samples[valid]]
    sampled_high, sampled_other = sampled_high[valid], sampled_other[valid]
    if len(sampled_gaps):
        contrasts = 100 * (
            (sampled_gaps * sampled_high).sum(axis=1) / sampled_high.sum(axis=1)
            - (sampled_gaps * sampled_other).sum(axis=1) / sampled_other.sum(axis=1)
        )
        result["interval95_pp"] = [float(q) for q in np.quantile(contrasts, [0.025, 0.975])]
    return result


def event_diagnostics(daily: pd.DataFrame, events: list[dict], ticker: str, version: str) -> list:
    output = []
    for event in events:
        if event["ticker"] != ticker:
            continue
        day = pd.Timestamp(event["date"])
        ratio = (daily.edge_open / daily.edge_close.shift()).get(day, np.nan)
        if pd.isna(ratio):
            result = "missing endpoint"
        elif event["kind"] != "split":
            result = "endpoints present; price return includes distribution effect"
        else:
            result = (
                "review discontinuity" if not 0.75 <= ratio <= 1.25 else "no large discontinuity"
            )
        output.append({**event, "version": version, "result": result})
    return output


def run(
    input_dir: Path, output_dir: Path, retrieved_on: date, *, paired_only: bool = False
) -> None:
    require_ingestion_approved(scope="hf_pilot")
    if retrieved_on < date(2026, 10, 6):
        raise ValueError("use exports from the provider's split-only rebuild (2026-10-06 onward)")
    config = load_pilot_config(CONFIG)
    candidates = {
        ticker: sector for sector, group in config["candidates"].items() for ticker in group
    }
    files = {}
    for ticker in candidates:
        for version in VERSIONS:
            portal = input_dir / f"{ticker}_{version}_1min.parquet"
            api = input_dir / f"{ticker}_{version}.parquet"
            if portal.is_file() and api.is_file():
                raise ValueError(f"two exports for {ticker} {version}; retain one per version")
            files[ticker, version] = portal if portal.is_file() else api
    missing = [path.name for path in files.values() if not path.is_file()]
    unpaired = {ticker for (ticker, _), path in files.items() if not path.is_file()}
    if missing and not paired_only:
        raise FileNotFoundError(
            f"Missing {len(missing)} frozen pilot exports: {', '.join(missing)}"
        )
    files = {pair: path for pair, path in files.items() if pair[0] not in unpaired}
    if not files:
        raise FileNotFoundError("No matched Raw/Clean export pairs")
    grid = session_grid(config)
    summaries, sessions, events, manifest, version_deltas = [], [], [], [], []
    raw_minutes = pd.DatetimeIndex([])
    for (ticker, version), path in files.items():
        bars, provenance = read_window(path, config)
        daily, quality, observed_minutes = audit_bars(bars, grid)
        if version == "raw":
            raw_minutes = observed_minutes
        else:
            version_deltas.append(
                {
                    "ticker": ticker,
                    "raw_only_valid_minutes": len(raw_minutes.difference(observed_minutes)),
                    "clean_only_valid_minutes": len(observed_minutes.difference(raw_minutes)),
                }
            )
        summary = screen(daily, config)
        summaries.append(
            {
                "ticker": ticker,
                "version": version,
                "sector": candidates[ticker],
                **summary,
                **quality,
            }
        )
        events.extend(event_diagnostics(daily, config["events"], ticker, version))
        sessions.append(daily.reset_index().assign(ticker=ticker, version=version))
        manifest.append(provenance)
    report = pd.DataFrame(summaries)
    raw = report[report.version.eq("raw")]
    eligible = raw[raw.failed_checks.eq("")].set_index("ticker")
    daily = pd.concat(sessions, ignore_index=True)
    spy = daily[daily.ticker.eq("SPY") & daily.version.eq("raw")].set_index("day")
    daily = daily.join(market_conditions(spy), on="day").drop(columns=["edge_open", "edge_close"])
    daily["spy_session_move"] = daily.spy_session_move.fillna("unclassified")
    non_spy = daily.loc[~daily.ticker.eq("SPY")]
    condition = non_spy.groupby(["ticker", "version", "spy_session_move"])
    condition = condition.gap_rate.agg(sessions="size", mean_gap_rate="mean").reset_index()
    sector_count = eligible.loc[~eligible.sector.eq("ETF"), "sector"].nunique()
    etf_count = int(eligible.sector.eq("ETF").sum())
    passes = (
        len(eligible) >= config["min_universe"]
        and sector_count >= config["min_equity_sectors"]
        and etf_count >= config["min_etfs"]
    )
    output_dir.mkdir(parents=True, exist_ok=True)
    report.to_csv(output_dir / "ticker_quality.csv", index=False)
    daily.drop(columns="iex_dollars").to_csv(output_dir / "session_quality.csv", index=False)
    condition.to_csv(output_dir / "conditions.csv", index=False)
    pd.DataFrame(version_deltas).to_csv(output_dir / "raw_clean_comparison.csv", index=False)
    pd.DataFrame(events).to_csv(output_dir / "corporate_actions.csv", index=False)
    info = {
        "dataset_doi": "10.5281/zenodo.19501604",
        "provider_retrieval_date": retrieved_on.isoformat(),
        "config_sha256": hashlib.sha256(CONFIG.read_bytes()).hexdigest(),
        "pilot_start": str(config["start"]),
        "pilot_end_exclusive": str(config["end_exclusive"]),
        "scheduled_sessions": int(grid.day.nunique()),
        "files": manifest,
        "passes_universe_size_and_diversity": None if missing else passes,
        "missing_exports": missing,
        "eligible_equity_sectors": sector_count,
        "eligible_etfs": etf_count,
        "raw_gap_by_condition": condition_effect(non_spy[non_spy.version.eq("raw")]),
        "screen_eligible_raw_tickers": sorted(eligible.index),
        "review_pending": True,
    }
    (output_dir / "manifest.json").write_text(json.dumps(info, indent=2) + "\n")
    from adaptive_signal.data.hf_pilot_report import write_report

    write_report(report, daily, condition, info, output_dir)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input_dir", type=Path, help="Folder with provider 1-minute Parquet files")
    parser.add_argument(
        "output_dir", type=Path, help="Folder for aggregate pilot tables and charts"
    )
    parser.add_argument(
        "--retrieved-on", type=date.fromisoformat, required=True, metavar="YYYY-MM-DD"
    )
    parser.add_argument("--paired-only", action="store_true", help="Report on available pairs")
    args = parser.parse_args()
    run(args.input_dir, args.output_dir, args.retrieved_on, paired_only=args.paired_only)


if __name__ == "__main__":
    main()
