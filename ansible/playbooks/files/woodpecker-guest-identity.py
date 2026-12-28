#!/usr/bin/env python3
"""Classify planned Woodpecker guests against cluster inventory.

Exit 0 and print owned/free when IDs are unused or already the planned guests.
Exit 2 when a planned ID or name belongs to a different guest.
"""
from __future__ import annotations

import json
import sys


def conflict(message):
    print(message, file=sys.stderr)
    raise SystemExit(2)


def classify(guests, planned):
    by_id = {int(g["vmid"]): g for g in guests}
    by_name = {}
    for guest in guests:
        by_name.setdefault(guest.get("name"), []).append(guest)

    results = []
    for item in planned:
        vmid = int(item["vmid"])
        name = item["name"]
        gtype = item["type"]
        node = item["node"]
        current = by_id.get(vmid)
        named = by_name.get(name, [])

        if current is None and not named:
            results.append({"vmid": vmid, "name": name, "state": "free"})
            continue

        if current is None and named:
            other = named[0]
            conflict(
                f"conflict: name {name} already exists as {other.get('type')} "
                f"{other.get('vmid')} on {other.get('node')}"
            )

        if current.get("name") != name:
            conflict(
                f"conflict: {gtype} {vmid} is {current.get('name')} "
                f"on {current.get('node')}, not {name}"
            )
        if current.get("type") != gtype:
            conflict(f"conflict: {vmid} {name} is type {current.get('type')}, not {gtype}")
        if current.get("node") != node:
            conflict(f"conflict: {vmid} {name} is on {current.get('node')}, not {node}")
        if len(named) != 1 or int(named[0]["vmid"]) != vmid:
            conflict(f"conflict: name {name} is not unique to {gtype} {vmid}")
        results.append({"vmid": vmid, "name": name, "state": "owned"})
    return results


def main(argv):
    if len(argv) == 2 and argv[1] == "--self-test":
        planned = [
            {"vmid": 213, "name": "woodpecker-01", "type": "lxc", "node": "prox2"},
            {"vmid": 214, "name": "ci-01", "type": "qemu", "node": "prox3"},
        ]
        free = classify([], planned)
        assert [row["state"] for row in free] == ["free", "free"]
        owned = classify(
            [
                {"vmid": 213, "name": "woodpecker-01", "type": "lxc", "node": "prox2"},
                {"vmid": 214, "name": "ci-01", "type": "qemu", "node": "prox3"},
                {"vmid": 115, "name": "qa-01", "type": "lxc", "node": "prox2"},
            ],
            planned,
        )
        assert [row["state"] for row in owned] == ["owned", "owned"]
        conflicts = [
            [{"vmid": 213, "name": "other-guest", "type": "lxc", "node": "prox2"}],
            [{"vmid": 213, "name": "woodpecker-01", "type": "qemu", "node": "prox2"}],
            [{"vmid": 213, "name": "woodpecker-01", "type": "lxc", "node": "prox1"}],
            [{"vmid": 999, "name": "woodpecker-01", "type": "lxc", "node": "prox2"}],
            [
                {"vmid": 213, "name": "other-guest", "type": "lxc", "node": "prox2"},
                {"vmid": 999, "name": "woodpecker-01", "type": "lxc", "node": "prox2"},
            ],
            [{"vmid": 214, "name": "ci-01", "type": "lxc", "node": "prox3"}],
        ]
        for inventory in conflicts:
            try:
                classify(inventory, planned)
            except SystemExit as exc:
                if exc.code != 2:
                    raise
            else:
                raise SystemExit(f"expected conflict for {inventory}")
        print("guest-identity-self-test-ok")
        return 0

    guests = json.load(sys.stdin)
    planned = json.loads(argv[1])
    results = classify(guests, planned)
    json.dump(results, sys.stdout)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
