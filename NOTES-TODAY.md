---
date: 2026-12-25
purpose: Scratchpad for today's discoveries (promote on /checkpoint)
---

## Today

### Focus
- Fleet OS upgrade. dc-01 Server 2025 work is backlog.

### Discoveries / Notes
- CT151 was rebuilt from CT131 on 2026-12-24 and is streaming on `replica_151`. VIP stayed on CT131.
- WAL receive now targets CT131 `10.92.3.21`. Slot `wal_archive` is active.
- New LXCs need the Ubuntu 24.04 template. The playbook default Ubuntu 22.04 image is gone from `local`.
- Technitium CT145 is on prox2. DNS notify must run `pct exec` on that node.
- Blue-green public names resolve to NPM `10.92.3.3`, not the HAProxy VIP.
- AdGuard caches stale A records after a Technitium change until the cache is cleared or the service restarts.
- DevAscent color HTTPS is live. qa-01 `/opt/tests/devascent` passed the full suite on green STANDBY. PBS jobs for CT211 and CT212 now use `lockwait` 720.
- dc-01 Server 2025 work is backlog. dc-01 is still Windows Server 2022.
- Checkpoint recorded DevAscent fleet enrollment. Slice 1 stays on the `devascent` handoff.
- Next fleet OS hop is Technitium CT145, still Ubuntu 22.04.

### Decisions to Promote
- 

### Blockers / Risks
- Do not restart CT131 outside the Monday procedure.
- Cursor blue-green MCP reload started a new process at 04:56, but this session still gets `Unknown app: devascent`. An older MCP process from 00:26 is still running.

### Links / Commands
- dc-01 ISO is mounted on VM108 `D:`. Guest is still Windows Server 2022. Do not start Setup.
- DevAscent public and color URLs: https://devascent.cloudigan.net, https://blue-devascent.cloudigan.net, https://green-devascent.cloudigan.net 
