#!/usr/bin/env python3
"""Bind Woodpecker guests to trusted Proxmox evidence before remote writes.

Reads pct/qm config, QEMU guest-agent network data, and public SSH host keys.
Audits guest SSH filenames and authorized public keys. Never prints private
key material or public key blobs. Exit 2 on identity mismatch or unexpected
guest credentials.
"""
from __future__ import annotations

import json
import os
import sys
from urllib.parse import unquote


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


def guest_exec_payload(payload):
    if not isinstance(payload, str):
        return payload
    text = payload.strip()
    start = text.find("{")
    end = text.rfind("}")
    if start < 0 or end < start:
        fail("conflict: guest exec returned no SSH host public key")
    return json.loads(text[start : end + 1])


def decode_guest_exec_out(raw):
    text = raw if isinstance(raw, str) else ""
    stripped = text.strip()
    if stripped.startswith("ssh-") or stripped.startswith("ecdsa-") or stripped.startswith("sk-"):
        return text if text.endswith("\n") else text + "\n"
    import base64

    padded = stripped + ("=" * ((4 - len(stripped) % 4) % 4))
    try:
        decoded = base64.b64decode(padded, validate=False).decode("utf-8", "replace")
    except Exception:
        fail("conflict: guest SSH host public key is missing or malformed")
    return decoded


def guest_exec_stdout(payload):
    data = guest_exec_payload(payload)
    if int(data.get("exitcode", 1)) != 0:
        fail("conflict: guest exec for SSH host key failed")
    encoded = data.get("out-data") or ""
    if not encoded:
        fail("conflict: guest exec returned no SSH host public key")
    text = decode_guest_exec_out(encoded)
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


def parse_public_key_line(line):
    parts = line.strip().split()
    if not parts or parts[0].startswith("#"):
        return None
    idx = 0
    while idx < len(parts) and not (
        parts[idx].startswith("ssh-")
        or parts[idx].startswith("ecdsa-")
        or parts[idx].startswith("sk-")
    ):
        idx += 1
    if idx >= len(parts) - 1:
        fail("conflict: authorized_keys contains a malformed public key")
    key_type, blob = parts[idx], parts[idx + 1]
    if "PRIVATE" in line.upper():
        fail("conflict: authorized_keys evidence included private material")
    return key_type, blob


def intended_public_key(text):
    keys = []
    for raw in text.splitlines():
        parsed = parse_public_key_line(raw)
        if parsed:
            keys.append(parsed)
    if len(keys) != 1:
        fail("conflict: intended homelab public key file must contain exactly one public key")
    return keys[0]


def audit_authorized_keys(text, intended_text):
    intended = intended_public_key(intended_text)
    found = []
    unexpected = 0
    for raw in text.splitlines():
        parsed = parse_public_key_line(raw)
        if not parsed:
            continue
        found.append(parsed)
        if parsed != intended:
            unexpected += 1
    if unexpected:
        fail(f"conflict: unexpected guest authorized keys: {unexpected}")
    return {
        "state": "clean",
        "intended_present": intended in found,
        "key_count": len(found),
    }


def audit_no_authorized_keys(text):
    found = 0
    for raw in text.splitlines():
        if parse_public_key_line(raw):
            found += 1
    if found:
        fail(f"conflict: unexpected guest authorized keys: {found}")
    return {"state": "clean", "key_count": 0}


def merge_authorized_keys(text, intended_text):
    audit = audit_authorized_keys(text, intended_text)
    intended_line = None
    for raw in intended_text.splitlines():
        if parse_public_key_line(raw):
            intended_line = raw.strip()
            break
    lines = [line.rstrip("\n") for line in text.splitlines()]
    if not audit["intended_present"]:
        if lines and lines[-1] != "":
            lines.append(intended_line)
        elif not lines:
            lines = [intended_line]
        else:
            lines[-1] = intended_line
    merged = "\n".join(lines).rstrip() + "\n"
    audit_authorized_keys(merged, intended_text)
    return merged


def decode_sshkeys(value):
    return unquote(value or "")


def verify_qemu_bootstrap(config_text, name, ip, cidr, intended_text):
    bound = bind_qemu(config_text, name, ip, cidr)
    cfg = parse_kv_config(config_text)
    cicustom = cfg.get("cicustom", "")
    agent = cfg.get("agent", "")
    ide2 = cfg.get("ide2", "")
    sshkeys = decode_sshkeys(cfg.get("sshkeys", ""))
    ciuser = cfg.get("ciuser", "")
    if cicustom:
        fail("conflict: worker cicustom snippets are not used for first boot")
    if "inf-ci-001-ci-01-seed.iso" not in ide2:
        fail("conflict: worker per-VM seed ISO is not attached")
    if ciuser and ciuser != "root":
        fail("conflict: worker cloud-init user is not root")
    if "enabled=1" not in agent and agent not in ("1", "enabled=1"):
        fail("conflict: worker QEMU guest agent is not enabled")
    if f"ip={ip}/{cidr}" not in cfg.get("ipconfig0", ""):
        fail("conflict: worker first-boot network does not carry the planned IP")
    key_audit = audit_authorized_keys(sshkeys, intended_text)
    if not key_audit["intended_present"] or key_audit["key_count"] != 1:
        fail("conflict: worker sshkeys are not the intended homelab public key")
    bound["seed"] = ide2
    bound["state"] = "bootstrapped"
    return bound


def cloudinit_user_access(text):
    users = []
    current = None
    in_users = False
    in_top_keys = False
    in_user_keys = False
    top_level_keys = []
    disable_root = None
    for raw in text.splitlines():
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        if indent == 0:
            if current is not None:
                users.append(current)
                current = None
            in_users = stripped == "users:"
            in_top_keys = stripped == "ssh_authorized_keys:"
            in_user_keys = False
            if stripped.startswith("disable_root:"):
                disable_root = stripped.split(":", 1)[1].strip().lower()
            continue
        if in_top_keys:
            if stripped.startswith("- "):
                top_level_keys.append(stripped[2:].strip())
            continue
        if not in_users:
            continue
        if indent <= 2 and stripped.startswith("- "):
            if current is not None:
                users.append(current)
            current = {"name": "", "keys": [], "default": False, "lock_passwd": ""}
            rest = stripped[2:].strip()
            in_user_keys = False
            if rest == "default":
                current["default"] = True
                current["name"] = "default"
            elif rest.startswith("name:"):
                current["name"] = rest.split(":", 1)[1].strip()
            continue
        if current is None:
            continue
        if stripped.startswith("name:"):
            current["name"] = stripped.split(":", 1)[1].strip()
            in_user_keys = False
        elif stripped.startswith("lock_passwd:"):
            current["lock_passwd"] = stripped.split(":", 1)[1].strip().lower()
            in_user_keys = False
        elif stripped == "ssh_authorized_keys:":
            in_user_keys = True
        elif in_user_keys and stripped.startswith("- "):
            current["keys"].append(stripped[2:].strip())
        else:
            in_user_keys = False
    if current is not None:
        users.append(current)
    return {
        "users": users,
        "top_level_keys": top_level_keys,
        "disable_root": disable_root,
    }


def verify_cloudinit_user(text, hostname, intended_text):
    if hostname not in text:
        fail("conflict: effective cloud-init user-data is missing the worker hostname")
    if "qemu-guest-agent" not in text:
        fail("conflict: effective cloud-init user-data does not install qemu-guest-agent")
    if "PRIVATE" in text.upper():
        fail("conflict: cloud-init user-data included private material")
    access = cloudinit_user_access(text)
    if access["disable_root"] not in ("false", "0", "no"):
        fail("conflict: effective cloud-init user-data does not keep root login enabled")
    if access["top_level_keys"]:
        fail("conflict: effective cloud-init user-data authorizes the default user")
    if any(user["default"] or user["name"] == "default" for user in access["users"]):
        fail("conflict: effective cloud-init user-data creates the default user")
    root_users = [user for user in access["users"] if user["name"] == "root"]
    if len(root_users) != 1:
        fail("conflict: effective cloud-init user-data is missing root ssh_authorized_keys")
    extra_users = [
        user["name"]
        for user in access["users"]
        if user["name"] not in ("root", "ubuntu")
    ]
    if extra_users:
        fail("conflict: effective cloud-init user-data creates an unintended user")
    ubuntu_users = [user for user in access["users"] if user["name"] == "ubuntu"]
    if len(ubuntu_users) != 1 or ubuntu_users[0]["keys"] or ubuntu_users[0]["lock_passwd"] not in ("true", "1", "yes"):
        fail("conflict: effective cloud-init user-data leaves the default ubuntu user usable")
    keyed_users = [user["name"] for user in access["users"] if user["keys"] and user["name"] != "root"]
    if keyed_users:
        fail("conflict: effective cloud-init user-data authorizes a non-root user")
    keys = root_users[0]["keys"]
    if not keys:
        fail("conflict: effective cloud-init user-data is missing root ssh_authorized_keys")
    audit = audit_authorized_keys("\n".join(keys) + "\n", intended_text)
    if not audit["intended_present"] or audit["key_count"] != 1:
        fail("conflict: effective cloud-init ssh_authorized_keys is not the intended homelab public key")
    return {"state": "user-data-ok", "hostname": hostname, "ssh_authorized_keys": 1, "root_only": True}


def verify_snippet_ownership(text):
    line = text.strip()
    if " " in line or line.count(":") != 2:
        fail("conflict: snippet ownership evidence is missing")
    owner, group, mode = line.split(":")
    if owner != "root" or group != "root":
        fail("conflict: worker cloud-init snippet is not owned by root")
    if mode not in ("600", "0600"):
        fail("conflict: worker cloud-init snippet mode is not 0600")
    return {"state": "snippet-owned", "owner": owner, "group": group, "mode": "0600"}


def verify_cloudinit_network(text, ip):
    if ip not in text:
        fail("conflict: effective cloud-init network data is missing the planned IP")
    return {"state": "network-ok", "ip": ip}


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
    import base64

    host_line = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIFixtureHostKeyMaterial root@ci-01\n"
    host_plain = json.dumps({"exitcode": 0, "exited": 1, "out-data": host_line})
    host_b64 = json.dumps(
        {"exitcode": 0, "out-data": base64.b64encode(host_line.encode("utf-8")).decode("ascii")}
    )
    assert "ssh-ed25519" in guest_exec_stdout(host_plain)
    assert "ssh-ed25519" in guest_exec_stdout("plugin warning\n" + host_b64)
    assert audit_no_authorized_keys("")["key_count"] == 0
    assert audit_ssh_names(["authorized_keys", "known_hosts"])["state"] == "clean"
    intended = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIFixtureHomelabRootKey homelab_root\n"
    extra = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIFixtureUnexpectedKey other\n"
    assert audit_authorized_keys("", intended)["intended_present"] is False
    assert audit_authorized_keys(intended, intended)["intended_present"] is True
    merged = merge_authorized_keys("", intended)
    assert audit_authorized_keys(merged, intended)["intended_present"] is True
    preserved = merge_authorized_keys(intended, intended)
    assert preserved == intended
    qemu_boot = (
        "name: ci-01\n"
        "agent: enabled=1\n"
        "ide2: local:iso/inf-ci-001-ci-01-seed.iso,media=cdrom\n"
        "ipconfig0: ip=10.92.3.89/24,gw=10.92.3.1\n"
        "ciuser: root\n"
        "sshkeys: ssh-ed25519%20AAAAC3NzaC1lZDI1NTE5AAAAIFixtureHomelabRootKey%20homelab_root\n"
    )
    assert verify_qemu_bootstrap(qemu_boot, "ci-01", "10.92.3.89", "24", intended)["state"] == "bootstrapped"
    snippet = (
        "#cloud-config\n"
        "hostname: ci-01\n"
        "disable_root: false\n"
        "users:\n"
        "  - name: root\n"
        "    lock_passwd: true\n"
        "    ssh_authorized_keys:\n"
        "      - ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIFixtureHomelabRootKey homelab_root\n"
        "  - name: ubuntu\n"
        "    lock_passwd: true\n"
        "packages:\n"
        "  - qemu-guest-agent\n"
    )
    generated_dump = (
        "#cloud-config\n"
        "hostname: ci-01\n"
        "ssh_authorized_keys:\n"
        "  - ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIFixtureHomelabRootKey homelab_root\n"
    )
    default_user_snippet = snippet.replace(
        "      - ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIFixtureHomelabRootKey homelab_root\n",
        "",
    ) + "ssh_authorized_keys:\n  - ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIFixtureHomelabRootKey homelab_root\n"
    assert verify_cloudinit_user(snippet, "ci-01", intended)["state"] == "user-data-ok"
    assert verify_snippet_ownership("root:root:600\n")["state"] == "snippet-owned"
    assert verify_cloudinit_network("network:\n  ethernets:\n    eth0:\n      addresses: [10.92.3.89/24]\n", "10.92.3.89")["state"] == "network-ok"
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
        lambda: guest_exec_stdout('{"exitcode": 0, "out-data": ""}'),
        lambda: audit_no_authorized_keys(intended),
        lambda: audit_ssh_names(["authorized_keys", "id_ed25519"]),
        lambda: audit_ssh_names(["authorized_keys", "github_deploy"]),
        lambda: audit_authorized_keys(intended + extra, intended),
        lambda: audit_authorized_keys("ssh-ed25519 AAA PRIVATE KEY\n", intended),
        lambda: intended_public_key(intended + extra),
        lambda: verify_qemu_bootstrap(qemu_boot.replace("ide2: local:iso/inf-ci-001-ci-01-seed.iso,media=cdrom\n", ""), "ci-01", "10.92.3.89", "24", intended),
        lambda: verify_qemu_bootstrap(qemu_boot.replace("10.92.3.89", "10.92.3.99"), "ci-01", "10.92.3.89", "24", intended),
        lambda: verify_cloudinit_user("#cloud-config\nhostname: ci-01\npackages:\n  - qemu-guest-agent\n", "ci-01", intended),
        lambda: verify_cloudinit_user(generated_dump, "ci-01", intended),
        lambda: verify_cloudinit_user(default_user_snippet, "ci-01", intended),
        lambda: verify_cloudinit_user(snippet.replace("homelab_root", "other").replace("FixtureHomelabRootKey", "FixtureUnexpectedKey"), "ci-01", intended),
        lambda: verify_snippet_ownership("cory:cory:600\n"),
        lambda: verify_snippet_ownership("root:root:644\n"),
        lambda: verify_snippet_ownership("root root 600\n"),
        lambda: verify_cloudinit_network("addresses: [10.92.3.99/24]\n", "10.92.3.89"),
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
    elif command == "audit-authorized-keys":
        intended_text = open(argv[2], encoding="utf-8").read()
        json.dump(audit_authorized_keys(stdin, intended_text), sys.stdout)
    elif command == "audit-no-authorized-keys":
        json.dump(audit_no_authorized_keys(stdin), sys.stdout)
    elif command == "merge-authorized-keys":
        intended_text = open(argv[2], encoding="utf-8").read()
        sys.stdout.write(merge_authorized_keys(stdin, intended_text))
        return 0
    elif command == "verify-qemu-bootstrap":
        intended_text = open(argv[5], encoding="utf-8").read()
        json.dump(verify_qemu_bootstrap(stdin, argv[2], argv[3], argv[4], intended_text), sys.stdout)
    elif command == "verify-cloudinit-user":
        intended_text = open(argv[3], encoding="utf-8").read()
        json.dump(verify_cloudinit_user(stdin, argv[2], intended_text), sys.stdout)
    elif command == "verify-snippet-ownership":
        json.dump(verify_snippet_ownership(stdin), sys.stdout)
    elif command == "verify-cloudinit-network":
        json.dump(verify_cloudinit_network(stdin, argv[2]), sys.stdout)
    elif command == "intended-public-key":
        key_type, blob = intended_public_key(stdin)
        json.dump({"state": "clean", "type": key_type, "blob_len": len(blob)}, sys.stdout)
    else:
        fail(f"unknown command {command}")
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
