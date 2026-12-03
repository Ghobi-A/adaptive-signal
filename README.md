# Adaptive Signal

Adaptive Signal is a quantitative ML research benchmark for predictive signal decay and online adaptation under financial distribution shift.

**Question** · Does updating a forecasting model more often help when the market keeps shifting?

**Headline (development data, holdout locked)** · Across 48 US equities, 311 sessions and 979,798 scored 30-minute return forecasts:

- **H2:** incremental updating trailed periodic refitting in all three development folds. The gap is significant in one fold: 2025 H2 had ΔR² −0.0011, 95% CI [−0.0021, −0.0002]. In 2025 H1 the point estimate is larger (−0.016), but its interval includes zero.
- **Baseline:** every fitted policy had negative out-of-sample R² in every fold, so a zero-return forecast beat them all.
- **H1:** frozen-model R² fell steadily with age, from −0.0014 at 1–10 sessions to −0.0109 at 41–60 sessions. The oldest-minus-youngest interval [−0.021, +0.001] includes zero, so the size of the decay, and even its direction, remains uncertain.

![H2 forest plot and H1 ageing curve](docs/assets/development_results.png)

[H2 development results](docs/hf_development_results.md) · [H1 model-ageing results](docs/hf_model_ageing_results.md) · [Development readiness](docs/development_readiness.md). Regenerate the chart with `uv run python scripts/plot_development_results.py` (it reads aggregate outputs only).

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
