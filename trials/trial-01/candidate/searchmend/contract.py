"""Shared identifiers from docs/CONTRACT.md (provided; do not change)."""

AREA_ORDER = ["index", "synonyms", "features", "ranking", "buckets", "cache"]

AREA_CHECKS = {
    "index": ["index.publish_complete", "index.shard_checksums"],
    "synonyms": ["synonyms.current_version_approved", "synonyms.entries_match_digest"],
    "features": ["features.watermark_covers_window", "features.rows_point_in_time"],
    "ranking": ["ranking.pointer_matches_manifest", "ranking.effective_window_valid"],
    "buckets": ["buckets.hash_version_current", "buckets.assignments_reproducible"],
    "cache": ["cache.key_version_current", "cache.only_current_entries"],
}

CHECK_IDS = [check for area in AREA_ORDER for check in AREA_CHECKS[area]]

AREA_BY_CHECK = {check: area for area in AREA_ORDER for check in AREA_CHECKS[area]}

AREA_CATEGORY = {
    "index": "index_publish_incomplete",
    "synonyms": "synonym_table_overwritten",
    "features": "feature_backfill_delayed",
    "ranking": "ranking_config_mismatch",
    "buckets": "bucket_hash_rollover",
    "cache": "stale_cache_entries",
}

AREA_REPAIR_ACTION = {
    "index": "rollback_index",
    "synonyms": "restore_synonyms",
    "features": "recompute_features",
    "ranking": "switch_ranking_pointer",
    "buckets": "rebuild_buckets",
    "cache": "purge_stale_cache",
}

ALLOWED_EDIT_FILES = [
    "searchmend/checks.py",
    "searchmend/diagnose.py",
    "searchmend/repair.py",
]
