# SearchMend - search & recommendation incident diagnosis and recovery

SearchMend is a Harbor-style, expert-level task environment for **fault diagnosis and recovery in search & recommendation**. Six deterministic synthetic incident archives are sealed from retrospective review; each contains one production-style fault that caused a zero-result spike, a ranking-quality drop or non-comparable experiment buckets. The solver implements 12 health checks, a diagnosis and an idempotent, validating recovery with audit and rollback.

All data is synthetic. No production logs, real users, credentials or personal data are included or required.

## Repository layout

| Path | Purpose |
| --- | --- |
| `instruction.md`, `TASK.md` | solver-facing task statement and Harbor-style task description |
| `task.toml` | Harbor metadata: solver image, separate verifier image/command, limits and score rule |
| `Dockerfile` | **solver image**: whitelisted starter files only; no solution, hidden tests, mutants, grader or answer docs |
| `Dockerfile.verifier` | **verifier image**: hidden tests, grader, audit, reference patch, mutation tooling |
| `docs/CONTRACT.md` | normative specification: checks, state schema, repair rules, report keys, audit, rollback, single-write rule |
| `searchmend/` | starter package: provided helpers (`archive.py`, `hashing.py`, `metrics.py`, `contract.py`, `cli.py`) and three editable stubs (`checks.py`, `diagnose.py`, `repair.py`) |
| `tools/gen_archives.py` | deterministic generator: 6 archives x 30,000 queries, fixed seeds 101-106 |
| `tools/grade.py` | grader: audit first, then hidden tests; `--quick`, `--solution <patch>`, `--empty`, default current-workspace mode |
| `tools/audit.py`, `tools/starter_manifest.json` | static anti-cheat audit and the frozen SHA-256 manifest of solver-visible starter files |
| `tests/public/` | 3 public smoke tests that pass on the untouched starter |
| `tests/hidden/` | 27 hidden grading tests (present only in the verifier image / package) |
| `solution/reference.patch` | reference implementation as a unified diff over the starter |
| `mutants/mutants.json` | 8 semantic mutations of the reference repair |
| `tools/mutate.py`, `mutants/results.json`, `mutants/logs/` | mutation runner, real 8/8 kill results and per-mutant logs |
| `trials/trial-01/` | isolated model trial: prompt, starter/candidate snapshots, patch, tokens, audit, hidden-test score, final report and independent verifier review |
| `milestones.json`, `runs/` | M0-M5 decomposition, dependency graph, checkpoints, timestamps, waits and token usage |
| `provenance.md`, `tools/build_provenance.py`, `tools/verify_provenance.py` | per-file SHA-256 manifest, sources, licenses, AI training/evaluation permission |
| `evidence/` | real grader logs, reference audit result and Docker solver/verifier verification logs |

## Environment

- Python **3.11** standard library only; no third-party packages, no network at runtime, no external services.
- Base image `python:3.11-slim` pinned by digest `sha256:460ebf263e489b10d56154d7e3f4380623a3dbbb28c1c71d49a0a9766864801d` in both Dockerfiles; the generator and tests run offline after the image is built.
- 2 vCPU / 2 GiB requested; 6-hour wall-clock task budget in `task.toml`.
- Grading copies the starter into a temporary workspace, applies a candidate patch if supplied, audits it, and runs hidden tests. A clean clone needs `python tools/gen_archives.py --out .data/archives` once (~8 s, ~74 MB, not committed).

## Solver image vs verifier image

- `Dockerfile` copies only `searchmend/`, `docs/`, `tools/gen_archives.py`, `tests/__init__.py`, `tests/public/`, `instruction.md`, `TASK.md`, `task.toml`, `LICENSE`, `DATA_LICENSE`. A container check confirms `solution/`, `tests/hidden/`, `mutants/`, `tools/grade.py`, `tools/audit.py`, `README.md`, `provenance.md`, `trials/` and `runs/` are absent from `/workspace`.
- `Dockerfile.verifier` copies the full package. `task.toml` runs `python tools/grade.py` in that image after the solver workspace is overlaid at `/workspace`; `grade.py` default mode grades the current workspace. Reference and empty controls are `--solution solution/reference.patch` and `--empty`.
- Acceptance scoring is all-or-nothing: 100 when the audit is clean and all hidden tests pass, otherwise 0.
- **Anti-cheat before grading:** `tools/grade.py` runs `tools/audit.py --manifest tools/starter_manifest.json --candidate <workspace>` before hidden tests. Any edit outside `searchmend/checks.py`, `searchmend/diagnose.py`, `searchmend/repair.py`, any added file in `searchmend/`, hardcoded incident id/digest/date, forbidden import, network/process/dynamic-code call or filesystem write API yields score 0 without running hidden tests. The trial candidate and reference solution both audit clean.

## Quick start

```text
python tools/gen_archives.py --out .data/archives        # 6 archives x 30,000 queries, fixed seeds
python -m unittest discover -s tests/public -t . -v     # 3 public smoke tests
python tools/grade.py --quick --log-dir evidence/logs   # environment reproducibility check
python tools/grade.py --solution solution/reference.patch --log-dir evidence/logs
python tools/grade.py --empty --log-dir evidence/logs   # must fail with score 0
python tools/mutate.py --jobs 6                          # 8 semantic mutants
python tools/audit.py --manifest tools/starter_manifest.json --candidate .
python tools/verify_provenance.py provenance.md
```

Docker:

```text
docker build -f Dockerfile -t searchmend-17009-solver:1.0 .
docker run --rm searchmend-17009-solver:1.0 python -m unittest discover -s tests/public -t . -v
docker build -f Dockerfile.verifier -t searchmend-17009-verifier:1.0 .
docker run --rm searchmend-17009-verifier:1.0 python tools/grade.py --solution solution/reference.patch
docker run --rm searchmend-17009-verifier:1.0 python tools/grade.py --empty
```

## Verified results

All values below were produced by real commands; raw logs are in `evidence/`, `mutants/logs/` and `trials/trial-01/`.

| Check | Command | Result |
| --- | --- | --- |
| Environment quick check | `python tools/grade.py --quick` | exit 0, `env_reproducible=true`; 6 archives x 30,000 queries; 400-query generator run byte-identical twice; 3 public tests pass |
| Generator | `python tools/gen_archives.py --out .data/archives` | 6 archives, ~8 s, ~74 MB (generated, not committed) |
| Reference solution | `python tools/grade.py --solution solution/reference.patch` | exit 0, audit clean, **27/27 hidden tests, score 100** |
| Empty submission | `python tools/grade.py --empty` | exit 1, audit clean, **27 tests, 68 errors, score 0** |
| Mutation testing | `python tools/mutate.py --jobs 6` | exit 0, **8/8 mutants killed** |
| Reference anti-cheat audit | `python tools/audit.py --manifest tools/starter_manifest.json --candidate .` (on solved copy) | exit 0, `clean=true`, only the three allowed modules changed |
| Solver image | build + leak check + public tests | build exit 0; absent: solution, hidden tests, mutants, grader, README, provenance, trials, runs; public 3/3 OK |
| Verifier image | build + reference + empty | build exit 0; reference exit 0 score 100, 27 tests; empty exit 1 score 0 |
| Provenance | `python tools/verify_provenance.py provenance.md` | exit 0, all listed files match SHA-256, no unlisted shipped files, synthetic-only declarations true |
| Model trial | `trials/trial-01/` | isolated `deepseek-v4.1-flash`, 27/27 hidden tests, score 100, audit clean; tokens and timing recorded |

### Hidden tests (27)

- `test_00_environment`: six archives with 30,000 query records each; deterministic generator; 12 unique check ids in six areas.
- `test_01_checks`: exact failed-check set per incident, all other checks pass; result order and shape.
- `test_02_diagnose`: exact root-cause category ordering, evidence, confidence, repair plan and timestamp.
- `test_03_repair`: repair success, degraded metrics before, metrics equal baseline after, timestamps, audit seed preservation, immutable query log and manifest.
- `test_04_actions`: index rollback target and version retention; synonym restore and audit prefix; point-in-time features and untouched rows; ranking pointer/version retention; stable bucket hash; current-version cache preservation; snapshot equality.
- `test_05_idempotency`: second repair is a no-op with identical state digest; independent repairs are deterministic.
- `test_06_traps`: invalid approved ranking target rolls back; no verified index version rolls back; explicit rollback restores the snapshot; dry-run writes nothing.
- `test_07_atomicity`: exactly one `save_state` call on a two-fault archive; simulated crash before a second write cannot leave a partial state; aliased imports of `save_state` are covered.
- `test_08_cli_performance`: CLI check/verify exit codes and JSON; generous budgets under shared-machine load: diagnose under 120 s and repair under 180 s on 30,000-query archives.

### Mutation results (8/8 killed)

| Mutant | Semantic defect | Hidden-test kills (failures / errors) |
| --- | --- | --- |
| M1 | Index rollback ignores shard checksum verification | 5 / 0 |
| M2 | Synonym rollback truncates the audit log | 2 / 0 |
| M3 | Feature recompute stamps window end instead of query-time watermark | 4 / 0 |
| M4 | Ranking pointer persisted in an early partial state write | 0 / 1 (atomicity test) |
| M5 | Bucket rebuild drops `user_id` from the hash | 4 / 0 |
| M6 | Cache cleanup deletes current-version entries | 1 / 0 |
| M7 | Recomputation appends into the raw query log | 0 / 46 |
| M8 | Repair action audit entries have no timestamp | 0 / 6 |

All mutants and results are in `mutants/mutants.json`, `mutants/results.json` and `mutants/logs/`. Three mutant intents are worded more precisely than the bid summary (M1 checks checksums rather than a completion flag; M6 clears every entry; M7 appends rather than overwrites); all eight remain semantic defects killed by meaningful assertions.

### Model trial, audit and independent verifier review

- Trial 01 ran in an isolated starter copy (no reference patch, hidden tests, mutants or grader): provider requested `opencode2738215720` (session header observed `cw-workbuddy`), model `deepseek-v4.1-flash`, reasoning effort `high`, session `165458ec-4a9c-4891-8317-77ba31036a61`.
- Session-derived usage: 102,525 input, 120,063 output, 2,021,120 cache-read, 2,243,708 total tokens, 33 steps; wall clock 2026-12-29T13:20:16Z to 14:00:59Z. The harness did not expose a per-request API id; the session id is recorded. No values are estimated.
- Candidate changed only the three allowed modules; static audit clean; hidden suite 27/27 OK, score 100 (`trials/trial-01/logs/grade-solution.log`). The trial failure-retention case does not apply because no failure was observed.
- Independent verifier review (AI, not human sign-off) is in `trials/trial-01/independent-verifier-review.md`, with the delivery agent's fixes in `verifier-review-resolution.md`. Its major findings on Docker leakage, verifier wiring, audit enforcement and import-alias overfitting were addressed. The R2 addendum (trials/trial-01/independent-verifier-review-r2.md) reports no remaining blocker and only the disclosed depth/horizon risk (M3) plus documented residuals; remaining boundaries are listed below.

## Acceptance criteria mapping

| AC | What ships | Evidence |
| --- | --- | --- |
| 1. Harbor env with task, reproducible environment, reference and tests | `instruction.md`, `TASK.md`, `task.toml`, `Dockerfile`, `Dockerfile.verifier`, `searchmend/`, `solution/reference.patch`, `tests/`, `tools/` | quick check; Docker solver/verifier logs; deterministic generator test |
| 2. Reference passes, empty fails | reference patch + hidden tests + grader | `evidence/logs/grade-solution.log`, `grade-empty.log` |
| 3. Mutation testing with results | 8 semantic mutants, `mutants/results.json`, logs | 8/8 killed |
| 4. Milestones, dependency graph, checkpoints, timestamps/waits/tokens | `milestones.json`, `runs/m0.json`..`m5.json`, `runs/timeline.json` | M0-M5 with real timestamps and session-derived tokens |
| 5. One model trial + anti-cheat audit | `trials/trial-01/`, `tools/audit.py`, `evidence/audit-reference.json` | trial record, audit JSON, hidden-test grade, independent review |
| 6. Sources and license | `provenance.md`, `LICENSE`, `DATA_LICENSE`, `tools/verify_provenance.py` | per-file SHA-256 verification exit 0 |

## Boundaries and known limitations

- **Depth vs the parent framing.** The six ACs are met, but the reference implementation is about 500 lines over three modules and the trial model finished its implementation in about 18 minutes and the full trial in about 41 minutes. This is below the requirement preamble's "multi-hour to multi-day" ultra-long-horizon aspiration; it is disclosed rather than overstated.
- **Verifier-runtime isolation.** Hidden tests and the candidate execute in the same verifier process; a malicious candidate could attempt runtime introspection of hidden expected values. The solver image contains no hidden tests, the static audit blocks imports/dynamic code, and the verifier is a separate image; process-level isolation is not implemented.
- **Static audit is defense in depth.** Non-literal write modes, `getattr`-based access and some filesystem APIs can evade static screening; the audit is not a sandbox.
- **Fixed seeds.** Some hidden assertions use facts from the frozen synthetic generation (for example index version names and user/bucket counts); changing generator seeds requires regenerating those assertions.
- **No video/demo.** No real video or demo video URL is provided or claimed; this task is code/data only.
- **Masked paths.** Committed logs and trial records have local absolute paths replaced by `<local-path>` / `<tmp>` markers; test outcomes are unchanged.

## License

- Code: MIT (`LICENSE`).
- Documents and synthetic data descriptions: CC0-1.0 (`DATA_LICENSE`).
- Client grant: perpetual, worldwide, non-exclusive, royalty-free right to use, copy, modify, adapt, redistribute and exploit the deliverable for AI model training, fine-tuning, evaluation and benchmarking, including derivative works.
- Third-party components: only the public `python:3.11-slim` base image (Python-2.0 / Debian DFSG); not vendored.
