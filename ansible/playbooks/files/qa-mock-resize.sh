#!/bin/bash
# Disposable mock of CT115 memory/CPU resize. Never talks to Proxmox.
# Usage: qa-mock-resize.sh ACTION [ARGS...]
# Env: QA_MOCK_DIR

set -euo pipefail

QA_MOCK_DIR=${QA_MOCK_DIR:?QA_MOCK_DIR is required}
ACTION=${1:?Usage: qa-mock-resize.sh ACTION}
shift || true

mkdir -p "$QA_MOCK_DIR/state"
STATE="$QA_MOCK_DIR/state"

init_state() {
  [ -f "$STATE/memory" ] || echo 2048 > "$STATE/memory"
  [ -f "$STATE/cores" ] || echo 2 > "$STATE/cores"
  [ -f "$STATE/disk" ] || echo 48 > "$STATE/disk"
  [ -f "$STATE/node" ] || echo v20.20.2 > "$STATE/node"
  [ -f "$STATE/backup_epoch" ] || date +%s > "$STATE/backup_epoch"
  [ -f "$STATE/jobs" ] || echo idle > "$STATE/jobs"
  [ -f "$STATE/prev_memory" ] || echo 2048 > "$STATE/prev_memory"
  [ -f "$STATE/prev_cores" ] || echo 2 > "$STATE/prev_cores"
}

init_state

case "$ACTION" in
  status)
    echo "memory=$(cat "$STATE/memory")"
    echo "cores=$(cat "$STATE/cores")"
    echo "disk=$(cat "$STATE/disk")"
    echo "node=$(cat "$STATE/node")"
    echo "backup_epoch=$(cat "$STATE/backup_epoch")"
    echo "jobs=$(cat "$STATE/jobs")"
    ;;
  set-backup-age-hours)
    hours=${1:?hours}
    now=$(date +%s)
    echo $((now - hours * 3600)) > "$STATE/backup_epoch"
    ;;
  set-jobs)
    echo "${1:?idle|busy}" > "$STATE/jobs"
    ;;
  require-fresh-backup)
    max_hours=${1:?max_hours}
    now=$(date +%s)
    age=$((now - $(cat "$STATE/backup_epoch")))
    if [ "$age" -gt $((max_hours * 3600)) ]; then
      echo "HARD FAIL: PBS backup is stale age_sec=$age max_hours=$max_hours" >&2
      exit 1
    fi
    echo "BACKUP_FRESH age_sec=$age"
    ;;
  require-idle)
    if [ "$(cat "$STATE/jobs")" != "idle" ]; then
      echo "HARD FAIL: qa-01 is not idle: $(cat "$STATE/jobs")" >&2
      exit 1
    fi
    echo "IDLE_OK"
    ;;
  resize)
    memory=${1:?memory}
    cores=${2:?cores}
    echo "$(cat "$STATE/memory")" > "$STATE/prev_memory"
    echo "$(cat "$STATE/cores")" > "$STATE/prev_cores"
    echo "$memory" > "$STATE/memory"
    echo "$cores" > "$STATE/cores"
    # Disk and Node stay unchanged.
    test "$(cat "$STATE/disk")" = "48"
    test "$(cat "$STATE/node")" = "v20.20.2"
    echo "resized memory=$memory cores=$cores disk=$(cat "$STATE/disk")" >> "$QA_MOCK_DIR/actions.log"
    ;;
  rollback)
    echo "$(cat "$STATE/prev_memory")" > "$STATE/memory"
    echo "$(cat "$STATE/prev_cores")" > "$STATE/cores"
    test "$(cat "$STATE/disk")" = "48"
    test "$(cat "$STATE/node")" = "v20.20.2"
    echo "rollback memory=$(cat "$STATE/memory") cores=$(cat "$STATE/cores")" >> "$QA_MOCK_DIR/actions.log"
    ;;
  *)
    echo "unknown action: $ACTION" >&2
    exit 2
    ;;
esac
