---
date: 2026-11-10
purpose: Scratchpad for today's discoveries (promote on /end-day)
---

## 2026-11-15

### Discoveries / Notes
- TrueNAS updated 25.04.2.6 → 25.10.8. Pool stayed online. Internet path is the ER7206, not the NAS.
- PBS is VM 110 on prox2, datastore `homelab` (4 TB sparse zvol, excluded from its own backup). UI `https://pbs.cloudigan.net` via NPM `10.92.3.3`.
- Plugin 2.1.24 on prox1/2/3. Transport is iSCSI on `10.92.2.200`, not NVMe/TCP.
- Lab servers use Technitium `.10` and `.203`. AdGuard stays on the DHCP path. `10.92.3.19` is not a resolver.
- prox1 enterprise apt source returned 401 and is disabled. prox1 still has pending package upgrades.
- Six abandoned vzdump working directories remain under the backup export.

### Decisions to Promote
- D-HOMELAB-021. Servers query Technitium. Published names point at NPM.

### Blockers / Risks
- Existing guest disks are still raw files on NFS. Snapshot backups of those LXCs can still suspend them.

## Today

### Focus
- Close patch-cadence gaps. Remove TIP Generator from the rotation.

### Discoveries / Notes
- Saturday 2026-11-07 promoted CT131. CT151 is the replica. prox1 was not rebooted.
- prox2 and prox3 host jobs aborted because `pct migrate --online` is unimplemented. One failed migrate used to cancel the node.
- Sunday patched standbys only. Six apps were promoted 2026-11-09. FactorPoint green and TheoShift blue were patched in place today.
- Missed rings ran today: edge, data, cameras, gpu, and a new retired group (LDC, QuantShift, bots 100/101). Omada CT142 got OS packages. Controller image unchanged.
- Monday `check` stopped early because SSH ate the container list. `run_node` now uses `ssh -n`.

### Decisions to Promote
- None. Host behavior is recorded in `documentation/PATCH-RINGS.md`.

### Blockers / Risks
- Wednesday prox2 and Thursday prox3 will reboot every guest on that node. Live FactorPoint is on prox2.
- TrueNAS is still 25.04.2.6 with no update. PBS still needs 25.10 for zvols.

### Links / Commands
- `scripts/ops/patch-cadence.sh`
- `documentation/PATCH-RINGS.md`

---
date: 2026-11-14
purpose: Scratchpad for today's discoveries (promote on /end-day)
---

## Today

### Focus
- Finish the access-point move onto Cloudigan Lab, then prepare the ER7206 adopt.

### Discoveries / Notes
- Site Migration (Global View → Settings → Migration) put every AP on CT142. The site is Home Network. Controller Migration was not used.
- Garage AP was powered off during the first wave, then brought over. All APs are on that site.
- Alma on Home Network and Alma on Cloudigan Lab match on the visible fields. The key is hidden. VLAN is Default on both.
- This Mac reached the internet after the AP move.
- Adopting the ER7206 overwrites the live router with the Cloudigan Lab Internet and LAN. Copy the standalone LAN list first. DHCP DNS stays AdGuard `10.92.3.11` and `10.92.3.204`. Do not retag the SX3016F.

### Decisions to Promote
- None. Gateway stays unadopted until the controller LAN list matches the router.

### Blockers / Risks
- Move to Site replaces AP config with the destination site. A mismatched Alma key drops clients.
- March `NETWORK-INFRASTRUCTURE.md` is older than the VLAN split. Do not type those VLAN IDs onto the controller without checking the router.

### Links / Commands
- CT142 `https://omada.cloudigan.net` (`10.92.0.34`)

---
date: 2026-11-15
purpose: Scratchpad for today's discoveries (promote on /end-day)
---

## Today

### Focus
- Explain stopped guests, then keep the next host reboot from leaving them down.

### Discoveries / Notes
- CT137 `quantshift-blue` and VM106 `cloudy-renvis01` were stopped by host `startall` because `onboot` was off. Both are running with `onboot=1`. CT190 `tip-blue` stays stopped with `onboot=0`. VM107 `cory-win` now has `onboot=1`.
- `pve-container` 6.1.18 still rejects LXC live migration. prox1 `/usr/local/sbin/patch-cadence.sh` now uses `pct migrate --restart` and `qm migrate --online`.
- VM106 booted with a warning: EFI 2011 certificates are expired. Enroll the 2023 keys only while the VM is shut down, and disable BitLocker protectors first.
- Stripe MCP connects with the new agent key after a full Cursor restart. Account is Cloudigan IT Solutions LLC. Expire the old restricted key.
- Proxmox MCP ticket refresh is in the local `mcp-server-proxmox` tree (not this repo). From this Mac, `10.92.0.5:8006` was unreachable (`EHOSTUNREACH`).

### Decisions to Promote
- None. Host migration behavior is in `documentation/PATCH-RINGS.md`.

### Blockers / Risks
- CT191 `tip-green` is still running. The Level B archive said both tip containers were stopped.
- Next prox2/prox3 window will restart containers while they move. Pinned guests stay.

### Links / Commands
- `scripts/ops/patch-cadence.sh`
- `documentation/PATCH-RINGS.md`

## 2026-11-18

### Discoveries / Notes
- Access points are in Cloudigan Lab. User confirmed the site move is done.
- Blue-green both colors, HAProxy CT136/CT139, AdGuard CT140, replica CT131, and bot standby CT101 are on `truenas-zvol`.
- CT151 is the Postgres primary. CT131 is in recovery and streaming from `10.92.3.21`.
- HAProxy VIP `10.92.3.33` returned to CT136 after the disk move. Standby config was copied from CT136 before the move.
- CT191 PBS snapshot used snapshot mode. The first clone delete hit EBUSY; a retry removed it.
- Bot failover is `quantshift-failover-monitor` on CT101. It does not stop CT100. HAProxy trader backends are unused.

### Decisions to Promote
- None.

### Blockers / Risks
- Forcing a bot failover while CT100 is trading leaves both sides running.
- Technitium CT145 and wave 5 single containers, including NPM CT121, moved to `truenas-zvol` on 2026-11-18. `https://omada.cloudigan.net` returned HTTP/2 200 after NPM started.
- Still on NFS after the afternoon moves: Postgres primary CT151 and the VMs. Authentik CT170, LibreNMS CT152, and QuantShift bot CT100 are on `truenas-zvol`. Bot equity and crypto services are active on CT100. The CT101 failover monitor is active. Standby bot services are inactive.
- prox3 iSCSI portal login is now automatic. prox1 is still manual.
- prox1 simulated dist-upgrade: ~125 packages, `pve-manager` 9.2.20 → 9.2.28, no new kernel. Saturday promote of CT131 would put Postgres back on prox1.
- RLH University containers, DNS, NPM, and a blue/green switch are done. Details are in the `rlh-university` handoff. Ansible playbooks for that standup are still uncommitted in this repo. The DB password file is gitignored.
- Incomplete vzdump working dirs remain for CT170 and CT152. Monitoring sync to CT150 failed (`scp: Connection closed`).

## 2026-11-19

### Discoveries / Notes
- Documenso is CT205 at 10.92.3.5 on `truenas-zvol`. https://sign.cloudigan.net returns the sign-in redirect.
- Database `documenso` is on the Postgres VIP 10.92.3.23 (primary CT151). Signup is limited to cloudigan.com and cloudigan.net.
- Outbound mail is a container SMTP relay that posts to Cloudigan Mail as noreply@cloudigan.com. A `documenso` API key is on mail blue and green.
- Graph accepted "Please confirm your email" at 2026-11-19 12:32Z and a plain "Your Documenso confirmation link" at 12:37Z, both to cory@cloudigan.com.
- Mail.Read is denied on the Graph app, so inbox, junk, and sent items could not be read.

### Decisions to Promote
- None.

### Blockers / Risks
- Confirmation messages are accepted by Graph and still not seen in the mailbox. Check Junk and Quarantine.
- Relay source sits in `ansible/playbooks/files/`, which `.gitignore` ignores, so a fresh clone does not contain it. The running copy is on CT205.
- Saturday must not promote CT131. CT151 stays the primary until it is the replica, then its disk can move off NFS.

## 2026-11-20

### Discoveries / Notes
- Fleet OS work is one container at a time. TheoShift green is the active app. See the `theoshift` handoff.
- CT132 is Ubuntu 26.04.1. The first attempt replaced Node 18 and was rolled back. The held retry kept Node 18, then Node 26 was installed beside it.
- `pct snapshot` is unavailable on `truenas-zvol`. Snapshots go through the TrueNAS plugin. Rollback only works for the newest snapshot.
- Proxmox hosts are already 9.2.0. Pending work is a package dist-upgrade, not a major version jump. Not applied.
- Postgres CT131 and CT151 stay on Debian 12. A Debian 13 upgrade would jump the Postgres major.

### Decisions to Promote
- None.

### Blockers / Risks
- Superseded 2026-11-21. TheoShift traffic is on green. See the `theoshift` handoff.

## 2026-11-21

### Discoveries / Notes
- TheoShift cutover is done. LIVE is green CT132. STANDBY is blue CT134. Both are Ubuntu 26.04.1 and Node 26. Details are in the `theoshift` handoff.
- NodeSource Node 18 and the three pre-upgrade ZFS snapshots were removed. There is no disk rollback to the old OS.
- Green `pm2 update` stopped the live app for about two minutes. The app was restored on Node 26 before Node 18 was removed.

### Decisions to Promote
- None.

### Blockers / Risks
- Do not switch TheoShift traffic unless asked. Notify-blast work is still open in the handoff.

## 2026-11-24

### Discoveries / Notes
- Fleet OS wave from 2026-11-21 finished. Logs on prox1 under `/var/log/os-upgrade/`. Debian media CT120, CT124, CT125, CT127, CT129 are Trixie. Scrypted CT180 is 26.04.
- `pct snapshot` fails when a guest has an `mp0` bind. Rollback for those disks is the TrueNAS zvol snapshot `pre-os-20261121`.
- Plex CT128 stayed on Ubuntu 24.04. NVIDIA 550 userspace packages are not installable after third-party apt sources are set aside. The service stayed up.
- App updates after the OS hop are still open except Kimai, BookStack, Vikunja, Documenso, API blue, FactorPoint blue, and Mail green.
- Traffic already switched: API live CT181, FactorPoint live CT185, Mail live CT197.

### Decisions to Promote
- Postgres OS and major upgrade are last. NVIDIA stays at 550.163.01-2. Node target for this wave is 26.13.1.

### Blockers / Risks
- Jellyfin CT122 was stopped in HA error because `/dev/nvidia-uvm` was missing. `nvidia-modprobe -u` created the nodes, HA was cleared, and the container started. `https://jellyfin.cloudigan.net/health` returns 200. OS is Ubuntu 26.04.
- LDC green CT135 had no address: `systemd-networkd` exited 243 on `ImportCredential`. A drop-in clears that, and the service is active on `10.92.3.25`. App rebuilt from `b0adbf1`, migrations applied, PM2 restarted by hand after `pm2 jlist` came back empty. Traffic switched to green. `https://ldctools.com/api/auth/providers` returns 200.
- QuantShift blue CT137 is Ubuntu 26.04 and Node 26.13.1. Traffic switched to blue. `https://quantshift.io/api/system/server-info` returns 200. Green CT138 was upgraded later the same day.
- Chapter Hub traffic switched to green CT194. Standby blue CT193 was then upgraded to Ubuntu 26.04.1 and Node 26.13.1. The first attempt rolled back because `npm` was not on PATH after the tarball extract. The prox1 script now calls `/usr/local/bin/npm` and keeps an existing `pre-os-20261121` snapshot. `https://hub.cloudigan.net/api/auth/providers` returns 200.
- HHV traffic switched to blue CT198. Standby green CT199 is Ubuntu 26.04.1 and Node 26.13.1. `https://helpfulhirschventures.com/` returns 200.
- LDC standby blue CT133 and QuantShift standby green CT138 are Ubuntu 26.04.1 and Node 26.13.1. Both health checks return 200. Quote Builder was not touched.
- CT172 `/alive` was a Docker NAT failure. Restarting Docker restored it. CT171 was upgraded to Ubuntu 26.04.1 and its Docker daemon was restarted the same way. Both `/alive` checks and `https://vault.cloudigan.com/alive` return 200. Bot CT100 is still Ubuntu 24.04 and trading. CT101 is already 26.04 and stopped.
- HAProxy standby CT139 is Ubuntu 26.04.1. Live CT136 was upgraded 22.04 → 24.04 → 26.04.1 while keepalived was masked and the VIP stayed on CT139. The first live attempt rolled back: `curl` was missing, then the disk was 508 MB short, then DNS had no nameservers. Disk was freed, `/etc/resolv.conf` is static (`10.92.3.10`, `10.92.3.203`), and the VIP is back on CT136. Public checks return 200.

## 2026-11-25

### Discoveries / Notes
- Plane on CT184 was crash-looping. Compose had started without `plane.env`, so the API looked for `plane-db`. Postgres `10.92.3.23` was up. Stack restarted with that env file. `space` health check now uses `wget`.
- theoshift-blue CT134 had `eth0` down. `systemd-networkd` exited 243 on credentials. Drop-in restored `10.92.3.24`.
- nginx-proxy CT121 was 92% full. Yarn cache, apt cache, journals, and old logs. Now 45%, journal capped at 50M.
- ops-stack CT202 and postgres-replica CT151 had no node_exporter. Both now answer on 9100.
- n8n CT188 could not reach Postgres because Docker NAT rules were gone. Restarting Docker restored masquerade. The public webhook is no longer 503.
- Watchdog only asked prox1, then tried to start containers that were already running on prox3. It now uses the cluster resource list and starts a container only when Proxmox says it is stopped. Service runs on system Python 3.14. The 3.12 venv is dead.
- `ContainerDown` is now `HostMetricsDown` (warning). TIP monitors are paused. ntfy test to `homelab-alerts` returned 200. The CT150 email relay still has an empty journal.
- LibreNMS CT152 is up with one never-polled device (`10.92.0.1`) and no alert rules.

### Decisions to Promote
- D-HOMELAB-022. Outbound mail uses Cloudigan Mail. `noreply@` does not take replies. Documenso stays `sales@`. Ops alerts use `notifications@cloudigan.com`.

### Blockers / Risks
- Email to `cory@cloudigan.com` is not proven. ntfy is the path that worked.
- Subscribe the phone to `https://push.cloudigan.net/homelab-alerts`. The topic is still world-readable.

## 2026-11-26

### Discoveries / Notes
- SG3428XMP is running 3.20.28. Backup image is 3.20.16. NTP is Cloudflare `162.159.200.1` and `162.159.200.123`, UTC-05:00. A 2006 clock was not why discovery was missing.
- Inform URL is `10.92.0.34` with dPort 29810, mPort 29814, omadacId `a23a83fab1d245662222e987420d81e7`. `omada.cloudigan.net` is NPM `10.92.3.3`, not the controller.
- `controller discover` is supposed to send an announcement. A capture on CT142 saw no UDP from `10.92.0.2`. The Mac Discovery Utility listens on UDP 29810 and stayed at zero devices. Its search box only filters that list.
- The stock Discovery Utility jar has Windows and Linux JavaFX only. A Mac copy with JavaFX 17 mac-aarch64 libraries opened the window.
- SSH as `ssh switch` (key `~/.ssh/sg3428xmp`) worked, then port 22 timed out. HTTPS still works. SSH is still enabled on port 22 with max 5 sessions. The web API can toggle SSH off and on; that brings port 22 back. It wedges again after CLI use.
- ER7206 2.3.1 SNMPv3 stays authNoPriv and MD5. 2.3.6 and 2.3.10 do not add AuthPriv.
- Hardware is SG3428XMP 3.20, MAC `B0-19-21-40-9C-65`, serial `2247460000486`. `V3.36` firmware `3.30.7` is a different hardware line. `3.20.28 Build 20260509` is the latest image for 3.20, 3.26, and 3.28.
- `controller discover` and re-saving the inform URL both succeed and emit no UDP. A MAC capture during discover showed only RSTP. ECS faults are empty. Install state is 35. Uptime was about two hours, so a boot today did not start discovery.
- UDP from the switch works. A temporary syslog host to `10.92.0.34:514` produced one packet from `10.92.0.2`, then that host was removed. The remote-log table is empty.
- Ports 29810–29817 and 8043 are closed on the switch. A UDP 29810 probe from CT142 arrived and got no reply. There is no device key in the CLI or system info.
- LibreNMS login 419 is a second POST. The 6:47 POST to `https://netmon.cloudigan.net/login` returned 302 and saved a session. Laravel then rotates the CSRF token. A second POST two seconds later, and refreshes of that error page, return 419. A fresh GET of `/` is the way back in. One login POST with a matching cookie succeeds.
- Documenso already hosts multiple organisations on CT205. Each org sets logo, website link, email footer, and document defaults. Teams inherit those and can override them. Signing links stay on `sign.cloudigan.net`. Outbound mail stays the instance SMTP sender. Custom From domains and per-org SSO are Enterprise. Signup is still limited to cloudigan.com and cloudigan.net.
- Outbound mail is on Cloudigan Mail. Alertmanager CT150 posts to `/v1/send` as `notifications@cloudigan.com`. Documenso sends as `sales@cloudigan.com`. Cloudigan API `edebd54` is live on green CT182; customer mail is `noreply@` and ops alerts are `notifications@`. Tests to `cory@cloudigan.com` were accepted.
- TheoShift and LDC Tools still use the SMTP account stored in each app. They do not call Graph.

### Decisions to Promote
- Do not adopt the SG3428XMP until it transmits discovery. Firmware 3.20.28 did not fix that.
- Do not cron `controller discover`. A device-key or serial preconfig does not make this switch announce.

### Blockers / Risks
- The discovery sender on 3.20.28 does not transmit. Do not reboot the core switch unless asked.

## 2026-11-27 mid-day

### Discoveries / Notes
- PBS backups already land on iSCSI zvol `media-pool/proxmox/vm-110-disk-1` (4 TB, mounted `/mnt/datastore`). The OS disk is `vm-110-disk-0`.
- 85 guest disks are on `truenas-zvol`. NFS `truenas-proxmox` still has VM105, VM106, VM107, VM108, CT151, CT203, CT204, and the PBS cloud-init image.
- NFS `truenas-backups` is idle. It holds 510 vzdump archives, about 2.6 TB, plus logs, four failed `.tmp` dirs, two RLH file copies, and three tiny Leantime dumps.
- All 29 vzdump jobs now target `pbs` with the same retention. Schedules are not uniform: 24 daily, plus duplicate `02:00` and `sun 03:00` sets, one Saturday, and one monthly.
- `https://university.cloudigan.net` returned 503. Neither RLH container listens on 3001. No `node_modules` or `.next` build. Blue has no Node binary.
- Live color is not stored. Read HAProxy when checking. RLH is enrolled on Cloudigan Lab Management.

### Decisions to Promote
- D-HOMELAB-027. PBS is the backup target. Do not remove either NFS export until the move is proven.

### Blockers / Risks
- PBS has no snapshot yet for the guests that only exist on the NFS backup export.

## 2026-11-27

### Discoveries / Notes
- prox1 rebooted onto kernel `7.0.14-30-pve` with no NVIDIA module. Installed `proxmox-headers-7.0.14-30-pve` and rebuilt DKMS `nvidia-current` 550.163.01. NVENC works in Jellyfin CT122 and Plex CT128. `apt-get -s upgrade` on prox1 was empty.
- Jellyfin HA was `error` because `/dev/nvidia-uvm` was missing at boot. Cleared with `ha-manager set ct:122 --state disabled`, then `started`.
- Rebalanced off prox3 onto prox1. Live: VM106, VM107, VM108. Restart: CT150, CT152, CT184, CT186, CT188, CT202, CT142, and greens CT172, CT182, CT187, CT194, CT197, CT199, CT201, CT204, plus HAProxy standby CT139. VIP `10.92.3.33` stayed on CT136. GPU guests, CT131, CT151, NPM, and AdGuard were not moved.
- CT151's Postgres datadir was empty. Rebuilt from CT131. Replica is streaming on 17.12. Slot `replica_151`.
- PostgreSQL 19 would break the documented n8n support window (16, 17, 18). Cluster stays 17.12. D-HOMELAB-024.
- Authentik 2026.8.7 refused the skip from 2024.12.1 and was rolled back. Server is healthy on 2024.12.1.
- Uptime Kuma 2.5.12 died in the Vite build (container max 1 GB). Restored to 2.2.1, service active.
- NetBox 4.7.6 is serving. `API_TOKEN_PEPPERS` is unset, so v2 API tokens do not work.
- Zammad 7.3.0 and n8n 2.49.7 are up. NPM is 2.17.1 with the existing proxy hosts and certificates. Plane is v1.5.1.

- Zammad and alert tasks no longer land in Vikunja Inbox. n8n creates them on Leantime project 40, Cloudigan Internal, client Cloudigan IT Solutions LLC. Live on n8n and on ops-sync CT202. Old Inbox tasks were not moved.
- Prometheus opens the Zammad ticket only. The Zammad create trigger makes the Leantime task. Close on either side completes the other.
- homelab-nexus workflow scripts and ops-hub ops-sync are deployed and not committed.

### Decisions to Promote
- D-HOMELAB-024. Do not upgrade this cluster to PostgreSQL 19.
- D-HOMELAB-025. Machine-created tasks go to Leantime Cloudigan Internal (project 40).

### Blockers / Risks
- LibreNMS web was still unhealthy while schema migrations ran. Recheck before treating it as finished.
- Authentik needs every major release between 2024.12.1 and 2026.8.7. Do not jump the tag again.

### Mid-day
- n8n `master` still tests Postgres 16, 17, and 18. No release supports 19. Cluster stays 17.12.
- CT131 had a stuck `snapshot-delete` lock from a busy TrueNAS vzdump clone. Clone and lock are gone. Replica is streaming.
- Uptime Kuma is 2.5.12. CT153 is 2 GB. LibreNMS is already 26.11.0; the image pull did not change.
- Offboarded Authentik, Kimai, Plane, Vikunja, and BookStack. Public aliases removed. Workflow is `/offboard`.
- Ops Hub Kimai timer still calls the removed app.
- CT170 backup archives finished deleting. Other offboard archive deletes were started in the background.

## 2026-11-28

### Discoveries / Notes
- VM105–108, CT151, CT203, and CT204 finished moving onto `truenas-zvol`. All seven are running. VM105 TPM moved during a short shutdown.
- NFS `truenas-proxmox` still has the PBS cloud-init image and unused `151-pre-debian12`.
- PBS datastore still has no snapshot for those guests. `truenas-backups` stays until it does.
- `ansible/playbooks/enroll-production.yml` carries the Cloudigan Lab Management checklist. It does not switch traffic. Not committed.

### Decisions to Promote
- New production enrollment runs `enroll-production.yml` with the app group vars. A docs row is not enrollment.

### Blockers / Risks
- Do not drop either NFS export until PBS snapshots exist.

## 2026-11-30

### Discoveries / Notes
- FactorPoint is enrolled. Live stays blue CT185. Its stuck `snapshot-delete` lock was cleared.
- CT181 failed to return from a Nov 29 reboot (pre-start hook exit 255) and stayed stopped. Started. Public API stays on green. Health is 200.
- TheoShift blue CT134 and RLH blue CT203 were stopped on the same leftover `vzdump` snapshot lock. Both are up. CT134 `:3001` returns 307. CT203 `:3001` returns 200.
- Production is every guest on a patch ring, not only the blue-green enroll playbook. Shared items are `onboot`, `truenas-zvol`, a PBS snapshot, and node exporter.
- Ring 3 group `retired` is now `apps` (CT133, CT135, CT137, CT138, CT100, CT101). prox1 script matches.
- CT101 `onboot` is 0. It stays stopped unless CT100 is dead.
- First PBS snapshots today: LDC CT133 and CT135, Readarr, Radarr, Sonarr, SABnzbd, Calibre-Web, and Plex. PBS VM 110 has a daily job. The 4T disk stays `backup=0`.
- HHV offboard is in the hhv handoff. CT198 and CT199 are destroyed. No Postgres database named `hhv`.
- NPM hosts 114–116 and certs 118–120, NetBox, Kuma, and HAProxy on CT136 and CT139 no longer route HHV.
- Lab Technitium A records are gone. NS and SOA stay. Public NS is Cloudflare. Apex and the Vercel `www` CNAME were not changed.
- MCP `server.js` still lists `hhv`. Registry and patch-cadence edits are local and uncommitted.

### Decisions to Promote
- A patch ring is enough to call a guest production. The enroll playbook stays for a blue-green pair.
- CT101 does not auto-boot.

### Blockers / Risks
- Seven blue-green apps are accepted and not yet run through `enroll-production.yml`. HHV is off that list.

## 2026-12-01

### Discoveries / Notes
- Show dialogue is in the center of 5.1. Plex and Jellyfin play left/right, so music remains and voices drop. Files are intact.
- Plex CT128 is already `1.43.5.11079`. Public feed has no newer build. Release notes do not fix the center channel. Apple TV app `2026.23.1` notes do not either.
- NVIDIA is still `550.163.01`. The Nov 26 prox1 reboot rebuilt that module for kernel `7.0.14-30-pve`. It did not change the driver.
- Jellyfin CT122 is `12.4`, the current stable. Health is 200 locally and at `https://jellyfin.cloudigan.net/health`. Last transcode used CUDA plus `hevc_nvenc`. Audio stays on `libfdk_aac`.
- Fourteen library files fail probe because the bytes are not video. Four MKVs start with zeros (Cloverfield remux, Last Jedi, Pets 2, Big Bang S12E24). Eight episode names are Windows `.lnk` shortcuts with about 7 MB stored. Two Strange New Worlds `.iso` files are RAR archives.

### Decisions to Promote
- None.

### Blockers / Risks
- Those 14 files have to be downloaded again. A library rescan will not repair them.

### Mid-day
- Duplicate PBS jobs `c9d7131d` and `64fc6b60` deleted. No guest is in two jobs. CT205 and CT206 have daily PBS jobs and vzdump was started. VM110 OS disk now targets `truenas-backups`.
- Cleared snapshot-delete locks on CT131, CT132, CT136, CT138, and CT180. Healer is cronned every 10 minutes on prox1.
- Prometheus 65 targets up, including Documenso, Leantime, Technitium, Omada, PBS, HAProxy standby, and prox2/prox3. Kuma has 64 active monitors. Critical ntfy repeat is 30 minutes.
- Sunday patch-standby now promotes when health passes. Postgres primary moved to Monday 21:00. Host reboot skips the node that holds the primary. QEMU ring is Friday 19:30 and does not apply Windows Update.
- Closed the 2026-12-01 gaps. windows_exporter 0.25.1 is running on VM105, VM107, and VM108, and Prometheus scrapes all three. Promtail is active on CT145, CT205, and CT206. APP-MAP already had Documenso and Leantime. PBS vzdump 205 finished 08:16:40 and 206 finished 08:10:55, both TASK OK.

## 2026-12-04

### Discoveries / Notes
- LDC production is `10.92.3.34`. Prometheus and HAProxy already use it. `10.92.3.23` is the Postgres RW VIP on CT131. `10.92.3.33` is the HAProxy VIP on CT136.
- ERPNext CT207 is on prox2 at `10.92.3.86`. Public login returned 200. NPM forwards to port 8080. Wix CNAME `erp.cloudigan.net` points at `cloudigan.net`. Technitium A is `10.92.3.3`.
- First PBS snapshot of CT207 finished 2026-12-02 16:08:14, TASK OK. MariaDB dump cron is 1:20 on prox2.

### Decisions to Promote
- D-HOMELAB-029. ERPNext v15 stays on MariaDB inside CT207. Stable ERPNext does not use the shared Postgres VIP.

### Blockers / Risks
- ERPNext playbook, registry, APP-MAP, and patch-cadence edits are local and not committed. The admin password stays in `ansible/secrets/erpnext.env`.
