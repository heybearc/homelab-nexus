---
date: 2026-12-18
purpose: Scratchpad for today's discoveries (promote on /checkpoint)
---

## Today

### Focus
- Postgres pair, host mail, CT150 disk, and stale PBS copies were repaired. Next is the faulted prox1 disk.

### Discoveries / Notes
- CT151 is the writable Postgres primary and holds VIP `10.92.3.23`. CT131 was down from 2026-12-07 until it was rebuilt today on slot `replica_131`. It is streaming.
- `vzdump` is the Proxmox backup command. 28 jobs write to PBS. VM110 writes to `truenas-backups` so PBS does not back up onto itself.
- prox1, prox2, and prox3 now relay mail through Cloudigan Mail. New mail sends. About 629 messages on prox1 are still deferred after Graph 429.
- CT150 root is 96G and 62% used. Disk alerts cleared.
- Restore drill: CT192 backup restored to CT208, Redis answered `PONG`, CT208 destroyed. Live CT192 stayed up.
- prox1 `hdd-pool` disk `ZAD8KXQN` is a faulted 6.00 TB IronWolf. RAIDZ1 has no remaining redundancy.

### Decisions to Promote
- None.

### Blockers / Risks
- Replace faulted disk `ZAD8KXQN` before another disk in that pool fails.
- Do not reboot CT151 outside the Monday Postgres procedure.
- Switch and gateway passwords are out of the current docs and still in git history.

### Links / Commands
- `scripts/ops/pg-failover.sh`
- `scripts/monitoring/alertmanager-email-relay.js`
- PBS snapshots today: CT194 `2026-12-18T18:14:01Z`, CT172 `2026-12-18T18:19:11Z`, CT197 `2026-12-18T18:25:00Z`
