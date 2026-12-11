# ARCHITECTURE

```mermaid
flowchart LR
  subgraph VM["Ubuntu VM (VirtualBox, arm64)"]
    venv["~/data-science-venv<br/>pandas, scipy, matplotlib"]
    subgraph repo["capstone/data-science"]
      gen["scripts/generate.py<br/>(seed 4031)"] --> csv["data/generated.csv"]
      run["run_all.sh"]
      ana["quality.py, aggregate.py<br/>charts.py, stats.py, staffing.py"]
      out["output/<br/>CSVs, PNGs, stats.txt"]
    end
    backups["~/backups (cron backup.sh)"]
    subgraph k3s["k3s cluster"]
      subgraph default["namespace: default"]
        web["web Deployment (Flask)<br/>uses tickets table"]
        db[("db Deployment (Postgres)<br/>tickets, incidents (new)")]
        exp["db-exporter"]
      end
      subgraph mon["namespace: monitoring"]
        prom["Prometheus"]
      end
    end
  end

  csv -- "load.sh: kubectl exec + \copy" --> db
  db -- "extract.sh: kubectl exec + psql --csv" --> raw["output/raw.csv"]
  raw --> ana --> out
  run -. calls in order .-> gen & ana
  venv -. runs .-> ana
  web --> db
  exp --> db
  prom --> exp
  db -- pg_dump --> backups
```

## What we changed and why
| Change | Problem it serves | Evidence |
| --- | --- | --- |
| New table `incidents` in the existing Postgres (`CREATE TABLE IF NOT EXISTS`, CHECK constraints on `status` and `resolved_at`) | The `tickets` table has no category or resolution time, and only 5 rows. A separate table keeps the web app and its k6 performance gate unaffected | `evidence/load-counts.txt`, QA-04, QA-05 |
| `scripts/load.sh` (TRUNCATE + `\copy` in one transaction) | Reseeding must not append duplicate rows, and a failed load must not empty the table | `evidence/load-counts.txt` (two runs, same count) |
| `scripts/extract.sh` with a row-count check | A hand-exported CSV is a rebuild gap. `kubectl exec -i` silently cut the export to 703 rows | `REBUILD-GAPS.md` #1 |
| `scripts/schema_check.sh` (dump to a file in the pod, restore into a scratch database `restore_test`, compare, drop) | Prove the backups still restore now that the schema has a new table, without the `kubectl exec -i` stream that hangs `backup.sh` | `evidence/schema-backup-restore.txt`, `REBUILD-GAPS.md` #3 |
| Python venv `~/data-science-venv` | Analysis libraries, kept out of the system Python | `requirements.txt`, `TOOL-VERSIONS.txt` |

No change was made to the web app, its image, the OpenTofu config or Prometheus.
