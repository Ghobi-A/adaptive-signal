# Frozen-model ageing on development data

The 26 frozen snapshots were fit every 10 scheduled trading sessions using the original discounted ridge objective. Each snapshot had 60 scheduled follow-up sessions. The matched comparison covers 4 March 2025 through 15 January 2026 and holds the scored ticker-time observations fixed across all four age bands. The same market session can contain forecasts at multiple ages from different training cutoffs. Squared errors are averaged per row within a band before aggregation.

| Panel | Matched rows | Age 1–10 R² | Age 11–20 R² | Age 21–40 R² | Age 41–60 R² | Oldest minus youngest ΔR² | 95% interval, five-session blocks |
|---|---:|---:|---:|---:|---:|---:|---:|
| Primary (48) | 691,545 | −0.00143 | −0.00477 | −0.00659 | −0.01093 | −0.00950 | [−0.02108, +0.00098] |
| Sensitivity (40) | 576,429 | −0.00135 | −0.00459 | −0.00766 | −0.01172 | −0.01037 | [−0.02321, +0.00113] |

R² decreased monotonically with age in both panels, with 220 scored sessions each. Every tested block length yielded an oldest-minus-youngest interval that included zero. The data are consistent with degradation but leave its magnitude and even its sign uncertain. The shared market sessions and overlapping tickers also mean the sensitivity run is not independent corroboration. No half-life was estimated. All four bands underperformed the zero-return reference.

The bounded fingerprints match the corresponding H2 run. H1 estimates relative ageing of frozen forecasts. H2 separately tests incremental versus periodic updating. The results are compatible with older fits performing worse without incremental updating improving predictive accuracy.

Reproduce with `uv run python -m adaptive_signal.model_ageing data/hf` and repeat with `--sensitivity`. [Primary output](hf_model_ageing_primary.json) · [Sensitivity output](hf_model_ageing_sensitivity.json) · [Implementation brief](hf_model_ageing_prompt.md).

Elkassabgi, Ahmed (2026). *HF Data Library: High-Frequency U.S. Equity Data (1-Minute OHLCV)*. [Zenodo](https://doi.org/10.5281/zenodo.19501604).

Data provided for free by IEX. By accessing or using IEX Historical Data, you agree to the [IEX Historical Data Terms of Use](https://www.iex.io/legal/hist-data-terms).
