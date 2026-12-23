---
date: 2026-12-23
purpose: Scratchpad for today's discoveries (promote on /checkpoint)
---

## Today

### Focus
- Check Postgres after CT151 17/main was found down on 2026-12-23.

### Discoveries / Notes
- RLH leftover offboard finished 2026-12-23. Dry-run inventory is empty. Local clone is `~/Projects/archive/rlh-university`.
- `/offboard` now inventories every leftover, then `--apply` deletes it. PBS stays only with `--keep-backup`.
- Archived local clones `cloudigan`, `rlh-university`, and `tip-generator` are in `~/Projects/archive`.
- CT151 cluster 17/main is down on prox3. CT131 on prox2 is writable. VIP `10.92.3.23` was not rechecked.
- Offboard follow-up in `scripts/ops/offboard-app.py` is still local. `.cloudy-work` leftover RLH map lines are local.

### Decisions to Promote
- D-HOMELAB-039 recorded in `DECISIONS.md`.

### Blockers / Risks
- Postgres primary placement is unclear until CT151 and VIP `10.92.3.23` are checked.

### Links / Commands
- `python3 scripts/ops/offboard-app.py rlh-university`
