#!/bin/bash
# Release a qa-01 lease holder after verifying ownership.
# Usage: qa-release-lease.sh
# Env: QA_JOB_LOCK, QA_LEASE_PIDFILE, QA_LEASE_TIMEOUT_SEC (default 10)
# Optional QA_LEASE_TOKEN must match the holder token. A competing job that
# failed acquisition cannot release another job's lease.

set -euo pipefail

QA_JOB_LOCK=${QA_JOB_LOCK:-/run/qa-01.job.lock}
QA_LEASE_PIDFILE=${QA_LEASE_PIDFILE:-/run/qa-01.lease.pid}
QA_LEASE_TIMEOUT_SEC=${QA_LEASE_TIMEOUT_SEC:-10}
QA_LEASE_TOKEN=${QA_LEASE_TOKEN:-}
QA_LEASE_TOKENFILE=${QA_LEASE_TOKENFILE:-${QA_LEASE_PIDFILE}.token}

if [ -n "$QA_LEASE_TOKEN" ]; then
  if [ ! -f "$QA_LEASE_TOKENFILE" ]; then
    echo "HARD FAIL: lease token missing; refusing to release another job lease" >&2
    exit 1
  fi
  current=$(tr -d '[:space:]' < "$QA_LEASE_TOKENFILE")
  if [ "$current" != "$QA_LEASE_TOKEN" ]; then
    echo "HARD FAIL: lease token mismatch; refusing to release another job lease" >&2
    exit 1
  fi
fi

if [ ! -f "$QA_LEASE_PIDFILE" ]; then
  if flock -n "$QA_JOB_LOCK" true; then
    exit 0
  fi
  echo "HARD FAIL: lease pidfile missing and lock is still busy: $QA_JOB_LOCK" >&2
  exit 1
fi

pid=$(tr -d '[:space:]' < "$QA_LEASE_PIDFILE")
if [ -z "$pid" ] || ! [ "$pid" -eq "$pid" ] 2>/dev/null; then
  echo "HARD FAIL: lease pidfile is not a pid" >&2
  exit 1
fi

if [ -d "/proc/$pid" ]; then
  cmd=$(tr '\0' ' ' < "/proc/$pid/cmdline" 2>/dev/null || true)
  case "$cmd" in
    *qa-hold-lease.sh*) ;;
    *)
      echo "HARD FAIL: pid $pid is not the lease holder" >&2
      exit 1
      ;;
  esac
  kill "$pid" 2>/dev/null || true
  i=0
  while [ "$i" -lt "$QA_LEASE_TIMEOUT_SEC" ]; do
    if [ ! -d "/proc/$pid" ]; then
      break
    fi
    sleep 1
    i=$((i + 1))
  done
  if [ -d "/proc/$pid" ]; then
    kill -9 "$pid" 2>/dev/null || true
    sleep 1
  fi
  if [ -d "/proc/$pid" ]; then
    echo "HARD FAIL: lease holder $pid did not exit within ${QA_LEASE_TIMEOUT_SEC}s" >&2
    exit 1
  fi
fi

rm -f "$QA_LEASE_PIDFILE" "$QA_LEASE_TOKENFILE"

if ! flock -n "$QA_JOB_LOCK" true; then
  echo "HARD FAIL: lease still busy after release: $QA_JOB_LOCK" >&2
  exit 1
fi
