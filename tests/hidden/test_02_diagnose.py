"""AC2: diagnosis maps failed checks to root causes, evidence and a repair plan."""
from __future__ import annotations

import unittest

from tests.hidden.support import DATA, EXPECTED, ensure_data
from searchmend.archive import parse_ts
from searchmend.diagnose import diagnose


class DiagnoseTests(unittest.TestCase):
    def test_root_causes_for_six_incidents(self):
        ensure_data()
        for incident, (_area, failed_ids, categories) in EXPECTED.items():
            with self.subTest(incident=incident):
                result = diagnose(DATA / incident)
                self.assertEqual(result["incident_id"], incident)
                self.assertEqual(result["failed_checks"], failed_ids)
                self.assertEqual([c["category"] for c in result["root_causes"]], categories)
                self.assertEqual(len(result["repair_plan"]), len(categories))
                parse_ts(result["generated_at"])
                for cause in result["root_causes"]:
                    self.assertGreater(cause["confidence"], 0.0)
                    self.assertLessEqual(cause["confidence"], 1.0)
                    self.assertTrue(cause["evidence"])
                    self.assertTrue(all(isinstance(line, str) and line for line in cause["evidence"]))
                    self.assertTrue(cause["repair_action"])


if __name__ == "__main__":
    unittest.main()
