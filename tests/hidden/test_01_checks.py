"""AC2/AC3: the twelve checks flag exactly the injected fault in each archive."""
from __future__ import annotations

import unittest

from tests.hidden.support import DATA, EXPECTED, ensure_data
from searchmend import checks
from searchmend.contract import CHECK_IDS


class ChecksTests(unittest.TestCase):
    def test_expected_failed_checks_per_incident(self):
        ensure_data()
        for incident, (_area, failed_ids, _categories) in EXPECTED.items():
            with self.subTest(incident=incident):
                results = checks.run_checks(DATA / incident)
                self.assertEqual([item["id"] for item in results], CHECK_IDS)
                self.assertEqual([item["id"] for item in results if not item["passed"]], failed_ids)
                for item in results:
                    self.assertIsInstance(item["passed"], bool)
                    self.assertIsInstance(item.get("detail"), str)
                    self.assertIsInstance(item.get("evidence"), dict)

    def test_all_other_checks_pass(self):
        ensure_data()
        for incident, (_area, failed_ids, _categories) in EXPECTED.items():
            with self.subTest(incident=incident):
                results = checks.run_checks(DATA / incident)
                passed = {item["id"] for item in results if item["passed"]}
                self.assertEqual(passed, set(CHECK_IDS) - set(failed_ids))


if __name__ == "__main__":
    unittest.main()
