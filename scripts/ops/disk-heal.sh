#!/bin/bash
# Clean safe caches on a full LXC root, then grow the disk if it is still high.
# Run on prox1. Does not delete app data, databases, or backups.
# /etc/patch-cadence/DISK-HOLD skips cleanup and grow.
set -u
export PATH="/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"

SSH_OPTS=(-o BatchMode=yes -o ConnectTimeout=10)
LOG="${LOG:-/var/log/disk-heal.log}"
STATE_DIR=/etc/patch-cadence
STATE="$STATE_DIR/disk-heal.state"
NTFY="${NTFY_URL:-https://push.cloudigan.net/homelab-alerts}"
WARN_PCT="${DISK_WARN_PCT:-80}"
GROW_GB="${DISK_GROW_GB:-8}"
MAX_GROWS_PER_WEEK="${DISK_MAX_GROWS_PER_WEEK:-2}"
MAX_SIZE_GB="${DISK_MAX_SIZE_GB:-64}"
POOL_MAX_PCT="${DISK_POOL_MAX_PCT:-85}"
DRY=0
[[ "${1:-}" == "--dry-run" ]] && DRY=1

mkdir -p "$STATE_DIR"
touch "$STATE"

log() { echo "$(date -u '+%Y-%m-%dT%H:%M:%SZ') $*" | tee -a "$LOG"; }

notify() {
  local pri="$1" title="$2" body="$3"
  curl -fsS -m 10 -H "Title: $title" -H "Priority: $pri" -d "$body" "$NTFY" >/dev/null || true
}

if [[ -f "$STATE_DIR/DISK-HOLD" ]]; then
  log "SKIP DISK-HOLD is set"
  exit 0
fi

exec 9>/run/disk-heal.lock
if ! flock -n 9; then
  log "SKIP already running"
  exit 0
fi

run_node() {
  local node="$1"
  shift
  if [[ "$(hostname -s)" == "$node" ]]; then
    bash -c "$*"
  else
    ssh -n "${SSH_OPTS[@]}" "$node" "$@"
  fi
}

pool_pct() {
  pvesh get /nodes/prox1/storage/truenas-zvol/status --output-format json 2>/dev/null \
    | python3 -c 'import json,sys
d=json.load(sys.stdin)
total=float(d.get("total") or 0)
used=float(d.get("used") or 0)
print(int(used*100/total) if total else 100)'
}

guest_use() {
  local node="$1" id="$2"
  run_node "$node" "timeout 15 pct exec $id -- df -P /" 2>/dev/null | awk 'NR==2 {gsub("%","",$5); print $5, $2, $3, $4}'
}

cleanup_guest() {
  local node="$1" id="$2"
  run_node "$node" "pct exec $id -- bash -c $(printf '%q' '
set +e
export DEBIAN_FRONTEND=noninteractive
timeout 30 apt-get clean >/dev/null 2>&1
timeout 20 journalctl --vacuum-size=200M >/dev/null 2>&1
find /tmp /var/tmp -xdev -type f -mtime +7 -delete >/dev/null 2>&1
find /var/log -xdev -type f \( -name "*.gz" -o -name "*.old" -o -name "*.1" \) -mtime +14 -delete >/dev/null 2>&1
if command -v docker >/dev/null 2>&1; then
  timeout 60 docker image prune -f >/dev/null 2>&1
fi
df -P / | awk "NR==2 {gsub(\"%\",\"\",\$5); print \$5}"
')"
}

grow_guest() {
  local node="$1" id="$2"
  run_node "$node" "pct resize $id rootfs +${GROW_GB}G"
}

week_grows() {
  local id="$1" cutoff
  cutoff="$(date -u -d '7 days ago' '+%Y-%m-%dT%H:%M:%SZ' 2>/dev/null || date -u -v-7d '+%Y-%m-%dT%H:%M:%SZ')"
  awk -v id="$id" -v cutoff="$cutoff" '$1==id && $2>=cutoff {n++} END{print n+0}' "$STATE"
}

mapfile -t GUESTS < <(pvesh get /cluster/resources --type vm --output-format json | python3 -c '
import json,sys
for row in json.load(sys.stdin):
    if row.get("type")!="lxc" or row.get("status")!="running":
        continue
    if row.get("lock"):
        continue
    print("%s %s %s %s" % (row.get("vmid"), row.get("node"), row.get("name",""), int((row.get("maxdisk") or 0)/1024/1024/1024)))
')

POOL="$(pool_pct)"
log "START pool=${POOL}% warn=${WARN_PCT}% dry=${DRY}"

for row in "${GUESTS[@]}"; do
  [[ -n "$row" ]] || continue
  read -r id node name size_gb <<<"$row"
  read -r use total used avail <<<"$(guest_use "$node" "$id")"
  [[ -n "${use:-}" ]] || { log "SKIP ${id} ${name} df failed"; continue; }
  if (( use < WARN_PCT )); then
    continue
  fi
  log "HIGH ${id} ${name} on ${node} ${use}% size=${size_gb}G"
  if (( DRY == 1 )); then
    log "DRY ${id} would clean, then grow if still >= ${WARN_PCT}%"
    continue
  fi
  after="$(cleanup_guest "$node" "$id" | tail -1)"
  after="${after:-$use}"
  log "CLEAN ${id} ${use}% -> ${after}%"
  if (( after < WARN_PCT )); then
    notify 3 "Disk cleaned" "CT${id} ${name} on ${node} went from ${use}% to ${after}% after cache cleanup."
    continue
  fi
  grows="$(week_grows "$id")"
  if (( grows >= MAX_GROWS_PER_WEEK )); then
    log "HOLDGROW ${id} already grew ${grows} times this week"
    notify 4 "Disk still high" "CT${id} ${name} is ${after}% after cleanup and already grew ${grows} times this week."
    continue
  fi
  if (( size_gb >= MAX_SIZE_GB )); then
    log "HOLDGROW ${id} size ${size_gb}G is at cap ${MAX_SIZE_GB}G"
    notify 4 "Disk still high" "CT${id} ${name} is ${after}% and already ${size_gb}G."
    continue
  fi
  if (( POOL >= POOL_MAX_PCT )); then
    log "HOLDGROW ${id} truenas-zvol is ${POOL}%"
    notify 5 "Disk grow blocked" "CT${id} ${name} is ${after}% but truenas-zvol is ${POOL}%."
    continue
  fi
  if grow_guest "$node" "$id"; then
    echo "$id $(date -u '+%Y-%m-%dT%H:%M:%SZ') ${GROW_GB}" >> "$STATE"
    sleep 2
    read -r nowuse _ <<<"$(guest_use "$node" "$id")"
    log "GROW ${id} +${GROW_GB}G now ${nowuse:-?}%"
    notify 3 "Disk grown" "CT${id} ${name} on ${node} grew by ${GROW_GB}G after cleanup left it at ${after}%."
  else
    log "FAILGROW ${id}"
    notify 5 "Disk grow failed" "CT${id} ${name} on ${node} is ${after}% and resize failed."
  fi
done

log "DONE"
