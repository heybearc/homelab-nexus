#!/usr/bin/env python3
"""Mock ssh/scp/pct/qm for INF-CI-001 create and rerun fixtures.

Remaps Proxmox host paths into WOODPECKER_MOCK_ROOT. Never talks to a real node.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote


ROOT = Path(os.environ["WOODPECKER_MOCK_ROOT"])
WRITES = ROOT / "writes.log"
PVE = ROOT / "pve"
VZ = ROOT / "vz"
GUESTS = ROOT / "guests"


def log_write(message):
    WRITES.parent.mkdir(parents=True, exist_ok=True)
    with WRITES.open("a", encoding="utf-8") as handle:
        handle.write(message.rstrip() + "\n")


def remap_text(text):
    return (
        text.replace("/etc/pve", str(PVE))
        .replace("/var/lib/vz", str(VZ))
    )


def guest_root(kind, vmid):
    return GUESTS / f"{kind}-{vmid}"


def lxc_conf(vmid):
    return PVE / "lxc" / f"{vmid}.conf"


def qemu_conf(vmid):
    return PVE / "qemu-server" / f"{vmid}.conf"


def parse_conf(path):
    data = {}
    if not path.exists():
        return data
    for raw in path.read_text(encoding="utf-8").splitlines():
        if ":" not in raw:
            continue
        key, value = raw.split(":", 1)
        data[key.strip()] = value.strip()
    return data


def write_conf(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [f"{key}: {value}" for key, value in data.items()]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def ssh_main(argv):
    args = argv[1:]
    while args and args[0].startswith("-"):
        flag = args.pop(0)
        if flag in ("-F", "-o", "-i", "-p") and args:
            args.pop(0)
    if not args:
        return 2
    args.pop(0)  # host
    remote = args
    stdin = sys.stdin.buffer.read()
    if not remote:
        return 2
    if remote[0] == "bash" and len(remote) >= 2 and remote[1] == "-s":
        script = remap_text(stdin.decode("utf-8"))
        extra = remote[2:]
        if extra and extra[0] == "--":
            extra = extra[1:]
        env = os.environ.copy()
        env["PATH"] = os.environ["WOODPECKER_MOCK_BIN"] + os.pathsep + env.get("PATH", "")
        proc = subprocess.run(
            ["bash", "-s", "--", *extra],
            input=script.encode("utf-8"),
            env=env,
        )
        return proc.returncode
    remapped = [remap_text(item) for item in remote]
    env = os.environ.copy()
    env["PATH"] = os.environ["WOODPECKER_MOCK_BIN"] + os.pathsep + env.get("PATH", "")
    # OpenSSH joins remote argv with spaces and the login shell reparses it.
    remote_command = remapped[0] if len(remapped) == 1 else " ".join(remapped)
    proc = subprocess.run(["bash", "-c", remote_command], input=stdin, env=env)
    return proc.returncode


def scp_main(argv):
    args = argv[1:]
    while args and args[0].startswith("-"):
        flag = args.pop(0)
        if flag in ("-F", "-o", "-i", "-P") and args:
            args.pop(0)
    if len(args) < 2:
        return 2
    dest = args[-1]
    sources = args[:-1]
    if ":" not in dest:
        return 2
    _, dest_path = dest.split(":", 1)
    dest_path = remap_text(dest_path)
    dest_obj = Path(dest_path)
    if dest_path.endswith("/") or dest_obj.is_dir() or len(sources) > 1:
        dest_obj.mkdir(parents=True, exist_ok=True)
        for source in sources:
            shutil.copy2(source, dest_obj / Path(source).name)
    else:
        dest_obj.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(sources[0], dest_obj)
    log_write(f"scp {' '.join(sources)} -> {dest_path}")
    return 0


def pct_main(argv):
    args = argv[1:]
    if not args:
        return 2
    cmd = args[0]
    if cmd == "config":
        path = lxc_conf(args[1])
        if not path.exists():
            print(f"missing lxc {args[1]}", file=sys.stderr)
            return 2
        sys.stdout.write(path.read_text(encoding="utf-8"))
        return 0
    if cmd == "create":
        vmid = args[1]
        data = {
            "hostname": "woodpecker-01",
            "net0": "name=eth0,bridge=vmbr0923,ip=10.92.3.88/24,gw=10.92.3.1",
            "ostype": "ubuntu",
        }
        for idx, item in enumerate(args):
            if item == "--hostname" and idx + 1 < len(args):
                data["hostname"] = args[idx + 1]
            if item == "--net0" and idx + 1 < len(args):
                data["net0"] = args[idx + 1]
        write_conf(lxc_conf(vmid), data)
        root = guest_root("lxc", vmid)
        (root / "root" / ".ssh").mkdir(parents=True, exist_ok=True)
        (root / "tmp").mkdir(parents=True, exist_ok=True)
        log_write(f"pct create {vmid}")
        return 0
    if cmd == "exec":
        vmid = args[1]
        rest = args[2:]
        if rest and rest[0] == "--":
            rest = rest[1:]
        root = guest_root("lxc", vmid)
        if not lxc_conf(vmid).exists():
            return 2
        if rest == ["hostname"]:
            print(parse_conf(lxc_conf(vmid)).get("hostname", ""))
            return 0
        env = os.environ.copy()
        env["PATH"] = os.environ["WOODPECKER_MOCK_GUEST_BIN"] + os.pathsep + env.get("PATH", "")
        env["WOODPECKER_GUEST_ROOT"] = str(root)
        if rest[:2] == ["bash", "-s"]:
            script = sys.stdin.read()
            proc = subprocess.run(
                ["bash", "-s"],
                input=remap_guest(script, root),
                text=True,
                env=env,
            )
            if "apt-get" in script:
                log_write(f"pct exec {vmid} apt")
            if "authorized_keys" in script:
                log_write(f"pct exec {vmid} authorized_keys")
            return proc.returncode
        remapped = [remap_guest(item, root) for item in rest]
        proc = subprocess.run(remapped, env=env)
        return proc.returncode
    if cmd == "push":
        vmid, src, dest = args[1], args[2], args[3]
        src = remap_text(src)
        target = guest_root("lxc", vmid) / dest.lstrip("/")
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, target)
        log_write(f"pct push {vmid} {dest}")
        if dest == "/root/.ssh/authorized_keys":
            log_write("overwrite-authorized-keys")
        return 0
    print(f"unsupported pct {cmd}", file=sys.stderr)
    return 2


def remap_guest(text, root):
    root = str(root)
    replacements = {
        "/root/.ssh": f"{root}/root/.ssh",
        "/tmp/inf-ci-001-homelab_root.pub": f"{root}/tmp/inf-ci-001-homelab_root.pub",
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    return text


def qm_main(argv):
    args = argv[1:]
    if not args:
        return 2
    cmd = args[0]
    if cmd == "config":
        path = qemu_conf(args[1])
        if not path.exists():
            print(f"missing qemu {args[1]}", file=sys.stderr)
            return 2
        sys.stdout.write(path.read_text(encoding="utf-8"))
        return 0
    if cmd == "create":
        vmid = args[1]
        data = {
            "name": "ci-01",
            "agent": "enabled=1",
            "net0": "virtio=02:00:00:00:00:89,bridge=vmbr0923",
        }
        for idx, item in enumerate(args):
            if item == "--name" and idx + 1 < len(args):
                data["name"] = args[idx + 1]
            if item == "--agent" and idx + 1 < len(args):
                data["agent"] = args[idx + 1]
            if item == "--net0" and idx + 1 < len(args):
                data["net0"] = "virtio=02:00:00:00:00:89,bridge=vmbr0923"
        write_conf(qemu_conf(vmid), data)
        log_write(f"qm create {vmid}")
        return 0
    if cmd == "importdisk":
        vmid = args[1]
        data = parse_conf(qemu_conf(vmid))
        data["unused0"] = "truenas-proxmox:vm-214-disk-0"
        write_conf(qemu_conf(vmid), data)
        log_write(f"qm importdisk {vmid}")
        return 0
    if cmd == "set":
        vmid = args[1]
        data = parse_conf(qemu_conf(vmid))
        idx = 2
        while idx < len(args):
            if args[idx].startswith("--") and idx + 1 < len(args):
                key = args[idx][2:]
                value = args[idx + 1]
                if key == "sshkeys":
                    value = quote(Path(remap_text(value)).read_text(encoding="utf-8").strip(), safe="")
                data[key] = value
                idx += 2
            else:
                idx += 1
        write_conf(qemu_conf(vmid), data)
        log_write(f"qm set {vmid} {' '.join(args[2:])}")
        return 0
    if cmd == "resize":
        log_write(f"qm resize {args[1]}")
        return 0
    if cmd == "start":
        vmid = args[1]
        data = parse_conf(qemu_conf(vmid))
        data["status"] = "running"
        write_conf(qemu_conf(vmid), data)
        log_write(f"qm start {vmid}")
        return 0
    if cmd == "status":
        data = parse_conf(qemu_conf(args[1]))
        print(f"status: {data.get('status', 'stopped')}")
        return 0
    if cmd == "cloudinit" and args[1] == "dump":
        vmid, kind = args[2], args[3]
        data = parse_conf(qemu_conf(vmid))
        if kind == "user":
            # Installed Proxmox dump_cloudinit_config returns generated userdata,
            # even when cicustom replaces the ISO user-data.
            from urllib.parse import unquote

            lines = [
                "#cloud-config",
                f"hostname: {data.get('name', '')}",
                "manage_etc_hosts: true",
            ]
            sshkeys = unquote(data.get("sshkeys", "")).strip()
            if sshkeys:
                lines.append("ssh_authorized_keys:")
                lines.append(f"  - {sshkeys}")
            sys.stdout.write("\n".join(lines) + "\n")
            return 0
        if kind == "network":
            sys.stdout.write(data.get("ipconfig0", "") + "\n")
            return 0
    if cmd == "guest" and args[1] == "cmd":
        vmid = args[2]
        data = parse_conf(qemu_conf(vmid))
        if data.get("status") != "running":
            return 1
        if "inf-ci-001-ci-01-seed.iso" not in data.get("ide2", ""):
            return 1
        return 0
    print(f"unsupported qm {' '.join(args)}", file=sys.stderr)
    return 2


def tool_main(name, argv):
    if name == "ssh":
        return ssh_main(argv)
    if name == "scp":
        return scp_main(argv)
    if name == "pct":
        return pct_main(argv)
    if name == "qm":
        return qm_main(argv)
    if name == "pveam":
        log_write("pveam " + " ".join(argv[1:]))
        return 0
    if name in ("apt-get", "systemctl"):
        return 0
    if name == "curl":
        dest = None
        if "-o" in argv:
            dest = argv[argv.index("-o") + 1]
        if dest and "cloudimg" in " ".join(argv):
            log_write("curl " + " ".join(argv[1:]))
            Path(remap_text(dest)).parent.mkdir(parents=True, exist_ok=True)
            Path(remap_text(dest)).write_bytes(b"fixture-cloudimg")
            return 0
        real = "/usr/bin/curl"
        proc = subprocess.run([real, *argv[1:]])
        return proc.returncode
    if name == "sha256sum":
        return 0
    if name == "genisoimage":
        output = None
        sources = []
        args = argv[1:]
        idx = 0
        while idx < len(args):
            if args[idx] in ("-output", "-volid", "-V") and idx + 1 < len(args):
                if args[idx] == "-output":
                    output = args[idx + 1]
                idx += 2
                continue
            if args[idx].startswith("-"):
                idx += 1
                continue
            sources.append(args[idx])
            idx += 1
        if not output:
            return 2
        dest = Path(remap_text(output))
        dest.parent.mkdir(parents=True, exist_ok=True)
        import tarfile

        with tarfile.open(dest, "w") as archive:
            for source in sources:
                archive.add(source, arcname=Path(source).name)
        log_write(f"genisoimage {dest}")
        return 0
    if name == "isoinfo":
        iso = None
        extract = None
        args = argv[1:]
        idx = 0
        while idx < len(args):
            if args[idx] == "-i" and idx + 1 < len(args):
                iso = args[idx + 1]
                idx += 2
                continue
            if args[idx] == "-x" and idx + 1 < len(args):
                extract = args[idx + 1].lstrip("/")
                idx += 2
                continue
            idx += 1
        if not iso or not extract:
            return 2
        import tarfile

        with tarfile.open(remap_text(iso), "r") as archive:
            member = archive.extractfile(extract)
            if member is None:
                return 2
            sys.stdout.buffer.write(member.read())
        return 0
    if name == "install":
        # install -m 0600 src dest
        args = [item for item in argv[1:] if not item.startswith("-") and item != "0600"]
        if len(args) >= 2:
            dest = Path(remap_text(args[-1]))
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(remap_text(args[0]), dest)
            dest.chmod(0o600)
            log_write(f"install {dest}")
        return 0
    return 2


def main():
    name = Path(sys.argv[0]).name
    raise SystemExit(tool_main(name, sys.argv))


if __name__ == "__main__":
    main()
