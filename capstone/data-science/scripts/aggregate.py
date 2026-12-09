#!/usr/bin/env python3
"""Criterion 2: write the three analysis CSVs.

output/weekly_volume.csv           incidents per week (weeks end Sunday), flagged full or partial
output/resolution_by_category.csv  median and 90th percentile resolution hours, closed incidents
output/category_counts.csv         incidents per category, highest to lowest
"""

from common import OUTPUT, load_raw


def main():
    df = load_raw()

    # Weekly volume. resample('W') labels each week by its Sunday. A week is "full"
    # only if the data covers all 7 of its days, so the trend test can skip partial weeks.
    by_day = df.set_index("created_at").resample("D").size()
    weekly = by_day.resample("W").agg(["sum", "size"])
    weekly.columns = ["incidents", "days_in_data"]
    weekly["full_week"] = weekly["days_in_data"] == 7
    weekly.index = weekly.index.date
    weekly.index.name = "week_ending"
    weekly.to_csv(OUTPUT / "weekly_volume.csv")

    closed = df[df["status"] == "closed"]
    res = closed.groupby("category")["resolution_hours"].agg(
        closed_incidents="size",
        median_hours="median",
        p90_hours=lambda s: s.quantile(0.9),
    ).round(2).sort_values("median_hours")
    res.to_csv(OUTPUT / "resolution_by_category.csv")

    counts = df["category"].value_counts().rename("incidents").to_frame()
    counts.index.name = "category"
    counts["share_pct"] = (100 * counts["incidents"] / counts["incidents"].sum()).round(1)
    counts.to_csv(OUTPUT / "category_counts.csv")

    print(f"weekly_volume.csv: {len(weekly)} weeks ({int(weekly['full_week'].sum())} full)")
    print(res.to_string())
    print(counts.to_string())


if __name__ == "__main__":
    main()
