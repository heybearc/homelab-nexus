#!/usr/bin/env python3
"""Alertmanager webhook: promote the replica with the local failover script."""
from __future__ import annotations

import json
import subprocess
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer

LOG = "/var/log/postgresql-failover.log"
SCRIPT = "/opt/watchdog/pg-failover.sh"


def log(msg: str) -> None:
    with open(LOG, "a") as fh:
        fh.write(f"{datetime.now().isoformat()} - {msg}\n")


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length)
        try:
            payload = json.loads(raw.decode("utf-8"))
        except json.JSONDecodeError:
            self.send_response(400)
            self.end_headers()
            return

        log(f"Received alert: {json.dumps(payload)[:500]}")
        fired = False
        for alert in payload.get("alerts", []):
            if alert.get("labels", {}).get("alertname") == "PostgreSQLPrimaryDown" and alert.get("status") == "firing":
                fired = True
                break

        if not fired:
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"ignored")
            return

        log("TRIGGERING local pg-failover.sh")
        result = subprocess.run(["bash", SCRIPT], capture_output=True, text=True, timeout=90)
        log(f"failover rc={result.returncode} out={(result.stdout or '')[-400:]} err={(result.stderr or '')[-200:]}")
        if result.returncode == 0:
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"failover script finished")
        else:
            self.send_response(500)
            self.end_headers()
            self.wfile.write(b"failover script failed")

    def log_message(self, fmt, *args):
        return


if __name__ == "__main__":
    HTTPServer(("0.0.0.0", 9098), Handler).serve_forever()
