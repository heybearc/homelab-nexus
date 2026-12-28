#!/bin/bash
# Hold the exclusive qa-01 lease until SIGTERM. Used by maintenance apply.
# Usage: qa-hold-lease.sh
# Writes the holder PID to QA_LEASE_PIDFILE.

set -euo pipefail

QA_JOB_LOCK=${QA_JOB_LOCK:-/run/qa-01.job.lock}
QA_LEASE_PIDFILE=${QA_LEASE_PIDFILE:-/run/qa-01.lease.pid}

mkdir -p "$(dirname "$QA_JOB_LOCK")"
exec 9>"$QA_JOB_LOCK"
if ! flock -n 9; then
  echo "HARD FAIL: qa-01 exclusive lease is busy: $QA_JOB_LOCK" >&2
  exit 75
fi

echo $$ > "$QA_LEASE_PIDFILE"
trap 'rm -f "$QA_LEASE_PIDFILE"; exit 0' TERM INT

# Prove a second non-blocking entrant cannot take the lease.
if flock -n "$QA_JOB_LOCK" true; then
  echo "HARD FAIL: exclusive lease was not held" >&2
  exit 1
fi

while true; do
  sleep 1
done
