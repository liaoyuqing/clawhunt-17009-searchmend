"""Archive I/O helpers for SearchMend incidents (standard library only)."""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

STATE_FILE = "state.json"
MANIFEST_FILE = "manifest.json"
QUERY_LOG_FILE = "query_logs.jsonl"
AUDIT_FILE = "audit.jsonl"
SNAPSHOT_DIR = ".snapshots"


def utcnow() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def parse_ts(value: str) -> datetime:
    if not isinstance(value, str) or not value:
        raise ValueError("timestamp must be a non-empty string")
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    parsed = datetime.fromisoformat(text)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def iso(value: datetime) -> str:
    return value.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def floor_seconds(value: datetime, step_seconds: int) -> datetime:
    epoch = int(value.timestamp())
    floored = epoch - (epoch % int(step_seconds))
    return datetime.fromtimestamp(floored, tz=timezone.utc)


def canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def entries_digest(entries: Any) -> str:
    """Canonical digest of a synonym entry mapping."""
    return sha256_text(canonical_json(entries))


def _root(root) -> Path:
    return Path(root)


def load_manifest(root) -> dict:
    return json.loads((_root(root) / MANIFEST_FILE).read_text(encoding="utf-8"))


def load_state(root) -> dict:
    return json.loads((_root(root) / STATE_FILE).read_text(encoding="utf-8"))


def save_state(root, state: dict) -> None:
    """Atomically replace state.json (temp file in same dir, fsync, os.replace)."""
    target = _root(root) / STATE_FILE
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=".state-", suffix=".tmp", dir=str(target.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(state, fh, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
            fh.write("\n")
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_name, target)
    except BaseException:
        try:
            os.unlink(tmp_name)
        except FileNotFoundError:
            pass
        raise


def iter_queries(root) -> Iterator[dict]:
    with (_root(root) / QUERY_LOG_FILE).open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                yield json.loads(line)


def serving_digest(state: dict) -> str:
    return sha256_text(canonical_json(state))


def snapshot_state(root, label: str = "pre-repair") -> str:
    base = _root(root)
    snap_dir = base / SNAPSHOT_DIR
    snap_dir.mkdir(parents=True, exist_ok=True)
    index = 1
    while (snap_dir / f"{label}-{index:03d}.json").exists():
        index += 1
    rel = f"{SNAPSHOT_DIR}/{label}-{index:03d}.json"
    shutil.copyfile(base / STATE_FILE, base / rel)
    return rel


def restore_snapshot(root, rel_path: str) -> None:
    base = _root(root)
    source = base / rel_path
    fd, tmp_name = tempfile.mkstemp(prefix=".restore-", suffix=".tmp", dir=str(base))
    try:
        with os.fdopen(fd, "wb") as out, source.open("rb") as src:
            shutil.copyfileobj(src, out)
            out.flush()
            os.fsync(out.fileno())
        os.replace(tmp_name, base / STATE_FILE)
    except BaseException:
        try:
            os.unlink(tmp_name)
        except FileNotFoundError:
            pass
        raise


def append_audit(root, entry: dict) -> None:
    base = _root(root)
    with (base / AUDIT_FILE).open("a", encoding="utf-8", newline="\n") as fh:
        fh.write(canonical_json(entry))
        fh.write("\n")
        fh.flush()
        os.fsync(fh.fileno())


def read_audit(root) -> list:
    path = _root(root) / AUDIT_FILE
    if not path.exists():
        return []
    entries = []
    with path.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                entries.append(json.loads(line))
    return entries
