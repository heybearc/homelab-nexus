---
date: 2026-12-28
purpose: Scratchpad for today's discoveries (promote on /checkpoint)
---

## Today

### Focus
- Rerun PBS vzdump for CT153/200/196/185/133, then finish dc-01 December CU. TrueNAS 25.10.10 waits for Saturday.

### Discoveries / Notes
- 2026-12-27 Linux guests and prox1/2/3 were patched. Hosts are PVE 9.3.1 on kernel 7.0.14-36-pve. Windows VMs were skipped.
- Quote Builder LIVE is GREEN CT201. STANDBY BLUE CT200 hopped to Ubuntu 26.04.1 and Node 26.15.1 on 2026-12-28. Traffic was not switched.
- Postgres primary is CT131 with VIP 10.92.3.23. CT151 is streaming on replica_151. prox1 10.92.3.201 is pg_receivewal.
- NPM OpenResty is nginx plus LuaJIT. The OpenResty apt repo was paused for the Debian upgrade, then restored.
- Zammad app already uses shared Postgres. Leftover local zammad-zammad-postgresql-1 is unused. Chatwoot stays on local pgvector Postgres unless a planned window moves it.
- Host reboots needed guest recovery: Chatwoot Docker, Technitium, AdGuard, Zammad Docker, CT133 eth0, CT151 systemd, and several blue-green apps.
- 2026-12-28: prox1 patch-cadence.sh missing quote on the DevAscent promote line was repaired; Monday check rc=0.
- PBS VM110 lost network and guest agent overnight; hard stop/start restored ping, SSH, 8007, and agent. Catch-up backups needed `/etc/patch-cadence/backup-retry.state` cleared because overnight retries were marked while PBS was down.
- CT209 apt failed until AdGuard 10.92.3.11 was added beside Technitium. LIVE Node upgrades used `pm2 restart`/`resurrect`, not `pm2 update`.
- Vaultwarden listens on host 8080. Grafana 13.4.1 needed the official deb because apt candidate stayed 13.3.2.
- CT200 hop left the quote app on deleted Node 22; `pm2 restart` moved it to Node 26.15.1.
- VM105 Windows Update search fails with 0x80240032 until wuauserv is restarted. Defender KB2267602 then installed, pending=0.
- VM106 CU installed and rebooted; Tailscale, windows_exporter, and QEMU-GA are running; pending=0. VM107 Defender installed, pending=0.
- Catch-up PBS retries succeeded for most overnight failures. CT153, CT200, CT196, CT185, and CT133 failed in about 4 seconds with TrueNAS EEXIST on leftover `@vzdump` snapshots. Proxmox had no matching `vzdump` snapshot. Those five snapshots had no clones and were deleted. TrueNAS now has no remaining `@vzdump` snapshots.
- `backup-retry.sh` marks a guest before vzdump, so today's retry will skip those five. Rerun vzdump directly.
- dc-01 VM108 still reports `pending=4` for KB890830, KB5139776, Defender, and KB5143584. TiWorker is busy.

### Decisions to Promote
- 

### Blockers / Risks
- Do not restart Postgres primary CT131 outside the Monday procedure.
- TrueNAS 25.10.10 reboot stays Saturday.
- dc-01 December CU still installing. Do not start Server 2025 Setup.
- PBS vzdump still needed for CT153, CT200, CT196, CT185, and CT133.
- Do not switch LIVE traffic.

### Links / Commands
- 
