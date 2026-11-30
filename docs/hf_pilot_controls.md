# Synthetic controls

Synthetic results only. Reproduce with `uv run python -m adaptive_signal.pilot_controls`.

The four controls use the same exact 6-slot maturity rule. A frozen fit is scored in the first and last 20 evaluation sessions. The H2 comparison uses 120 evaluation sessions with identical forecast rows, unit weights and discounted objectives. At periodic refit checkpoints, the implementations agree to numerical precision. Each H2 interval comes from 999 paired bootstrap resamples of five-session blocks. Parameters are fixed for these controls, independent of the future empirical choices.

| Scenario | Median frozen early R² | Median frozen late R² | Median H2 ΔR² | Positive 95% H2 intervals |
|---|---:|---:|---:|---:|

| stationary | +0.474 | +0.464 | +0.0005 | 0/5 |
| gradual | +0.458 | -0.057 | +0.0086 | 5/5 |
| abrupt | +0.466 | -0.520 | +0.1069 | 5/5 |
| noise | -0.003 | -0.001 | +0.0009 | 0/5 |

The rotating and abrupt-change controls show ageing and a positive adaptation interval in all seeds. Stationary and noise-only controls report no positive intervals. One seed produces a negative interval in each of the stationary and noise-only controls. These controls demonstrate behaviour in the specified simulated regimes, with five seeds providing a limited check of false positives.

## Paired H2 estimates by seed

| Scenario | Seed | Incremental minus periodic R² | 95% interval |
|---|---:|---:|---:|
| stationary | 17 | -0.0012 | [-0.0027, +0.0006] |
| stationary | 29 | +0.0011 | [-0.0009, +0.0030] |
| stationary | 43 | +0.0019 | [-0.0005, +0.0048] |
| stationary | 59 | +0.0005 | [-0.0008, +0.0019] |
| stationary | 71 | -0.0018 | [-0.0028, -0.0008] |
| gradual | 17 | +0.0071 | [+0.0038, +0.0106] |
| gradual | 29 | +0.0045 | [+0.0014, +0.0074] |
| gradual | 43 | +0.0086 | [+0.0048, +0.0125] |
| gradual | 59 | +0.0094 | [+0.0040, +0.0148] |
| gradual | 71 | +0.0103 | [+0.0061, +0.0160] |
| abrupt | 17 | +0.0961 | [+0.0105, +0.2136] |
| abrupt | 29 | +0.1086 | [+0.0092, +0.2322] |
| abrupt | 43 | +0.1140 | [+0.0117, +0.2425] |
| abrupt | 59 | +0.1056 | [+0.0116, +0.2175] |
| abrupt | 71 | +0.1069 | [+0.0098, +0.2246] |
| noise | 17 | -0.0026 | [-0.0054, +0.0009] |
| noise | 29 | +0.0021 | [-0.0016, +0.0057] |
| noise | 43 | +0.0032 | [-0.0012, +0.0087] |
| noise | 59 | +0.0009 | [-0.0016, +0.0035] |
| noise | 71 | -0.0036 | [-0.0055, -0.0017] |
