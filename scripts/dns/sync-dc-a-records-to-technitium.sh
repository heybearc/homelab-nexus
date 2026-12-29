#!/usr/bin/env bash
# One-shot: sync cloudigan.net A records from dc-01 → Technitium (lab SoT).
# Safe to re-run (overwrite=true). Does not delete Technitium-only records.
# Standby catch-up uses normal AXFR/NOTIFY. This script does not force a resync.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
# shellcheck disable=SC1091
[[ -f "$ROOT/.env" ]] && set -a && source "$ROOT/.env" && set +a

TECHNITIUM_URL="${TECHNITIUM_URL:-http://10.92.3.10:5380}"
: "${TECHNITIUM_API_TOKEN:?Set TECHNITIUM_API_TOKEN}"

TMP="$(mktemp)"
ADDED="$(mktemp)"
trap 'rm -f "$TMP" "$ADDED"' EXIT

B64=$(printf '%s' 'Get-DnsServerResourceRecord -ZoneName cloudigan.net -RRType A | ForEach-Object { Write-Output ($_.HostName + "|" + $_.RecordData.IPv4Address.IPAddressToString) }' | iconv -f UTF-8 -t UTF-16LE | base64)
ssh -o BatchMode=yes -o ConnectTimeout=20 dc-01 \
  "powershell.exe -NoProfile -NonInteractive -EncodedCommand ${B64}" \
  | grep '|' | tr -d '\r' > "$TMP"

echo "Exported $(wc -l < "$TMP") A records from dc-01"

python3 "$SCRIPT_DIR/apply-technitium-a-records.py" "$TMP" "$ADDED"

# Bounded read-only check: authoritative A answers, intended IPs, and SOA parity.
python3 "$SCRIPT_DIR/verify-technitium-replication.py" \
  --zone cloudigan.net \
  --names-file "$ADDED"
