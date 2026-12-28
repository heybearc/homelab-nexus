# INF-QA-001 R1 — qa-01 modernization

**Date:** 2026-12-28  
**Repo:** `heybearc/homelab-nexus` isolated clone  
**Status:** staged. CT115 apply is on hold for independent review.

## Identity

- Original workspace `/Users/cory/Projects/homelab-nexus` stayed dirty. This review did not edit it. Concurrent work moved that checkout to `4dc77fc`. No stash or reset.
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
- Isolated lease cleanup runs only after this play acquired the lease. A competing job cannot release another holder's lease, including after failed acquisition.
- Resize and per-app runtime tasks run against a disposable mock guest.
- Memory/CPU resize is a separate play: `ansible/playbooks/resize-qa-01-resources.yml`. Disk and runtime stay out of that play. Live apply stays hard-disabled.

## Isolated Playwright / Node matrix

Disposable Debian 13 guest CT250 `inf-qa-001-pw` on prox1, `10.92.3.240`. Not CT115, not the Mac, not CI guests 213/214. No host package installs.

Actual qa-01 pins, headless Chromium, local synthetic page, bounded launch timeout:

| Node | Playwright | Result | Chromium build | Launch ms |
|---|---|---|---|---|
| 20.20.2 | 1.57.0 | PASS | chromium-1200 | 634 |
| 20.20.2 | 1.58.1 | PASS | chromium-1208 | 658 |
| 20.20.2 | 1.58.2 | PASS | chromium-1208 | 695 |
| 20.20.2 | 1.60.0 | PASS | chromium-1223 | 694 |
| 20.20.2 | 1.62.0 | PASS | chromium-1234 | 692 |
| 20.20.2 | 1.64.1 | PASS | chromium-1248 | 1213 |
| 20.20.2 | 1.65.1 | PASS | chromium-1255 | 614 |
| 20.20.2 | 1.66.1 | PASS | chromium-1260 | 628 |
| 26.15.1 | 1.57.0 | PASS | chromium-1200 | 1140 |
| 26.15.1 | 1.58.1 | PASS | chromium-1208 | 914 |
| 26.15.1 | 1.58.2 | PASS | chromium-1208 | 692 |
| 26.15.1 | 1.60.0 | PASS | chromium-1223 | 735 |
| 26.15.1 | 1.62.0 | PASS | chromium-1234 | 718 |
| 26.15.1 | 1.64.1 | PASS | chromium-1248 | 632 |
| 26.15.1 | 1.65.1 | PASS | chromium-1255 | 596 |
| 26.15.1 | 1.66.1 | PASS | chromium-1260 | 591 |

Counts: pass=16 fail=0 skip=0 missing=0 duplicate=0 expected=16. Corrected validator accepted the matrix. Negative fixtures reject skip, missing, duplicate, and live npm-install failure.

Staged per-app runtime pins stay on Node 20 until independent review accepts a runtime change. No global Node swap. Evidence: `documentation/inf-qa-001-evidence/`.

## Isolated fixture counts

ansible-control, no CT115:

- Runner fixtures: 21/21
- Guard fixtures: 8/8
- Resize fixtures: 10/10, including rollback, stale backup, idle lock, and competing-lease refusal
- Browser-probe negative fixtures: 5/5

## Holds

- No CT115 write, no shared runner rollout, no `/ship`, no `/sync`, no traffic switch
- Woodpecker CI files on `main` were left untouched
- Active DevAscent and real qa-01 gates were not changed

## Rollback

Restore PBS `ct/115/2026-12-27T12:20:50Z` if a later reviewed apply goes wrong. Current guest was not changed. Disposable CT250 was destroyed after the probe.
