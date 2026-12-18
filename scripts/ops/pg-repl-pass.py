#!/usr/bin/env python3
"""Print the replicator password from local Postgres files. Run inside the guest."""
import pathlib
import re
import sys

candidates = [
    pathlib.Path("/var/lib/postgresql/17/main/postgresql.auto.conf"),
    pathlib.Path("/root/repl.pass"),
    pathlib.Path("/root/.pgpass"),
]
for path in candidates:
    if not path.exists():
        continue
    text = path.read_text()
    if path.name == ".pgpass":
        for line in text.splitlines():
            parts = line.split(":")
            if len(parts) >= 5 and parts[3] == "replicator":
                sys.stdout.write(parts[4])
                sys.exit(0)
        continue
    if path.name == "repl.pass":
        sys.stdout.write(text.strip())
        sys.exit(0)
    match = re.search(r"password=(.*?)(?:\s+channel_binding|\s+host=|\s*$)", text)
    if match:
        value = match.group(1).strip()
        if value.startswith("''") and value.endswith("''") and len(value) >= 4:
            value = value[2:-2].replace("''", "'")
        elif len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
            value = value[1:-1].replace("''", "'")
        sys.stdout.write(value)
        sys.exit(0)
sys.exit(1)
