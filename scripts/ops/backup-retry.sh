#!/bin/bash
# Retry a failed PBS/vzdump once after the guest lock is clear.
# Run on prox1. One retry per guest per day.
set -u
export PATH="/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"

SSH_OPTS=(-o BatchMode=yes -o ConnectTimeout=10)
LOG="${LOG:-/var/log/backup-retry.log}"
STATE_DIR=/etc/patch-cadence
STATE="$STATE_DIR/backup-retry.state"
NTFY="${NTFY_URL:-https://push.cloudigan.net/homelab-patches}"
KEEP_STOPPED="101 190 191"
TODAY="$(date +%F)"

mkdir -p "$STATE_DIR"
touch "$STATE"

log() { echo "$(date -u '+%Y-%m-%dT%H:%M:%SZ') $*" | tee -a "$LOG"; }

notify() {
  local pri="$1" title="$2" body="$3"
  curl -fsS -m 10 -H "Title: $title" -H "Priority: $pri" -d "$body" "$NTFY" >/dev/null || true
}

exec 9>/run/backup-retry.lock
if ! flock -n 9; then
  log "SKIP already running"
  exit 0
fi

already() {
  grep -qx "$1 $TODAY" "$STATE"
}

mark() {
  echo "$1 $TODAY" >> "$STATE"
  awk -v today="$TODAY" '$2==today {print}' "$STATE" > "$STATE.new"
  mv "$STATE.new" "$STATE"
}

running_vzdump() {
  local node="$1" id="$2"
  ssh -n "${SSH_OPTS[@]}" "$node" "ps -eo cmd" | grep -E "proxmox-backup-client backup .*--backup-id ${id}([[:space:]]|$)|/usr/bin/vzdump ${id}( |$)" >/dev/null
}

newest_snapshot() {
  local id="$1"
  pvesh get /nodes/prox1/storage/pbs/content --output-format json 2>/dev/null | python3 -c '
import json,sys
want=sys.argv[1]
best=0
for row in json.load(sys.stdin):
    if str(row.get("vmid") or "")==want:
        best=max(best, int(row.get("ctime") or 0))
print(best)
' "$id"
}

job_storage() {
  local id="$1"
  pvesh get /cluster/backup --output-format json | python3 -c '
import json,sys
want=sys.argv[1]
for job in json.load(sys.stdin):
    raw=str(job.get("vmid") or "")
    ids=[p.strip() for p in raw.replace(";",",").split(",") if p.strip()]
    if want in ids or job.get("all"):
        print(job.get("storage") or "pbs")
        raise SystemExit
print("pbs")
' "$id"
}

mapfile -t FAILED < <(pvesh get /cluster/tasks --output-format json | python3 -c '
import json,sys,time
rows=json.load(sys.stdin)
latest={}
for row in rows:
    if row.get("type")!="vzdump":
        continue
    vid=str(row.get("id") or "")
    if not vid.isdigit():
        continue
    end=int(row.get("endtime") or row.get("starttime") or 0)
    cur=latest.get(vid)
    if cur is None or end>cur[0]:
        latest[vid]=(end, row.get("status") or "", row.get("node") or "")
now=time.time()
for vid,(end,status,node) in latest.items():
    if status and status!="OK" and now-end<86400:
        print("%s %s %s %s" % (vid, node, end, status.replace(" ","_")))
')

if [[ ${#FAILED[@]} -eq 0 ]]; then
  log "no failed vzdump in the last day"
  exit 0
fi

for row in "${FAILED[@]}"; do
  [[ -n "$row" ]] || continue
  read -r id node end status <<<"$row"
  status="${status//_/ }"
  if already "$id"; then
    log "SKIP ${id} already retried today"
    continue
  fi
  keep=0
  for pin in $KEEP_STOPPED; do [[ "$pin" == "$id" ]] && keep=1; done
  if [[ "$keep" == "1" ]]; then
    log "SKIP ${id} kept stopped"
    continue
  fi
  lock="$(pvesh get /cluster/resources --type vm --output-format json | python3 -c '
import json,sys
want=int(sys.argv[1])
for row in json.load(sys.stdin):
    if int(row.get("vmid",-1))==want:
        print(row.get("lock") or "")
        break
' "$id")"
  if [[ -n "$lock" ]]; then
    log "SKIP ${id} still locked (${lock})"
    continue
  fi
  if running_vzdump "$node" "$id"; then
    log "SKIP ${id} vzdump still running"
    continue
  fi
  snap="$(newest_snapshot "$id")"
  if [[ "$snap" -ge "$end" ]]; then
    log "SKIP ${id} newer snapshot already exists"
    mark "$id"
    continue
  fi
  storage="$(job_storage "$id")"
  log "RETRY ${id} on ${node} storage=${storage} last=${status}"
  mark "$id"
  if ssh -n "${SSH_OPTS[@]}" "$node" "vzdump $id --storage $storage --mode snapshot --quiet 1 --compress zstd --lockwait 720"; then
    log "OK ${id} retry succeeded"
    notify 3 "Backup retry succeeded" "VMID ${id} backup retry finished after ${status}."
  else
    log "FAIL ${id} retry failed"
    notify 5 "Backup retry failed" "VMID ${id} backup retry failed after ${status}."
  fi
done
