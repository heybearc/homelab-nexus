#!/usr/bin/env python3
"""Put one Proxmox guest on the production backup path.

Sets onboot, moves disks off NFS truenas-proxmox onto truenas-zvol, ensures a
PBS snapshot job, and runs the first backup when the datastore has no snapshot.

  scripts/ops/enroll-production-guest.py <vmid> [--check]

Refuses to move a disk while another qm/pct move is already running.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys

BACKUP_STORAGE = os.environ.get("LAB_BACKUP_STORAGE", "pbs")
DISK_STORAGE = os.environ.get("LAB_DISK_STORAGE", "truenas-zvol")
NFS_STORAGE = "truenas-proxmox"
SCHEDULE = os.environ.get("LAB_SCHEDULE", "daily")
PRUNE = os.environ.get(
    "LAB_PRUNE",
    "keep-daily=7,keep-weekly=4,keep-monthly=3,keep-yearly=1",
)
WANT_PRUNE = {
    "keep-daily": "7",
    "keep-weekly": "4",
    "keep-monthly": "3",
    "keep-yearly": "1",
}

INSPECT = r"""
import glob, json, sys
vmid = sys.argv[1]
path = kind = None
for pattern, k in (
    ("/etc/pve/nodes/*/lxc/%s.conf" % vmid, "lxc"),
    ("/etc/pve/nodes/*/qemu-server/%s.conf" % vmid, "qemu"),
):
    found = glob.glob(pattern)
    if found:
        path, kind = found[0], k
        break
if not path:
    print("guest %s not found" % vmid, file=sys.stderr)
    sys.exit(1)
node = path.split("/")[4]
prefixes = ("scsi", "sata", "virtio", "ide", "efidisk", "tpmstate", "rootfs", "mp", "unused")
skip = {
    "boot", "name", "hostname", "memory", "cores", "ostype", "arch", "swap",
    "unprivileged", "features", "nameserver", "searchdomain", "description",
    "meta", "smbios1", "vmgenid", "agent", "bios", "cpu", "machine", "sockets",
    "scsihw", "tags", "startup", "lock",
}
disks = []
onboot = "0"
for raw in open(path):
    line = raw.strip()
    if not line or line.startswith("#") or ":" not in line:
        continue
    key, val = line.split(":", 1)
    key, val = key.strip(), val.strip()
    if key == "onboot":
        onboot = val
        continue
    if key in skip or key.startswith("net"):
        continue
    if not key.startswith(prefixes):
        continue
    if "media=cdrom" in val or val == "none" or val.startswith("none,"):
        continue
    if "cloudinit" in val:
        continue
    storage = val.split(",", 1)[0].split(":", 1)[0]
    disks.append({"key": key, "storage": storage})
print(json.dumps({"vmid": vmid, "kind": kind, "node": node, "onboot": onboot, "disks": disks}))
"""


def prox(
    *args: str, check: bool = True, input_text: str | None = None
) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        ["ssh", "-o", "BatchMode=yes", "prox", *args],
        text=True,
        capture_output=True,
        input=input_text,
    )
    if check and result.returncode != 0:
        sys.stderr.write(result.stderr)
        sys.stderr.write(result.stdout)
        raise SystemExit(result.returncode or 1)
    return result


def parse_json(result: subprocess.CompletedProcess[str]):
    text = result.stdout
    starts = [n for n in (text.find("["), text.find("{")) if n >= 0]
    if not starts:
        sys.stderr.write(result.stderr)
        raise SystemExit("no JSON from prox: %s" % text[:400])
    return json.loads(text[min(starts):])


def node_ssh(node: str, *args: str) -> subprocess.CompletedProcess[str]:
    return prox("ssh", "-o", "BatchMode=yes", node, *args)


def guest_running(node: str, kind: str, vmid: str) -> bool:
    tool = "pct" if kind == "lxc" else "qm"
    result = node_ssh(node, tool, "status", vmid)
    return "running" in result.stdout


def prune_ok(value) -> bool:
    if not isinstance(value, dict):
        return False
    return {key: str(value.get(key)) for key in WANT_PRUNE} == WANT_PRUNE


def job_lists(job: dict, vmid: str) -> bool:
    return vmid in str(job.get("vmid", "")).split(",")


def job_ok(job: dict) -> bool:
    return (
        job.get("storage") == BACKUP_STORAGE
        and job.get("mode") == "snapshot"
        and job.get("compress") == "zstd"
        and str(job.get("enabled")) == "1"
    )


def load_guest(vmid: str) -> dict:
    return parse_json(prox("python3", "-", vmid, input_text=INSPECT))


def move_running() -> bool:
    result = prox("ps", "-eo", "args=")
    return any(
        ("qm disk move" in line or "pct move-volume" in line)
        for line in result.stdout.splitlines()
    )


def set_onboot(guest: dict, changed: list[str]) -> None:
    if str(guest["onboot"]) == "1":
        return
    tool = "pct" if guest["kind"] == "lxc" else "qm"
    node_ssh(guest["node"], tool, "set", guest["vmid"], "--onboot", "1")
    changed.append("onboot")


def move_disks(guest: dict, changed: list[str]) -> dict:
    nfs = [disk for disk in guest["disks"] if disk["storage"] == NFS_STORAGE]
    if not nfs:
        return guest
    if move_running():
        raise SystemExit(
            "refusing to move %s: another disk move is already running" % guest["vmid"]
        )
    node = guest["node"]
    vmid = guest["vmid"]
    running = guest_running(node, guest["kind"], vmid)
    if guest["kind"] == "lxc":
        if running:
            node_ssh(node, "pct", "shutdown", vmid, "--timeout", "180")
        for disk in nfs:
            node_ssh(
                node,
                "pct",
                "move-volume",
                vmid,
                disk["key"],
                DISK_STORAGE,
                "--delete",
                "1",
            )
            changed.append("move %s" % disk["key"])
        if running:
            node_ssh(node, "pct", "start", vmid)
        return load_guest(vmid)

    live = [disk for disk in nfs if not disk["key"].startswith("tpmstate")]
    tpm = [disk for disk in nfs if disk["key"].startswith("tpmstate")]
    for disk in live:
        node_ssh(
            node,
            "qm",
            "disk",
            "move",
            vmid,
            disk["key"],
            DISK_STORAGE,
            "--delete",
            "1",
        )
        changed.append("move %s" % disk["key"])
    if tpm:
        if guest_running(node, "qemu", vmid):
            node_ssh(node, "qm", "shutdown", vmid, "--timeout", "180")
        for disk in tpm:
            node_ssh(
                node,
                "qm",
                "disk",
                "move",
                vmid,
                disk["key"],
                DISK_STORAGE,
                "--delete",
                "1",
            )
            changed.append("move %s" % disk["key"])
        if running:
            node_ssh(node, "qm", "start", vmid)
    return load_guest(vmid)


def ensure_job(vmid: str, changed: list[str]) -> str:
    jobs = parse_json(prox("pvesh", "get", "/cluster/backup", "--output-format", "json"))
    mine = [job for job in jobs if job_lists(job, vmid)]
    good = [job for job in mine if job_ok(job)]
    if good:
        dedicated = [job for job in good if str(job.get("vmid")) == vmid]
        target = dedicated[0] if dedicated else None
        if target and not prune_ok(target.get("prune-backups")):
            prox(
                "pvesh",
                "set",
                "/cluster/backup/%s" % target["id"],
                "--prune-backups",
                PRUNE,
            )
            changed.append("prune %s" % target["id"])
        return (dedicated or good)[0]["id"]

    solo = [job for job in mine if str(job.get("vmid")) == vmid]
    if solo:
        job = solo[0]
        prox(
            "pvesh",
            "set",
            "/cluster/backup/%s" % job["id"],
            "--storage",
            BACKUP_STORAGE,
            "--mode",
            "snapshot",
            "--compress",
            "zstd",
            "--schedule",
            SCHEDULE,
            "--enabled",
            "1",
            "--prune-backups",
            PRUNE,
        )
        changed.append("retarget %s" % job["id"])
        return job["id"]

    for job in mine:
        if job_ok(job):
            continue
        rest = [item for item in str(job.get("vmid", "")).split(",") if item and item != vmid]
        if rest:
            prox(
                "pvesh",
                "set",
                "/cluster/backup/%s" % job["id"],
                "--vmid",
                ",".join(rest),
            )
        else:
            prox("pvesh", "delete", "/cluster/backup/%s" % job["id"])
        changed.append("detach %s" % job["id"])

    prox(
        "pvesh",
        "create",
        "/cluster/backup",
        "--vmid",
        vmid,
        "--storage",
        BACKUP_STORAGE,
        "--schedule",
        SCHEDULE,
        "--mode",
        "snapshot",
        "--compress",
        "zstd",
        "--enabled",
        "1",
        "--prune-backups",
        PRUNE,
    )
    changed.append("create job")
    jobs = parse_json(prox("pvesh", "get", "/cluster/backup", "--output-format", "json"))
    created = [job for job in jobs if str(job.get("vmid")) == vmid and job_ok(job)]
    if not created:
        raise SystemExit("PBS job for %s was not created" % vmid)
    return created[0]["id"]


def snapshots(vmid: str) -> list[str]:
    items = parse_json(
        prox(
            "pvesh",
            "get",
            "/nodes/prox1/storage/pbs/content",
            "--output-format",
            "json",
        )
    )
    return [item.get("volid", "") for item in items if str(item.get("vmid")) == vmid]


def main() -> None:
    args = [arg for arg in sys.argv[1:] if not arg.startswith("-")]
    check = "--check" in sys.argv[1:]
    if len(args) != 1 or not args[0].isdigit():
        raise SystemExit("usage: enroll-production-guest.py <vmid> [--check]")
    vmid = args[0]
    move = os.environ.get("LAB_MOVE_DISK", "1") == "1"
    backup_now = os.environ.get("LAB_BACKUP_NOW", "1") == "1"
    changed: list[str] = []

    guest = load_guest(vmid)
    if check:
        print(
            json.dumps(
                {
                    "check": True,
                    "guest": guest,
                    "nfs": [disk["key"] for disk in guest["disks"] if disk["storage"] == NFS_STORAGE],
                    "jobs_ok": [
                        job["id"]
                        for job in parse_json(
                            prox("pvesh", "get", "/cluster/backup", "--output-format", "json")
                        )
                        if job_lists(job, vmid) and job_ok(job)
                    ],
                    "snapshots": snapshots(vmid),
                    "move_busy": move_running(),
                }
            )
        )
        return

    set_onboot(guest, changed)
    if move:
        guest = move_disks(guest, changed)
    nfs_left = [disk["key"] for disk in guest["disks"] if disk["storage"] == NFS_STORAGE]
    job_id = ensure_job(vmid, changed)
    have = snapshots(vmid)
    if backup_now and not have:
        if nfs_left:
            raise SystemExit(
                "guest %s still has disks on %s (%s); not starting a snapshot backup"
                % (vmid, NFS_STORAGE, ", ".join(nfs_left))
            )
        if move_running():
            raise SystemExit(
                "not starting vzdump for %s: a disk move is already running" % vmid
            )
        node_ssh(
            guest["node"],
            "vzdump",
            vmid,
            "--storage",
            BACKUP_STORAGE,
            "--mode",
            "snapshot",
            "--compress",
            "zstd",
        )
        changed.append("backup")
        have = snapshots(vmid)
        if not have:
            raise SystemExit("vzdump finished but PBS has no snapshot for %s" % vmid)

    print("CHANGED" if changed else "UNCHANGED")
    print(
        json.dumps(
            {
                "vmid": vmid,
                "node": guest["node"],
                "kind": guest["kind"],
                "actions": changed,
                "disks": guest["disks"],
                "job": job_id,
                "snapshots": have,
            }
        )
    )


if __name__ == "__main__":
    main()
