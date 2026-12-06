#!/bin/bash
# One Ubuntu LTS hop inside a container. Target is 26.04 (resolute), stable only.
# Third-party apt repos are moved aside so they cannot block the release upgrade.
set -uo pipefail
export DEBIAN_FRONTEND=noninteractive
export NEEDRESTART_MODE=a
export RELEASE_UPGRADER_NO_SCREEN=1
export APT_LISTCHANGES_FRONTEND=none
export LANG=C.UTF-8
export LC_ALL=C.UTF-8

. /etc/os-release
echo "START version=${VERSION_ID:-unknown} codename=${VERSION_CODENAME:-unknown}"
if [[ "${VERSION_ID:-}" == "26.04" ]]; then
  echo "AT_TARGET"
  exit 0
fi

mkdir -p /etc/apt/apt.conf.d
cat >/etc/apt/apt.conf.d/99os-upgrade <<'EOF'
Dpkg::Options {
   "--force-confdef";
   "--force-confold";
};
EOF

if [[ -L /etc/resolv.conf ]]; then
  rm -f /etc/resolv.conf
fi
printf 'nameserver 10.92.3.10\nnameserver 10.92.3.203\n' >/etc/resolv.conf

command -v pm2 >/dev/null 2>&1 && pm2 save || true

mkdir -p /root/pre-os-apt
shopt -s nullglob
for f in /etc/apt/sources.list.d/*; do
  base="$(basename "$f")"
  case "$base" in
    ubuntu.sources|ubuntu.list) ;;
    *) mv "$f" "/root/pre-os-apt/$base" ;;
  esac
done

apt-get update -y
apt-get -y upgrade
apt-get -y dist-upgrade
apt-get install -y ubuntu-release-upgrader-core
sed -i 's/^Prompt=.*/Prompt=lts/' /etc/update-manager/release-upgrades

if ! do-release-upgrade -f DistUpgradeViewNonInteractive; then
  echo "UPGRADER_EXIT_NONZERO"
  exit 20
fi
echo "HOP_DONE"
exit 0
