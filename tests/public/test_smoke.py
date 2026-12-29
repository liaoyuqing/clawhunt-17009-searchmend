"""Public smoke tests: environment and helpers only (must pass on the untouched starter)."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from searchmend.archive import entries_digest, load_manifest, load_state, parse_ts, serving_digest, sha256_text
from searchmend.contract import CHECK_IDS
from searchmend.hashing import stable_bucket
from searchmend.metrics import compute_metrics


class PublicSmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="searchmend-public-"))
        cls.data = cls.tmp / "archives"
        subprocess.run(
            [sys.executable, str(REPO_ROOT / "tools" / "gen_archives.py"), "--out", str(cls.data), "--queries", "200"],
            check=True, cwd=str(REPO_ROOT), stdout=subprocess.DEVNULL,
        )

    def test_manifest_and_state_load(self):
        manifest = load_manifest(self.data / "inc-01")
        state = load_state(self.data / "inc-01")
        self.assertEqual(manifest["incident_id"], "inc-01")
        self.assertIn("index", state)
        self.assertIn("baseline", manifest)
        with (self.data / "inc-01" / "query_logs.jsonl").open(encoding="utf-8") as fh:
            count = sum(1 for _ in fh)
        self.assertEqual(count, 200)

    def test_helpers_are_deterministic(self):
        entries = {"a": ["b", "c"], "d": ["e"]}
        self.assertEqual(entries_digest(entries), entries_digest({"d": ["e"], "a": ["b", "c"]}))
        self.assertEqual(stable_bucket("exp", "u1", "v2"), stable_bucket("exp", "u1", "v2"))
        self.assertNotEqual(stable_bucket("exp", "u1", "v2"), stable_bucket("exp", "u2", "v2"))
        self.assertEqual(serving_digest({"a": 1, "b": 2}), serving_digest({"b": 2, "a": 1}))
        self.assertEqual(len(sha256_text("x")), 64)
        parse_ts("2026-11-01T00:00:00Z")

    def test_metrics_and_contract_are_available(self):
        metrics = compute_metrics(self.data / "inc-01")
        self.assertEqual(set(metrics), {"zero_result_rate", "click_through_rate", "ndcg_at_10", "bucket_stability"})
        self.assertEqual(len(CHECK_IDS), 12)


if __name__ == "__main__":
    unittest.main()
