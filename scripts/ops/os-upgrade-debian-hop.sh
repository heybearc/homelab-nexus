#!/bin/bash
# Upgrade a Debian container to stable trixie. Third-party apt sources are set aside.
set -uo pipefail
export DEBIAN_FRONTEND=noninteractive
export NEEDRESTART_MODE=a
export LANG=C.UTF-8
export LC_ALL=C.UTF-8

. /etc/os-release
echo "START version=${VERSION_ID:-unknown} codename=${VERSION_CODENAME:-unknown}"
if [[ "${VERSION_CODENAME:-}" == "trixie" ]]; then
  echo "AT_TARGET"
  exit 0
fi

mkdir -p /etc/apt/apt.conf.d /root/pre-os-apt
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

shopt -s nullglob
for f in /etc/apt/sources.list.d/*; do
  base="$(basename "$f")"
  case "$base" in
    debian.sources|debian.list) ;;
    *) mv "$f" "/root/pre-os-apt/$base" ;;
  esac
done

sed -i 's/bookworm/trixie/g' /etc/apt/sources.list /etc/apt/sources.list.d/debian.sources /etc/apt/sources.list.d/debian.list 2>/dev/null || true

apt-get update -y
apt-get -y upgrade
apt-get -y full-upgrade
echo "HOP_DONE"
exit 0
