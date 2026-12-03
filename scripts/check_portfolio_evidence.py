"""Verify documented synthetic evidence and optionally regenerate its figure."""

import argparse
import csv
import re
import subprocess
import sys
from collections import Counter
from math import isclose
from pathlib import Path
from statistics import median

from adaptive_signal.pilot_controls import SEEDS, Control
from adaptive_signal.synthetic import SCENARIOS

ROOT = Path(__file__).resolve().parents[1]
TITLES = {
    "stationary": "Stationary",
    "gradual": "Gradual drift",
    "abrupt": "Abrupt shift",
    "noise": "Noise only",
}
NUMBER = r"([+-]?\d+\.\d+)"


def run_demo() -> dict[str, list[Control]]:
    result = subprocess.run(
        [sys.executable, "-m", "adaptive_signal.pilot_controls"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    controls = {scenario: [] for scenario in SCENARIOS}
    for row in csv.DictReader(result.stdout.splitlines()):
        scenario = row["scenario"]
        controls[scenario].append(
            Control(
                scenario,
                int(row["seed"]),
                float(row["static_early_r2"]),
                float(row["static_late_r2"]),
                float(row["online_minus_periodic_r2"]),
                float(row["lower95"]),
                float(row["upper95"]),
            )
        )
    for scenario, rows in controls.items():
        if Counter(row.seed for row in rows) != Counter(SEEDS):
            raise ValueError(f"{scenario}: demo seeds do not match the declared set")
    return controls


def check_value(actual: float, displayed: str, location: str) -> None:
    # Half a unit at each display precision accounts for rounding in both outputs.
    midpoint = 0.5 * 10 ** -len(displayed.split(".")[1])
    if not isclose(actual, float(displayed), abs_tol=midpoint + 0.0000005, rel_tol=0):
        raise ValueError(f"{location}: documented {displayed}, reproduced {actual:g}")


def check_report(controls: dict[str, list[Control]], detail: str, case_study: str) -> None:
    matches = re.findall(
        rf"^\| (\w+) \| (\d+) \| {NUMBER} \| \[{NUMBER}, {NUMBER}\] \|$",
        detail,
        re.MULTILINE,
    )
    keys = Counter((name, int(seed)) for name, seed, *_ in matches)
    if keys != Counter((name, row.seed) for name, rows in controls.items() for row in rows):
        raise ValueError("documented per-seed rows do not match the demo")
    by_seed = {(name, int(seed)): values for name, seed, *values in matches}
    for name, rows in controls.items():
        for row in rows:
            reported = by_seed[name, row.seed]
            for value, shown in zip((row.delta, row.lower, row.upper), reported, strict=True):
                check_value(value, shown, f"{name} seed {row.seed}")

        summary = re.findall(
            rf"^\| {name} \| {NUMBER} \| {NUMBER} \| {NUMBER} \| (\d+)/(\d+) \|$",
            detail,
            re.MULTILINE,
        )
        case = re.findall(
            rf"^\| {TITLES[name]} \| {NUMBER} \| (\d+) / (\d+) / (\d+) \|$",
            case_study,
            re.MULTILINE,
        )
        if len(summary) != 1 or len(case) != 1:
            raise ValueError(f"{name}: expected one summary in each document")
        early, late, delta, positive, total = summary[0]
        case_delta, above, across, below = case[0]
        check_value(median(row.static_early for row in rows), early, f"{name} early median")
        check_value(median(row.static_late for row in rows), late, f"{name} late median")
        effect = median(row.delta for row in rows)
        check_value(effect, delta, f"{name} median ΔR²")
        check_value(effect, case_delta, f"{name} case-study median ΔR²")
        n_above = sum(row.lower > 0 for row in rows)
        n_below = sum(row.upper < 0 for row in rows)
        if (int(positive), int(total)) != (n_above, len(rows)):
            raise ValueError(f"{name}: documented positive interval count differs from demo")
        if (int(above), int(across), int(below)) != (
            n_above,
            len(rows) - n_above - n_below,
            n_below,
        ):
            raise ValueError(f"{name}: case-study interval counts differ from demo")


def write_chart(controls: dict[str, list[Control]], path: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    from matplotlib import pyplot as plt
    from matplotlib.lines import Line2D

    fig, axes = plt.subplots(2, 2, figsize=(9, 6), dpi=180)
    fig.text(
        0.09,
        0.941,
        "When did incremental updates help?",
        color="#111827",
        fontsize=20,
        weight="bold",
    )
    fig.text(
        0.09,
        0.898,
        "Synthetic controls · paired ΔR² with 95% block-bootstrap intervals",
        fontsize=10,
        color="#374151",
    )
    scenarios = ("stationary", "gradual", "noise", "abrupt")
    narrow = [row for scenario in scenarios[:-1] for row in controls[scenario]]
    colors = {"Above zero": "#047970", "Includes zero": "#677489", "Below zero": "#a24334"}
    for ax, scenario in zip(axes.flat, scenarios, strict=True):
        rows = controls[scenario]
        extent = rows if scenario == "abrupt" else narrow
        lo = min(0, *(row.lower for row in extent))
        hi = max(0, *(row.upper for row in extent))
        margin = max((hi - lo) / 10, 0.001)
        ax.set_xlim(lo - margin, hi + margin)
        suffix = " · wider x-axis" if scenario == "abrupt" else ""
        ax.set_title(TITLES[scenario] + suffix, loc="left", fontweight="bold", fontsize=11)
        ax.axvline(0, linestyle="--", color="#65758b", linewidth=1)
        for y, row in enumerate(rows):
            direction = (
                "Above zero"
                if row.lower > 0
                else "Below zero"
                if row.upper < 0
                else "Includes zero"
            )
            color = colors[direction]
            ax.hlines(y, row.lower, row.upper, color=color, linewidth=2)
            ax.plot(row.delta, y, "o", color=color, markersize=5)
        ax.set_yticks(range(len(rows)), [str(row.seed) for row in rows])
        ax.set_ylim(len(rows) - 0.4, -0.6)
        ax.grid(axis="x", color="#e7edf3")
        ax.set_axisbelow(True)
        ax.tick_params(axis="both", length=0, labelsize=8, colors="#374151")
        for spine in ax.spines.values():
            spine.set_visible(False)

    fig.subplots_adjust(left=0.09, right=0.97, top=0.82, bottom=0.17, wspace=0.22, hspace=0.49)
    fig.text(
        0.09,
        0.112,
        "Horizontal: incremental \N{MINUS SIGN} periodic ΔR²     ·     Vertical: simulation seed",
        fontsize=9,
        color="#374151",
    )
    fig.legend(
        handles=[
            Line2D([0], [0], color=color, marker="o", lw=2, label=label)
            for label, color in colors.items()
        ],
        loc="lower left",
        bbox_to_anchor=(0.078, 0.029),
        frameon=False,
        ncol=3,
        fontsize=9,
    )
    fig.savefig(path, facecolor="white")
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chart", type=Path, help="Write a new chart PNG after verification")
    args = parser.parse_args()
    controls = run_demo()
    check_report(
        controls,
        (ROOT / "docs/hf_pilot_controls.md").read_text(encoding="utf-8"),
        (ROOT / "docs/portfolio_case_study.md").read_text(encoding="utf-8"),
    )
    if args.chart is not None:
        write_chart(controls, args.chart)
    print(f"Verified {sum(map(len, controls.values()))} synthetic runs and both summaries.")


if __name__ == "__main__":
    main()
