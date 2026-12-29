#!/usr/bin/env python3
"""Bounded read-only Technitium primary/standby replication check.

Queries authoritative SOA and optional A records on both servers.
Retries lag until the timeout, then fails clearly on drift or timeout.
Does not use API tokens, write DNS, or force a zone resync.
"""
from __future__ import annotations

import argparse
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
    parser.add_argument("--name", action="append", default=[], help="Affected record name")
    parser.add_argument("--names-file", help="File of affected record names, one per line")
    parser.add_argument("--timeout", type=float, default=float(env_default("DNS_REPLICATION_TIMEOUT", "30")))
    parser.add_argument("--interval", type=float, default=float(env_default("DNS_REPLICATION_INTERVAL", "2")))
    parser.add_argument("--query-timeout", type=int, default=int(env_default("DNS_QUERY_TIMEOUT", "2")))
    parser.add_argument("--dig", default=env_default("DIG_BIN", "dig"))
    return parser.parse_args(argv)


def load_names(args: argparse.Namespace) -> list[str]:
    names: list[str] = []
    for name in args.name:
        cleaned = name.strip().rstrip(".")
        if cleaned:
            names.append(cleaned)
    if args.names_file:
        with open(args.names_file, encoding="utf-8") as fh:
            for line in fh:
                cleaned = line.strip().rstrip(".")
                if cleaned and not cleaned.startswith("#"):
                    names.append(cleaned)
    # preserve order, drop duplicates
    seen: set[str] = set()
    ordered: list[str] = []
    for name in names:
        key = name.lower()
        if key not in seen:
            seen.add(key)
            ordered.append(name)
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
        if len(parts) >= 7 and parts[6].isdigit():
            # uncommon +short variants still include serial near the end
            return parts[2] if parts[2].isdigit() else None
    return None


def normalize_a(answers: Iterable[str]) -> tuple[str, ...]:
    return tuple(sorted({item.strip() for item in answers if item.strip()}))


def snapshot(args: argparse.Namespace, names: list[str]) -> dict:
    result = {
        "primary_soa_status": None,
        "standby_soa_status": None,
        "primary_serial": None,
        "standby_serial": None,
        "records": {},
        "errors": [],
    }
    p_status, p_soa = dig_short(args.dig, args.primary, args.zone, "SOA", args.query_timeout)
    s_status, s_soa = dig_short(args.dig, args.standby, args.zone, "SOA", args.query_timeout)
    result["primary_soa_status"] = p_status
    result["standby_soa_status"] = s_status
    result["primary_serial"] = soa_serial(p_soa)
    result["standby_serial"] = soa_serial(s_soa)
    if p_status != "ok" or not result["primary_serial"]:
        result["errors"].append(f"primary_soa={p_status}")
    if s_status != "ok" or not result["standby_serial"]:
        result["errors"].append(f"standby_soa={s_status}")

    for name in names:
        p_st, p_ans = dig_short(args.dig, args.primary, name, "A", args.query_timeout)
        s_st, s_ans = dig_short(args.dig, args.standby, name, "A", args.query_timeout)
        result["records"][name] = {
            "primary_status": p_st,
            "standby_status": s_st,
            "primary": normalize_a(p_ans),
            "standby": normalize_a(s_ans),
        }
        if p_st != "ok":
            result["errors"].append(f"primary_a {name}={p_st}")
        if s_st != "ok":
            result["errors"].append(f"standby_a {name}={s_st}")
    return result


def drift_messages(snap: dict) -> list[str]:
    messages: list[str] = []
    if snap["primary_serial"] and snap["standby_serial"] and snap["primary_serial"] != snap["standby_serial"]:
        messages.append(
            f"soa_serial primary={snap['primary_serial']} standby={snap['standby_serial']}"
        )
    for name, rec in snap["records"].items():
        if rec["primary_status"] == "ok" and rec["standby_status"] == "ok" and rec["primary"] != rec["standby"]:
            messages.append(
                "a_record "
                f"{name} primary={','.join(rec['primary']) or '-'} "
                f"standby={','.join(rec['standby']) or '-'}"
            )
    return messages


def classify(snap: dict) -> str:
    query_problem = bool(snap["errors"])
    drift = bool(drift_messages(snap))
    if query_problem and not snap["primary_serial"]:
        return "timeout"
    if query_problem and not snap["standby_serial"]:
        return "timeout"
    if query_problem:
        # record query failures are treated as timeout/lag until the bound expires
        return "timeout"
    if drift:
        return "lag_or_divergence"
    return "ok"


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    names = load_names(args)
    deadline = time.monotonic() + max(args.timeout, 0)
    attempt = 0
    last = None
    while True:
        attempt += 1
        last = snapshot(args, names)
        state = classify(last)
        if state == "ok":
            print(
                "replication_ok "
                f"zone={args.zone} serial={last['primary_serial']} "
                f"records={len(names)} attempts={attempt}"
            )
            return 0
        if time.monotonic() >= deadline:
            break
        time.sleep(max(args.interval, 0))

    assert last is not None
    drifts = drift_messages(last)
    if last["errors"] and (not last["primary_serial"] or not last["standby_serial"] or any("=timeout" in e or "=empty" in e or "=query" in e or "dig_missing" in e for e in last["errors"])):
        print("replication_timeout " + " ".join(last["errors"]), file=sys.stderr)
        if drifts:
            print("replication_drift " + "; ".join(drifts), file=sys.stderr)
        return 2
    if drifts:
        print("replication_drift " + "; ".join(drifts), file=sys.stderr)
        return 1
    print("replication_timeout " + " ".join(last["errors"] or ["unknown"]), file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
