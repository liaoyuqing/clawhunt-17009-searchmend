"""AC2: reference-independent grading of repair success, metrics and evidence."""
from __future__ import annotations

import unittest

from tests.hidden.support import (
    DATA, EXPECTED, SEED_AUDIT_KINDS, ensure_data, read_json, repaired, sha256_file,
)
from searchmend.archive import load_manifest, parse_ts, read_audit
from searchmend.repair import verify


class RepairTests(unittest.TestCase):
    def test_repair_restores_baseline_for_all_incidents(self):
        ensure_data()
        for incident, (_area, failed_ids, _categories) in EXPECTED.items():
            with self.subTest(incident=incident):
                path, report = repaired(incident)
                manifest = load_manifest(path)
                self.assertTrue(report["success"], report.get("error"))
                self.assertTrue(report["changed"])
                self.assertFalse(report["rolled_back"])
                self.assertEqual(report["failed_before"], failed_ids)
                self.assertEqual(report["failed_after"], [])
                self.assertTrue(all(item["passed"] for item in report["checks_after"]))
                self.assertNotEqual(report["metrics_before"], manifest["baseline"])
                self.assertEqual(report["metrics_after"], manifest["baseline"])
                self.assertEqual(len(report["checks_after"]), 12)
                state = verify(path)
                self.assertTrue(state["healthy"])
                self.assertEqual(state["metrics"], manifest["baseline"])

    def test_report_and_actions_are_timestamped(self):
        ensure_data()
        for incident in EXPECTED:
            with self.subTest(incident=incident):
                _path, report = repaired(incident)
                started = parse_ts(report["started_at"])
                finished = parse_ts(report["finished_at"])
                self.assertLessEqual(started, finished)
                self.assertTrue(report["actions"])
                for action in report["actions"]:
                    for key in ("area", "action", "detail", "timestamp"):
                        self.assertIn(key, action)
                    parse_ts(action["timestamp"])

    def test_audit_log_keeps_seed_entries_and_appends_timestamped_actions(self):
        ensure_data()
        for incident in EXPECTED:
            with self.subTest(incident=incident):
                path, report = repaired(incident)
                entries = read_audit(path)
                self.assertGreaterEqual(len(entries), 3 + len(report["actions"]))
                self.assertEqual([e["kind"] for e in entries[:3]], SEED_AUDIT_KINDS)
                seeded = read_audit(DATA / incident)
                self.assertEqual(entries[:3], seeded[:3])
                for entry in entries:
                    parse_ts(entry["ts"])
                self.assertIn("action", {e["kind"] for e in entries[3:]})

    def test_query_log_and_manifest_are_not_rewritten(self):
        ensure_data()
        for incident in EXPECTED:
            with self.subTest(incident=incident):
                path, _report = repaired(incident)
                for name in ("query_logs.jsonl", "manifest.json"):
                    self.assertEqual(sha256_file(path / name), sha256_file(DATA / incident / name))


if __name__ == "__main__":
    unittest.main()
