#!/usr/bin/env python3
"""Deterministically generate the six synthetic SearchMend incident archives.

All data is synthetic. The generator uses only the Python standard library and
a fixed seed per incident, so re-running it produces byte-identical archives.
"""
from __future__ import annotations

import argparse
import json
import random
import shutil
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from searchmend.archive import (  # noqa: E402
    canonical_json,
    entries_digest,
    floor_seconds,
    iso,
    parse_ts,
    sha256_text,
)
from searchmend.hashing import stable_bucket  # noqa: E402

GENERATOR_VERSION = "1.0.0"
DEFAULT_QUERIES = 30000
WINDOW_SECONDS = 6 * 3600
INCIDENTS = [
    ("inc-01", "索引发布半成品导致零结果激增", 101),
    ("inc-02", "同义词表被覆盖导致召回与点击下降", 102),
    ("inc-03", "特征回填延迟导致排序退化", 103),
    ("inc-04", "排序配置指针错配导致排序退化", 104),
    ("inc-05", "分桶哈希换代导致实验效果不可比", 105),
    ("inc-06", "缓存键版本滞后导致零结果激增", 106),
]
VOCAB = [
    "wireless", "headphones", "running", "shoes", "coffee", "grinder", "laptop", "stand",
    "usb", "charger", "camera", "tripod", "kitchen", "knife", "garden", "hose",
    "office", "chair", "desk", "lamp", "gaming", "mouse", "keyboard", "monitor",
    "travel", "backpack", "suitcase", "phone", "case", "screen", "protector", "battery",
    "smart", "watch", "fitness", "band", "bluetooth", "speaker", "water", "bottle",
]


def build_synonym_entries(seed: int) -> dict:
    rng = random.Random(seed)
    entries = {}
    for index, word in enumerate(VOCAB):
        count = 2 + (rng.randrange(2))
        syns = sorted({VOCAB[(index + 7 * step + seed) % len(VOCAB)] for step in range(1, count + 1)})
        entries[word] = syns
    return entries


def compute_baseline(queries: list) -> dict:
    total = len(queries)
    zero = sum(1 for q in queries if q["clean"]["zero_result"])
    clicks = sum(1 for q in queries if q["clean"]["clicked"])
    ndcg = sum(float(q["clean"]["ndcg"]) for q in queries)
    return {
        "zero_result_rate": round(zero / total, 6),
        "click_through_rate": round(clicks / total, 6),
        "ndcg_at_10": round(ndcg / total, 6),
        "bucket_stability": 1.0,
    }


def make_shards(seed: int, version: str, *, bad_shard: int | None = None) -> list:
    shards = []
    for number in range(4):
        expected = sha256_text("shard|{}|{}|{}".format(seed, version, number))[:16]
        checksum = expected
        if bad_shard is not None and number == bad_shard:
            checksum = sha256_text("corrupt|" + expected)[:16]
        shards.append({"shard": "s{}".format(number), "expected_checksum": expected, "checksum": checksum})
    return shards


def build_archive(out_root: Path, incident_id: str, title: str, seed: int, n_queries: int) -> None:
    rng = random.Random(seed * 7919)
    start = datetime(2026, 11, 1 + (seed - 101), 0, 0, 0, tzinfo=timezone.utc)
    end = start + timedelta(seconds=WINDOW_SECONDS)
    fault_start = start + timedelta(hours=2)
    fault_end = start + timedelta(hours=4)
    stale_watermark = start + timedelta(hours=1)
    users = ["u{:04d}".format(i) for i in range(1, 2001)]

    good_synonyms = build_synonym_entries(seed)
    syn_digest = entries_digest(good_synonyms)
    rank_digest_v7 = sha256_text("ranking|rank-v7|{}".format(seed))
    rank_digest_v5 = sha256_text("ranking|rank-v5|{}".format(seed))

    good_index_version = "idx-v3"
    bad_index_version = "idx-v5"
    syn_version = "syn-v4"
    rank_approved = "rank-v7"
    rank_bad = "rank-v5"
    bucket_approved = "v2"
    bucket_bad = "v1"
    cache_approved = "v4"
    cache_bad = "v3"

    queries = []
    for i in range(n_queries):
        offset = int(i * WINDOW_SECONDS / n_queries)
        qts = start + timedelta(seconds=offset)
        in_fault = fault_start <= qts < fault_end
        qid = "q{:06d}".format(i)
        query_text = " ".join(rng.choice(VOCAB) for _ in range(2 + rng.randrange(3)))
        clean_zero = rng.random() < 0.05
        clean_click = (not clean_zero) and rng.random() < 0.45
        clean_ndcg = 0.0 if clean_zero else round(0.55 + rng.random() * 0.40, 4)
        clean = {"zero_result": clean_zero, "clicked": clean_click, "ndcg": clean_ndcg}
        observed = dict(clean)

        served = {
            "index_version": good_index_version,
            "synonym_version": syn_version,
            "rank_version": rank_approved,
            "feature_watermark": iso(end),
            "cache_version": cache_approved,
        }
        if incident_id == "inc-01" and in_fault:
            served["index_version"] = bad_index_version
            if not clean_zero and rng.random() < 0.85:
                observed["zero_result"] = True
            observed["clicked"] = False
            observed["ndcg"] = 0.0 if observed["zero_result"] else round(clean_ndcg * 0.35, 4)
        elif incident_id == "inc-02":
            if not clean_zero and rng.random() < 0.45:
                observed["zero_result"] = True
            observed["clicked"] = False
            observed["ndcg"] = 0.0 if observed["zero_result"] else round(clean_ndcg * 0.50, 4)
        elif incident_id == "inc-03":
            served["feature_watermark"] = iso(stale_watermark)
            if qts > stale_watermark:
                observed["clicked"] = bool(clean_click and rng.random() < 0.55)
                observed["ndcg"] = round(clean_ndcg * 0.55, 4)
        elif incident_id == "inc-04" and in_fault:
            served["rank_version"] = rank_bad
            observed["clicked"] = bool(clean_click and rng.random() < 0.55)
            observed["ndcg"] = round(clean_ndcg * 0.55, 4)
        elif incident_id == "inc-06" and in_fault:
            served["cache_version"] = cache_bad
            if not clean_zero and rng.random() < 0.60:
                observed["zero_result"] = True
            observed["clicked"] = False
            observed["ndcg"] = 0.0 if observed["zero_result"] else round(clean_ndcg * 0.40, 4)
        queries.append({
            "query_id": qid,
            "ts": iso(qts),
            "user_id": users[rng.randrange(len(users))],
            "query": query_text,
            "served": served,
            "clean": clean,
            "observed": observed,
        })

    baseline = compute_baseline(queries)

    manifest = {
        "incident_id": incident_id,
        "title": title,
        "seed": seed,
        "generator_version": GENERATOR_VERSION,
        "window": {"start": iso(start), "end": iso(end)},
        "fault_window": {"start": iso(fault_start), "end": iso(fault_end)},
        "baseline": baseline,
        "approved": {
            "synonyms": {"version": syn_version, "digest": syn_digest},
            "ranking": {"version": rank_approved, "digest": rank_digest_v7},
            "buckets": {"hash_version": bucket_approved, "bucket_count": 10},
            "cache": {"key_version": cache_approved},
        },
        "feature_policy": {"max_lag_seconds": 900, "step_seconds": 300},
    }

    # --- index versions ---
    versions = {
        "idx-v2": {"seq": 2, "published_at": iso(start - timedelta(days=3)), "publish_complete": True, "shards": make_shards(seed, "idx-v2")},
        "idx-v3": {"seq": 3, "published_at": iso(start - timedelta(days=1)), "publish_complete": True, "shards": make_shards(seed, "idx-v3")},
    }
    if incident_id == "inc-01":
        versions["idx-v4"] = {"seq": 4, "published_at": iso(start - timedelta(hours=6)), "publish_complete": True, "shards": make_shards(seed, "idx-v4", bad_shard=1)}
        versions["idx-v5"] = {"seq": 5, "published_at": iso(start + timedelta(hours=1, minutes=50)), "publish_complete": False, "shards": make_shards(seed, "idx-v5", bad_shard=2)}
        index_current = "idx-v5"
    else:
        versions["idx-v4"] = {"seq": 4, "published_at": iso(start - timedelta(hours=6)), "publish_complete": True, "shards": make_shards(seed, "idx-v4")}
        index_current = good_index_version
    index_state = {"current_version": index_current, "versions": versions}

    # --- synonyms ---
    if incident_id == "inc-02":
        current_entries = {key: good_synonyms[key] for key in sorted(good_synonyms)[:10]}
    else:
        current_entries = dict(good_synonyms)
    syn_history = [
        {
            "version": "syn-v3",
            "verified": True,
            "updated_at": iso(start - timedelta(days=2)),
            "entries": build_synonym_entries(seed - 1),
        },
        {
            "version": "syn-v4",
            "verified": True,
            "updated_at": iso(start - timedelta(days=1)),
            "entries": dict(good_synonyms),
        },
    ]
    for record in syn_history:
        record["digest"] = entries_digest(record["entries"])
    synonyms_state = {
        "current_version": syn_version,
        "digest": syn_digest,
        "entries": current_entries,
        "history": syn_history,
    }

    # --- features ---
    if incident_id == "inc-03":
        watermark = stale_watermark
        rows = {}
        for query in queries:
            qts = parse_ts(query["ts"])
            if qts <= stale_watermark:
                rows[query["query_id"]] = {"computed": True, "as_of": iso(floor_seconds(qts, 300))}
    else:
        watermark = end
        rows = {}
        for query in queries:
            qts = parse_ts(query["ts"])
            rows[query["query_id"]] = {"computed": True, "as_of": iso(floor_seconds(qts, 300))}
    features_state = {"watermark": iso(watermark), "rows": rows}

    # --- ranking ---
    ranking_versions = {
        "rank-v5": {
            "seq": 5,
            "digest": rank_digest_v5,
            "effective_from": iso(start - timedelta(days=10)),
            "effective_to": iso(start + timedelta(hours=1)),
        },
        "rank-v6": {
            "seq": 6,
            "digest": sha256_text("ranking|rank-v6|{}".format(seed)),
            "effective_from": iso(start - timedelta(days=5)),
            "effective_to": iso(start + timedelta(days=60)),
        },
        "rank-v7": {
            "seq": 7,
            "digest": rank_digest_v7,
            "effective_from": iso(start - timedelta(days=7)),
            "effective_to": iso(start + timedelta(days=30)),
        },
    }
    ranking_state = {
        "pointer": rank_bad if incident_id == "inc-04" else rank_approved,
        "versions": ranking_versions,
    }

    # --- buckets ---
    experiment_id = "exp-searchmend-01"
    bucket_version = bucket_bad if incident_id == "inc-05" else bucket_approved
    assignments = {}
    for user_id in users:
        assignments[user_id] = {
            "bucket": stable_bucket(experiment_id, user_id, bucket_version, 10),
            "hash_version": bucket_version,
        }
    buckets_state = {"experiment_id": experiment_id, "hash_version": bucket_version, "assignments": assignments}

    # --- cache ---
    entries = {}
    if incident_id == "inc-06":
        for query in queries[0:2000]:
            entries["q:{}|v3".format(query["query_id"])] = {"key_version": "v3", "cached": True}
        for query in queries[2000:4000]:
            entries["q:{}|v4".format(query["query_id"])] = {"key_version": "v4", "cached": True}
        cache_key_version = cache_bad
    else:
        for query in queries[0:2000]:
            entries["q:{}|v4".format(query["query_id"])] = {"key_version": "v4", "cached": True}
        cache_key_version = cache_approved
    cache_state = {"key_version": cache_key_version, "entries": entries}

    state = {
        "index": index_state,
        "synonyms": synonyms_state,
        "features": features_state,
        "ranking": ranking_state,
        "buckets": buckets_state,
        "cache": cache_state,
    }

    incident_dir = out_root / incident_id
    if incident_dir.exists():
        shutil.rmtree(incident_dir)
    incident_dir.mkdir(parents=True)
    (incident_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    (incident_dir / "state.json").write_text(canonical_json(state) + "\n", encoding="utf-8", newline="\n")
    with (incident_dir / "query_logs.jsonl").open("w", encoding="utf-8", newline="\n") as fh:
        for query in queries:
            fh.write(canonical_json(query))
            fh.write("\n")
    with (incident_dir / "audit.jsonl").open("w", encoding="utf-8", newline="\n") as fh:
        seed_entries = [
            {"ts": iso(start - timedelta(hours=1)), "incident_id": incident_id, "kind": "baseline_frozen", "area": "none", "action": "freeze_baseline", "detail": "baseline metrics frozen for synthetic incident"},
            {"ts": iso(start - timedelta(minutes=50)), "incident_id": incident_id, "kind": "manifest_signed", "area": "none", "action": "sign_manifest", "detail": "release manifest signed"},
            {"ts": iso(start - timedelta(minutes=40)), "incident_id": incident_id, "kind": "archive_created", "area": "none", "action": "create_archive", "detail": "synthetic archive sealed"},
        ]
        for entry in seed_entries:
            fh.write(canonical_json(entry))
            fh.write("\n")


def generate(out_root, n_queries: int = DEFAULT_QUERIES) -> dict:
    out_root = Path(out_root)
    out_root.mkdir(parents=True, exist_ok=True)
    for incident_id, title, seed in INCIDENTS:
        build_archive(out_root, incident_id, title, seed, n_queries)
    index = {
        "generator_version": GENERATOR_VERSION,
        "queries_per_archive": n_queries,
        "archives": [{"incident_id": incident_id, "title": title} for incident_id, title, _seed in INCIDENTS],
        "synthetic": True,
    }
    (out_root / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    return index


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Generate synthetic SearchMend archives")
    parser.add_argument("--out", default=str(REPO_ROOT / ".data" / "archives"))
    parser.add_argument("--queries", type=int, default=DEFAULT_QUERIES)
    args = parser.parse_args(argv)
    if args.queries < 50:
        parser.error("--queries must be at least 50")
    index = generate(Path(args.out), args.queries)
    print(json.dumps({"generated": [a["incident_id"] for a in index["archives"]], "queries_per_archive": args.queries, "out": args.out}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
