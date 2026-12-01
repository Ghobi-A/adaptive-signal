# Portfolio copy and release review

## Project card

**Adaptive Signal**  
A quantitative ML research pilot on model ageing and online adaptation. I audited 48 US securities across 252 trading sessions, traced a shared coverage gap to an IEX interruption, and validated a delayed-label evaluation with reproducible simulations.

## CV bullet

Built a reproducible intraday ML research pilot in Python. Audited 96 data exports across 48 securities and 252 sessions, traced a shared IEX coverage interruption, and assessed incremental versus periodic updates using delayed-label replay and a paired session-block bootstrap on synthetic controls.

## Release review

The case study and copy are ready for owner review. The private repository and its pull requests are working materials. The project card can point to an approved case-study page once one is available.

| Release item | Status |
|---|---|
| Original code, synthetic controls and synthetic chart | Prepared for a standalone review without market-data files or credentials. |
| Market-data quality summaries | The draft includes aggregate findings with source credit, links and a description of transformations. Owner release review remains pending under the licensing register. A synthetic-only excerpt can use the controls section and chart. |
| Source data and outputs derived at row level | Keep private, including Parquet inputs, reconstructed rows, fitted weights and row-level predictions. |
| Empirical scope | The proposed protocol, exclusion and sensitivity panels await owner approval. Evidence in this case study covers data quality and simulated behaviour. The empirical holdout is locked. |

[Case study](portfolio_case_study.md) · [Licensing register](data_licensing.md) · [Gate review](hf_data_quality.md#gate-review--pending-owner).
