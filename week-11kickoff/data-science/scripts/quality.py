#!/usr/bin/env python3
"""Criterion 1: check the dataset and write output/data_quality.csv.

Exits non-zero if any check fails, so run_all.sh stops before analysing bad data.
"""

import os
import sys

import pandas as pd

from common import OUTPUT, load_raw

MIN_ROWS = 10_000
MIN_DAYS = 90


def main():
    df = load_raw()
    closed = df["status"] == "closed"
    days = (df["created_at"].max() - df["created_at"].min()).total_seconds() / 86400

    rows = [
        ("row_count", len(df), f">= {MIN_ROWS}", len(df) >= MIN_ROWS),
        ("min_created_at", df["created_at"].min().isoformat(), "", True),
        ("max_created_at", df["created_at"].max().isoformat(), "", True),
        ("days_covered", round(days, 1), f">= {MIN_DAYS}", days >= MIN_DAYS),
        ("distinct_categories", df["category"].nunique(), "", True),
        ("closed_rows", int(closed.sum()), "", True),
        ("closed_rows_missing_resolved_at", int((closed & df["resolved_at"].isna()).sum()), "= 0",
         not (closed & df["resolved_at"].isna()).any()),
        ("open_rows_with_resolved_at", int((~closed & df["resolved_at"].notna()).sum()), "= 0",
         not (~closed & df["resolved_at"].notna()).any()),
        ("negative_resolution_times", int((df["resolution_hours"] < 0).sum()), "= 0",
         not (df["resolution_hours"] < 0).any()),
    ]
    for col in ["id", "title", "category", "status", "description", "created_at", "resolved_at"]:
        nulls = int(df[col].isna().sum())
        must_be_zero = col != "resolved_at"   # resolved_at is blank by design on open rows
        rows.append((f"null_count_{col}", nulls, "= 0" if must_be_zero else "open rows only",
                     nulls == 0 if must_be_zero else True))

    out = pd.DataFrame(rows, columns=["check", "value", "requirement", "pass"])
    if "RAW_CSV" not in os.environ:   # a QA test run must not overwrite the real evidence
        out.to_csv(OUTPUT / "data_quality.csv", index=False)
    print(out.to_string(index=False))

    if not out["pass"].all():
        sys.exit("Data quality check FAILED: " + ", ".join(out.loc[~out["pass"], "check"]))
    print("data quality: all checks passed")


if __name__ == "__main__":
    main()
