#!/usr/bin/env bash
# Copy the cloudy-renvis01 service healer to the guest and register the SYSTEM task.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
HOST="${RENVIS_HOST:-10.92.4.2}"
SSH=(ssh -o BatchMode=yes -o ConnectTimeout=10)
SCP=(scp -o BatchMode=yes -o ConnectTimeout=10)

"${SSH[@]}" "administrator@${HOST}" powershell -NoProfile -Command "New-Item -ItemType Directory -Force -Path 'C:\\ProgramData\\Cloudigan' | Out-Null"
"${SCP[@]}" \
  "$ROOT/scripts/windows/renvis-service-heal.ps1" \
  "$ROOT/scripts/windows/install-renvis-service-heal.ps1" \
  "administrator@${HOST}:C:/ProgramData/Cloudigan/"
"${SSH[@]}" "administrator@${HOST}" powershell -NoProfile -ExecutionPolicy Bypass -File 'C:\ProgramData\Cloudigan\install-renvis-service-heal.ps1'
