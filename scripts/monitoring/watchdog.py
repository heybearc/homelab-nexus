#!/usr/bin/env python3
"""Alertmanager webhook → auto-restart LXC via Proxmox API or PG failover script."""
from __future__ import annotations

import json
import logging
import os
import subprocess
import time
from pathlib import Path

import requests
from flask import Flask, jsonify, request

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("watchdog")
app = Flask(__name__)

CONFIG_PATH = Path(os.environ.get("WATCHDOG_CONFIG", "/opt/watchdog/instances.json"))
FAILOVER_SCRIPTS = {"postgres": "/opt/watchdog/pg-failover.sh"}
ACTIONABLE_ALERTS = {"HostMetricsDown", "ContainerDown", "BotContainerDown"}
COOLDOWN_SECONDS = int(os.environ.get("WATCHDOG_COOLDOWN", "300"))
NTFY_URL = os.environ.get("NTFY_URL", "https://push.cloudigan.net/homelab-alerts")
NTFY_TOKEN = os.environ.get("NTFY_TOKEN", "")

PROXMOX_HOST = os.environ["PROXMOX_HOST"]
PROXMOX_HOSTS = [
    host.strip()
    for host in os.environ.get("PROXMOX_HOSTS", PROXMOX_HOST).split(",")
    if host.strip()
]
TOKEN_ID = os.environ["PROXMOX_TOKEN_ID"]
TOKEN_SECRET = os.environ["PROXMOX_TOKEN_SECRET"]
PROXMOX_NODE = os.environ.get("PROXMOX_NODE", "prox")
HEADERS = {
    "Authorization": f"PVEAPIToken={TOKEN_ID}={TOKEN_SECRET}",
}
_active_host = PROXMOX_HOSTS[0] if PROXMOX_HOSTS else PROXMOX_HOST


def api_url(path: str) -> str:
    return f"https://{_active_host}:8006/api2/json{path}"


def pve_request(method: str, path: str, **kwargs):
    """Call the Proxmox API, trying each configured host until one answers."""
    global _active_host
    last_exc: Exception | None = None
    hosts = [_active_host] + [h for h in PROXMOX_HOSTS if h != _active_host]
    timeout = kwargs.pop("timeout", 10)
    for host in hosts:
        url = f"https://{host}:8006/api2/json{path}"
        try:
            response = requests.request(
                method,
                url,
                headers=HEADERS,
                verify=False,
                timeout=timeout,
                **kwargs,
            )
            _active_host = host
            return response
        except Exception as exc:
            last_exc = exc
            log.warning("Proxmox API %s %s failed: %s", host, path, exc)
    raise last_exc or RuntimeError("No Proxmox API host configured")

_last_restart: dict[str, float] = {}


def load_config() -> dict:
    if not CONFIG_PATH.is_file():
        log.error("Missing config: %s", CONFIG_PATH)
        return {"instances": {}, "archived": [], "failover_instances": []}
    return json.loads(CONFIG_PATH.read_text())


def resolve_vmid(labels: dict, cfg: dict) -> tuple[str | None, int | None]:
    instance = labels.get("instance", "")
    if instance in cfg.get("archived", []):
        return instance, None
    instances = cfg.get("instances", {})
    if instance in instances:
        return instance, instances[instance]
    container = labels.get("container", "")
    if container.startswith("ct"):
        try:
            ctid = int(container[2:])
        except ValueError:
            return instance, None
        for name, vmid in instances.items():
            if vmid == ctid:
                return name, ctid
        return instance, ctid
    ctid_label = labels.get("ctid")
    if ctid_label:
        try:
            return instance, int(ctid_label)
        except ValueError:
            pass
    return instance, instances.get(instance)


def locate_ct(vmid: int) -> tuple[str | None, str]:
    """Return (proxmox node, status) for an LXC. Status is missing when the VMID is not a container."""
    try:
        r = pve_request("GET", "/cluster/resources", params={"type": "vm"}, timeout=10)
        r.raise_for_status()
        payload = r.json().get("data") or []
        for item in payload:
            try:
                item_vmid = int(item.get("vmid"))
            except (TypeError, ValueError):
                continue
            if item_vmid == int(vmid) and item.get("type") == "lxc":
                return item.get("node"), item.get("status") or "unknown"
        return None, "missing"
    except Exception as exc:
        log.error("Failed status for VMID %s: %s", vmid, exc)
        return None, "unknown"


def run_failover(instance: str) -> bool:
    script = FAILOVER_SCRIPTS.get(instance)
    if not script or not os.path.exists(script):
        log.error("No failover script for %s", instance)
        return False
    log.warning("Running failover for %s: %s", instance, script)
    try:
        result = subprocess.run(["bash", script], capture_output=True, text=True, timeout=120)
        log.info("Failover stdout: %s", (result.stdout or "")[-500:])
        if result.returncode != 0:
            log.error("Failover failed: %s", (result.stderr or "")[-300:])
        return result.returncode == 0
    except Exception as exc:
        log.error("Failover exception: %s", exc)
        return False


def restart_ct(vmid: int, instance: str, cfg: dict) -> bool:
    now = time.time()
    last = _last_restart.get(instance, 0)
    if now - last < COOLDOWN_SECONDS:
        log.warning("Cooldown for %s — %ds left", instance, int(COOLDOWN_SECONDS - (now - last)))
        return True

    node, status = locate_ct(vmid)
    log.info("VMID %s (%s) node=%s status=%s", vmid, instance, node, status)
    failover_instances = set(cfg.get("failover_instances", []))

    if status == "running":
        if instance in failover_instances:
            log.warning("%s running but failover alert — triggering failover", instance)
            return run_failover(instance)
        log.info("VMID %s already running — metrics alert will not reboot it", vmid)
        return True

    if status != "stopped" or not node:
        log.error("VMID %s not startable (node=%s status=%s)", vmid, node, status)
        return False

    log.warning("Starting VMID %s (%s) on %s...", vmid, instance, node)
    try:
        r = pve_request(
            "POST",
            f"/nodes/{node}/lxc/{vmid}/status/start",
            timeout=15,
        )
        if r.status_code not in (200, 201):
            log.error("Start failed VMID %s: HTTP %s %s", vmid, r.status_code, (r.text or "")[:200])
            if instance in failover_instances:
                return run_failover(instance)
            return False
        _last_restart[instance] = now
        if instance in failover_instances:
            time.sleep(15)
            _, started = locate_ct(vmid)
            if started != "running":
                return run_failover(instance)
        return True
    except Exception as exc:
        log.error("Restart exception VMID %s: %s", vmid, exc)
        if instance in failover_instances:
            return run_failover(instance)
        return False


def publish_ntfy(alert: dict) -> None:
    labels = alert.get("labels") or {}
    annotations = alert.get("annotations") or {}
    status = alert.get("status") or "firing"
    severity = labels.get("severity") or "warning"
    name = labels.get("alertname") or "alert"
    instance = labels.get("instance") or ""
    if status == "resolved":
        priority = "2"
        title = f"Resolved: {name} {instance}".strip()
        tags = "white_check_mark"
    elif severity == "critical":
        priority = "5"
        title = f"{name} {instance}".strip()
        tags = "rotating_light"
    else:
        priority = "3"
        title = f"{name} {instance}".strip()
        tags = "warning"
    body = annotations.get("description") or annotations.get("summary") or title
    headers = {"Title": title, "Priority": priority, "Tags": tags}
    if NTFY_TOKEN:
        headers["Authorization"] = f"Bearer {NTFY_TOKEN}"
    response = requests.post(NTFY_URL, data=body.encode(), headers=headers, timeout=10)
    response.raise_for_status()


@app.route("/webhook", methods=["POST"])
def webhook():
    cfg = load_config()
    data = request.get_json(force=True, silent=True) or {}
    alerts = data.get("alerts", [])
    log.info("Received %d alert(s)", len(alerts))
    actions = []
    for alert in alerts:
        if alert.get("status") == "resolved":
            continue
        alertname = alert.get("labels", {}).get("alertname", "")
        if alertname not in ACTIONABLE_ALERTS:
            continue
        labels = alert.get("labels", {})
        instance, vmid = resolve_vmid(labels, cfg)
        if vmid is None:
            log.info("Skip %s — archived or unmapped (%s)", alertname, instance)
            continue
        log.warning("ACTIONABLE: %s instance=%s vmid=%s", alertname, instance, vmid)
        ok = restart_ct(vmid, instance or labels.get("instance", ""), cfg)
        actions.append({"instance": instance, "vmid": vmid, "ok": ok})
        if not ok:
            return jsonify({"status": "error", "actions": actions}), 500
    return jsonify({"status": "ok", "actions": actions}), 200


@app.route("/notify", methods=["POST"])
def notify():
    data = request.get_json(force=True, silent=True) or {}
    alerts = data.get("alerts") or []
    sent = 0
    for alert in alerts:
        try:
            publish_ntfy(alert)
            sent += 1
        except Exception as exc:
            log.error("ntfy publish failed: %s", exc)
            return jsonify({"status": "error", "sent": sent}), 500
    return jsonify({"status": "ok", "sent": sent}), 200


@app.route("/health", methods=["GET"])
def health():
    cfg = load_config()
    return jsonify({"status": "ok", "mapped_instances": len(cfg.get("instances", {}))}), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("WATCHDOG_PORT", "9099")))
