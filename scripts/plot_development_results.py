"""Plot H2 and H1 development results from the committed aggregate JSON outputs.

Reads only aggregate files in docs/ (no source data). Usage:
    uv run python scripts/plot_development_results.py
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
import matplotlib.ticker

matplotlib.use("Agg")
import matplotlib.pyplot as plt

DOCS = Path(__file__).resolve().parents[1] / "docs"
OUT = DOCS / "assets" / "development_results.png"
FOLD_LABELS = {"2025-01-01": "2025 H1", "2025-07-01": "2025 H2", "2026-01-01": "2026 Q1"}


def _load(name: str) -> dict:
    return json.loads((DOCS / name).read_text())


def main() -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.2), constrained_layout=True)

    # H2: incremental minus periodic, per fold, both panels.
    rows = []
    for panel, fname in (
        ("48 primary", "hf_development_primary.json"),
        ("40 sensitivity", "hf_development_sensitivity.json"),
    ):
        for fold in _load(fname)["folds"]:
            lo, hi = fold["interval95_block5"]
            rows.append((f"{FOLD_LABELS[fold['start']]} · {panel}", fold["delta_r2"], lo, hi))
    rows.reverse()
    for y, (_label, est, lo, hi) in enumerate(rows):
        colour = "#b23a48" if hi < 0 else "#555555"
        ax1.errorbar(est, y, xerr=[[est - lo], [hi - est]], fmt="o", color=colour, capsize=3)
    ax1.set_yticks(range(len(rows)), [r[0] for r in rows])
    ax1.axvline(0, color="black", lw=0.8)
    ax1.set_xlabel("ΔR² incremental - periodic (95% CI, 5-session blocks)")
    ax1.xaxis.set_major_locator(matplotlib.ticker.MaxNLocator(5))
    ax1.set_title("H2: incremental updating vs periodic refit")

    # H1: frozen-model R² by age band.
    for panel, fname, marker in (
        ("48 primary", "hf_model_ageing_primary.json", "o"),
        ("40 sensitivity", "hf_model_ageing_sensitivity.json", "s"),
    ):
        ageing = _load(fname)["r2_by_age"]
        ax2.plot(list(ageing), list(ageing.values()), marker=marker, label=panel)
    ax2.axhline(0, color="black", lw=0.8, ls="--", label="zero-return forecast")
    ax2.set_xlabel("Model age (trading sessions since fit)")
    ax2.set_ylabel("Out-of-sample R²")
    ax2.set_title("H1: frozen-model ageing")
    ax2.legend(fontsize=8)

    fig.suptitle("Adaptive Signal development results (holdout locked)", fontsize=11)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, dpi=150)
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
