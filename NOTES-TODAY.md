---
date: 2026-12-18
purpose: Scratchpad for today's discoveries (promote on /checkpoint)
---

## Today

### Focus
- Chatwoot is enrolled. Next is tonight's midnight backup proof, then the faulted prox1 disk.

### Discoveries / Notes
- Chatwoot is live on CT208 `10.92.3.87` at https://chat.cloudigan.net. Zammad stays the ticket desk. Public site chat stays on the Zammad widget until a later `cloudigan-www` session.
- FactorPoint PR 104 is open for `feature/catalog-review-triage`. LDC Tools v1.65.0 is live. Study-bench is still blocked with no container.
- Quote Builder webhook for Chatwoot is routed to the `cloudigan-quote-builder` handoff.
- CT151 is the writable Postgres primary and holds VIP `10.92.3.23`. CT131 was down from 2026-12-07 until it was rebuilt today on slot `replica_131`. It is streaming.
- `vzdump` is the Proxmox backup command. 28 jobs write to PBS. VM110 writes to `truenas-backups` so PBS does not back up onto itself.
- prox1, prox2, and prox3 now relay mail through Cloudigan Mail. New mail sends. About 629 messages on prox1 are still deferred after Graph 429.
- CT150 root is 96G and 62% used. Disk alerts cleared.
- Restore drill: CT192 backup restored to CT208, Redis answered `PONG`, CT208 destroyed. Live CT192 stayed up.
- prox1 `hdd-pool` disk `ZAD8KXQN` is a faulted 6.00 TB IronWolf. RAIDZ1 has no remaining redundancy.
- CT172, CT194, and CT197 timed out at 180 minutes on 16–18 Dec. All 29 backup jobs now use `lockwait` 720.
- Postgres dumps now cover all 17 application databases on TrueNAS. A `semaphore` restore drill returned 52 tables.
- Slot `wal_archive` is receiving WAL from CT151. Replica rebuild runs every 15 minutes if streaming stops.
- 27 guests are Proxmox HA resources. Jellyfin and Plex stay on prox1 (D-HOMELAB-032).
- n8n URL is `https://flows.cloudigan.net`. Removed lab A record `n8n.cloudigan.net` from Technitium and dc-01.
- Chatwoot CT208 HA comment is `singleton HA`. PBS job lockwait is 720. First Postgres dump is `chatwoot-20261218-172340.sql.gz`.
- Chatwoot CE login methods are email and google_oauth. Microsoft SAML needs Enterprise. Admin sign-in as `cory@cloudigan.com` succeeded.

### Decisions to Promote
- D-HOMELAB-032 recorded: single containers use Proxmox HA; GPU guests stay on prox1.

### Blockers / Risks
- Confirm CT172, CT194, and CT197 after the next midnight backup run.
- Replace faulted disk `ZAD8KXQN` before another disk in that pool fails.
- Do not reboot CT151 outside the Monday Postgres procedure.
- Switch and gateway passwords are out of the current docs and still in git history.
- Corosync is still one link on the management network.

### Links / Commands
- `scripts/ops/pg-failover.sh`
- `scripts/ops/backup-postgres.sh`
- `scripts/ops/pg-ensure-replica.sh`
- `scripts/ops/pg-wal-archive.sh`
- `scripts/monitoring/alertmanager-email-relay.js`
- PBS snapshots today: CT194 `2026-12-18T18:14:01Z`, CT172 `2026-12-18T18:19:11Z`, CT197 `2026-12-18T18:25:00Z`
