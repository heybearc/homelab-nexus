#!/bin/bash
# Promote whichever Postgres node is the replica, but only when the writable
# primary is actually down. CT131 and CT151 can each hold either role.
# Apps use VIP 10.92.3.23. keepalived moves that VIP; this script promotes.
set -u

CT131_IP="10.92.3.21"
CT151_IP="10.92.3.31"
VIP="10.92.3.23"
LOG="/var/log/pg-failover.log"

log() { echo "$(date -u '+%Y-%m-%dT%H:%M:%SZ') $*" | tee -a "$LOG"; }

role() {
  local ip="$1"
  ssh -o StrictHostKeyChecking=no -o ConnectTimeout=5 "root@${ip}" \
    "su -c \"psql -tAc 'SELECT pg_is_in_recovery();'\" postgres 2>/dev/null" 2>/dev/null | tr -d '[:space:]'
}

port_up() {
  nc -z -w 2 "$1" 5432 >/dev/null 2>&1
}

ensure_vip() {
  local ip="$1"
  ssh -o StrictHostKeyChecking=no -o ConnectTimeout=5 "root@${ip}" \
    "ip -4 addr show dev eth0 | grep -q ${VIP} || ip addr add ${VIP}/24 dev eth0" >>"$LOG" 2>&1 || true
}

log "=== PostgreSQL failover triggered ==="

R131="$(role "$CT131_IP")"
R151="$(role "$CT151_IP")"
log "roles CT131=${R131:-unreachable} CT151=${R151:-unreachable}"

if [ "$R131" = "f" ] && [ "$R151" = "f" ]; then
  log "ERROR: both nodes report primary — abort to prevent split-brain"
  exit 1
fi

if [ "$R131" = "f" ] && port_up "$CT131_IP"; then
  log "CT131 is the writable primary. No promotion."
  ensure_vip "$CT131_IP"
  exit 0
fi

if [ "$R151" = "f" ] && port_up "$CT151_IP"; then
  log "CT151 is the writable primary. No promotion."
  ensure_vip "$CT151_IP"
  exit 0
fi

PROMOTE_IP=""
PROMOTE_NAME=""
if [ "$R131" = "t" ] && ! port_up "$CT151_IP"; then
  PROMOTE_IP="$CT131_IP"
  PROMOTE_NAME="CT131"
elif [ "$R151" = "t" ] && ! port_up "$CT131_IP"; then
  PROMOTE_IP="$CT151_IP"
  PROMOTE_NAME="CT151"
else
  log "ERROR: no safe promotion target. CT131=${R131:-unreachable} CT151=${R151:-unreachable}"
  exit 1
fi

log "Promoting ${PROMOTE_NAME} (${PROMOTE_IP})..."
ssh -o StrictHostKeyChecking=no "root@${PROMOTE_IP}" \
  "su -c 'pg_ctl promote -D /var/lib/postgresql/17/main' postgres 2>&1" >>"$LOG" 2>&1

sleep 3
AFTER="$(role "$PROMOTE_IP")"
if [ "$AFTER" = "f" ]; then
  log "SUCCESS: ${PROMOTE_NAME} is now primary."
  ensure_vip "$PROMOTE_IP"
  if ping -c 1 -W 2 "$VIP" >/dev/null 2>&1; then
    log "VIP ${VIP} is reachable."
  else
    log "WARN: VIP ${VIP} not pingable yet (keepalived may still be taking it)."
  fi
  exit 0
fi

log "ERROR: Promotion failed — ${PROMOTE_NAME} recovery=${AFTER:-unreachable}"
exit 1
