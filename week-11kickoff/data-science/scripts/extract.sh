#!/usr/bin/env bash
# Export the incidents table to output/raw.csv with psql --csv, through kubectl exec.
# Usage: ./scripts/extract.sh

set -euo pipefail
export PATH="/usr/local/bin:/usr/bin:/bin:$PATH"
export KUBECONFIG="${KUBECONFIG:-$HOME/.kube/config}"

HERE="$(cd "$(dirname "$0")/.." && pwd)"
OUT="$HERE/output/raw.csv"
mkdir -p "$HERE/output"

# No -i: with stdin attached but empty, kubectl exec can close early and cut the output
# short (we saw 703 of 11449 rows), so the count is checked against the table below.
# Write to a temporary file first, so a failed export never leaves a half file behind.
kubectl exec deploy/db -- sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -v ON_ERROR_STOP=1 --csv "$@"' sh \
  -c "SELECT id, title, category, status, description,
             to_char(created_at AT TIME ZONE 'UTC', 'YYYY-MM-DD\"T\"HH24:MI:SS\"Z\"') AS created_at,
             to_char(resolved_at AT TIME ZONE 'UTC', 'YYYY-MM-DD\"T\"HH24:MI:SS\"Z\"') AS resolved_at
      FROM incidents ORDER BY id" > "$OUT.partial"
expected="$(kubectl exec deploy/db -- sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -tA -c "SELECT count(*) FROM incidents"')"
got="$(( $(wc -l < "$OUT.partial") - 1 ))"
if [ "$got" -ne "$expected" ]; then
  rm -f "$OUT.partial"
  echo "Export incomplete: $got rows written, table has $expected" >&2
  exit 1
fi
mv "$OUT.partial" "$OUT"
echo "extracted $got rows to $OUT"
