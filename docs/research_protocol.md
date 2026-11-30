# Research protocol: v1 (H1 and H2)

**Status:** draft for owner sign-off. Once signed off, it is frozen. After that, changes are amendments dated in [`decision_log.md`](decision_log.md) **before** any affected result is seen.

## Question

Under non-stationary financial market conditions, when does adapting a predictive model to newly released observations improve out-of-sample performance relative to static and periodically retrained models, and what does the adaptation cost to compute?

## Hypotheses

| ID | Statement | Role |
|---|---|---|
| **H1** | Out-of-sample performance of a frozen model changes with time since training (model ageing). | First reported result. **Not** a prerequisite for H2. |
| **H2** | Within the same model family, incremental adaptation (RLS) changes out-of-sample R²_w relative to periodic retraining. | **Primary confirmatory test.** |

H2 is run as specified whatever H1 shows. Adaptation could help in particular periods even if aggregate ageing isn't detectable. "No difference" and "adaptation is worse" are valid outcomes, reported with the same prominence.

Out of v1 scope: regime-specific adaptation, ensembles, neural networks, architecture search, API and serving infrastructure, and the academic manuscript.

## Models

| Family | Policies | Purpose |
|---|---|---|
| Zero | — | Reference (R²_w = 0 by construction) |
| Ridge (weighted) | static, expanding, rolling | Linear baseline |
| **RLS with exponential forgetting** | static (λ = 1, frozen), periodic refit, **incremental** | **Primary matched-family H2 comparison** |
| LightGBM | static, expanding, rolling | Strong nonlinear comparator. There is no artificial "online" variant. |

The forgetting factor λ, the ridge α, the rolling window and the retrain interval are chosen on the **development folds only** and frozen before the holdout.

## Metric and inference

- **Primary metric:** sample-weighted zero-mean R²: `1 − Σ w(y − ŷ)² / Σ w y²`.
- **Primary estimand (H2):** `ΔR²_w = R²_w(incremental RLS) − R²_w(periodic RLS)` on identical rows under the same information contract. It is computed as `Σ_d D_d / Σ_d E_d`, where `D_d` is the paired daily weighted SSE difference and `E_d` is the shared daily target energy. Daily R² values are never averaged.
- **Uncertainty:** a moving-block bootstrap over contiguous days of **stored prediction errors**. All symbols in a day are resampled together. No model is retrained inside the bootstrap. Block length is fixed on the development folds before the holdout is seen. This interval reflects evaluation-period uncertainty only. **Training-seed sensitivity** (LightGBM) is a separate, labelled experiment.
- **Decision rule (H2):** report the point estimate and a 95 % percentile interval. Adaptation is called beneficial only if the interval excludes 0 on the positive side. All other comparisons are exploratory and labelled as such.
- **H1 estimand:** R²_w by model age (days since the training cutoff), pooled over several cutoffs so that a single bad period isn't mistaken for decay. A half-life is reported only if a decay model is statistically identifiable against a non-parametric alternative.

## Information and evaluation

- Delayed labels: see [`information_contract.md`](information_contract.md).
- Prequential evaluation: predict, then observe, then update. Updates affect only later predictions.
- Splits: [`../configs/splits.toml`](../configs/splits.toml). The holdout stays locked in code until this protocol is frozen. It is then run **once**.

## Completion criteria (v1)

1. The data pipeline is permission-compliant and reproducible.
2. H1 model-age curves with intervals.
3. One matched H2 comparison on the locked holdout, with paired intervals.
4. A replay with correct delayed-label semantics and deterministic restart.
5. A technical report, a README, one Streamlit research page, and a portfolio case study.
6. Independent reproduction and confirmed publication permissions.

**Governing rule:** finish v1 before authorising v2. Nothing enters v1 unless it is needed to answer H1 or H2, or to validate their results.
