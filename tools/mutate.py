#!/usr/bin/env python3
"""Apply each semantic mutant to a freshly solved workspace and check that hidden tests kill it."""
from __future__ import annotations

import argparse
import concurrent.futures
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
COPY_ITEMS = ["searchmend", "tests", "tools", "docs", "instruction.md", "TASK.md", "README.md", "task.toml"]


def prepare_workspace(patch: Path) -> Path:
    tmp = Path(tempfile.mkdtemp(prefix="searchmend-mutant-"))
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
    subprocess.run(["git", "init", "-q"], cwd=work, check=True)
    applied = subprocess.run(["git", "apply", "--whitespace=nowarn", str(patch)], cwd=work, capture_output=True, text=True)
    if applied.returncode != 0:
        raise RuntimeError("reference patch failed to apply: " + applied.stderr)
    return work


def run_one(mutant: dict, patch: str, data_dir: Path, log_dir: Path) -> dict:
    record = {
        "id": mutant["id"],
        "name": mutant["name"],
        "target": mutant["target"],
        "description": mutant["description"],
        "applied": False,
        "killed": False,
        "exit_code": None,
        "tests_run": 0,
        "failures": 0,
        "errors": 0,
    }
    work = prepare_workspace(Path(patch))
    try:
        target = work / mutant["target"]
        text = target.read_text(encoding="utf-8")
        for replacement in mutant["replacements"]:
            count = text.count(replacement["old"])
            if count != 1:
                record["apply_error"] = "old snippet found {} times".format(count)
                break
            text = text.replace(replacement["old"], replacement["new"], 1)
        else:
            target.write_text(text, encoding="utf-8")
            record["applied"] = True
        if record["applied"]:
            env = dict(os.environ)
            env["PYTHONPATH"] = str(work)
            env["SEARCHMEND_DATA"] = str(data_dir)
            env["PYTHONDONTWRITEBYTECODE"] = "1"
            started = time.monotonic()
            proc = subprocess.run(
                [sys.executable, "-m", "unittest", "discover", "-s", "tests/hidden", "-t", ".", "-v"],
                cwd=work, env=env, capture_output=True, text=True, timeout=1800,
            )
            record["seconds"] = round(time.monotonic() - started, 3)
            output = proc.stderr + proc.stdout
            ran = re.search(r"Ran (\d+) tests?", output)
            failures = re.search(r"failures=(\d+)", output)
            errors = re.search(r"errors=(\d+)", output)
            record["tests_run"] = int(ran.group(1)) if ran else 0
            record["failures"] = int(failures.group(1)) if failures else 0
            record["errors"] = int(errors.group(1)) if errors else 0
            record["exit_code"] = proc.returncode
            record["killed"] = proc.returncode != 0 and (record["failures"] + record["errors"]) > 0
            log_path = log_dir / "{}.log".format(mutant["id"])
            log_path.write_text(output, encoding="utf-8")
            record["log"] = log_path.relative_to(REPO_ROOT).as_posix()
    finally:
        shutil.rmtree(work.parent, ignore_errors=True)
    return record


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mutants", default=str(REPO_ROOT / "mutants" / "mutants.json"))
    parser.add_argument("--patch", default=str(REPO_ROOT / "solution" / "reference.patch"))
    parser.add_argument("--data", default=str(REPO_ROOT / ".data" / "archives"))
    parser.add_argument("--out", default=str(REPO_ROOT / "mutants" / "results.json"))
    parser.add_argument("--log-dir", default=str(REPO_ROOT / "mutants" / "logs"))
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--only")
    args = parser.parse_args(argv)
    spec = json.loads(Path(args.mutants).read_text(encoding="utf-8"))
    mutants = [m for m in spec["mutants"] if not args.only or m["id"] == args.only]
    data_dir = Path(args.data).resolve()
    if not (data_dir / "index.json").exists():
        subprocess.run([sys.executable, str(REPO_ROOT / "tools" / "gen_archives.py"), "--out", str(data_dir)], cwd=REPO_ROOT, check=True)
    log_dir = Path(args.log_dir)
    log_dir.mkdir(parents=True, exist_ok=True)
    started_all = time.monotonic()
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, args.jobs)) as pool:
        futures = {pool.submit(run_one, mutant, args.patch, data_dir, log_dir): mutant for mutant in mutants}
        for future in concurrent.futures.as_completed(futures):
            record = future.result()
            results.append(record)
            print("{} {} killed={} tests={} failures={} errors={}".format(
                record["id"], record["name"], record["killed"], record["tests_run"], record["failures"], record["errors"]
            ), flush=True)
    results.sort(key=lambda item: item["id"])
    killed = sum(1 for item in results if item["killed"])
    summary = {
        "schema": "searchmend-mutation-results-v1",
        "total": len(results),
        "killed": killed,
        "survived": [item["id"] for item in results if not item["killed"]],
        "applied": sum(1 for item in results if item["applied"]),
        "jobs": max(1, args.jobs),
        "seconds": round(time.monotonic() - started_all, 3),
        "mutants": results,
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"total": summary["total"], "killed": summary["killed"], "survived": summary["survived"], "seconds": summary["seconds"]}))
    return 0 if killed == len(results) and killed == 8 and all(item["applied"] for item in results) else 1


if __name__ == "__main__":
    sys.exit(main())
