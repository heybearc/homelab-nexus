#!/usr/bin/env python3
"""Write the repo-side Cloudigan Lab Management records for one app.

Identity (APP-MAP, blue-green MCP), metrics registry, Uptime Kuma sync list,
patch ring, and the enrolled table. Live systems are handled by
ansible/playbooks/enroll-production.yml.

  scripts/ops/enroll-production-checklist.py [--check]
"""

from __future__ import annotations

import datetime
import os
import sys
from pathlib import Path

ROOT = Path(os.environ.get("LAB_ROOT", Path(__file__).resolve().parents[2]))
CHECK = "--check" in sys.argv[1:]


def need(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise SystemExit(f"missing {name}")
    return value


APP = need("LAB_APP_ID")
NAME = need("LAB_APP_NAME")
DOMAIN = need("LAB_DOMAIN")
PUBLIC = os.environ.get("LAB_PUBLIC_URL", f"https://{DOMAIN}").strip()
BLUE = need("LAB_BLUE_CT")
BLUE_IP = need("LAB_BLUE_IP")
GREEN = need("LAB_GREEN_CT")
GREEN_IP = need("LAB_GREEN_IP")
PORT = need("LAB_PORT")
HEALTH = os.environ.get("LAB_HEALTH", "/").strip() or "/"
ACL = os.environ.get("LAB_ACL", "is_" + APP.replace("-", "_")).strip()
REPO = need("LAB_REPO")
PATH_ON_GUEST = need("LAB_PATH")
DB = os.environ.get("LAB_DB_NAME", "").strip()
PM_BLUE = os.environ.get("LAB_PM_BLUE", f"{APP}-blue").strip()
PM_GREEN = os.environ.get("LAB_PM_GREEN", f"{APP}-green").strip()
STATE = os.environ.get("LAB_STATE_FILE", f"{APP}-deployment-state.json").strip()
TODAY = datetime.date.today().isoformat()

ACTIONS: list[str] = []


def edit(path: Path, transform) -> None:
    text = path.read_text()
    updated, notes = transform(text)
    if updated == text:
        return
    ACTIONS.extend(notes)
    if not CHECK:
        path.write_text(updated)


def app_map(text: str) -> tuple[str, list[str]]:
    if f"**MCP app:** `{APP}`" in text:
        return text, []
    db_line = (
        f"- **Database:** `{DB}` on shared PostgreSQL `10.92.3.23` (`postgres.cloudigan.net`)\n"
        if DB
        else "- **Database:** none\n"
    )
    block = (
        f"### {NAME} (CT{BLUE} @ {BLUE_IP}, standby CT{GREEN} @ {GREEN_IP})\n"
        f"- **Type:** Web app\n"
        f"- **Product name:** {NAME}\n"
        f"- **MCP app:** `{APP}`\n"
        f"- **Canonical path:** {PATH_ON_GUEST}\n"
        f"- **Port:** {PORT}\n"
        f"- **Domain:** {PUBLIC}\n"
        f"- **LIVE:** CT{BLUE} `{BLUE_IP}` — PM2 `{PM_BLUE}`\n"
        f"- **STANDBY:** CT{GREEN} `{GREEN_IP}` — PM2 `{PM_GREEN}`\n"
        f"{db_line}"
        f"- **Root disk:** `truenas-zvol`\n"
        f"- **Repository:** {REPO}\n"
        f"- **Local:** `~/Projects/{APP}`\n"
        f"- **Status:** Enrolled on Cloudigan Lab Management {TODAY}.\n\n"
    )
    marker = "### study-bench"
    if marker in text:
        return text.replace(marker, block + marker, 1), ["APP-MAP"]
    return text.rstrip() + "\n\n" + block, ["APP-MAP"]


def enrolled_table(text: str) -> tuple[str, list[str]]:
    if f"(`{APP}`)" in text:
        return text, []
    row = (
        f"| {NAME} (`{APP}`) | CT{BLUE} `{BLUE_IP}` | CT{GREEN} `{GREEN_IP}` | {PUBLIC} | {TODAY} |\n"
    )
    needle = "|---|---|---|---|---|\n"
    if needle not in text:
        raise SystemExit("enrolled table header missing")
    return text.replace(needle, needle + row, 1), ["enrolled table"]


def registry(text: str) -> tuple[str, list[str]]:
    if f"\n  - id: {APP}\n" in text or text.startswith(f"  - id: {APP}\n"):
        return text, []
    block = (
        f"  - id: {APP}\n"
        f"    tier: production\n"
        f"    instances:\n"
        f"      - {{ instance: {APP}-blue, ctid: {BLUE}, ip: {BLUE_IP} }}\n"
        f"      - {{ instance: {APP}-green, ctid: {GREEN}, ip: {GREEN_IP} }}\n"
        f"    uptime:\n"
        f"      - {{ name: \"{NAME} (Public)\", url: \"{PUBLIC}\" }}\n\n"
    )
    marker = "  # ── Archived"
    if marker in text:
        return text.replace(marker, block + marker, 1), ["apps-registry"]
    return text.rstrip() + "\n" + block, ["apps-registry"]


def kuma(text: str) -> tuple[str, list[str]]:
    if PUBLIC in text:
        return text, []
    line = f'add_http "{NAME} (Public)" "{PUBLIC}"\n'
    marker = "# --- internal HTTP checks ---"
    if marker not in text:
        raise SystemExit("uptime kuma sync marker missing")
    return text.replace(marker, line + "\n" + marker, 1), ["uptime kuma list"]


def patch(text: str) -> tuple[str, list[str]]:
    notes = []
    pair = f'  "{APP}|{ACL}|{BLUE}|{GREEN}|{PORT}|{HEALTH}"\n'
    if f'"{APP}|' not in text:
        close = ")\n\n# name|ct ids\n"
        if close not in text:
            raise SystemExit("PAIRS block missing")
        text = text.replace(close, pair + close, 1)
        notes.append("patch PAIRS")
    promote = f"/usr/local/sbin/patch-cadence.sh promote {APP}"
    if promote not in text:
        old = None
        for line in text.splitlines():
            if "patch-cadence.sh promote " in line and line.rstrip().endswith('")'):
                old = line
        if old is None:
            raise SystemExit("promote allow-list missing")
        kept = old[:-2] + "|\\"
        added = '    "' + promote + '")'
        text = text.replace(old, kept + "\n" + added, 1)
        notes.append("promote allow-list")
    return text, notes


def mcp(text: str) -> tuple[str, list[str]]:
    notes = []
    if f"'{APP}': {{" not in text:
        db_env = APP.upper().replace("-", "_") + "_DB_NAME"
        block = (
            f"  '{APP}': {{\n"
            f"    name: '{NAME}',\n"
            f"    productionUrl: '{PUBLIC}',\n"
            f"    blueIp: '{BLUE_IP}',\n"
            f"    greenIp: '{GREEN_IP}',\n"
            f"    blueContainer: {BLUE},\n"
            f"    greenContainer: {GREEN},\n"
            f"    haproxyBackend: '{APP}',\n"
            f"    haproxyAcls: ['{ACL}'],\n"
            f"    sshBlue: 'root@{BLUE_IP}',\n"
            f"    sshGreen: 'root@{GREEN_IP}',\n"
            f"    path: '{PATH_ON_GUEST}',\n"
            f"    branch: 'main',\n"
            f"    repo: '{REPO}',\n"
            f"    pmBlue: '{PM_BLUE}',\n"
            f"    pmGreen: '{PM_GREEN}',\n"
            f"    healthEndpoint: '{HEALTH}',\n"
            f"    port: {PORT},\n"
            f"    deployType: 'nextjs',\n"
            f"    migration: {{\n"
            f"      dbNameEnv: '{db_env}',\n"
            f"      dbNameFallback: '{DB or APP.replace('-', '_')}',\n"
            f"      command: 'npx prisma migrate deploy',\n"
            f"    }},\n"
            f"  }},\n"
        )
        marker = "\n};\n\nconst HAPROXY_IP"
        if marker not in text:
            raise SystemExit("APPS object end missing")
        text = text.replace(marker, "\n" + block + marker, 1)
        notes.append("MCP APPS")
    state_line = f"    '{APP}': '{STATE}',\n"
    if state_line not in text:
        anchor = "    'rlh-university': 'rlh-university-deployment-state.json',\n"
        if anchor not in text:
            raise SystemExit("deployment state map missing")
        text = text.replace(anchor, anchor + state_line, 1)
        notes.append("MCP state file")
    acl_line = f"  if (app === '{APP}') return '{ACL}';\n"
    if acl_line not in text:
        anchor = "  if (app === 'ldc-tools') return 'is_ldc';\n"
        if anchor not in text:
            raise SystemExit("ACL helper missing")
        text = text.replace(anchor, acl_line + anchor, 1)
        notes.append("MCP ACL")
    enum_out = []
    for line in text.splitlines(keepends=True):
        if "enum:" in line and "rlh-university" in line and f"'{APP}'" not in line:
            line = line.replace("'rlh-university']", f"'rlh-university', '{APP}']")
            notes.append("MCP enum")
        enum_out.append(line)
    text = "".join(enum_out)
    return text, notes


def main() -> None:
    edit(ROOT / ".cloudy-work/_cloudy-ops/context/APP-MAP.md", app_map)
    edit(ROOT / "documentation/CLOUDIGAN-LAB-MANAGEMENT.md", enrolled_table)
    edit(ROOT / "monitoring/apps-registry.yaml", registry)
    edit(ROOT / "scripts/uptime-kuma/sync-uptime-kuma-monitors.sh", kuma)
    edit(ROOT / "scripts/ops/patch-cadence.sh", patch)
    edit(ROOT / ".cloudy-work/shared/mcp-servers/homelab-blue-green-mcp/server.js", mcp)
    print("CHANGED" if ACTIONS else "UNCHANGED")
    print(", ".join(ACTIONS) if ACTIONS else "records already present")


if __name__ == "__main__":
    main()
