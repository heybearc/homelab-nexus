#!/bin/bash
# Snapshot, upgrade one LXC to Debian 13, roll back only this container on failure.
# Usage: os-upgrade-debian-one.sh <node> <vmid> <name>
set -uo pipefail

NODE="${1:?node}"
ID="${2:?vmid}"
NAME="${3:?name}"
SNAP="pre-os-20261121"
LOG_DIR="/var/log/os-upgrade"
mkdir -p "$LOG_DIR"
LOG="$LOG_DIR/ct${ID}.log"
exec > >(tee -a "$LOG") 2>&1

echo "=== CT${ID} ${NAME} on ${NODE} $(date -Is) ==="

run() {
  ssh -o BatchMode=yes -o ConnectTimeout=15 -o ServerAliveInterval=30 -o ServerAliveCountMax=120 "$NODE" "$@"
}

if ! run "pct snapshot ${ID} ${SNAP} --description pre-os-20261121"; then
  echo "RESULT_FAIL snapshot"
  exit 1
fi

run "pct push ${ID} /root/os-upgrade/os-upgrade-debian-hop.sh /root/os-upgrade-debian-hop.sh --perms 755" || {
  echo "RESULT_FAIL push"
  exit 1
}

rollback() {
  echo "ROLLBACK CT${ID}"
  run "pct shutdown ${ID} --timeout 90 || pct stop ${ID}" || true
  if run "pct rollback ${ID} ${SNAP}"; then
    run "pct start ${ID}" || true
    echo "RESULT_FAIL rolled_back"
  else
    echo "RESULT_FAIL rollback_failed"
  fi
}

run "pct exec ${ID} -- bash /root/os-upgrade-debian-hop.sh" || echo "hop_exec_rc=$?"
up=0
for _ in $(seq 1 40); do
  sleep 15
  if run "pct exec ${ID} -- true" >/dev/null 2>&1; then
    up=1
    break
  fi
done
if [[ "$up" != "1" ]]; then
  echo "guest did not return"
  rollback
  exit 1
fi

ver="$(run "pct exec ${ID} -- bash -c '. /etc/os-release; echo \$VERSION_CODENAME'" 2>/dev/null || true)"
ver="${ver//$'\r'/}"
echo "FINAL codename=${ver:-unknown}"
if [[ "$ver" != "trixie" ]]; then
  rollback
  exit 1
fi
echo "RESULT_OS_OK CT${ID} ${NAME}"
exit 0
