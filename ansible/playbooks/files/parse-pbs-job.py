#!/usr/bin/env python3
"""Parse one Proxmox backup job list into retention metadata."""
import json
import sys

raw = sys.stdin.read()
jobs = json.loads(raw[raw.find("[") :])
if not jobs:
    raise SystemExit("no PBS jobs found")
job = jobs[0]
prune = job.get("prune-backups")
if isinstance(prune, str):
    parsed = {}
    for item in prune.split(","):
        if "=" in item:
            key, value = item.split("=", 1)
            parsed[key] = value
    prune = parsed
print(
    json.dumps(
        {
            "job_count": len(jobs),
            "prune": prune,
            "lockwait": job.get("lockwait"),
            "storage": job.get("storage"),
        }
    )
)
