#!/bin/bash
# Keep pg_receivewal running against the current primary and copy finished
# segments to TrueNAS. Run on prox1. Does not restart Postgres.
set -euo pipefail

LOCAL_DIR="${LOCAL_DIR:-/var/lib/pg-wal-archive}"
DEST="${DEST:-/mnt/pve/truenas-backups/database/wal}"
SLOT="${SLOT:-wal_archive}"
LOG="${LOG:-/var/log/pg-wal-archive.log}"
PASSFILE=/root/.pg-wal-archive.pgpass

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
if [[ "$R131" == "f" ]]; then P_NODE="$N131"; P_ID=131; P_IP=10.92.3.21; R_NODE="$N151"; R_ID=151
elif [[ "$R151" == "f" ]]; then P_NODE="$N151"; P_ID=151; P_IP=10.92.3.31; R_NODE="$N131"; R_ID=131
else
  log "ABORT no writable primary"
  exit 1
fi

mkdir -p "$LOCAL_DIR" "$DEST"
chmod 700 "$LOCAL_DIR"

if [[ ! -s "$PASSFILE" ]]; then
  scp -q -o BatchMode=yes /usr/local/sbin/pg-repl-pass.py "$R_NODE:/root/pg-repl-pass.py"
  ssh -n -o BatchMode=yes "$R_NODE" "pct push $R_ID /root/pg-repl-pass.py /root/pg-repl-pass.py && pct exec $R_ID -- bash -c 'python3 /root/pg-repl-pass.py > /root/repl.pass && chmod 600 /root/repl.pass'"
  ssh -n -o BatchMode=yes "$R_NODE" "pct pull $R_ID /root/repl.pass /root/.pg-wal-archive.pass && chmod 600 /root/.pg-wal-archive.pass"
  scp -q -o BatchMode=yes "$R_NODE:/root/.pg-wal-archive.pass" /root/.pg-wal-archive.pass
  PASS="$(cat /root/.pg-wal-archive.pass)"
  rm -f /root/.pg-wal-archive.pass
  ssh -n -o BatchMode=yes "$R_NODE" "rm -f /root/.pg-wal-archive.pass; pct exec $R_ID -- rm -f /root/repl.pass" || true
  if [[ -z "$PASS" ]]; then
    log "ABORT replicator password missing"
    exit 1
  fi
  umask 077
  printf '10.92.3.21:5432:replication:replicator:%s\n10.92.3.31:5432:replication:replicator:%s\n10.92.3.23:5432:replication:replicator:%s\n' "$PASS" "$PASS" "$PASS" > "$PASSFILE"
  unset PASS
fi

# Keep WAL from filling the primary if the receiver is down.
ssh -n -o BatchMode=yes "$P_NODE" "pct exec $P_ID -- su - postgres -c \"psql -c \\\"ALTER SYSTEM SET max_slot_wal_keep_size = '8GB';\\\"\"" >/dev/null
ssh -n -o BatchMode=yes "$P_NODE" "pct exec $P_ID -- su - postgres -c \"psql -c \\\"SELECT pg_reload_conf();\\\"\"" >/dev/null

SLOT_EXISTS="$(ssh -n -o BatchMode=yes "$P_NODE" \
  "pct exec $P_ID -- su - postgres -c \"psql -tAc \\\"SELECT 1 FROM pg_replication_slots WHERE slot_name='${SLOT}';\\\"\"" \
  | awk '/^1$/{v=1} END{print v+0}')"
if [[ "$SLOT_EXISTS" != "1" ]]; then
  ssh -n -o BatchMode=yes "$P_NODE" \
    "pct exec $P_ID -- su - postgres -c \"psql -c \\\"SELECT pg_create_physical_replication_slot('${SLOT}');\\\"\"" >/dev/null
  log "created slot ${SLOT} on CT${P_ID}"
fi

if ! pgrep -f "pg_receivewal .*${SLOT}" >/dev/null 2>&1; then
  export PGPASSFILE="$PASSFILE"
  nohup pg_receivewal -h "$P_IP" -U replicator -D "$LOCAL_DIR" -S "$SLOT" --synchronous >>"$LOG" 2>&1 &
  sleep 2
  if pgrep -f "pg_receivewal .*${SLOT}" >/dev/null 2>&1; then
    log "started pg_receivewal from ${P_IP}"
  else
    log "ABORT pg_receivewal did not stay up"
    exit 1
  fi
fi

# Copy completed segments only. The active file still ends in .partial.
find "$LOCAL_DIR" -type f ! -name '*.partial' -mmin +1 -print0 \
  | xargs -0 -r -I{} cp -n {} "$DEST/"
find "$LOCAL_DIR" -type f ! -name '*.partial' -mtime +2 -delete
find "$DEST" -type f -mtime +7 -delete
log "synced wal files local=$(find "$LOCAL_DIR" -type f ! -name '*.partial' | wc -l) dest=$(find "$DEST" -type f | wc -l)"
