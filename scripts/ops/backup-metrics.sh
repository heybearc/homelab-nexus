#!/bin/bash
# Export PBS snapshot age and backup-storage usage for Prometheus.
# Run on prox1. Writes the Debian node_exporter textfile directory.
set -u
export PATH="/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"

TEXTFILE_DIR="${TEXTFILE_DIR:-/var/lib/prometheus/node-exporter}"
FINAL_FILE="${TEXTFILE_DIR}/backup_metrics.prom"
TMP_FILE="${FINAL_FILE}.tmp"

mkdir -p "$TEXTFILE_DIR"

python3 - "$TMP_FILE" <<'PY'
import json, os, subprocess, sys, time

out_path = sys.argv[1]
now = time.time()

def pvesh(path, *extra):
    raw = subprocess.check_output(
        ["pvesh", "get", path, "--output-format", "json", *extra],
        text=True,
        stderr=subprocess.DEVNULL,
    )
    return json.loads(raw)

def max_age_hours(schedule: str) -> int:
    s = (schedule or "").strip().lower()
    first = s.split()[0] if s else "daily"
    if "monthly" in s:
        return 40 * 24
    if first in {"sat", "sun", "mon", "tue", "wed", "thu", "fri", "weekly"}:
        return 8 * 24
    return 36

jobs = []
try:
    jobs = pvesh("/cluster/backup")
except Exception:
    jobs = []

expected = {}
for job in jobs:
    if not job.get("enabled", 1):
        continue
    age = max_age_hours(str(job.get("schedule") or "daily"))
    storage = str(job.get("storage") or "")
    vmids = []
    if job.get("all"):
        continue
    raw = str(job.get("vmid") or "")
    for part in raw.replace(";", ",").split(","):
        part = part.strip()
        if part.isdigit():
            vmids.append(part)
    for vmid in vmids:
        prev = expected.get(vmid)
        if prev is None or age < prev[0]:
            expected[vmid] = (age, storage)

newest = {}
for storage in ("pbs", "truenas-backups"):
    try:
        rows = pvesh("/nodes/prox1/storage/%s/content" % storage)
    except Exception:
        continue
    for row in rows:
        vmid = str(row.get("vmid") or "")
        ctime = int(row.get("ctime") or 0)
        if not vmid.isdigit() or ctime <= 0:
            continue
        prev = newest.get(vmid)
        if prev is None or ctime > prev:
            newest[vmid] = ctime

lines = [
    "# HELP proxmox_backup_last_success Unix time of the newest backup snapshot.",
    "# TYPE proxmox_backup_last_success gauge",
    "# HELP proxmox_backup_age_seconds Age of the newest backup snapshot.",
    "# TYPE proxmox_backup_age_seconds gauge",
    "# HELP proxmox_backup_max_age_seconds Age at which this guest is stale.",
    "# TYPE proxmox_backup_max_age_seconds gauge",
    "# HELP proxmox_backup_stale 1 when the newest snapshot is older than the job allows.",
    "# TYPE proxmox_backup_stale gauge",
    "# HELP homelab_storage_used_ratio Used fraction of a backup storage.",
    "# TYPE homelab_storage_used_ratio gauge",
]

for vmid, (max_h, storage) in sorted(expected.items(), key=lambda kv: int(kv[0])):
    last = newest.get(vmid, 0)
    age = (now - last) if last else 1e12
    stale = 1 if (not last or age > max_h * 3600) else 0
    labels = 'vmid="%s",storage="%s"' % (vmid, storage or "unknown")
    lines.append("proxmox_backup_last_success{%s} %s" % (labels, int(last)))
    lines.append("proxmox_backup_age_seconds{%s} %.0f" % (labels, age if last else -1))
    lines.append("proxmox_backup_max_age_seconds{%s} %d" % (labels, max_h * 3600))
    lines.append("proxmox_backup_stale{%s} %d" % (labels, stale))

try:
    stores = pvesh("/nodes/prox1/storage")
except Exception:
    stores = []
for store in stores:
    name = store.get("storage")
    if name not in ("pbs", "truenas-backups", "truenas-zvol"):
        continue
    total = float(store.get("total") or 0)
    used = float(store.get("used") or 0)
    if total <= 0:
        continue
    lines.append('homelab_storage_used_ratio{storage="%s"} %.4f' % (name, used / total))

lines.append("proxmox_backup_metrics_updated %d" % int(now))
open(out_path, "w").write("\n".join(lines) + "\n")
PY

mv "$TMP_FILE" "$FINAL_FILE"
chmod 644 "$FINAL_FILE"
