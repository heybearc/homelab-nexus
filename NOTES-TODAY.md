---
date: 2026-12-24
purpose: Scratchpad for today's discoveries (promote on /checkpoint)
---

## Today

### Focus
- Rebuild CT151 as the Postgres replica. CT131 holds VIP `10.92.3.23`.

### Discoveries / Notes
- CT131 `10.92.3.21` is the writable primary and holds VIP `10.92.3.23`.
- CT151 data directory is empty after the Monday `postgres-primary` rebuild abort.
- CT131 rejected `replicator` at 2026-12-22 05:16:14 UTC with `too many clients already`.
- `pg-ensure-replica.sh` skips while CT151 is down rather than in recovery.
- WAL receive still targets down node `10.92.3.31`. Slot `wal_archive` is inactive.

### Decisions to Promote
- 

### Blockers / Risks
- Postgres has no streaming replica until CT151 is rebuilt from CT131. Do not restart CT131.

### Links / Commands
- Rebuild CT151 from CT131 `10.92.3.21`, slot `replica_151`.
