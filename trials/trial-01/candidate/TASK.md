# TASK - SearchMend (Harbor-style task)

- **Title**: SearchMend - search & recommendation incident diagnosis and recovery
- **Category**: backend / fault diagnosis & recovery / search & recommendation
- **Difficulty**: expert
- **Time budget**: 6 hours wall clock (`task.toml`)
- **Environment**: Debian-based `python:3.11-slim`, Python 3.11 standard library only, offline after generation, 2 vCPU / 2 GiB requested.
- **Initial state**: starter package with stub `searchmend/checks.py`, `searchmend/diagnose.py`, `searchmend/repair.py`; deterministic generator for six synthetic incidents (30,000 queries each); provided archive/hash/metrics helpers; public smoke tests; hidden grading suite.

## Scenario

A search and recommendation service saw a zero-result spike, a ranking-quality drop and non-comparable experiment buckets. Retrospective archives contain raw query logs, versioned index builds, synonym snapshots, feature watermarks, ranking configuration pointers, bucket assignments, cache entries and an append-only audit log. The solver must locate the failing subsystem, explain the root cause with evidence and restore the service without corrupting evidence or unrelated traffic.

## Deliverables in this task

- Working diagnosis and recovery implementation (the three editable modules).
- All hidden tests green via `tools/grade.py --solution solution/reference.patch`; empty starter must fail with score 0.
- Reference patch, mutants and mutation results are maintained in this repository as the task package; the solver does not need to modify them.

See `instruction.md` for the solver-facing brief and `docs/CONTRACT.md` for the normative specification.
