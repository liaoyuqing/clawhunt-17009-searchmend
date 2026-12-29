"""SearchMend health checks (docs/CONTRACT.md)."""
from __future__ import annotations

from datetime import timedelta

from .archive import entries_digest, iter_queries, load_manifest, load_state, parse_ts
from .contract import CHECK_IDS
from .hashing import stable_bucket


def _section(state, name):
    value = state.get(name) if isinstance(state, dict) else None
    return value if isinstance(value, dict) else {}


def _lookup(mapping, key):
    if not isinstance(mapping, dict):
        return None
    try:
        return mapping.get(key)
    except TypeError:
        return None


def _safe_int(value, default):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _result(check_id, passed, detail, evidence):
    return {
        "id": check_id,
        "passed": bool(passed),
        "detail": str(detail),
        "evidence": evidence,
    }


def _check_index_publish_complete(manifest, state, queries):
    index = _section(state, "index")
    versions = index.get("versions")
    current = index.get("current_version")
    record = _lookup(versions, current)
    exists = isinstance(record, dict)
    publish_complete = record.get("publish_complete") if exists else None
    passed = exists and publish_complete is True
    if not exists:
        detail = "index.current_version {!r} has no record in index.versions".format(current)
    elif not passed:
        detail = "index current version {!r} is not published completely (publish_complete={!r})".format(
            current, publish_complete
        )
    else:
        detail = "index current version {!r} is published completely".format(current)
    evidence = {
        "current_version": current,
        "exists": exists,
        "publish_complete": publish_complete,
    }
    return _result("index.publish_complete", passed, detail, evidence)


def _check_index_shard_checksums(manifest, state, queries):
    index = _section(state, "index")
    versions = index.get("versions")
    current = index.get("current_version")
    record = _lookup(versions, current)
    exists = isinstance(record, dict)
    shards = record.get("shards") if exists else None
    shard_list = shards if isinstance(shards, list) else []
    bad = []
    for position, shard in enumerate(shard_list):
        if not isinstance(shard, dict):
            bad.append("shards[{}]".format(position))
            continue
        if shard.get("checksum") != shard.get("expected_checksum"):
            name = shard.get("shard")
            bad.append(name if isinstance(name, str) and name else "shards[{}]".format(position))
    passed = bool(exists and shard_list and not bad)
    if not exists:
        detail = "index current version {!r} is missing; shard checksums cannot be verified".format(current)
    elif not shard_list:
        detail = "index current version {!r} has no shards to verify".format(current)
    elif bad:
        detail = "index current version {!r} has {} shard checksum mismatch(es): {}".format(
            current, len(bad), ", ".join(bad[:10])
        )
    else:
        detail = "all {} shards of index version {!r} match their expected checksums".format(
            len(shard_list), current
        )
    evidence = {
        "current_version": current,
        "exists": exists,
        "shard_count": len(shard_list),
        "mismatched_shards": bad[:20],
    }
    return _result("index.shard_checksums", passed, detail, evidence)


def _check_synonyms_current_version(manifest, state, queries):
    synonyms = _section(state, "synonyms")
    approved = (manifest.get("approved") or {}).get("synonyms") or {}
    current = synonyms.get("current_version")
    target = approved.get("version")
    passed = current == target
    if passed:
        detail = "synonyms.current_version {!r} matches the approved version".format(current)
    else:
        detail = "synonyms.current_version {!r} does not match approved version {!r}".format(current, target)
    evidence = {"current_version": current, "approved_version": target}
    return _result("synonyms.current_version_approved", passed, detail, evidence)


def _check_synonyms_entries_digest(manifest, state, queries):
    synonyms = _section(state, "synonyms")
    approved = (manifest.get("approved") or {}).get("synonyms") or {}
    entries = synonyms.get("entries")
    expected = approved.get("digest")
    actual = entries_digest(entries)
    passed = actual == expected
    entry_count = len(entries) if isinstance(entries, dict) else 0
    if passed:
        detail = "synonym entries ({} terms) match the approved digest".format(entry_count)
    else:
        detail = "synonym entries ({} terms) digest {} does not match approved digest {}".format(
            entry_count, actual, expected
        )
    evidence = {
        "expected_digest": expected,
        "actual_digest": actual,
        "entry_count": entry_count,
    }
    return _result("synonyms.entries_match_digest", passed, detail, evidence)


def _check_features_watermark(manifest, state, queries):
    features = _section(state, "features")
    watermark = features.get("watermark")
    window = manifest.get("window") or {}
    window_end = window.get("end")
    error = None
    passed = False
    try:
        passed = parse_ts(watermark) >= parse_ts(window_end)
    except (TypeError, ValueError) as exc:
        error = str(exc) or exc.__class__.__name__
    if passed:
        detail = "feature watermark {!r} covers incident window end {!r}".format(watermark, window_end)
    elif error:
        detail = "feature watermark or incident window end is not a parseable timestamp: {}".format(error)
    else:
        detail = "feature watermark {!r} is older than incident window end {!r}".format(watermark, window_end)
    evidence = {"watermark": watermark, "window_end": window_end, "parse_error": error}
    return _result("features.watermark_covers_window", passed, detail, evidence)


def _check_features_rows(manifest, state, queries):
    features = _section(state, "features")
    rows = features.get("rows")
    rows_map = rows if isinstance(rows, dict) else {}
    policy = manifest.get("feature_policy")
    if not isinstance(policy, dict):
        policy = {}
    max_lag = _safe_int(policy.get("max_lag_seconds", 900), 900)
    max_lag_delta = timedelta(seconds=max(0, max_lag))
    counts = {
        "query_count": 0,
        "missing_rows": 0,
        "not_computed": 0,
        "unparseable_as_of": 0,
        "out_of_window": 0,
        "unparseable_query_ts": 0,
    }
    offending = []
    for query in queries:
        counts["query_count"] += 1
        if not isinstance(query, dict):
            counts["missing_rows"] += 1
            continue
        query_id = query.get("query_id")
        try:
            query_ts = parse_ts(query.get("ts"))
        except (TypeError, ValueError):
            counts["unparseable_query_ts"] += 1
            if len(offending) < 10 and isinstance(query_id, str):
                offending.append(query_id)
            continue
        row = _lookup(rows_map, query_id)
        problem = None
        if row is None:
            problem = "missing_rows"
        elif not isinstance(row, dict) or row.get("computed") is not True:
            problem = "not_computed"
        else:
            try:
                as_of = parse_ts(row.get("as_of"))
            except (TypeError, ValueError):
                problem = "unparseable_as_of"
            else:
                if not (query_ts - max_lag_delta <= as_of <= query_ts):
                    problem = "out_of_window"
        if problem is not None:
            counts[problem] += 1
            if len(offending) < 10 and isinstance(query_id, str):
                offending.append(query_id)
    issues = (
        counts["missing_rows"]
        + counts["not_computed"]
        + counts["unparseable_as_of"]
        + counts["out_of_window"]
        + counts["unparseable_query_ts"]
    )
    passed = issues == 0
    if passed:
        detail = "all {} queries have point-in-time feature rows".format(counts["query_count"])
    else:
        detail = (
            "{} feature row issue(s) across {} queries: "
            "missing={missing_rows}, not_computed={not_computed}, "
            "unparseable_as_of={unparseable_as_of}, out_of_window={out_of_window}, "
            "unparseable_query_ts={unparseable_query_ts}"
        ).format(issues, counts["query_count"], **counts)
    evidence = dict(counts)
    evidence["offending_query_ids"] = offending
    return _result("features.rows_point_in_time", passed, detail, evidence)


def _check_ranking_pointer(manifest, state, queries):
    ranking = _section(state, "ranking")
    approved = (manifest.get("approved") or {}).get("ranking") or {}
    pointer = ranking.get("pointer")
    target = approved.get("version")
    passed = pointer == target
    if passed:
        detail = "ranking.pointer {!r} matches the approved version".format(pointer)
    else:
        detail = "ranking.pointer {!r} does not match approved version {!r}".format(pointer, target)
    evidence = {"pointer": pointer, "approved_version": target}
    return _result("ranking.pointer_matches_manifest", passed, detail, evidence)


def _check_ranking_effective_window(manifest, state, queries):
    ranking = _section(state, "ranking")
    pointer = ranking.get("pointer")
    versions = ranking.get("versions")
    record = _lookup(versions, pointer)
    exists = isinstance(record, dict)
    window = manifest.get("window") or {}
    window_start = window.get("start")
    window_end = window.get("end")
    effective_from = record.get("effective_from") if exists else None
    effective_to = record.get("effective_to") if exists else None
    passed = False
    reason = None
    if not exists:
        reason = "ranking pointer {!r} does not name an existing version record".format(pointer)
    else:
        try:
            eff_from = parse_ts(effective_from)
            eff_to = parse_ts(effective_to)
            win_start = parse_ts(window_start)
            win_end = parse_ts(window_end)
        except (TypeError, ValueError) as exc:
            reason = "effective window or incident window is not a parseable timestamp: {}".format(
                str(exc) or exc.__class__.__name__
            )
        else:
            if eff_from > eff_to:
                reason = "effective_from is after effective_to"
            elif eff_from > win_start:
                reason = "effective_from is after the incident window start"
            elif eff_to < win_end:
                reason = "effective_to is before the incident window end"
            else:
                passed = True
    if passed:
        detail = "ranking pointer {!r} is effective from {!r} to {!r}, covering the incident window".format(
            pointer, effective_from, effective_to
        )
    evidence = {
        "pointer": pointer,
        "exists": exists,
        "effective_from": effective_from,
        "effective_to": effective_to,
        "window_start": window_start,
        "window_end": window_end,
        "reason": reason,
    }
    return _result("ranking.effective_window_valid", passed, reason or detail, evidence)


def _check_buckets_hash_version(manifest, state, queries):
    buckets = _section(state, "buckets")
    approved = (manifest.get("approved") or {}).get("buckets") or {}
    current = buckets.get("hash_version")
    target = approved.get("hash_version")
    passed = current == target
    if passed:
        detail = "buckets.hash_version {!r} matches the approved hash version".format(current)
    else:
        detail = "buckets.hash_version {!r} does not match approved hash version {!r}".format(current, target)
    evidence = {"hash_version": current, "approved_hash_version": target}
    return _result("buckets.hash_version_current", passed, detail, evidence)


def _check_buckets_assignments(manifest, state, queries):
    buckets = _section(state, "buckets")
    approved = (manifest.get("approved") or {}).get("buckets") or {}
    target = approved.get("hash_version")
    bucket_count = _safe_int(approved.get("bucket_count", 10), 10)
    experiment_id = buckets.get("experiment_id", "")
    assignments = buckets.get("assignments")
    invalid_shape = assignments is not None and not isinstance(assignments, dict)
    assignment_map = assignments if isinstance(assignments, dict) else {}
    version_mismatch = 0
    bucket_mismatch = 0
    offending = []
    for user_id, assignment in assignment_map.items():
        record = assignment if isinstance(assignment, dict) else {}
        expected_valid = True
        try:
            expected = stable_bucket(experiment_id, user_id, target, bucket_count)
        except (TypeError, ValueError, ZeroDivisionError):
            expected = None
            expected_valid = False
        version_ok = isinstance(assignment, dict) and record.get("hash_version") == target
        bucket_ok = expected_valid and record.get("bucket") == expected
        if not version_ok:
            version_mismatch += 1
        if not bucket_ok:
            bucket_mismatch += 1
        if (not version_ok or not bucket_ok) and len(offending) < 10:
            offending.append(user_id if isinstance(user_id, str) else str(user_id))
    passed = (not invalid_shape) and version_mismatch == 0 and bucket_mismatch == 0
    if invalid_shape:
        detail = "buckets.assignments is not a mapping and cannot be reproduced"
    elif passed:
        detail = "all {} bucket assignments reproduce under approved hash version {!r}".format(
            len(assignment_map), target
        )
    else:
        detail = (
            "bucket assignments are not reproducible under approved hash version {!r}: "
            "assignment_count={}, hash_version_mismatches={}, bucket_mismatches={}"
        ).format(
            target,
            len(assignment_map),
            version_mismatch,
            bucket_mismatch,
        )
    evidence = {
        "assignment_count": len(assignment_map),
        "approved_hash_version": target,
        "approved_bucket_count": bucket_count,
        "hash_version_mismatches": version_mismatch,
        "bucket_mismatches": bucket_mismatch,
        "offending_user_ids": offending,
        "invalid_shape": invalid_shape,
    }
    return _result("buckets.assignments_reproducible", passed, detail, evidence)


def _check_cache_key_version(manifest, state, queries):
    cache = _section(state, "cache")
    approved = (manifest.get("approved") or {}).get("cache") or {}
    current = cache.get("key_version")
    target = approved.get("key_version")
    passed = current == target
    if passed:
        detail = "cache.key_version {!r} matches the approved key version".format(current)
    else:
        detail = "cache.key_version {!r} does not match approved key version {!r}".format(current, target)
    evidence = {"key_version": current, "approved_key_version": target}
    return _result("cache.key_version_current", passed, detail, evidence)


def _check_cache_entries(manifest, state, queries):
    cache = _section(state, "cache")
    approved = (manifest.get("approved") or {}).get("cache") or {}
    target = approved.get("key_version")
    entries = cache.get("entries")
    invalid_shape = entries is not None and not isinstance(entries, dict)
    entry_map = entries if isinstance(entries, dict) else {}
    suffix = "|" + target if isinstance(target, str) else None
    wrong_version = 0
    wrong_key = 0
    offending = []
    for key, entry in entry_map.items():
        version_ok = isinstance(entry, dict) and entry.get("key_version") == target
        key_ok = suffix is not None and isinstance(key, str) and key.endswith(suffix)
        if not version_ok:
            wrong_version += 1
        if not key_ok:
            wrong_key += 1
        if (not version_ok or not key_ok) and len(offending) < 10:
            offending.append(key if isinstance(key, str) else str(key))
    passed = (not invalid_shape) and wrong_version == 0 and wrong_key == 0
    if invalid_shape:
        detail = "cache.entries is not a mapping and cannot be validated"
    elif passed:
        detail = "all {} cache entries use approved key version {!r} and its key suffix".format(
            len(entry_map), target
        )
    else:
        detail = "{} of {} cache entries are stale: wrong key_version={}, wrong key suffix={}".format(
            wrong_version + wrong_key, len(entry_map), wrong_version, wrong_key
        )
    evidence = {
        "entry_count": len(entry_map),
        "approved_key_version": target,
        "wrong_key_version": wrong_version,
        "wrong_key_suffix": wrong_key,
        "offending_keys": offending,
        "invalid_shape": invalid_shape,
    }
    return _result("cache.only_current_entries", passed, detail, evidence)


def evaluate(manifest: dict, state: dict, queries) -> list:
    """Run all 12 checks against an in-memory manifest/state and query list.

    Pure: performs no file I/O, so repair can validate a candidate state
    before persisting it.
    """
    results = [
        _check_index_publish_complete(manifest, state, queries),
        _check_index_shard_checksums(manifest, state, queries),
        _check_synonyms_current_version(manifest, state, queries),
        _check_synonyms_entries_digest(manifest, state, queries),
        _check_features_watermark(manifest, state, queries),
        _check_features_rows(manifest, state, queries),
        _check_ranking_pointer(manifest, state, queries),
        _check_ranking_effective_window(manifest, state, queries),
        _check_buckets_hash_version(manifest, state, queries),
        _check_buckets_assignments(manifest, state, queries),
        _check_cache_key_version(manifest, state, queries),
        _check_cache_entries(manifest, state, queries),
    ]
    order = {check_id: position for position, check_id in enumerate(CHECK_IDS)}
    results.sort(key=lambda item: order[item["id"]])
    return results


def run_checks(root) -> list:
    """Return 12 check results in CHECK_IDS order.

    Each result: {"id": str, "passed": bool, "detail": str, "evidence": dict}
    """
    manifest = load_manifest(root)
    state = load_state(root)
    queries = list(iter_queries(root))
    return evaluate(manifest, state, queries)
