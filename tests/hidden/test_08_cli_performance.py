"""AC1/AC2: CLI interaction and generous performance budgets on the 30k-query archives."""
from __future__ import annotations

import json
import subprocess
import sys
import time
import unittest

from tests.hidden.support import DATA, REPO_ROOT, ensure_data, fresh_copy, repaired


class CliPerformanceTests(unittest.TestCase):
    def test_check_cli_reports_failure_and_json(self):
        ensure_data()
        proc = subprocess.run(
            [sys.executable, "-m", "searchmend", "check", str(DATA / "inc-04")],
            cwd=str(REPO_ROOT), capture_output=True, text=True, timeout=120,
        )
        self.assertEqual(proc.returncode, 1, proc.stderr)
        payload = json.loads(proc.stdout)
        self.assertEqual(len(payload), 12)
        self.assertIn("ranking.pointer_matches_manifest", [item["id"] for item in payload if not item["passed"]])

    def test_verify_cli_on_repaired_archive(self):
        ensure_data()
        path, _report = repaired("inc-06")
        proc = subprocess.run(
            [sys.executable, "-m", "searchmend", "verify", str(path)],
            cwd=str(REPO_ROOT), capture_output=True, text=True, timeout=120,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        payload = json.loads(proc.stdout)
        self.assertTrue(payload["healthy"])

    def test_diagnose_and_repair_within_generous_budget(self):
        ensure_data()
        from searchmend.diagnose import diagnose
        from searchmend.repair import repair
        started = time.monotonic()
        diagnose(DATA / "inc-03")
        diagnose_seconds = time.monotonic() - started
        self.assertLess(diagnose_seconds, 120.0)
        root = fresh_copy("inc-03", "perf")
        started = time.monotonic()
        report = repair(root)
        repair_seconds = time.monotonic() - started
        self.assertTrue(report["success"])
        self.assertLess(repair_seconds, 180.0)


if __name__ == "__main__":
    unittest.main()
