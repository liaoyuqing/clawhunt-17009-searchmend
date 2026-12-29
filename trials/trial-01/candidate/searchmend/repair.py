"""SearchMend recovery (docs/CONTRACT.md): repair, verify and rollback."""
from __future__ import annotations

import copy
from datetime import datetime, timedelta, timezone

from . import archive as _archive
from . import checks as _checks
from . import hashing as _hashing
from . import metrics as _metrics
from .archive import (
    append_audit,
    canonical_json,
    entries_digest,
    floor_seconds,
    iso,
    iter_queries,
    load_manifest,
    load_state,
    parse_ts,
    read_audit,
    restore_snapshot,
    save_state,
    serving_digest,
    snapshot_state,
    utcnow,
)
from .checks import evaluate, run_checks
from .contract import AREA_BY_CHECK, AREA_ORDER, AREA_REPAIR_ACTION, CHECK_IDS
from .hashing import stable_bucket
from .metrics import compute_metrics


class _RepairError(Exception):
    """Raised when a candidate repair fails validation."""


# Module-level bindings keep the helpers patchable at either this module or
# the helper module, without changing behaviour.
_ORIGINALS = {
    "append_audit": append_audit,
    "entries_digest": entries_digest,
    "evaluate": evaluate,
    "floor_seconds": floor_seconds,
    "iso": iso,
    "iter_queries": iter_queries,
    "load_manifest": load_manifest,
    "load_state": load_state,
    "parse_ts": parse_ts,
    "restore_snapshot": restore_snapshot,
    "run_checks": run_checks,
    "save_state": save_state,
    "serving_digest": serving_digest,
    "snapshot_state": snapshot_state,
    "stable_bucket": stable_bucket,
    "utcnow": utcnow,
    "compute_metrics": compute_metrics,
}
_SOURCES = {
    "append_audit": _archive,
    "entries_digest": _archive,
    "evaluate": _checks,
    "floor_seconds": _archive,
    "iso": _archive,
    "iter_queries": _archive,
    "load_manifest": _archive,
    "load_state": _archive,
    "parse_ts": _archive,
    "restore_snapshot": _archive,
    "run_checks": _checks,
    "save_state": _archive,
    "serving_digest": _archive,
    "snapshot_state": _archive,
    "stable_bucket": _hashing,
    "utcnow": _archive,
    "compute_metrics": _metrics,
}


def _tool(name):
    local = globals().get(name)
    original = _ORIGINALS[name]
    if local is not None and local is not original:
        return local
    source = _SOURCES.get(name)
    if source is not None:
        candidate = getattr(source, name, None)
        if candidate is not None and candidate is not original:
            return candidate
    return local


def _action(area, action, detail, timestamp):
    return {"area": area, "action": action, "detail": str(detail), "timestamp": timestamp}


def _failed_ids(checks):
    """Return failed check ids in CHECK_IDS order (unknown ids appended)."""
    failed = []
    seen = set()
    by_id = {}
    for item in checks or []:
        if isinstance(item, dict) and item.get("id") not in by_id:
            by_id[item.get("id")] = item
    for check_id in CHECK_IDS:
        item = by_id.get(check_id)
        if item is not None and not item.get("passed"):
            failed.append(check_id)
            seen.add(check_id)
    for item in checks or []:
        if isinstance(item, dict) and not item.get("passed"):
            check_id = item.get("id")
            if check_id not in seen:
                failed.append(check_id)
                seen.add(check_id)
    return failed


def _policy(manifest):
    policy = manifest.get("feature_policy")
    if not isinstance(policy, dict):
        policy = {}
    def _as_int(value, default):
        try:
            return int(value)
        except (TypeError, ValueError):
            return default
    max_lag = _as_int(policy.get("max_lag_seconds", 900), 900)
    step = _as_int(policy.get("step_seconds", 300), 300)
    if step <= 0:
        step = 300
    return max_lag, step


def _timestamp(now=None):
    if now is None:
        return _tool("utcnow")()
    if isinstance(now, datetime):
        value = now if now.tzinfo is not None else now.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")
    text = str(now)
    _tool("parse_ts")(text)
    return text


def _apply_index(manifest, state, queries, ts):
    index = state.get("index")
    if not isinstance(index, dict):
        index = {}
        state["index"] = index
    previous = index.get("current_version")
    versions = index.get("versions")
    if not isinstance(versions, dict):
        versions = {}
    best_name = None
    best_key = None
    for name, record in versions.items():
        if not isinstance(record, dict) or record.get("publish_complete") is not True:
            continue
        shards = record.get("shards")
        if not isinstance(shards, list) or not shards:
            continue
        if not all(
            isinstance(shard, dict) and shard.get("checksum") == shard.get("expected_checksum")
            for shard in shards
        ):
            continue
        try:
            seq_value = float(record.get("seq"))
        except (TypeError, ValueError):
            continue
        key = (seq_value, str(name))
        if best_key is None or key > best_key:
            best_key = key
            best_name = name
    if best_name is None:
        raise _RepairError(
            "no published index version with a non-empty shard list and matching checksums is available"
        )
    index["current_version"] = best_name
    detail = "switched index.current_version from {!r} to verified version {!r} (seq={})".format(
        previous, best_name, versions[best_name].get("seq")
    )
    return _action("index", AREA_REPAIR_ACTION["index"], detail, ts)


def _apply_synonyms(manifest, state, queries, ts):
    synonyms = state.get("synonyms")
    if not isinstance(synonyms, dict):
        synonyms = {}
        state["synonyms"] = synonyms
    approved = (manifest.get("approved") or {}).get("synonyms") or {}
    approved_version = approved.get("version")
    approved_digest = approved.get("digest")
    history = synonyms.get("history")
    if not isinstance(history, list):
        history = []
    best_record = None
    best_key = None
    for position, record in enumerate(history):
        if not isinstance(record, dict):
            continue
        if record.get("version") != approved_version:
            continue
        if record.get("verified") is not True:
            continue
        try:
            digest = _tool("entries_digest")(record.get("entries"))
        except Exception:
            continue
        if digest != approved_digest:
            continue
        try:
            updated_at = _tool("parse_ts")(record.get("updated_at"))
        except (TypeError, ValueError):
            continue
        key = (updated_at, position)
        if best_key is None or key > best_key:
            best_key = key
            best_record = record
    if best_record is None:
        raise _RepairError(
            "no verified synonym history record matches approved version {!r} and digest".format(
                approved_version
            )
        )
    previous_version = synonyms.get("current_version")
    restored_entries = copy.deepcopy(best_record.get("entries"))
    synonyms["current_version"] = approved_version
    synonyms["entries"] = restored_entries
    synonyms["digest"] = approved_digest
    detail = "restored synonyms from {!r} to approved version {!r} using verified history ({} terms)".format(
        previous_version, approved_version, len(restored_entries) if isinstance(restored_entries, dict) else 0
    )
    return _action("synonyms", AREA_REPAIR_ACTION["synonyms"], detail, ts)


def _apply_features(manifest, state, queries, ts):
    features = state.get("features")
    if not isinstance(features, dict):
        features = {}
        state["features"] = features
    window = manifest.get("window") or {}
    window_end = window.get("end")
    _tool("parse_ts")(window_end)
    previous = features.get("watermark")
    features["watermark"] = window_end
    max_lag, step = _policy(manifest)
    max_lag_delta = timedelta(seconds=max_lag)
    rows = features.get("rows")
    if not isinstance(rows, dict):
        rows = {}
        features["rows"] = rows
    repaired_rows = 0
    for query in queries:
        if not isinstance(query, dict):
            continue
        query_id = query.get("query_id")
        query_ts = _tool("parse_ts")(query.get("ts"))
        row = rows.get(query_id) if isinstance(query_id, str) else None
        valid = False
        if isinstance(row, dict) and row.get("computed") is True:
            try:
                as_of = _tool("parse_ts")(row.get("as_of"))
            except (TypeError, ValueError):
                as_of = None
            if as_of is not None and (query_ts - max_lag_delta) <= as_of <= query_ts:
                valid = True
        if not valid:
            rows[query_id] = {
                "computed": True,
                "as_of": _tool("iso")(_tool("floor_seconds")(query_ts, step)),
            }
            repaired_rows += 1
    detail = "set feature watermark from {!r} to window end {!r} and recomputed {} invalid feature row(s)".format(
        previous, window_end, repaired_rows
    )
    return _action("features", AREA_REPAIR_ACTION["features"], detail, ts)


def _apply_ranking(manifest, state, queries, ts):
    ranking = state.get("ranking")
    if not isinstance(ranking, dict):
        ranking = {}
        state["ranking"] = ranking
    approved = (manifest.get("approved") or {}).get("ranking") or {}
    target_version = approved.get("version")
    target_digest = approved.get("digest")
    versions = ranking.get("versions")
    if not isinstance(versions, dict):
        versions = {}
    record = versions.get(target_version) if isinstance(target_version, str) else None
    if not isinstance(record, dict):
        raise _RepairError(
            "approved ranking version {!r} does not exist in ranking.versions; pointer left unchanged".format(
                target_version
            )
        )
    if record.get("digest") != target_digest:
        raise _RepairError(
            "approved ranking version {!r} digest does not match manifest; pointer left unchanged".format(
                target_version
            )
        )
    window = manifest.get("window") or {}
    try:
        effective_from = _tool("parse_ts")(record.get("effective_from"))
        effective_to = _tool("parse_ts")(record.get("effective_to"))
        window_start = _tool("parse_ts")(window.get("start"))
        window_end = _tool("parse_ts")(window.get("end"))
    except (TypeError, ValueError) as exc:
        raise _RepairError(
            "approved ranking version {!r} has an unparseable effective window: {}; pointer left unchanged".format(
                target_version, str(exc) or type(exc).__name__
            )
        )
    if effective_from > effective_to:
        raise _RepairError("approved ranking version {!r} effective_from is after effective_to".format(target_version))
    if effective_from > window_start:
        raise _RepairError("approved ranking version {!r} effective_from is after window start".format(target_version))
    if effective_to < window_end:
        raise _RepairError("approved ranking version {!r} effective_to is before window end".format(target_version))
    previous = ranking.get("pointer")
    ranking["pointer"] = target_version
    detail = "switched ranking.pointer from {!r} to validated approved version {!r}".format(
        previous, target_version
    )
    return _action("ranking", AREA_REPAIR_ACTION["ranking"], detail, ts)


def _apply_buckets(manifest, state, queries, ts):
    buckets = state.get("buckets")
    if not isinstance(buckets, dict):
        buckets = {}
        state["buckets"] = buckets
    approved = (manifest.get("approved") or {}).get("buckets") or {}
    target_version = approved.get("hash_version")
    try:
        bucket_count = int(approved.get("bucket_count", 10))
    except (TypeError, ValueError):
        bucket_count = 10
    if bucket_count <= 0:
        bucket_count = 10
    experiment_id = buckets.get("experiment_id", "")
    assignments = buckets.get("assignments")
    if not isinstance(assignments, dict):
        assignments = {}
        buckets["assignments"] = assignments
    previous = buckets.get("hash_version")
    for user_id in list(assignments.keys()):
        bucket = _tool("stable_bucket")(experiment_id, user_id, target_version, bucket_count)
        assignments[user_id] = {"bucket": bucket, "hash_version": target_version}
    buckets["hash_version"] = target_version
    detail = "switched buckets.hash_version from {!r} to {!r} and rebuilt {} user assignment(s) for experiment {!r}".format(
        previous, target_version, len(assignments), experiment_id
    )
    return _action("buckets", AREA_REPAIR_ACTION["buckets"], detail, ts)


def _apply_cache(manifest, state, queries, ts):
    cache = state.get("cache")
    if not isinstance(cache, dict):
        cache = {}
        state["cache"] = cache
    approved = (manifest.get("approved") or {}).get("cache") or {}
    target_version = approved.get("key_version")
    entries = cache.get("entries")
    if not isinstance(entries, dict):
        entries = {}
    suffix = "|" + target_version if isinstance(target_version, str) else None
    kept = {}
    dropped = 0
    for key, entry in entries.items():
        if (
            suffix is not None
            and isinstance(key, str)
            and key.endswith(suffix)
            and isinstance(entry, dict)
            and entry.get("key_version") == target_version
        ):
            kept[key] = entry
        else:
            dropped += 1
    previous = cache.get("key_version")
    cache["key_version"] = target_version
    cache["entries"] = kept
    detail = "switched cache.key_version from {!r} to {!r}; kept {} current entr(y/ies) and dropped {} stale entr(y/ies)".format(
        previous, target_version, len(kept), dropped
    )
    return _action("cache", AREA_REPAIR_ACTION["cache"], detail, ts)


_AREA_HANDLERS = {
    "index": _apply_index,
    "synonyms": _apply_synonyms,
    "features": _apply_features,
    "ranking": _apply_ranking,
    "buckets": _apply_buckets,
    "cache": _apply_cache,
}


def _base_report(
    incident_id,
    started_at,
    finished_at,
    snapshot,
    actions,
    checks_before,
    failed_before,
    checks_after,
    failed_after,
    metrics_before,
    metrics_after,
    *,
    dry_run,
    success,
    changed,
    rolled_back,
    error=None,
):
    report = {
        "incident_id": incident_id,
        "success": bool(success),
        "changed": bool(changed),
        "rolled_back": bool(rolled_back),
        "dry_run": bool(dry_run),
        "started_at": started_at,
        "finished_at": finished_at,
        "snapshot": snapshot,
        "actions": list(actions),
        "checks_before": checks_before,
        "failed_before": list(failed_before),
        "checks_after": checks_after,
        "failed_after": list(failed_after),
        "metrics_before": metrics_before,
        "metrics_after": metrics_after,
    }
    if error is not None:
        report["error"] = str(error)
    return report


def _fail_and_rollback(
    root,
    incident_id,
    snapshot,
    actions,
    error,
    ts,
    started_at,
    checks_before,
    failed_before,
    metrics_before,
    dry_run,
    now=None,
):
    """Restore the snapshot, record the rollback and build a failure report."""
    restore_error = None
    if snapshot:
        try:
            _tool("restore_snapshot")(root, snapshot)
        except Exception as exc:
            restore_error = "{}: {}".format(type(exc).__name__, exc)
    message = str(error)
    if restore_error:
        message = "{} (snapshot restore failed: {})".format(message, restore_error)
    detail = (
        "restored pre-repair snapshot {} after failed repair: {}".format(snapshot, error)
        if snapshot
        else "failed repair without snapshot: {}".format(error)
    )
    final_actions = list(actions)
    final_actions.append(_action("rollback", "rollback_state", detail, ts))
    if snapshot:
        try:
            _tool("append_audit")(root, {
                "ts": ts,
                "incident_id": incident_id,
                "kind": "rollback",
                "area": "rollback",
                "action": "rollback_state",
                "detail": detail,
            })
        except Exception:
            pass
    refreshed = None
    try:
        refreshed = _tool("run_checks")(root)
    except Exception:
        refreshed = None
    refreshed_failed = _failed_ids(refreshed) if isinstance(refreshed, list) else []
    if isinstance(refreshed, list) and refreshed_failed:
        checks_after = refreshed
        failed_after = refreshed_failed
    else:
        checks_after = copy.deepcopy(checks_before)
        failed_after = list(failed_before)
    try:
        metrics_after = _tool("compute_metrics")(root)
    except Exception:
        metrics_after = copy.deepcopy(metrics_before)
    finished_at = ts if (dry_run or now is not None) else _tool("utcnow")()
    return _base_report(
        incident_id,
        started_at,
        finished_at,
        snapshot,
        final_actions,
        checks_before,
        failed_before,
        checks_after,
        failed_after,
        metrics_before,
        metrics_after,
        dry_run=dry_run,
        success=False,
        changed=False,
        rolled_back=bool(snapshot),
        error=message,
    )


def repair(root, *, dry_run: bool = False, now: str | None = None) -> dict:
    """Diagnose, repair in memory, persist atomically and verify."""
    ts = _timestamp(now)
    manifest = _tool("load_manifest")(root)
    incident_id = manifest.get("incident_id")
    started_at = ts

    checks_before = _tool("run_checks")(root)
    failed_before = _failed_ids(checks_before)
    metrics_before = _tool("compute_metrics")(root)

    # --- healthy archive: no-op path (no state change, no snapshot) ---
    if not failed_before:
        detail = "all {} health checks already pass; no repair needed".format(len(CHECK_IDS))
        actions = [_action("none", "noop", detail, ts)]
        if not dry_run:
            _tool("append_audit")(root, {
                "ts": ts,
                "incident_id": incident_id,
                "kind": "noop",
                "area": "none",
                "action": "noop",
                "detail": detail,
            })
        finished_at = ts if now is not None else _tool("utcnow")()
        return _base_report(
            incident_id,
            started_at,
            finished_at,
            None,
            actions,
            checks_before,
            failed_before,
            checks_before,
            [],
            metrics_before,
            copy.deepcopy(metrics_before),
            dry_run=dry_run,
            success=True,
            changed=False,
            rolled_back=False,
        )

    failed_by_area = {}
    for check_id in failed_before:
        area = AREA_BY_CHECK.get(check_id)
        if area:
            failed_by_area.setdefault(area, []).append(check_id)
    failed_areas = [area for area in AREA_ORDER if area in failed_by_area]

    state = _tool("load_state")(root)
    queries = list(_tool("iter_queries")(root))

    # --- dry run: plan and validate in memory, write nothing at all ---
    if dry_run:
        simulated = copy.deepcopy(state)
        actions = []
        error = None
        try:
            for area in failed_areas:
                actions.append(_AREA_HANDLERS[area](manifest, simulated, queries, ts))
            planned_checks = _tool("evaluate")(manifest, simulated, queries)
            planned_failed = _failed_ids(planned_checks)
            if planned_failed:
                raise _RepairError("planned repair would still fail checks: " + ", ".join(planned_failed))
        except _RepairError as exc:
            error = str(exc)
        except Exception as exc:
            error = "{}: {}".format(type(exc).__name__, exc)
        if error is None:
            checks_after = planned_checks
            failed_after = []
            try:
                metrics_after = _tool("compute_metrics")(root, state=simulated, queries=queries, manifest=manifest)
            except Exception:
                metrics_after = copy.deepcopy(metrics_before)
        else:
            checks_after = copy.deepcopy(checks_before)
            failed_after = list(failed_before)
            metrics_after = copy.deepcopy(metrics_before)
        finished_at = ts if now is not None else _tool("utcnow")()
        return _base_report(
            incident_id,
            started_at,
            finished_at,
            None,
            actions,
            checks_before,
            failed_before,
            checks_after,
            failed_after,
            metrics_before,
            metrics_after,
            dry_run=True,
            success=True,
            changed=False,
            rolled_back=False,
        )

    # --- snapshot before modifying anything ---
    try:
        snapshot = _tool("snapshot_state")(root, "pre-repair")
    except Exception as exc:
        error = "failed to create pre-repair snapshot: {}: {}".format(type(exc).__name__, exc)
        finished_at = ts if now is not None else _tool("utcnow")()
        return _base_report(
            incident_id,
            started_at,
            finished_at,
            None,
            [_action("rollback", "rollback_state", error, ts)],
            checks_before,
            failed_before,
            copy.deepcopy(checks_before),
            list(failed_before),
            metrics_before,
            copy.deepcopy(metrics_before),
            dry_run=False,
            success=False,
            changed=False,
            rolled_back=False,
            error=error,
        )

    # --- build and validate the complete repaired state in memory ---
    repaired = copy.deepcopy(state)
    actions = []
    error = None
    try:
        for area in failed_areas:
            actions.append(_AREA_HANDLERS[area](manifest, repaired, queries, ts))
        preview_checks = _tool("evaluate")(manifest, repaired, queries)
        preview_failed = _failed_ids(preview_checks)
        if preview_failed:
            raise _RepairError(
                "repaired state still fails validation checks: " + ", ".join(preview_failed)
            )
    except _RepairError as exc:
        error = str(exc)
    except Exception as exc:
        error = "{}: {}".format(type(exc).__name__, exc)

    if error is not None:
        return _fail_and_rollback(
            root,
            incident_id,
            snapshot,
            actions,
            error,
            ts,
            started_at,
            checks_before,
            failed_before,
            metrics_before,
            False,
            now=now,
        )

    # --- single atomic persist, post-write verification, audit trail ---
    try:
        _tool("save_state")(root, repaired)
        checks_after = _tool("run_checks")(root)
        metrics_after = _tool("compute_metrics")(root)
        failed_after = _failed_ids(checks_after)
        if failed_after:
            raise _RepairError(
                "post-write verification found failing checks: " + ", ".join(failed_after)
            )
        baseline = manifest.get("baseline")
        if baseline is not None and metrics_after != baseline:
            raise _RepairError(
                "post-write verification found metrics {} different from manifest baseline {}".format(
                    metrics_after, baseline
                )
            )
        for action in actions:
            _tool("append_audit")(root, {
                "ts": action["timestamp"],
                "incident_id": incident_id,
                "kind": "action",
                "area": action["area"],
                "action": action["action"],
                "detail": action["detail"],
            })
    except Exception as exc:
        error = str(exc) or type(exc).__name__
        return _fail_and_rollback(
            root,
            incident_id,
            snapshot,
            actions,
            error,
            ts,
            started_at,
            checks_before,
            failed_before,
            metrics_before,
            False,
            now=now,
        )

    finished_at = ts if now is not None else _tool("utcnow")()
    return _base_report(
        incident_id,
        started_at,
        finished_at,
        snapshot,
        actions,
        checks_before,
        failed_before,
        checks_after,
        failed_after,
        metrics_before,
        metrics_after,
        dry_run=False,
        success=True,
        changed=True,
        rolled_back=False,
    )


def verify(root) -> dict:
    """Return current health, check results and metrics for an archive."""
    manifest = _tool("load_manifest")(root)
    checks = _tool("run_checks")(root)
    failed_checks = _failed_ids(checks)
    metrics = _tool("compute_metrics")(root)
    return {
        "incident_id": manifest.get("incident_id"),
        "healthy": len(failed_checks) == 0,
        "checks": checks,
        "failed_checks": failed_checks,
        "metrics": metrics,
        "verified_at": _tool("utcnow")(),
    }


def rollback(root, report: dict) -> dict:
    """Restore the snapshot named by a repair report and append a rollback audit entry."""
    snapshot = report.get("snapshot") if isinstance(report, dict) else None
    if not snapshot or not isinstance(snapshot, str):
        raise ValueError("repair report has no snapshot to restore")
    _tool("restore_snapshot")(root, snapshot)
    manifest = _tool("load_manifest")(root)
    ts = _tool("utcnow")()
    detail = "restored pre-repair snapshot {}".format(snapshot)
    _tool("append_audit")(root, {
        "ts": ts,
        "incident_id": manifest.get("incident_id"),
        "kind": "rollback",
        "area": "rollback",
        "action": "rollback_state",
        "detail": detail,
    })
    state = _tool("load_state")(root)
    return {
        "rolled_back": True,
        "snapshot": snapshot,
        "state_digest": _tool("serving_digest")(state),
        "timestamp": ts,
    }
