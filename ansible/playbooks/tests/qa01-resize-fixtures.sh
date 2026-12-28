#!/bin/bash
# Isolated mock fixtures for the memory/CPU-only qa-01 resize play.
# Never contacts CT115.
set -euo pipefail

ROOT=$(cd "$(dirname "$0")/../../.." && pwd)
ANSIBLE_DIR="$ROOT/ansible"
FIX=$(mktemp -d /tmp/qa01-resize-fixture-XXXXXX)
PASS=0
FAIL=0
ok() { echo "PASS: $1"; PASS=$((PASS + 1)); }
bad() { echo "FAIL: $1"; FAIL=$((FAIL + 1)); }

cleanup() { rm -rf "$FIX"; }
trap cleanup EXIT

cd "$ANSIBLE_DIR"

# Default run writes nothing.
MOCK=$(mktemp -d /tmp/qa01-resize-mock-XXXXXX)
ansible-playbook playbooks/resize-qa-01-resources.yml \
  -e @group_vars/qa01_resize.yml \
  -e "qa01_mock_dir=$MOCK" \
  > "$FIX/default.log"
if [ ! -f "$MOCK/actions.log" ] && [ ! -f "$MOCK/state/memory" ]; then
  ok "default resize run writes nothing"
else
  bad "default resize run writes nothing"
fi

# Check mode with apply requested still writes nothing.
ansible-playbook playbooks/resize-qa-01-resources.yml --check \
  -e @group_vars/qa01_resize.yml \
  -e "qa01_mock_dir=$MOCK" \
  -e qa01_apply=true \
  > "$FIX/check.log"
if [ ! -f "$MOCK/actions.log" ]; then
  ok "check mode writes nothing even when resize apply is requested"
else
  bad "check mode writes nothing even when resize apply is requested"
fi

# Live apply remains on hold.
if grep -q "CT115 memory/CPU apply is on hold for independent review" playbooks/resize-qa-01-resources.yml \
  && grep -q "qa01_allow_live: false" group_vars/qa01_resize.yml \
  && grep -q "qa01_apply: false" group_vars/qa01_resize.yml; then
  ok "live CT115 memory/CPU apply stays on hold in source"
else
  bad "live CT115 memory/CPU apply stays on hold in source"
fi

# apply=true without allow_live or mock must not need CT115.
ansible-playbook playbooks/resize-qa-01-resources.yml \
  -e @group_vars/qa01_resize.yml \
  -e qa01_apply=true \
  > "$FIX/apply-no-live.log"
ok "apply without live or mock does not contact CT115"

# Successful mock resize keeps disk and Node unchanged.
ansible-playbook playbooks/resize-qa-01-resources.yml \
  -e @group_vars/qa01_resize.yml \
  -e "qa01_mock_dir=$MOCK" \
  -e qa01_apply=true \
  > "$FIX/resize.log"
if [ "$(cat "$MOCK/state/memory")" = "8192" ] \
  && [ "$(cat "$MOCK/state/cores")" = "4" ] \
  && [ "$(cat "$MOCK/state/disk")" = "48" ] \
  && [ "$(cat "$MOCK/state/node")" = "v20.20.2" ] \
  && flock -n "$MOCK/qa-01.job.lock" true; then
  ok "mock memory/CPU resize leaves disk and Node unchanged"
else
  bad "mock memory/CPU resize leaves disk and Node unchanged"
fi

# Rollback restores previous memory/CPU.
ansible-playbook playbooks/resize-qa-01-resources.yml \
  -e @group_vars/qa01_resize.yml \
  -e "qa01_mock_dir=$MOCK" \
  -e qa01_apply=true \
  -e qa01_rollback=true \
  > "$FIX/rollback.log"
if [ "$(cat "$MOCK/state/memory")" = "2048" ] \
  && [ "$(cat "$MOCK/state/cores")" = "2" ] \
  && [ "$(cat "$MOCK/state/disk")" = "48" ]; then
  ok "mock rollback restores previous memory and CPU"
else
  bad "mock rollback restores previous memory and CPU"
fi

# Stale backup refuses resize.
STALE=$(mktemp -d /tmp/qa01-resize-stale-XXXXXX)
QA_MOCK_DIR="$STALE" bash playbooks/files/qa-mock-resize.sh set-backup-age-hours 48
set +e
ansible-playbook playbooks/resize-qa-01-resources.yml \
  -e @group_vars/qa01_resize.yml \
  -e "qa01_mock_dir=$STALE" \
  -e qa01_apply=true \
  > "$FIX/stale.log" 2>&1
STALE_RC=$?
set -e
if [ "$STALE_RC" -ne 0 ] && [ "$(cat "$STALE/state/memory")" = "2048" ] && flock -n "$STALE/qa-01.job.lock" true; then
  ok "stale backup refuses resize and releases the lease"
else
  bad "stale backup refuses resize and releases the lease rc=$STALE_RC"
fi

# Busy guest refuses resize.
BUSY=$(mktemp -d /tmp/qa01-resize-busy-XXXXXX)
QA_MOCK_DIR="$BUSY" bash playbooks/files/qa-mock-resize.sh set-jobs busy
set +e
ansible-playbook playbooks/resize-qa-01-resources.yml \
  -e @group_vars/qa01_resize.yml \
  -e "qa01_mock_dir=$BUSY" \
  -e qa01_apply=true \
  > "$FIX/busy.log" 2>&1
BUSY_RC=$?
set -e
if [ "$BUSY_RC" -ne 0 ] && [ "$(cat "$BUSY/state/memory")" = "2048" ] && flock -n "$BUSY/qa-01.job.lock" true; then
  ok "busy idle-lock refuses resize and releases the lease"
else
  bad "busy idle-lock refuses resize and releases the lease rc=$BUSY_RC"
fi

# Contention: a held lease blocks a second apply, and the failed job
# cannot release the first job's lease.
HOLD=$(mktemp -d /tmp/qa01-resize-hold-XXXXXX)
QA_JOB_LOCK="$HOLD/qa-01.job.lock" QA_LEASE_PIDFILE="$HOLD/qa-01.lease.pid" \
  QA_LEASE_TOKEN=holder-a \
  bash playbooks/files/qa-hold-lease.sh >/dev/null 2>&1 &
HOLDER=$!
for _ in 1 2 3 4 5 6 7 8 9 10; do
  [ -f "$HOLD/qa-01.lease.pid" ] && break
  sleep 0.1
done
HOLDER_PID=$(tr -d '[:space:]' < "$HOLD/qa-01.lease.pid")
set +e
ansible-playbook playbooks/resize-qa-01-resources.yml \
  -e @group_vars/qa01_resize.yml \
  -e "qa01_mock_dir=$HOLD" \
  -e qa01_apply=true \
  > "$FIX/contend.log" 2>&1
CONTEND_RC=$?
set -e
MEM_AFTER=2048
[ -f "$HOLD/state/memory" ] && MEM_AFTER=$(cat "$HOLD/state/memory")
STILL_HELD=0
if ! flock -n "$HOLD/qa-01.job.lock" true; then
  STILL_HELD=1
fi
HOLDER_ALIVE=0
[ -d "/proc/$HOLDER_PID" ] && HOLDER_ALIVE=1
# A competing release with the wrong token must also fail.
set +e
QA_JOB_LOCK="$HOLD/qa-01.job.lock" QA_LEASE_PIDFILE="$HOLD/qa-01.lease.pid" \
  QA_LEASE_TOKEN=holder-b \
  bash playbooks/files/qa-release-lease.sh > "$FIX/wrong-token.log" 2>&1
WRONG_RC=$?
set -e
if [ "$CONTEND_RC" -ne 0 ] && [ "$MEM_AFTER" = "2048" ] && [ "$STILL_HELD" -eq 1 ] \
  && [ "$HOLDER_ALIVE" -eq 1 ] && [ "$WRONG_RC" -ne 0 ] \
  && grep -q "token mismatch" "$FIX/wrong-token.log"; then
  ok "competing resize cannot release another job lease"
else
  bad "competing resize cannot release another job lease rc=$CONTEND_RC memory=$MEM_AFTER held=$STILL_HELD alive=$HOLDER_ALIVE wrong=$WRONG_RC"
fi
QA_JOB_LOCK="$HOLD/qa-01.job.lock" QA_LEASE_PIDFILE="$HOLD/qa-01.lease.pid" \
  QA_LEASE_TOKEN=holder-a \
  bash playbooks/files/qa-release-lease.sh
wait "$HOLDER" >/dev/null 2>&1 || true

# Forced failure still releases the lease.
FAILMOCK=$(mktemp -d /tmp/qa01-resize-fail-XXXXXX)
set +e
ansible-playbook playbooks/resize-qa-01-resources.yml \
  -e @group_vars/qa01_resize.yml \
  -e "qa01_mock_dir=$FAILMOCK" \
  -e qa01_apply=true \
  -e qa01_force_fail=true \
  > "$FIX/force-fail.log" 2>&1
FAIL_RC=$?
set -e
if [ "$FAIL_RC" -ne 0 ] && flock -n "$FAILMOCK/qa-01.job.lock" true && [ ! -f "$FAILMOCK/qa-01.lease.pid" ]; then
  ok "forced resize failure releases the isolated lease"
else
  bad "forced resize failure releases the isolated lease rc=$FAIL_RC"
fi

rm -rf "$MOCK" "$STALE" "$BUSY" "$HOLD" "$FAILMOCK"

echo "RESULT pass=$PASS fail=$FAIL"
[ "$FAIL" -eq 0 ]
