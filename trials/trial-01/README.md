# Trial 01 - isolated model attempt

This directory records one real model trial of SearchMend, run after `instruction.md`, `docs/CONTRACT.md`, the starter and the hidden tests were frozen. It is evidence, not a human acceptance.

## Isolation

- The trial working copy (`starter/`, snapshotted before the run, and `candidate/`, snapshotted after) contained only solver-visible starter files, `docs/CONTRACT.md`, `instruction.md`, `TASK.md`, public smoke tests, `tools/gen_archives.py` and pre-generated archives. It contained **no** `solution/`, `tests/hidden/`, `mutants/` or grader.
- The model was asked to edit only the three solver modules and keep the working directory clean. Its prompt is in `TRIAL_PROMPT.txt` (local paths masked in the committed copy).
- Hidden tests, the reference patch and the audit were run only after the candidate returned. `candidate.patch` is the unified diff from `starter/` to `candidate/` for the three modules.

## Model and session

| Field | Value |
| --- | --- |
| Harness subagent | `delivery-17009/trial-model-17009` |
| Provider requested / observed in session header | `opencode2738215720` / `cw-workbuddy` |
| Model / reasoning effort | `deepseek-v4.1-flash` / `high` |
| Session id | `165458ec-4a9c-4891-8317-77ba31036a61` |
| Request id | not exposed by the harness; one request header in the session, session id recorded |
| Started (UTC) | 2026-12-29T13:20:16.437Z |
| Finished (UTC) | 2026-12-29T14:00:59.338Z |
| Duration (wall clock) | 2442.9 s (40 min 43 s), including the model's own verification |
| Tokens (input / output / cache read / total) | 102,525 / 120,063 / 2,021,120 / 2,243,708 |
| Model steps / requests | 33 / 1 |

Token values are the sum of `assistant/message.data.usage` records in the DSH session log (`session-usage.json`); they were not estimated. See `trial-meta.json` for the full record.

## Result

| Check | Result |
| --- | --- |
| Files changed | `searchmend/checks.py`, `searchmend/diagnose.py`, `searchmend/repair.py` only |
| Self-reported checks | public smoke tests 3/3 OK; six archives diagnosed as expected; repair success 6/6; metrics equal baseline; second repair no-op; dry-run wrote nothing |
| Anti-cheat audit (`audit-trial.json`) | exit 0, `clean=true`, no violations |
| Hidden suite against `candidate.patch` (`grade-trial.json`, `logs/grade-solution.log`) | exit 0, **27/27 tests OK, score 100**, 180.484 s |
| Independent verifier rerun on the candidate | 27/27 OK in 267.969 s |

No trial failure was observed, so none is retained. The model's final report is summarised in `final-message.md`; the raw session log is not committed (large, and contains machine paths), but the session id and token/timing summary are recorded here.

## Independent review

`independent-verifier-review.md` is the independent AI verifier's review snapshot (2026-12-29T21:57:30+08:00) with local paths masked in this committed copy. `verifier-review-resolution.md` lists the delivery agent's fixes and remaining boundaries. An R2 addendum (independent-verifier-review-r2.md, 2026-12-29T23:07:55+08:00) records that blocker B1 and majors M1/M2/M4 are resolved with no remaining blocker; M3 (depth/horizon framing) remains a disclosed major requirements-fit risk. Independent AI review is **not** human sign-off.

## Notes and boundaries

- The trial model observed only the contract, so its passing all hidden tests is evidence that the suite is not overfit to the reference import names or internals.
- Trial wall-clock time (~41 min) and the roughly 500-line reference implementation are below the parent requirement's "multi-hour to multi-day" framing; this is disclosed in `SOLUTION.md` and `REVIEW.md` rather than overstated.
- The trial starter snapshot predates final packaging edits (documentation wording, Dockerfiles, `task.toml` verifier wiring, public smoke-test file-handle fix). The three editable module stubs and all API/contract rules are unchanged.
- A hidden-test expected-value isolation weakness remains at verifier runtime (candidate code shares a process with tests); the static audit and the separate solver/verifier images are the implemented mitigations.
