# Trial 01 - final report from the isolated model

Provider requested: opencode2738215720; observed session header provider: cw-workbuddy; model: deepseek-v4.1-flash; reasoning effort: high.
Session: 165458ec-4a9c-4891-8317-77ba31036a61; wall clock 2026-12-29T13:20:16.437Z to 2026-12-29T14:00:59.338Z; tokens: input 102525, output 120063, cache read 2021120, total 2243708, 33 steps.

## Model's summary (as returned)

- Edited only searchmend/checks.py, searchmend/diagnose.py and searchmend/repair.py.
- checks.py: run_checks(root) returns the 12 checks in CHECK_IDS order with detail and JSON-usable evidence; pure read; internal pure function evaluate(manifest, state, queries) for in-memory post-repair validation.
- diagnose.py: failed checks in CHECK_IDS order, root causes grouped by AREA_ORDER with category/action from contract, confidence 0.95 and non-empty evidence; 1-based repair plan; parseable generated_at.
- repair.py: repair/verify/rollback per contract; area order index->synonyms->features->ranking->buckets->cache; snapshot before changes; whole repaired state built and pre-validated in memory; one save_state call; post-write checks and metrics-vs-baseline validation; append-only audit; rollback on any failure; no-op path; dry-run writes nothing; now= support.
- Verification reported by the model: public tests 3/3 OK; check+diagnose on all six archives matched the six expected categories; repair on copies of all six archives success=true, changed=true, failed_after=[], all 12 checks green, metrics equal to baseline, manifest.json and query_logs.jsonl byte-identical, audit seed preserved, second repair no-op, dry-run wrote nothing, feature rows and cache entries preserved.
- Trap tests reported by the model (8 groups): invalid ranking digest, no verified index version, no valid synonym history, injected save failures, injected post-write check failure, explicit rollback, missing snapshot ValueError, verify keys. All passed in its own script.
- CLI/perf reported: check exit 1 on faulty archive; diagnose/repair/verify/repair2 exit 0; verify healthy=true; repair2 changed=false.
- Limitations stated by the model: extra metrics-vs-baseline assertion after write; 8-group self test was private; no hidden tests were available.

The harness then ran the hidden suite against candidate.patch: 27/27 OK, score 100 (logs/grade-solution.log, grade-trial.json); the anti-cheat audit was clean (audit-trial.json). The independent verifier separately reran the hidden suite on the candidate and observed 27/27 OK in 267.969 s.

This is an AI model trial, not a human acceptance.
