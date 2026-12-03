# Adaptive Signal

Adaptive Signal is a quantitative ML research benchmark for predictive signal decay and online adaptation under financial distribution shift.

**Status** · Data-quality and methodology case study. The 2024 quality screen cleared 48 of 48 candidates. The timestamp follow-up identifies an incomplete IEX session, and synthetic checks cover causal feature construction and label maturity. Development access is approved. Empirical fitting awaits verified Raw exports. [Development readiness](docs/development_readiness.md).

| Hypothesis | Comparison |
|---|---|
| H1 | Predictive performance of a frozen model as its age increases. |
| H2 | Incremental and periodic updating of the same RLS objective on matched rows. |

[Quality pilot](docs/hf_data_quality.md) · [Data licensing register](docs/data_licensing.md) · [Research protocol](docs/research_protocol.md) · [Synthetic controls](docs/hf_pilot_controls.md)

## Run the checks

```sh
uv sync --locked
uv run ruff check .
uv run ruff format --check .
uv run pytest
uv run python -m adaptive_signal.pilot_controls
```

The pilot CLI reads privately obtained IEX-derived HF Data Library exports and reports quality for the 2024 pilot dates. [Download and run instructions](data/README.md).

Elkassabgi, Ahmed (2026). *HF Data Library: High-Frequency U.S. Equity Data (1-Minute OHLCV)* [Data set]. [Zenodo](https://doi.org/10.5281/zenodo.19501604).

Data provided for free by IEX. By accessing or using IEX Historical Data, you agree to the [IEX Historical Data Terms of Use](https://www.iex.io/legal/hist-data-terms).
