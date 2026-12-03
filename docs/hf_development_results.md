# Adaptive Signal development results

The approved development replay ran on 3 December 2026 on the user-supplied HF Data Library Raw one-minute Parquet export. The 48-name primary panel and 40-name coverage sensitivity used the frozen settings in [development readiness](development_readiness.md) and code at `775a3ba`. The provider revision and original retrieval date were unavailable. The accompanying aggregate JSON retains each ticker's bounded input fingerprint, file name and audit counts.

Training data began on 1 January 2024. Evaluation spans January 2025 through March 2026, with 311 scored sessions on both panels. The input loader excluded 23 December 2024 and bounded all reads to dates before 1 April 2026. The final holdout was not evaluated.

| Panel | Evaluation | Sessions | Scored rows | Frozen R² | Periodic R² | Incremental R² | Incremental − periodic ΔR² | 95% interval, 5-session blocks |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Primary | 2025 H1 | 122 | 386,415 | -0.01096 | -0.00112 | -0.01712 | -0.01600 | [-0.03301, +0.00115] |
| Primary | 2025 H2 | 128 | 400,146 | -0.00309 | -0.00186 | -0.00293 | -0.00107 | [-0.00207, -0.00024] |
| Primary | 2026 Q1 | 61 | 193,237 | -0.00061 | -0.00070 | -0.00138 | -0.00068 | [-0.00324, +0.00114] |
| Sensitivity | 2025 H1 | 122 | 322,056 | -0.01059 | -0.00098 | -0.01769 | -0.01671 | [-0.03457, +0.00135] |
| Sensitivity | 2025 H2 | 128 | 333,573 | -0.00332 | -0.00192 | -0.00305 | -0.00113 | [-0.00212, -0.00029] |
| Sensitivity | 2026 Q1 | 61 | 161,040 | -0.00079 | -0.00093 | -0.00169 | -0.00076 | [-0.00329, +0.00107] |

The primary panel scored 979,798 rows and the sensitivity panel scored 816,669 rows. All fitted policies had negative zero-mean out-of-sample R² in every fold, so a constant zero-return prediction had smaller squared error. Incremental updates trailed periodic refitting in all six panel-fold combinations. For July–December 2025, the paired interval was wholly below zero under every tested block length on both panels. January–March 2026 intervals exclude zero only with the 20-session blocks. January–June 2025 intervals include zero at every tested length despite the largest negative point estimate. Panels share tickers and these intervals are fold-specific, so the two panels are a sensitivity check.

These outcomes address the primary H2 development comparison. One frozen fit per fold provides a baseline. The staggered H1 model-ageing analysis, regime comparisons, terminal-minute endpoint sensitivity and production latency measurements remain separate work. The conclusions apply to this panel, target and update schedule.

Aggregate outputs: [48-name primary](hf_development_primary.json) and [40-name sensitivity](hf_development_sensitivity.json).

Elkassabgi, Ahmed (2026). *HF Data Library: High-Frequency U.S. Equity Data (1-Minute OHLCV)*. [Zenodo](https://doi.org/10.5281/zenodo.19501604). The replay locally audits Raw bars and aggregates them into five-minute features and 30-minute return targets.

Data provided for free by IEX. By accessing or using IEX Historical Data, you agree to the [IEX Historical Data Terms of Use](https://www.iex.io/legal/hist-data-terms).
