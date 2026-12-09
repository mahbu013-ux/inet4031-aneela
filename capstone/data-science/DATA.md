# DATA.md: the incident dataset

Written before any code. It records what each column means, how it is generated,
and what I planted on purpose, so the analysis can be checked against the plan.

## The question
Dana runs IT support for a logistics operation (warehouses, drivers, dispatch).
She wants to know **how many support agents to staff, in which hours, and for
which kinds of incident**. Our real `tickets` table has 5 rows, no category and no
resolution time, so it cannot answer that. We generate a realistic synthetic dataset.

## Where the data lives (Path A: database)
- `scripts/generate.py` writes `data/generated.csv` (fixed seed, same file every run).
- `scripts/load.sh` loads it into a **new table `incidents`** in the existing Postgres
  database (`deploy/db`), with `CREATE TABLE IF NOT EXISTS` and `TRUNCATE` + `\copy`
  in one transaction. Running it twice gives the same 11k rows, not 22k.
- `scripts/extract.sh` exports `output/raw.csv` from the database with `psql --csv`.
  Every analysis step reads `raw.csv`, never `generated.csv`.

**Why a database and why a new table:** the rest of the course runs on this
database (backups, the exporter, Prometheus), so loading the data there exercises the
real path, and the extract script proves the data survives a round trip. A separate
table instead of `ALTER TABLE tickets ADD COLUMN ...` keeps the web app's home page and
its k6 performance gate unaffected, and makes a clean reseed a simple `TRUNCATE`.

## Columns
| Column | Type | Plan |
| --- | --- | --- |
| `id` | serial | Assigned by Postgres. |
| `title` | text | Picked from a per-category title list (about 8 per category). |
| `category` | text, NOT NULL | One of 5 logistics categories (below). Never blank. |
| `status` | text | `open`, `in_progress` or `closed`, driven by age (below). |
| `description` | text | Template text with a fake site code (`DC-03`), device id (`HH-4821`) or route (`R-117`). No people. |
| `created_at` | timestamptz | 150 days, 2026-07-10 to 2026-12-06 (UTC). |
| `resolved_at` | timestamptz | Set when, and only when, `status = closed`. Blank otherwise. |

Resolution time is derived, not stored: `resolved_at - created_at`, in hours.

## What I am deliberately planting
1. **Categories and mix.** Scanners/handhelds 30%, dispatch app 22%,
   printers/labels 20%, logins/access 16%, network 12%.
2. **Arrival pattern.** Weekdays carry about 3x the volume of weekend days. Within a
   day, volume follows warehouse shifts: a morning peak 07:00 to 10:00 (shift start,
   devices being picked up) and a smaller one 13:00 to 15:00, with little overnight.
3. **Growth.** About **1% more incidents each week** (compounded), roughly 23% over the
   150 days, so there is a trend for the statistics step to find.
4. **Resolution time.** Lognormal (right-skewed, long tail) with a different typical
   value per category. Planted medians: logins/access 1.5 h, printers/labels 4 h,
   scanners/handhelds 6 h, dispatch app 10 h, network 18 h. Network has the widest spread.
5. **Status.** An incident is closed if its resolution time has elapsed by the
   snapshot time (2026-12-07 00:00 UTC). So old incidents are almost all closed and
   the newest are mostly open or in progress. 1% of incidents are planted as
   "forgotten": never closed, whatever their age.
6. **Counts.** Daily counts are Poisson around the expected value, so weeks wobble.

## Honesty section: limits of this data
- **The data is synthetic.** Every pattern above is one I put in. If the analysis
  "finds" a 1% weekly growth or network being slowest, that shows the pipeline works.
  It is not a fact about any real operation.
- Resolution time is how long an incident stays open. It is **not** how long an agent
  works on it. The dataset has no agent work time, so the staffing model uses an
  assumed handling time (stated in `report.md`).
- There are no holidays, outages, seasonal peaks, reopened tickets, priorities or
  agent names. Real data would have all of these.
- Open incidents have no resolution time, so per-category resolution statistics are
  computed on closed incidents only. That slightly favours fast categories near the
  end of the window. The effect is small because only the last few days are mostly open.
- No real names, emails, customers or addresses appear anywhere.
