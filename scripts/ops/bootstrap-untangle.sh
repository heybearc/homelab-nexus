#!/usr/bin/env bash
# Bootstrap Untangle stack on Proxmox LXC CT202 @ 10.92.3.83
# Run from Mac: ./scripts/ops/bootstrap-untangle.sh
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
SSH_CONFIG="$ROOT/.cloudy-work/ssh_config_master.conf"
UNTANGLE_ROOT="${UNTANGLE_ROOT:-$HOME/Projects/untangle}"
UNTANGLE_REPO="${UNTANGLE_REPO:-https://github.com/heybearc/untangle.git}"
CTID=202
HOSTNAME=untangle
IP=10.92.3.83
GATEWAY=10.92.3.1
BRIDGE=vmbr0923
STORAGE=truenas-proxmox
TEMPLATE=local:vztmpl/ubuntu-22.04-standard_22.04-1_amd64.tar.zst

ssh_prox() { ssh -F "$SSH_CONFIG" prox "$@"; }

echo "=== Untangle bootstrap (CT${CTID} ${IP}) ==="

if ! ssh_prox "test -f /etc/pve/lxc/${CTID}.conf"; then
  echo "Creating LXC ${CTID}…"
  ssh_prox "pct create ${CTID} ${TEMPLATE} \
    --hostname ${HOSTNAME} \
    --cores 2 --memory 4096 --swap 512 \
    --rootfs ${STORAGE}:32 \
    --net0 name=eth0,bridge=${BRIDGE},ip=${IP}/24,gw=${GATEWAY} \
    --nameserver 10.92.3.10 \
    --searchdomain cloudigan.net \
    --unprivileged 1 --features nesting=1,keyctl=1 \
    --onboot 1 --start 1"
  echo "Installing SSH key…"
  cat "$HOME/.ssh/homelab_root.pub" | ssh_prox "pct exec ${CTID} -- tee /root/.ssh/authorized_keys"
  ssh_prox "pct exec ${CTID} -- chmod 600 /root/.ssh/authorized_keys"
else
  echo "CT${CTID} exists — starting…"
  ssh_prox "pct start ${CTID} 2>/dev/null || true"
fi

echo "Waiting for SSH…"
for i in $(seq 1 30); do
  if ssh -F "$SSH_CONFIG" -o ConnectTimeout=3 "root@${IP}" "echo ok" 2>/dev/null; then break; fi
  sleep 2
done

echo "Installing base packages…"
ssh -F "$SSH_CONFIG" "root@${IP}" bash -s <<'REMOTE'
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq curl ca-certificates gnupg rsync git docker.io docker-compose-v2
systemctl enable --now docker
if ! command -v node >/dev/null; then
  curl -fsSL https://deb.nodesource.com/setup_20.x | bash -
  apt-get install -y -qq nodejs
fi
npm install -g pm2
mkdir -p /opt/untangle /opt/untangle-sync /opt/ntfy
REMOTE

if [[ ! -d "$UNTANGLE_ROOT/untangle" || ! -d "$UNTANGLE_ROOT/untangle-sync" ]]; then
  echo "Untangle source not found at $UNTANGLE_ROOT — cloning ${UNTANGLE_REPO}"
  git clone "$UNTANGLE_REPO" "$UNTANGLE_ROOT"
fi

echo "Syncing untangle and untangle-sync from $UNTANGLE_ROOT…"
rsync -az --delete --exclude node_modules --exclude .next \
  -e "ssh -F $SSH_CONFIG" \
  "$UNTANGLE_ROOT/untangle/" "root@${IP}:/opt/untangle/"
rsync -az --delete --exclude node_modules --exclude data \
  -e "ssh -F $SSH_CONFIG" \
  "$UNTANGLE_ROOT/untangle-sync/" "root@${IP}:/opt/untangle-sync/"
ssh -F "$SSH_CONFIG" "root@${IP}" "mkdir -p /opt/untangle-sync/data"

if [[ -f "$ROOT/.env" ]]; then
  echo "Writing /opt/untangle/.env…"
  grep -E '^(LEANTIME|NTFY|OPS_|UNTANGLE_|N8N_OPS|N8N_UNTANGLE_|GOOGLE_|M365_|DATABASE_URL|NEXTAUTH_)' "$ROOT/.env" > /tmp/untangle.env || true
  echo "UNTANGLE_SYNC_DATA=/opt/untangle-sync/data" >> /tmp/untangle.env
  scp -F "$SSH_CONFIG" /tmp/untangle.env "root@${IP}:/opt/untangle/.env"
  grep -E '^(M365_|GOOGLE_|LEANTIME_|NTFY_|OPS_|UNTANGLE_|ANTHROPIC_|OPENAI_|OLLAMA_|ZAMMAD_|PROMETHEUS_)' "$ROOT/.env" > /tmp/untangle-sync.env || true
  echo "UNTANGLE_SYNC_DATA=/opt/untangle-sync/data" >> /tmp/untangle-sync.env
  scp -F "$SSH_CONFIG" /tmp/untangle-sync.env "root@${IP}:/opt/untangle-sync/.env"
fi

echo "Starting ntfy…"
scp -F "$SSH_CONFIG" "$ROOT/scripts/ops/ntfy-server.yml" "root@${IP}:/opt/ntfy/server.yml"
ssh -F "$SSH_CONFIG" "root@${IP}" bash -s <<'REMOTE'
cat > /opt/ntfy/docker-compose.yml <<'YAML'
services:
  ntfy:
    image: binwiederhier/ntfy:latest
    restart: unless-stopped
    command: serve
    environment:
      - NTFY_BASE_URL=https://push.cloudigan.net
      - NTFY_BEHIND_PROXY=true
    volumes:
      - ntfy-cache:/var/cache/ntfy
      - ntfy-data:/etc/ntfy
      - /opt/ntfy/server.yml:/etc/ntfy/server.yml:ro
    ports:
      - "8080:80"
volumes:
  ntfy-cache:
  ntfy-data:
YAML
cd /opt/ntfy && docker compose up -d
REMOTE

echo "Building and starting apps…"
ssh -F "$SSH_CONFIG" "root@${IP}" bash -s <<'REMOTE'
set -euo pipefail
cd /opt/untangle-sync && npm install --omit=dev
cd /opt/untangle && npm install && npm run build
pm2 delete untangle-sync untangle 2>/dev/null || true
pm2 start /opt/untangle-sync/server.js --name untangle-sync
cd /opt/untangle && pm2 start npm --name untangle -- start
pm2 save
pm2 startup systemd -u root --hp /root | tail -1 | bash || true
REMOTE

echo ""
echo "✓ Untangle running at http://${IP}:3001 (untangle), :3002 (untangle-sync), :8080 (ntfy)"
echo "Next: NPM → untangle.cloudigan.net → ${IP}:3001, push.cloudigan.net → ${IP}:8080"
echo "      Technitium A records for untangle.cloudigan.net and push.cloudigan.net → 10.92.3.3"
echo "      ./scripts/ops/setup-zammad-close-trigger.sh (needs ZAMMAD_API_TOKEN)"
