#!/usr/bin/env python3
"""Bounded read-only Technitium primary/standby replication check.

Queries authoritative SOA and optional A records on both servers.
Retries lag until the timeout, then fails clearly on drift, invalid answers,
or timeout. When an intended IP is supplied, both servers must return that IP.
Does not use API tokens, write DNS, or force a zone resync.
"""
from __future__ import annotations

import argparse
import ipaddress
import os
import subprocess
import sys
import time
from typing import Iterable


def env_default(name: str, fallback: str) -> str:
    value = os.environ.get(name, "").strip()
    return value or fallback


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--primary", default=env_default("TECHNITIUM_PRIMARY_IP", "10.92.3.10"))
    parser.add_argument("--standby", default=env_default("TECHNITIUM_STANDBY_IP", "10.92.3.203"))
    parser.add_argument("--zone", default=env_default("DNS_ZONE", "cloudigan.net"))
    parser.add_argument("--name", action="append", default=[], help="Affected record name or name|ip")
    parser.add_argument("--names-file", help="File of affected records, name or name|ip per line")
    parser.add_argument("--timeout", type=float, default=float(env_default("DNS_REPLICATION_TIMEOUT", "30")))
    parser.add_argument("--interval", type=float, default=float(env_default("DNS_REPLICATION_INTERVAL", "2")))
    parser.add_argument("--query-timeout", type=int, default=int(env_default("DNS_QUERY_TIMEOUT", "2")))
    parser.add_argument("--dig", default=env_default("DIG_BIN", "dig"))
    return parser.parse_args(argv)


def parse_ipv4(value: str) -> str | None:
    try:
        addr = ipaddress.ip_address(value.strip())
    except ValueError:
        return None
    if isinstance(addr, ipaddress.IPv4Address):
        return str(addr)
    return None


def parse_record(raw: str) -> tuple[str, str | None] | None:
    cleaned = raw.strip()
    if not cleaned or cleaned.startswith("#"):
        return None
    intended = None
    if "|" in cleaned:
        name, ip = cleaned.split("|", 1)
        intended = parse_ipv4(ip)
        if intended is None:
            raise ValueError(f"invalid_intended_ip {cleaned}")
        cleaned_name = name.strip().rstrip(".")
    else:
        cleaned_name = cleaned.rstrip(".")
    if not cleaned_name:
        return None
    return cleaned_name, intended


def load_records(args: argparse.Namespace) -> list[tuple[str, str | None]]:
    rows: list[tuple[str, str | None]] = []
    for name in args.name:
        parsed = parse_record(name)
        if parsed:
            rows.append(parsed)
    if args.names_file:
        with open(args.names_file, encoding="utf-8") as fh:
            for line in fh:
                parsed = parse_record(line)
                if parsed:
                    rows.append(parsed)
    seen: set[str] = set()
    ordered: list[tuple[str, str | None]] = []
    for name, intended in rows:
        key = name.lower()
        if key not in seen:
            seen.add(key)
            ordered.append((name, intended))
    return ordered


def dig_short(dig: str, server: str, name: str, rtype: str, query_timeout: int) -> tuple[str, list[str]]:
    cmd = [
        dig,
        f"@{server}",
        name,
        rtype,
        "+short",
        "+norecurse",
        f"+time={query_timeout}",
        "+tries=1",
    ]
    try:
        proc = subprocess.run(
            cmd,
            check=False,
            capture_output=True,
            text=True,
            timeout=query_timeout + 2,
        )
    except subprocess.TimeoutExpired:
        return "timeout", []
    except FileNotFoundError:
        return "dig_missing", []
    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout or "query_failed").strip().splitlines()
        return (err[0] if err else "query_failed"), []
    answers = [line.strip() for line in proc.stdout.splitlines() if line.strip()]
    if not answers:
        return "empty", []
    return "ok", answers


def soa_serial(answers: Iterable[str]) -> str | None:
    for line in answers:
        parts = line.split()
        if len(parts) >= 3 and parts[2].isdigit():
            return parts[2]
    return None


def normalize_a(answers: Iterable[str]) -> tuple[str, ...]:
    return tuple(sorted({item.strip() for item in answers if item.strip()}))


def valid_a_answers(answers: tuple[str, ...]) -> bool:
    return bool(answers) and all(parse_ipv4(item) is not None for item in answers)


def snapshot(args: argparse.Namespace, records: list[tuple[str, str | None]]) -> dict:
    result = {
        "primary_serial": None,
        "standby_serial": None,
        "records": {},
        "errors": [],
        "invalid": [],
    }
    p_status, p_soa = dig_short(args.dig, args.primary, args.zone, "SOA", args.query_timeout)
    s_status, s_soa = dig_short(args.dig, args.standby, args.zone, "SOA", args.query_timeout)
    result["primary_serial"] = soa_serial(p_soa)
    result["standby_serial"] = soa_serial(s_soa)
    if p_status != "ok" or not result["primary_serial"]:
        result["errors"].append(f"primary_soa={p_status}")
    if s_status != "ok" or not result["standby_serial"]:
        result["errors"].append(f"standby_soa={s_status}")

    for name, intended in records:
        p_st, p_ans = dig_short(args.dig, args.primary, name, "A", args.query_timeout)
        s_st, s_ans = dig_short(args.dig, args.standby, name, "A", args.query_timeout)
        primary = normalize_a(p_ans)
        standby = normalize_a(s_ans)
        result["records"][name] = {
            "intended": intended,
            "primary_status": p_st,
            "standby_status": s_st,
            "primary": primary,
            "standby": standby,
        }
        if p_st != "ok":
            result["errors"].append(f"primary_a {name}={p_st}")
        if s_st != "ok":
            result["errors"].append(f"standby_a {name}={s_st}")
        if p_st == "ok" and not valid_a_answers(primary):
            result["invalid"].append(f"primary_a {name}=invalid")
        if s_st == "ok" and not valid_a_answers(standby):
            result["invalid"].append(f"standby_a {name}=invalid")
    return result


def drift_messages(snap: dict) -> list[str]:
    messages: list[str] = []
    if snap["primary_serial"] and snap["standby_serial"] and snap["primary_serial"] != snap["standby_serial"]:
        messages.append(
            f"soa_serial primary={snap['primary_serial']} standby={snap['standby_serial']}"
        )
    for name, rec in snap["records"].items():
        primary = rec["primary"]
        standby = rec["standby"]
        if rec["primary_status"] == "ok" and rec["standby_status"] == "ok" and primary != standby:
            messages.append(
                "a_record "
                f"{name} primary={','.join(primary) or '-'} "
                f"standby={','.join(standby) or '-'}"
            )
        intended = rec["intended"]
        if intended and rec["primary_status"] == "ok" and valid_a_answers(primary) and primary != (intended,):
            messages.append(
                f"intended_ip {name} intended={intended} primary={','.join(primary)}"
            )
        if intended and rec["standby_status"] == "ok" and valid_a_answers(standby) and standby != (intended,):
            messages.append(
                f"intended_ip {name} intended={intended} standby={','.join(standby)}"
            )
    messages.extend(snap["invalid"])
    return messages


def classify(snap: dict) -> str:
    if snap["errors"]:
        return "timeout"
    if drift_messages(snap):
        return "lag_or_divergence"
    return "ok"


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        records = load_records(args)
    except ValueError as exc:
        print(f"replication_invalid {exc}", file=sys.stderr)
        return 1
    deadline = time.monotonic() + max(args.timeout, 0)
    attempt = 0
    last = None
    while True:
        attempt += 1
        last = snapshot(args, records)
        if classify(last) == "ok":
            print(
                "replication_ok "
                f"zone={args.zone} serial={last['primary_serial']} "
                f"records={len(records)} attempts={attempt}"
            )
            return 0
        if time.monotonic() >= deadline:
            break
        time.sleep(max(args.interval, 0))

    assert last is not None
    drifts = drift_messages(last)
    if last["errors"]:
        print("replication_timeout " + " ".join(last["errors"]), file=sys.stderr)
        if drifts:
            print("replication_drift " + "; ".join(drifts), file=sys.stderr)
        return 2
    if last["invalid"] and not any(msg.startswith("soa_serial") or msg.startswith("a_record") or msg.startswith("intended_ip") for msg in drifts):
        print("replication_invalid " + "; ".join(last["invalid"]), file=sys.stderr)
        return 1
    if drifts:
        print("replication_drift " + "; ".join(drifts), file=sys.stderr)
        return 1
    print("replication_timeout unknown", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
