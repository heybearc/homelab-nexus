#!/bin/bash
# Isolated INF-CI-001 negative cases for apply guards. No guest writes.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
BIND="$ROOT/ansible/playbooks/files/woodpecker-guest-bind.py"
WORKER="$ROOT/ansible/playbooks/tasks/configure-ci-worker.yml"
CONTROLLER="$ROOT/ansible/playbooks/tasks/configure-woodpecker-controller.yml"
CREATE_WORKER="$ROOT/ansible/playbooks/tasks/create-ci-worker-vm.yml"
CREATE_LXC="$ROOT/ansible/playbooks/tasks/create-woodpecker-lxc.yml"
DEPLOY="$ROOT/ansible/playbooks/deploy-woodpecker.yml"

python3 "$BIND" --self-test

WORKDIR="$(mktemp -d /tmp/inf-ci-001-guard.XXXXXX)"
trap 'rm -rf -- "$WORKDIR"' EXIT

set +e
printf '%s\n' 'authorized_keys' 'id_ed25519' | python3 "$BIND" audit-ssh-names >"$WORKDIR/ssh.out" 2>"$WORKDIR/ssh.err"
ssh_rc=$?
set -e
test "$ssh_rc" -eq 2
grep -q 'id_ed25519' "$WORKDIR/ssh.err"
if grep -qi 'PRIVATE' "$WORKDIR/ssh.err" "$WORKDIR/ssh.out"; then
  echo "ssh-audit-exposed-material"
  exit 1
fi
echo "unexpected-ssh-key-refused"

set +e
printf '%s\n' 'name: ci-01' 'ipconfig0: ip=10.92.3.99/24,gw=10.92.3.1' \
  | python3 "$BIND" bind-qemu ci-01 10.92.3.89 24 >"$WORKDIR/ip.out" 2>"$WORKDIR/ip.err"
ip_rc=$?
set -e
test "$ip_rc" -eq 2
grep -q 'conflict:' "$WORKDIR/ip.err"
echo "mismatched-worker-ip-refused"

set +e
printf '%s\n' \
  'WOODPECKER_SERVER=10.92.3.88:9000' \
  'WOODPECKER_AGENT_SECRET=validate-agent-secret-not-for-lab' \
  'WOODPECKER_HOSTNAME=ci-01' \
  'WOODPECKER_MAX_WORKFLOWS=1' \
  'WOODPECKER_BACKEND=docker' \
  'WOODPECKER_HEALTHCHECK=true' \
  'WOODPECKER_HEALTHCHECK_ADDR=127.0.0.1:3000' \
  'WOODPECKER_GITHUB_SECRET=nope' \
  | python3 "$BIND" audit-env-keys \
    'WOODPECKER_SERVER,WOODPECKER_AGENT_SECRET,WOODPECKER_HOSTNAME,WOODPECKER_MAX_WORKFLOWS,WOODPECKER_BACKEND,WOODPECKER_HEALTHCHECK,WOODPECKER_HEALTHCHECK_ADDR' \
    >"$WORKDIR/env.out" 2>"$WORKDIR/env.err"
env_rc=$?
set -e
test "$env_rc" -eq 2
echo "job-credential-env-refused"

if grep -q 'rm -f /root/.ssh/id_rsa' "$WORKER"; then
  echo "worker-still-deletes-root-keys"
  exit 1
fi
if grep -q 'StrictHostKeyChecking=accept-new' "$WORKER" "$CREATE_WORKER" "$DEPLOY"; then
  echo "ssh-still-accepts-new-host-keys"
  exit 1
fi
if grep -q '/root/.ssh/authorized_keys' "$CREATE_WORKER"; then
  echo "worker-still-imports-node-authorized-keys"
  exit 1
fi
if grep -q 'pct push .*authorized_keys' "$CREATE_LXC"; then
  echo "controller-still-pushes-authorized-keys"
  exit 1
fi
grep -q 'inf-ci-001-ci-01-seed.iso' "$CREATE_WORKER"
grep -q 'homelab_root_pubkey' "$CREATE_WORKER"
grep -q 'ssh_authorized_keys' "$ROOT/ansible/playbooks/templates/ci-worker-cloud-init.yml.j2"
grep -q 'name: root' "$ROOT/ansible/playbooks/templates/ci-worker-cloud-init.yml.j2"
grep -q 'name: ubuntu' "$ROOT/ansible/playbooks/templates/ci-worker-cloud-init.yml.j2"
if grep -q '^ssh_authorized_keys:' "$ROOT/ansible/playbooks/templates/ci-worker-cloud-init.yml.j2"; then
  echo "worker-cloud-init-authorizes-default-user"
  exit 1
fi
if grep -q 'rm -f /home/ubuntu/.ssh/authorized_keys' "$ROOT/ansible/playbooks/templates/ci-worker-cloud-init.yml.j2"; then
  echo "worker-cloud-init-deletes-ubuntu-authorized-keys"
  exit 1
fi
if grep -q 'cicustom' "$CREATE_WORKER"; then
  echo "worker-still-uses-cicustom-snippets"
  exit 1
fi
grep -q 'verify-snippet-ownership' "$CREATE_WORKER"
grep -q '%U:%G:%a' "$CREATE_WORKER"
if grep -q '%U %G %a' "$CREATE_WORKER"; then
  echo "worker-stat-format-splits-on-remote-shell"
  exit 1
fi
grep -q '/var/lib/vz/template/iso/inf-ci-001-ci-01-seed.iso' "$CREATE_WORKER"
grep -q 'remote_tmp/homelab_root.pub' "$CREATE_WORKER"
if grep -q 'qm cloudinit dump.*user' "$CREATE_WORKER"; then
  echo "worker-still-trusts-generated-cloudinit-dump"
  exit 1
fi
grep -q 'audit-authorized-keys' "$CREATE_LXC"
grep -q 'audit-no-authorized-keys' "$ROOT/ansible/playbooks/tasks/bind-woodpecker-guests.yml"
if grep -q 'ubuntu-authorized-keys-present' "$ROOT/ansible/playbooks/tasks/bind-woodpecker-guests.yml"; then
  echo "bind-treats-empty-ubuntu-authorized-keys-as-unexpected"
  exit 1
fi
grep -q 'systemctl restart docker' "$WORKER"
grep -q 'ufw allow out to any port 443 proto tcp' "$WORKER"
if grep -q 'ufw allow out 443 proto tcp' "$WORKER"; then
  echo "worker-https-egress-rule-has-wrong-ufw-syntax"
  exit 1
fi
grep -q 'systemctl restart docker' "$CONTROLLER"
if grep -R --include='*.yml' -n "{{.Status}}" "$ROOT/ansible/playbooks" | grep -v '{% raw %}'; then
  echo "docker-status-format-is-templated-by-jinja"
  exit 1
fi
grep -q 'set -euo pipefail' "$WORKER"
grep -q 'set -euo pipefail' "$CONTROLLER"

# Nested shell without pipefail can hide a failed inner command.
set +e
bash -c 'false; echo nested-without-failfast'
loose_rc=$?
bash -c 'set -euo pipefail; false; echo nested-without-failfast'
strict_rc=$?
set -e
test "$loose_rc" -eq 0
test "$strict_rc" -ne 0
echo "nested-shell-failfast-ok"

owned="$(mktemp -d /tmp/inf-ci-001-guard-owned.XXXXXX)"
unowned="$(mktemp /tmp/inf-ci-001-guard-unowned.XXXXXX)"
printf 'keep\n' >"$owned/owned.txt"
printf 'keep\n' >"$unowned"
rm -rf -- "$owned"
test ! -e "$owned"
test -f "$unowned"
rm -f -- "$unowned"
echo "owned-temp-cleanup-ok"
echo "provision-guards-ok"
