import json
import tomllib
from datetime import date

import pandas as pd
import pyarrow.parquet as pq
import pytest

from adaptive_signal.data import hf_pilot
from adaptive_signal.data.gate import IngestionBlockedError, require_ingestion_approved


def config():
    return tomllib.loads(hf_pilot.CONFIG.read_text())


def bars(index):
    return pd.DataFrame(
        {"open": 10.0, "high": 10.0, "low": 10.0, "close": 10.0, "volume": 100, "source": "iex"},
        index=index,
    )


def test_calendar_keeps_core_sessions_and_dst():
    grid = hf_pilot.session_grid(config())
    sizes = grid.groupby("day").size()
    assert len(sizes) == 252
    assert sizes[pd.Timestamp("2024-11-29")] == 210
    assert pd.Timestamp("2024-11-28") not in sizes
    assert grid.loc["2024-03-08"].index[0].tz_convert("UTC").hour == 14
    assert grid.loc["2024-03-11"].index[0].tz_convert("UTC").hour == 13


def test_audit_counts_exact_and_conflicting_duplicates_and_empty_session():
    cfg = config()
    cfg.update(start="2024-11-27", end_exclusive="2024-11-30")
    grid = hf_pilot.session_grid(cfg)
    start = pd.Timestamp("2024-11-29 09:30", tz=hf_pilot.NY)
    frame = bars(
        pd.DatetimeIndex(
            [
                start,
                start,
                start + pd.Timedelta(minutes=2),
                start + pd.Timedelta(minutes=2),
                start + pd.Timedelta(minutes=5),
                start + pd.Timedelta(hours=3, minutes=30),
                start + pd.Timedelta(seconds=30),
            ]
        )
    )
    frame.iloc[3, frame.columns.get_loc("volume")] = 101
    daily, audit, observed = hf_pilot.audit_bars(frame, grid)
    assert len(observed) == 2
    assert audit["duplicate_rows"] == 4
    assert audit["conflicting_core_minutes"] == 1
    assert audit["off_minute_rows"] == 1
    assert audit["rows_after_early_close"] == 1
    assert list(daily.observed) == [0, 2]
    assert list(daily.longest_gap) == [390, 204]
    assert list(daily.observed_five_minute_bins) == [0, 2]
    assert daily.iex_dollars.tolist() == [0, 2000]
    assert hf_pilot.screen(daily, cfg)["session_coverage"] == 0.5


@pytest.mark.parametrize("zone", [None, "UTC"])
def test_parquet_window_handles_portal_timestamps_and_index_metadata(tmp_path, zone):
    index = pd.DatetimeIndex(
        ["2024-11-27 09:30", "2025-01-02 09:30"], tz=hf_pilot.NY, name="datetime"
    ).tz_convert(zone)
    if zone is None:
        index = pd.DatetimeIndex(["2024-11-27 09:30", "2025-01-02 09:30"], name="datetime")
    path = tmp_path / "SPY_raw.parquet"
    bars(index).to_parquet(path)
    frame, provenance = hf_pilot.read_window(path, config())
    assert frame.index.tolist() == [pd.Timestamp("2024-11-27 09:30", tz=hf_pilot.NY)]
    assert provenance["file_timestamp_nulls"] == 0
    assert len(provenance["sha256"]) == 64
    timestamps_only = hf_pilot.read_core_window(path, config(), pq.ParquetFile(path), ())
    assert timestamps_only.columns.empty
    pd.testing.assert_index_equal(timestamps_only.index, frame.index)


def test_end_to_end_reports_aggregate_only(tmp_path, monkeypatch):
    cfg = tmp_path / "hf_pilot.toml"
    cfg.write_text(
        hf_pilot.CONFIG.read_text()
        .split("[candidates]")[0]
        .replace("2024-01-01", "2024-11-27")
        .replace("2025-01-01", "2024-11-30")
        + '[candidates]\n"Information technology" = ["AAPL"]\nETF = ["SPY"]\n'
        + '[[events]]\nticker = "AAPL"\ndate = 2024-11-29\nkind = "split"\n'
    )
    monkeypatch.setattr(hf_pilot, "CONFIG", cfg)
    grid = hf_pilot.session_grid(config())
    index = grid.index.tz_localize(None).rename("datetime")
    frame = bars(index)
    for ticker in ("AAPL", "SPY"):
        for version in ("raw", "clean"):
            suffix = "_1min" if version == "raw" else ""
            frame.to_parquet(tmp_path / f"{ticker}_{version}{suffix}.parquet")
    out = tmp_path / "report"
    hf_pilot.run(tmp_path, out, date(2026, 11, 30))
    manifest = json.loads((out / "manifest.json").read_text())
    assert manifest["scheduled_sessions"] == 2
    assert not manifest["passes_universe_size_and_diversity"]
    assert len(manifest["files"]) == 4
    assert "edge_open" not in pd.read_csv(out / "session_quality.csv")
    assert (out / "quality.png").read_bytes().startswith(b"\x89PNG")
    assert (out / "session_gaps.png").read_bytes().startswith(b"\x89PNG")
    events = pd.read_csv(out / "corporate_actions.csv")
    assert events.result.tolist() == ["no large discontinuity", "no large discontinuity"]

    (tmp_path / "SPY_raw_1min.parquet").unlink()
    with pytest.raises(FileNotFoundError, match=r"SPY_raw.parquet"):
        hf_pilot.run(tmp_path, out, date(2026, 11, 30))
    hf_pilot.run(tmp_path, out, date(2026, 11, 30), paired_only=True)
    partial = json.loads((out / "manifest.json").read_text())
    assert partial["passes_universe_size_and_diversity"] is None
    assert partial["missing_exports"] == ["SPY_raw.parquet"]
    assert partial["raw_gap_by_condition"] == {
        "high_sessions": 0,
        "other_sessions": 0,
        "unclassified_sessions": 2,
    }


def test_scoped_approval_does_not_unlock_general_ingestion():
    require_ingestion_approved(scope="hf_pilot")
    with pytest.raises(IngestionBlockedError):
        require_ingestion_approved()


def test_condition_effect_resamples_paired_market_sessions():
    day = pd.date_range("2024-01-01", periods=10)
    daily = pd.DataFrame(
        {"day": day, "spy_session_move": ["high", "other"] * 5, "gap_rate": [0.4, 0.2] * 5}
    )
    result = hf_pilot.condition_effect(pd.concat([daily, daily]))
    assert result["high_sessions"] == result["other_sessions"] == 5
    assert result["gap_difference_pp"] == pytest.approx(20)
    assert result["interval95_pp"] == pytest.approx([20, 20])
