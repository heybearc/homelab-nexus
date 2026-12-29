#!/usr/bin/env python3
"""Add missing cloudigan.net A records on Technitium primary.

Reads host|ip lines, writes added fqdn|ip lines, and exits nonzero if any
API add fails. Does not contact the standby API or force a zone resync.
"""
from __future__ import annotations

import ipaddress
import json
import os
import sys
import urllib.parse
import urllib.request


def api_get(base: str, token: str, path: str) -> dict:
    url = f"{base}{path}{'&' if '?' in path else '?'}token={urllib.parse.quote(token)}"
    with urllib.request.urlopen(url, timeout=60) as resp:
        return json.load(resp)


def api_post(base: str, token: str, path: str, data: dict) -> dict:
    body = urllib.parse.urlencode({**data, "token": token}).encode()
    req = urllib.request.Request(f"{base}{path}", data=body, method="POST")
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def valid_ipv4(value: str) -> bool:
    try:
        return isinstance(ipaddress.ip_address(value), ipaddress.IPv4Address)
    except ValueError:
        return False


def existing_a_hosts(payload: dict) -> set[str]:
    hosts: set[str] = set()
    for rec in (payload.get("response") or {}).get("records") or []:
        if rec.get("type") != "A":
            continue
        name = rec.get("name", "").rstrip(".")
        if name == "cloudigan.net":
            hosts.add("@")
        elif name.endswith(".cloudigan.net"):
            hosts.add(name[: -len(".cloudigan.net")].lower())
    return hosts


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    if len(args) != 2:
        print("usage: apply-technitium-a-records.py <records-file> <added-file>", file=sys.stderr)
        return 2
    records_path, added_path = args
    token = os.environ.get("TECHNITIUM_API_TOKEN", "")
    if not token:
        print("missing TECHNITIUM_API_TOKEN", file=sys.stderr)
        return 2
    base = os.environ.get("TECHNITIUM_URL", "http://10.92.3.10:5380").rstrip("/")

    payload = api_get(base, token, "/api/zones/records/get?domain=cloudigan.net&listZone=true")
    if payload.get("status") != "ok":
        print(f"list_failed status={payload.get('status')}", file=sys.stderr)
        return 1
    present = existing_a_hosts(payload)

    added = 0
    failed = 0
    added_rows: list[str] = []
    with open(records_path, encoding="utf-8") as fh:
        lines = fh.readlines()

    for raw in lines:
        line = raw.strip()
        if "|" not in line:
            continue
        host, ip = line.split("|", 1)
        host = host.strip().lower()
        ip = ip.strip()
        if host in ("@", "cloudigan.net"):
            host = "@"
        if not valid_ipv4(ip):
            print(f"invalid_ip: {host} -> {ip}", file=sys.stderr)
            failed += 1
            continue
        if host in present:
            continue
        fqdn = "cloudigan.net" if host == "@" else f"{host}.cloudigan.net"
        try:
            resp = api_post(
                base,
                token,
                "/api/zones/records/add",
                {
                    "domain": fqdn,
                    "type": "A",
                    "ipAddress": ip,
                    "ttl": "300",
                    "overwrite": "true",
                    "ptr": "false",
                },
            )
        except Exception as exc:
            print(f"error: {fqdn} -> {ip} {type(exc).__name__}", file=sys.stderr)
            failed += 1
            continue
        status = resp.get("status")
        print(f"{status}: {fqdn} -> {ip} {resp.get('errorMessage', '')}".rstrip())
        if status == "ok":
            added += 1
            added_rows.append(f"{fqdn}|{ip}")
            present.add(host)
        else:
            failed += 1

    print(f"done added={added} failed={failed}")
    with open(added_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(added_rows) + ("\n" if added_rows else ""))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
