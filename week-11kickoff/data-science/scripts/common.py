"""Shared paths and the one function every analysis step uses to read raw.csv."""

import os
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "output"
RAW = Path(os.environ.get("RAW_CSV", OUTPUT / "raw.csv"))   # override only for QA tests


def load_raw():
    """Read output/raw.csv (exported from the database) with parsed timestamps.

    Adds resolution_hours (blank for incidents that are not closed).
    """
    if not RAW.exists():
        raise SystemExit(f"Missing {RAW}. Run scripts/extract.sh first.")
    df = pd.read_csv(RAW, parse_dates=["created_at", "resolved_at"])
    df["resolution_hours"] = (df["resolved_at"] - df["created_at"]).dt.total_seconds() / 3600
    return df
