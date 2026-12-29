#!/usr/bin/env python3
"""SearchMend grader: env quick-check, reference patch grading and empty-submission grading."""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATA = REPO_ROOT / ".data" / "archives"
COPY_ITEMS = ["searchmend", "tests", "tools", "docs", "instruction.md", "TASK.md", "README.md", "task.toml", "LICENSE", "DATA_LICENSE"]


def run(cmd, cwd=None, env=None, timeout=1200):
    started = time.monotonic()
    proc = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout)
    return proc, round(time.monotonic() - started, 3)


def tree_digest(root: Path) -> str:
    digest = hashlib.sha256()
    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        digest.update(path.relative_to(root).as_posix().encode("utf-8"))
        digest.update(path.read_bytes())
    return digest.hexdigest()


def ensure_data(data_dir: Path) -> dict:
    info = {"path": str(data_dir), "generated": False}
    if not (data_dir / "index.json").exists():
        proc, seconds = run([sys.executable, str(REPO_ROOT / "tools" / "gen_archives.py"), "--out", str(data_dir)], cwd=REPO_ROOT)
        if proc.returncode != 0:
            raise RuntimeError("generator failed: " + proc.stderr[-2000:])
        info["generated"] = True
        info["generate_seconds"] = seconds
    return info


def test_counts(output: str) -> dict:
    ran = re.search(r"Ran (\d+) tests? in", output)
    failures = re.search(r"failures=(\d+)", output)
    errors = re.search(r"errors=(\d+)", output)
    return {
        "tests_run": int(ran.group(1)) if ran else 0,
        "failures": int(failures.group(1)) if failures else 0,
        "errors": int(errors.group(1)) if errors else 0,
    }


def run_quick(data_dir: Path, log_dir: Path | None) -> tuple[dict, int]:
    data_info = ensure_data(data_dir)
    result = {
        "mode": "quick",
        "env_reproducible": False,
        "archives": 0,
        "queries_per_archive": 0,
        "generator": data_info,
        "python": sys.version.split()[0],
        "base_image": "python:3.11-slim",
    }
    index = json.loads((data_dir / "index.json").read_text(encoding="utf-8"))
    result["archives"] = len(index["archives"])
    result["queries_per_archive"] = index["queries_per_archive"]
    ok = result["archives"] == 6 and result["queries_per_archive"] == 30000
    for archive in index["archives"]:
        path = data_dir / archive["incident_id"] / "query_logs.jsonl"
        with path.open("r", encoding="utf-8") as fh:
            lines = sum(1 for _ in fh)
        if lines != result["queries_per_archive"]:
            ok = False
    tmp = Path(tempfile.mkdtemp(prefix="searchmend-repro-"))
    digests = []
    for name in ("a", "b"):
        out = tmp / name
        proc, _seconds = run(
            [sys.executable, str(REPO_ROOT / "tools" / "gen_archives.py"), "--out", str(out), "--queries", "400"],
            cwd=REPO_ROOT,
        )
        if proc.returncode != 0:
            ok = False
        digests.append(tree_digest(out) if out.exists() else "missing")
    result["determinism"] = {"queries": 400, "equal": digests[0] == digests[1]}
    ok = ok and digests[0] == digests[1]
    proc, seconds = run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests/public", "-t", ".", "-v"],
        cwd=REPO_ROOT,
    )
    counts = test_counts(proc.stderr + proc.stdout)
    result["public_tests"] = {"ran": counts["tests_run"], "failures": counts["failures"], "errors": counts["errors"], "exit_code": proc.returncode, "seconds": seconds}
    result["public_tests"]["log"] = proc.stderr[-4000:]
    ok = ok and proc.returncode == 0 and counts["tests_run"] > 0
    result["env_reproducible"] = bool(ok)
    if log_dir is not None:
        log_dir.mkdir(parents=True, exist_ok=True)
        (log_dir / "grade-quick.log").write_text(proc.stdout + proc.stderr, encoding="utf-8")
    return result, 0 if ok else 1


def prepare_workspace(tmp: Path) -> Path:
    work = tmp / "workspace"
    work.mkdir(parents=True)
    for item in COPY_ITEMS:
        source = REPO_ROOT / item
        target = work / item
        if source.is_dir():
            shutil.copytree(source, target, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        elif source.exists():
            shutil.copyfile(source, target)
    (work / "tests" / "__init__.py").write_text("", encoding="utf-8")
    return work


def _apply_unified_diff_python(work: Path, patch_path: Path) -> tuple[int, str]:
    """Minimal unified-diff applier so grading works without git (offline slim image)."""
    text = patch_path.read_text(encoding="utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
    sections = re.split(r"(?m)^diff --git .*$", text)[1:]
    if not sections:
        return 1, "no diff sections found"
    try:
        for section in sections:
            lines = section.splitlines()
            index = 0
            old_path = None
            new_path = None
            while index < len(lines) and not lines[index].startswith("@@"):
                line = lines[index]
                if line.startswith("--- "):
                    old_path = line[4:].split("\t")[0].strip()
                elif line.startswith("+++ "):
                    new_path = line[4:].split("\t")[0].strip()
                index += 1
            rel = (new_path if new_path and new_path != "/dev/null" else old_path) or ""
            for prefix in ("a/", "b/"):
                if rel.startswith(prefix):
                    rel = rel[len(prefix):]
            if not rel:
                return 1, "cannot determine target path in patch"
            target = work / rel
            original = target.read_text(encoding="utf-8").splitlines() if target.exists() else []
            result_lines = []
            position = 0
            while index < len(lines):
                line = lines[index]
                match = re.match(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", line)
                if not match:
                    index += 1
                    continue
                old_start = int(match.group(1))
                if old_start > 0:
                    old_start -= 1
                while position < old_start and position < len(original):
                    result_lines.append(original[position])
                    position += 1
                index += 1
                while index < len(lines) and not lines[index].startswith("@@"):
                    hunk_line = lines[index]
                    if hunk_line.startswith(" "):
                        if position < len(original):
                            result_lines.append(original[position])
                        position += 1
                    elif hunk_line.startswith("-"):
                        position += 1
                    elif hunk_line.startswith("+"):
                        result_lines.append(hunk_line[1:])
                    elif hunk_line.startswith("\\ No newline"):
                        pass
                    else:
                        break
                    index += 1
            result_lines.extend(original[position:])
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("\n".join(result_lines) + "\n", encoding="utf-8")
    except Exception as exc:
        return 1, "python patch apply failed: {}: {}".format(type(exc).__name__, exc)
    return 0, ""


def apply_patch(work: Path, patch_path: Path) -> tuple[int, str, str]:
    if shutil.which("git"):
        run(["git", "init", "-q"], cwd=work)
        applied, _ = run(["git", "apply", "--whitespace=nowarn", str(patch_path)], cwd=work)
        if applied.returncode == 0:
            return 0, "", "git-apply"
        git_error = (applied.stderr or applied.stdout)[-2000:]
        code, error = _apply_unified_diff_python(work, patch_path)
        if code == 0:
            return 0, "", "python-unified"
        return 1, "git: {}; python: {}".format(git_error, error), "failed"
    code, error = _apply_unified_diff_python(work, patch_path)
    return code, error, "python-unified" if code == 0 else "failed"


def _load_audit_tool():
    path = Path(__file__).resolve().parent / "audit.py"
    spec = importlib.util.spec_from_file_location("searchmend_audit_tool", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run_grading(mode: str, patch: str | None, data_dir: Path, log_dir: Path | None) -> tuple[dict, int]:
    ensure_data(data_dir)
    tmp = Path(tempfile.mkdtemp(prefix="searchmend-grade-"))
    work = prepare_workspace(tmp)
    result = {
        "mode": mode,
        "score": 0,
        "passed": False,
        "tests_run": 0,
        "failures": 0,
        "errors": 0,
        "exit_code": None,
        "patch": patch,
        "data": str(data_dir),
    }
    if patch:
        apply_exit, apply_error, method = apply_patch(work, Path(patch).resolve())
        result["patch_apply_exit"] = apply_exit
        result["patch_apply_method"] = method
        if apply_exit != 0:
            result["patch_apply_error"] = apply_error
            return result, 1
    audit_tool = _load_audit_tool()
    audit_result = audit_tool.audit_manifest(REPO_ROOT / "tools" / "starter_manifest.json", work)
    result["audit"] = {
        "clean": audit_result["clean"],
        "allowed_changed": audit_result.get("allowed_changed", []),
        "violations": audit_result["violations"],
        "audited_starter_files": audit_result.get("audited_starter_files", 0),
    }
    if log_dir is not None:
        log_dir.mkdir(parents=True, exist_ok=True)
        (log_dir / "audit-{}.json".format(mode)).write_text(json.dumps(audit_result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if not audit_result["clean"]:
        result["passed"] = False
        result["score"] = 0
        result["exit_code"] = 1
        result["audit"]["blocked"] = True
        if log_dir is not None:
            (log_dir / "grade-{}.log".format(mode)).write_text("audit blocked grading:\n" + json.dumps(audit_result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return result, 1
    env = dict(os.environ)
    env["PYTHONPATH"] = str(work)
    env["SEARCHMEND_DATA"] = str(data_dir)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    proc, seconds = run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests/hidden", "-t", ".", "-v"],
        cwd=work, env=env, timeout=1800,
    )
    output = proc.stderr + proc.stdout
    counts = test_counts(output)
    result.update(counts)
    result["exit_code"] = proc.returncode
    result["seconds"] = seconds
    result["passed"] = proc.returncode == 0 and counts["tests_run"] > 0
    result["score"] = 100 if result["passed"] else 0
    result["log_tail"] = output[-3000:]
    if log_dir is not None:
        log_dir.mkdir(parents=True, exist_ok=True)
        log_path = log_dir / "grade-{}.log".format(mode)
        log_path.write_text(output, encoding="utf-8")
        result["log"] = str(log_path)
    result["workspace"] = str(work)
    return result, 0 if result["passed"] else 1


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="SearchMend grader")
    parser.add_argument("--quick", action="store_true", help="validate reproducible environment only")
    parser.add_argument("--solution", help="grade the starter plus a unified-diff patch")
    parser.add_argument("--empty", action="store_true", help="grade the untouched starter (must fail)")
    parser.add_argument("--data", default=str(DEFAULT_DATA))
    parser.add_argument("--json-out")
    parser.add_argument("--log-dir", default=None)
    parser.add_argument("--keep-temp", action="store_true")
    args = parser.parse_args(argv)
    if sum(bool(flag) for flag in (args.quick, args.solution, args.empty)) > 1:
        parser.error("choose exactly one of --quick, --solution, --empty")
    log_dir = Path(args.log_dir) if args.log_dir else None
    if args.quick:
        result, code = run_quick(Path(args.data), log_dir)
    elif args.empty:
        result, code = run_grading("empty", None, Path(args.data), log_dir)
    elif args.solution:
        result, code = run_grading("solution", args.solution, Path(args.data), log_dir)
    else:
        result, code = run_grading("current", None, Path(args.data), log_dir)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if args.json_out:
        out = Path(args.json_out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return code


if __name__ == "__main__":
    sys.exit(main())
