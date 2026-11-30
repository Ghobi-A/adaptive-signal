# Decision log

Record every analysis choice, and any later change, **before** seeing its effect on results.

| Date | Decision | Reason | Seen results first? |
|---|---|---|---|
| 2026-11-30 | v1 scope: H1 and H2 only; Zero, Ridge, RLS and LightGBM models | Finish a releasable core before v2 | No |
| 2026-11-30 | H1 is the first reported result, not a gate on H2 | Adaptation may help in specific periods even without aggregate ageing | No |
| 2026-11-30 | RLS is the primary matched-family H2 model; LightGBM is static or periodic only | Clean attribution to adaptation; no artificial online LightGBM | No |
| 2026-11-30 | Bootstrap stored prediction errors (moving blocks of days), not retraining runs; seed sensitivity is separate | Cost, and it isolates evaluation-period uncertainty | No |
| 2026-11-30 | Provisional folds in `configs/splits.toml`; holdout days 1499–1698 | Pending the data audit of the actual date range | No |
| 2026-11-30 | `LABEL_LAG = 1` date_id; no intraday release modelling in v1 | Follows the documented lag files; to be confirmed at ingestion | No |
