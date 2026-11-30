# Engineering and research standards

- Read `docs/research_protocol.md` and `docs/information_contract.md` before changing research code.
- **v1 scope rule:** nothing enters v1 unless it is needed to answer H1 or H2, or to validate their results. Anything else is a v2 proposal: open an issue, not a PR.
- **Data:** never read real data without `adaptive_signal.data.gate.require_ingestion_approved()`. Never commit raw rows, reconstructed data, row-level predictions or weights. CI uses synthetic data only.
- **Holdout:** never set `freeze_token` or call `SplitPlan.holdout` outside the one confirmatory run that the protocol authorises.
- Log analysis choices in `docs/decision_log.md` before seeing their effect.
- Small, single-concern PRs (about 300 changed lines, excluding docs). New statistical code ships with a synthetic test whose answer can be checked by hand.
- Before review: `uv run ruff check .`, `uv run ruff format --check .` and `uv run pytest` must all pass.
- **Before merging or publishing anything:** check licensing, data provenance and `docs/data_licensing.md`. Passing tests do not authorise publication.
- Findings report effect sizes with intervals. Contradicting and null results get equal prominence. Synthetic results are labelled synthetic.
