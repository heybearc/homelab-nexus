#!/bin/bash
# Isolated Ansible guard fixtures. Never contacts CT115.
set -euo pipefail

ROOT=$(cd "$(dirname "$0")/../../.." && pwd)
ANSIBLE_DIR="$ROOT/ansible"
FIX=$(mktemp -d /tmp/qa01-ansible-fixture-XXXXXX)
PASS=0
FAIL=0
ok() { echo "PASS: $1"; PASS=$((PASS + 1)); }
bad() { echo "FAIL: $1"; FAIL=$((FAIL + 1)); }

cleanup() { rm -rf "$FIX"; }
trap cleanup EXIT

mkdir -p "$FIX"
echo stale > "$FIX/qa-01.maintenance"
echo baseline > "$FIX/baseline.txt"
SUM_BEFORE=$(cksum "$FIX/baseline.txt" "$FIX/qa-01.maintenance")

cd "$ANSIBLE_DIR"

# Default run: apply false, live false, stale marker present.
ansible-playbook playbooks/modernize-qa-01.yml \
  -e @group_vars/qa01_deploy.yml \
  -e "qa01_fixture_dir=$FIX" \
  > "$FIX/default.log"
if [ ! -f "$FIX/applied.stamp" ] && [ "$(cksum "$FIX/baseline.txt" "$FIX/qa-01.maintenance")" = "$SUM_BEFORE" ]; then
  ok "default run writes nothing with a stale marker"
else
  bad "default run writes nothing with a stale marker"
fi

# Check mode with apply requested still writes nothing.
ansible-playbook playbooks/modernize-qa-01.yml --check \
  -e @group_vars/qa01_deploy.yml \
  -e "qa01_fixture_dir=$FIX" \
  -e qa01_apply=true \
  > "$FIX/check.log"
if [ ! -f "$FIX/applied.stamp" ] && [ "$(cksum "$FIX/baseline.txt" "$FIX/qa-01.maintenance")" = "$SUM_BEFORE" ]; then
  ok "check mode writes nothing even when apply is requested"
else
  bad "check mode writes nothing even when apply is requested"
fi

# Live apply remains on hold. Do not contact CT115.
if grep -q "CT115 apply is on hold for independent review" playbooks/modernize-qa-01.yml \
  && grep -q "qa01_allow_live: false" group_vars/qa01_deploy.yml \
  && grep -q "qa01_apply: false" group_vars/qa01_deploy.yml; then
  ok "live CT115 apply stays on hold in source"
else
  bad "live CT115 apply stays on hold in source"
fi

# apply=true without allow_live or fixture must not write and must not need CT115.
ansible-playbook playbooks/modernize-qa-01.yml \
  -e @group_vars/qa01_deploy.yml \
  -e qa01_apply=true \
  > "$FIX/apply-no-live.log"
if [ ! -f "$FIX/applied.stamp" ]; then
  ok "apply without live or fixture writes nothing"
else
  bad "apply without live or fixture writes nothing"
fi

# Fixture apply may write only under the exclusive lease.
ansible-playbook playbooks/modernize-qa-01.yml \
  -e @group_vars/qa01_deploy.yml \
  -e "qa01_fixture_dir=$FIX" \
  -e qa01_apply=true \
  > "$FIX/fixture-apply.log"
if [ -f "$FIX/applied.stamp" ]; then
  ok "fixture apply writes only after lease checks"
else
  bad "fixture apply writes only after lease checks"
fi

echo "RESULT pass=$PASS fail=$FAIL"
[ "$FAIL" -eq 0 ]
