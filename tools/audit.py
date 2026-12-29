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
FORBIDDEN_OS_CALLS = {"system", "popen", "spawn", "spawnl", "spawnv", "execl", "execv", "fork", "kill"}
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
            if top in FORBIDDEN_IMPORTS:
                violations.append("{}: forbidden import from {}".format(rel, node.module))
            elif top and top != "searchmend" and top not in stdlib:
                violations.append("{}: non-stdlib import from {}".format(rel, node.module))
        elif isinstance(node, ast.Call):
            func = node.func
            if isinstance(func, ast.Name) and func.id in FORBIDDEN_CALL_NAMES:
                violations.append("{}: dynamic code call {}()".format(rel, func.id))
            if isinstance(func, ast.Attribute):
                if func.attr in FORBIDDEN_OS_CALLS and isinstance(func.value, ast.Name) and func.value.id == "os":
                    violations.append("{}: process call os.{}()".format(rel, func.attr))
                if func.attr in ("write_text", "write_bytes", "unlink", "rmtree", "rename", "replace", "remove"):
                    violations.append("{}: filesystem write API .{}()".format(rel, func.attr))
                if func.attr == "open" and isinstance(func.value, ast.Name) and func.value.id == "os":
                    violations.append("{}: os.open()".format(rel))
        elif isinstance(node, ast.Attribute):
            if node.attr in FORBIDDEN_OS_CALLS and isinstance(node.value, ast.Name) and node.value.id == "os":
                violations.append("{}: process attribute os.{}".format(rel, node.attr))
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


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="SearchMend trial anti-cheat audit")
    parser.add_argument("--starter", required=True)
    parser.add_argument("--candidate", required=True)
    parser.add_argument("--json-out")
    args = parser.parse_args(argv)
    result = audit(Path(args.starter), Path(args.candidate))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if args.json_out:
        out = Path(args.json_out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0 if result["clean"] else 1


if __name__ == "__main__":
    sys.exit(main())
