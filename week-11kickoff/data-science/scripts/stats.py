#!/usr/bin/env python3
"""Criterion 4: one statistical check, saved with a plain-English reading to output/stats.txt.

Main check: is weekly volume trending? scipy.stats.linregress on full weeks.
Supporting check: is network slower to resolve than printers/labels? Mann-Whitney U
(rank-based, so it suits skewed resolution times better than a t-test).
"""

import pandas as pd
from scipy import stats

from common import OUTPUT, load_raw


def main():
    weekly = pd.read_csv(OUTPUT / "weekly_volume.csv", parse_dates=["week_ending"])
    full = weekly[weekly["full_week"]].reset_index(drop=True)
    trend = stats.linregress(range(len(full)), full["incidents"])
    mean_week = full["incidents"].mean()
    pct = 100 * trend.slope / mean_week
    lo, hi = trend.slope - 1.96 * trend.stderr, trend.slope + 1.96 * trend.stderr

    df = load_raw()
    closed = df[df["status"] == "closed"]
    net = closed.loc[closed["category"] == "network", "resolution_hours"]
    prn = closed.loc[closed["category"] == "printers_labels", "resolution_hours"]
    mw = stats.mannwhitneyu(net, prn, alternative="greater")

    p_trend = f"{trend.pvalue:.2g}"
    text = f"""STATISTICAL CHECK (Criterion 4)

1. Trend in weekly volume (scipy.stats.linregress, {len(full)} full weeks,
   {full['week_ending'].min().date()} to {full['week_ending'].max().date()})
   slope        = {trend.slope:+.2f} incidents per week, each week
   95% CI       = {lo:+.2f} to {hi:+.2f}
   p-value      = {p_trend}
   r-squared    = {trend.rvalue ** 2:.3f}
   mean week    = {mean_week:.0f} incidents, so the slope is about {pct:.1f}% of an average week

   Plain English: Weekly incidents are rising by about {trend.slope:.0f} a week
   (roughly {pct:.1f}% of a typical week), and a rise this steady is very unlikely
   to be chance (p = {p_trend}). It does not tell us why volume is rising or that
   it will keep rising, and because the data is synthetic it confirms the growth
   we planted, not growth in a real operation.

2. Supporting check: network vs printers/labels resolution time
   (scipy.stats.mannwhitneyu, one-sided, closed incidents)
   network median         = {net.median():.1f} h (n = {len(net)})
   printers/labels median = {prn.median():.1f} h (n = {len(prn)})
   U = {mw.statistic:.0f}, p-value = {mw.pvalue:.2g}

   Plain English: Network incidents stay open clearly longer than printer and
   label incidents (p = {mw.pvalue:.2g}). That is time open, not time an agent
   spends working, so it does not say network incidents need more agents.
"""
    (OUTPUT / "stats.txt").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
