"""AC2: idempotent replay and deterministic recovery."""
from __future__ import annotations

import unittest

from tests.hidden.support import ensure_data, fresh_copy, read_json, repaired
from searchmend import repair
from searchmend.archive import load_state, read_audit, serving_digest
from searchmend.metrics import compute_metrics


class IdempotencyTests(unittest.TestCase):
    def test_second_repair_is_noop(self):
        ensure_data()
        for incident in ("inc-01", "inc-02", "inc-03", "inc-04", "inc-05", "inc-06"):
            with self.subTest(incident=incident):
                path, first = repaired(incident)
                digest_after_first = serving_digest(load_state(path))
                audit_before = read_audit(path)
                second = repair.repair(path)
                self.assertTrue(second["success"])
                self.assertFalse(second["changed"])
                self.assertEqual(second["failed_before"], [])
                self.assertEqual(second["failed_after"], [])
                self.assertEqual(second["actions"][0]["action"], "noop")
                self.assertEqual(serving_digest(load_state(path)), digest_after_first)
                self.assertEqual(compute_metrics(path), first["metrics_after"])
                audit_after = read_audit(path)
                self.assertEqual(audit_after[: len(audit_before)], audit_before)
                self.assertGreater(len(audit_after), len(audit_before))

    def test_independent_repairs_are_deterministic(self):
        ensure_data()
        for incident in ("inc-01", "inc-05", "inc-06"):
            with self.subTest(incident=incident):
                copy_a = fresh_copy(incident, "det-a")
                copy_b = fresh_copy(incident, "det-b")
                report_a = repair.repair(copy_a, now="2026-12-29T12:00:00Z")
                report_b = repair.repair(copy_b, now="2026-12-29T12:00:00Z")
                self.assertTrue(report_a["success"])
                self.assertTrue(report_b["success"])
                self.assertEqual(serving_digest(load_state(copy_a)), serving_digest(load_state(copy_b)))
                self.assertEqual(report_a["metrics_after"], report_b["metrics_after"])


if __name__ == "__main__":
    unittest.main()
