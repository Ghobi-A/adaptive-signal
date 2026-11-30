# Data licensing register

INGESTION_STATUS: BLOCKED

The line above is read by `adaptive_signal.data.gate`. Real competition data cannot be loaded until the owner changes it to `APPROVED`, and should do so only after every row below is answered from the **official competition rules text**. Permission must not be inferred from other Kaggle competitions.

## Source

| Field | Value |
|---|---|
| Dataset | Jane Street Real-Time Market Data Forecasting (Kaggle, 2024–25) |
| Rules text | Not yet obtained. It needs a signed-in Kaggle account that has accepted the rules. |
| Rules version and date | — |
| Reviewed by and on | — |

## Questions to answer from the rules

| # | Use | Permitted? | Rule clause (quote ≤ 1 sentence, cite section) |
|---|---|---|---|
| 1 | Post-competition independent research | ? | |
| 2 | A public GitHub repository of original research code (no data) | ? | |
| 3 | Publishing aggregate statistical findings and charts | ? | |
| 4 | A public portfolio demonstration for employment purposes | ? | |
| 5 | Redistributing trained model weights | ? (default: **no**) | |
| 6 | Any attribution or notice requirement | ? | |

## Standing rules, whatever the answers

- Never commit raw rows, reconstructed datasets, row-level predictions or trained weights unless row 5 explicitly permits it.
- Public CI and demos run on synthetic data only (`adaptive_signal.synthetic`).
- `data/` is git-ignored apart from its README.
- If any answer is "no" or unclear, the repository stays private and the case study describes methods only.
