#!/bin/bash
# Snapshot, upgrade one LXC to Ubuntu 26.04, install Node 26.13.1.
# On failure, roll back only this container.
# Usage: os-upgrade-one.sh <node> <vmid> <name>
set -uo pipefail

NODE="${1:?node}"
ID="${2:?vmid}"
NAME="${3:?name}"
SNAP="pre-os-20261121"
NODE_VER="26.13.1"
LOG_DIR="/var/log/os-upgrade"
mkdir -p "$LOG_DIR"
LOG="$LOG_DIR/ct${ID}.log"
exec > >(tee -a "$LOG") 2>&1

echo "=== CT${ID} ${NAME} on ${NODE} $(date -Is) ==="

run() {
  ssh -o BatchMode=yes -o ConnectTimeout=15 -o ServerAliveInterval=30 -o ServerAliveCountMax=120 "$NODE" "$@"
}

if run "pct listsnapshot ${ID}" | grep -q "${SNAP}"; then
  echo "snapshot ${SNAP} already present"
else
  if ! run "pct snapshot ${ID} ${SNAP} --description pre-os-20261121"; then
    echo "RESULT_FAIL snapshot"
    exit 1
  fi
fi

run "pct push ${ID} /root/os-upgrade/os-upgrade-hop.sh /root/os-upgrade-hop.sh --perms 755" || {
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

for hop in 1 2 3; do
  ver="$(run "pct exec ${ID} -- bash -c '. /etc/os-release; echo \$VERSION_ID'" 2>/dev/null || true)"
  ver="${ver//$'\r'/}"
  echo "HOP ${hop} version=${ver:-down}"
  if [[ "$ver" == "26.04" ]]; then
    break
  fi
  run "pct exec ${ID} -- bash /root/os-upgrade-hop.sh" || echo "hop_exec_rc=$?"
  up=0
  for _ in $(seq 1 40); do
    sleep 15
    if run "pct exec ${ID} -- true" >/dev/null 2>&1; then
      up=1
      break
    fi
  done
  if [[ "$up" != "1" ]]; then
    echo "guest did not return after hop ${hop}"
    rollback
    exit 1
  fi
done

ver="$(run "pct exec ${ID} -- bash -c '. /etc/os-release; echo \$VERSION_ID'" 2>/dev/null || true)"
ver="${ver//$'\r'/}"
echo "FINAL version=${ver:-unknown}"
if [[ "$ver" != "26.04" ]]; then
  rollback
  exit 1
fi

if ! run "pct exec ${ID} -- bash -c 'set -e; export DEBIAN_FRONTEND=noninteractive PATH=/usr/local/bin:/usr/bin:/bin; apt-get update -qq; apt-get install -y curl ca-certificates xz-utils; curl -fsSL -o /tmp/node.tar.xz https://nodejs.org/dist/v${NODE_VER}/node-v${NODE_VER}-linux-x64.tar.xz; tar -xJf /tmp/node.tar.xz -C /usr/local --strip-components=1; hash -r; /usr/local/bin/node -v; /usr/local/bin/npm install -g pm2; ln -sfn /usr/local/bin/node /usr/bin/node; ln -sfn /usr/local/bin/npm /usr/bin/npm; ln -sfn /usr/local/bin/pm2 /usr/bin/pm2; /usr/local/bin/pm2 resurrect || /usr/local/bin/pm2 restart all || true; /usr/local/bin/pm2 save || true'"; then
  echo "node install failed"
  rollback
  exit 1
fi

echo "RESULT_OS_OK CT${ID} ${NAME}"
exit 0
