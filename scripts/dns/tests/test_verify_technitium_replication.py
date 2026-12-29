#!/usr/bin/env python3
"""Linux tests for bounded Technitium replication checks and A-record adds."""
from __future__ import annotations

import json
import os
import stat
import subprocess
import sys
import tempfile
import textwrap
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parents[1]
VERIFY = ROOT / "verify-technitium-replication.py"
APPLY = ROOT / "apply-technitium-a-records.py"
SYNC = ROOT / "sync-dc-a-records-to-technitium.sh"


FAKE_DIG = textwrap.dedent(
    r"""
    #!/usr/bin/env python3
    import os, sys, time
    from pathlib import Path

    mode = os.environ.get("FAKE_DIG_MODE", "success")
    start_path = Path(os.environ["FAKE_DIG_START"])
    if not start_path.exists():
        start_path.write_text(str(time.time()))
    started = float(start_path.read_text())

    args = sys.argv[1:]
    server = next((a[1:] for a in args if a.startswith("@")), "")
    positional = [a for a in args if not a.startswith("@") and not a.startswith("+")]
    rtype = positional[1] if len(positional) > 1 else "A"

    primary = os.environ.get("FAKE_PRIMARY", "10.92.3.10")
    standby = os.environ.get("FAKE_STANDBY", "10.92.3.203")
    serial_p = "2026060978"
    serial_s = "2026060978"
    a_p = os.environ.get("FAKE_A_PRIMARY", "10.92.3.3")
    a_s = os.environ.get("FAKE_A_STANDBY", "10.92.3.3")

    if mode == "timeout" and server == standby:
        time.sleep(5)
        sys.exit(9)
    if mode == "lag" and server == standby and (time.time() - started) < 0.8:
        serial_s = "2026060977"
        a_s = ""
    if mode == "divergence" and server == standby:
        serial_s = "2026060975"
        a_s = "10.92.3.99"
    if mode == "equal_wrong":
        a_p = "10.92.3.99"
        a_s = "10.92.3.99"
    if mode == "invalid":
        a_p = "not-an-ip"
        a_s = "not-an-ip"
    if mode == "empty":
        a_p = ""
        a_s = ""

    if rtype == "SOA":
        serial = serial_p if server == primary else serial_s
        print(f"ns1.cloudigan.net. hostmaster.cloudigan.net. {serial} 3600 600 86400 300")
        sys.exit(0)
    answer = a_p if server == primary else a_s
    if answer:
        print(answer)
    sys.exit(0)
    """
).lstrip()


class FakeApi(BaseHTTPRequestHandler):
    add_status = "ok"
    records = []

    def log_message(self, format, *args):  # noqa: A003
        return

    def _read_form(self):
        length = int(self.headers.get("Content-Length", "0") or 0)
        raw = self.rfile.read(length).decode() if length else ""
        query = urlparse(self.path).query
        data = parse_qs(raw or query)
        return {k: v[0] for k, v in data.items()}

    def _send(self, payload):
        body = json.dumps(payload).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        self._send({"status": "ok", "response": {"records": self.records}})

    def do_POST(self):
        form = self._read_form()
        if self.add_status == "ok":
            self.records.append(
                {"name": form.get("domain", ""), "type": "A", "rData": {"ipAddress": form.get("ipAddress")}}
            )
            self._send({"status": "ok"})
        else:
            self._send({"status": "error", "errorMessage": "add failed"})


class ReplicationCheckTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)
        self.dig = self.dir / "dig"
        self.dig.write_text(FAKE_DIG, encoding="utf-8")
        self.dig.chmod(self.dig.stat().st_mode | stat.S_IEXEC)
        self.start = self.dir / "start"

    def run_verify(self, mode: str, timeout: str = "4", extra_env: dict | None = None, record: str = "ci.cloudigan.net|10.92.3.3") -> subprocess.CompletedProcess:
        env = os.environ.copy()
        env["FAKE_DIG_MODE"] = mode
        env["FAKE_DIG_START"] = str(self.start)
        env["DIG_BIN"] = str(self.dig)
        env.pop("TECHNITIUM_STANDBY_API_TOKEN", None)
        if extra_env:
            env.update(extra_env)
        return subprocess.run(
            [
                sys.executable,
                str(VERIFY),
                "--dig",
                str(self.dig),
                "--name",
                record,
                "--timeout",
                timeout,
                "--interval",
                "0.2",
                "--query-timeout",
                "1",
            ],
            check=False,
            capture_output=True,
            text=True,
            env=env,
        )

    def start_api(self, add_status: str) -> str:
        FakeApi.add_status = add_status
        FakeApi.records = []
        server = ThreadingHTTPServer(("127.0.0.1", 0), FakeApi)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.shutdown)
        self.addCleanup(server.server_close)
        host, port = server.server_address
        return f"http://{host}:{port}"

    def run_apply(self, add_status: str) -> subprocess.CompletedProcess:
        records = self.dir / "records.txt"
        added = self.dir / "added.txt"
        records.write_text("ci|10.92.3.3\n", encoding="utf-8")
        env = os.environ.copy()
        env["TECHNITIUM_API_TOKEN"] = "test-token"
        env["TECHNITIUM_URL"] = self.start_api(add_status)
        return subprocess.run(
            [sys.executable, str(APPLY), str(records), str(added)],
            check=False,
            capture_output=True,
            text=True,
            env=env,
        ), added

    def test_success(self) -> None:
        proc = self.run_verify("success")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("replication_ok", proc.stdout)
        self.assertIn("serial=2026060978", proc.stdout)

    def test_lag_then_success(self) -> None:
        proc = self.run_verify("lag", timeout="5")
        self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
        self.assertIn("replication_ok", proc.stdout)

    def test_divergence_fails_clearly(self) -> None:
        proc = self.run_verify("divergence", timeout="1")
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn("replication_drift", proc.stderr)
        self.assertIn("soa_serial", proc.stderr)
        self.assertIn("ci.cloudigan.net", proc.stderr)

    def test_timeout_fails_clearly(self) -> None:
        proc = self.run_verify("timeout", timeout="1")
        self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
        self.assertIn("replication_timeout", proc.stderr)

    def test_equal_but_wrong_fails(self) -> None:
        proc = self.run_verify("equal_wrong", timeout="1")
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn("replication_drift", proc.stderr)
        self.assertIn("intended_ip", proc.stderr)
        self.assertIn("10.92.3.3", proc.stderr)
        self.assertIn("10.92.3.99", proc.stderr)

    def test_invalid_answers_rejected(self) -> None:
        proc = self.run_verify("invalid", timeout="1")
        self.assertNotEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertTrue("invalid" in proc.stderr or "replication_drift" in proc.stderr)

    def test_empty_answers_rejected(self) -> None:
        proc = self.run_verify("empty", timeout="1")
        self.assertNotEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("replication_timeout", proc.stderr)

    def test_failed_write_returns_nonzero(self) -> None:
        proc, added = self.run_apply("error")
        self.assertNotEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("failed=1", proc.stdout)
        self.assertEqual(added.read_text(encoding="utf-8"), "")

    def test_successful_write_records_intended_ip(self) -> None:
        proc, added = self.run_apply("ok")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertEqual(added.read_text(encoding="utf-8"), "ci.cloudigan.net|10.92.3.3\n")

    def test_no_token_required_for_verify(self) -> None:
        proc = self.run_verify("success", extra_env={"TECHNITIUM_STANDBY_API_TOKEN": ""})
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertNotIn("TECHNITIUM_STANDBY_API_TOKEN", VERIFY.read_text(encoding="utf-8"))
        sync = SYNC.read_text(encoding="utf-8")
        self.assertNotIn("TECHNITIUM_STANDBY_API_TOKEN", sync)
        self.assertNotIn("zones/resync", sync)
        self.assertIn("apply-technitium-a-records.py", sync)


if __name__ == "__main__":
    unittest.main()
