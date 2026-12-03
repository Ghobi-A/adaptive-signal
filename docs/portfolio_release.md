# Portfolio copy and release review

## Project card

**Adaptive Signal**
A leakage-aware benchmark testing whether faster model updates improve 30-minute equity return forecasts. Evaluated 979,798 forecasts across 48 tickers and 311 sessions with walk-forward folds and session-block intervals. Incremental updating trailed periodic refitting in all three development folds, significantly in one. A zero-return forecast beat every fitted model.

## CV bullet

Built a leakage-aware intraday ML benchmark in Python (pandas, PyArrow, pytest). It evaluated ~980k forecasts across 48 US equities with purged walk-forward splits and a paired session-block bootstrap. Showed that incremental updating trailed periodic refitting and that no fitted model beat a zero-return baseline. The final holdout stayed locked.

## Release review

The case study and copy now include the development results and are ready for owner review. The private repository and its pull requests are working materials. The project card can point to an approved case-study page once one is available.

| Release item | Status |
|---|---|
| Original code, synthetic controls and synthetic chart | Prepared for a standalone review without market-data files or credentials. |
| Market-data quality summaries | The draft includes aggregate findings with source credit, links and a description of transformations. Owner release review remains pending under the licensing register. A synthetic-only excerpt can use the controls section and chart. |
| Source data and outputs derived at row level | Keep private, including Parquet inputs, reconstructed rows, fitted weights and row-level predictions. |
| Empirical scope | Development results for H1 and H2 are aggregate-only (JSON in `docs/`). The final holdout is locked. |
| Provenance gap | The provider revision and original retrieval date were unavailable for the 3 December run. The licensing register asks for both. Record them, or note them as unavailable, at release. |

[Case study](portfolio_case_study.md) · [Licensing register](data_licensing.md) · [Gate review](hf_data_quality.md#gate-review--pending-owner).
