#!/bin/bash
# Linux fixture for actual Woodpecker create/rerun commands against mocks.
# No real guests, Proxmox writes, or lab access changes.
set -euo pipefail

if [ "$(uname -s)" != "Linux" ]; then
  echo "linux-fixture-required"
  exit 1
fi

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
MOCK_PY="$ROOT/scripts/ops/woodpecker-create-mock.py"
PLAYBOOK="$ROOT/ansible/playbooks/fixture-woodpecker-create.yml"
INTENDED='ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIFixtureHomelabRootKey homelab_root'
EXTRA='ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIFixtureUnexpectedKey other'

WORKDIR="$(mktemp -d /tmp/inf-ci-001-create-rerun.XXXXXX)"
cleanup() { rm -rf -- "$WORKDIR"; }
trap cleanup EXIT

setup_mocks() {
  local mock_root="$1"
  mkdir -p "$mock_root/bin" "$mock_root/guest-bin" "$mock_root/pve/lxc" "$mock_root/pve/qemu-server" \
    "$mock_root/vz/template/cache" "$mock_root/vz/template/iso" "$mock_root/vz/snippets" "$mock_root/guests"
  : >"$mock_root/writes.log"
  printf '%s\n' "$INTENDED" >"$mock_root/homelab_root.pub"
  : >"$mock_root/ssh_config"
  local tool
  for tool in ssh scp pct qm pveam curl sha256sum install; do
    ln -sf "$MOCK_PY" "$mock_root/bin/$tool"
  done
  for tool in apt-get systemctl; do
    ln -sf "$MOCK_PY" "$mock_root/guest-bin/$tool"
  done
  chmod 755 "$MOCK_PY"
}

run_fixture() {
  local mock_root="$1"
  local scope="$2"
  WOODPECKER_MOCK_ROOT="$mock_root" \
  WOODPECKER_MOCK_BIN="$mock_root/bin" \
  WOODPECKER_MOCK_GUEST_BIN="$mock_root/guest-bin" \
  PATH="$mock_root/bin:$PATH" \
  ansible-playbook "$PLAYBOOK" \
    -e "woodpecker_fixture_scope=$scope" \
    -e "homelab_ssh_config=$mock_root/ssh_config" \
    -e "homelab_root_pubkey=$mock_root/homelab_root.pub" \
    -e "homelab_root_key=$mock_root/homelab_root.pub"
}

seed_lxc() {
  local mock_root="$1"
  local ip="$2"
  local keys="$3"
  mkdir -p "$mock_root/guests/lxc-213/root/.ssh" "$mock_root/guests/lxc-213/tmp"
  cat >"$mock_root/pve/lxc/213.conf" <<EOF
hostname: woodpecker-01
net0: name=eth0,bridge=vmbr0923,ip=${ip}/24,gw=10.92.3.1
EOF
  printf '%s\n' "$keys" >"$mock_root/guests/lxc-213/root/.ssh/authorized_keys"
}

seed_qemu() {
  local mock_root="$1"
  local ip="$2"
  mkdir -p "$mock_root/vz/snippets"
  printf '%s\n' '#cloud-config' "hostname: ci-01" 'ssh_authorized_keys:' "  - $INTENDED" 'packages:' '  - qemu-guest-agent' \
    >"$mock_root/vz/snippets/inf-ci-001-ci-01-user-data.yml"
  chmod 600 "$mock_root/vz/snippets/inf-ci-001-ci-01-user-data.yml"
  cat >"$mock_root/pve/qemu-server/214.conf" <<EOF
name: ci-01
agent: enabled=1
ide2: truenas-proxmox:vm-214-cloudinit,media=cdrom
ipconfig0: ip=${ip}/24,gw=10.92.3.1
cicustom: user=local:snippets/inf-ci-001-ci-01-user-data.yml
sshkeys: ssh-ed25519%20AAAAC3NzaC1lZDI1NTE5AAAAIFixtureHomelabRootKey%20homelab_root
scsi0: truenas-proxmox:vm-214-disk-0
status: running
EOF
}

echo "===== CREATE ====="
CREATE="$WORKDIR/create"
setup_mocks "$CREATE"
run_fixture "$CREATE" all
grep -q 'pct create 213' "$CREATE/writes.log"
grep -q 'qm create 214' "$CREATE/writes.log"
grep -q 'qm set 214 --cicustom' "$CREATE/writes.log"
grep -q 'qm start 214' "$CREATE/writes.log"
if grep -q 'overwrite-authorized-keys' "$CREATE/writes.log"; then
  echo "create-overwrote-authorized-keys"
  exit 1
fi
grep -qF "$INTENDED" "$CREATE/guests/lxc-213/root/.ssh/authorized_keys"
if grep -qF "$EXTRA" "$CREATE/guests/lxc-213/root/.ssh/authorized_keys"; then
  echo "create-imported-unexpected-key"
  exit 1
fi
python3 - "$CREATE/pve/qemu-server/214.conf" "$CREATE/homelab_root.pub" <<'PY'
import pathlib, sys
from urllib.parse import unquote
cfg = pathlib.Path(sys.argv[1]).read_text()
intended = pathlib.Path(sys.argv[2]).read_text().strip()
assert "cicustom: user=local:snippets/inf-ci-001-ci-01-user-data.yml" in cfg
assert "ipconfig0: ip=10.92.3.89/24" in cfg
sshkeys = ""
for line in cfg.splitlines():
    if line.startswith("sshkeys:"):
        sshkeys = unquote(line.split(":", 1)[1].strip())
assert sshkeys == intended
snippet = pathlib.Path(sys.argv[1]).parents[2] / "vz/snippets/inf-ci-001-ci-01-user-data.yml"
text = snippet.read_text()
assert "qemu-guest-agent" in text
assert intended in text
assert oct(snippet.stat().st_mode & 0o777) == "0o600"
print("effective-bootstrap-ok")
PY
echo "create-ok"

echo "===== RERUN PRESERVES KEYS ====="
RERUN="$WORKDIR/rerun"
setup_mocks "$RERUN"
seed_lxc "$RERUN" "10.92.3.88" "$INTENDED"
seed_qemu "$RERUN" "10.92.3.89"
run_fixture "$RERUN" all
if grep -q 'pct create 213' "$RERUN/writes.log"; then
  echo "rerun-recreated-controller"
  exit 1
fi
if grep -q 'qm create 214' "$RERUN/writes.log"; then
  echo "rerun-recreated-worker"
  exit 1
fi
if grep -q 'overwrite-authorized-keys' "$RERUN/writes.log"; then
  echo "rerun-overwrote-authorized-keys"
  exit 1
fi
grep -qF "$INTENDED" "$RERUN/guests/lxc-213/root/.ssh/authorized_keys"
echo "existing-key-preservation-ok"

echo "===== WRONG IP NO WRITES ====="
WRONG="$WORKDIR/wrong-ip"
setup_mocks "$WRONG"
seed_lxc "$WRONG" "10.92.3.99" "$INTENDED"
set +e
run_fixture "$WRONG" controller >"$WORKDIR/wrong-lxc.out" 2>"$WORKDIR/wrong-lxc.err"
wrong_lxc_rc=$?
set -e
test "$wrong_lxc_rc" -ne 0
if grep -Eq 'pct exec 213 apt|pct push 213|pct create 213' "$WRONG/writes.log"; then
  echo "wrong-controller-ip-wrote-guest"
  exit 1
fi
echo "wrong-controller-ip-no-writes"

setup_mocks "$WRONG"
seed_qemu "$WRONG" "10.92.3.99"
set +e
run_fixture "$WRONG" worker >"$WORKDIR/wrong-vm.out" 2>"$WORKDIR/wrong-vm.err"
wrong_vm_rc=$?
set -e
test "$wrong_vm_rc" -ne 0
if grep -Eq 'qm set 214|qm create 214|qm start 214' "$WRONG/writes.log"; then
  echo "wrong-worker-ip-wrote-guest"
  exit 1
fi
echo "wrong-worker-ip-no-writes"

echo "===== UNEXPECTED KEYS NO WRITES ====="
KEYS="$WORKDIR/unexpected"
setup_mocks "$KEYS"
seed_lxc "$KEYS" "10.92.3.88" "$INTENDED
$EXTRA"
set +e
run_fixture "$KEYS" controller >"$WORKDIR/unexpected.out" 2>"$WORKDIR/unexpected.err"
unexpected_rc=$?
set -e
test "$unexpected_rc" -ne 0
if grep -Eq 'pct exec 213 apt|pct push 213' "$KEYS/writes.log"; then
  echo "unexpected-key-wrote-guest"
  exit 1
fi
grep -qF "$EXTRA" "$KEYS/guests/lxc-213/root/.ssh/authorized_keys"
if grep -qi 'PRIVATE' "$WORKDIR/unexpected.out" "$WORKDIR/unexpected.err"; then
  echo "unexpected-key-exposed-material"
  exit 1
fi
echo "unexpected-keys-refused-before-writes"
echo "create-rerun-fixture-ok"
