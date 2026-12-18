#!/bin/bash
# Restore one fresh database dump onto the primary under a drill name, check
# that tables came back, then drop the drill database. Run on prox1.
set -euo pipefail

SRC_DB="${SRC_DB:-semaphore}"
DRILL_DB="${SRC_DB}_restore_drill"
DEST="${DEST:-/mnt/pve/truenas-backups/database/postgres}"
LOG="${LOG:-/var/log/pg-restore-drill.log}"

log() { echo "$(date -u '+%Y-%m-%dT%H:%M:%SZ') $*" | tee -a "$LOG"; }

guest_node() {
  local id="$1"
  pvesh get /cluster/resources --type vm --output-format json \
    | python3 -c 'import json,sys
want=int(sys.argv[1])
for r in json.load(sys.stdin):
    if r.get("type")=="lxc" and int(r.get("vmid",-1))==want:
        print(r.get("node",""))
        break
' "$id"
}

recovery() {
  ssh -n -o BatchMode=yes -o ConnectTimeout=8 "$1" \
    "pct exec $2 -- su - postgres -c \"psql -tAc 'SELECT pg_is_in_recovery();'\"" \
    | python3 -c 'import sys,re
s=re.sub(r"\x1b\[[0-9;]*[A-Za-z]","",sys.stdin.read())
lines=[ln.strip() for ln in s.splitlines() if ln.strip() in ("t","f")]
print(lines[-1] if lines else (s.strip()[-1:] if s.strip()[-1:] in "tf" else ""))'
}

N131="$(guest_node 131)"; N151="$(guest_node 151)"
R131="$(recovery "$N131" 131 || true)"; R151="$(recovery "$N151" 151 || true)"
if [[ "$R131" == "f" ]]; then NODE="$N131"; ID=131
elif [[ "$R151" == "f" ]]; then NODE="$N151"; ID=151
else
  log "ABORT no writable primary"
  exit 1
fi

DUMP="$(ls -1t "$DEST"/${SRC_DB}-*.sql.gz 2>/dev/null | head -1 || true)"
if [[ -z "$DUMP" ]]; then
  log "ABORT no dump for ${SRC_DB} in ${DEST}"
  exit 1
fi

log "RESTORE $DUMP onto CT${ID} as ${DRILL_DB}"
ssh -n -o BatchMode=yes "$NODE" "pct exec $ID -- su - postgres -c \"psql -c \\\"SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname='${DRILL_DB}';\\\"\"" >/dev/null || true
ssh -n -o BatchMode=yes "$NODE" "pct exec $ID -- su - postgres -c \"dropdb --if-exists ${DRILL_DB}\""
ssh -n -o BatchMode=yes "$NODE" "pct exec $ID -- su - postgres -c \"createdb ${DRILL_DB}\""
gzip -dc "$DUMP" > /tmp/${DRILL_DB}.sql
scp -q -o BatchMode=yes /tmp/${DRILL_DB}.sql "$NODE:/tmp/${DRILL_DB}.sql"
ssh -n -o BatchMode=yes "$NODE" "pct push $ID /tmp/${DRILL_DB}.sql /tmp/${DRILL_DB}.sql && pct exec $ID -- su - postgres -c \"psql -v ON_ERROR_STOP=1 -d ${DRILL_DB} -f /tmp/${DRILL_DB}.sql\"" >/tmp/pg-restore-drill.out
ssh -n -o BatchMode=yes "$NODE" "rm -f /tmp/${DRILL_DB}.sql; pct exec $ID -- rm -f /tmp/${DRILL_DB}.sql" || true
rm -f /tmp/${DRILL_DB}.sql

TABLES="$(ssh -n -o BatchMode=yes "$NODE" \
  "pct exec $ID -- su - postgres -c \"psql -tAc \\\"SELECT count(*) FROM information_schema.tables WHERE table_schema='public';\\\" ${DRILL_DB}\"" \
  | awk '/^[0-9]+$/{n=$1} END{print n+0}')"
ssh -n -o BatchMode=yes "$NODE" "pct exec $ID -- su - postgres -c \"dropdb --if-exists ${DRILL_DB}\""

if [[ "${TABLES:-0}" -lt 1 ]]; then
  log "FAIL ${DRILL_DB} restored with ${TABLES:-0} public tables"
  exit 1
fi
log "SUCCESS ${SRC_DB} restored as ${DRILL_DB} tables=${TABLES} and dropped"
