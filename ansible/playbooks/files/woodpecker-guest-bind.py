#!/usr/bin/env python3
"""Bind Woodpecker guests to trusted Proxmox evidence before remote writes.

Reads pct/qm config, QEMU guest-agent network data, and public SSH host keys.
Audits guest SSH filenames only. Never prints private key material.
Exit 2 on identity mismatch or unexpected guest credentials.
"""
from __future__ import annotations

import json
import os
import sys


ALLOWED_SSH_NAMES = {
    "authorized_keys",
    "authorized_keys2",
    "known_hosts",
    "known_hosts.old",
    "config",
}

JOB_CREDENTIAL_MARKERS = (
    "id_rsa",
    "id_ed25519",
    "id_ecdsa",
    "id_dsa",
    "id_ecdsa_sk",
    "id_ed25519_sk",
    "deploy",
    "github",
    "kubeconfig",
    ".pem",
    ".env",
)


def fail(message):
    print(message, file=sys.stderr)
    raise SystemExit(2)


def parse_kv_config(text):
    parsed = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        key, value = line.split(":", 1)
        parsed[key.strip()] = value.strip()
    return parsed


def config_ip(value):
    for part in value.split(","):
        part = part.strip()
        if part.startswith("ip="):
            return part.split("=", 1)[1].split("/", 1)[0]
    return ""


def bind_lxc(config_text, name, ip, cidr):
    cfg = parse_kv_config(config_text)
    hostname = cfg.get("hostname", "")
    net0 = cfg.get("net0", "")
    found_ip = config_ip(net0)
    if hostname != name:
        fail(f"conflict: controller hostname is {hostname or 'missing'}, not {name}")
    if found_ip != ip:
        fail(f"conflict: controller IP is {found_ip or 'missing'}, not {ip}")
    if f"ip={ip}/{cidr}" not in net0:
        fail(f"conflict: controller net0 does not carry {ip}/{cidr}")
    return {"name": hostname, "ip": found_ip, "state": "bound"}


def bind_qemu(config_text, name, ip, cidr):
    cfg = parse_kv_config(config_text)
    guest_name = cfg.get("name", "")
    ipconfig0 = cfg.get("ipconfig0", "")
    found_ip = config_ip(ipconfig0)
    if guest_name != name:
        fail(f"conflict: worker name is {guest_name or 'missing'}, not {name}")
    if found_ip != ip:
        fail(f"conflict: worker IP is {found_ip or 'missing'}, not {ip}")
    if f"ip={ip}/{cidr}" not in ipconfig0:
        fail(f"conflict: worker ipconfig0 does not carry {ip}/{cidr}")
    return {"name": guest_name, "ip": found_ip, "state": "bound"}


def bind_agent_network(payload, ip):
    data = json.loads(payload) if isinstance(payload, str) else payload
    addresses = []
    for iface in data:
        for addr in iface.get("ip-addresses") or []:
            value = addr.get("ip-address")
            if value:
                addresses.append(value)
    if ip not in addresses:
        fail(f"conflict: guest agent does not report {ip}")
    return {"ip": ip, "state": "bound"}


def public_host_key_line(ip, pubkey_text):
    line = pubkey_text.strip().splitlines()[0].strip() if pubkey_text.strip() else ""
    parts = line.split()
    if len(parts) < 2 or not parts[0].startswith("ssh-"):
        fail("conflict: guest SSH host public key is missing or malformed")
    if "PRIVATE" in pubkey_text.upper():
        fail("conflict: host key evidence included private material")
    return f"{ip} {parts[0]} {parts[1]}"


def guest_exec_stdout(payload):
    data = json.loads(payload) if isinstance(payload, str) else payload
    if int(data.get("exitcode", 1)) != 0:
        fail("conflict: guest exec for SSH host key failed")
    encoded = data.get("out-data") or ""
    if not encoded:
        fail("conflict: guest exec returned no SSH host public key")
    import base64

    text = base64.b64decode(encoded).decode("utf-8", "replace")
    if "PRIVATE" in text.upper():
        fail("conflict: guest exec returned private key material")
    return text


def audit_ssh_names(names):
    unexpected = []
    for name in names:
        base = os.path.basename(name.strip())
        if not base or base in (".", ".."):
            continue
        lowered = base.lower()
        if base in ALLOWED_SSH_NAMES:
            continue
        if any(marker in lowered for marker in JOB_CREDENTIAL_MARKERS) or base not in ALLOWED_SSH_NAMES:
            unexpected.append(base)
    if unexpected:
        fail("conflict: unexpected guest SSH files: " + ",".join(sorted(set(unexpected))))
    return {"state": "clean", "files": sorted(ALLOWED_SSH_NAMES & set(names))}


def audit_env_keys(text, allowed):
    found = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key = line.split("=", 1)[0]
        found.append(key)
        if key not in allowed:
            fail(f"conflict: rendered env contains disallowed key {key}")
    missing = [key for key in allowed if key not in found]
    if missing:
        fail("conflict: rendered env is missing " + ",".join(missing))
    return {"state": "clean", "keys": found}


def self_test():
    lxc = "hostname: woodpecker-01\nnet0: name=eth0,bridge=vmbr0923,ip=10.92.3.88/24,gw=10.92.3.1\n"
    qemu = "name: ci-01\nipconfig0: ip=10.92.3.89/24,gw=10.92.3.1\n"
    assert bind_lxc(lxc, "woodpecker-01", "10.92.3.88", "24")["state"] == "bound"
    assert bind_qemu(qemu, "ci-01", "10.92.3.89", "24")["state"] == "bound"
    agent = [{"name": "eth0", "ip-addresses": [{"ip-address": "10.92.3.89", "ip-address-type": "ipv4"}]}]
    assert bind_agent_network(agent, "10.92.3.89")["state"] == "bound"
    known = public_host_key_line(
        "10.92.3.89",
        "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIFixtureHostKeyMaterial root@ci-01\n",
    )
    assert known.startswith("10.92.3.89 ssh-ed25519 ")
    assert audit_ssh_names(["authorized_keys", "known_hosts"])["state"] == "clean"
    env = "\n".join(
        [
            "WOODPECKER_SERVER=10.92.3.88:9000",
            "WOODPECKER_AGENT_SECRET=validate-agent-secret-not-for-lab",
            "WOODPECKER_HOSTNAME=ci-01",
            "WOODPECKER_MAX_WORKFLOWS=1",
            "WOODPECKER_BACKEND=docker",
            "WOODPECKER_HEALTHCHECK=true",
            "WOODPECKER_HEALTHCHECK_ADDR=127.0.0.1:3000",
        ]
    )
    allowed = [
        "WOODPECKER_SERVER",
        "WOODPECKER_AGENT_SECRET",
        "WOODPECKER_HOSTNAME",
        "WOODPECKER_MAX_WORKFLOWS",
        "WOODPECKER_BACKEND",
        "WOODPECKER_HEALTHCHECK",
        "WOODPECKER_HEALTHCHECK_ADDR",
    ]
    assert audit_env_keys(env, allowed)["state"] == "clean"

    negatives = [
        lambda: bind_lxc(lxc.replace("woodpecker-01", "other-guest"), "woodpecker-01", "10.92.3.88", "24"),
        lambda: bind_lxc(lxc.replace("10.92.3.88", "10.92.3.99"), "woodpecker-01", "10.92.3.88", "24"),
        lambda: bind_qemu(qemu.replace("ci-01", "other-guest"), "ci-01", "10.92.3.89", "24"),
        lambda: bind_qemu(qemu.replace("10.92.3.89", "10.92.3.99"), "ci-01", "10.92.3.89", "24"),
        lambda: bind_agent_network(agent, "10.92.3.88"),
        lambda: public_host_key_line("10.92.3.89", "not-a-key"),
        lambda: public_host_key_line("10.92.3.89", "ssh-ed25519 AAA PRIVATE KEY"),
        lambda: audit_ssh_names(["authorized_keys", "id_ed25519"]),
        lambda: audit_ssh_names(["authorized_keys", "github_deploy"]),
        lambda: audit_env_keys(env + "\nWOODPECKER_GITHUB_SECRET=nope\n", allowed),
        lambda: audit_env_keys(env + "\nKUBECONFIG=/root/.kube/config\n", allowed),
    ]
    for case in negatives:
        try:
            case()
        except SystemExit as exc:
            if exc.code != 2:
                raise
        else:
            raise SystemExit("expected bind/audit conflict")
    print("guest-bind-self-test-ok")
    return 0


def main(argv):
    if len(argv) == 2 and argv[1] == "--self-test":
        return self_test()
    if len(argv) < 2:
        fail("usage: woodpecker-guest-bind.py <command>")

    command = argv[1]
    stdin = sys.stdin.read()
    if command == "bind-lxc":
        json.dump(bind_lxc(stdin, argv[2], argv[3], argv[4]), sys.stdout)
    elif command == "bind-qemu":
        json.dump(bind_qemu(stdin, argv[2], argv[3], argv[4]), sys.stdout)
    elif command == "bind-agent-network":
        json.dump(bind_agent_network(stdin, argv[2]), sys.stdout)
    elif command == "host-key-line":
        sys.stdout.write(public_host_key_line(argv[2], stdin) + "\n")
        return 0
    elif command == "guest-exec-stdout":
        sys.stdout.write(guest_exec_stdout(stdin))
        return 0
    elif command == "audit-ssh-names":
        names = [line.strip() for line in stdin.splitlines() if line.strip()]
        json.dump(audit_ssh_names(names), sys.stdout)
    elif command == "audit-env-keys":
        allowed = argv[2].split(",")
        json.dump(audit_env_keys(stdin, allowed), sys.stdout)
    else:
        fail(f"unknown command {command}")
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
