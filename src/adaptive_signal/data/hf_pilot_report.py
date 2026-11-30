"""Write the aggregate HF quality tables and figures used at review."""

from pathlib import Path

import matplotlib
import pandas as pd

matplotlib.use("Agg")
from matplotlib import pyplot as plt


def write_report(
    summary: pd.DataFrame, daily: pd.DataFrame, conditions: pd.DataFrame, manifest: dict, out: Path
) -> None:
    coverage = summary.pivot(index="ticker", columns="version", values="minute_coverage")
    coverage = (100 * (1 - coverage)).sort_values("raw")
    raw = summary[summary.version.eq("raw")].set_index("ticker")
    groups = conditions[conditions.version.eq("raw")].pivot(
        index="ticker", columns="spy_session_move", values="mean_gap_rate"
    )
    groups = groups.reindex(columns=["high", "other"])
    contrast = 100 * (groups.high - groups.other)
    has_contrast = contrast.notna().any()
    columns = 2 if has_contrast else 1
    fig, axes = plt.subplots(1, columns, figsize=(6 * columns, max(4, len(raw) / 4)), squeeze=False)
    coverage_ax = axes[0, 0]
    coverage.plot.barh(ax=coverage_ax, color={"raw": "#164e63", "clean": "#0d9488"})
    coverage_ax.invert_yaxis()
    coverage_ax.set(xlabel="Missing scheduled minutes (%)", ylabel="", title="Coverage by ticker")
    if has_contrast:
        contrast_ax = axes[0, 1]
        contrast_ax.axvline(0, color="#64748b", linewidth=1)
        contrast.reindex(coverage.index).plot.barh(ax=contrast_ax, color="#9a3412")
        contrast_ax.invert_yaxis()
        contrast_ax.set(
            xlabel="Raw gap-rate difference (pp)",
            ylabel="",
            title="Higher-move SPY sessions vs. other sessions",
        )
    fig.tight_layout()
    fig.savefig(out / "quality.png", dpi=140)
    plt.close(fig)

    session_gaps = 100 * daily.groupby(["day", "version"]).gap_rate.mean().unstack()
    fig, ax = plt.subplots(figsize=(10, 3.6))
    session_gaps.plot(ax=ax, color={"raw": "#164e63", "clean": "#0d9488"})
    ax.set(xlabel="", ylabel="Missing minutes (%)", title="Mean gap rate across audited tickers")
    fig.tight_layout()
    fig.savefig(out / "session_gaps.png", dpi=140)
    plt.close(fig)

    gate = manifest["passes_universe_size_and_diversity"]
    gate_label = "pending missing exports" if gate is None else str(gate)
    rows = [
        "# HF Data Library data-quality pilot",
        "",
        f"Exports retrieved {manifest['provider_retrieval_date']}. "
        f"Audit covers {manifest['scheduled_sessions']} scheduled sessions.",
        "",
        f"Raw screen: **{len(manifest['screen_eligible_raw_tickers'])}/{len(raw)}** eligible. "
        f"Panel size and diversity pass: **{gate_label}**. "
        "Review remains pending.",
        "",
        "Eligible tickers: " + (", ".join(manifest["screen_eligible_raw_tickers"]) or "none"),
        "",
        "![Ticker coverage and session-condition gap differences](quality.png)",
        "",
        "![Mean gap rate across audited tickers by session](session_gaps.png)",
        "",
        "| Ticker | Sector | Raw gap | Clean gap | Raw max gap (min) | Raw screen failures |",
        "|---|---|---:|---:|---:|---|",
    ]
    if manifest["missing_exports"]:
        rows[5:5] = ["Missing exports: " + ", ".join(manifest["missing_exports"]), ""]
    for ticker, gaps in coverage.iterrows():
        row = raw.loc[ticker]
        rows.append(
            f"| {ticker} | {row.sector} | {gaps.raw:.1f}% | {gaps.clean:.1f}% | "
            f"{row.longest_gap} | {row.failed_checks or 'None'} |"
        )
    effect = manifest["raw_gap_by_condition"]
    if "interval95_pp" in effect:
        lo, hi = effect["interval95_pp"]
        rows.extend(
            [
                "",
                f"Across the panel excluding SPY, the Raw gap rate on {effect['high_sessions']} "
                f"higher-move days differs from {effect['other_sessions']} other days by "
                f"{effect['gap_difference_pp']:+.2f} percentage points "
                f"(95% session-block interval {lo:+.2f} to {hi:+.2f}). "
                f"{effect['unclassified_sessions']} sessions are unclassified.",
            ]
        )
    if contrast.notna().any():
        observed = contrast.dropna()
        rows.extend(
            [
                "",
                f"Across {len(observed)} non-SPY tickers with both session groups, the median "
                f"Raw high-minus-other difference is {observed.median():+.1f} percentage points "
                f"(range {observed.min():+.1f} to {observed.max():+.1f}). These are descriptive "
                "within-ticker differences conditional on observed SPY endpoints.",
            ]
        )
    rows.extend(
        [
            "",
            "[Ticker quality](ticker_quality.csv) · [Session quality](session_quality.csv) · "
            "[Raw/Clean comparisons](raw_clean_comparison.csv) · [Conditions](conditions.csv) · "
            "[Corporate-action flags](corporate_actions.csv) · [File manifest](manifest.json)",
            "",
            "Elkassabgi, Ahmed (2026). *HF Data Library: High-Frequency U.S. Equity Data "
            "(1-Minute OHLCV)* [Data set]. [Zenodo](https://doi.org/10.5281/zenodo.19501604). "
            "Provider bars were locally validated and aggregated into quality statistics. "
            "[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · "
            "[HF Data Library terms](https://hfdatalibrary.com/pages/terms).",
            "",
            "Data provided for free by IEX. By accessing or using IEX Historical Data, you agree "
            "to the [IEX Historical Data Terms of Use](https://www.iex.io/legal/hist-data-terms).",
            "",
        ]
    )
    (out / "report.md").write_text("\n".join(rows), encoding="utf-8")
