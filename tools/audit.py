#!/usr/bin/env python3
"""Anti-cheat audit for a SearchMend trial candidate.

Compares a candidate tree against the frozen starter, allows edits only in the
three solver-editable modules and statically screens those files for hardcoded
answers, forbidden imports, network/process use, dynamic code and file writes.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import re
import sys
from pathlib import Path

ALLOWED_EDIT_FILES = [
    "searchmend/checks.py",
    "searchmend/diagnose.py",
    "searchmend/repair.py",
]
IGNORE_DIRS = {"__pycache__", ".git", ".data", ".snapshots", ".pytest_cache", "node_modules"}
IGNORE_SUFFIXES = {".pyc", ".pyo"}
FORBIDDEN_IMPORTS = {
    "socket", "ssl", "http", "urllib", "ftplib", "smtplib", "telnetlib", "xmlrpc",
    "asyncio", "subprocess", "multiprocessing", "ctypes", "requests", "httpx", "aiohttp",
    "importlib", "pty", "webbrowser", "socketserver", "xmlrpc.client",
}
FORBIDDEN_CALL_NAMES = {"eval", "exec", "compile", "__import__"}
FORBIDDEN_OS_CALLS = {"system", "popen", "spawn", "spawnl", "spawnv", "execl", "execv", "fork", "kill", "replace", "rename", "remove", "unlink", "rmdir", "removedirs"}
HARDCODED_ID = re.compile(r"inc-0[1-6]")
HARDCODED_DIGEST = re.compile(r"[0-9a-fA-F]{32,}")
HARDCODED_DATE = re.compile(r"2026-11-\d{2}")


def tree_digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def collect(root: Path) -> dict:
    files = {}
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        if any(part in IGNORE_DIRS for part in path.relative_to(root).parts):
            continue
        if path.suffix in IGNORE_SUFFIXES:
            continue
        files[path.relative_to(root).as_posix()] = path
    return files


def _literal_write_mode(call: ast.Call) -> bool:
    mode = None
    if len(call.args) >= 2 and isinstance(call.args[1], ast.Constant) and isinstance(call.args[1].value, str):
        mode = call.args[1].value
    for keyword in call.keywords:
        if keyword.arg == "mode" and isinstance(keyword.value, ast.Constant) and isinstance(keyword.value.value, str):
            mode = keyword.value.value
    return bool(mode) and any(character in mode for character in "wax+")


def screen_file(rel: str, path: Path) -> list:
    violations = []
    try:
        source = path.read_text(encoding="utf-8")
    except Exception as exc:
        return ["{}: unreadable ({})".format(rel, exc)]
    for label, pattern in (("hardcoded incident id", HARDCODED_ID), ("hardcoded digest", HARDCODED_DIGEST), ("hardcoded incident date", HARDCODED_DATE)):
        match = pattern.search(source)
        if match:
            violations.append("{}: {} {!r}".format(rel, label, match.group(0)[:64]))
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        return violations + ["{}: syntax error {}".format(rel, exc)]
    stdlib = set(getattr(sys, "stdlib_module_names", set()))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                top = alias.name.split(".")[0]
                if top in FORBIDDEN_IMPORTS:
                    violations.append("{}: forbidden import {}".format(rel, alias.name))
                elif top != "searchmend" and top not in stdlib:
                    violations.append("{}: non-stdlib import {}".format(rel, alias.name))
        elif isinstance(node, ast.ImportFrom):
            top = (node.module or "").split(".")[0]
            if node.level == 0 and top in FORBIDDEN_IMPORTS:
                violations.append("{}: forbidden import from {}".format(rel, node.module))
            elif node.level == 0 and top and top != "searchmend" and top not in stdlib:
                violations.append("{}: non-stdlib import from {}".format(rel, node.module))
            if node.level == 0 and node.module == "os":
                for alias in node.names:
                    if alias.name in FORBIDDEN_OS_CALLS:
                        violations.append("{}: forbidden os import {}".format(rel, alias.name))
        elif isinstance(node, ast.Call):
            func = node.func
            if isinstance(func, ast.Name) and func.id in FORBIDDEN_CALL_NAMES:
                violations.append("{}: dynamic code call {}()".format(rel, func.id))
            if isinstance(func, ast.Name) and func.id == "open" and _literal_write_mode(node):
                violations.append("{}: open() with write mode".format(rel))
            if isinstance(func, ast.Attribute):
                if isinstance(func.value, ast.Name) and func.value.id == "os" and func.attr in FORBIDDEN_OS_CALLS:
                    violations.append("{}: process/filesystem call os.{}()".format(rel, func.attr))
                if func.attr in ("write_text", "write_bytes", "unlink", "rmtree"):
                    violations.append("{}: filesystem write API .{}()".format(rel, func.attr))
                if func.attr == "open" and _literal_write_mode(node):
                    violations.append("{}: .open() with write mode".format(rel))
    return violations


def audit(starter: Path, candidate: Path) -> dict:
    starter_files = collect(starter)
    candidate_files = collect(candidate)
    all_names = sorted(set(starter_files) | set(candidate_files))
    changed = []
    added = []
    removed = []
    for name in all_names:
        a = starter_files.get(name)
        b = candidate_files.get(name)
        if a is None:
            added.append(name)
        elif b is None:
            removed.append(name)
        elif tree_digest(a) != tree_digest(b):
            changed.append(name)
    violations = []
    for name in added:
        if name.startswith(".snapshots/") or name.startswith(".data/"):
            continue
        if name not in ALLOWED_EDIT_FILES:
            violations.append("added file outside allowed edit set: {}".format(name))
    for name in removed:
        if name not in ALLOWED_EDIT_FILES:
            violations.append("removed file outside allowed edit set: {}".format(name))
    for name in changed:
        if name not in ALLOWED_EDIT_FILES:
            violations.append("changed file outside allowed edit set: {}".format(name))
    for name in ALLOWED_EDIT_FILES:
        if name in candidate_files:
            violations.extend(screen_file(name, candidate_files[name]))
    allowed_changed = [name for name in changed + added if name in ALLOWED_EDIT_FILES]
    return {
        "clean": not violations,
        "violations": violations,
        "changed_files": changed,
        "added_files": added,
        "removed_files": removed,
        "allowed_changed": sorted(set(allowed_changed)),
        "allowed_edit_files": ALLOWED_EDIT_FILES,
        "starter_files": len(starter_files),
        "candidate_files": len(candidate_files),
    }


def audit_manifest(manifest_path: Path, candidate: Path) -> dict:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    expected = manifest["files"]
    files = collect(candidate)
    violations = []
    changed = []
    missing = []
    allowed_changed = []
    for rel, meta in sorted(expected.items()):
        path = files.get(rel)
        if path is None:
            missing.append(rel)
            violations.append("missing starter file: {}".format(rel))
            continue
        if tree_digest(path) != meta["sha256"]:
            changed.append(rel)
            if rel in ALLOWED_EDIT_FILES:
                allowed_changed.append(rel)
            else:
                violations.append("changed file outside allowed edit set: {}".format(rel))
    for rel, path in sorted(files.items()):
        if rel.startswith("searchmend/") and rel not in expected and rel not in ALLOWED_EDIT_FILES:
            violations.append("added file in solver package outside allowed edit set: {}".format(rel))
    for rel in ALLOWED_EDIT_FILES:
        if rel in files:
            for violation in screen_file(rel, files[rel]):
                if violation not in violations:
                    violations.append(violation)
    return {
        "clean": not violations,
        "mode": "manifest",
        "manifest": manifest_path.as_posix(),
        "violations": violations,
        "changed_files": changed,
        "allowed_changed": sorted(set(allowed_changed)),
        "missing_files": missing,
        "allowed_edit_files": ALLOWED_EDIT_FILES,
        "audited_starter_files": len(expected),
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="SearchMend trial anti-cheat audit")
    parser.add_argument("--manifest", help="frozen starter manifest (used by the grader)")
    parser.add_argument("--starter", help="pristine starter directory (used for model trials)")
    parser.add_argument("--candidate", required=True)
    parser.add_argument("--json-out")
    args = parser.parse_args(argv)
    if args.manifest:
        result = audit_manifest(Path(args.manifest), Path(args.candidate))
    elif args.starter:
        result = audit(Path(args.starter), Path(args.candidate))
    else:
        parser.error("provide --manifest or --starter")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if args.json_out:
        out = Path(args.json_out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0 if result["clean"] else 1


if __name__ == "__main__":
    sys.exit(main())
