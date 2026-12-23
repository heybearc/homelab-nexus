#!/usr/bin/env bash
# Inventory and remove one homelab app. Dry-run is the default.
# See .cursor/commands/offboard.md.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
exec python3 "$ROOT/scripts/ops/offboard-app.py" "$@"
