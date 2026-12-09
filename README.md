# inet4031

Course work for INET 4031: a Flask ticket app (`week-3`, `week-4`) running in a k3s cluster
with Postgres, Prometheus, backups and a load-test gate (`week-5` to `week-10`), plus the
data-science capstone (`capstone/data-science`).

## How to run this

### 1. The platform (VM, cluster, app, database)
Set the VM up the way the course did, following the week READMEs in order:
`week-4` (app and image), `week-5` (OpenTofu), `week-6` (Prometheus, `pq.sh`),
`week-8`, `week-9` (backups, `backup.sh` in cron), `week-10` (`sql.sh`, k6).
Check it before going on:

```bash
kubectl get nodes                                  # Ready
kubectl get pods                                   # db and web Running
./week-10/sql.sh "SELECT count(*) FROM tickets"    # the database answers
```

### 2. The capstone pipeline
```bash
sudo apt-get install -y python3-venv jq            # if missing
python3 -m venv ~/data-science-venv
~/data-science-venv/bin/pip install --upgrade pip
~/data-science-venv/bin/pip install -r capstone/data-science/requirements.txt

./capstone/data-science/run_all.sh
```

`run_all.sh` generates the dataset from a fixed seed and loads it into the `incidents` table
(only if the table is missing or has the wrong row count). It then exports `output/raw.csv`
and rebuilds every CSV, chart and `stats.txt` in `capstone/data-science/output/`. It takes
well under a minute.

### 3. Check it worked
```bash
cat capstone/data-science/output/data_quality.csv   # every pass = True, row_count = 11449
ls capstone/data-science/output/*.png               # three charts
```

More detail:
- `capstone/data-science/RUNBOOK.md`: operating, checking and recovering the pipeline.
- `capstone/data-science/ARCHITECTURE.md`: how the pieces fit together.
- `capstone/data-science/REBUILD-GAPS.md`: what broke on a rebuild and how it was fixed.
- `capstone/data-science/report.md`: the staffing recommendation.
