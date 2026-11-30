# Private pilot inputs

Use the HF Data Library's [verified download account](https://hfdatalibrary.com/pages/download) or [authenticated API](https://hfdatalibrary.com/pages/api). Export Raw and Clean **one-minute Parquet** for every ticker in [the pilot config](../configs/hf_pilot.toml). Use files retrieved together after the October 2026 split-only rebuild. Extract portal ZIPs locally and place the provider’s `TICKER_raw_1min.parquet` and `TICKER_clean_1min.parquet` files (or API exports without `_1min`) in `data/hf`. The CLI hashes complete files for provenance and materialises rows only from the 2024 NYSE pilot dates. Give the actual retrieval date.

```sh
uv sync --locked
uv run python -m adaptive_signal.data.hf_pilot data/hf data/hf-quality --retrieved-on YYYY-MM-DD
```

The outputs include `report.md`, `quality.png`, `session_gaps.png`, aggregate CSV tables and a SHA-256 manifest under `data/hf-quality`. Store downloads and generated working results privately. Include approved summaries and attribution at review. Keep credentials out of Git and CI.

[Licensing register](../docs/data_licensing.md) · [Pilot method and status](../docs/hf_data_quality.md).

For large bundles, an alternative is to use the authenticated downloader locally. It prompts for your verified account's API key without echoing it. It verifies each file's Parquet signature, paces requests and can resume in the same output directory.

```sh
uv run python scripts/download_hf_pilot.py
```

If an export is missing, append `--paired-only` to produce results for matched Raw/Clean pairs. The manifest records missing files and leaves the panel gate unresolved.
