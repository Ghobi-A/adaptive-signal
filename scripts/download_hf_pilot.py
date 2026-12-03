"""Download the frozen pilot exports using your own HF account key."""

import argparse
import getpass
import shutil
import sys
import time
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from adaptive_signal.data.gate import require_ingestion_approved
from adaptive_signal.data.pilot_config import CONFIG, load_pilot_config

ROOT = Path(__file__).resolve().parents[1]


def is_parquet(path: Path) -> bool:
    if not path.is_file() or path.stat().st_size < 8:
        return False
    with path.open("rb") as file:
        start = file.read(4)
        file.seek(-4, 2)
        return start == file.read(4) == b"PAR1"


def download(ticker: str, version: str, path: Path, key: str) -> None:
    url = f"https://api.hfdatalibrary.com/v1/bars/{ticker}?version={version}"
    request = Request(url, headers={"X-API-Key": key})
    temporary = path.with_suffix(".part")
    try:
        for attempt in range(3):
            try:
                with urlopen(request, timeout=120) as response, temporary.open("wb") as stream:
                    shutil.copyfileobj(response, stream)
                break
            except HTTPError as error:
                if error.code != 429 or attempt == 2:
                    raise
                retry = error.headers.get("Retry-After", "60")
                time.sleep(max(1, int(retry)) if retry.isdecimal() else 60)
        if not is_parquet(temporary):
            raise ValueError("download failed the Parquet header/footer check")
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "data" / "hf")
    args = parser.parse_args()
    require_ingestion_approved(scope="hf_pilot")
    key = getpass.getpass("HF Data Library API key (input hidden): ").strip()
    if not key:
        parser.error("a key from your verified HF Data Library account is required")
    config = load_pilot_config(CONFIG)
    tickers = [ticker for group in config["candidates"].values() for ticker in group]
    args.output.mkdir(parents=True, exist_ok=True)
    for ticker in tickers:
        for version in ("raw", "clean"):
            path = args.output / f"{ticker}_{version}.parquet"
            if is_parquet(path):
                continue
            try:
                download(ticker, version, path, key)
            except (OSError, ValueError) as error:
                sys.exit(f"{path.name}: {error}")
            print(f"{path.name}: {path.stat().st_size:,} bytes", flush=True)
            time.sleep(1)


if __name__ == "__main__":
    main()
