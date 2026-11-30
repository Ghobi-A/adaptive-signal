# HF Data Library quality pilot

**Review gate.** The pilot covers 252 scheduled NYSE sessions in 2024. This period precedes every proposed development evaluation and the confirmatory holdout. The 48-candidate roster and thresholds were fixed before opening the 1-minute exports. The public catalog covers all 48 final candidates. Meta's legacy FB entry was seeded before its ticker change and the catalog has no META entry, so TMUS replaced it before bar access. This is a catalog observation, not a check of ticker identity continuity within the files. [HF catalog](https://api.hfdatalibrary.com/v1/symbols) · [HF ticker list](https://hfdatalibrary.com/pages/tickers) · [Meta ticker announcement](https://investor.atmeta.com/investor-news/press-release-details/2022/Meta-Platforms-Inc.-to-Change-Ticker-Symbol-to-META-on-June-9/default.aspx).

**Audit status.** All 96 required Raw/Clean exports are verified. All 48 frozen candidates passed the Raw screen over 252 scheduled NYSE sessions, covering 11 equity sectors and five ETFs. This is the proposed fixed research universe. The empirical modelling phase remains behind the pilot review gate.

## Observed quality · 48 paired tickers

| Measure | Raw | Clean |
|---|---:|---:|
| Median ticker one-minute coverage | 95.5% | 92.8% |
| Range of ticker one-minute coverage | 83.0–99.6% | 80.5–96.9% |
| Minimum ticker five-minute coverage | 99.3% | 98.6% |
| Maximum ticker 95th-percentile session gap | 7 min | 13 min |
| Largest single within-session gap | 341 min | 342 min |
| Rows after scheduled early closes, excluded | 76 | 53 |
| Duplicate, invalid core, off-minute, backward or non-IEX rows | 0 | 0 |

Every paired ticker had at least one valid print on each of the 252 scheduled sessions. Across both versions, 131,753 valid core minutes appeared only in Raw and zero appeared only in Clean. The largest shared gap was on **23 December 2024**, when the mean Raw gap across tickers hit **87.3%**. The provider documents an incomplete IEX HIST session on that day. June 3 also showed simultaneous gaps (19.9% mean Raw missingness), without an attributed cause here. Keep these gaps explicit and report their effects on forecast and label coverage. [Provider errata](https://hfdatalibrary.com/pages/issues).

All three known split checks (WMT, NVDA, AVGO) showed no large discontinuity in Raw. NVDA and AVGO also passed the same spot check in Clean. WMT Clean lacked a required edge observation. NVDA's cash dividend has observed endpoints in both versions. This check establishes endpoint availability for the dividend, with no inference about the size of its effect.

Across the 47 non-SPY candidates, higher-move SPY sessions had a mean Raw gap rate **0.61 percentage points lower** than other sessions (95% five-session block interval **−1.16 to −0.06 pp**). There were 63 higher-move sessions, 188 other sessions and one unclassified session, 23 December. This comparison describes an association among classifiable 2024 sessions. It leaves the joint effect of market conditions and exchange outages unresolved.

![Daily mean gap rate in the 48-ticker paired audit](assets/hf_session_gaps.png)

[Per-ticker tables and chart](hf_pilot_results.md) · [File provenance and hashes](hf_pilot_manifest.json).

## Frozen quality and liquidity criteria

The screen uses locally validated Raw bars. Every criterion must pass. These cutoffs reflect frequency and support requirements for a five-minute panel. They have no predictive-performance inputs. [Frozen config](../configs/hf_pilot.toml).

| Criterion | Cutoff | Denominator or definition |
|---|---:|---|
| Session coverage | ≥99% | All scheduled core sessions, including empty sessions |
| One-minute coverage | ≥50% | All scheduled core minutes |
| Five-minute coverage | ≥90% | All scheduled core five-minute bins. One or more valid one-minute prints counts as observed. |
| Longest gap within each session | 95th percentile ≤20 min | Consecutive missing minutes within each session, including edges. Higher empirical quantile. |
| Venue activity | Median session IEX dollar-volume proxy ≥$2m | Sum of reported bar close × bar volume within each session. Zero observed activity contributes zero to this sum. |
| Fixed panel | ≥30 names, ≥8 equity sectors, ≥3 ETFs | All Raw passes, up to the 48 candidates |

Venue activity is an IEX coverage screen. Reported volumes cover IEX only. `close × volume` approximates IEX dollar turnover, with possible split-adjustment rounding. Prices represent prints on one exchange. No signed-order-flow, consolidated volume or national liquidity proxies are built.

## Audit definitions

- Calendar uses XNYS core sessions in America/New_York. Open is inclusive and close is exclusive for minute-start timestamps. The denominator adjusts for holidays, DST and 13:00 early closes. Rows after an early close are counted as a data-quality diagnostic and excluded from coverage. Whole-session gaps remain in the denominator. Overnight and weekend minutes never form gaps.
- The provider documents timezone-naive New York timestamps. A timezone-aware file is converted using its zone metadata. Record minute alignment, backward steps, unlocalisable timestamps, closed-session and outside-session rows, duplicate rows, conflicting core minutes, invalid OHLC/volume and source tags. Missing timestamps are included in file-level footer counts when provided because they cannot be assigned a session date.
- Require finite positive OHLC prices with open and close inside the low/high range, positive finite volume, and the IEX source. Collapse exact copies and exclude all records at conflicting core timestamps. Valid observed minutes remain separate from expected minutes. A missing valid observation may reflect no IEX print, an outage, an upstream omission or a local validation exclusion. The audit never forward-fills prices or volumes.
- Compare valid-minute sets in Raw and Clean, reporting both directions. Clean uses a 50-bar centred filter documented by the provider. A valid minute being Raw-only does not establish why Clean excluded it. Raw is the proposed causal replay input. Historical revisions and IEX trade-break handling still limit replay realism.
- Use the 75th percentile of absolute Raw SPY open-to-close log moves to describe higher-move sessions, using the first and last available prices within five minutes of each session edge. Use a strict above-threshold rule and preserve sessions with unavailable endpoints as unclassified. Exclude SPY from the gap comparison. This retrospective market-condition proxy stays outside the model. Compare the same candidate names across both classes. The point estimate is an equal-session difference in the equal-ticker daily gap rate, with contiguous five-session blocks reusing the observed class labels. This describes association within 2024.
- Check issuer-confirmed WMT, NVDA and AVGO split-effective trading sessions against the previous scheduled close and that session's open, both within five minutes of the edge. A ratio outside 0.75–1.25 flags a discontinuity. Review the NVDA cash dividend as a price-return example. These checks can catch a missed large split. They do not validate every factor, exceptional corporate action or all adjustments to volumes. The provider reports split-only OHLC and volume since its October 2026 rebuild and no cash-dividend or spin-off adjustment. Treat returns as price returns.

[Provider methodology](https://hfdatalibrary.com/pages/docs) · [File schema](https://hfdatalibrary.com/pages/ai-prompts) · [Known issues](https://hfdatalibrary.com/pages/issues) · [NYSE core session and early closes](https://www.nyse.com/trade/hours-calendars).

## Reproduction

[Private input setup and run command](../data/README.md). Keep the original archive date and retain the generated manifest alongside the source files. The CLI generates the per-ticker table, session and condition tables, Raw/Clean comparison, corporate-action flags and charts. The licensing register documents attribution and permitted uses. [Licensing register](data_licensing.md).

Data provided for free by IEX. By accessing or using IEX Historical Data, you agree to the [IEX Historical Data Terms of Use](https://www.iex.io/legal/hist-data-terms).
