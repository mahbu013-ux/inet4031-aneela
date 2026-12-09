#!/usr/bin/env python3
"""Step 15: staffing arithmetic, written to output/staffing.csv and output/staffing.txt.

agents needed in an hour = (incidents arriving per hour x hours of agent work per incident)
                           / share of the hour an agent spends on incidents

Arrival rates come from the data (last 4 full weeks, weekdays, by hour of day).
Handling time and utilisation are ASSUMPTIONS: the data has resolution time (how
long an incident stays open), not agent work time.
"""

import math

import pandas as pd

from common import OUTPUT, load_raw

HANDLING_MINUTES = 20     # assumed agent work per incident
UTILISATION = 0.75        # assumed share of an hour an agent spends on incidents
RECENT_WEEKS = 4          # use recent weeks, because volume is growing
STAFFED_HOURS = range(6, 18)   # 06:00-17:59, the weekday window covering both peaks
GROWTH = 1.20             # discussion question 5: volume 20% higher


def agents(rate):
    return rate * (HANDLING_MINUTES / 60) / UTILISATION


def main():
    df = load_raw()
    last_day = df["created_at"].max().normalize()
    # Last RECENT_WEEKS full weeks, Monday to Sunday, ending on the last Sunday in the data.
    end = last_day + pd.Timedelta(days=1) if last_day.day_of_week == 6 else \
        last_day - pd.Timedelta(days=last_day.day_of_week)
    start = end - pd.Timedelta(weeks=RECENT_WEEKS)
    recent = df[(df["created_at"] >= start) & (df["created_at"] < end)]
    weekdays = recent[recent["created_at"].dt.day_of_week < 5]
    n_days = weekdays["created_at"].dt.normalize().nunique()

    per_hour = (weekdays.groupby(weekdays["created_at"].dt.hour).size()
                .reindex(range(24), fill_value=0) / n_days).rename("arrivals_per_hour")
    table = per_hour.to_frame()
    table.index.name = "hour_of_day"
    table["agents_exact"] = table["arrivals_per_hour"].map(agents)
    table["agents_needed"] = table["agents_exact"].map(math.ceil)
    table["agents_at_plus_20pct"] = (table["arrivals_per_hour"] * GROWTH).map(agents).map(math.ceil)
    table.round(2).to_csv(OUTPUT / "staffing.csv")

    peak_hour = int(per_hour.idxmax())
    peak = per_hour.max()
    avg = per_hour[list(STAFFED_HOURS)].mean()
    night = per_hour[[h for h in range(24) if h not in STAFFED_HOURS]].mean()
    weekend = recent[recent["created_at"].dt.day_of_week >= 5]
    wk_hours = (weekend.groupby(weekend["created_at"].dt.hour).size()
                .reindex(range(24), fill_value=0) / weekend["created_at"].dt.normalize().nunique())
    wk_peak_hour, wk_peak = int(wk_hours.idxmax()), wk_hours.max()
    busy_hours = [h for h in STAFFED_HOURS if table.loc[h, "agents_needed"] == table["agents_needed"].max()]

    h = HANDLING_MINUTES / 60

    def line(label, rate):
        return (f"{label:<38} {rate:5.2f}/h x {h:.3f} h / {UTILISATION} = "
                f"{agents(rate):4.2f} -> {math.ceil(agents(rate))} agent" + ("" if math.ceil(agents(rate)) == 1 else "s"))

    text = f"""STAFFING ARITHMETIC
Window: weekdays from {start.date()} to {(end - pd.Timedelta(days=1)).date()} ({n_days} weekdays, last {RECENT_WEEKS} full weeks)
Inputs: handling time {HANDLING_MINUTES} min = {h:.3f} h per incident (assumed),
        utilisation {UTILISATION} (assumed), arrival rates measured from the data.

{line(f"Peak hour ({peak_hour:02d}:00)", peak)}
{line("Average staffed hour (06:00-18:00)", avg)}
{line("Average overnight hour", night)}
{line(f"Weekend peak hour ({wk_peak_hour:02d}:00)", wk_peak)}

At +20% volume:
{line(f"Peak hour ({peak_hour:02d}:00)", peak * GROWTH)}
{line("Average staffed hour (06:00-18:00)", avg * GROWTH)}
{line("Average overnight hour", night * GROWTH)}
{line(f"Weekend peak hour ({wk_peak_hour:02d}:00)", wk_peak * GROWTH)}

Hours needing the peak headcount today: {", ".join(f"{x:02d}:00" for x in busy_hours)}
"""
    (OUTPUT / "staffing.txt").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
