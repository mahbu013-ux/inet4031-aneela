# RUNBOOK: incident analysis pipeline

All commands run from `capstone/data-science/` on the VM unless noted.

## Operate
| Task | Command |
| --- | --- |
| Rebuild every CSV, PNG and stats file | `./run_all.sh` |
| Force a reload of the table first | `RELOAD=1 ./run_all.sh` |
| Regenerate the dataset only | `~/data-science-venv/bin/python scripts/generate.py` |
| Load into Postgres only | `./scripts/load.sh` |
| Export `output/raw.csv` only | `./scripts/extract.sh` |
| Prove a backup restores (scratch database, live data untouched) | `./scripts/schema_check.sh` |

`run_all.sh` loads the table only when its row count differs from `data/generated.csv`,
so it is safe to run as often as you like. It takes well under a minute.

## Check
| What | Command | Healthy looks like |
| --- | --- | --- |
| Cluster up | `kubectl get nodes` | `Ready` |
| Database pod up | `kubectl get pods -l app=db` | `1/1 Running` |
| Table loaded | `../../week-10/sql.sh "SELECT count(*), min(created_at), max(created_at) FROM incidents"` | Same row count as `output/data_quality.csv` |
| Data quality | `cat output/data_quality.csv` | Every `pass` is `True` |
| Load history | `cat evidence/load-counts.txt` | `after` equals `expected` on every line |
| Python env | `~/data-science-venv/bin/python -c "import pandas, scipy, matplotlib"` | No output |

## Recover
| Symptom | Cause | Fix |
| --- | --- | --- |
| `No Python at ~/data-science-venv/bin/python` | Venv missing (new VM) | Run the venv steps in the top-level README |
| `relation "incidents" does not exist` or 0 rows | New VM or restored older backup | `./run_all.sh` loads it automatically, or run `./scripts/load.sh` |
| `Export incomplete: N rows written, table has M` | `kubectl exec` stream cut short | Rerun `./scripts/extract.sh`. If it keeps happening, check the db pod with `kubectl describe pod -l app=db` |
| `Data quality check FAILED: ...` | Bad or partial data in the table | `RELOAD=1 ./run_all.sh` |
| `error: unable to upgrade connection` or `deploy/db not found` | Cluster still starting after boot | Wait, then `kubectl wait --for=condition=Ready pod -l app=db --timeout=120s` |
| Need to undo the load entirely | | `../../week-10/sql.sh "DROP TABLE incidents"`. The app does not use this table |
| `backup.log` shows `another backup is running, skipping` for hours | A backup run is stuck holding `~/.backup.lock` (REBUILD-GAPS.md #3) | `pgrep -af week-9/backup.sh`, kill the stuck run, then `../../week-9/backup.sh` and `../../week-9/check.sh`. Never stream a dump into the pod over `kubectl exec -i`: use `kubectl cp` |
| Database lost | | `../../week-9/restore.sh` (newest backup in `~/backups`), then `./run_all.sh` |

## Before changing the database
Run `../../week-9/backup.sh` first. The incidents table is included in every backup.
