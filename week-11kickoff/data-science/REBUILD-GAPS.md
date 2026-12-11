# REBUILD-GAPS

Every place the pipeline did not rebuild from the repository alone, what happened, and the fix.

| # | Gap | What happened | Fix | Status |
| --- | --- | --- | --- | --- |
| 1 | Export cut short | `kubectl exec -i deploy/db -- psql --csv ...` wrote 703 of 11,449 rows and still exited 0. With stdin attached but empty, the stream can close early | `scripts/extract.sh` runs without `-i`, writes to a `.partial` file, and fails unless the row count matches the table | Fixed |
| 2 | Empty database on a new VM | A fresh VM has the `tickets` table from the app but no `incidents` table, so the extract fails | `run_all.sh` compares the table's row count with `data/generated.csv` and runs `scripts/load.sh` when they differ. `load.sh` creates the table if it is missing | Fixed |
| 3 | Backups stopped after the load | The cron run at 14:35 after the load hung while holding `~/.backup.lock`, so every run until 23:35 logged "another backup is running, skipping". The next run, at 23:38, failed with `websocket: close 1006 ... unexpected EOF`. `backup.sh` streams the dump back into the pod over `kubectl exec -i` for `pg_restore --list`. That was fine at 8 KB, but the dump is 264 KB once `incidents` exists, and the stream breaks on this memory-starved VM (3.3 GB RAM, swap in use, load average about 11). The crontab also lists `backup.sh` twice, so two runs start together every 5 minutes | `week-9/backup.sh` now runs `pg_dump -f` and `pg_restore --list` on a file inside the pod, then copies it out with `kubectl cp`, with a 120 s `timeout` on each step so a stuck run cannot hold the lock. `restore.sh` and `check.sh` copy the file in with `kubectl cp` instead of streaming it. The hung run was cleared and the duplicate crontab line removed. Verified: `backup.sh` kept `db-20261209-235324.dump` (260K, 2 tables) in 4 s, and `week-9/check.sh` passes all 5 checks | Fixed |
| 4 | No top-level README | The plan says to follow "only your README", but the repo had no top-level README, only per-week ones | Added `README.md` at the repo root with a "How to run this" section | Fixed |
| 5 | Python environment is not in the repo | `~/data-science-venv` lives on the VM. A new VM has no pandas or scipy, and `run_all.sh` stops with "No Python at ..." | README lists the venv commands and `pip install -r capstone/data-science/requirements.txt` | Fixed |
| 6 | Clean-VM rebuild not done yet | The rebuild on a new VirtualBox VM, following only the README, has not been run | Run it, then add each new failure here as a new row | **To do** |

Not a gap for this project: Prometheus history is lost when its pod restarts (see
`week-10/README.md`), but no analysis output depends on it.

## Proof of life (fill in after the clean-VM rebuild)
- `./capstone/data-science/run_all.sh` exit code:
- `row_count` in the new `output/data_quality.csv`:
- Matches the committed value (11449)?
