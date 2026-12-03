# Research protocol · US equity amendment

**Proposed for pilot review.** The quality screen is frozen in [the pilot config](../configs/hf_pilot.toml). Empirical objectives, features, splits and inference require review before an empirical run. Log amendments before inspecting affected predictions in the [decision log](decision_log.md).

| Hypothesis | Estimand |
|---|---|
| H1 · Model ageing | How out-of-sample zero-mean R² changes with trading sessions elapsed since a frozen fit. |
| H2 · Matched adaptation | Zero-mean R² of incremental RLS minus periodic refitting of the same exponentially discounted linear model, on the same observations and information clock. |

H1 is the first reported result. H2 proceeds regardless of H1. Positive, negative and inconclusive results receive the same reporting and diagnostic checks. The study concerns prediction and adaptation under distribution shift. Trading profitability, reinforcement learning, BOCPD, additional model families, dashboard and manuscript are outside this amendment.

## Data and fixed panel

Screen 48 established US equities and ETFs across 11 equity sectors using only 2024 core sessions and the frozen thresholds. Freeze every qualifying ticker, with a target size of 30–48 names, at least eight equity sectors and at least three ETFs. Publish membership and omissions with the pilot before fitting models. If the panel falls short, stop and review the screen before any performance work. The catalog and the purposive candidate list lack point-in-time membership and can favour present-day survivors. Carry the frozen panel through all phases and report unavailable or delisted names and missing intervals. Inference is conditional on the panel and observed outcomes.

The price and volume fields reflect IEX activity. Data quality and eligibility measure venue-specific coverage, and may vary with exchange routing, market conditions and asset type. Volumes have no role as predictive features, inference weights, market-wide liquidity, or signed order flow. IEX prices can differ from consolidated prices. No market-wide representativeness, execution or profitability claims follow.

## Sampling, features and target

Use validated provider **Raw** 1-minute bars on the NYSE core schedule. Build left-closed bins `[t−5m, t)` stamped with their right edge `t`, retaining coverage/staleness metadata for diagnostics. Use the last observed price inside each bin as its close, so an empty bin stays missing. Use causal OHLC validation, source and timestamp checks, deterministic duplicate handling and the same close rule for both target endpoints. No observations are carried forward. Features proposed for development are backward log returns over 5, 15 and 30 minutes, 30-minute realized variation from 5-minute returns, and minutes since session open. A lookback-dependent feature requires all the consecutive expected bins in its window and stays within its session. Score all models on the same complete, matured rows. Report eligible, forecasted and scored rows by ticker, session and time of day, including missing features and outcomes. Repeat the primary analysis as a sensitivity with both endpoint prices from their terminal one-minute bars.

The target is `log(C[t+30m] / C[t])`, with both bins observed in the same core session. The final bin may end at the session close. Missing endpoints or cross-session horizons produce undefined targets. These are split-adjusted price returns. Cash distributions and spin-offs can affect the price series. Keep overnight returns out of the model. See the [information contract](information_contract.md) for exact availability.

## Chronological design

Dates below are half-open NYSE session ranges. The 2024 quality window can also seed the initial fit. Development uses expanding initial training and three rolling-origin evaluation periods. Session dates, calendar version, guardrails and eligible membership freeze before empirical evaluation.

| Fold | Initial training | Evaluation |
|---|---|---|
| Dev 1 | 2024-01-01 to 2025-01-01 | 2025-01-01 to 2025-07-01 |
| Dev 2 | 2024-01-01 to 2025-07-01 | 2025-07-01 to 2026-01-01 |
| Dev 3 | 2024-01-01 to 2026-01-01 | 2026-01-01 to 2026-04-01 |
| Final locked fold | 2024-01-01 to 2026-04-01 | 2026-04-01 to 2026-10-01 |

At every split boundary, require initial training rows to have both origin and actual maturity strictly before the evaluation boundary. Purge labels whose target window touches or crosses the split. Require evaluation labels to mature within the evaluation window. Same-session horizons already prohibit transit across a session boundary, but test the purge independently at an intraday boundary. The Jane Street split file is retained as [historical documentation](../configs/archive/splits_janestreet.toml). The empirical holdout stays locked pending protocol freeze.

## Model policies and inference

| Family | Policies |
|---|---|
| Zero | Common reference predictor. |
| Ridge | Static and periodic refits. |
| Recursive Least Squares (RLS) | Static, periodic fit of the same discounted objective, and incremental updates. Primary H2 pair. |
| LightGBM | Static and periodic refits. Nonlinear comparator. |

H2 uses the same causal features, ridge penalty, discount schedule, initial state, unit row weights and matched as-of history. Verify that the two implementations agree when fit to the same mature observations. Their update schedule is the planned difference. Discount once per nonempty released timestamp batch, with whole timestamp batches counted together. Select any hyperparameters including the discount, periodic cadence and fixed preprocessing on development only. Freeze them before the confirmatory run.

Use the existing zero-mean R² with unit weights, `1 − Σ(y−ŷ)² / Σy²`. For H2 divide the sum of paired session SSE improvements by the common summed target energy. Resample contiguous trading-session blocks, keeping all observations, symbols and both policies together across each sampled session. Preserve scheduled positions for empty sessions, with zero sufficient statistics. Report session coverage and reject undefined bootstrap denominators. Predeclare a five-session primary block and 1-, 10- and 20-session sensitivity blocks with 4,999 draws. Report the point estimate and 95% percentile interval. Call adaptation beneficial only if the primary interval lies above zero. Intervals describe conditional evaluation-period uncertainty, with seed sensitivity separate. Report forecast and update latency as engineering measures alongside accuracy.

For H1 propose staggered frozen fit cutoffs every 10 scheduled sessions and age buckets 1–10, 11–20, 21–40 and 41–60 trading sessions. Give frozen cutoffs comparable forward windows. For contrasts use overlapping evaluation dates and eligible rows wherever both age groups have forecasts, average within each row and age bucket across eligible snapshots, then aggregate SSE and target energy. Resample whole contiguous evaluation sessions jointly across age groups and frozen snapshots. Report age support, effect sizes and intervals. Estimate a half-life only if the decay is identifiable.

## Controls and gate

The pilot runs only synthetic models. Use known rotating coefficients (gradual ageing), an abrupt coefficient change, stationary coefficients and zero-signal outcomes, with matched periodic/incremental updates, a 30-minute delay, shared session shocks and paired session-block inference. Review variance across seeds, age contrast and whether positive H2 intervals in the clearly identifiable change scenario are accompanied by controls against spurious benefits. See [synthetic results](hf_pilot_controls.md).

Accept the pilot once the signed-in Raw/Clean audit, source manifests, corporate-action flags, cohort coverage and reproducible controls can be reviewed. Full model implementation and empirical fitting begin after that decision. The final confirmatory window remains unopened until the research protocol is frozen.
