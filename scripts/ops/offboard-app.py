#!/usr/bin/env python3
"""Inventory and remove one homelab app.

Dry-run is the default. --apply performs the deletes. See .cursor/commands/offboard.md.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REGISTRY = ROOT / "monitoring" / "apps-registry.yaml"
PATCH = ROOT / "scripts" / "ops" / "patch-cadence.sh"
PATCH_RINGS = ROOT / "documentation" / "PATCH-RINGS.md"
SSH_CONFIG = Path(
    os.environ.get(
        "HOMELAB_SSH_CONFIG",
        str(ROOT / ".cloudy-work" / "ssh_config_master.conf"),
    )
)
PG_VIP = "10.92.3.23"
NPM_CT = "121"
KUMA_CT = "153"
HAPROXY_CTS = ("136", "139")
PG_CTS = ("151", "131")
PROTECTED_HOSTS = {"@", "www", "cloudigan.net", "www.cloudigan.net"}
CONTROL_HOSTS = (
    "haproxy",
    "haproxy-standby",
    "npm",
    "n8n",
    "zammad",
    "uptime",
    "monitor",
)


def log(msg: str) -> None:
    print(f"[offboard] {msg}", flush=True)


def load_env_file(path: Path) -> None:
    if not path.is_file():
        return
    for raw in path.read_text().splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def load_env() -> None:
    load_env_file(ROOT / ".env")
    load_env_file(Path.home() / ".cursor" / "mcp-secrets.env")


def ssh(host: str, command: str, check: bool = True, timeout: int = 60) -> subprocess.CompletedProcess:
    cmd = [
        "ssh",
        "-F",
        str(SSH_CONFIG),
        "-o",
        "BatchMode=yes",
        "-o",
        "ConnectTimeout=8",
        host,
        command,
    ]
    return subprocess.run(
        cmd,
        check=check,
        text=True,
        capture_output=True,
        timeout=timeout,
    )


def ssh_out(host: str, command: str, timeout: int = 60) -> str:
    result = ssh(host, command, check=False, timeout=timeout)
    if result.returncode != 0:
        return ""
    return result.stdout


def find_guest(ctid: str) -> dict | None:
    for node in ("prox1", "prox2", "prox3"):
        out = ssh_out(node, f"pct config {ctid} 2>/dev/null || qm config {ctid} 2>/dev/null")
        if not out.strip():
            continue
        hostname = ""
        ip = ""
        for line in out.splitlines():
            if line.startswith("hostname:") or line.startswith("name:"):
                hostname = line.split(":", 1)[1].strip()
            if "ip=" in line:
                match = re.search(r"ip=([0-9.]+)", line)
                if match:
                    ip = match.group(1)
        return {"ctid": ctid, "node": node, "instance": hostname, "ip": ip, "present": True}
    return None


def parse_registry(app_id: str) -> dict:
    text = REGISTRY.read_text().splitlines()
    start = next((i for i, line in enumerate(text) if line.strip() == f"- id: {app_id}"), None)
    if start is None:
        return {"present": False, "instances": [], "uptime": []}
    block = []
    for line in text[start + 1 :]:
        if line.startswith("  - id: ") or line.startswith("decommission_checklist:"):
            break
        block.append(line)
    body = "\n".join(block)
    instances = []
    for match in re.finditer(
        r"instance:\s*([^,}\s]+)\s*,\s*ctid:\s*(\d+)\s*,\s*ip:\s*([0-9.]+)",
        body,
    ):
        instances.append(
            {"instance": match.group(1), "ctid": match.group(2), "ip": match.group(3)}
        )
    uptime = []
    for match in re.finditer(r'name:\s*"([^"]+)".*?url:\s*"([^"]+)"', body):
        uptime.append({"name": match.group(1), "url": match.group(2)})
    return {"present": True, "instances": instances, "uptime": uptime}


def host_from_url(url: str) -> str:
    parsed = urllib.parse.urlparse(url)
    return (parsed.hostname or "").lower()


def tokens_for(app_id: str, instances: list[dict]) -> set[str]:
    tokens = {app_id, app_id.replace("-", "_")}
    for inst in instances:
        name = inst.get("instance") or ""
        if name:
            tokens.add(name)
            tokens.add(name.replace("-", "_"))
    return {t for t in tokens if t}


def name_matches(hostname: str, app_id: str, instances: list[dict], fqdns: set[str]) -> bool:
    host = hostname.lower().rstrip(".")
    if not host or host in PROTECTED_HOSTS:
        return False
    if host in fqdns:
        return True
    label = host.split(".")[0]
    candidates = {app_id, f"{app_id}-blue", f"{app_id}-green"}
    for inst in instances:
        if inst.get("instance"):
            candidates.add(inst["instance"])
    if label in candidates or host in candidates:
        return True
    if label.startswith(app_id + "-") or label.startswith(app_id + "."):
        return True
    return False


def technitium_records() -> list[dict]:
    base = os.environ.get("TECHNITIUM_URL", "http://10.92.3.10:5380").rstrip("/")
    token = os.environ.get("TECHNITIUM_API_TOKEN") or ""
    cache = Path.home() / ".cache" / "technitium-token"
    if not token and cache.is_file():
        token = cache.read_text().strip()
    if not token:
        return []
    url = (
        f"{base}/api/zones/records/get?token={urllib.parse.quote(token)}"
        "&domain=cloudigan.net&listZone=true"
    )
    try:
        with urllib.request.urlopen(url, timeout=30) as resp:
            data = json.load(resp)
    except Exception as exc:
        log(f"Technitium list failed: {exc}")
        return []
    return (data.get("response") or {}).get("records") or []


def npm_hosts() -> list[dict]:
    raw = ssh_out(
        "npm",
        "python3 - <<'PY'\n"
        "import json, sqlite3\n"
        "db = sqlite3.connect('/data/database.sqlite')\n"
        "rows = []\n"
        "for hid, names, cert, fwd, port in db.execute("
        "'SELECT id, domain_names, certificate_id, forward_host, forward_port FROM proxy_host'):\n"
        "    try:\n"
        "        parsed = json.loads(names or '[]')\n"
        "    except Exception:\n"
        "        parsed = []\n"
        "    rows.append({'id': hid, 'names': parsed, 'cert': cert, 'forward_host': fwd, 'forward_port': port})\n"
        "print(json.dumps(rows))\n"
        "PY",
    )
    try:
        return json.loads(raw or "[]")
    except json.JSONDecodeError:
        return []


def haproxy_hits(app_id: str, tokens: set[str], ips: set[str]) -> dict:
    hits = {"acl_lines": [], "state_files": []}
    pattern = "|".join(re.escape(t) for t in sorted(tokens | ips) if t)
    if not pattern:
        return hits
    for host in ("haproxy", "haproxy-standby"):
        cfg = ssh_out(host, f"grep -n -E '{pattern}' /etc/haproxy/haproxy.cfg || true")
        for line in cfg.splitlines():
            if line.strip():
                hits["acl_lines"].append(f"{host}: {line}")
        state = ssh_out(
            host,
            f"ls /var/lib/haproxy/{app_id}-deployment-state.json 2>/dev/null || true",
        )
        if state.strip():
            hits["state_files"].append(f"{host}:{state.strip()}")
    return hits


def pbs_snapshots(ctids: list[str]) -> list[str]:
    out = ssh_out("prox1", "pvesm list pbs")
    found = []
    for line in out.splitlines():
        for ctid in ctids:
            if f"/ct/{ctid}/" in line or f"/vm/{ctid}/" in line:
                vol = line.split()[0]
                found.append(vol)
    return found


def backup_jobs(ctids: list[str]) -> list[dict]:
    raw = ssh_out("prox1", "cat /etc/pve/jobs.cfg")
    jobs = []
    current = None
    for line in raw.splitlines() + ["vzdump: END"]:
        if line.startswith("vzdump:"):
            if current:
                jobs.append(current)
            current = {"id": line.split()[1], "vmids": [], "lines": [line]}
        elif current is not None:
            current["lines"].append(line)
            if line.strip().startswith("vmid"):
                current["vmids"] = line.split(None, 1)[1].replace(",", " ").split()
    matched = []
    for job in jobs:
        if job["id"] == "END":
            continue
        if set(job["vmids"]) & set(ctids):
            matched.append(job)
    return matched


def kuma_hits(names: set[str], urls: set[str], ips: set[str]) -> list[dict]:
    spec = json.dumps({"names": sorted(names), "urls": sorted(urls), "ips": sorted(ips)})
    raw = ssh_out(
        "uptime",
        "python3 - <<'PY'\n"
        "import json, sqlite3\n"
        f"spec = json.loads({spec!r})\n"
        "db = sqlite3.connect('/opt/uptime-kuma-data/kuma.db')\n"
        "hits = []\n"
        "for row in db.execute('SELECT id, name, url, hostname FROM monitor'):\n"
        "    blob = ' '.join(str(x or '') for x in row).lower()\n"
        "    if row[1] in spec['names'] or (row[2] or '') in spec['urls'] or any(ip and ip in blob for ip in spec['ips']) or any(n and n.lower() in blob for n in spec['names']):\n"
        "        hits.append({'id': row[0], 'name': row[1], 'url': row[2], 'hostname': row[3]})\n"
        "print(json.dumps(hits))\n"
        "PY",
    )
    try:
        return json.loads(raw or "[]")
    except json.JSONDecodeError:
        return []


def netbox_hits(instances: list[dict]) -> list[str]:
    token = os.environ.get("NETBOX_TOKEN", "")
    base = os.environ.get("NETBOX_URL", "http://10.92.3.18").rstrip("/")
    if not token:
        return ["NETBOX_TOKEN missing"]
    hits = []
    for inst in instances:
        for path, params in (
            ("/api/virtualization/virtual-machines/", {"name": inst.get("instance") or ""}),
            ("/api/ipam/ip-addresses/", {"address": inst.get("ip") or ""}),
        ):
            if not any(params.values()):
                continue
            url = base + path + "?" + urllib.parse.urlencode(params)
            req = urllib.request.Request(
                url, headers={"Authorization": "Token " + token, "Accept": "application/json"}
            )
            try:
                with urllib.request.urlopen(req, timeout=20) as resp:
                    data = json.load(resp)
            except Exception as exc:
                hits.append(f"netbox query failed: {exc}")
                continue
            for row in data.get("results") or []:
                hits.append(f"{path} {row.get('id')} {row.get('name') or row.get('address')}")
    return hits


def pg_primary_ct() -> str | None:
    for ctid in PG_CTS:
        guest = find_guest(ctid)
        if not guest:
            continue
        out = ssh_out(
            guest["node"],
            f"pct exec {ctid} -- sudo -u postgres psql -tAc 'SELECT pg_is_in_recovery();'",
        )
        if out.strip() == "f":
            return ctid
    return None


def database_exists(dbname: str) -> bool:
    primary = pg_primary_ct()
    if not primary:
        return False
    guest = find_guest(primary)
    if not guest:
        return False
    out = ssh_out(
        guest["node"],
        "pct exec "
        + primary
        + " -- sudo -u postgres psql -tAc "
        + json.dumps(f"SELECT 1 FROM pg_database WHERE datname = '{dbname}'"),
    )
    return out.strip() == "1"


def wix_zone(zone: str) -> dict | None:
    key = os.environ.get("WIX_API_KEY")
    account = os.environ.get("WIX_ACCOUNT_ID")
    if not key or not account:
        return None
    req = urllib.request.Request(
        f"https://www.wixapis.com/domains/v1/dns-zones/{zone}",
        headers={
            "Authorization": key,
            "wix-account-id": account,
            "Accept": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.load(resp)
    except urllib.error.HTTPError as exc:
        log(f"Wix zone read failed for {zone}: HTTP {exc.code}")
        return None


def public_ns(zone: str) -> list[str]:
    try:
        out = subprocess.check_output(
            ["dig", "+short", "NS", zone, "@1.1.1.1"], text=True, timeout=15
        )
    except Exception:
        return []
    return [line.strip().rstrip(".") for line in out.splitlines() if line.strip()]


def cloudflare_records(zone: str, names: set[str]) -> list[dict]:
    if subprocess.call(["bash", "-lc", "command -v cf >/dev/null"], stdout=subprocess.DEVNULL) != 0:
        return []
    result = subprocess.run(
        ["cf", "dns", "records", "list", "--zone", zone],
        text=True,
        capture_output=True,
    )
    if result.returncode != 0:
        return []
    hits = []
    for line in result.stdout.splitlines():
        lower = line.lower()
        for name in names:
            if name in lower:
                hits.append({"zone": zone, "line": line.strip(), "name": name})
    return hits


def file_hits(paths: list[Path], needles: set[str]) -> list[str]:
    hits = []
    for path in paths:
        if not path.is_file():
            continue
        text = path.read_text(errors="replace")
        for needle in needles:
            if needle and needle in text:
                hits.append(f"{path}: {needle}")
                break
    return hits


def map_paths() -> list[Path]:
    paths = [
        ROOT / ".cloudy-work" / "_cloudy-ops" / "context" / "APP-MAP.md",
        ROOT / ".cloudy-work" / "ssh_config_master.conf",
        ROOT / ".cloudy-work" / "scripts" / "cursor-hooks" / "blue-green-apps.json",
        ROOT / ".cloudy-work" / "shared" / "mcp-servers" / "homelab-blue-green-mcp" / "server.js",
        ROOT / ".cloudy-work" / "_cloudy-ops" / "scripts" / "qa-01-shared" / "detect-standby.sh",
        Path("/Users/cory/Projects/Cloudy-Work/_cloudy-ops/context/APP-MAP.md"),
        Path("/Users/cory/Projects/Cloudy-Work/ssh_config_master.conf"),
        Path("/Users/cory/Projects/Cloudy-Work/scripts/cursor-hooks/blue-green-apps.json"),
        Path("/Users/cory/Projects/Cloudy-Work/shared/mcp-servers/homelab-blue-green-mcp/server.js"),
    ]
    return paths


def recover_instances(app_id: str, instances: list[dict]) -> list[dict]:
    recovered = [dict(inst) for inst in instances]
    known_ctids = {i.get("ctid") for i in recovered if i.get("ctid")}

    def add(ctid: str = "", instance: str = "", ip: str = "") -> None:
        for inst in recovered:
            if (ctid and inst.get("ctid") == ctid) or (ip and inst.get("ip") == ip) or (
                instance and inst.get("instance") == instance
            ):
                inst["ctid"] = inst.get("ctid") or ctid
                inst["instance"] = inst.get("instance") or instance
                inst["ip"] = inst.get("ip") or ip
                return
        recovered.append({"ctid": ctid, "instance": instance, "ip": ip, "present": False})

    for path in map_paths():
        if not path.is_file() or path.name != "APP-MAP.md":
            continue
        section = []
        keep = False
        for line in path.read_text(errors="replace").splitlines() + ["### END"]:
            if line.startswith("### "):
                if keep:
                    blob = "\n".join(section)
                    for match in re.finditer(r"CT(\d+)\s+`?(10\.92\.\d+\.\d+)`?", blob):
                        add(ctid=match.group(1), ip=match.group(2))
                    for match in re.finditer(
                        rf"({re.escape(app_id)}-(?:blue|green))",
                        blob,
                    ):
                        color = match.group(1).rsplit("-", 1)[-1]
                        merged = False
                        for inst in recovered:
                            if (inst.get("instance") or "").endswith(color) or (
                                not inst.get("instance") and inst.get("ip")
                            ):
                                if not inst.get("instance"):
                                    inst["instance"] = match.group(1)
                                    merged = True
                                    break
                        if not merged:
                            add(instance=match.group(1))
                section = [line]
                keep = app_id in line or any(f"CT{ctid}" in line for ctid in known_ctids)
            else:
                section.append(line)
                if app_id in line:
                    keep = True

    for path in (ROOT / "ansible" / "group_vars").glob("*deploy*.yml"):
        text = path.read_text(errors="replace")
        if f"bg_app_id: {app_id}" not in text and f"bg_app_short: {app_id}" not in text:
            continue
        current_name = ""
        current_ctid = ""
        for line in text.splitlines():
            name = re.search(r"^\s+name:\s+(\S+)", line)
            ctid = re.search(r"^\s+ctid:\s+(\d+)", line)
            ip = re.search(r"^\s+ip:\s+([0-9.]+)", line)
            if name:
                current_name = name.group(1)
            if ctid:
                current_ctid = ctid.group(1)
            if ip:
                add(ctid=current_ctid, instance=current_name, ip=ip.group(1))
    return [inst for inst in recovered if inst.get("ctid") or inst.get("ip")]


def inventory(args: argparse.Namespace) -> dict:
    registry = parse_registry(args.app_id)
    instances = list(registry["instances"])
    for ctid in args.ctid:
        if not any(i["ctid"] == str(ctid) for i in instances):
            live = find_guest(str(ctid))
            instances.append(
                live
                or {"ctid": str(ctid), "instance": "", "ip": "", "present": False}
            )
    instances = recover_instances(args.app_id, instances)
    for ip in args.ip:
        if not any(i.get("ip") == ip for i in instances):
            instances.append({"ctid": "", "instance": "", "ip": ip, "present": False})
    live_instances = []
    for inst in instances:
        live = find_guest(inst["ctid"])
        merged = dict(inst)
        if live:
            merged.update({k: v for k, v in live.items() if v})
            merged["present"] = True
        else:
            merged["present"] = False
            merged.setdefault("node", "")
        live_instances.append(merged)

    fqdns = {n.lower().rstrip(".") for n in args.fqdn}
    for row in registry["uptime"]:
        host = host_from_url(row["url"])
        if host:
            fqdns.add(host)

    tokens = tokens_for(args.app_id, live_instances)
    ips = {i["ip"] for i in live_instances if i.get("ip")}

    discovered = set(fqdns)
    npm = []
    for host in npm_hosts():
        names = [n.lower() for n in host.get("names") or []]
        fwd = str(host.get("forward_host") or "")
        if any(name_matches(n, args.app_id, live_instances, fqdns) for n in names) or fwd in ips:
            npm.append(host)
            discovered.update(names)

    tech = []
    for rec in technitium_records():
        name = (rec.get("name") or "").rstrip(".").lower()
        rtype = rec.get("type")
        rdata = rec.get("rData") or {}
        ip = rdata.get("ipAddress") or ""
        if (
            name in discovered
            or name_matches(name, args.app_id, live_instances, discovered)
            or (ip and ip in ips)
        ):
            tech.append({"name": name, "type": rtype, "rdata": rdata})
            discovered.add(name)

    for name in list(discovered):
        if name_matches(name, args.app_id, live_instances, fqdns):
            discovered.add(name)

    public = []
    zones = sorted({n.split(".", 1)[-1] if n.count(".") >= 1 else n for n in discovered if "." in n})
    # Prefer the registrable zone cloudigan.net / app domains from FQDNs.
    zone_guesses = set()
    for name in discovered:
        parts = name.split(".")
        if len(parts) >= 2:
            zone_guesses.add(".".join(parts[-2:]))
    for zone in sorted(zone_guesses):
        ns = public_ns(zone)
        if any(n.endswith("wixdns.net") for n in ns):
            data = wix_zone(zone) or {}
            for rec in ((data.get("dnsZone") or {}).get("records") or []):
                host = (rec.get("hostName") or "").lower()
                if host in PROTECTED_HOSTS or host == zone:
                    continue
                if host in discovered or name_matches(host, args.app_id, live_instances, fqdns):
                    public.append({"provider": "wix", "zone": zone, "record": rec})
                    discovered.add(host)
        elif any("cloudflare.com" in n for n in ns):
            public.extend(
                {"provider": "cloudflare", **row}
                for row in cloudflare_records(zone, discovered)
            )

    uptime_names = {row["name"] for row in registry["uptime"]}
    uptime_urls = {row["url"] for row in registry["uptime"]}
    kuma = kuma_hits(uptime_names | discovered | tokens, uptime_urls, ips)
    hap = haproxy_hits(args.app_id, tokens, ips)
    ctids = [i["ctid"] for i in live_instances if i.get("ctid")]
    jobs = backup_jobs(ctids) if ctids else []
    snaps = pbs_snapshots(ctids) if ctids else []
    maps = file_hits(
        map_paths() + [PATCH, PATCH_RINGS, REGISTRY],
        tokens | ips | {f"CT{ctid}" for ctid in ctids} | discovered | {args.app_id},
    )
    db = None
    if args.database:
        db = {"name": args.database, "user": args.db_user or args.database, "present": database_exists(args.database)}

    return {
        "app_id": args.app_id,
        "registry_present": registry["present"],
        "instances": live_instances,
        "fqdns": sorted(discovered),
        "technitium": tech,
        "npm": npm,
        "haproxy": hap,
        "kuma": kuma,
        "netbox": netbox_hits(live_instances),
        "backup_jobs": [{"id": j["id"], "vmids": j["vmids"]} for j in jobs],
        "pbs": snaps,
        "maps": maps,
        "database": db,
        "keep_backup": args.keep_backup,
    }


def print_inventory(inv: dict) -> None:
    log(f"app={inv['app_id']} registry={'yes' if inv['registry_present'] else 'no'} keep_backup={inv['keep_backup']}")
    log("instances:")
    for inst in inv["instances"]:
        log(
            f"  CT{inst.get('ctid') or '-'} {inst.get('instance') or '-'} {inst.get('ip') or '-'} "
            f"node={inst.get('node') or '-'} present={inst.get('present')}"
        )
    log("names: " + (", ".join(inv["fqdns"]) or "none"))
    log(f"technitium records: {len(inv['technitium'])}")
    for rec in inv["technitium"]:
        log(f"  {rec['name']} {rec['type']}")
    log(f"npm hosts: {len(inv['npm'])}")
    for host in inv["npm"]:
        log(f"  id={host['id']} {host['names']} -> {host['forward_host']}:{host['forward_port']}")
    log(f"haproxy lines: {len(inv['haproxy']['acl_lines'])} state={inv['haproxy']['state_files']}")
    for line in inv["haproxy"]["acl_lines"]:
        log(f"  {line}")
    log(f"kuma monitors: {len(inv['kuma'])}")
    for row in inv["kuma"]:
        log(f"  {row}")
    log(f"netbox: {inv['netbox'] or 'none'}")
    log(f"backup jobs: {inv['backup_jobs'] or 'none'}")
    log(f"pbs snapshots: {len(inv['pbs'])}")
    for vol in inv["pbs"]:
        log(f"  {vol}")
    log(f"maps: {len(inv['maps'])}")
    for hit in inv["maps"]:
        log(f"  {hit}")
    if inv["database"]:
        log(f"database: {inv['database']}")
    else:
        log("database: none requested")


def delete_technitium(records: list[dict]) -> None:
    base = os.environ.get("TECHNITIUM_URL", "http://10.92.3.10:5380").rstrip("/")
    token = os.environ.get("TECHNITIUM_API_TOKEN") or ""
    cache = Path.home() / ".cache" / "technitium-token"
    if not token and cache.is_file():
        token = cache.read_text().strip()
    for rec in records:
        fields = {"token": token, "domain": rec["name"], "type": rec["type"]}
        rdata = rec.get("rdata") or {}
        if rec["type"] == "A":
            fields["ipAddress"] = rdata.get("ipAddress", "")
        elif rec["type"] == "CNAME":
            fields["cname"] = rdata.get("cname", "")
        data = urllib.parse.urlencode(fields).encode()
        req = urllib.request.Request(base + "/api/zones/records/delete", data=data)
        with urllib.request.urlopen(req, timeout=20) as resp:
            result = json.load(resp)
        log(f"technitium delete {rec['name']} {rec['type']} {result.get('status')}")


def delete_npm(hosts: list[dict]) -> None:
    ids = [h["id"] for h in hosts]
    if not ids:
        return
    payload = json.dumps(ids)
    ssh(
        "npm",
        "python3 - <<'PY'\n"
        "import json, sqlite3, os, glob\n"
        f"ids = json.loads({payload!r})\n"
        "db = sqlite3.connect('/data/database.sqlite')\n"
        "for hid in ids:\n"
        "    row = db.execute('SELECT certificate_id FROM proxy_host WHERE id=?', (hid,)).fetchone()\n"
        "    db.execute('DELETE FROM proxy_host WHERE id=?', (hid,))\n"
        "    for path in glob.glob(f'/data/nginx/proxy_host/{hid}.conf*'):\n"
        "        os.remove(path)\n"
        "        print('removed', path)\n"
        "    cert = row[0] if row else None\n"
        "    if cert:\n"
        "        others = db.execute('SELECT COUNT(*) FROM proxy_host WHERE certificate_id=?', (cert,)).fetchone()[0]\n"
        "        if others == 0:\n"
        "            db.execute('DELETE FROM certificate WHERE id=?', (cert,))\n"
        "            print('removed cert', cert)\n"
        "db.commit()\n"
        "PY",
    )
    ssh("npm", "/usr/local/openresty/nginx/sbin/nginx -s reload || nginx -s reload")


def delete_haproxy(app_id: str, tokens: set[str], ips: set[str]) -> None:
    spec = json.dumps({"app_id": app_id, "tokens": sorted(tokens), "ips": sorted(ips)})
    remote = (
        "import json, pathlib\n"
        f"spec = json.loads({spec!r})\n"
        "tokens = [t for t in spec['tokens'] + spec['ips'] if t]\n"
        "cfg_path = pathlib.Path('/etc/haproxy/haproxy.cfg')\n"
        "lines = cfg_path.read_text().splitlines(keepends=True)\n"
        "out = []\n"
        "skip_backend = False\n"
        "for line in lines:\n"
        "    stripped = line.strip()\n"
        "    if stripped.startswith('backend '):\n"
        "        name = stripped.split()[1]\n"
        "        skip_backend = any(tok in name for tok in tokens)\n"
        "        if skip_backend:\n"
        "            continue\n"
        "    if skip_backend:\n"
        "        if stripped.startswith(('backend ', 'frontend ', 'listen ')):\n"
        "            skip_backend = False\n"
        "        else:\n"
        "            continue\n"
        "    if any(tok in line for tok in tokens) and not stripped.startswith('default_backend'):\n"
        "        continue\n"
        "    out.append(line)\n"
        "cfg_path.write_text(''.join(out))\n"
        "state = pathlib.Path('/var/lib/haproxy/%s-deployment-state.json' % spec['app_id'])\n"
        "if state.exists():\n"
        "    state.unlink()\n"
        "    print('removed', state)\n"
        "print('rewrote', cfg_path)\n"
    )
    for host in ("haproxy", "haproxy-standby"):
        ssh(host, "python3 - <<'PY'\n" + remote + "PY")
        check = ssh(host, "haproxy -c -f /etc/haproxy/haproxy.cfg", check=False)
        if check.returncode != 0:
            raise SystemExit(f"HAProxy config invalid on {host}: {check.stderr or check.stdout}")
        ssh(host, "systemctl reload haproxy")
        log(f"haproxy cleaned on {host}")


def delete_kuma(rows: list[dict]) -> None:
    ids = [row["id"] for row in rows]
    if not ids:
        return
    payload = json.dumps(ids)
    ssh("uptime", "systemctl stop uptime-kuma")
    ssh(
        "uptime",
        "python3 - <<'PY'\n"
        "import json, sqlite3\n"
        f"ids = json.loads({payload!r})\n"
        "db = sqlite3.connect('/opt/uptime-kuma-data/kuma.db')\n"
        "q = ','.join('?' * len(ids))\n"
        "db.execute('PRAGMA foreign_keys = OFF')\n"
        "for table in ('heartbeat','stat_minutely','stat_hourly','stat_daily','monitor_tls_info','monitor_tag','monitor_notification'):\n"
        "    try:\n"
        "        db.execute(f'DELETE FROM {table} WHERE monitor_id IN ({q})', ids)\n"
        "    except sqlite3.OperationalError:\n"
        "        pass\n"
        "db.execute(f'DELETE FROM monitor WHERE id IN ({q})', ids)\n"
        "db.commit()\n"
        "print('deleted', ids)\n"
        "PY",
    )
    ssh("uptime", "systemctl start uptime-kuma")


def delete_netbox(instances: list[dict]) -> None:
    token = os.environ.get("NETBOX_TOKEN", "")
    base = os.environ.get("NETBOX_URL", "http://10.92.3.18").rstrip("/")
    if not token:
        log("NETBOX_TOKEN missing; skip NetBox")
        return

    def req(method: str, path: str, params=None):
        url = base + path
        if params:
            url += "?" + urllib.parse.urlencode(params)
        request = urllib.request.Request(
            url,
            method=method,
            headers={"Authorization": "Token " + token, "Accept": "application/json"},
        )
        try:
            with urllib.request.urlopen(request, timeout=20) as resp:
                if resp.status == 204:
                    return {}
                return json.load(resp)
        except urllib.error.HTTPError as exc:
            log(f"netbox {method} {path} {exc.code}")
            return {}

    for inst in instances:
        if inst.get("ip"):
            for row in req("GET", "/api/ipam/ip-addresses/", {"address": inst["ip"]}).get("results") or []:
                req("DELETE", f"/api/ipam/ip-addresses/{row['id']}/")
                log(f"deleted netbox ip {row.get('address')}")
        if inst.get("instance"):
            for vm in req("GET", "/api/virtualization/virtual-machines/", {"name": inst["instance"]}).get("results") or []:
                vid = vm["id"]
                for iface in req("GET", "/api/virtualization/interfaces/", {"virtual_machine_id": vid}).get("results") or []:
                    req("DELETE", f"/api/virtualization/interfaces/{iface['id']}/")
                req("DELETE", f"/api/virtualization/virtual-machines/{vid}/")
                log(f"deleted netbox vm {vm.get('name')}")


def delete_public(inv: dict) -> None:
    by_zone: dict[str, list] = {}
    cf_names: dict[str, set[str]] = {}
    for item in inv.get("_public_raw", []):
        if item["provider"] == "wix":
            by_zone.setdefault(item["zone"], []).append(item["record"])
        elif item["provider"] == "cloudflare":
            cf_names.setdefault(item["zone"], set()).add(item["name"])
    key = os.environ.get("WIX_API_KEY")
    account = os.environ.get("WIX_ACCOUNT_ID")
    for zone, records in by_zone.items():
        if not key or not account:
            raise SystemExit("Wix credentials missing; cannot delete public DNS")
        body = json.dumps({"deletions": records}).encode()
        req = urllib.request.Request(
            f"https://www.wixapis.com/domains/v1/dns-zones/{zone}",
            data=body,
            method="PATCH",
            headers={
                "Authorization": key,
                "wix-account-id": account,
                "Content-Type": "application/json",
            },
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            json.load(resp)
        log(f"wix deleted {len(records)} records in {zone}")
    for zone, names in cf_names.items():
        for name in names:
            label = name[: -(len(zone) + 1)] if name.endswith("." + zone) else name
            subprocess.run(
                ["cf", "dns", "records", "delete", "--zone", zone, "--name", label, "--force"],
                check=False,
            )
            log(f"cloudflare delete requested {name}")


def delete_backups(inv: dict, keep_backup: bool) -> None:
    ctids = [i["ctid"] for i in inv["instances"] if i.get("ctid")]
    jobs = backup_jobs(ctids)
    for job in jobs:
        remaining = [v for v in job["vmids"] if v not in ctids]
        if remaining:
            log(f"backup job {job['id']} still has {remaining}; leave the job")
            continue
        ssh("prox1", f"pvesh delete /cluster/backup/{job['id']}")
        log(f"removed backup job {job['id']}")
    snaps = pbs_snapshots(ctids)
    keep = set()
    if keep_backup:
        newest = {}
        for vol in snaps:
            ctid = vol.split("/")[2]
            newest[ctid] = max(newest.get(ctid, ""), vol)
        keep = set(newest.values())
        for vol in keep:
            log(f"keeping PBS snapshot {vol}")
    for vol in snaps:
        if vol in keep:
            continue
        ssh("prox1", f"pvesm free {vol}")
        log(f"deleted PBS snapshot {vol}")
    for ctid in ctids:
        ssh("prox1", f"rm -rf /mnt/pve/truenas-backups/dump/vzdump-lxc-{ctid}-* /mnt/pve/truenas-backups/dump/vzdump-qemu-{ctid}-*", check=False)


def destroy_guests(instances: list[dict]) -> None:
    for inst in instances:
        if not inst.get("ctid"):
            continue
        if not inst.get("present"):
            log(f"CT{inst['ctid']} already absent")
            continue
        node = inst["node"]
        ctid = inst["ctid"]
        ssh(node, f"pct shutdown {ctid} --timeout 40 || qm shutdown {ctid} --timeout 40 || true", check=False)
        ssh(node, f"pct set {ctid} --onboot 0 || true", check=False)
        snaps = ssh_out(node, f"pct listsnapshot {ctid} || qm listsnapshot {ctid} || true")
        for line in snaps.splitlines():
            if "->" not in line or "current" in line:
                continue
            name = line.split("->", 1)[1].split()
            if name:
                ssh(node, f"pct delsnapshot {ctid} {name[0]} || qm delsnapshot {ctid} {name[0]}", check=False)
        ssh(node, f"pct destroy {ctid} --purge || qm destroy {ctid} --purge")
        log(f"destroyed CT{ctid} on {node}")


def drop_database(dbname: str, dbuser: str) -> None:
    primary = pg_primary_ct()
    if not primary:
        raise SystemExit("could not find writable Postgres primary")
    guest = find_guest(primary)
    sql = (
        f"SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = '{dbname}' AND pid <> pg_backend_pid();"
        f'DROP DATABASE IF EXISTS "{dbname}";'
        f'DROP ROLE IF EXISTS "{dbuser}";'
    )
    ssh(
        guest["node"],
        f"pct exec {primary} -- sudo -u postgres psql -d postgres -c {json.dumps(sql)}",
    )
    log(f"dropped database {dbname} and role {dbuser} on CT{primary}")


def strip_registry(app_id: str) -> None:
    if not REGISTRY.is_file():
        return
    lines = REGISTRY.read_text().splitlines(keepends=True)
    out = []
    i = 0
    removed = False
    while i < len(lines):
        if lines[i].startswith("  - id: ") and lines[i].strip() == f"- id: {app_id}":
            removed = True
            i += 1
            while i < len(lines) and not lines[i].startswith("  - id: ") and not lines[i].startswith("decommission_checklist:"):
                i += 1
            continue
        out.append(lines[i])
        i += 1
    if removed:
        REGISTRY.write_text("".join(out))
        log(f"registry removed {app_id}")
        subprocess.run(["bash", str(ROOT / "scripts/monitoring/sync-monitoring-stack.sh")], check=False)


def strip_maps(app_id: str, instances: list[dict], fqdns: list[str]) -> None:
    tokens = tokens_for(app_id, instances)
    ctids = {i["ctid"] for i in instances}
    ips = {i.get("ip") for i in instances if i.get("ip")}
    needles = tokens | ctids | ips | set(fqdns) | {app_id}

    for path in map_paths():
        if not path.is_file():
            continue
        text = path.read_text()
        orig = text
        if path.name == "APP-MAP.md":
            lines = text.splitlines(keepends=True)
            out = []
            skip = False
            for line in lines:
                if line.startswith("### ") and any(n.lower() in line.lower() for n in needles if n):
                    skip = True
                    continue
                if skip and line.startswith("### "):
                    skip = False
                if not skip:
                    out.append(line)
            text = "".join(out)
        elif path.name == "ssh_config_master.conf":
            blocks = re.split(r"(?=^Host )", text, flags=re.M)
            kept = []
            for block in blocks:
                host_line = block.splitlines()[0] if block.startswith("Host ") else ""
                drop = False
                if host_line:
                    if any(re.search(rf"\b{re.escape(tok)}\b", host_line) for tok in tokens):
                        drop = True
                    if any(ip and f"HostName {ip}" in block for ip in ips):
                        drop = True
                if not drop:
                    kept.append(block)
            text = "".join(kept)
        elif path.name == "blue-green-apps.json":
            data = json.loads(text)
            data.pop(app_id, None)
            text = json.dumps(data, indent=2) + "\n"
        elif path.name == "server.js":
            text = re.sub(rf"^\s*'{re.escape(app_id)}': '{re.escape(app_id)}-deployment-state.json',\n", "", text, flags=re.M)
            text = re.sub(
                rf"  '{re.escape(app_id)}': \{{.*?\n  \}},\n",
                "",
                text,
                count=1,
                flags=re.S,
            )
            text = text.replace(f"  if (app === '{app_id}') return 'is_{app_id.replace('-', '_')}';\n", "")
            text = text.replace(f", '{app_id}'", "")
            text = text.replace(f"'{app_id}', ", "")
        elif path.name == "detect-standby.sh":
            text = re.sub(
                rf"  {re.escape(app_id)}\)\n(?:    .*\n)+?    ;;\n",
                "",
                text,
            )
        if text != orig:
            path.write_text(text)
            log(f"updated {path}")

    if PATCH.is_file():
        lines = []
        for line in PATCH.read_text().splitlines(keepends=True):
            if app_id in line and ("PAIRS" in line or "promote " in line or line.strip().startswith('"')):
                if any(ctid in line for ctid in ctids) or app_id in line:
                    if "promote " in line or "|" in line:
                        log(f"patch-cadence drop: {line.strip()}")
                        continue
            for ctid in ctids:
                line = re.sub(rf"(?:(?<=[| ])|^){ctid}(?=[| \"\n]|$)", "", line)
            lines.append(line)
        PATCH.write_text("".join(lines))
        log("patch-cadence repo copy updated")


def verify(inv: dict) -> list[str]:
    problems = []
    for inst in inv["instances"]:
        if inst.get("ctid") and find_guest(inst["ctid"]):
            problems.append(f"CT{inst['ctid']} still present")
    verify_args = argparse.Namespace(
        app_id=inv["app_id"],
        fqdn=inv["fqdns"],
        database=(inv["database"] or {}).get("name"),
        db_user=(inv["database"] or {}).get("user"),
        ctid=[i["ctid"] for i in inv["instances"] if i.get("ctid")],
        keep_backup=inv["keep_backup"],
        apply=False,
    )
    leftover = inventory(verify_args)
    attach_public(leftover, verify_args)
    if leftover["technitium"]:
        problems.append(f"technitium still has {len(leftover['technitium'])} records")
    if leftover["npm"]:
        problems.append(f"npm still has {len(leftover['npm'])} hosts")
    if leftover["haproxy"]["acl_lines"] or leftover["haproxy"]["state_files"]:
        problems.append("haproxy still has app lines or state file")
    if leftover["kuma"]:
        problems.append("kuma still has monitors")
    if leftover["pbs"] and not inv["keep_backup"]:
        problems.append(f"pbs still has {len(leftover['pbs'])} snapshots")
    if leftover["database"] and leftover["database"].get("present"):
        problems.append("database still present")
    if leftover.get("public"):
        problems.append("public DNS still has app records")
    return problems, leftover


def attach_public(inv: dict, args: argparse.Namespace) -> None:
    # Recompute public hits for apply/verify using discovered names.
    public = []
    discovered = set(inv["fqdns"])
    zone_guesses = set()
    for name in discovered:
        parts = name.split(".")
        if len(parts) >= 2:
            zone_guesses.add(".".join(parts[-2:]))
    instances = inv["instances"]
    for zone in sorted(zone_guesses):
        ns = public_ns(zone)
        if any(n.endswith("wixdns.net") for n in ns):
            data = wix_zone(zone) or {}
            for rec in ((data.get("dnsZone") or {}).get("records") or []):
                host = (rec.get("hostName") or "").lower()
                if host in PROTECTED_HOSTS or host == zone:
                    continue
                if host in discovered or name_matches(host, args.app_id, instances, discovered):
                    public.append({"provider": "wix", "zone": zone, "record": rec})
        elif any("cloudflare.com" in n for n in ns):
            for row in cloudflare_records(zone, discovered):
                public.append({"provider": "cloudflare", **row})
    inv["_public_raw"] = public
    inv["public"] = [
        f"{p['provider']} {p.get('zone')} {((p.get('record') or {}).get('hostName') or p.get('name') or p.get('line'))}"
        for p in public
    ]


def apply(inv: dict, args: argparse.Namespace) -> None:
    tokens = tokens_for(args.app_id, inv["instances"])
    ips = {i["ip"] for i in inv["instances"] if i.get("ip")}
    delete_technitium(inv["technitium"])
    delete_npm(inv["npm"])
    delete_haproxy(args.app_id, tokens, ips)
    delete_kuma(inv["kuma"])
    delete_netbox(inv["instances"])
    attach_public(inv, args)
    delete_public(inv)
    delete_backups(inv, args.keep_backup)
    destroy_guests(inv["instances"])
    if args.database:
        drop_database(args.database, args.db_user or args.database)
    strip_registry(args.app_id)
    strip_maps(args.app_id, inv["instances"], inv["fqdns"])
    archive_local_clone(args.app_id)


def archive_local_clone(app_id: str) -> None:
    src = Path.home() / "Projects" / app_id
    dest_dir = Path.home() / "Projects" / "archive"
    dest = dest_dir / app_id
    dest_dir.mkdir(parents=True, exist_ok=True)
    if src.is_dir():
        src.rename(dest)
        log(f"moved local clone to {dest}")
    elif dest.is_dir():
        log(f"local clone already in {dest}")
    else:
        log(f"no local clone at {src}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Offboard one homelab app")
    parser.add_argument("app_id")
    parser.add_argument("--fqdn", action="append", default=[])
    parser.add_argument("--database")
    parser.add_argument("--db-user")
    parser.add_argument("--ctid", action="append", default=[])
    parser.add_argument("--ip", action="append", default=[])
    parser.add_argument("--keep-backup", action="store_true")
    parser.add_argument("--apply", action="store_true")
    return parser.parse_args()


def main() -> int:
    load_env()
    args = parse_args()
    inv = inventory(args)
    attach_public(inv, args)
    print_inventory(inv)
    log("public DNS:")
    for row in inv.get("public") or ["none"]:
        log(f"  {row}")
    if not args.apply:
        log("Dry run. Re-run with --apply to change the homelab.")
        return 0
    if not inv["instances"] and not inv["fqdns"] and not inv["npm"] and not inv["technitium"]:
        raise SystemExit("nothing found to offboard")
    apply(inv, args)
    problems, leftover = verify(inv)
    print_inventory(leftover)
    if problems:
        for problem in problems:
            log(f"VERIFY FAIL {problem}")
        return 1
    log(f"done {args.app_id}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
