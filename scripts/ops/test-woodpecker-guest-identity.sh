#!/bin/bash
# Isolated INF-CI-001 guest identity and bind checks. No Proxmox writes.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
python3 "$ROOT/ansible/playbooks/files/woodpecker-guest-identity.py" --self-test
python3 "$ROOT/ansible/playbooks/files/woodpecker-guest-bind.py" --self-test
