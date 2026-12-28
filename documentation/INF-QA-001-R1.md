# INF-QA-001 R1 — qa-01 modernization

**Date:** 2026-12-28  
**Repo:** `heybearc/homelab-nexus` isolated clone  
**Status:** staged. CT115 apply is on hold for independent review.

## Identity

- Original workspace `/Users/cory/Projects/homelab-nexus` stayed dirty at `71a5f27`. No stash or reset.
- Work clone: `/Users/cory/Projects/homelab-nexus-inf-qa-001`
- Cloudy-Work review clone: `/Users/cory/Projects/Cloudy-Work-inf-qa-001` branch `inf-qa-001-r1`
- CT115 `qa-01` on prox2, `10.92.3.13`, Debian 13

## Read-only baseline

- 2048 MiB RAM, 2 vCPU, 48G disk
- Node `v20.20.2`. Fleet pin is Node `26.15.1`
- Last PBS backup `pbs:backup/ct/115/2026-12-27T12:20:50Z`. No pct snapshots

## Review fixes

- Nested lock ownership now requires `flock -n 9`. An unlocked fd 9 pointing at the same file cannot claim another job's lease.
- The tautological live assertion is gone. Live apply still hard-stops.
- Isolated lease cleanup runs in `always`, verifies holder ownership, and uses a 10s bound.
- Resize and per-app runtime tasks run against a disposable mock guest.

## Isolated Playwright / Node 26 probe

ansible-control, Node 26.15.1, no CT115:

| Playwright | npm install / require | Browser |
|---|---|---|
| 1.57.0–1.65.1 | load OK | not proven |

1.57.0 refused Chromium on Ubuntu 26.04. 1.65.1 downloaded Chromium, then launch failed on missing `libnspr4.so` on ansible-control. qa-01 is Debian 13, so browser compatibility stays unproven. Mock per-app runtimes stay on Node 20. No global Node swap.

## Holds

- No CT115 write, no shared runner rollout, no `/ship`, no `/sync`, no traffic switch
- Woodpecker CI files on `main` were left untouched

## Rollback

Restore PBS `ct/115/2026-12-27T12:20:50Z` if a later reviewed apply goes wrong. Current guest was not changed.
