# Task State - homelab-nexus

**Last updated:** 2026-12-29

---

## Current Task
**Fleet OS upgrade** — launched 2026-11-21. Stable targets only: Debian 13, Ubuntu 26.04, Node 26.15.1. Postgres is last. NVIDIA is 620.70.10. Bind-mount guests use a TrueNAS zvol snapshot, not `pct snapshot`. New Ansible deploys follow `documentation/CURRENT-STABLE-DEPLOYMENT.md` (D-HOMELAB-040).

### What I'm doing right now
INF-CI-001 DevAscent Woodpecker native CI is advisory-complete on `67b3bc3d673227772afa73ca452e978fb5281df9`. Pipeline 11 passed `devascent-full`, `devascent-r412`, and `devascent-shadow`. qa-01 classified gate `/opt/tests/results/20261229-135857-release-gate` passed. Comparison is advisory. qa-01 remains release authority. Candidate branch `review/inf-ci-001-job-isolation` is local at `3d3908b` and was not pushed. HOLD LIVE. Fleet OS leftovers from 2026-12-28 remain: PBS vzdump rerun for CT153/200/196/185/133, dc-01 December CU, TrueNAS 25.10.10 on Saturday.

### Recent completions
- ✅ **INF-CI-001 DevAscent native CI** — 2026-12-29. Pipeline 9 on `ff6aeb1` failed `isolated-full` with Prisma P2028 after R4.11. App fix `67b3bc3` stops leftover Next isolates before R4.12. Pipeline 11 passed the same parallel full+R412 condition: R4.11 6, R4.12 49, `SHADOW_FULL_OK`. qa-01 classified PASS. Comparison advisory OK. Traffic was not switched. Candidate commits `8f2abb3` and `3d3908b` stay local.
- ✅ **Remaining upgrades and catch-up** — 2026-12-28. prox1 `patch-cadence.sh` syntax repaired; Monday check rc=0. PBS VM110 recovered after hard stop/start. Ubuntu apt security upgrades applied, including CT209 after AdGuard DNS fallback. Node 26.15.1 on remaining 26.x guests. Vaultwarden 1.38.0, Kuma 2.5.13, Grafana 13.4.1, Prometheus 3.17.0, Loki 3.7.11, n8n 2.50.20, Zammad 7.3.1. Quote Builder STANDBY CT200 hopped to Ubuntu 26.04.1 and Node 26.15.1; LIVE remains GREEN CT201. Windows: VM105/106/107 pending=0. TrueNAS 25.10.10 not applied.
- ✅ **Linux guest and host patch** — 2026-12-27. Quote Builder LXC packages upgraded. LIVE switched to GREEN CT201. Remaining Linux LXCs upgraded except Windows VMs 105–108. prox1/2/3 dist-upgraded and rebooted onto `9.3.1` / `7.0.14-36-pve`. NPM OpenResty repo was paused for the Debian upgrade, then restored. CT151 rebuilt as replica after the host window. qa-01 Quote Builder gate passed 54/54 on STANDBY before the later LIVE switch. Windows CU, TrueNAS 25.10.10, and third-party app version bumps were not applied.
- ✅ **Outstanding update inventory** — 2026-12-26. Live check of hosts, guests, Windows, TrueNAS, Node, and third-party apps. No DB major upgrade is required. n8n 2.49.7 does not need an upgrade to stay on PostgreSQL 17. Quote Builder LIVE CT200 is the remaining running Linux OS hop. Security backlog includes Node 26.15.1, Vaultwarden 1.38.0, Zammad 7.3.1, Uptime Kuma 2.5.13, Grafana 13.4.1, Prometheus 3.17.0, TrueNAS 25.10.10, and the December Windows CU on dc-01 and cloudy-renvis01. Nothing was applied.
- ✅ **Postgres Debian 13 hop** — 2026-12-25. Replica CT151 hopped to Debian 13, promoted, VIP moved, then CT131 hopped and rebuilt as replica. Cluster stays PostgreSQL 17.12. Fresh dumps `20261225-105330`. Snapshots `pre-os-20261225`. TheoShift and Quote Builder health stayed connected.
- ✅ **Current-stable deploy policy** — 2026-12-25. D-HOMELAB-040. Ansible onboarding uses Ubuntu 26.04, Debian 13, Node 26.15.1, and NVIDIA 620.70.10. Pins live in `ansible/group_vars/current_stable.yml`.
- ✅ **DNS, media, and DevAscent current** — 2026-12-25. Technitium CT145 Ubuntu 26.04, image `technitium/dns-server:15.6.2`. AdGuard CT140 Debian 13, AdGuard Home 1.0.3. DevAscent CT211/CT212 Ubuntu 26.04, Node 26.15.1. LIVE remains blue. prox1 NVIDIA 620.70.10. Plex CT128 Ubuntu 26.04, Plex 1.43.6.11212. Jellyfin CT122 remains 12.4 with matching 620 userspace. Traffic was not switched.
- ✅ **QuantShift v1 stopped** — 2026-12-25. CT100/101/137/138 remain stopped, `onboot=0`. Archived, not offboarded.
- ✅ **DevAscent fleet pair** — 2026-12-25. CT211/CT212 on prox1. Public and color HTTPS return 200. LIVE remains blue. qa-01 full suite passed on green STANDBY. Traffic was not switched. Product slice 1 stays on the `devascent` handoff.
- ✅ **Postgres replica restored** — 2026-12-24. CT151 rebuilt from CT131 and streaming. VIP stayed on CT131.
- ✅ **Postgres VIP and role check** — 2026-12-23. CT131 `10.92.3.21` is writable (`pg_is_in_recovery=f`), holds VIP `10.92.3.23`, and accepts 5432. CT151 `10.92.3.31` has no VIP, cluster 17/main down, data directory empty. Monday window `/var/log/patch-cadence/2026-12-21-postgres-primary.log`: promote succeeded, rebuild aborted. CT131 rejected `replicator` at 2026-12-22 05:16:14 UTC with `too many clients already`. `pg-ensure-replica.sh` skips while CT151 is down. WAL receive still targets `10.92.3.31`.
- ✅ **RLH University leftover offboard** — 2026-12-23. NPM hosts, Technitium `rlh-learning.cloudigan.net`, HAProxy state files, 16 PBS snapshots, and Wix CNAMEs `university.cloudigan.net` and `rlh-learning.cloudigan.net` are gone. Dry-run inventory is empty. Local clone is `~/Projects/archive/rlh-university`.
- ✅ **Offboard workflow** — 2026-12-23. Dry-run inventories every leftover. `--apply` removes both colors, discovered names, public DNS, and PBS snapshots unless `--keep-backup` (D-HOMELAB-039). Shipped `86d22b6`. Follow-up database-drop and verify fixes are local.
- ✅ **Archived local repos** — 2026-12-23. `cloudigan`, `rlh-university`, and `tip-generator` moved to `~/Projects/archive`.
- ✅ **dc-01 Server 2025 ISO** — 2026-12-21. Uploaded `en-us_windows_server_2025_updated_dec_2026_x64_dvd_fb0e1986.iso` to `truenas-proxmox:iso/`. SHA-256 `726b5f73d758a840b4ff0d6f122172a36853bf1059abc089640fb336f717f709`. Attached to VM108 `ide2`. Guest sees `D:` label `SSS_X64FRE_EN-US_DV9`. Setup has not been started. dc-01 is still Windows Server 2022.
- ✅ **cloudy-renvis01 Tailscale and service healer** — 2026-12-21. After the 2026-12-19 boot, Tailscale timed out with windows_exporter, QEMU-GA, VMTools, and WinDefend. Tailscale was started. `Cloudigan-Renvis-ServiceHeal` starts `tailscale`, `windows_exporter`, and `qemu-ga` after boot and every 2 minutes. Windows alerts now match the lowercase exporter names. Shipped `4727fd1`.
- ✅ **Zammad Cloudigan brand** — 2026-12-21. `https://support.cloudigan.net` login shows the Cloudigan wordmark, navy `#103e63`, and blue `#1d6baa`. Favicon is the Cloudigan gear. Product name stays Cloudigan Support. Nginx mounts `ansible/zammad-brand/` so a recreate keeps the files. Live on CT186. Shipped `b414929` and `33cffd9`.
- ✅ **Self-heal and backup policy** — 2026-12-20. Disk cleanup then grow, PBS backup metrics, one backup retry, weekly PBS verify, and a post-patch health HOLD are on prox1. Git rebuilds app code only; PBS snapshots and Postgres dumps stay (D-HOMELAB-038). Shipped `8ad3f6e`. CT201 backup succeeded after the leftover TrueNAS `@vzdump` clone was removed.
- ✅ **Self-heal, TLS, alerts, and ops mail** — 2026-12-20. CT150 `net0` is MTU 1500; TLS to prox1 `:8006` works. Watchdog tries prox1/2/3 and starts a guest without an empty JSON POST. `cloudy-renvis01` exporter and qemu-ga are running. `PostgresTooManyConnections` watches the primary only. Leantime CPU came from untangle-sync `Tickets.getAll`; the client now caches. Leftover `snapshot-delete` locks were force-cleared and CT193 is running. Per-guest vzdump mail is off. Backup and patch mail is one HTML summary to `notifications@` (D-HOMELAB-036, D-HOMELAB-037).
- ✅ **Alert mail and Jellyfin self-heal** — 2026-12-19. Host root mail and Alertmanager now deliver to `notifications@cloudigan.com`. Relays use the SMTP envelope recipient. Jellyfin CT122 is running after `nvidia-modprobe -u`; public health returned 200. Watchdog on CT150 now uses the prox2 API at `10.92.0.6` (D-HOMELAB-033, D-HOMELAB-035).
- ✅ **Backup catch-up after Saturday reboot** — 2026-12-19. Saturday patch rebooted prox1 at 02:10 while vzdump was still running. Catch-up PBS snapshots finished for CT139, CT150, CT153, CT172, CT182, CT186, CT187, CT194, CT197, and CT201. Host patch now waits for `/usr/bin/vzdump` (D-HOMELAB-034).
- ✅ **Chatwoot Cloudigan brand** — 2026-12-19. `https://chat.cloudigan.net/app/login` shows the Cloudigan logo, **Login to Cloudigan**, navy `#103e63`, and blue-deep `#1d6baa`. Favicon, manifest, and widget title **Cloudigan IT** match. Playbook copies `ansible/chatwoot-brand/` and reapplies installation config. Shipped `1f116fa`. The widget still shows Chatwoot’s Powered by line; removing it is a paid Chatwoot feature.
- ✅ **Chatwoot HA and login** — 2026-12-18. CT208 is HA resource `ct:208` with comment `singleton HA`. PBS job lockwait is 720. First Postgres dump is `chatwoot-20261218-172340.sql.gz`. Community Edition login is email or Google; Microsoft SAML needs Enterprise. Admin sign-in as `cory@cloudigan.com` succeeded. `SAFE_FETCH_ALLOW_PRIVATE_NETWORK=true` lets webhooks reach `quotes.cloudigan.net` at `10.92.3.3`. Shipped `ee5cf6c` and `b39410c`.
- ✅ **Chatwoot** — 2026-12-18. CT208 `10.92.3.87` prox2. `chatwoot/chatwoot:v4.21.0-ce` plus local pgvector Postgres and Redis. Public `https://chat.cloudigan.net/api` returned 200. Admin password and webhook secret stay in `ansible/secrets/chatwoot.env`. Zammad and the public site widget are unchanged.
- ✅ **Singleton HA** — 2026-12-18. 27 guests are Proxmox HA resources. Jellyfin CT122 and Plex CT128 stay on prox1 (D-HOMELAB-032). Blue-green pairs, HAProxy, Postgres, and Vaultwarden stay out of HA.
- ✅ **Postgres dumps and WAL** — 2026-12-18. All 17 application databases dumped to `truenas-backups/database/postgres`. A `semaphore` restore drill returned 52 tables. Slot `wal_archive` is receiving from CT151. Replica rebuild runs every 15 minutes if streaming stops. Failover alert watches the writable node and runs `/opt/watchdog/pg-failover.sh`.
- ✅ **Backup lock wait** — 2026-12-18. CT172, CT194, and CT197 timed out at 180 minutes on 16–18 Dec. All 29 jobs now use `lockwait` 720. Tonight's midnight run is the proof.
- ✅ **Postgres replica restored** — 2026-12-18. CT151 is the writable primary and holds VIP `10.92.3.23`. CT131 had been down since 2026-12-07. CT131 was rebuilt from CT151 on slot `replica_131` and is streaming. Failover script on CT150 now follows whichever node is primary. CT150 can SSH to both database guests. A dry run did not promote.
- ✅ **Host mail relay** — 2026-12-18. prox1, prox2, and prox3 Postfix use `[127.0.0.1]:2525` into Cloudigan Mail. New mail is accepted. The old queue is still deferred after Graph returned 429 on the bulk flush.
- ✅ **CT150 disk** — 2026-12-18. Root grew from 64G to 96G. Usage fell from 93% to 62%. Disk alerts cleared.
- ✅ **Stale PBS copies** — 2026-12-18. CT194, CT172, and CT197 backed up to PBS after prox1 `vzdump.lock` timeouts. Redis CT192 was restored to CT208 on `10.92.3.250`, answered `PONG`, and CT208 was destroyed. Live CT192 stayed up.
- ✅ **Helpdesk mailbox** — 2026-12-17. Zammad on CT186 fetches and sends as `help@cloudigan.com` (D-HOMELAB-031). `support@cloudigan.com` stays the 8x8 admin mailbox. Shipped Cloudigan Mail v1.0.3 (LIVE blue CT196), Cloudigan API v1.3.5 (LIVE blue CT181), and Chapter Hub v0.29.5 (LIVE green CT194). Both colors of each app are on that release.
- ✅ **Zammad Microsoft login** — 2026-12-16. CT186 was seeing HTTPS logins as HTTP, so the session cookie never stuck and Microsoft sign-in failed the authenticity check. `.env` now sets `NGINX_SERVER_SCHEME=https` and `RAILS_TRUSTED_PROXIES` includes `172.18.0.0/16`. A login POST redirects to `login.microsoftonline.com`. Live on the container only.
- ✅ **Alert mail relay** — 2026-12-16. Postfix on CT150 had an empty `relayhost` and was delivering to the public address of cloudigan.com, which refused it. `relayhost` is now `[127.0.0.1]:2525`, which posts to https://mail.cloudigan.net/v1/send as `notifications@cloudigan.com` (D-HOMELAB-022). A test to cory@cloudigan.com was accepted. Live on the container only.
- ✅ **Standby containers started** — 2026-12-16. CT187 factorpoint-green and CT134 theoshift-blue were down after a pre-start hook failure. Both are running. Traffic was not switched.
- ✅ **RLH University offboard** — 2026-12-08 containers destroyed. Leftover NPM, DNS, PBS, and Wix names removed 2026-12-23.
- ✅ **prox1 NVIDIA UVM boot** — 2026-12-06. `nvidia-uvm-nodes.service` is enabled. `pve-ha-lrm` and `pve-guests` wait for it. CT122 is running. `https://jellyfin.cloudigan.net` returned 200.
- ✅ **Leantime login brand** — 2026-12-04. Reinstalled on CT206 from `ansible/leantime-brand/CloudiganBrand/`. Logo fills the blue panel and sits on the form column. Favicon is the Cloudigan gear.
- ✅ **ERPNext** — 2026-12-02. CT207 `10.92.3.86` prox2. `frappe/erpnext:v15.127.0` plus MariaDB 11.8 and Redis. Public `https://erp.cloudigan.net/login` returned 200. Admin password is in `ansible/secrets/erpnext.env`. Tuesday business ring.
- ✅ **HHV offboard** — 2026-11-30. CT198 and CT199 destroyed. Lab DNS, NPM, NetBox, Kuma, and HAProxy entries removed. No `hhv` database. Public name left on Cloudflare. Handoff is done. Registry and patch-cadence edits are still local.
- ✅ **Offboard unused apps** — 2026-11-27. Authentik CT170, Kimai CT111, Plane CT184, Vikunja CT189, BookStack CT130. Containers, disks, NetBox, NPM, Technitium, Wix aliases, and their databases are gone. Workflow is `/offboard` (`scripts/ops/offboard-app.sh`).
- ✅ **Uptime Kuma 2.5.12** — 2026-11-27. CT153 memory raised to 2 GB. Frontend installed from the published bundle.
- ✅ **Leantime Cloudigan Internal** — 2026-11-27. Project 40 under Cloudigan IT Solutions LLC. Zammad, alerts, capture, bills, and timelog gaps write there (D-HOMELAB-025). n8n and untangle-sync CT202 are live. Repo copies are not committed. Vikunja Inbox was not migrated.
- ✅ **prox1 GPU + rebalance** — 2026-11-26. Kernel `7.0.14-30-pve` had no NVIDIA module. DKMS 550.163.01 rebuilt after `proxmox-headers-7.0.14-30-pve`. Jellyfin HA recovered. Moved VM106/107/108 and 16 CTs from prox3 to prox1 (greens and HAProxy standby CT139). VIP stayed on CT136. prox1 apt upgrade set was empty.
- ✅ **Postgres replica rebuild** — 2026-11-26. CT151 datadir was empty. Rebuilt from CT131 with slot `replica_151`. Streaming, async. VIP stays on the writable primary. Cluster remains 17.12.
- ✅ **Third-party stable upgrades** — 2026-11-26. Media, monitoring, Kimai 2.73.0, NetBox 4.7.6, n8n 2.49.7, Zammad 7.3.0, Plane v1.5.1, NPM 2.17.1, Omada 6.3.0.112, Vaultwarden 1.37.5, Semaphore 2.20.23, AdGuard 1.0.0. Redis stays the Ubuntu 8.0.5 package.
- ✅ **TheoShift OS cutover** — 2026-11-21. LIVE green CT132, STANDBY blue CT134. Record is the `theoshift` handoff. Node 18 and the pre-upgrade snapshots are gone.
- ✅ **Documenso** — 2026-11-18. CT205 on `truenas-zvol`, database `documenso` on VIP `10.92.3.23`, NPM `sign.cloudigan.net`. Outbound mail is a local SMTP relay into Cloudigan Mail as `sales@cloudigan.com` (2026-11-25). Signup limited to cloudigan.com and cloudigan.net.
- ✅ **zvol leftovers** — 2026-11-18. Stopped the stuck vzdump jobs, then moved Authentik CT170, LibreNMS CT152, and QuantShift bot primary CT100 onto `truenas-zvol`. Failover monitor on CT101 was stopped for the bot copy and is active again. CT151's root disk remains on NFS.
- ✅ **zvol waves 4–5** — 2026-11-18. Technitium CT145 and the single containers, including NPM CT121, are on `truenas-zvol`.
- ✅ **zvol wave** — 2026-11-17. Blue-green both colors, HAProxy CT136/CT139, AdGuard CT140, and replica CT131 are on `truenas-zvol`. PBS snapshot of CT191 succeeded. VIP `10.92.3.33` is back on CT136.
- ✅ **Host drain uses restart migration** — 2026-11-15. `pct migrate --online` still unimplemented through pve-container 6.1.18. `patch-cadence.sh` on prox1 uses `--restart` for containers and `qm migrate --online` for VMs. CT137 and VM106 started with `onboot=1`. CT190 `onboot=0`. VM107 `onboot=1`.
- ✅ **Postgres role switch repair** — 2026-10-17 02:00 promoted CT151 (`10.92.3.31`); VIP `10.92.3.23` stayed there. Quote-stripping bug aborted the CT131 rebuild. Replica restored the same morning (streaming, lag 0, slot `replica_131`). `replicator` password rotated. `max_wal_senders=10` on both. Script on prox1 and `origin/main` (`91b1596`)
- ✅ **Patch cadence** — cron on prox1 and n8n workflow Homelab patch ring. Empty targets log and skip. HOLD file pauses apply mode (2026-10-12)
- ✅ **Postgres role switch** — D-067 / D-HOMELAB-019. VIP `10.92.3.23` follows a promote. The old primary is rebuilt as the replica (2026-10-12)
- ✅ **Edge patch** — DNS standbys, Technitium CT145, AdGuard CT140, NPM CT121. OpenResty held for the SHA-1 repo key (2026-10-06)
- ✅ **Single containers and blue-green** — media, business, identity, automation, lab, cameras, monitoring, Vaultwarden, Jellyfin 12.2. HAProxy failover tested (2026-10-06)
- ✅ **adguard-2** — TrueNAS Docker `adguard-standby` renamed to `adguard-2` at `10.92.3.204` without a restart (2026-10-04)

### Next steps
1. Review local candidate `review/inf-ci-001-job-isolation` (`3d3908b`). Do not push, ship, sync, or switch LIVE unless asked. qa-01 remains release authority.
2. Rerun vzdump for CT153, CT200, CT196, CT185, and CT133. Leftover TrueNAS `@vzdump` snapshots are gone. `backup-retry.sh` already marked those guests for 2026-12-28, so a script rerun will skip them.
3. Finish dc-01 VM108 December CU install. Reboot only if Windows requires it. Do not start Server 2025 Setup.
4. TrueNAS 25.10.10 is downloaded. Apply on Saturday per PATCH-RINGS. Do not reboot TrueNAS on Monday.
5. QuantShift v1 CT100/101/137/138 are stopped, `onboot=0`. Archived, not offboarded. Do not start them.
6. Postgres stays 17.12 (D-HOMELAB-024). CT131 is primary and holds VIP `10.92.3.23`. CT151 is streaming on `replica_151`. Both guests are Debian 13. Do not reboot the primary outside the Monday procedure.
7. Leave CT100 and CT101 on `truenas-zvol`. Pre-build ER7206 WAN, LAN, DHCP, and leave ACLs at defaults. SG3428XMP inform URL is `10.92.0.34?dPort=29810&mPort=29814&omadacId=a23a83fab1d245662222e987420d81e7`. Do not adopt until it actually sends discovery.
8. Chatwoot stays on local pgvector Postgres unless a planned window moves it. Zammad app already uses shared Postgres; leftover local `zammad-zammad-postgresql-1` is unused.

### Queued
- **Chatwoot site widget** — later `cloudigan-www` session replaces `ZammadChatWidget`.

### Paused (unchanged)
- **dc-01 Server 2025** — backlog. Guest stays Windows Server 2022. ISO remains mounted on VM108 `D:`. Do not start Setup.
- **Cloudigan Vault MSP**
- **TIP Generator** — removed from the patch rotation. CT190 and CT191 are stopped, `onboot=0`, root disks on `truenas-zvol`.
- **LDC / QuantShift / chapter-hub-dev destroy** — approved retire later only

---

## Known Issues

- **CT150 mail relay is live only** — 2026-12-16. `relayhost=[127.0.0.1]:2525` and `smtp_tls_security_level=none` are set with `postconf` on the monitoring container. A rebuild would go back to direct delivery.
- **Zammad proxy env is live only** — 2026-12-16. `NGINX_SERVER_SCHEME` and `RAILS_TRUSTED_PROXIES` are in `/opt/zammad/.env` on CT186. The Graph mailbox `help@cloudigan.com` is in the Zammad database. Neither is in this repo.
- **LXC pre-start hook 255** — 2026-12-16. CT134 and CT187 failed `lxc.hook.pre-start` during vzreboot and stayed down. Manual `pct start` worked. CT134 warns that systemd 259 may need nesting. CT187 already has nesting.
- **Cursor blue-green MCP** — 2026-12-25. Reload started a new process, but this session still returns `Unknown app: devascent`. An older MCP process from 00:26 is still running.
- **vzdump can freeze a live LXC** — 2026-10-30 job `c9d7131d` suspended CT132 (theoshift-green) after a day-long rsync. Live was switched to blue CT134. The final rsync was still stuck when checked. Confirm the cgroup is thawed before treating green as standby.
- **Postgres cluster is 17.12** — do not upgrade to 19. CT151 replicator HBA lines are still `md5`. App logins are still `md5`. NetBox 4.7.6 has no `API_TOKEN_PEPPERS`, so v2 API tokens do not work.
- **Jellyfin dbus reboot** — 2026-12-25. CT122 package upgrade flagged a reboot for `dbus`. Jellyfin is active and HTTP 200. Reboot when convenient.
- **Host mail backlog** — 2026-12-18. prox1 still had about 629 deferred messages after Graph 429. New mail sends. Postfix retries slowly (`smtp_destination_rate_delay=2s`).
- **prox1 hdd-pool** — 2026-12-26. Pool is ONLINE. Disk `ZAD8KXQN` is ONLINE after the 2026-12-19 resilver. Feature flags are still not upgraded. Earlier fault record was 2026-12-18.
- **Midnight backups incomplete** — 2026-12-20. Morning HTML summary counted 36 guests with a PBS snapshot from the last 18 hours and 1 failure. CT201 later backed up after the leftover TrueNAS `@vzdump` clone was deleted. CT139 retry was not rechecked on 2026-12-21. TrueNAS clone delete can still return EBUSY. Lock heal does not yet remove a TrueNAS `@vzdump` snapshot when Proxmox has no matching snapshot.
- **dc-01 Server 2025** — backlog (2026-12-25). ISO is mounted on VM108 `ide2` as `D:`. dc-01 is still Windows Server 2022 Standard. Do not start Setup.
- **dc-01 Windows is not activated** — 2026-12-21. Server Standard KMS client is in Notification mode, `0xC004F056`. Last activation attempt went to `127.0.0.2:1688`.
- **Corosync is one link** — 2026-12-18. Membership still uses `10.92.0.5`, `.6`, and `.7` only.
- **n8n URL** — 2026-12-18. Use `https://flows.cloudigan.net`. NPM host `flows.cloudigan.net` forwards to `10.92.3.79:5678`. Lab name `n8n.cloudigan.net` is removed.
- **Postgres HA scripts are live only** — 2026-12-18. Dump, replica rebuild, WAL receive, restore drill, alert rule, and failover webhook are on prox1 and CT150. Repo copies are not committed.
- **No LXC live migration** — `pct migrate --online` still dies on pve-container 6.1.14 and 6.1.18 ("lxc live migration is currently not implemented"). Host patching uses `--restart` for containers and `qm migrate --online` for VMs. Guests without `onboot=1` stay stopped after the host `startall`.
- **prox1 storage VLAN is up** — `10.92.2.5` on `vmbr0922`. `ens3f0` still carries guest VLAN 923 as well as storage VLAN 922.
- **prox2 guest trunk is on `enp4s0f1`** — `vmbr0923/924/925` left 1G `eno1`. `vmbr0925` has no guests; its bridge MTU is pinned to 1500.
- **Five client VMs still no SSH** — ak1-ifw03-p001 `172.22.240.2` no route; GEO-ETL-D001 `10.60.148.101` no route; ak1-rtr03-p001 / DGG-UB-P002 / GEO-KALI-P001 vault password fail (guest ops also failed)
- **joel-win11** — VM created; OS not installed
- **Omada** — SG3428XMP `10.92.0.2` hardware 3.20, firmware 3.20.28 Build 20260509, MAC `B0-19-21-40-9C-65`, serial `2247460000486`. Inform URL is CT142. `controller discover` and re-saving the URL send no UDP (checked 2026-11-26, including a MAC capture). A syslog test to `10.92.0.34:514` did leave the switch; that host was removed. UDP 29810 to the switch gets no reply. No device key in software. SSH port 22 wedges; toggling it from the web API brings it back. Do not adopt. Do not cron discover. ER7206 is still standalone and SNMPv3 is authNoPriv/MD5 only.
- **Scrypted** — sustained Baichuan disconnect storm possible under multi-stream load; Garage `.remote` often empty; H.265 codec warnings; NFS EBUSY on prune
- **TrueNAS media-pool** — interim; evacuate before disk rebuild
- **Technitium** — production passwords (not `admin`/`admin`); API token for automation
- **prox `hdd-pool`** — 2026-12-26 ONLINE. `ZAD8KXQN` is ONLINE after the 2026-12-19 resilver.
- **NPM cert #30** — not attached to a live host. `adguard-2.cloudigan.net` cert is valid through 2027-01-02 (D-HOMELAB-007)
- **Host packages** — 2026-12-27. prox1/2/3 are `pve-manager/9.3.1` on kernel `7.0.14-36-pve`, 0 pending dist-upgrade. NVIDIA 620.70.10 on prox1. TrueNAS 25.10.8 has 25.10.10 downloaded. PBS recovered 2026-12-28 and is 4.2.16. NPM OpenResty repo is restored after the Debian upgrade.
- **dc-01 December CU** — 2026-12-28. VM108 still installing KB890830, KB5139776, Defender, and KB5143584. Search still reports `pending=4`. TiWorker is busy. Guest-exec sometimes times out.
- **PBS catch-up** — 2026-12-28. Overnight vzdump failed while PBS VM110 was unreachable. Catch-up retry succeeded for the other failed guests. CT153, CT200, CT196, CT185, and CT133 failed because leftover TrueNAS `@vzdump` snapshots already existed while Proxmox had no matching `vzdump` snapshot. Those five snapshots were deleted. vzdump has not been rerun yet.
- **CT209 DNS** — 2026-12-28. Technitium queries from CT209 timed out. LXC nameserver is now `10.92.3.10 10.92.3.11`.
- **Quote Builder OS** — 2026-12-28. LIVE GREEN CT201 and STANDBY BLUE CT200 are both Ubuntu 26.04.1 and Node 26.15.1. Traffic was not switched.
- **cory-win 21H2** — 2026-12-26. VM107 is Windows 11 21H2 build 22000, which is out of servicing.
- **AP controller** — `10.92.0.10` UI ports were closed on 2026-10-04. Access points are still on that controller
- **Intro Skipper** — installed; analysis completion not confirmed

---

## Uncommitted work

- 2026-12-16 CT150 Postfix `relayhost` and CT186 `/opt/zammad/.env` are live only. They are not in this repo.
- Host mail-relay units and the CT150 disk resize are live only.
- Self-heal scripts shipped in `8ad3f6e`. Renvis service healer shipped in `4727fd1`.
- Offboard inventory shipped in `86d22b6`. Local follow-up in `scripts/ops/offboard-app.py` skips a missing database and finishes verify. `.cloudy-work` APP-MAP, detect-standby, and blue-green-apps.json leftover RLH lines are local.
- untangle-sync Leantime cache/backoff is live on CT202. The untangle repo copies are not committed.
- Do not force-push.
- 2026-12-25 current-stable policy, Ansible pins, OS-upgrade scripts, NVIDIA 620 pin, and watchdog archived QuantShift names are local. Checkpoint commits context files only.

---

## Exact Next Command

```text
# Review local candidate review/inf-ci-001-job-isolation at 3d3908b. Do not push or switch LIVE. Then rerun vzdump for CT153 CT200 CT196 CT185 CT133.
```

**Next action:** Review the local INF-CI-001 candidate. Do not push, ship, sync, or switch LIVE. qa-01 remains release authority. Then rerun vzdump for CT153, CT200, CT196, CT185, and CT133.

---

## Infrastructure quick reference

| Service | Primary | Notes |
|---------|---------|--------|
| prox1 | `10.92.0.5` | Lenovo P920, no BMC; GPU; storage `10.92.2.5` |
| prox2 | `10.92.0.6` | iDRAC `10.92.0.16`; tag `78F8XV1`; X520; `10.92.2.6`; guest trunk on `enp4s0f1` |
| prox3 | `10.92.0.7` | iDRAC `10.92.0.17`; tag `8W72DZ1`; X520; `10.92.2.7` + guest trunk on `enp4s0f1` |
| TrueNAS | `10.92.0.3` / NFS `10.92.2.200` | LAG on SX3016F ports 3–4 |
| Switch | SG3428XMP `10.92.0.2` | uplink port 25 → SX3016F |
| SX3016F | `10.92.0.4` | jumbo 9216; TrueNAS LAG; host ports unbonded (D-HOMELAB-017) |
| Omada | CT142 `10.92.0.34` | **8 GB** RAM; `omada.cloudigan.net` |
| Scrypted | CT180 `10.92.3.15` | Driveway `.184`, Garage `.189`, Front Porch `.190` |
| Quote Builder | CT200/201 `.100`/`.101` | blue CT200 on prox3, green CT201 on prox1 |
| Jellyfin | CT122 `10.92.3.20` | HA on prox1. UVM nodes from `nvidia-uvm-nodes.service` (D-HOMELAB-030) |
| Plan | `.cursor/plans/3-node_cluster_architecture_*.plan.md` | Hybrid NFS + local |
