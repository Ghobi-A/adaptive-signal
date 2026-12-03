from datetime import date

import pandas as pd
import pytest

from adaptive_signal import run_development
from adaptive_signal.data import hf_development
from adaptive_signal.data.gate import IngestionBlockedError, require_ingestion_approved


@pytest.mark.parametrize("zone", [None, "UTC"])
def test_reader_excludes_outage_and_holdout(tmp_path, zone):
    index = pd.DatetimeIndex(
        ["2024-12-23 09:30", "2026-03-31 15:59", "2026-04-01 09:30"], name="datetime"
    )
    if zone:
        index = index.tz_localize("America/New_York").tz_convert(zone)
    frame = pd.DataFrame({key: [1, 2, 99] for key in hf_development.BAR_COLUMNS}, index=index)
    frame["source"] = "iex"
    frame.to_parquet(tmp_path / "SPY_raw_1min.parquet", row_group_size=1)
    bounds = {"start": date(2024, 1, 1), "end_exclusive": date(2026, 4, 1)}
    bars = hf_development.read_development_bars(tmp_path, "SPY", **bounds)
    assert bars.close.tolist() == [2]
    frame.loc[index[-1], "close"] = 10000
    frame.to_parquet(tmp_path / "SPY_raw_1min.parquet", row_group_size=1)
    changed = hf_development.read_development_bars(tmp_path, "SPY", **bounds)
    assert run_development.bounded_input_sha256(bars) == run_development.bounded_input_sha256(
        changed
    )
    assert run_development.bounded_input_sha256(bars) != run_development.bounded_input_sha256(
        changed.assign(close=3)
    )


def test_reader_rejects_invalid_scope_before_opening_files(tmp_path, monkeypatch):
    def fail(*args, **kwargs):
        pytest.fail("attempted file access outside approved panel or dates")

    monkeypatch.setattr(hf_development.pq, "ParquetFile", fail)
    with pytest.raises(ValueError, match="window"):
        hf_development.read_development_bars(
            tmp_path, "SPY", start=date(2026, 3, 31), end_exclusive=date(2026, 4, 2)
        )
    with pytest.raises(ValueError, match="panel"):
        hf_development.read_development_bars(
            tmp_path, "UNKNOWN", start=date(2026, 3, 30), end_exclusive=date(2026, 4, 1)
        )


def test_development_approval_does_not_open_generic_or_pilot_only_gate(tmp_path):
    require_ingestion_approved(scope="hf_pilot")
    require_ingestion_approved(scope="hf_development")
    with pytest.raises(IngestionBlockedError):
        require_ingestion_approved()
    register = tmp_path / "licensing.md"
    register.write_text("INGESTION_STATUS: HF_PILOT_ONLY\n")
    with pytest.raises(IngestionBlockedError):
        require_ingestion_approved(register, scope="hf_development")


def test_synthetic_parquet_to_aggregate_fold(tmp_path, monkeypatch):
    import numpy as np

    from adaptive_signal.data.hf_pilot import session_grid

    config = {
        "start": date(2026, 2, 19),
        "end_exclusive": date(2026, 4, 1),
        "calendar": "XNYS",
        "naive_timezone": "America/New_York",
        "candidates": {"ETF": ["SPY"]},
    }
    monkeypatch.setattr(run_development, "load_pilot_config", lambda _: config)
    grid = session_grid(config)
    prices = np.exp(grid.minute.to_numpy() * 0.0001) * 100
    frame = pd.DataFrame(
        {
            "open": prices,
            "high": prices,
            "low": prices,
            "close": prices,
            "volume": 1,
            "source": "iex",
        },
        index=grid.index.rename("datetime"),
    )
    frame.to_parquet(tmp_path / "SPY_raw_1min.parquet")
    panel, sessions, manifest = run_development.prepare_panel(tmp_path, sensitivity=False)
    result = run_development.evaluate_fold(panel, sessions, date(2026, 2, 24), date(2026, 4, 1))
    assert result["scheduled_sessions"] == 26
    assert result["scored_rows"] == 26 * (78 - 6 - 6)
    assert result["r2_incremental"] > 0

    assert set(result["interval95_by_block_sessions"]) == {"1", "5", "10", "20"}
    assert manifest["inputs"]["SPY"]["valid_core_minutes"] == len(grid)


def test_preflight_reports_complete_missing_panel(tmp_path):
    with pytest.raises(FileNotFoundError, match=r"Missing 48 of 48.*AAPL.*SPY"):
        run_development.prepare_panel(tmp_path, sensitivity=False)
    with pytest.raises(FileNotFoundError, match=r"Missing 40 of 40.*AAPL.*SPY"):
        run_development.prepare_panel(tmp_path, sensitivity=True)
