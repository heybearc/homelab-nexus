#!/usr/bin/env python3
"""Create the app database on the Postgres VIP and refuse a superuser role."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

name = os.environ["LAB_DB_NAME"]
user = os.environ.get("LAB_DB_USER", name)
password = Path(os.environ["LAB_DB_PASSWORD_FILE"]).read_text().strip()
if not password:
    raise SystemExit("database password file is empty")
safe = password.replace("'", "''")
ssh_config = os.environ.get(
    "LAB_SSH_CONFIG",
    str(Path(__file__).resolve().parents[2] / ".cloudy-work/ssh_config_master.conf"),
)
sql = f"""
DO $$
BEGIN
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = '{user}') THEN
    CREATE ROLE {user} WITH LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE PASSWORD '{safe}';
  ELSE
    ALTER ROLE {user} NOSUPERUSER NOCREATEDB NOCREATEROLE;
  END IF;
END
$$;
SELECT 'CREATE DATABASE {name} OWNER {user}'
  WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = '{name}')\\gexec
GRANT ALL PRIVILEGES ON DATABASE {name} TO {user};
"""
create = subprocess.run(
    [
        "ssh",
        "-F",
        ssh_config,
        "-o",
        "HostName=10.92.3.23",
        "postgresql",
        "sudo -u postgres psql -v ON_ERROR_STOP=1",
    ],
    input=sql,
    text=True,
    capture_output=True,
)
sys.stderr.write(create.stderr)
if create.returncode != 0:
    raise SystemExit(create.returncode)
check = subprocess.run(
    [
        "ssh",
        "-F",
        ssh_config,
        "-o",
        "HostName=10.92.3.23",
        "postgresql",
        "sudo -u postgres psql -tAc "
        + f"\"SELECT rolsuper::text || rolcreatedb::text || rolcreaterole::text FROM pg_roles WHERE rolname='{user}'\"",
    ],
    text=True,
    capture_output=True,
)
flags = check.stdout.strip()
if flags != "fff":
    raise SystemExit(f"role {user} is not a limited login (flags {flags or 'missing'})")
changed = "CREATE ROLE" in create.stdout or "CREATE DATABASE" in create.stdout
print("CHANGED" if changed else "UNCHANGED")
print(f"database {name} on 10.92.3.23")
