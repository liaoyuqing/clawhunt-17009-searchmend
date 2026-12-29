"""Shared fixtures for hidden SearchMend grading tests."""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DATA = Path(os.environ.get("SEARCHMEND_DATA", str(REPO_ROOT / ".data" / "archives"))).resolve()

EXPECTED = {
    "inc-01": ("index", ["index.publish_complete", "index.shard_checksums"], ["index_publish_incomplete"]),
    "inc-02": ("synonyms", ["synonyms.entries_match_digest"], ["synonym_table_overwritten"]),
    "inc-03": ("features", ["features.watermark_covers_window", "features.rows_point_in_time"], ["feature_backfill_delayed"]),
    "inc-04": ("ranking", ["ranking.pointer_matches_manifest", "ranking.effective_window_valid"], ["ranking_config_mismatch"]),
    "inc-05": ("buckets", ["buckets.hash_version_current", "buckets.assignments_reproducible"], ["bucket_hash_rollover"]),
    "inc-06": ("cache", ["cache.key_version_current", "cache.only_current_entries"], ["stale_cache_entries"]),
}

SEED_AUDIT_KINDS = ["baseline_frozen", "manifest_signed", "archive_created"]

_TMP_ROOT = None
_REPAIRED = {}


def ensure_data() -> Path:
    if not (DATA / "index.json").exists():
        DATA.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            [sys.executable, str(REPO_ROOT / "tools" / "gen_archives.py"), "--out", str(DATA)],
            check=True,
            cwd=str(REPO_ROOT),
        )
    return DATA


def scratch_root() -> Path:
    global _TMP_ROOT
    if _TMP_ROOT is None:
        _TMP_ROOT = Path(tempfile.mkdtemp(prefix="searchmend-hidden-"))
    return _TMP_ROOT


def fresh_copy(incident: str, label: str = "case") -> Path:
    ensure_data()
    base = Path(tempfile.mkdtemp(prefix="{}--{}--".format(label, incident), dir=str(scratch_root())))
    dst = base / incident
    shutil.copytree(DATA / incident, dst)
    return dst


def repaired(incident: str):
    """Repair one pristine archive copy once per test process; return (path, report)."""
    ensure_data()
    if incident not in _REPAIRED:
        from searchmend import repair as repair_module
        dst = fresh_copy(incident, "repaired")
        report = repair_module.repair(dst)
        _REPAIRED[incident] = (dst, report)
    return _REPAIRED[incident]


def sha256_file(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, sort_keys=True), encoding="utf-8")
