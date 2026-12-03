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

## US equity amendment

The entries above are historical Jane Street design decisions. They do not govern the HF Data Library study.

| Date | Decision | Reason | Seen predictive results first? |
|---|---|---|---|
| 2026-11-30 | Freeze the full 2024 NYSE core-session pilot and the candidate list and quality thresholds in `configs/hf_pilot.toml` before reading any HF Data Library bars | Choose the universe on coverage and venue activity on initial-training dates only | No |
| 2026-11-30 | Select from locally validated Raw bars. Audit Clean as a diagnostic and use no centred filter in replay | The provider's Clean filter uses future bars | No |
| 2026-11-30 | Use 5-minute bins and 30-minute price returns, unit observation weights and exact maturity. Use SPY's retrospective absolute open-to-close return only to describe quality by session conditions | Isolate timing, keep venue volume outside features and inference weights, and keep the quality diagnostic out of replay | No |
| 2026-11-30 | Keep the final empirical holdout locked and validate only with synthetic model comparisons in this PR | Isolate the pilot from the confirmatory study | No |
| 2026-11-30 | Replace META with TMUS after the public symbol inventory check, before any bars are read | The catalog lists legacy FB but lacks META. TMUS preserves communication-services representation without stitching identifiers | No |
| 2026-11-30 | Synthetic controls use seeds 17, 29, 43, 59, 71; 160 sessions with 40 warm-up sessions; 6-slot maturity; a refit every 20 sessions; common discount 0.96 per released batch; 5-session bootstrap blocks | Verify the direction and specificity of the procedure using deliberately identifiable controls, with multiple fixed seeds | No |
| 2026-11-30 | Summarise the median ticker contrast and estimate the average candidate gap-rate difference on higher-move SPY sessions with five-session paired blocks | Keep the condition analysis descriptive, preserve market-day dependence and avoid treating ticker-days as independent | No |
| 2026-11-30 | Propose excluding 2024-12-23 from the future empirical panel and retaining it in the source-quality audit, pending owner sign-off | Timestamp-only review locates the shared maximum on a scheduled full NYSE session with a documented IEX interruption. Report the coverage distribution with and without it. | No |
| 2026-11-30 | Archive the Jane Street split config under `configs/archive/` and retire its runtime loader | The integer-day ranges and token belong to the historical data design. The US equity holdout stays locked. | No |
| 2026-11-30 | Propose the full 48-name panel plus a 41-name sensitivity panel omitting AMT, DUK, PLD, O, SO, COST and CAT, pending owner sign-off | These seven tickers have sub-90% Raw one-minute coverage despite clearing the five-minute screen. Use the same future evaluation design on both panels. | No |
| 2026-11-30 | Retain 2024-06-03 in the proposed panel and flag the nine affected ticker-sessions for review | The synchronized afternoon gap affects a subset of tickers. SPY and other names retain afternoon prints. The cause of this specific gap is unconfirmed. | No |
| 2026-11-30 | Propose a threshold-complete 40-name sensitivity omitting GS in addition to the seven named tickers, pending owner sign-off | The pilot table also puts GS below 90% Raw one-minute coverage (89.05%). Preserve the requested seven-name exclusion as a separately specified sensitivity. | No |
| 2026-12-03 | Interpret 30-minute realised variation as the sum of six squared five-minute log returns. Apply the terminal-minute sensitivity to label endpoints with the features held fixed. | Preserve the proposed forecast information set and isolate endpoint staleness. Implementation verified on synthetic inputs pending review. | No |
| 2026-12-03 | Owner approved development-only Raw ingestion through 31 March 2026, primary 48-name panel, 23 December exclusion and sole 40-name coverage sensitivity. Retain 3 June with nine affected ticker-sessions flagged. | Preserve approved panel coverage and keep final evaluation locked. | No |
| 2026-12-03 | Freeze unit ridge, fixed feature scales, 20-scheduled-session periodic refits and discount of two raised to −1/1440 for primary H2. | Use a matched objective and a roughly 20-session half-life without tuning on evaluation outcomes. | No |
| 2026-12-03 | Implement H1 with 60-session scheduled follow-up windows, shared scored rows across all four age bands and a primary oldest-minus-youngest R² contrast. Use the frozen H2 objective and existing panels. | Compare forecast losses at different ages under the same market conditions and avoid partial snapshot follow-up. | No H1 results. Existing H2 results were available. |
