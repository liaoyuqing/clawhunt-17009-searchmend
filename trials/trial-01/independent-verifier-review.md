# Independent Verifier Review — pid 17009 (SearchMend)

- **Review timestamp (final snapshot):** 2026-12-29T21:57:30+08:00 (2026-12-29T13:57:30Z, Asia/Shanghai)
- **Reviewer:** independent verifier subagent (AI); read-only on the reviewed repository. All test runs used temp copies; only this report was written.
- **Scope:** `delivery/work/17009/repo` at the snapshot above, `REQUIREMENT.md`, `17009-proposal.md`, the 8 mutants/logs, hidden + public tests, tools (`grade.py`, `audit.py`, `mutate.py`, `gen_archives.py`, `verify_provenance.py`), and `audit-ref/candidate` / `trials/trial-01`.
- **Conclusion: NEEDS FIXES — 1 blocker, 4 majors, 5 minors, 3 nits.** Several issues were fixed mid-review (see 3.1); the remaining blocker is missing AC4/AC5/AC6 evidence files.

## 1. Commands run and observed results

| Command | Observed |
| --- | --- |
| `python tools/grade.py --solution solution/reference.patch --log-dir <local-path>` | exit 0, `score=100`, `Ran 27 tests`, `OK`, 124.421 s, patch apply `git-apply` |
| `python tools/grade.py --empty` (same temp log dir) | exit 1, `score=0`, 27 tests, `errors=68`, 49.453 s (stubs raise NotImplementedError) |
| `python tools/grade.py --quick` (same temp log dir) | exit 0, `env_reproducible=true`, 6 archives x 30,000 queries, 400-query determinism `equal=true`, public 3/3 OK |
| Hidden suite against **independent trial candidate** (`trials/trial-01/candidate` modules copied to temp, not the reference) | exit 0, `Ran 27 tests in 267.969s`, `OK` |
| `python tools/audit.py --starter trials/trial-01/starter --candidate audit-ref/candidate` | `clean=true`, only the 3 allowed modules changed |
| `python tools/audit.py --starter trials/trial-01/starter --candidate trials/trial-01/candidate` (after tools/audit.py 21:46 update) | `clean=true` |
| Mutant logs parsed (`FAIL:`/`ERROR:` + summary, python) | M1 5F, M2 2F, M3 4F, M4 1E, M5 4F, M6 1F, M7 46E, M8 6E; 8/8 killed, matches `mutants/results.json` |
| Hygiene scan over 56 text files (excl. `.git`, `.data`, `__pycache__`, `*.pyc`) | 0 credential patterns (`platform-key-prefix`, `github-token-prefix`, `auth-header`, `AKIA`), 0 `loopback-address`/`loopback-host`, 0 email/phone, 0 to-do-marker/reserved-word; local Windows paths only in logs (see m1) |
| Archive-state inspection with Python | inc-01 highest verified index = `idx-v3`; inc-02 only `synonyms.entries_match_digest` fails; inc-03 has 5,002 valid existing feature rows, 24,998 missing, 0 invalid existing rows; inc-04 pointer `rank-v5`; inc-05 hash `v1`; inc-06 2,000 current-version cache entries |
| Static inspection of `Dockerfile`, `Dockerfile.verifier`, `task.toml`, `.dockerignore` (after 21:55) | solver image now whitelists only `searchmend/`, `docs/`, `tools/gen_archives.py`, `tests/public/`, tests `__init__`, instruction/TASK/task.toml/LICENSE/DATA_LICENSE; verifier image is separate |

Docker build/run was **not** re-executed by me (avoiding state mutation; no Docker verification was available in the snapshot evidence for the new files).

## 2. AC coverage vs REQUIREMENT.md

| AC | Status at snapshot | Evidence / gap |
| --- | --- | --- |
| AC1 Harbor env: task, env, reference, judge tests, reproducible | **PASS (code; Docker re-run pending)** | instruction/TASK/task.toml/Dockerfile/CONTRACT, reference, tests, quick check reproducible. The 21:55 Docker split fixes the earlier answer leak; `Dockerfile:11-20` whitelist and `tests/public` only. New split images have not been built/evidenced since the change. |
| AC2 reference passes, empty fails | **PASS** | independently re-run: 27/27 score 100; empty score 0, exit 1. |
| AC3 mutation testing with results | **PASS (minor caveat)** | 8 mutants, 8/8 killed, real logs; mapping wording differs from proposal for M1/M6/M7 (m3). |
| AC4 milestones, dependency graph, checkpoints (+ timestamps/waits/tokens) | **INCOMPLETE** | `milestones.json` present with M0-M5, edges, checkpoints; but `runs/` is **empty** and milestones cite `runs/m1.json`..`runs/m5.json`; README cites `runs/timeline.json` — no timestamps/waits/tokens shipped (B1). |
| AC5 one model trial + anti-cheat audit with record | **INCOMPLETE** | `audit-ref` audit exists and is clean; trial starter/candidate exist under `work/trials/trial-01`, but **no trial output/report/tokens/score/audit record is in repo** (`repo/trials/` empty); README claims it (B1). |
| AC6 sources and licenses | **INCOMPLETE** | LICENSE (MIT), DATA_LICENSE (CC0), source declarations in README; **`provenance.md` is absent** though README/milestones claim SHA-256 verification exit 0 (B1). |

## 3. Findings by severity

### 3.1 Fixed during this review (originally blockers; verified)
- **Docker answer leak (fixed 21:55:10):** previous `Dockerfile:8` `COPY . /workspace` included `solution/`, `tests/hidden/`, `mutants/`, README. Now `Dockerfile:11-20` copies only solver-visible files; hidden tests/solution moved to `Dockerfile.verifier` (`task.toml:29`).
- **Verifier wiring (fixed 21:55:10):** previous `task.toml:26` ran `grade.py --solution solution/reference.patch` (reference self-test). Now `task.toml:30` = `python tools/grade.py` (current-workspace mode) with reference/empty controls at `:31-32`.
- **Audit false positive (fixed 21:46):** old `audit.py:90` flagged any `.replace()`/`.remove()` as a filesystem write; it flagged the trial candidate's legitimate `datetime.replace(tzinfo=...)`. New `audit.py:31,93-109` scopes OS calls and catches literal write-mode `open()`; both reference and trial candidates now audit `clean=true`.

### BLOCKER

**B1 — AC4/AC5/AC6 evidence records are missing at the final snapshot.**
- `provenance.md` absent in `repo/` (`Test-Path` false at 21:57:30); `README.md:25,45,104`, `milestones.json:147-148` and proposal AC6 require it; `tools/verify_provenance.py` cannot be run without it.
- `repo/runs/` empty; `milestones.json:77-80,92-96,109-113,126-130,143-149` cite `runs/m1.json` … `runs/m5.json`; `README.md:64` cites `runs/timeline.json`. No delivered milestone timestamps, waits or token records.
- `repo/trials/` empty; `README.md:23,52,93,103` claim `trials/trial-01/` contains prompt, candidate, tokens, audit and grading record. `work/17009/trials/trial-01/` has only `candidate/`, `starter/`, `trial-start.txt`, `TRIAL_PROMPT.txt` — no final model report, token counts, audit JSON or hidden-test score. AC5 is not evidenced.
These are delivery gaps, not code defects; they must be shipped (or the AC mapping corrected) before handback.

### MAJOR

**M1 — Hidden `test_07_atomicity` assumes the reference's `save_state` import name, beyond the contract.**
`tests/hidden/test_07_atomicity.py:34-40` patches only `searchmend.archive.save_state` and, if present, `searchmend.repair.save_state`; `:45` asserts `len(calls)==1`. A contract-conforming implementation that imports `save_state` under an alias (`from .archive import save_state as persist`), or resolves it dynamically, still makes exactly one `save_state` call but the mock sees 0 → FAIL. Reproduced in a temp copy: changing only the import to an alias made `test_07` fail. `docs/CONTRACT.md` mandates one call to `archive.save_state`, not a particular local binding. Fix: assert behavior (single atomic write / no partial state on injected second write) or patch at a boundary that survives aliasing (e.g. patch `archive.save_state` before importing repair, or reload under patch).

**M2 — Anti-cheat is not enforced during grading; hidden expected answers are importable by candidate code.**
`instruction.md:24` and `docs/CONTRACT.md:111` state the static audit is part of grading; `tools/grade.py:201-245` never imports/calls `tools/audit.py`. Hidden tests ship in the same workspace (`grade.py:107-118`) and `tests/hidden/support.py:16-23` exposes `EXPECTED`; the test process has the workspace on `sys.path`, so candidate modules can `import tests.hidden.support` at grade time and read exact expected failed-check sets without implementing checks. The audit would flag that import if it were run, but it is not. Add an audit step to grading (and a test that mutates forbidden files) or isolate hidden test data from the candidate process; otherwise the anti-cheat claim is not true and the benchmark is bypassable.

**M3 — Task depth does not match the requirement's “Ultra Long Horizon / 数小时到数天” and “难度来自工程内部相互依赖”.**
The deliverable is three modules against a fully enumerated 12-check contract (~300–500 lines of reference logic). The independent model trial started 21:20:16 and had all three solver modules written by 21:38 (+08), and then passed 27/27 hidden tests. No multi-service engineering, no open-ended diagnosis ambiguity, no real multi-hour dependency chain. A buyer who contracted an expert ultra-long-horizon task may reject this as a short specification-following exercise. This is a requirements-fit risk, not a test bug.

**M4 — Final state is uncommitted; only the baseline commit exists.**
`git log --oneline` at snapshot: `0e8e51b starter: SearchMend task skeleton...`; `git status --short` shows `README.md`, `milestones.json`, `evidence/`, `mutants/results.json`, `mutants/logs/`, `solution/`, `.dockerignore`, `Dockerfile.verifier` untracked, and `searchmend/{checks,diagnose,repair}.py`, `Dockerfile`, `task.toml`, all hidden tests and `tools/{audit,grade,mutate}.py` modified but uncommitted. If handback/publish uses the git tree, the working deliverables would be omitted. Commit or package from the working tree explicitly.

### MINOR

**m1 — Local absolute paths leaked in committed evidence/mutant logs (hygiene).**
No credentials, loopback-host, email/phone or reserved-word strings in source/docs/tests. But logs contain: `evidence/logs/grade-empty.log:87ff` (`<local-path>`, `<local-path>`), `evidence/logs/grade-quick.log:2` (`<local-path>`, `<local-path>` from an unclosed-file `ResourceWarning` at `tests/public/test_smoke.py:37`), and `mutants/logs/M1..M8.log` (`<local-path>`). Regenerate logs with temp paths scrubbed or avoid committing machine paths.

**m2 — README/milestones overstate evidence currently in the package.**
`README.md:52` says “All values below were produced by real commands; raw logs are in ... `trials/trial-01/`”; `:93` describes a completed trial and independent review; `:62-63` cite Docker build/run but no Docker logs are under `repo/evidence/` (only `grade-solution/empty/quick.log` + `audit-reference.json`). Audit is clean for the reference and (after 21:46) for the trial candidate, but the trial record itself is absent (B1). Keep the README synced with shipped evidence.

**m3 — Mutant-to-proposal mapping is approximate for 3 of 8.**
Proposal AC3 intents: “索引回滚未校验分片完成标记” → M1 ignores **shard checksums** (not completion flag); “缓存清理误删未涉版本” → M6 **clears every entry** including current-version; “重算结果覆盖原查询日志” → M7 **appends** a line rather than overwriting. All 8 are nevertheless semantically meaningful and killed (`mutants/results.json:4-7`; logs parsed). M2/M3/M4/M5/M8 map directly.

**m4 — Hidden tests hardcode data facts from fixed seeds.**
`test_04_actions.py:16` (`idx-v3`), `:56` (ranking set), `:66-70` (`exp-searchmend-01`, 2,000 users, 10 buckets), `:40`/`:45` (`30000`, hardcoded `900` instead of `manifest.feature_policy.max_lag_seconds`). This is not reference-internal overfitting, but any generator/seed change silently breaks the hidden suite. Derive these from `manifest.json`/generator where practical.

**m5 — Remaining static-audit gaps after the 21:46 fix.**
`tools/audit.py` now catches `from os import system` and literal write-mode `open()` (`:93-109`), and the `.replace()`/`.remove()` false positives that flagged the trial candidate's `datetime.replace(tzinfo=...)` are fixed (verified: candidate clean). Remaining bypasses: non-literal modes (`m='w'; open(p,m)`), `os.open(..., os.O_WRONLY)`, `shutil.move/copy`, `getattr(os,'system')`/`builtins.eval`, and `.data/` is excluded from comparison (`:23,131`) despite “no edits to data”; `HARDCODED_ID` flags `inc-01..06` even in comments. These are defense-in-depth only while M2 stands.

### NIT

- **n1:** `grade.py --quick` writes `evidence/logs/grade-quick.log` by default (mutates the repo during a “quick” check). Use an explicit output dir or default outside the tracked tree.
- **n2:** `tests/public/test_smoke.py:37` leaves a file handle unclosed → `ResourceWarning` and local path in logs (ties to m1). Use a `with` block.
- **n3:** `Dockerfile:2` and `Dockerfile.verifier:2` use the floating tag `python:3.11-slim` rather than a digest; reproducibility claim is tag-dependent. Pin a digest if bit-reproducibility of the image matters.

## 4. Hidden-test fairness / overfitting assessment

- **Strong positive:** an independent implementation written by another model in isolation (`trials/trial-01/candidate`, no reference/hidden tests) passed **all 27 hidden tests**. This is direct evidence the suite is not overfit to reference internals for the normal path.
- Checks/tests reviewed line-by-line (all 9 hidden modules): check ids/order/shape, failure sets, category mapping, repair metrics, audit prefix/append, untouched evidence, idempotency, traps, single-write, CLI/perf all map to `docs/CONTRACT.md`. Feature-row preservation is consistent: inc-03 has only valid existing rows plus missing rows, so the hidden “old rows unchanged” assertion does not conflict with the contract's “invalid rows may be repaired” rule.
- **Atomicity overfit (M1)** is the only concrete contract-conforming path that fails for an import-name reason; it is narrow but real and all-or-nothing scoring makes it costly.
- **Trap tests** require `rolled_back=true` even when validation fails before any write; that is explicitly required by `CONTRACT.md` §3.1, so tests are defensible; the independent candidate passed them.
- **Audit tests** only assert seed-prefix preservation and parseable timestamps; they do not cover pure-function no-write checks or `--dry-run` snapshot absence beyond `test_06`; adequate for contract.
- **Mutation kill quality:** each mutant is killed by at least one assertion tied to its defect (index target/checksum, audit preservation, point-in-time watermark, single write, bucket hash, cache preservation, query-log hash, timestamp parse). M7's 46 errors are mostly cascading metric/parse failures, but `test_query_log_and_manifest_are_not_rewritten` directly kills it. 8/8 results are credible.
- **Determinism/isolation:** hidden tests copy pristine archives to a per-test temp root and cache repaired copies; no cross-test data mutation observed. Generator is deterministic (verified twice). Tests read shared `SEARCHMEND_DATA` only read-only.

## 5. Positive verifications (green)

- Reference re-run: 27/27, score 100 (independently reproduced). Empty: score 0, exit 1. Quick: `env_reproducible=true`.
- Independent trial candidate: 27/27 hidden tests OK in a temp copy.
- Audit on reference candidate and (post-fix) trial candidate: clean=true; only the 3 allowed modules changed.
- 8/8 mutants killed with logs; results.json consistent with log summaries.
- Hygiene: no credentials, auth-header headers, loopback-host, mail/phone, or reserved-word words in source; all data synthetic; MIT/CC0 + explicit AI-training grant present; generator seeds fixed 101–106, 30k queries x 6.
- Mid-review fixes to Docker split, verifier wiring and audit false positive were applied and statically re-checked.

## 6. Required actions before main-session review

1. **Ship AC4/AC5/AC6 records (B1):** `provenance.md` (build + verify exit 0), `runs/` milestone/timeline records, and the complete `trials/trial-01/` record (final output, tokens, audit, hidden-test score); update README/milestones to match shipped files.
2. **Re-run Docker verification for the new split images** (solver `Dockerfile`, verifier `Dockerfile.verifier`) and record the build/run + confirm `/workspace` contains no solution/hidden tests/answer docs; the existing Docker evidence predates the 21:55 fix.
3. Decide on M2 (audit in grading / hidden-data isolation) and M4 (commit); record a decision if deferred.
4. Optional hardening: test_07 mock robustness, audit static gaps, log path scrubbing, higher task depth.

---
*Report written 2026-12-29T21:58+08:00. The reviewed repo was still being assembled concurrently (milestones.json appeared 21:30, audit.py fixed 21:46, Docker split/task.toml fixed 21:55); findings reflect the 21:57:30 snapshot.*
