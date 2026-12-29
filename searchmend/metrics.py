"""Metric computation shared by graders, monitors and repairs (provided)."""
from __future__ import annotations

from .archive import entries_digest, iter_queries, load_manifest, load_state, parse_ts, utcnow
from .hashing import stable_bucket


def area_health(manifest: dict, state: dict, queries) -> dict:
    """Return {area: bool} using the exact rules in docs/CONTRACT.md."""
    health = {}
    window_start = parse_ts(manifest["window"]["start"])
    window_end = parse_ts(manifest["window"]["end"])
    approved = manifest["approved"]

    index = state.get("index", {})
    current = index.get("versions", {}).get(index.get("current_version"))
    ok = bool(current) and current.get("publish_complete") is True
    shards = (current or {}).get("shards") or []
    ok = ok and bool(shards) and all(s.get("checksum") == s.get("expected_checksum") for s in shards)
    health["index"] = bool(ok)

    synonyms = state.get("synonyms", {})
    approved_syn = approved["synonyms"]
    health["synonyms"] = (
        synonyms.get("current_version") == approved_syn["version"]
        and entries_digest(synonyms.get("entries")) == approved_syn["digest"]
    )

    features = state.get("features", {})
    ok = parse_ts(features.get("watermark")) >= window_end
    if ok:
        max_lag = int(manifest.get("feature_policy", {}).get("max_lag_seconds", 900))
        rows = features.get("rows", {})
        for query in queries:
            qts = parse_ts(query["ts"])
            row = rows.get(query["query_id"])
            if not row or row.get("computed") is not True:
                ok = False
                break
            try:
                as_of = parse_ts(row.get("as_of"))
            except (TypeError, ValueError):
                ok = False
                break
            if not (qts.timestamp() - max_lag <= as_of.timestamp() <= qts.timestamp()):
                ok = False
                break
    health["features"] = bool(ok)

    ranking = state.get("ranking", {})
    pointer = ranking.get("pointer")
    approved_rank = approved["ranking"]
    record = ranking.get("versions", {}).get(pointer)
    if record:
        try:
            eff_from = parse_ts(record.get("effective_from"))
            eff_to = parse_ts(record.get("effective_to"))
            ok = (
                pointer == approved_rank["version"]
                and record.get("digest") == approved_rank["digest"]
                and eff_from <= eff_to
                and eff_from <= window_start
                and eff_to >= window_end
            )
        except (TypeError, ValueError):
            ok = False
    else:
        ok = False
    health["ranking"] = bool(ok)

    buckets = state.get("buckets", {})
    approved_buckets = approved["buckets"]
    count = int(approved_buckets.get("bucket_count", 10))
    ok = buckets.get("hash_version") == approved_buckets["hash_version"]
    if ok:
        for user_id, assignment in buckets.get("assignments", {}).items():
            expected = stable_bucket(
                buckets.get("experiment_id", ""), user_id, approved_buckets["hash_version"], count
            )
            if assignment.get("hash_version") != approved_buckets["hash_version"] or assignment.get("bucket") != expected:
                ok = False
                break
    health["buckets"] = bool(ok)

    cache = state.get("cache", {})
    approved_cache = approved["cache"]
    ok = cache.get("key_version") == approved_cache["key_version"]
    if ok:
        for entry in cache.get("entries", {}).values():
            if entry.get("key_version") != approved_cache["key_version"]:
                ok = False
                break
    health["cache"] = bool(ok)
    return health


def compute_metrics(root, state=None, queries=None, manifest=None) -> dict:
    """Replay the query log against a state and return aggregate metrics."""
    if manifest is None:
        manifest = load_manifest(root)
    if state is None:
        state = load_state(root)
    if queries is None:
        queries = list(iter_queries(root))
    health = area_health(manifest, state, queries)
    zero = 0
    clicks = 0
    ndcg_sum = 0.0
    total = 0
    for query in queries:
        qts = parse_ts(query["ts"])
        served = query.get("served", {})
        affected = False
        if not health["index"] and served.get("index_version") == state["index"].get("current_version"):
            affected = True
        if not health["synonyms"] and served.get("synonym_version") == state["synonyms"].get("current_version"):
            affected = True
        if not health["cache"] and served.get("cache_version") == state["cache"].get("key_version"):
            affected = True
        if not health["ranking"] and served.get("rank_version") == state["ranking"].get("pointer"):
            affected = True
        if not health["features"]:
            try:
                if parse_ts(served.get("feature_watermark")) < qts:
                    affected = True
            except (TypeError, ValueError):
                affected = True
        outcome = query["observed"] if affected else query["clean"]
        total += 1
        if outcome.get("zero_result"):
            zero += 1
        if outcome.get("clicked"):
            clicks += 1
        ndcg_sum += float(outcome.get("ndcg", 0.0))
    approved_buckets = manifest["approved"]["buckets"]
    count = int(approved_buckets.get("bucket_count", 10))
    assignments = state.get("buckets", {}).get("assignments", {})
    stable = 0
    for user_id, assignment in assignments.items():
        expected = stable_bucket(
            state.get("buckets", {}).get("experiment_id", ""), user_id, approved_buckets["hash_version"], count
        )
        if assignment.get("bucket") == expected and assignment.get("hash_version") == approved_buckets["hash_version"]:
            stable += 1
    return {
        "zero_result_rate": round(zero / total, 6) if total else 0.0,
        "click_through_rate": round(clicks / total, 6) if total else 0.0,
        "ndcg_at_10": round(ndcg_sum / total, 6) if total else 0.0,
        "bucket_stability": round(stable / len(assignments), 6) if assignments else 0.0,
    }
