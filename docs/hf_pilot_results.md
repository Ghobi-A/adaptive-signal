# HF Data Library data-quality pilot

Exports retrieved 2026-11-30. Audit covers 252 scheduled sessions.

Raw screen: **48/48** eligible. Panel size and diversity pass: **True**. Review remains pending.

Eligible tickers: AAPL, AMD, AMT, AMZN, AVGO, BA, BAC, CAT, CMCSA, COP, COST, CVX, DIS, DOW, DUK, FCX, GE, GOOGL, GS, HD, IWM, JNJ, JPM, KO, LLY, MCD, MSFT, NEE, NEM, NFLX, NVDA, O, PFE, PG, PLD, QQQ, SLB, SO, SPY, TMUS, TSLA, UNH, UPS, WFC, WMT, XLE, XLF, XOM

![Ticker coverage and session-condition gap differences](assets/hf_ticker_quality.png)

![Mean gap rate across audited tickers by session](assets/hf_session_gaps.png)

| Ticker | Sector | Raw gap | Clean gap | Raw max gap (min) | Raw screen failures |
|---|---|---:|---:|---:|---|
| SPY | ETF | 0.4% | 3.1% | 146 | None |
| AAPL | Information technology | 0.4% | 3.5% | 146 | None |
| NVDA | Information technology | 0.5% | 3.4% | 337 | None |
| AMZN | Consumer discretionary | 0.5% | 3.5% | 337 | None |
| TSLA | Consumer discretionary | 0.5% | 3.3% | 337 | None |
| AMD | Information technology | 0.7% | 3.7% | 337 | None |
| MSFT | Information technology | 0.8% | 3.6% | 337 | None |
| GOOGL | Communication services | 0.9% | 3.9% | 337 | None |
| BAC | Financials | 1.6% | 4.6% | 232 | None |
| WFC | Financials | 1.8% | 4.5% | 337 | None |
| XOM | Energy | 2.0% | 4.7% | 337 | None |
| WMT | Consumer staples | 2.0% | 4.9% | 337 | None |
| IWM | ETF | 2.1% | 4.7% | 337 | None |
| KO | Consumer staples | 2.1% | 4.9% | 338 | None |
| CMCSA | Communication services | 2.2% | 5.0% | 337 | None |
| QQQ | ETF | 2.2% | 5.0% | 337 | None |
| SLB | Energy | 2.4% | 5.3% | 337 | None |
| PFE | Health care | 2.6% | 5.9% | 338 | None |
| FCX | Materials | 2.9% | 5.7% | 337 | None |
| NEE | Utilities | 3.0% | 5.7% | 338 | None |
| AVGO | Information technology | 3.3% | 6.3% | 337 | None |
| XLE | ETF | 3.4% | 6.1% | 337 | None |
| DIS | Communication services | 3.5% | 6.3% | 337 | None |
| JPM | Financials | 4.0% | 6.8% | 337 | None |
| CVX | Energy | 4.9% | 7.7% | 337 | None |
| NEM | Materials | 5.0% | 7.9% | 341 | None |
| XLF | ETF | 5.0% | 7.6% | 338 | None |
| JNJ | Health care | 5.2% | 8.1% | 337 | None |
| UNH | Health care | 5.6% | 8.6% | 338 | None |
| PG | Consumer staples | 5.6% | 8.7% | 337 | None |
| BA | Industrials | 6.3% | 9.1% | 337 | None |
| COP | Energy | 6.5% | 9.4% | 338 | None |
| HD | Consumer discretionary | 6.7% | 9.3% | 338 | None |
| NFLX | Communication services | 6.9% | 9.8% | 337 | None |
| TMUS | Communication services | 7.2% | 10.0% | 337 | None |
| GE | Industrials | 7.2% | 10.3% | 337 | None |
| LLY | Health care | 7.9% | 10.9% | 338 | None |
| DOW | Materials | 8.5% | 11.1% | 337 | None |
| MCD | Consumer discretionary | 8.9% | 11.6% | 337 | None |
| UPS | Industrials | 9.7% | 12.3% | 337 | None |
| GS | Financials | 10.9% | 13.7% | 337 | None |
| CAT | Industrials | 11.3% | 13.7% | 337 | None |
| SO | Utilities | 12.3% | 14.8% | 338 | None |
| COST | Consumer staples | 12.5% | 15.1% | 339 | None |
| O | Real estate | 12.8% | 15.6% | 338 | None |
| PLD | Real estate | 13.2% | 15.9% | 339 | None |
| DUK | Utilities | 14.6% | 16.9% | 337 | None |
| AMT | Real estate | 17.0% | 19.5% | 338 | None |

Across the panel excluding SPY, the Raw gap rate on 63 higher-move days differs from 188 other days by -0.61 percentage points (95% session-block interval -1.16 to -0.06). 1 sessions are unclassified.

Across 47 non-SPY tickers with both session groups, the median Raw high-minus-other difference is -0.6 percentage points (range -1.7 to +0.1). These are descriptive within-ticker differences conditional on observed SPY endpoints.

[Methods and findings](hf_data_quality.md) · [File provenance and hashes](hf_pilot_manifest.json).

Elkassabgi, Ahmed (2026). *HF Data Library: High-Frequency U.S. Equity Data (1-Minute OHLCV)* [Data set]. [Zenodo](https://doi.org/10.5281/zenodo.19501604). Provider bars were locally validated and aggregated into quality statistics. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · [HF Data Library terms](https://hfdatalibrary.com/pages/terms).

Data provided for free by IEX. By accessing or using IEX Historical Data, you agree to the [IEX Historical Data Terms of Use](https://www.iex.io/legal/hist-data-terms).

## Frozen Raw screen details

| Ticker | Session coverage | 1-min coverage | 5-min coverage | P95 longest gap (min) | Median IEX dollar-volume proxy |
|---|---:|---:|---:|---:|---:|
| AAPL | 100.0% | 99.6% | 99.7% | 1 | USD 168.2m |
| AMD | 100.0% | 99.3% | 99.7% | 2 | USD 82.2m |
| AMT | 100.0% | 83.0% | 99.3% | 7 | USD 15.7m |
| AMZN | 100.0% | 99.5% | 99.7% | 1 | USD 120.9m |
| AVGO | 100.0% | 96.7% | 99.7% | 4 | USD 105.9m |
| BA | 100.0% | 93.7% | 99.4% | 4 | USD 31.7m |
| BAC | 100.0% | 98.4% | 99.4% | 2 | USD 36.8m |
| CAT | 100.0% | 88.7% | 99.4% | 5 | USD 25.7m |
| CMCSA | 100.0% | 97.8% | 99.7% | 2 | USD 21.3m |
| COP | 100.0% | 93.5% | 99.4% | 4 | USD 16.5m |
| COST | 100.0% | 87.5% | 99.6% | 5 | USD 39.4m |
| CVX | 100.0% | 95.1% | 99.4% | 4 | USD 23.0m |
| DIS | 100.0% | 96.5% | 99.4% | 3 | USD 23.7m |
| DOW | 100.0% | 91.5% | 99.4% | 5 | USD 7.9m |
| DUK | 100.0% | 85.4% | 99.3% | 6 | USD 8.8m |
| FCX | 100.0% | 97.1% | 99.7% | 3 | USD 15.9m |
| GE | 100.0% | 92.8% | 99.6% | 4 | USD 26.5m |
| GOOGL | 100.0% | 99.1% | 99.7% | 2 | USD 86.3m |
| GS | 100.0% | 89.1% | 99.6% | 5 | USD 30.3m |
| HD | 100.0% | 93.3% | 99.7% | 4 | USD 39.5m |
| IWM | 100.0% | 97.9% | 99.7% | 3 | USD 103.4m |
| JNJ | 100.0% | 94.8% | 99.7% | 4 | USD 22.9m |
| JPM | 100.0% | 96.0% | 99.6% | 3 | USD 32.8m |
| KO | 100.0% | 97.9% | 99.7% | 2 | USD 20.7m |
| LLY | 100.0% | 92.1% | 99.6% | 4 | USD 67.3m |
| MCD | 100.0% | 91.1% | 99.6% | 4 | USD 26.8m |
| MSFT | 100.0% | 99.2% | 99.7% | 2 | USD 141.4m |
| NEE | 100.0% | 97.0% | 99.7% | 3 | USD 19.5m |
| NEM | 100.0% | 95.0% | 99.6% | 3 | USD 9.9m |
| NFLX | 100.0% | 93.1% | 99.7% | 4 | USD 59.0m |
| NVDA | 100.0% | 99.5% | 99.7% | 1 | USD 330.2m |
| O | 100.0% | 87.2% | 99.6% | 6 | USD 6.4m |
| PFE | 100.0% | 97.4% | 99.7% | 3 | USD 23.6m |
| PG | 100.0% | 94.4% | 99.6% | 4 | USD 21.9m |
| PLD | 100.0% | 86.8% | 99.6% | 6 | USD 12.1m |
| QQQ | 100.0% | 97.8% | 99.7% | 3 | USD 203.6m |
| SLB | 100.0% | 97.6% | 99.7% | 3 | USD 16.5m |
| SO | 100.0% | 87.7% | 99.6% | 6 | USD 8.7m |
| SPY | 100.0% | 99.6% | 99.7% | 1 | USD 427.4m |
| TMUS | 100.0% | 92.8% | 99.6% | 4 | USD 26.2m |
| TSLA | 100.0% | 99.5% | 99.7% | 1 | USD 143.4m |
| UNH | 100.0% | 94.4% | 99.7% | 3 | USD 70.5m |
| UPS | 100.0% | 90.3% | 99.6% | 5 | USD 14.9m |
| WFC | 100.0% | 98.2% | 99.7% | 2 | USD 26.7m |
| WMT | 100.0% | 98.0% | 99.7% | 2 | USD 25.0m |
| XLE | 100.0% | 96.6% | 99.7% | 4 | USD 33.4m |
| XLF | 100.0% | 95.0% | 99.6% | 4 | USD 63.4m |
| XOM | 100.0% | 98.0% | 99.7% | 2 | USD 33.8m |
