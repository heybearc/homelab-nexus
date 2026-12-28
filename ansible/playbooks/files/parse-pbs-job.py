#!/usr/bin/env python3
"""Parse Proxmox backup jobs into PBS retention metadata."""
import json
import sys

raw = sys.stdin.read()
jobs = json.loads(raw[raw.find("[") :])
if not jobs:
    raise SystemExit("no PBS jobs found")

def parse_prune(prune):
    if isinstance(prune, str):
        parsed = {}
        for item in prune.split(","):
            if "=" in item:
                key, value = item.split("=", 1)
                parsed[key] = value
        return parsed
    return prune or {}

pbs_jobs = [job for job in jobs if job.get("storage") == "pbs"]
if not pbs_jobs:
    raise SystemExit("no jobs target storage pbs")
job = next((item for item in pbs_jobs if item.get("prune-backups")), None)
if job is None:
    raise SystemExit("no PBS job has prune-backups")
print(
    json.dumps(
        {
            "job_count": len(jobs),
            "pbs_job_count": len(pbs_jobs),
            "prune": parse_prune(job.get("prune-backups")),
            "lockwait": job.get("lockwait"),
            "storage": job.get("storage"),
        }
    )
)
