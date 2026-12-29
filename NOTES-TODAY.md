---
date: 2026-12-29
purpose: Scratchpad for today's discoveries (promote on /checkpoint)
---

## Today

### Focus
- Review local INF-CI-001 candidate `review/inf-ci-001-job-isolation` at `3d3908b`. Do not push or switch LIVE.

### Discoveries / Notes
- Pipeline 9 on `ff6aeb1` failed combined `isolated-full` with Prisma P2028 after R4.11; standalone R4.12 passed 49.
- App fix `67b3bc3` stops leftover Next isolates before R4.12 and keeps setup logs on failure.
- Pipeline 11 on `67b3bc3` passed parallel `devascent-full` + `devascent-r412`, then `devascent-shadow`. Combined suite: R4.11 6, R4.12 49, `SHADOW_FULL_OK`.
- qa-01 classified gate `/opt/tests/results/20261229-135857-release-gate` passed for `67b3bc3`. Comparison is advisory. qa-01 remains release authority.
- Candidate commits `8f2abb3` and `3d3908b` are local on `review/inf-ci-001-job-isolation` and were not pushed.

### Decisions to Promote
- 

### Blockers / Risks
- HOLD LIVE. Do not ship, sync, or switch traffic.
- Do not restart Postgres primary CT131 outside the Monday procedure.
- PBS vzdump still needed for CT153, CT200, CT196, CT185, and CT133.

### Links / Commands
- Evidence: `/tmp/infci-final-evidence/67b3bc3d673227772afa73ca452e978fb5281df9/`
