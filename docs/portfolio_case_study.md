# Adaptive Signal

**A leakage-aware study of online adaptation under distribution shift**  
Ghobi · Independent data science project · Python, NumPy, pandas, PyArrow, pytest

When the relationship between inputs and outcomes changes, how quickly does a frozen model lose accuracy? Does updating as labels arrive help relative to periodic retraining? I built a data-quality audit and a synthetic evaluation harness to make both questions testable. Then I answered them on development data.

## The data audit changed the research design

I audited 96 Raw and Clean HF Data Library exports covering 48 preselected US equities and ETFs over 252 scheduled 2024 sessions. The audit builds an exchange-calendar minute grid, checks timestamps and bar validity, and records input hashes. It measures coverage against the full scheduled session and preserves missing minutes.

| Finding | Design implication |
|---|---|
| Median one-minute coverage was **95.5% in Raw** and **92.8% in Clean**. The provider's Clean filter uses a centred window. | Use locally validated Raw bars for causal replay. A centred filter can let future bars determine whether the current bar is available. |
| **47 of 48** ticker maximum gaps occurred during one scheduled full session on 23 December. Mean Raw missingness across tickers reached **87.3%** during a documented IEX interruption. | Preserve the scheduled denominator in the audit. Propose excluding that session from the future empirical study, pending review. |
| All **48** liquid, preselected names passed the frozen screen. Eight still had below 90% one-minute coverage. | Treat the screen as an adequacy check. Prespecify a sensitivity to thinner one-minute coverage for owner review. |

The source covers trading on IEX. Its prices and coverage may differ from the consolidated market. IEX volume is used for audit validation and eligibility, and the proposed model design uses no volume features or volume weights. [Audit, charts and provenance](hf_data_quality.md).

## Development results on market data

After the audit and the synthetic checks, the approved development replay ran on the 48-name Raw panel. Each model forecast the 30-minute return from five-minute causal features. Evaluation covered January 2025 to March 2026: 311 sessions and 979,798 scored forecasts. The final holdout stayed locked.

| Fold | Periodic R² | Incremental R² | Incremental − periodic ΔR² | 95% interval (5-session blocks) |
|---|---:|---:|---:|---:|
| 2025 H1 | −0.00112 | −0.01712 | −0.01600 | [−0.03301, +0.00115] |
| 2025 H2 | −0.00186 | −0.00293 | −0.00107 | [−0.00207, −0.00024] |
| 2026 Q1 | −0.00070 | −0.00138 | −0.00068 | [−0.00324, +0.00114] |

![H2 paired intervals and H1 ageing curve on development data](assets/development_results.png)

- **Updating faster did not help.** Incremental updating trailed periodic refitting in every fold. In 2025 H2 the whole interval sits below zero, under every block length tested and on both panels. In the other two folds the intervals include zero.
- **No fitted model beat predicting zero.** Every fitted policy had negative out-of-sample R². That points to the target and features, not just the update policy: a 30-minute return is close to unpredictable from these inputs.
- **Ageing is suggestive, not established.** Across 26 staggered frozen snapshots, R² fell steadily with age, from −0.0014 at 1–10 sessions to −0.0109 at 41–60. The oldest-minus-youngest interval [−0.021, +0.001] still includes zero.

The synthetic controls showed the harness *can* detect an advantage for incremental updating when drift exists. The market data showed no such advantage. The 40-name coverage sensitivity panel gives the same direction in every fold, but it shares tickers and sessions, so it is not independent confirmation. [H2 results](hf_development_results.md) · [H1 results](hf_model_ageing_results.md).

## Testing the evaluation with synthetic controls

The replay uses an explicit prediction clock. At each timestamp, it records forecasts before releasing any labels maturing at that timestamp. Incremental and periodic updates use the same discounted least-squares objective and identical evaluation rows. The paired bootstrap resamples contiguous sessions so both policies and all securities within a session stay together. At each scheduled refit the two fits agree to numerical precision, which checks that they solve the same objective using the same mature labels.

![Paired synthetic adaptation effects and 95% intervals for five seeds in each of four scenarios](assets/synthetic_adaptation.png)

Points are seed-specific estimates. Lines are 95% intervals from resampling contiguous blocks of five sessions. The abrupt-shift panel has a wider horizontal scale.

| Synthetic scenario | Median incremental minus periodic ΔR² | 95% intervals above / including / below zero |
|---|---:|---:|
| Stationary | +0.0005 | 0 / 4 / 1 |
| Gradual drift | +0.0086 | 5 / 0 / 0 |
| Abrupt shift | +0.1069 | 5 / 0 / 0 |
| Noise only | +0.0009 | 0 / 4 / 1 |

The median frozen score also fell from 0.458 to −0.057 under gradual drift. For the stationary and noise-only controls, four intervals spanned zero and one was entirely below it in each scenario. Each interval describes evaluation-session uncertainty for one seed. The simulator has deliberately visible signal changes and shared session shocks. Generalisation to real markets and false-positive calibration remain open. [Per-seed intervals and reproduction](hf_pilot_controls.md) · [Proposed protocol](research_protocol.md) · [Information contract](information_contract.md).

## Try the demo

From a checkout, use Python 3.11–3.13 and uv.

```sh
uv sync --locked
uv run --locked python -m adaptive_signal.pilot_controls
```

Expect 20 CSV rows with early and late frozen-model R², incremental minus periodic R², and lower and upper 95% interval endpoints. The demo generates its own data. Run `uv run --locked python scripts/check_portfolio_evidence.py` to verify the reported tables. Add `--chart docs/assets/synthetic_adaptation.png` to regenerate the figure.

## Data attribution

Elkassabgi, Ahmed (2026). *HF Data Library: High-Frequency U.S. Equity Data (1-Minute OHLCV)* [Data set]. Accessed 30 November 2026. [Zenodo](https://doi.org/10.5281/zenodo.19501604) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · [HF Data Library terms](https://hfdatalibrary.com/pages/terms).

Coverage figures are locally derived aggregates. Data provided for free by IEX. By accessing or using IEX Historical Data, you agree to the [IEX Historical Data Terms of Use](https://www.iex.io/legal/hist-data-terms).
