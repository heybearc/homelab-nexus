---
date: 2026-12-28
purpose: Scratchpad for today's discoveries (promote on /checkpoint)
---

## Today

### Focus
- Remaining updates when asked: Windows CU, TrueNAS 25.10.10, third-party apps, Quote Builder CT200 OS hop.

### Discoveries / Notes
- 2026-12-27 Linux guests and prox1/2/3 were patched. Hosts are PVE 9.3.1 on kernel 7.0.14-36-pve. Windows VMs were skipped.
- Quote Builder LIVE is GREEN CT201 on Ubuntu 26.04. STANDBY BLUE CT200 is still Ubuntu 22.04 and Node 22.24.0.
- Postgres primary is CT131 with VIP 10.92.3.23. CT151 is streaming on replica_151. prox1 10.92.3.201 is pg_receivewal.
- NPM OpenResty is nginx plus LuaJIT. The OpenResty apt repo was paused for the Debian upgrade, then restored.
- Zammad app already uses shared Postgres. Leftover local zammad-zammad-postgresql-1 is unused. Chatwoot stays on local pgvector Postgres unless a planned window moves it.
- Host reboots needed guest recovery: Chatwoot Docker, Technitium, AdGuard, Zammad Docker, CT133 eth0, CT151 systemd, and several blue-green apps.

### Decisions to Promote
- 

### Blockers / Risks
- Do not restart Postgres primary CT131 outside the Monday procedure.
- Do not apply remaining Windows, TrueNAS, or third-party updates until asked.
- prox1 patch-cadence.sh still fails syntax check at the DevAscent promote line.

### Links / Commands
- 
