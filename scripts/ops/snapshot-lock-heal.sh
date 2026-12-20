#!/bin/bash
# Clear a guest lock left behind after vzdump's snapshot delete dies.
# Run on prox1. A lock is healed only when no vzdump task is running for
# that guest. Cron uses two passes. --now heals on the first pass.
set -u

SSH_OPTS=(-o BatchMode=yes -o ConnectTimeout=10)
STATE=/etc/patch-cadence/lock-heal.state
NTFY="${NTFY_URL:-https://push.cloudigan.net/homelab-patches}"
AM="http://10.92.3.2:9093/api/v2/alerts"
KEEP_STOPPED="101 190 191"
NOW=0
[[ "${1:-}" == "--now" ]] && NOW=1
mkdir -p /etc/patch-cadence
touch "$STATE"

notify() {
  local pri="$1" title="$2" body="$3"
  curl -fsS -m 10 -H "Title: $title" -H "Priority: $pri" -H "Tags: floppy_disk" -d "$body" "$NTFY" >/dev/null || true
}

post_alert() {
  local name="$1" vmid="$2" summary="$3" start="$4"
  curl -fsS -m 10 -H 'Content-Type: application/json' -d "[{\"labels\":{\"alertname\":\"${name}\",\"severity\":\"critical\",\"instance\":\"${vmid}\",\"vmid\":\"${vmid}\"},\"annotations\":{\"summary\":\"${summary}\",\"description\":\"${summary}\"},\"startsAt\":\"${start}\"}]" "$AM" >/dev/null || true
}

running_vzdump() {
  local node="$1" id="$2"
  # PVE 9 worker titles are "task UPID:...:vzdump:ID:", so pgrep vzdump misses them.
  ssh -n "${SSH_OPTS[@]}" "$node" "ps -eo cmd" | grep -E "proxmox-backup-client backup .*--backup-id ${id}([[:space:]]|$)" >/dev/null
}

guest_kind() {
  python3 -c 'import json,sys
kind, want = sys.argv[1], int(sys.argv[2])
for row in json.load(sys.stdin):
    if int(row.get("vmid",-1))==want:
        print(row.get("type",""))
        break
' "$1" "$2"
}

mapfile -t LOCKED < <(pvesh get /cluster/resources --type vm --output-format json | python3 -c 'import json,sys
for row in json.load(sys.stdin):
    if row.get("lock") in ("snapshot","snapshot-delete","backup"):
        print("%s %s %s %s" % (row.get("vmid"), row.get("node"), row.get("type"), row.get("name","")))
')

SEEN=/tmp/lock-heal-seen.$$
: > "$SEEN"
NOW_ISO="$(date -u +%Y-%m-%dT%H:%M:%SZ)"

for row in "${LOCKED[@]}"; do
  [[ -n "$row" ]] || continue
  read -r id node kind name <<<"$row"
  printf '%s\n' "$id" >> "$SEEN"
  if running_vzdump "$node" "$id"; then
    echo "SKIP ${id} vzdump running on ${node}"
    continue
  fi
  passes="$(awk -v id="$id" '$1==id {print $2}' "$STATE" | tail -1)"
  passes="${passes:-0}"
  if [[ "$NOW" != "1" && "$passes" -lt 1 ]]; then
    echo "HOLD ${id} first sighting"
    grep -v "^${id} " "$STATE" > "$STATE.new" || true
    echo "$id 1" >> "$STATE.new"
    mv "$STATE.new" "$STATE"
    continue
  fi
  echo "HEAL ${id} ${name} on ${node}"
  if [[ "$kind" == "lxc" ]]; then
    ssh -n "${SSH_OPTS[@]}" "$node" "pct unlock $id" || true
    if ssh -n "${SSH_OPTS[@]}" "$node" "pct listsnapshot $id" | grep -qw vzdump; then
      # --force drops the PVE snapshot entry when TrueNAS already removed @vzdump.
      ssh -n "${SSH_OPTS[@]}" "$node" "pct delsnapshot $id vzdump --force" || echo "WARN ${id} vzdump snapshot remains"
    fi
    ssh -n "${SSH_OPTS[@]}" "$node" "pct unlock $id" || true
    stopped="$(ssh -n "${SSH_OPTS[@]}" "$node" "pct status $id" | awk '{print $2}')"
    tool=pct
  else
    ssh -n "${SSH_OPTS[@]}" "$node" "qm unlock $id" || true
    if ssh -n "${SSH_OPTS[@]}" "$node" "qm listsnapshot $id" | grep -qw vzdump; then
      ssh -n "${SSH_OPTS[@]}" "$node" "qm delsnapshot $id vzdump --force" || echo "WARN ${id} vzdump snapshot remains"
    fi
    ssh -n "${SSH_OPTS[@]}" "$node" "qm unlock $id" || true
    stopped="$(ssh -n "${SSH_OPTS[@]}" "$node" "qm status $id" | awk '/^status:/ {print $2}')"
    tool=qm
  fi
  if [[ "$stopped" != "running" ]]; then
    keep=0
    for pin in $KEEP_STOPPED; do [[ "$pin" == "$id" ]] && keep=1; done
    onboot="$(ssh -n "${SSH_OPTS[@]}" "$node" "$tool config $id" | awk -F': ' '/^onboot/ {print $2}')"
    if [[ "$keep" == "0" && "$onboot" == "1" ]]; then
      ssh -n "${SSH_OPTS[@]}" "$node" "$tool start $id" || echo "WARN ${id} did not start"
    fi
  fi
  if ssh -n "${SSH_OPTS[@]}" "$node" "$tool config $id" | grep -q '^lock:'; then
    echo "STUCK ${id}"
    notify 5 "Guest lock stuck" "VMID ${id} ${name} on ${node} still has a snapshot lock after unlock."
    post_alert GuestLockStuck "$id" "VMID ${id} ${name} snapshot lock survived unlock" "$NOW_ISO"
  else
    echo "CLEARED ${id}"
    notify 3 "Guest lock cleared" "VMID ${id} ${name} on ${node} snapshot lock cleared."
  fi
done

python3 - "$STATE" "$SEEN" <<'PY'
import sys
state, seen = sys.argv[1], sys.argv[2]
ids = {line.strip() for line in open(seen) if line.strip()}
kept = []
for line in open(state):
    parts = line.split()
    if parts and parts[0] in ids:
        kept.append(line if line.endswith("\n") else line + "\n")
open(state, "w").writelines(kept)
PY
rm -f "$SEEN"

# Newest vzdump task per guest. Page when that task failed in the last day.
pvesh get /cluster/tasks --output-format json | python3 -c 'import json,sys,time,urllib.request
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
        latest[vid]=(end, row.get("status") or "")
now=time.time()
alerts=[]
for vid,(end,status) in latest.items():
    if status!="OK" and now-end<86400:
        alerts.append({"labels":{"alertname":"BackupJobFailed","severity":"critical","instance":vid,"vmid":vid},"annotations":{"summary":"PBS backup failed for %s"%vid,"description":"Newest vzdump for %s is %s"% (vid,status)},"startsAt":time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(end))})
if alerts:
    req=urllib.request.Request("http://10.92.3.2:9093/api/v2/alerts", data=json.dumps(alerts).encode(), headers={"Content-Type":"application/json"})
    urllib.request.urlopen(req, timeout=10).read()
' || true
