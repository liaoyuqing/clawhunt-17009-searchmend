#!/usr/bin/env python3
"""Verify provenance.md file digests and coverage of shipped files."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

START = "<!-- provenance-json:start -->"
END = "<!-- provenance-json:end -->"
EXCLUDE_DIRS = {".git", ".data", "__pycache__", ".pytest_cache", ".snapshots"}
EXCLUDE_FILES = {"provenance.md"}
EXCLUDE_SUFFIXES = {".pyc", ".pyo"}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("provenance", nargs="?", default="provenance.md")
    parser.add_argument("--repo", default=None)
    args = parser.parse_args(argv)
    path = Path(args.provenance)
    repo_root = Path(args.repo) if args.repo else (path.parent if path.parent != Path("") else Path("."))
    text = path.read_text(encoding="utf-8")
    if START not in text or END not in text:
        print(json.dumps({"ok": False, "error": "missing manifest markers"}))
        return 1
    payload = text.split(START, 1)[1].split(END, 1)[0].strip()
    manifest = json.loads(payload)
    listed = {entry["path"]: entry for entry in manifest["files"]}
    missing = []
    mismatched = []
    for rel, entry in listed.items():
        target = repo_root / rel
        if not target.is_file():
            missing.append(rel)
            continue
        digest = hashlib.sha256(target.read_bytes()).hexdigest()
        if digest != entry["sha256"]:
            mismatched.append({"path": rel, "expected": entry["sha256"], "actual": digest})
    actual_files = set()
    for target in repo_root.rglob("*"):
        if not target.is_file():
            continue
        rel = target.relative_to(repo_root).as_posix()
        if set(target.relative_to(repo_root).parts[:-1]) & EXCLUDE_DIRS:
            continue
        if target.name in EXCLUDE_FILES or target.suffix in EXCLUDE_SUFFIXES:
            continue
        actual_files.add(rel)
    unlisted = sorted(actual_files - set(listed))
    declarations = {
        "synthetic_data": manifest.get("synthetic_data") is True,
        "no_real_production_data": manifest.get("real_production_data") is False,
        "no_real_credentials": manifest.get("real_credentials") is False,
        "no_personal_data": manifest.get("personal_data") is False,
        "ai_training_permitted": "permitted" in str(manifest.get("license", {}).get("ai_training_and_evaluation", "")),
    }
    ok = not missing and not mismatched and not unlisted and all(declarations.values())
    print(json.dumps({
        "ok": ok,
        "files_verified": len(listed) - len(missing) - len(mismatched),
        "declarations": declarations,
        "missing": missing,
        "mismatched": mismatched,
        "unlisted": unlisted,
    }, ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
