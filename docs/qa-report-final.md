# QA report: data-science capstone

Local VM, so I am both author and tester. The cases were written before each piece
was called finished. Results are filled in from a real run. All paths are relative to
`capstone/data-science/` unless they start with `week-`.

| ID | Area | Test | Expected | Result |
| --- | --- | --- | --- | --- |
| QA-01 | Data | `python3 scripts/generate.py` twice, compare `md5sum data/generated.csv` | Same hash both times (fixed seed) || PASS. Both runs `40a7b92f47517d8e4d18d552c19b94e5` |
| QA-02 | Data | Search `data/generated.csv` for `@`, and read 20 random descriptions | No emails, names or customers. Only site codes, device ids, routes || PASS. 0 lines contain `@`. Samples name only sites (DC-08), devices (HH-1520, PR-3724) and routes (R-253) |
| QA-03 | Load | `./scripts/load.sh` twice | `before=0 after=N`, then `before=N after=N`. Rows do not double || PASS. `before=0 after=11449`, then `before=11449 after=11449` (`evidence/load-counts.txt`) |
| QA-04 | Load | `./week-10/sql.sh "SELECT count(*) FROM tickets"` before and after loading | Unchanged (5). The app's table is untouched || PASS. Still 5 |
| QA-05 | Load | `./week-10/sql.sh "INSERT INTO incidents (title,category,status,created_at) VALUES ('t','network','closed',now())"` | Rejected by the CHECK constraint (closed without `resolved_at`) || PASS. `ERROR: new row for relation "incidents" violates check constraint "incidents_check"` |
| QA-06 | Extract | `./scripts/extract.sh`, then `wc -l output/raw.csv` | Rows = table count + 1 header. The script fails if they differ || PASS. 11,450 lines = 11,449 rows + header |
| QA-07 | Criterion 1 | `output/data_quality.csv` | row_count >= 10,000, days_covered >= 90, null_count_category = 0, closed_rows_missing_resolved_at = 0, every `pass` True || PASS. row_count 11449, days_covered 149.8, null_count_category 0, closed_rows_missing_resolved_at 0, no `False` |
| QA-08 | Criterion 1 | Break the data on purpose (blank one category in a copy of raw.csv) and run quality.py | Exits non-zero and names the failing check || PASS. Exit 1, `Data quality check FAILED: null_count_category` (run with `RAW_CSV=<copy>`, real outputs restored after) |
| QA-09 | Criterion 2 | Open the three analysis CSVs | weekly_volume has one row per week. resolution_by_category has median and p90 in hours. category_counts is sorted highest first || PASS. 22 weeks (first is partial and flagged `full_week=False`). Median and p90 in hours. Counts 3481, 2473, 2299, 1806, 1390 |
| QA-10 | Criterion 2 | Recompute one number by hand: `csvsql --query "select count(*) from raw where category='network'" output/raw.csv` | Matches category_counts.csv || PASS. csvsql gives 1390, category_counts.csv gives 1390 |
| QA-11 | Criterion 3 | Open each PNG | Title, both axis labels, units in the labels, synthetic-data note, text readable || PASS. All three have a title, both axis labels with units (count, hours log scale) and a "Synthetic data" note |
| QA-12 | Criterion 4 | `output/stats.txt` | Slope, p-value and a plain-English sentence saying what it does and does not mean || PASS. Slope +4.55/week, 95% CI +2.99 to +6.10, p = 1.6e-05, with a plain-English sentence on what it does and does not say |
| QA-13 | Criterion 5 | `report.md` | Two pages or less. Ends with a recommendation that gives a number of agents and the hours. Assumptions stated || PASS. About 980 words with tables (under two pages). Ends with Recommendation: 5 agents 07:00 to 10:00, 5 to 6 at +20%. Assumptions section present |
| QA-14 | Pipeline | `time ./run_all.sh` | Exits 0 within a few minutes, and every output file is regenerated || PASS. Exit 0 in 7 s, 11 output files rebuilt |
| QA-15 | Pipeline | Run `./run_all.sh` twice and diff the outputs | Identical CSVs and stats.txt || PASS. md5 of every CSV, stats.txt, staffing.txt and generated.csv identical across two runs |
| QA-16 | Rebuild | Fresh clone, follow only the README | Same row counts as data_quality.csv. Gaps logged in REBUILD-GAPS.md || TO DO. Clean-VM rebuild not run yet (REBUILD-GAPS.md #6) |
| QA-17 | Schema | Backup, then restore with the incidents table present | Restore succeeds and the incidents count matches || PASS. `scripts/schema_check.sh`: restored 11449 incidents and 5 tickets, matching live, with all 3 constraints (`evidence/schema-backup-restore.txt`) |
