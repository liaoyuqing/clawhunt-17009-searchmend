"""AC2: detailed assertions on each repair action and preservation boundaries."""
from __future__ import annotations

import unittest

from tests.hidden.support import DATA, ensure_data, read_json, repaired
from searchmend.archive import entries_digest, iter_queries, load_manifest, load_state, parse_ts, read_audit, serving_digest
from searchmend.hashing import stable_bucket


class RepairActionTests(unittest.TestCase):
    def test_index_rolls_back_to_highest_verified_version(self):
        ensure_data()
        path, _report = repaired("inc-01")
        state = load_state(path)
        self.assertEqual(state["index"]["current_version"], "idx-v3")
        self.assertEqual(set(state["index"]["versions"]), {"idx-v2", "idx-v3", "idx-v4", "idx-v5"})

    def test_synonyms_restored_and_audit_preserved(self):
        ensure_data()
        path, _report = repaired("inc-02")
        manifest = load_manifest(path)
        state = load_state(path)
        self.assertEqual(state["synonyms"]["current_version"], manifest["approved"]["synonyms"]["version"])
        self.assertEqual(entries_digest(state["synonyms"]["entries"]), manifest["approved"]["synonyms"]["digest"])
        self.assertEqual(len(state["synonyms"]["history"]), 2)
        seeded = read_audit(DATA / "inc-02")
        entries = read_audit(path)
        self.assertEqual(entries[: len(seeded)], seeded)

    def test_features_point_in_time_and_untouched_rows(self):
        ensure_data()
        path, _report = repaired("inc-03")
        manifest = load_manifest(path)
        pristine = load_state(DATA / "inc-03")
        state = load_state(path)
        self.assertEqual(state["features"]["watermark"], manifest["window"]["end"])
        old_rows = pristine["features"]["rows"]
        new_rows = state["features"]["rows"]
        self.assertEqual(len(new_rows), 30000)
        for query in iter_queries(path):
            qts = parse_ts(query["ts"])
            row = new_rows[query["query_id"]]
            as_of = parse_ts(row["as_of"])
            self.assertTrue(qts.timestamp() - 900 <= as_of.timestamp() <= qts.timestamp())
            if query["query_id"] in old_rows:
                self.assertEqual(row, old_rows[query["query_id"]])
        self.assertGreater(len(new_rows), len(old_rows))

    def test_ranking_pointer_switches_and_keeps_versions(self):
        ensure_data()
        path, _report = repaired("inc-04")
        manifest = load_manifest(path)
        state = load_state(path)
        self.assertEqual(state["ranking"]["pointer"], manifest["approved"]["ranking"]["version"])
        self.assertEqual(set(state["ranking"]["versions"]), {"rank-v5", "rank-v6", "rank-v7"})

    def test_buckets_rebuilt_with_stable_hash(self):
        ensure_data()
        path, _report = repaired("inc-05")
        manifest = load_manifest(path)
        state = load_state(path)
        buckets = state["buckets"]
        approved = manifest["approved"]["buckets"]
        self.assertEqual(buckets["hash_version"], approved["hash_version"])
        self.assertEqual(buckets["experiment_id"], "exp-searchmend-01")
        self.assertEqual(len(buckets["assignments"]), 2000)
        for user_id, assignment in buckets["assignments"].items():
            self.assertEqual(assignment["hash_version"], approved["hash_version"])
            self.assertEqual(assignment["bucket"], stable_bucket("exp-searchmend-01", user_id, approved["hash_version"], 10))

    def test_cache_keeps_current_version_entries(self):
        ensure_data()
        path, _report = repaired("inc-06")
        manifest = load_manifest(path)
        pristine = load_state(DATA / "inc-06")
        state = load_state(path)
        target = manifest["approved"]["cache"]["key_version"]
        self.assertEqual(state["cache"]["key_version"], target)
        expected = {k: v for k, v in pristine["cache"]["entries"].items() if v["key_version"] == target and k.endswith("|" + target)}
        self.assertGreaterEqual(len(expected), 1000)
        self.assertEqual(state["cache"]["entries"], expected)
        for key, value in state["cache"]["entries"].items():
            self.assertEqual(value["key_version"], target)
            self.assertTrue(key.endswith("|" + target))

    def test_snapshot_contains_pre_repair_state(self):
        ensure_data()
        for incident in ("inc-01", "inc-03", "inc-06"):
            with self.subTest(incident=incident):
                path, report = repaired(incident)
                snapshot = read_json(path / report["snapshot"])
                pristine = load_state(DATA / incident)
                self.assertEqual(serving_digest(snapshot), serving_digest(pristine))


if __name__ == "__main__":
    unittest.main()
