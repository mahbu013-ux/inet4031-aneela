#!/usr/bin/env bash
# Back up the database to ~/backups, check the file, and keep only the newest few.
# Safe to run by hand or from cron. Usage: ./week-9/backup.sh

set -eu

# Same PATH and settings whether you run it by hand or cron runs it.
export PATH="/usr/local/bin:/usr/bin:/bin:$PATH"
export KUBECONFIG="${KUBECONFIG:-$HOME/.kube/config}"
umask 077

BACKUPS="$HOME/backups"
KEEP=12

log() { echo "$(date '+%Y-%m-%d %H:%M:%S') $*"; }
trap 'log "FAILED. Nothing was kept, and the next run tries again."' ERR

# Take turns: only one backup at a time.
exec 9>"$HOME/.backup.lock"
if ! flock -n 9; then
  log "another backup is running, skipping"
  exit 0
fi

# A VM that was just booted may not have its cluster or database up yet.
if ! kubectl get nodes >/dev/null 2>&1; then
  log "WAITING: the cluster is not answering yet (is k3s running?)"
  exit 0
fi
if ! kubectl wait --for=condition=Ready pod -l app=db --timeout=30s >/dev/null 2>&1; then
  log "WAITING: the database pod is not ready yet"
  exit 0
fi

mkdir -p "$BACKUPS"
FILE="$BACKUPS/db-$(date +%Y%m%d-%H%M%S).dump"
PARTIAL="$FILE.partial"
trap 'rm -f "$PARTIAL"' EXIT

# Dump to a file inside the pod, check it there, then copy it out. Nothing is streamed into
# the pod: on this VM `kubectl exec -i ... < dump` hangs once the dump is a few hundred KB,
# and a hung run held the lock for 9 hours. timeout makes a stuck kubectl fail instead.
POD="$(kubectl get pod -l app=db -o jsonpath='{.items[0].metadata.name}')"
IN_POD=/tmp/backup.dump
timeout 120 kubectl exec "$POD" -- sh -c "pg_dump -U \"\$POSTGRES_USER\" -d \"\$POSTGRES_DB\" --format=custom -f $IN_POD"

# Check it before keeping it. A file you cannot read is not a backup, and a dump
# of an empty database must not replace the good ones.
listing="$(timeout 120 kubectl exec "$POD" -- pg_restore --list "$IN_POD")"
tables="$(printf '%s\n' "$listing" | grep -c ' TABLE DATA ' || true)"
if [ "$tables" -eq 0 ]; then
  log "SKIPPED: the database has no tables, so the existing backups are kept as they are"
  exit 1
fi

# Copy to a temporary name first, so a half-copied file never looks like a backup.
timeout 120 kubectl cp "$POD:$IN_POD" "$PARTIAL" >/dev/null
kubectl exec "$POD" -- rm -f "$IN_POD"
if [ ! -s "$PARTIAL" ]; then
  log "FAILED: copying the dump out of the pod produced an empty file"
  exit 1
fi

mv "$PARTIAL" "$FILE"

# Keep the newest $KEEP backups and delete the rest.
ls -1t "$BACKUPS"/db-*.dump | tail -n +$((KEEP + 1)) | xargs -r rm --

log "backed up ${FILE##*/} ($(du -h "$FILE" | cut -f1), $tables table(s)), keeping the newest $KEEP"
