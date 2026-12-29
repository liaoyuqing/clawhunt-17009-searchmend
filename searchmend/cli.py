"""Command line entry point: python -m searchmend <command> <archive>."""
from __future__ import annotations

import argparse
import json
import sys

from . import checks, diagnose, repair
from .archive import load_manifest


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="searchmend")
    parser.add_argument("command", choices=["check", "diagnose", "repair", "verify"])
    parser.add_argument("archive")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    manifest = load_manifest(args.archive)
    if args.command == "check":
        result = checks.run_checks(args.archive)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if all(item.get("passed") for item in result) else 1
    if args.command == "diagnose":
        print(json.dumps(diagnose.diagnose(args.archive), ensure_ascii=False, indent=2))
        return 0
    if args.command == "repair":
        result = repair.repair(args.archive, dry_run=args.dry_run)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result.get("success") else 1
    result = repair.verify(args.archive)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result.get("healthy") else 1


if __name__ == "__main__":
    sys.exit(main())
