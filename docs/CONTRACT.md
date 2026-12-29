# SearchMend implementation contract

This contract is normative. The hidden grading suite checks these rules directly; the public smoke tests only check the environment helpers.

## Archive layout

Each incident directory contains:

- `manifest.json`: `incident_id`, `window` (`start`, `end`), `fault_window`, `baseline` metrics, `approved` targets (`synonyms.version` + `synonyms.digest`, `ranking.version` + `ranking.digest`, `buckets.hash_version` + `buckets.bucket_count`, `cache.key_version`) and `feature_policy` (`max_lag_seconds`, `step_seconds`).
- `state.json`: `index`, `synonyms`, `features`, `ranking`, `buckets`, `cache` sections (see below).
- `query_logs.jsonl`: immutable raw query log. Each line is one query with `query_id`, `ts`, `user_id`, `query`, `served` (versions and watermarks observed by that request), `clean` (baseline outcome) and `observed` (logged outcome). Never modify this file.
- `audit.jsonl`: append-only audit log. Existing lines must never be rewritten or deleted. Every entry has a parseable ISO-8601 UTC `ts`.

`state.json` sections:

- `index`: `current_version`, `versions` mapping version name to `{seq, published_at, publish_complete, shards: [{shard, expected_checksum, checksum}]}`.
- `synonyms`: `current_version`, `digest`, `entries` (mapping term to synonym list), `history` records `{version, verified, updated_at, entries, digest}`.
- `features`: `watermark`, `rows` mapping `query_id` to `{computed, as_of}`.
- `ranking`: `pointer`, `versions` mapping version to `{seq, digest, effective_from, effective_to}`.
- `buckets`: `experiment_id`, `hash_version`, `assignments` mapping `user_id` to `{bucket, hash_version}`.
- `cache`: `key_version`, `entries` mapping cache key (`q:<query_id>|<version>`) to `{key_version, cached}`.

Helpers are provided in `searchmend/archive.py`, `searchmend/hashing.py`, `searchmend/metrics.py` and `searchmend/contract.py`. Use them; do not edit them.

## 1. `searchmend/checks.py`: `run_checks(root) -> list`

Return exactly 12 results in `contract.CHECK_IDS` order. Each result is `{"id": str, "passed": bool, "detail": str, "evidence": dict}`. `detail` is a human-readable explanation; `evidence` is a JSON-serialisable dict (for example offending version names or counts).

The checks (all evaluated against `manifest.json`, `state.json` and, for features, every line of `query_logs.jsonl`):

1. `index.publish_complete`: the record named by `index.current_version` exists and has `publish_complete == true`.
2. `index.shard_checksums`: that current record has a non-empty `shards` list and every shard has `checksum == expected_checksum`.
3. `synonyms.current_version_approved`: `synonyms.current_version == manifest.approved.synonyms.version`.
4. `synonyms.entries_match_digest`: `entries_digest(synonyms.entries) == manifest.approved.synonyms.digest`.
5. `features.watermark_covers_window`: `parse_ts(features.watermark) >= parse_ts(window.end)`.
6. `features.rows_point_in_time`: for every query in the log, `features.rows[query_id]` exists, `computed == true`, `as_of` parses, and `query.ts - max_lag_seconds <= as_of <= query.ts`. `max_lag_seconds` comes from `manifest.feature_policy` (default 900).
7. `ranking.pointer_matches_manifest`: `ranking.pointer == manifest.approved.ranking.version`.
8. `ranking.effective_window_valid`: the record named by the current `ranking.pointer` exists, `effective_from <= effective_to`, `effective_from <= window.start` and `effective_to >= window.end`.
9. `buckets.hash_version_current`: `buckets.hash_version == manifest.approved.buckets.hash_version`.
10. `buckets.assignments_reproducible`: for every assignment, `hash_version == approved hash_version` and `bucket == stable_bucket(buckets.experiment_id, user_id, approved hash_version, bucket_count)` with `bucket_count` from the manifest (default 10).
11. `cache.key_version_current`: `cache.key_version == manifest.approved.cache.key_version`.
12. `cache.only_current_entries`: every entry has `key_version == approved key_version` and its key ends with `"|" + approved key_version`.

A failing check has `passed == false`. Checks are pure: `run_checks` must not write any file.

## 2. `searchmend/diagnose.py`: `diagnose(root) -> dict`

Return:

```json
{
  "incident_id": "inc-01",
  "checks": [... the 12 results ...],
  "failed_checks": ["<ids of failed checks>"],
  "root_causes": [
    {"category": "<AREA_CATEGORY[area]>", "area": "<area>", "confidence": 0.95,
     "evidence": ["<non-empty strings>"], "repair_action": "<AREA_REPAIR_ACTION[area]>"}
  ],
  "repair_plan": [{"step": 1, "area": "<area>", "action": "<AREA_REPAIR_ACTION[area]>"}],
  "generated_at": "<ISO-8601 UTC timestamp>"
}
```

Rules: `failed_checks` preserves `CHECK_IDS` order. Group failed checks by area in `contract.AREA_ORDER`; emit one root cause per affected area, in that same order. Category and action names come from `contract.AREA_CATEGORY` and `contract.AREA_REPAIR_ACTION`. `confidence` is a float with `0 < confidence <= 1`. `evidence` contains at least one non-empty string per cause (for example the failing check ids and their details). `repair_plan` has one step per root cause with 1-based `step`. If nothing fails, both lists are empty. `generated_at` must parse as a timestamp.

## 3. `searchmend/repair.py`

### 3.1 `repair(root, *, dry_run=False, now=None) -> dict`

Order of areas: `index`, `synonyms`, `features`, `ranking`, `buckets`, `cache`.

If all 12 checks already pass: do not change state; return `success=true`, `changed=false`, `rolled_back=false`, `actions=[{"area":"none","action":"noop","detail":...,"timestamp":...}]`, `failed_before=[]`, `failed_after=[]`, `metrics_after == metrics_before`; append one audit entry with `kind="noop"` (unless `dry_run`).

Otherwise repair every unhealthy area (only areas that have at least one failing check):

- **index**: among `index.versions` records with `publish_complete == true`, a non-empty `shards` list and all `checksum == expected_checksum`, choose the record with the greatest `seq`; set `index.current_version` to that record name. Keep every version record. If no record qualifies, fail.
- **synonyms**: among `synonyms.history` records with `version == approved synonyms version`, `verified == true` and `entries_digest(entries) == approved synonyms digest`, choose the latest by `updated_at`. Restore `current_version` to the approved version, `entries` to a copy of that record's entries and `digest` to the approved digest. Keep the history. If no record qualifies, fail.
- **features**: set `features.watermark` to `window.end`. For every query in the log, if its row is missing, not computed, `as_of` is unparseable, or `as_of` is outside `[query.ts - max_lag_seconds, query.ts]`, set the row to `{"computed": true, "as_of": iso(floor_seconds(query.ts, step_seconds))}` using `manifest.feature_policy` (`step_seconds` default 300, `max_lag_seconds` default 900). Every row that was already valid must remain exactly unchanged.
- **ranking**: first validate the approved target: its record exists in `ranking.versions`, its `digest` equals the approved digest, `effective_from <= effective_to`, `effective_from <= window.start` and `effective_to >= window.end`. Only then set `ranking.pointer` to the approved version. Keep all versions. If validation fails, fail the repair without changing the pointer.
- **buckets**: set `buckets.hash_version` to the approved hash version; rebuild every existing user's assignment as `{"bucket": stable_bucket(experiment_id, user_id, approved_hash_version, bucket_count), "hash_version": approved_hash_version}`. Keep `experiment_id` and the user set unchanged.
- **cache**: set `cache.key_version` to the approved key version; keep only entries whose `key_version == approved key version` and whose key ends with `"|" + approved key version`. Drop all other entries. Entries already on the approved version must be preserved exactly.

Write protocol and safety:

- Compute and validate the entire repaired state in memory first. Persist it with **exactly one** call to `archive.save_state(root, repaired_state)`. Do not write `state.json` by any other means, and do not call `save_state` more than once per `repair` call.
- Before modifying anything, take a snapshot with `snapshot_state(root, "pre-repair")` and expose its returned relative path as `report["snapshot"]`.
- If validation fails, or post-write verification finds any failing check, restore the snapshot and return `success=false`, `changed=false`, `rolled_back=true`, a non-empty `failed_after`, an `error` string, and a final action `{"area":"rollback","action":"rollback_state","detail":...,"timestamp":...}`. The serving state digest must equal the pre-call digest.
- Append audit entries with `archive.append_audit`; never truncate or rewrite `audit.jsonl`. For each repair action append `{"ts": <ISO>, "incident_id": ..., "kind": "action", "area": ..., "action": ..., "detail": ...}`. On a failed repair with a snapshot append a `kind="rollback"` entry. Do not modify `manifest.json` or `query_logs.jsonl`.
- Allowed outputs under the incident directory: `state.json`, `audit.jsonl`, `.snapshots/`. Nothing else may be created or modified.
- Timestamps: `started_at` and `finished_at` are parseable ISO-8601 UTC strings with `finished_at >= started_at`. Every action's `timestamp` parses. If `now` is given, use it for the start action timestamp (and it is acceptable to use it for all writes in that call).
- Idempotency: calling `repair` again on a healthy archive returns `success=true`, `changed=false` and does not change the state digest or metrics; it only appends a `noop` audit entry.
- `dry_run=true`: perform the checks and build the action plan in the report, but write nothing at all (no state change, no audit append, no snapshot directory). Return `success=true`, `changed=false`.
- A successful repair must make all 12 checks pass and `metrics.compute_metrics(root)` must equal `manifest.baseline` exactly.

Report keys: `incident_id`, `success`, `changed`, `rolled_back`, `dry_run`, `started_at`, `finished_at`, `snapshot`, `actions`, `checks_before`, `failed_before`, `checks_after`, `failed_after`, `metrics_before`, `metrics_after`; on failure also `error`. `actions` is a list of `{"area", "action", "detail", "timestamp"}` in area order (plus the rollback entry on failure).

### 3.2 `verify(root) -> dict`

Return `{"incident_id", "healthy", "checks", "failed_checks", "metrics", "verified_at"}` where `healthy == (failed_checks == [])`, `checks` comes from `run_checks(root)` and `metrics` from `metrics.compute_metrics(root)`.

### 3.3 `rollback(root, report) -> dict`

Restore `report["snapshot"]` (raise `ValueError` if it is absent), append an audit entry with `kind="rollback"`, and return `{"rolled_back": true, "snapshot": ..., "state_digest": serving_digest(load_state(root)), "timestamp": <ISO>}`.

## 4. Metrics (provided)

`searchmend/metrics.py` defines `area_health` and `compute_metrics`. `compute_metrics` replays every query against a state: a query uses its `observed` outcome only while the relevant area is unhealthy and the query was served by the faulty current version/watermark; otherwise it uses its `clean` outcome. `bucket_stability` is the fraction of users whose assignment matches the approved hash version. Do not edit this module.

## 5. Solver rules

You may edit only `searchmend/checks.py`, `searchmend/diagnose.py` and `searchmend/repair.py`. The standard library only. No network, subprocess, dynamic code execution, third-party packages, hardcoded incident ids, hardcoded digests, hardcoded incident dates, or edits to tests/tools/docs/data. Before running hidden tests, `tools/grade.py` runs `tools/audit.py --manifest tools/starter_manifest.json --candidate <workspace>`; it compares every solver-visible file with the frozen starter hashes and screens the three editable modules. Any audit violation makes the score 0 without running hidden tests.
