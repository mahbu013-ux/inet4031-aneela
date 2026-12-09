#!/usr/bin/env bash
# Restore the database from a backup file.
# Usage: ./week-9/restore.sh [backup-file]
# With no file, it uses the newest backup in ~/backups.

set -eu

export PATH="/usr/local/bin:/usr/bin:/bin:$PATH"
export KUBECONFIG="${KUBECONFIG:-$HOME/.kube/config}"

FILE="${1:-}"
if [ -z "$FILE" ]; then
  FILE="$(ls -1t "$HOME"/backups/db-*.dump 2>/dev/null | head -n 1 || true)"
fi
if [ -z "$FILE" ] || [ ! -s "$FILE" ]; then
  echo "No backup file found. Pass one as an argument: ./week-9/restore.sh ~/backups/<file>" >&2
  exit 1
fi

echo "Restoring from $FILE"
# Copy the file into the pod and restore from there. Streaming it over `kubectl exec -i`
# hangs on this VM once the dump is a few hundred KB.
POD="$(kubectl get pod -l app=db -o jsonpath='{.items[0].metadata.name}')"
kubectl cp "$FILE" "$POD:/tmp/restore.dump" >/dev/null
kubectl exec "$POD" -- sh -c 'pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --clean --if-exists --no-owner --exit-on-error /tmp/restore.dump'
kubectl exec "$POD" -- rm -f /tmp/restore.dump

echo "Restore finished. Rows now:"
"$(dirname "$0")/sql.sh"
