#!/usr/bin/env python3
"""Linux tests for bounded Technitium replication checks."""
from __future__ import annotations

import os
import stat
import subprocess
import sys
import tempfile
import textwrap
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERIFY = ROOT / "verify-technitium-replication.py"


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
    name = positional[0] if positional else ""
    rtype = positional[1] if len(positional) > 1 else "A"

    primary = os.environ.get("FAKE_PRIMARY", "10.92.3.10")
    standby = os.environ.get("FAKE_STANDBY", "10.92.3.203")
    serial_p = "2026060978"
    serial_s = "2026060978"
    a_p = "10.92.3.3"
    a_s = "10.92.3.3"

    if mode == "timeout" and server == standby:
        time.sleep(5)
        sys.exit(9)
    if mode == "lag" and server == standby and (time.time() - started) < 0.8:
        serial_s = "2026060977"
        a_s = ""
    if mode == "divergence" and server == standby:
        serial_s = "2026060975"
        a_s = "10.92.3.99"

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


class ReplicationCheckTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)
        self.dig = self.dir / "dig"
        self.dig.write_text(FAKE_DIG, encoding="utf-8")
        self.dig.chmod(self.dig.stat().st_mode | stat.S_IEXEC)
        self.start = self.dir / "start"

    def run_verify(self, mode: str, timeout: str = "4", extra_env: dict | None = None) -> subprocess.CompletedProcess:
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
                "ci.cloudigan.net",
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

    def test_no_token_required(self) -> None:
        proc = self.run_verify("success", extra_env={"TECHNITIUM_STANDBY_API_TOKEN": ""})
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertNotIn("TECHNITIUM_STANDBY_API_TOKEN", VERIFY.read_text(encoding="utf-8"))
        sync = (ROOT / "sync-dc-a-records-to-technitium.sh").read_text(encoding="utf-8")
        self.assertNotIn("TECHNITIUM_STANDBY_API_TOKEN", sync)
        self.assertNotIn("zones/resync", sync)


if __name__ == "__main__":
    unittest.main()
