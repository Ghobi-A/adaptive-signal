"""Read approved development bars without materialising holdout rows."""

from datetime import date
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

from adaptive_signal.data.gate import require_ingestion_approved
from adaptive_signal.data.hf_pilot import read_core_window
from adaptive_signal.data.pilot_config import CONFIG, load_pilot_config

DEVELOPMENT_END = date(2026, 4, 1)
EXCLUDED_SESSION = date(2024, 12, 23)
SENSITIVITY_OMISSIONS = frozenset({"AMT", "DUK", "PLD", "O", "SO", "COST", "CAT", "GS"})
BAR_COLUMNS = ("open", "high", "low", "close", "volume", "source")


def raw_export_path(input_dir: Path, ticker: str) -> Path:
    portal = input_dir / f"{ticker}_raw_1min.parquet"
    return portal if portal.is_file() else input_dir / f"{ticker}_raw.parquet"


def read_development_bars(
    input_dir: Path,
    ticker: str,
    *,
    start: date,
    end_exclusive: date,
) -> pd.DataFrame:
    """Read approved Raw OHLCV with fixed panel membership and date limits."""
    require_ingestion_approved(scope="hf_development")
    pilot = load_pilot_config(CONFIG)
    if not pilot["start"] <= start < end_exclusive <= DEVELOPMENT_END:
        raise ValueError("requested dates fall outside the approved development window")
    if ticker not in {ticker for group in pilot["candidates"].values() for ticker in group}:
        raise ValueError("ticker is outside the approved panel")
    path = raw_export_path(input_dir, ticker)
    config = {**pilot, "start": start, "end_exclusive": end_exclusive}
    bars = read_core_window(path, config, pq.ParquetFile(path), BAR_COLUMNS)
    bounded = bars.loc[bars.index.normalize() != pd.Timestamp(EXCLUDED_SESSION, tz=bars.index.tz)]
    bounded.attrs["filename"] = path.name
    return bounded
