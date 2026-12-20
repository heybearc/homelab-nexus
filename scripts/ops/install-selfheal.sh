#!/usr/bin/env bash
# Install disk, backup, and verify healers on prox1 / PBS.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
SSH_CONFIG="${SSH_CONFIG:-$ROOT/.cloudy-work/ssh_config_master.conf}"
SSH=(ssh -F "$SSH_CONFIG" -o BatchMode=yes -o ConnectTimeout=10)
SCP=(scp -F "$SSH_CONFIG" -o BatchMode=yes -o ConnectTimeout=10)

log() { printf '[install-selfheal] %s\n' "$*"; }

for script in disk-heal.sh backup-metrics.sh backup-retry.sh snapshot-lock-heal.sh backup-summary.sh patch-cadence.sh; do
  log "copy $script"
  "${SCP[@]}" "$ROOT/scripts/ops/$script" "prox1:/usr/local/sbin/$script"
  "${SSH[@]}" prox1 "chmod 755 /usr/local/sbin/$script"
done

log "write cron"
"${SSH[@]}" prox1 'cat > /etc/cron.d/homelab-selfheal << "EOF"
SHELL=/bin/bash
MAILTO=""
PATH=/usr/local/sbin:/usr/sbin:/usr/bin:/sbin:/bin
*/15 * * * * root /usr/local/sbin/disk-heal.sh >>/var/log/disk-heal.cron.log 2>&1
15 * * * * root /usr/local/sbin/backup-metrics.sh >>/var/log/backup-metrics.cron.log 2>&1
20 8,12 * * * root /usr/local/sbin/backup-retry.sh >>/var/log/backup-retry.log 2>&1
EOF
chmod 644 /etc/cron.d/homelab-selfheal
# Hourly metrics used to live in root crontab with a broken PATH.
crontab -l 2>/dev/null | grep -v backup-metrics.sh | crontab - || true
mkdir -p /var/lib/prometheus/node-exporter /etc/patch-cadence
'

log "create weekly PBS verify job if missing"
if "${SSH[@]}" prox3 'qm guest exec 110 -- proxmox-backup-manager verify-job show homelab-weekly' >/dev/null 2>&1; then
  log "PBS verify job already present"
else
  "${SSH[@]}" prox3 'qm guest exec 110 -- proxmox-backup-manager verify-job create homelab-weekly --store homelab --schedule "sun 04:00" --ignore-verified true --outdated-after 7 --comment "Weekly homelab datastore verify"'
fi

log "seed metrics"
"${SSH[@]}" prox1 '/usr/local/sbin/backup-metrics.sh'
log "done"
