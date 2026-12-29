"""AC2: faulty recoveries are detected and rolled back."""
from __future__ import annotations

import unittest

from tests.hidden.support import DATA, ensure_data, fresh_copy, read_json
from searchmend import repair
from searchmend.archive import load_state, parse_ts, read_audit, serving_digest
from searchmend.archive import save_state as archive_save_state


class TrapTests(unittest.TestCase):
    def _rewrite(self, root, mutate):
        state = load_state(root)
        mutate(state)
        # use the library writer so trap setup stays byte-valid
        archive_save_state(root, state)

    def test_invalid_ranking_target_is_rejected_without_changes(self):
        ensure_data()
        root = fresh_copy("inc-04", "trap-ranking")
        manifest = read_json(root / "manifest.json")
        target = manifest["approved"]["ranking"]["version"]

        def break_target(state):
            record = state["ranking"]["versions"][target]
            record["effective_to"] = manifest["window"]["start"]
            record["effective_from"] = manifest["window"]["end"]

        self._rewrite(root, break_target)
        before = serving_digest(load_state(root))
        report = repair.repair(root)
        self.assertFalse(report["success"])
        self.assertTrue(report["rolled_back"])
        self.assertFalse(report["changed"])
        self.assertEqual(serving_digest(load_state(root)), before)
        self.assertTrue(report["failed_after"])
        rollback_entries = [e for e in read_audit(root) if e.get("kind") == "rollback"]
        self.assertTrue(rollback_entries)
        parse_ts(rollback_entries[-1]["ts"])
        self.assertEqual(report["actions"][-1]["area"], "rollback")
        parse_ts(report["finished_at"])

    def test_index_without_verified_version_is_rejected(self):
        ensure_data()
        root = fresh_copy("inc-01", "trap-index")

        def break_index(state):
            for record in state["index"]["versions"].values():
                record["publish_complete"] = False

        self._rewrite(root, break_index)
        before = serving_digest(load_state(root))
        report = repair.repair(root)
        self.assertFalse(report["success"])
        self.assertTrue(report["rolled_back"])
        self.assertEqual(serving_digest(load_state(root)), before)
        self.assertTrue(report["failed_after"])

    def test_explicit_rollback_restores_snapshot(self):
        ensure_data()
        root = fresh_copy("inc-01", "rollback")
        before = serving_digest(load_state(root))
        report = repair.repair(root)
        self.assertTrue(report["success"])
        self.assertTrue(repair.verify(root)["healthy"])
        result = repair.rollback(root, report)
        self.assertTrue(result["rolled_back"])
        self.assertEqual(result["state_digest"], before)
        self.assertEqual(serving_digest(load_state(root)), before)
        self.assertFalse(repair.verify(root)["healthy"])
        self.assertIn("rollback", {e["kind"] for e in read_audit(root)})

    def test_dry_run_does_not_write(self):
        ensure_data()
        root = fresh_copy("inc-04", "dry-run")
        before_state = (root / "state.json").read_bytes()
        before_audit = (root / "audit.jsonl").read_bytes()
        before_digest = serving_digest(load_state(root))
        report = repair.repair(root, dry_run=True)
        self.assertTrue(report["success"])
        self.assertFalse(report["changed"])
        self.assertEqual(serving_digest(load_state(root)), before_digest)
        self.assertEqual((root / "state.json").read_bytes(), before_state)
        self.assertEqual((root / "audit.jsonl").read_bytes(), before_audit)
        self.assertTrue(report["actions"])
        self.assertNotEqual(report["actions"][0]["area"], "none")
        self.assertFalse((root / ".snapshots").exists())


if __name__ == "__main__":
    unittest.main()
