---
date: 2026-12-25
purpose: Scratchpad for today's discoveries (promote on /checkpoint)
---

## Today

### Focus
- Fleet OS upgrade. Next is the dc-01 Server 2025 in-place upgrade.

### Discoveries / Notes
- CT151 was rebuilt from CT131 on 2026-12-24 and is streaming on `replica_151`. VIP stayed on CT131.
- WAL receive now targets CT131 `10.92.3.21`. Slot `wal_archive` is active.
- New LXCs need the Ubuntu 24.04 template. The playbook default Ubuntu 22.04 image is gone from `local`.
- Technitium CT145 is on prox2. DNS notify must run `pct exec` on that node.
- Blue-green public names resolve to NPM `10.92.3.3`, not the HAProxy VIP.
- AdGuard caches stale A records after a Technitium change until the cache is cleared or the service restarts.

### Decisions to Promote
- 

### Blockers / Risks
- Do not restart CT131 outside the Monday procedure.
- Cursor blue-green MCP still needs a reload before `devascent` is a known app.

### Links / Commands
- dc-01 ISO is mounted on VM108 `D:`. Guest is still Windows Server 2022. 
