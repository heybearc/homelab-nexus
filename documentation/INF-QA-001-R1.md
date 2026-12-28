# INF-QA-001 R1 — qa-01 modernization

**Date:** 2026-12-28  
**Repo:** `heybearc/homelab-nexus` isolated clone  
**Status:** staged. CT115 apply is on hold for independent review.

## Identity

- Original workspace `/Users/cory/Projects/homelab-nexus` stayed dirty at `71a5f27`. No stash or reset.
- Work clone: `/Users/cory/Projects/homelab-nexus-inf-qa-001`
- Cloudy-Work review clone: `/Users/cory/Projects/Cloudy-Work-inf-qa-001` branch `inf-qa-001-r1` from `6d1b004`
- CT115 `qa-01` on prox2, `10.92.3.13`, Debian 13

## Read-only baseline

- 2048 MiB RAM, 2 vCPU, 48G disk, 73% used, 13G free
- Node `v20.20.2` from NodeSource. Fleet pin is Node `26.15.1`
- No OOM kills. Swap 34 MiB used. cgroup `oom_kill=0`
- Idle at check. Weekly cron `15 3 * * 0 /opt/tests/shared/run-scheduled-full.sh`
- Last PBS backup `pbs:backup/ct/115/2026-12-27T12:20:50Z`. No pct snapshots
- QuantShift full-status is `fail` from 2026-12-27. DevAscent P0 used qa-01 at 12:03 the same day

## Review blocker

The first playbook used `meta: end_play` in play one. That does not stop a later apply play. The failed plan run never reached play two: it stopped on PBS parsing. CT115 stayed at 2048 MiB / 2 vCPU / Node 20.

The playbook is now one play. `qa01_apply` and `qa01_allow_live` default false. Check mode never writes. Live apply fails closed for independent review.

## Holds

- No CT115 write, no shared runner rollout, no `/ship`, no `/sync`, no traffic switch
- No global Node swap. Playwright 1.57–1.64 on this guest is unproven on Node 26
- P0 DevAscent work stays untouched

## Rollback

Restore PBS `ct/115/2026-12-27T12:20:50Z` if a later reviewed apply goes wrong. Current guest was not changed.
