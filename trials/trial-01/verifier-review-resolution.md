# Response to the independent verifier review (pid 17009)

Review snapshot: 2026-12-29T21:57:30+08:00 (report in `independent-verifier-review.md`). This file records the delivery agent's resolution after that snapshot; it is not a new independent sign-off.

| Finding | Resolution |
| --- | --- |
| B1 AC4/AC5/AC6 records missing | Fixed: `provenance.md` generated and verified; `runs/m0.json`..`m5.json` and `runs/timeline.json` shipped; `trials/trial-01/` now contains starter/candidate snapshots, candidate.patch, trial prompt, session-derived token/timing record, final report, audit JSON, hidden-test grade JSON and log, and this review plus its response. |
| M1 test_07 import-name overfit | Fixed: `tests/hidden/test_07_atomicity.py` patches `archive.save_state` and every attribute in `searchmend.repair` whose object is the original `save_state` function, so aliased imports are counted. Re-verified: reference 27/27 and trial candidate 27/27. |
| M2 audit not enforced in grading; hidden expectations importable | Audit is now enforced before hidden tests: `tools/grade.py` runs `tools/audit.py --manifest tools/starter_manifest.json --candidate <workspace>`; any violation returns score 0 without tests. `instruction.md` and `docs/CONTRACT.md` describe this. Hidden tests/solution are in the separate verifier image only (solver image leak check recorded). Residual: hidden expected constants exist in the verifier workspace and a malicious candidate could attempt runtime introspection; static audit blocks direct imports and dynamic import, and the solver never sees hidden tests while solving. This is documented as a residual boundary, not claimed as process isolation. |
| M3 task depth vs Ultra Long Horizon | Acknowledged boundary: the reference implementation is roughly 500 lines over three modules and the trial model completed it in about 41 minutes wall clock including its own verification. The six ACs in REQUIREMENT.md are met, but the parent framing of multi-hour to multi-day depth is only partially met. This is recorded in SOLUTION.md and REVIEW.md rather than overstated. |
| M4 uncommitted state | Fixed at packaging: all deliverables committed to `main` before repository-queue publication; commit id recorded in REVIEW.md and queue receipt. |
| m1 local paths in logs | Committed logs/JSON have local absolute paths replaced by `<local-path>`/`<tmp>` markers; test outcomes are unchanged. |
| m2 README overstatement | README now lists only shipped evidence and links the trial/review records. |
| m3 mutant mapping wording | Documented in mutants/mutants.json and README: M1 ignores shard checksums, M6 clears all cache entries, M7 appends to the query log; all remain semantic and killed. |
| m4 seed-hardcoded hidden facts | Left as-is for deterministic ground truth; the fixed seeds are part of the frozen task and documented. |
| m5 remaining static-audit gaps | Hardened for literal write-mode `open`, `from os import ...`, and aliased save_state testing; non-literal modes and getattr-based access remain static-analysis limits, documented. |
| n1 quick mode writes logs by default | Fixed: `--log-dir` default is now none; evidence runs pass `--log-dir` explicitly. |
| n2 unclosed file in public smoke test | Fixed with a context manager. |
| n3 floating base image tag | Fixed: both Dockerfiles pin `python:3.11-slim@sha256:460ebf263e489b10d56154d7e3f4380623a3dbbb28c1c71d49a0a9766864801d`. |

Re-verification after these fixes is requested from the same independent verifier; its addendum, if produced, is stored alongside this file.

## R2 addendum (review timestamp 2026-12-29T23:07:55+08:00)

- Independent verifier re-ran its checks on commit 249f803 and reported: prior blocker B1 and majors M1/M2/M4 RESOLVED; no remaining blocker; only M3 (depth/horizon framing, already disclosed) remains as a major requirements-fit risk.
- Its reported minor residual (absolute forward-slash paths in evidence/logs/audit-solution.json and audit-empty.json) was fixed by recording the manifest as the relative path tools/starter_manifest.json.
- R2 report is stored as independent-verifier-review-r2.md. Independent AI review is not human sign-off.
