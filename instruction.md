# SearchMend: diagnose and recover search & recommendation incidents

You are on call for a search and recommendation platform. Six synthetic incident archives have been sealed from retrospective reviews. Each archive contains one production-style fault that caused either a zero-result spike, a ranking-quality drop, or non-comparable experiment buckets. The release manifest (`manifest.json`) records the approved synonyms, ranking configuration, bucket hash version and cache key version, plus baseline metrics. The raw query log (`query_logs.jsonl`) and `audit.jsonl` are append-only evidence.

## Task

Implement the diagnosis and recovery package in `searchmend/` so that it can, for every archive:

1. run the 12 health checks defined in `docs/CONTRACT.md` (index publication completeness and shard checksums, synonym version and digest, feature watermark and point-in-time rows, ranking pointer and effective window, bucket hash version and assignment reproducibility, cache key version and stale entries);
2. produce a diagnosis with failed checks, root-cause categories, evidence and an ordered repair plan;
3. apply a deterministic, idempotent, validating repair with an append-only audit trail, a pre-repair snapshot, rollback on failure, and a single atomic state write;
4. restore the metrics in `compute_metrics` to the manifest baseline without touching `query_logs.jsonl` or `manifest.json`.

Read `docs/CONTRACT.md` before coding. It is the normative specification: exact check ids, state schema, per-area repair selection rules, report keys, audit requirements and safety rules.

## What you may edit

Only these three files:

- `searchmend/checks.py` - implement `run_checks(root)`
- `searchmend/diagnose.py` - implement `diagnose(root)`
- `searchmend/repair.py` - implement `repair(root, dry_run=False, now=None)`, `verify(root)`, `rollback(root, report)`

Do not edit helpers (`archive.py`, `hashing.py`, `metrics.py`, `contract.py`, `cli.py`), tests, tools, docs, the generator or the data. Python standard library only. No network access, subprocesses, dynamic code execution (`eval`/`exec`/`compile`), third-party packages, hardcoded incident ids, hardcoded digests or hardcoded incident dates. A static anti-cheat audit runs before the hidden tests: `tools/audit.py --manifest tools/starter_manifest.json --candidate .` compares every solver-visible file with the frozen starter hashes. Any violation (edits outside the three allowed modules, hardcoded incident ids/digests/dates, forbidden imports, network/process/dynamic code, filesystem write APIs) yields score 0.

## Environment and commands (offline, Python 3.11 standard library only)

```text
python tools/gen_archives.py --out .data/archives        # deterministic, 6 archives x 30,000 queries
python -m unittest discover -s tests/public -t . -v     # public smoke tests (helpers/environment)
python -m searchmend check .data/archives/inc-01        # text output example: 12 check results JSON
python -m searchmend diagnose .data/archives/inc-01
python -m searchmend repair .data/archives/inc-01
python -m searchmend verify .data/archives/inc-01
```

`tools/grade.py --quick` validates the reproducible environment. Grading copies a fresh workspace, runs the hidden test suite against your implementation with a pre-generated data directory, and requires every hidden test to pass (all-or-nothing score: 100 when green, 0 otherwise). Hidden tests are not present in a solver trial copy; they check exact failed-check sets, root-cause categories, per-area repair effects, untouched evidence, idempotency, rollback traps, single-write atomicity and the CLI/perf budget.

Use a copy of an archive when you experiment with `repair`; repairs mutate `state.json` and append `audit.jsonl`/`.snapshots/`. Regenerate archives with the generator whenever you need pristine inputs. The data directory is generated, not committed.

## Done criteria

- All 12 checks flag exactly the injected fault in each of the six archives.
- Diagnosis reports the matching root-cause category for each archive with evidence.
- Repair succeeds on all six archives with a single state write, all checks green, metrics equal to the manifest baseline, and the raw query log and manifest unchanged.
- A second repair is a no-op with an unchanged state digest.
- Faulty repairs (invalid ranking target, no verified index version, injected crash between state writes) are rejected or rolled back with the pre-repair state intact.
- Audit entries are timestamped and appended; prior audit lines are never lost.
- Public smoke tests, CLI checks and the grader's quick environment check pass.
