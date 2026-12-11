#!/usr/bin/env bash
# One command to rebuild every output: generate -> load (only if needed) -> extract ->
# quality -> aggregate -> charts -> stats -> staffing.
# Usage: ./run_all.sh            (from capstone/data-science, or any directory)
#        RELOAD=1 ./run_all.sh   (force a reload of the incidents table)

set -euo pipefail
export PATH="/usr/local/bin:/usr/bin:/bin:$PATH"
export KUBECONFIG="${KUBECONFIG:-$HOME/.kube/config}"

cd "$(dirname "$0")"
PY="${PYTHON:-$HOME/data-science-venv/bin/python}"
[ -x "$PY" ] || { echo "No Python at $PY. Create the venv first (see README)." >&2; exit 1; }

step() { echo; echo "== $* =="; }
start=$(date +%s)

step "1/8 generate"
"$PY" scripts/generate.py

step "2/8 load (skipped if the table already matches)"
expected="$(( $(wc -l < data/generated.csv) - 1 ))"
have="$(kubectl exec deploy/db -- sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -tA -c "SELECT count(*) FROM incidents"' 2>/dev/null || echo missing)"
if [ "${RELOAD:-0}" = 1 ] || [ "$have" != "$expected" ]; then
  echo "incidents table has '$have' rows, want $expected: loading"
  ./scripts/load.sh
else
  echo "incidents table already has $have rows"
fi

step "3/8 extract";   ./scripts/extract.sh
step "4/8 quality";   "$PY" scripts/quality.py
step "5/8 aggregate"; "$PY" scripts/aggregate.py
step "6/8 charts";    "$PY" scripts/charts.py
step "7/8 stats";     "$PY" scripts/stats.py
step "8/8 staffing";  "$PY" scripts/staffing.py

echo; echo "All outputs rebuilt in $(( $(date +%s) - start ))s:"; ls -1 output
