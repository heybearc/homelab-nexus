---
purpose: Archive of rolled daily notes
---


## 2026-05-20

_Rolled from NOTES-TODAY.md_

---
date: 2026-05-16
purpose: Scratchpad for today's discoveries (promote on /end-day)
---

## Today

### Focus (paused — other task)
- **Cloudigan Vault MSP** — infra deployed; product/pricing captured in `documentation/CLOUDIGAN-VAULT-PRODUCT.md`

### Session summary (2026-05-16, agent chat)
- Deployed CT171/172 (BLUE active `.94`, GREEN standby `.95`); Netbox; privileged LXC + SSH fixes
- HAProxy `vaultwarden_ha`: BLUE primary, GREEN backup — **not** homelab TrueNAS (separate product)
- NPM proxy **107** for `vault.cloudigan.com` → VIP `10.92.3.33`
- User clarified: **new paid MSP instance**, not TrueNAS cutover; white-label + subscriptions
- **Stripe automation:** stay on **Cloudigan API** (extend D-038 routing); n8n only for optional side workflows
- **Wix MCP:** cannot add DNS (403 `DOMAINS.READ_DNS_ZONES`) — user doing manual A → `174.104.207.3`
- **Pricing:** proposed Starter / Business / Business Plus tiers in product doc (not in Stripe yet)

### Discoveries / Notes
- Nextcloud verified OK — no lockouts; NPM forwards headers via standard include
- CT130 had 3 daily vzdump jobs; local filled root to 92% → fixed
- Ansible `wait_for` port+path bug fixed → `uri` module in `configure-vaultwarden-node.yml`

### Decisions to Promote
- ✅ **D-HOMELAB-006** — Cloudigan Vault MSP product model + Cloudigan API billing (not n8n)

### Mid-day checkpoint (2026-05-16)
- Vault MSP **paused**; resume at `documentation/CLOUDIGAN-VAULT-PRODUCT.md`
- Infra done: CT171/172, HAProxy, NPM 107; pending DNS, Stripe, API vault branch, branding
- No `PLAN.md` in homelab-nexus; no URGENT feedback items

### Blockers / Risks
- Public DNS + NPM SSL verification pending
- `VAULTWARDEN_DB_PASSWORD` must stay in `.env` (not committed)
- Vault webhook + Stripe products not created yet

### Links / Commands
- **Resume here:** `documentation/CLOUDIGAN-VAULT-PRODUCT.md`
- Infra: `documentation/VAULTWARDEN-DEPLOYMENT.md`
- State: `TASK-STATE.md` → Vaultwarden HA plan + paused section
- Verify: `curl -sS https://vault.cloudigan.com/alive` (after DNS)
- SSH: `ssh vaultwarden-blue` / `ssh vaultwarden-green`

## 2026-06-12

_Rolled from NOTES-TODAY.md_

---
date: 2026-06-12
purpose: Scratchpad for today's discoveries (promote on /end-day)
---

## Today

### Focus
- Scrypted Reolink CX810 integration + NVR recording
- PM2 / decommission cleanup (ldc-tools, quantshift, factorpoint legacy)

### Discoveries / Notes
- Three Reolink CX810 on `10.92.0.184` / `.189` / `.190`; ports HTTP 80, RTSP 554, ONVIF 8000, RTMP 1935 (9000 Baichuan still open)
- `@apocaliss92/scrypted-reolink-native` works before RTSP/ONVIF enabled; add cameras with **unique `uid` = IP** when same model (otherwise one device overwrites)
- NVR mixin id **31** + object detection **35** on cams 60–62; **3/3** licenses; recordings on TrueNAS NFS `/mnt/recordings` (~227 GB after ~1 day continuous)
- Stale Nest dirs (`scrypted-27`–`30`) removed; ~27 GB freed; slow NFS delete on `.events` metadata
- Garage main recording folder tiny vs remote/adaptive — snapshots OK; verify timeline naming/aim
- ldc-tools (CT133/135) + quantshift (CT137/138) stopped; factorpoint `registry-gateway` + `OHIO_SOS_*` env removed

### Decisions to Promote
- Reolink Native plugin + uid-per-IP for multi-CX810 in Scrypted (see DECISIONS D-HOMELAB-010)

### Blockers / Risks
- `cloudigan.com` AD conditional forward on Technitium still pending (from DNS cutover)
- Reolink admin password has `@` — may break RTSP; alphanumeric recommended
- Continuous NVR ~85 GB/camera/day at 2K — set explicit retention days on 21 TB pool when ready

### Links / Commands
- Scrypted: https://scrypted.cloudigan.net
- Verify recordings: `ssh scrypted 'df -h /mnt/recordings; du -sh /mnt/recordings/scrypted-6*'`

## 2026-07-03

_Rolled from session (NOTES-TODAY was empty at roll)_

### Focus
- Kimai Entra SSO repair + user onboarding (Abisai, Alexa)
- Personal Ops Center / unified life calendar research

### Discoveries / Notes
- Kimai AADSTS75011: `requestedAuthnContext: true` blocks MFA/FIDO → set `false`
- Kimai SAML email mapping must use `$` prefix on claim URI or email validation fails
- Kimai 500: Symfony cache owned by root after `rm -rf var/cache` — rebuild as `www-data`
- Alexa exists (id 5, disabled→activated); Abisai not created until mapping fix
- POC calendar: self-hosted read-only MVP; ICS fallback for Thrive/Bethel/congregation without API

### Blockers / Risks
- DNS AD forward still pending
- Abisai/Alexa SSO re-test needed
- Large homelab-nexus git diff still uncommitted (DNS/HHV/mail)

### Links / Commands
- Kimai: https://time.cloudigan.net
- DNS: `dig @10.92.3.11 _ldap._tcp.cloudigan.com SRV +short`

## 2026-07-28

_Rolled from NOTES-TODAY.md_

---
date: 2026-07-28
purpose: Scratchpad for today's discoveries (promote on /end-day)
---

## Today

### Focus
- End-day closeout after Proxmox 3-node / TrueNAS / Scrypted / 10G fabric planning session

### Discoveries / Notes
- Scrypted NVR is continuous-only (no motion-only mode); Retention Period = 14 days set; prune of older footage started on CT180
- Interim datastore: TrueNAS `media-pool/vms/proxmox` (4T) → PVE `truenas-proxmox` via `10.92.3.200`
- `truenas-backups` fixed on `10.92.3.200` (was inactive on `.5.200`)
- NFS ~104 MB/s via gateway today — need vlan922 host IPs + SX3016F for real 10G path
- SG3428XMP: 4× SFP+ full (TN LACP 25–26, prox1 dual 27–28). Buy **SX3016F** + **2× X520-DA2** (LinksTek 82599ES clone OK). Keep DAC/SFP+
- Hybrid cluster: NFS for HA/migrate guests only; pin Plex/Scrypted to prox1; no Ceph on PERC; rename prox→prox1 before pvecm

### Decisions to Promote
- D-HOMELAB-012: hybrid NFS + local; SX3016F + X520-DA2 (promoted to DECISIONS.md)

### Blockers / Risks
- Waiting on SX3016F + NICs for equal 10G peers (cluster join can still start on 1G)
- TrueNAS remains SPOF for NFS-backed guests until rebuild/evacuate

### Links / Commands
- Plan: `.cursor/plans/3-node_cluster_architecture_*.plan.md`
- `pvesm status` → `truenas-proxmox`, `truenas-backups`

## 2026-08-13

_Rolled from NOTES-TODAY.md_

---
date: 2026-07-28
purpose: Scratchpad for today's discoveries (promote on /end-day)
---

## Today

### Focus
- ✅ App audit + reusable `deploy-bluegreen-app.yml` → Quote Builder provisioned

### Discoveries / Notes
- Handoff gate: provision 10.92.3.0/24 → MCP APPS → drop `.no-auto-deploy`
- Keep/retire (no destroy): LDC, QuantShift, chapter-hub-dev; keep TheoShift/FactorPoint/Chapter Hub/API
- Cursor MCP runs `Cloudy-Work/shared/mcp-servers/homelab-blue-green-mcp/server.js` — sync both copies
- Quote Builder: CT200/201, LIVE=blue, STANDBY=green; `deploy_to_standby` smoke OK
- Operator still: NPM `quotes.cloudigan.net` → `10.92.3.33:80`

### Decisions to Promote
- Reusable BG Ansible + Technitium DNS as standard for new Node/Next.js apps

### Blockers / Risks
- Technitium still default admin (use API token)
- Containers lack GitHub deploy key for HTTPS/SSH pull — stage with `.git` or add deploy key

### Links / Commands
- `cd ansible && ansible-playbook playbooks/deploy-bluegreen-app.yml -e @group_vars/cloudigan_quote_builder_deploy.yml`
- Doc: `documentation/BLUEGREEN-APP-ANSIBLE.md`

## 2026-09-13

_Rolled from NOTES-TODAY.md_

---
date: 2026-09-13
purpose: Scratchpad for today's discoveries (promote on /end-day)
---

## Today

### Focus
- Close out Omada CT142 recovery + client-ops notes from 2026-09-08 through 2026-09-10

### Discoveries / Notes
- Omada CT142 wedged 2026-09-08: Java in disk wait, RAM 1.9/2 GB, UI ports 8043/8088 down, `omada.cloudigan.net` 502. Wi-Fi APs kept serving (this Mac 802.11ax ch40, -45 dBm, 0% loss).
- Recovered CT142: reboot + RAM 2 GB → 8 GB. `tpeap` active; 8043/8088/8843 listening; UI 200 via direct and NPM. Mongo failed once on first start (OOM) then recovered. Disk 30% used.
- geo-sapnfs-p001 (2026-09-09): hung Ninja remote PTY (~3h on `systemctl status | less`); killed PTY, restarted ninjarmm-agent-9.0.4181-1. Removed leftover Kaseya after failed uninstall/reinstall. Installed `lsof` to stop Ninja MONWRK errors.
- SSH recovery (2026-09-10) from ak1-ansible: root key on GEO-PGSQL-P001, GEO-UB-P001, AK1-UB-P002, GEO-SAP-DB-T001. Still no SSH: ak1-ifw03-p001 (no route), GEO-ETL-D001 (no route), ak1-rtr03-p001 / DGG-UB-P002 / GEO-KALI-P001 (vault pw fail; need console or owner passwords).
- GEO-SAP-DB-T001 root FS was 100% full: deleted 519 old SBX archived redo logs (mtime +7d), unused kernel; 22% / 79G free. Archive dest still `/oracle/SBX/oraarch` on root (saparch LV 147G unused).
- joel-win11 VM105 @ 10.92.4.3: DNS/Netbox/vzdump done 2026-09-02; OS install still needs Proxmox console + VirtIO SCSI, then static IP.

### Decisions to Promote
- D-HOMELAB-015: Omada CT142 stays at 8 GB RAM (2 GB wedges controller; 4 GB still ~full after start)

### Blockers / Risks
- Five client VMs still unreachable over SSH
- joel-win11 OS install unfinished
- Omada DHCP cutover to Technitium still pending (D-HOMELAB-013)

### Links / Commands
- Omada UI: https://omada.cloudigan.net (CT142 10.92.0.34:8043)
- `ssh prox 'pct status 142; pct config 142 | grep memory'`
---

## 2026-09-22

_Rolled from NOTES-TODAY.md_

---
date: 2026-09-22
purpose: Scratchpad for today's discoveries (promote on /end-day)
---

## Today

### Focus
- 

### Discoveries / Notes
- prox1 was up; Tailscale accept-routes blackholed LAN. Nodes advertise 10.92.0.0/16 but `--accept-routes=false` plus ip rule pref 5190.
- prox2 (R720xd `78F8XV1`) drained to prox1, X520 installed, cluster 3/3. Guests still on prox1.
- SX3016F adopted `10.92.0.4`, jumbo 9216. Uplink 3428:25. prox2 ports 7/8 trunked. Do not adopt Omada gateway.
- prox2 `10.92.2.6/24` on `enp4s0f0.922` pings and NFS-mounts TrueNAS `10.92.2.200`. storage.cfg still `.3.200`.
- Next: LACP TrueNAS onto SX3016F (spare DAC first, then move 3428 port 26). Then `.2.5`/`.2.7` and remount.

### Decisions to Promote
- 

### Blockers / Risks
- 

### Links / Commands
- 

## 2026-09-25

_Rolled from NOTES-TODAY.md_

---
date: 2026-09-25
purpose: Scratchpad for today's discoveries (promote on /end-day)
---

## Today

### Focus
- Finish the SX3016F cutover and balance guests across prox1, prox2, and prox3

### Discoveries / Notes
- TrueNAS LAG `truenas` is on SX3016F ports 3 and 4 (native 920, tagged 922–925). Management `10.92.0.3` stayed on the 1G NIC.
- prox3 X520: `enp4s0f0` storage `10.92.2.7`, `enp4s0f1` guest trunk `10.92.3.207` plus 924/925.
- Guests balanced. Pairs stay split. CT131 left on prox1 so the replica would not promote. GPU CTs stayed on prox1.
- Bind-mount CTs migrate only after `mp0` is removed and restored. `/mnt/pve/theoshift-uploads` and `tip-uploads` exist on prox3.
- Jellyfin 10.11.11 needs Intro Skipper `10.11/v1.10.11.24`, not the 12.0 build. Plugin loaded. Analysis is still a dashboard task.

### Decisions to Promote
- D-HOMELAB-017 — host 10G ports stay unbonded; TrueNAS stays LACP

### Blockers / Risks
- prox1 has no `10.92.2.5`. Cluster NFS is still `10.92.3.200`.
- prox2 guest VLANs are still on 1G `eno1`.
- Stopping CT131 can promote CT151.

### Links / Commands
- Jellyfin plugins: `https://jellyfin.cloudigan.net/web/#/dashboard/plugins`
- Scheduled tasks: `https://jellyfin.cloudigan.net/web/#/dashboard/scheduledtasks`

## 2026-10-04

_Rolled from NOTES-TODAY.md_

---
date: 2026-09-30
purpose: Scratchpad for today's discoveries (promote on /end-day)
---

## Today

### Focus
- Move cluster NFS from `10.92.3.200` onto vlan 922

### Discoveries / Notes
- prox1 `vmbr0922` now has `10.92.2.5/24`. Jumbo ping to `10.92.2.200` works.
- NFSv4 reuses an existing session, so each node had to drop every NFS mount before the new server IP took effect. Guests were moved off, then back.
- `storage.cfg` `server` is fixed in the API; edited the file directly to `10.92.2.200`.
- A vzdump of CT132 had been rsyncing since 09:27 and was not growing. Killed it and removed the partial dump so theoshift-green could move.
- prox2 guest bridges `vmbr0923/924/925` moved from `eno1` to `enp4s0f1` (SX3016F `1/0/7`, port description `prox2-f0`, PVID 920). VLAN 923–925 answered ARP on that port before the move. CT139 `10.92.3.32` and gateways `10.92.3.1`, `10.92.4.1`, `10.92.5.1` answered after. Management stayed on `eno1`. 

### Decisions to Promote
- 

### Blockers / Risks
- 

### Links / Commands
- 

## 2026-10-04

_Rolled from NOTES-TODAY.md_

---
date: 2026-10-04
purpose: Scratchpad for today's discoveries (promote on /end-day)
---

## Today

### Focus
- Correct the client DNS plan so AdGuard still filters every client

### Discoveries / Notes
- Pointing Omada DHCP at Technitium skips AdGuard, so the network loses ad and DNS filtering.
- DHCP clients already use AdGuard. SX3016F is already managed by our controller.
- Access points move by Site Migration onto CT142. Controller Migration would collide with the existing site.
- SG3428XMP has never appeared. Old notes point it at `10.92.3.34`; the controller is `10.92.0.34`.
- CT142 OS packages are current. Omada runs as Docker `mbentley/omada-controller:6.3.0.45`. Data stays in `/opt/omada/data`. The host `tpeap` service is disabled.

### Decisions to Promote
- D-HOMELAB-018 recorded: DHCP DNS is AdGuard `10.92.3.11` and `10.92.3.204`. Technitium is AdGuard upstream and zone authority only.

### Blockers / Risks
- 

### Links / Commands
- 

## 2026-10-05

### Discoveries / Notes
- This Mac's Wi-Fi is healthy: 802.11ax channel 48, about −47 dBm, 0% loss, 1200 Mbps. The access-point controller at `10.92.0.10` still answers ping, but its UI ports are closed.
- NPM cert #30 is not attached to a live proxy host. The other names from that bundle already have their own certs.
- `adguard-2.cloudigan.net` is `10.92.3.204`. Renamed the TrueNAS Docker container from `adguard-standby` to `adguard-2` without a restart. Data stays in `/mnt/media-pool/vms/dns-stack/adguard-standby`.
- 48 of 50 running containers have pending packages. Nothing was installed. Jellyfin is 10.11.11 with 12.1 waiting. Postgres, live HAProxy, NPM, AdGuard, and Technitium need a maintenance window.

### Decisions to Promote
- Standby AdGuard container name is `adguard-2`. IP stays `10.92.3.204`.

## 2026-10-13

_Rolled from NOTES-TODAY.md_

---
date: 2026-10-12
purpose: Scratchpad for today's discoveries (promote on /end-day)
---

## Today

### Focus
- Arm the patch cadence, including the Postgres role switch.

### Discoveries / Notes
- Last weekend did not patch prox2, prox3, or CT131 because those windows were never installed. Cron only had Monday check and Sunday standby patch.
- Saturday now promotes the streaming replica, moves VIP 10.92.3.23, and rebuilds the old primary as the replica. An in-place reboot of the primary is refused.
- prox1 enterprise apt repo returns 401. The host still has about 60 pending packages. NVIDIA packages on prox1 are held.
- TrueNAS cron jobs 25–28 were deleting Technitium auth.config each morning. They are disabled.
- OpenResty on NPM stays held. Its Debian repo key is still SHA-1.

### Decisions to Promote
- D-067 is in Cloudy-Work. Local record is D-HOMELAB-019.

### Blockers / Risks
- Wednesday 21:00 will drain and reboot prox2. Thursday does prox3, VIP to CT139 first. Saturday 02:00 runs the Postgres switch. Touch /etc/patch-cadence/HOLD on prox1 to stop apply mode.

### Links / Commands
- documentation/PATCH-RINGS.md
- scripts/ops/patch-cadence.sh

## 2026-12-06

_Rolled from NOTES-TODAY.md_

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

## 2026-12-08

_Rolled from NOTES-TODAY.md_

---
date: 2026-12-06
purpose: Scratchpad for today's discoveries (promote on /checkpoint)
---

## Today

### Focus
- Keep Jellyfin from staying down after a prox1 reboot.

### Discoveries / Notes
- CT122 was stopped. HA start failed because `/dev/nvidia-uvm` and `/dev/nvidia-uvm-tools` were missing. `nvidia-modprobe -u` created them.
- `nvidia-uvm-nodes.service` is enabled on prox1. `pve-ha-lrm` and `pve-guests` wait for it. CT122 is running and the public site returned 200.
- Leantime CT206 login brand was reinstalled. The logo fills the blue panel and is centered on the form. The favicon is the Cloudigan gear.
- Cursor's PHP notice is local. This Mac has no `php` binary. The brand PHP runs in the container.

### Decisions to Promote
- D-HOMELAB-030. Recorded.

### Blockers / Risks
- The NVIDIA unit and the Leantime brand files are local and not committed. The unit is already installed on prox1.

### Links / Commands
- `ansible/playbooks/configure-prox1-nvidia-uvm.yml`
- `ansible/playbooks/tasks/configure-leantime-brand.yml` 

## 2026-12-16

_Rolled from NOTES-TODAY.md_

---
date: 2026-12-08
purpose: Scratchpad for today's discoveries (promote on /checkpoint)
---

## Today

### Focus
- RLH University is off the homelab. Public DNS is the remaining step.

### Discoveries / Notes
- CT203 was on prox3 and CT204 was on prox1. The offboard script destroyed only CT203, then failed the database drop on CT131's local socket.
- `rlh_university` and its role were dropped on the VIP `10.92.3.23`.
- HAProxy on CT136 and CT139, NPM, Technitium, NetBox, Kuma, and the NFS file copies are gone.
- A scan of `/etc` on the other running guests found no remaining RLH config.

### Decisions to Promote
- None. This was an offboard, not a new policy.

### Blockers / Risks
- `university.cloudigan.net` is still a public CNAME to `cloudigan.net`. Wait for yes before deleting it. Do not change the apex or `www`.
- The Wix API key cannot read the zone (`DOMAINS.READ_DNS_ZONES` denied). The record was read with public DNS.
- The blue-green MCP process still has `rlh-university` until Cloudy-Work `server.js` is committed and the process restarts.

### Links / Commands
- `scripts/ops/offboard-app.sh`
- `documentation/CLOUDIGAN-LAB-MANAGEMENT.md`

## 2026-12-18

_Rolled from NOTES-TODAY.md_

---
date: 2026-12-17
purpose: Scratchpad for today's discoveries (promote on /checkpoint)
---

## Today

### Focus
- `help@cloudigan.com` is the Zammad helpdesk mailbox. `support@cloudigan.com` stays the 8x8 admin mailbox.

### Discoveries / Notes
- Alert mail failed because Postfix on CT150 had an empty `relayhost` and delivered to the public address of cloudigan.com. `relayhost` is now `[127.0.0.1]:2525`, which posts to mail.cloudigan.net. Live on the container only. D-HOMELAB-022 already required this path.
- Zammad Microsoft login failed because the container saw HTTPS as HTTP and did not trust the Docker proxy. `NGINX_SERVER_SCHEME=https` and `RAILS_TRUSTED_PROXIES` now includes `172.18.0.0/16`. A login POST redirects to Microsoft. Live in `/opt/zammad/.env` on CT186.
- CT187 and CT134 were down after pre-start hook 255. Manual start worked. Traffic was not switched.
- Spectrum's first hop was the slow internet. The homelab gateway was not the cause.

### Decisions to Promote
- None. Outbound mail already follows D-HOMELAB-022. Zammad now fetches and sends as `help@cloudigan.com`.

### Blockers / Risks
- 8x8 admin mail stays on `support@cloudigan.com`. Zammad no longer fetches that mailbox.
- `university.cloudigan.net` is still a public CNAME. Wait for yes before deleting it.
- CT150 `relayhost` and the Zammad `.env` change are not in git.

### Links / Commands
- `scripts/monitoring/alertmanager-email-relay.js`
- CT186 `/opt/zammad/.env`
- qa-01 `/opt/tests/shared/detect-standby.sh` now resolves `chapter-hub` to blue-hub and green-hub. The repo copy is `.cloudy-work/_cloudy-ops/scripts/qa-01-shared/detect-standby.sh`.
- Shipped 2026-12-17: Cloudigan Mail v1.0.3 LIVE blue, Cloudigan API v1.3.5 LIVE blue, Chapter Hub v0.29.5 LIVE green. Both colors match. n8n workflows do not name the helpdesk address.
- D-HOMELAB-031 records the mailbox split.

## 2026-12-19

_Rolled from NOTES-TODAY.md_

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

## 2026-12-20

_Rolled from NOTES-TODAY.md_

---
date: 2026-12-19
purpose: Scratchpad for today's discoveries (promote on /checkpoint)
---

## Today

### Focus
- Confirm last night's midnight backups, then replace the faulted prox1 disk.

### Discoveries / Notes
- Chatwoot CT208 is HA resource `ct:208` with comment `singleton HA`. PBS lockwait is 720. First Postgres dump is `chatwoot-20261218-172340.sql.gz`.
- Chatwoot Community Edition login is email or Google. Microsoft SAML needs Enterprise. Admin sign-in as `cory@cloudigan.com` succeeded.
- Chatwoot sets `SAFE_FETCH_ALLOW_PRIVATE_NETWORK=true` so webhooks can reach `quotes.cloudigan.net` at NPM `10.92.3.3`.
- Quote Builder webhook work stays on the `cloudigan-quote-builder` handoff. Public site chat stays on the Zammad widget.
- Chatwoot at https://chat.cloudigan.net now uses Cloudigan branding: logo, Login to Cloudigan, navy `#103e63`, blue-deep `#1d6baa`, favicon, and widget title Cloudigan IT.
- Brand files live in `ansible/chatwoot-brand/`. The Chatwoot playbook copies them onto CT208 and reapplies installation config. Shipped `1f116fa`.
- Chatwoot Community Edition still shows the Powered by Chatwoot widget line. Removing it needs a paid plan.

### Decisions to Promote
- 

### Blockers / Risks
- Confirm CT172, CT194, and CT197 after last night's midnight backup run.
- Replace faulted disk `ZAD8KXQN` before another disk in that pool fails.
- Do not reboot CT151 outside the Monday Postgres procedure.

### Links / Commands
- PBS snapshots from 2026-12-18: CT194 `2026-12-18T18:14:01Z`, CT172 `2026-12-18T18:19:11Z`, CT197 `2026-12-18T18:25:00Z`, CT208 `2026-12-18T21:48:51Z`

## 2026-12-21

_Rolled from NOTES-TODAY.md_

---
date: 2026-12-20
purpose: Scratchpad for today's discoveries (promote on /checkpoint)
---

## Today

### Focus
- Finish the 2026-12-20 backup run, then replace faulted prox1 disk `ZAD8KXQN`.

### Discoveries / Notes
- Host root mail and Alertmanager now deliver to `notifications@cloudigan.com`. Relays send to the SMTP envelope recipient.
- Jellyfin CT122 is running after `nvidia-modprobe -u`. Public health returned 200. Watchdog uses the prox2 API at `10.92.0.6`.
- Saturday patch rebooted prox1 at 02:10 while vzdump was still running. Host patch now waits for `/usr/bin/vzdump`.
- Dec 19 catch-up PBS snapshots finished for CT139, CT150, CT153, CT172, CT182, CT186, CT187, CT194, CT197, and CT201.
- As of 05:18 on 2026-12-20, 23 daily guests have a PBS snapshot from today and 19 do not. prox2 weekly job was still on CT115.
- CT150 TLS to prox1 `:8006` failed because guest MTU was 9000. `net0` is now 1500 (D-HOMELAB-036).
- Watchdog POST start failed HTTP 500 when it sent JSON Content-Type with an empty body. That header is gone.
- Leantime HighCPU was ops-sync calling `Tickets.getAll` with no cache. CT202 now caches and backs off.
- `cloudy-renvis01` was pingable; windows_exporter and qemu-ga were stopped and are running again.
- `PostgresTooManyConnections` counted replica idle sessions. The rule now sums the primary only.
- Leftover `snapshot-delete` locks remained after TrueNAS `@vzdump` was already gone. Force-delete cleared them. CT193 is running.
- Per-guest vzdump mail went to `cory@`. Default matcher now skips vzdump. Morning HTML summary goes to `notifications@` (D-HOMELAB-037).
- PVE 9 vzdump workers are titled `task UPID:...:vzdump`, so `pgrep vzdump` misses a live backup. Lock heal now checks `proxmox-backup-client --backup-id`.

### Decisions to Promote
- D-HOMELAB-033, D-HOMELAB-034, and D-HOMELAB-035 are recorded.
- D-HOMELAB-036 and D-HOMELAB-037 are recorded.

### Blockers / Risks
- TrueNAS clone delete returned EBUSY for CT205 and CT100. snapshot-lock-heal is retrying `@vzdump` deletes that return not found.
- prox1 catch-up vzdump was still running at checkpoint. CT139 backup failed at 05:41 and needs a retry after that job. CT150 had `lock: backup` while its snapshot ran.
- Replace faulted disk `ZAD8KXQN` before another disk in that pool fails.
- Do not reboot CT151 outside the Monday Postgres procedure.

### Links / Commands
- Catch-up log: prox1 `/var/log/vzdump-catchup-20261219.log` 

## 2026-12-23

_Rolled from NOTES-TODAY.md_

---
date: 2026-12-21
purpose: Scratchpad for today's discoveries (promote on /checkpoint)
---

## Today

### Focus
- Start the dc-01 in-place upgrade from the mounted Server 2025 ISO. Then recheck PBS snapshots and replace prox1 disk `ZAD8KXQN`.

### Discoveries / Notes
- Zammad CT186 login, favicon, and agent sidebar now use the Cloudigan kit. Brand files are mounted into nginx so a recreate keeps them.
- Self-heal for disk, backup metrics, backup retry, PBS verify, and post-patch health is on prox1 (`8ad3f6e`).
- CT201 backup succeeded on 2026-12-20 after the leftover TrueNAS `@vzdump` clone was deleted. Proxmox had no matching snapshot, so lock heal did not run.
- A GitHub repo rebuilds application code only. PBS guest snapshots and Postgres dumps stay (D-HOMELAB-038).
- Zammad brand and gear favicon shipped in `b414929` and `33cffd9`.
- cloudy-renvis01 Tailscale stayed stopped after the 2026-12-19 boot because SCM timed out Tailscale, windows_exporter, QEMU-GA, VMTools, and WinDefend. Unattended mode was not the cause. Windows on that guest is in Notification mode.
- `Cloudigan-Renvis-ServiceHeal` starts the required Renvis services after boot. Shipped `4727fd1`.
- Windows Server 2025 ISO is on `truenas-proxmox` and mounted on dc-01 VM108 as `D:`. Setup has not been started.

### Decisions to Promote
- D-HOMELAB-038 is recorded.

### Blockers / Risks
- dc-01 Server 2025 Setup has not been started. ISO is mounted on VM108.
- CT139 backup retry from 2026-12-20 was not rechecked.
- Replace faulted disk `ZAD8KXQN` before another disk in that pool fails.
- Do not reboot CT151 outside the Monday Postgres procedure.

### Links / Commands
- Zammad: https://support.cloudigan.net
- Brand apply: `ansible/zammad-brand/apply.sh` on CT186
- dc-01 ISO: `truenas-proxmox:iso/en-us_windows_server_2025_updated_dec_2026_x64_dvd_fb0e1986.iso`
- Renvis healer: `scripts/windows/install-renvis-service-heal.sh`

## 2026-12-24

_Rolled from NOTES-TODAY.md_

---
date: 2026-12-23
purpose: Scratchpad for today's discoveries (promote on /checkpoint)
---

## Today

### Focus
- Rebuild CT151 as the Postgres replica. CT131 holds VIP `10.92.3.23`.

### Discoveries / Notes
- RLH leftover offboard finished 2026-12-23. Dry-run inventory is empty. Local clone is `~/Projects/archive/rlh-university`.
- `/offboard` now inventories every leftover, then `--apply` deletes it. PBS stays only with `--keep-backup`.
- Archived local clones `cloudigan`, `rlh-university`, and `tip-generator` are in `~/Projects/archive`.
- CT151 cluster 17/main is down on prox3. CT131 on prox2 is writable. VIP `10.92.3.23` was not rechecked.
- 2026-12-23 check: CT131 holds VIP `10.92.3.23` and is writable. CT151 data directory is empty. Monday `postgres-primary` promoted CT131, then basebackup onto CT151 aborted. CT131 logged `replicator` `too many clients already` at 2026-12-22 05:16:14 UTC.
- Offboard follow-up in `scripts/ops/offboard-app.py` is still local. `.cloudy-work` leftover RLH map lines are local.

### Decisions to Promote
- D-HOMELAB-039 recorded in `DECISIONS.md`.

### Blockers / Risks
- Postgres has no streaming replica until CT151 is rebuilt from CT131. WAL receive still targets down node `10.92.3.31`.

### Links / Commands
- `python3 scripts/ops/offboard-app.py rlh-university`

## 2026-12-25

_Rolled from NOTES-TODAY.md_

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

## 2026-12-27

_Rolled from NOTES-TODAY.md_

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
- New Ansible deploys use Ubuntu 26.04 or Debian 13 templates (D-HOMELAB-040). Templates `ubuntu-26.04-standard_26.04-1` and `debian-13-standard_13.6-1` are on prox1/2/3.
- Technitium CT145 is on prox2. DNS notify must run `pct exec` on that node.
- Blue-green public names resolve to NPM `10.92.3.3`, not the HAProxy VIP.
- AdGuard caches stale A records after a Technitium change until the cache is cleared or the service restarts.
- DevAscent color HTTPS is live. qa-01 `/opt/tests/devascent` passed the full suite on green STANDBY. PBS jobs for CT211 and CT212 now use `lockwait` 720.
- dc-01 Server 2025 work is backlog. dc-01 is still Windows Server 2022.
- Checkpoint recorded DevAscent fleet enrollment. Slice 1 stays on the `devascent` handoff.
- Technitium CT145 hopped to Ubuntu 26.04. Image is `technitium/dns-server:15.6.2`.
- AdGuard CT140 hopped to Debian 13. AdGuard Home is 1.0.3.
- prox1 NVIDIA is 620.70.10. Plex CT128 is Ubuntu 26.04 and Plex 1.43.6. Jellyfin CT122 has matching 620 userspace and Jellyfin 12.4.
- DevAscent CT211/CT212 hopped to Ubuntu 26.04 and Node 26.15.1. LIVE remains blue. Both colors return HTTP 200.
- QuantShift v1 CT100/101/137/138 are stopped, `onboot=0`. Archived, not offboarded.
- Next fleet OS hop is Postgres last. Do not restart CT131 outside the Monday procedure.
- Jellyfin CT122 still has a `dbus` reboot flag. Service is active.
- Current-stable policy and Ansible pins are local and uncommitted.

### Decisions to Promote
- 

### Blockers / Risks
- Do not restart CT131 outside the Monday procedure.
- Cursor blue-green MCP reload started a new process at 04:56, but this session still gets `Unknown app: devascent`. An older MCP process from 00:26 is still running.

### Links / Commands
- dc-01 ISO is mounted on VM108 `D:`. Guest is still Windows Server 2022. Do not start Setup.
- DevAscent public and color URLs: https://devascent.cloudigan.net, https://blue-devascent.cloudigan.net, https://green-devascent.cloudigan.net 

## 2026-12-28

_Rolled from NOTES-TODAY.md_

---
date: 2026-12-27
purpose: Scratchpad for today's discoveries (promote on /checkpoint)
---

## Today

### Focus
- Outstanding updates inventoried. Apply only when asked.

### Discoveries / Notes
- 2026-12-26 live inventory: Quote Builder LIVE CT200 is still Ubuntu 22.04 and Node 22.24.0. Most other running Linux guests are Debian 13 or Ubuntu 26.04.
- Shared Postgres stays 17.12. No DB major upgrade is required. n8n 2.49.7 can stay on PostgreSQL 17.
- Security backlog includes Node 26.15.1, Vaultwarden 1.38.0, Zammad 7.3.1, Uptime Kuma 2.5.13, Grafana 13.4.1, Prometheus 3.17.0, TrueNAS 25.10.10 downloaded, and the December Windows CU.
- prox1 `patch-cadence.sh` fails syntax check at the DevAscent promote line. Monday check cannot run until repaired.
- prox1 `hdd-pool` is ONLINE as of 2026-12-26. `ZAD8KXQN` resilvered 2026-12-19.

### Decisions to Promote
- 

### Blockers / Risks
- Do not apply the outstanding-update list until asked.
- Do not restart Postgres primary CT151 outside the Monday procedure.
- justin-win11 pending Windows update search timed out on 2026-12-26. 

### Links / Commands
- 

## 2026-12-29

_Rolled from NOTES-TODAY.md_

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
