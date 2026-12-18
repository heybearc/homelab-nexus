#!/bin/bash
# Dump every application database on the writable Postgres node and copy the
# files to TrueNAS. Run on prox1. The replica is read-only, so this follows
# whichever guest currently reports pg_is_in_recovery = f.
set -euo pipefail

DEST="${DEST:-/mnt/pve/truenas-backups/database/postgres}"
KEEP_DAYS="${KEEP_DAYS:-14}"
STAMP="$(date +%Y%m%d-%H%M%S)"
LOG="${LOG:-/var/log/postgres-backup.log}"

log() { echo "$(date '+%Y-%m-%dT%H:%M:%S%z') $*" | tee -a "$LOG"; }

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
  local node="$1" id="$2"
  ssh -n -o BatchMode=yes -o ConnectTimeout=8 "$node" \
    "pct exec $id -- su - postgres -c \"psql -tAc 'SELECT pg_is_in_recovery();'\"" \
    | python3 -c 'import sys,re
s=re.sub(r"\x1b\[[0-9;]*[A-Za-z]","",sys.stdin.read())
lines=[ln.strip() for ln in s.splitlines() if ln.strip() in ("t","f")]
print(lines[-1] if lines else (s.strip()[-1:] if s.strip()[-1:] in "tf" else ""))'
}

N131="$(guest_node 131)"
N151="$(guest_node 151)"
R131="$(recovery "$N131" 131 || true)"
R151="$(recovery "$N151" 151 || true)"

if [[ "$R131" == "f" && "$R151" == "t" ]]; then
  NODE="$N131"; ID=131
elif [[ "$R151" == "f" && "$R131" == "t" ]]; then
  NODE="$N151"; ID=151
else
  log "ABORT roles unclear CT131=${R131:-empty} CT151=${R151:-empty}"
  exit 1
fi

mkdir -p "$DEST"
WORKDIR="$(mktemp -d /tmp/pgdump.XXXXXX)"
trap 'rm -rf "$WORKDIR"' EXIT

mapfile -t DBS < <(ssh -n -o BatchMode=yes "$NODE" \
  "pct exec $ID -- su - postgres -c \"psql -tAc \\\"SELECT datname FROM pg_database WHERE datistemplate = false AND datname <> 'postgres' AND datname NOT LIKE 'prisma_migrate_shadow%' ORDER BY 1;\\\"\"" \
  | awk '/^[a-zA-Z0-9_]+$/')

if [[ "${#DBS[@]}" -eq 0 ]]; then
  log "ABORT no databases listed on CT${ID}"
  exit 1
fi

log "DUMP primary=CT${ID} databases=${#DBS[@]}"
fail=0
ok=0
for db in "${DBS[@]}"; do
  out="${WORKDIR}/${db}-${STAMP}.sql.gz"
  if ssh -n -o BatchMode=yes "$NODE" "pct exec $ID -- bash -c 'su - postgres -c \"pg_dump --no-owner --format=plain $db\" > /tmp/${db}.sql'" \
    && ssh -n -o BatchMode=yes "$NODE" "pct pull $ID /tmp/${db}.sql /tmp/${db}.sql" \
    && scp -q -o BatchMode=yes "$NODE:/tmp/${db}.sql" "/tmp/${db}.sql" \
    && gzip -c "/tmp/${db}.sql" > "$out"; then
    ssh -n -o BatchMode=yes "$NODE" "rm -f /tmp/${db}.sql; pct exec $ID -- rm -f /tmp/${db}.sql" || true
    rm -f "/tmp/${db}.sql"
    if [[ ! -s "$out" ]]; then
      log "FAIL $db empty dump"
      fail=$((fail + 1))
      rm -f "$out"
      continue
    fi
    cp "$out" "$DEST/"
    ok=$((ok + 1))
    log "OK $db $(du -h "$out" | awk '{print $1}')"
  else
    log "FAIL $db"
    fail=$((fail + 1))
    rm -f "$out"
  fi
done

find "$DEST" -name '*.sql.gz' -mtime +"$KEEP_DAYS" -delete
log "DONE ok=${ok} fail=${fail} dest=${DEST}"
[[ "$fail" -eq 0 ]]
