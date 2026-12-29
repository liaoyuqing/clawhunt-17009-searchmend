"""AC1: deterministic, offline, reproducibly generated task environment."""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests.hidden.support import DATA, EXPECTED, REPO_ROOT, ensure_data
from searchmend.contract import CHECK_IDS


class EnvironmentTests(unittest.TestCase):
    def test_six_archives_with_full_query_logs(self):
        ensure_data()
        index = json.loads((DATA / "index.json").read_text(encoding="utf-8"))
        self.assertEqual(index["queries_per_archive"], 30000)
        self.assertTrue(index["synthetic"])
        self.assertEqual([a["incident_id"] for a in index["archives"]], sorted(EXPECTED))
        for incident in EXPECTED:
            root = DATA / incident
            for name in ("manifest.json", "state.json", "query_logs.jsonl", "audit.jsonl"):
                self.assertTrue((root / name).is_file(), "{} missing in {}".format(name, incident))
            with (root / "query_logs.jsonl").open("r", encoding="utf-8") as fh:
                self.assertEqual(sum(1 for _ in fh), 30000)

    def test_generator_is_deterministic(self):
        tmp = Path(tempfile.mkdtemp(prefix="searchmend-det-"))
        digests = []
        for name in ("a", "b"):
            out = tmp / name
            subprocess.run(
                [sys.executable, str(REPO_ROOT / "tools" / "gen_archives.py"), "--out", str(out), "--queries", "400"],
                check=True, cwd=str(REPO_ROOT), stdout=subprocess.DEVNULL,
            )
            digest = hashlib.sha256()
            for path in sorted(p for p in out.rglob("*") if p.is_file()):
                digest.update(path.relative_to(out).as_posix().encode("utf-8"))
                digest.update(path.read_bytes())
            digests.append(digest.hexdigest())
        self.assertEqual(digests[0], digests[1])

    def test_twelve_contract_check_ids(self):
        self.assertEqual(len(CHECK_IDS), 12)
        self.assertEqual(len(set(CHECK_IDS)), 12)
        self.assertEqual(len({check_id.split(".")[0] for check_id in CHECK_IDS}), 6)


if __name__ == "__main__":
    unittest.main()
