#!/usr/bin/env python3
"""Criterion 3: draw the three PNG charts into output/.

volume_trend.png            weekly incidents over time (line)
resolution_distribution.png resolution hours per category (box plot, log scale)
busiest_categories.png      incidents per category (horizontal bar)
"""

import matplotlib

matplotlib.use("Agg")   # no display on the VM; must come before importing pyplot
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

from common import OUTPUT, load_raw  # noqa: E402

SERIES = "#257de0"     # single series: one hue, no legend
TEXT = "#191919"
TEXT_2 = "#666666"
GRID = "#e6e6e6"
NOTE = "Synthetic data (see DATA.md)"
LABELS = {
    "scanners_handhelds": "Scanners / handhelds",
    "dispatch_app": "Dispatch app",
    "printers_labels": "Printers / labels",
    "logins_access": "Logins / access",
    "network": "Network",
}

plt.rcParams.update({
    "font.size": 10, "text.color": TEXT, "axes.labelcolor": TEXT,
    "axes.edgecolor": TEXT_2, "xtick.color": TEXT_2, "ytick.color": TEXT_2,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True,
    "figure.dpi": 100, "savefig.dpi": 150,
})


def finish(fig, ax, title, name):
    ax.set_title(title, loc="left", fontsize=12, fontweight="bold", pad=22)
    fig.text(0.99, 0.01, NOTE, ha="right", va="bottom", fontsize=8, color=TEXT_2)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(OUTPUT / name)
    plt.close(fig)
    print(f"wrote {OUTPUT / name}")


def volume_trend():
    weekly = pd.read_csv(OUTPUT / "weekly_volume.csv", parse_dates=["week_ending"])
    full = weekly[weekly["full_week"]]
    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.plot(full["week_ending"], full["incidents"], color=SERIES, linewidth=2,
            marker="o", markersize=4)
    for row in (full.iloc[0], full.iloc[-1]):    # label only the ends
        ax.annotate(f"{row['incidents']:,}", (row["week_ending"], row["incidents"]),
                    textcoords="offset points", xytext=(0, 8), ha="center", fontsize=9)
    ax.set_ylim(0, full["incidents"].max() * 1.15)
    ax.set_xlabel("Week ending (Sunday, 2026)")
    ax.set_ylabel("Incidents per week (count)")
    ax.grid(axis="x", visible=False)
    finish(fig, ax, "Incidents per week, full weeks only", "volume_trend.png")


def resolution_distribution(df):
    closed = df[df["status"] == "closed"]
    order = closed.groupby("category")["resolution_hours"].median().sort_values().index
    data = [closed.loc[closed["category"] == c, "resolution_hours"] for c in order]
    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.boxplot(data, orientation="horizontal", whis=(10, 90), showfliers=False, widths=0.55,
               patch_artist=True, tick_labels=[LABELS[c] for c in order],
               boxprops={"facecolor": "#cfe3fa", "edgecolor": SERIES, "linewidth": 1.2},
               medianprops={"color": SERIES, "linewidth": 2},
               whiskerprops={"color": SERIES}, capprops={"color": SERIES})
    ax.set_xscale("log")
    ax.set_xticks([0.5, 1, 2, 5, 10, 20, 50, 100])
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
    ax.xaxis.set_minor_formatter(FuncFormatter(lambda v, _: ""))
    ax.set_xlabel("Resolution time (hours, log scale)")
    ax.text(0, 1.02, "Box: middle 50%   Line: median   Whiskers: 10th to 90th percentile",
            transform=ax.transAxes, fontsize=9, color=TEXT_2)
    ax.set_ylabel("Category")
    ax.grid(axis="y", visible=False)
    finish(fig, ax, "Resolution time per category, closed incidents", "resolution_distribution.png")


def busiest_categories():
    counts = pd.read_csv(OUTPUT / "category_counts.csv").iloc[::-1]   # largest at top
    fig, ax = plt.subplots(figsize=(8, 4.2))
    bars = ax.barh([LABELS[c] for c in counts["category"]], counts["incidents"],
                   color=SERIES, height=0.6)
    ax.bar_label(bars, labels=[f"{n:,} ({p}%)" for n, p in zip(counts["incidents"], counts["share_pct"])],
                 padding=4, fontsize=9, color=TEXT)
    ax.set_xlim(0, counts["incidents"].max() * 1.2)
    ax.set_xlabel("Incidents in the 150 days (count)")
    ax.set_ylabel("Category")
    ax.grid(axis="y", visible=False)
    finish(fig, ax, "Incidents per category, 2026-07-10 to 2026-12-06", "busiest_categories.png")


def main():
    df = load_raw()
    volume_trend()
    resolution_distribution(df)
    busiest_categories()


if __name__ == "__main__":
    main()
