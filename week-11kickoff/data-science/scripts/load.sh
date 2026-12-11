#!/usr/bin/env bash
# Load data/generated.csv into the incidents table in the cluster's Postgres.
# Safe to run twice: the table is created only if missing, and the reload is
# TRUNCATE + \copy in one transaction, so a failed load leaves the old rows in place.
# Row counts before and after are appended to evidence/load-counts.txt.
# Usage: ./scripts/load.sh

set -euo pipefail
export PATH="/usr/local/bin:/usr/bin:/bin:$PATH"
export KUBECONFIG="${KUBECONFIG:-$HOME/.kube/config}"

HERE="$(cd "$(dirname "$0")/.." && pwd)"
CSV="$HERE/data/generated.csv"
LOG="$HERE/evidence/load-counts.txt"
mkdir -p "$HERE/evidence"

[ -s "$CSV" ] || { echo "Missing $CSV. Run: python3 scripts/generate.py" >&2; exit 1; }

psql_in_pod() {
  kubectl exec -i deploy/db -- sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -v ON_ERROR_STOP=1 -q "$@"' sh "$@"
}

psql_in_pod -c "CREATE TABLE IF NOT EXISTS incidents (
  id          serial PRIMARY KEY,
  title       text NOT NULL,
  category    text NOT NULL,
  status      text NOT NULL CHECK (status IN ('open','in_progress','closed')),
  description text,
  created_at  timestamptz NOT NULL,
  resolved_at timestamptz,
  CHECK ((status = 'closed') = (resolved_at IS NOT NULL))
)"

before="$(psql_in_pod -tA -c 'SELECT count(*) FROM incidents')"
psql_in_pod -1 \
  -c 'TRUNCATE incidents RESTART IDENTITY' \
  -c '\copy incidents (title, category, status, description, created_at, resolved_at) FROM STDIN WITH (FORMAT csv, HEADER true)' \
  < "$CSV"
after="$(psql_in_pod -tA -c 'SELECT count(*) FROM incidents')"
expected="$(( $(wc -l < "$CSV") - 1 ))"

line="$(date -u '+%Y-%m-%d %H:%M:%S UTC') incidents rows before=$before after=$after expected=$expected"
echo "$line" | tee -a "$LOG"
[ "$after" -eq "$expected" ] || { echo "Row count mismatch" >&2; exit 1; }
