# Adaptive Signal

A reproducible quantitative ML benchmark investigating predictive signal decay and online adaptation under financial distribution shift.

**Status: v1 scaffolding, no empirical results.** Real-data ingestion is **blocked** until the competition's data-use rules are verified ([`docs/data_licensing.md`](docs/data_licensing.md)). Everything here runs on synthetic data.

## Question

When does updating a model with newly released labels beat periodic retraining on non-stationary financial data, and what does that adaptation cost?

| | Hypothesis | Role |
|---|---|---|
| H1 | Frozen-model performance changes with time since training | First result |
| H2 | Incremental RLS vs periodic RLS on identical rows (ΔR²_w) | Primary test |

The full design is in the [research protocol](docs/research_protocol.md).

## What's in this PR's scaffold

| Module | Purpose |
|---|---|
| `metrics` | Weighted zero-mean R², paired daily sums, and a moving-block bootstrap of stored errors |
| `information` | Delayed-label contract (`LABEL_LAG = 1`) that raises on premature label access |
| `replay` | Minimal prequential loop: predict, then release labels, then update |
| `splits` | Chronological folds; the final holdout is locked in code |
| `synthetic` | Stationary, gradual-drift, abrupt-break and noise-only panels with known coefficients |
| `data.gate` | Refuses real-data reads until licensing is approved |

## Run

```sh
uv sync --locked
uv run pytest
uv run ruff check . && uv run ruff format --check .
```

## Limits

The data is anonymised. Results from it can't support claims about real instruments, executable trading profits, transaction costs or production trading alpha.
