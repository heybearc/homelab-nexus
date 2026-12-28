#!/bin/bash
# Disposable mock of CT115 resize and runtime writes. Never talks to Proxmox.
# Usage: qa-mock-guest.sh ACTION [ARGS...]
# Env: QA_MOCK_DIR

set -euo pipefail

QA_MOCK_DIR=${QA_MOCK_DIR:?QA_MOCK_DIR is required}
ACTION=${1:?Usage: qa-mock-guest.sh ACTION}
shift || true

mkdir -p "$QA_MOCK_DIR/state" "$QA_MOCK_DIR/apps"
STATE="$QA_MOCK_DIR/state"

init_state() {
  [ -f "$STATE/memory" ] || echo 2048 > "$STATE/memory"
  [ -f "$STATE/cores" ] || echo 2 > "$STATE/cores"
  [ -f "$STATE/disk" ] || echo 48 > "$STATE/disk"
  [ -f "$STATE/node" ] || echo v20.20.2 > "$STATE/node"
}

init_state

case "$ACTION" in
  status)
    echo "memory=$(cat "$STATE/memory")"
    echo "cores=$(cat "$STATE/cores")"
    echo "disk=$(cat "$STATE/disk")"
    echo "node=$(cat "$STATE/node")"
    ;;
  resize)
    memory=${1:?memory}
    cores=${2:?cores}
    disk=${3:?disk}
    echo "$memory" > "$STATE/memory"
    echo "$cores" > "$STATE/cores"
    echo "$disk" > "$STATE/disk"
    echo "resized memory=$memory cores=$cores disk=$disk" >> "$QA_MOCK_DIR/actions.log"
    ;;
  stage-node)
    prefix=${1:?prefix}
    version=${2:?version}
    mkdir -p "$QA_MOCK_DIR/runtime/$prefix/bin"
    echo "$version" > "$QA_MOCK_DIR/runtime/$prefix/VERSION"
    echo "staged node $version at $prefix" >> "$QA_MOCK_DIR/actions.log"
    # Global node stays on the current apt version.
    test "$(cat "$STATE/node")" = "v20.20.2"
    ;;
  set-app-runtime)
    app=${1:?app}
    runtime=${2:?runtime}
    echo "$runtime" > "$QA_MOCK_DIR/apps/$app"
    echo "app $app runtime $runtime" >> "$QA_MOCK_DIR/actions.log"
    ;;
  *)
    echo "unknown action: $ACTION" >&2
    exit 2
    ;;
esac
