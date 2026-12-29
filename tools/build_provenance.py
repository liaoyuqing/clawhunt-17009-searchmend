#!/usr/bin/env python3
"""Regenerate the machine-verifiable manifest block in provenance.md."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
EXCLUDE_DIRS = {".git", ".data", "__pycache__", ".pytest_cache", ".snapshots", ".idea", ".vscode"}
EXCLUDE_FILES = {"provenance.md"}
EXCLUDE_SUFFIXES = {".pyc", ".pyo"}

HEADER = """# Provenance, Sources and Licensing

## Scope

This repository contains the SearchMend task package: a synthetic search and recommendation incident-diagnosis environment, six generated incident archives, reference recovery, hidden grading tests, mutation definitions, milestone records, one model trial and audit records.

## Sources

- All Python code, task text, contracts, reference solution, tests, mutants and generator logic were written originally for this task package.
- All incident archives are synthetic and generated deterministically by `tools/gen_archives.py` from fixed seeds. No production search logs, customer data, real user identifiers, real credentials or personal data are included or required.
- The runtime uses only the Python 3.11 standard library. The container base image is the public `python:3.11-slim` image (Python license and Debian DFSG licenses apply to the base image itself; it is not vendored).
- No third-party datasets, private code, paid assets or unlicensed content are included.

## License and Permitted Use

- Code (`*.py`, `Dockerfile`, `task.toml`) is released under the MIT License in `LICENSE`.
- Task text, documents, generated data descriptions and evidence records are released under CC0 1.0 in `DATA_LICENSE`.
- The client is granted a perpetual, worldwide, non-exclusive, royalty-free right to use, copy, modify, adapt, redistribute and otherwise exploit the deliverable for AI model training, fine-tuning, evaluation, benchmarking and derivative works, with or without attribution.
- Synthetic archives remain synthetic after any modification; anyone redistributing modified archives must not represent them as real production data.

## Traceability

- Generator: `tools/gen_archives.py`, version `1.0.0`, fixed seed `101` to `106` for six incidents, 30,000 queries per archive, window length 6 hours.
- Every file below is hashed with SHA-256. `tools/verify_provenance.py provenance.md` recomputes every digest and checks that all shipped files are listed.
- Model trial materials under `trials/trial-01/` record the real provider, model, time, session id and token usage observed during delivery. They are evidence, not reusable solution content.

## File manifest

<!-- provenance-json:start -->
"""
FOOTER = """
<!-- provenance-json:end -->
"""


def included_files(repo_root: Path):
    files = []
    for path in sorted(repo_root.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(repo_root).as_posix()
        parts = set(path.relative_to(repo_root).parts[:-1])
        if parts & EXCLUDE_DIRS:
            continue
        if path.name in EXCLUDE_FILES or path.suffix in EXCLUDE_SUFFIXES:
            continue
        files.append((rel, path))
    return files


def build(repo_root: Path) -> dict:
    entries = []
    for rel, path in included_files(repo_root):
        entries.append({
            "path": rel,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "bytes": path.stat().st_size,
            "source": "original-synthetic",
            "license": "MIT" if path.suffix == ".py" or path.name in ("Dockerfile", "task.toml") else "CC0-1.0",
        })
    return {
        "schema": "searchmend-provenance-v1",
        "generator": {"path": "tools/gen_archives.py", "version": "1.0.0", "seeds": [101, 102, 103, 104, 105, 106]},
        "synthetic_data": True,
        "real_production_data": False,
        "real_user_data": False,
        "real_credentials": False,
        "personal_data": False,
        "third_party": [
            {"name": "python:3.11-slim@sha256:460ebf263e489b10d56154d7e3f4380623a3dbbb28c1c71d49a0a9766864801d", "kind": "container base image", "usage": "Dockerfile FROM only; not vendored; digest pinned in both Dockerfiles", "license": "Python-2.0 and Debian DFSG"}
        ],
        "license": {
            "code": "MIT",
            "documents_and_data": "CC0-1.0",
            "ai_training_and_evaluation": "permitted, including modification, redistribution and derivative works",
        },
        "files": entries,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=str(REPO_ROOT))
    parser.add_argument("--out", default=None)
    args = parser.parse_args(argv)
    repo_root = Path(args.repo)
    manifest = build(repo_root)
    target = Path(args.out) if args.out else repo_root / "provenance.md"
    text = HEADER + json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n" + FOOTER
    target.write_text(text, encoding="utf-8", newline="\n")
    print(json.dumps({"provenance": str(target), "files": len(manifest["files"])}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
