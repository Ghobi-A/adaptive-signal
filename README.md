# Adaptive Signal

**Evaluating model adaptation when the data changes.** Adaptive Signal is a research study of how predictive models age and when incremental updates help relative to periodic refits.

**Question** · Does updating a forecasting model more often help when the market keeps shifting?

**Headline (development data, holdout locked)** · Across 48 US equities, 311 sessions and 979,798 scored 30-minute return forecasts:

- **H2:** incremental updating trailed periodic refitting in all three development folds. The gap is significant in one fold: 2025 H2 had ΔR² −0.0011, 95% CI [−0.0021, −0.0002]. In 2025 H1 the point estimate is larger (−0.016), but its interval includes zero.
- **Baseline:** every fitted policy had negative out-of-sample R² in every fold, so a zero-return forecast beat them all.
- **H1:** frozen-model R² fell steadily with age, from −0.0014 at 1–10 sessions to −0.0109 at 41–60 sessions. The oldest-minus-youngest interval [−0.021, +0.001] includes zero, so the size of the decay, and even its direction, remains uncertain.

![H2 forest plot and H1 ageing curve](docs/assets/development_results.png)

[H2 development results](docs/hf_development_results.md) · [H1 model-ageing results](docs/hf_model_ageing_results.md) · [Development readiness](docs/development_readiness.md). Regenerate the chart with `uv run python scripts/plot_development_results.py` (it reads aggregate outputs only).

[Portfolio case study](docs/portfolio_case_study.md) · [Data-quality audit](docs/hf_data_quality.md) · [Synthetic results](docs/hf_pilot_controls.md) · [Research protocol](docs/research_protocol.md)

## How the study was built

- **Observed data quality.** Audited 96 Raw and Clean exports across 48 US equities and ETFs and 252 scheduled sessions. Median Raw one-minute coverage was 95.5%. One documented IEX interruption accounted for the longest gap in 47 of 48 tickers.
- **Synthetic evaluation.** Compared incremental and periodic updates to the same discounted least-squares objective on identical forecasts with delayed labels. Across five seeds per scenario, positive 95% intervals occurred in each gradual and abrupt run, and in zero stationary or noise-only runs.

The data audit and synthetic controls came first, and they shaped the empirical design. The development results above use that design. The final holdout is locked.

## Reproduce the empirical runs (authorised data users)

The empirical runs need your own HF Data Library account exports of the Raw one-minute files. The repo contains none, and its terms do not let it redistribute them. Download them yourself under your own account ([download instructions](data/README.md)) into a private `data/hf/` folder. Then run:

```sh
uv run python -m adaptive_signal.run_development data/hf --retrieved-on YYYY-MM-DD   # H2, 48-name panel
uv run python -m adaptive_signal.run_development data/hf --sensitivity               # H2, 40-name panel
uv run python -m adaptive_signal.model_ageing data/hf                                # H1
```

Each command writes aggregate JSON to standard output. Compare its per-ticker fingerprints with those in `docs/hf_development_*.json`. If the provider has revised its daily files since 3 December 2026, the fingerprints will differ. The code cannot reach the holdout period.

## Reproduce the synthetic demo

From a checkout, use Python 3.11–3.13 and uv. The demo runs on generated data and needs no market files or credentials.

```sh
uv sync --locked
uv run --locked python -m adaptive_signal.pilot_controls
```

The command prints 20 CSV rows across four simulated scenarios and five seeds, with frozen-model scores, paired ΔR² and session-block intervals. [Expected results and definitions](docs/hf_pilot_controls.md).

```sh
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked pytest
uv run --locked python scripts/check_portfolio_evidence.py
```

The market-data pilot has a separate input setup and reproducibility record. [Audit instructions](data/README.md) · [File hashes](docs/hf_pilot_manifest.json) · [Licensing register](docs/data_licensing.md) · [Portfolio copy and release review](docs/portfolio_release.md).

## Data attribution

Elkassabgi, Ahmed (2026). *HF Data Library: High-Frequency U.S. Equity Data (1-Minute OHLCV)* [Data set]. Accessed 30 November 2026. [Zenodo](https://doi.org/10.5281/zenodo.19501604) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · [Dataset terms](https://hfdatalibrary.com/pages/terms).

The audit reports aggregate coverage derived from timestamp validation and regular-session alignment. Data provided for free by IEX. By accessing or using IEX Historical Data, you agree to the [IEX Historical Data Terms of Use](https://www.iex.io/legal/hist-data-terms).
