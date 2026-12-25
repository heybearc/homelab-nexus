# Architecture Decision Records

## D-CLOUDIGAN-001: Stripe-Datto Webhook Integration Architecture
**Date:** 2026-03-17
**Context:** Need automated Datto RMM site creation and agent download link delivery after Stripe checkout completion
**Decision:** Implemented webhook-based integration with dual delivery: Wix CMS for dynamic thank-you page + optional SendGrid email backup
**Consequences:** 
- Customers get immediate access to download links via dynamic page
- All customer download data stored in Wix CMS for future reference
- Datto OAuth token auto-refreshes every 100 hours via Playwright automation
- Infrastructure: CT181 container with HAProxy blue-green routing and NPM SSL termination

## D-CLOUDIGAN-002: Multi-Platform Download Link Generation
**Date:** 2026-03-17
**Context:** Customers need RMM agents for Windows, macOS, and Linux
**Decision:** Generate all three platform download links on every checkout, store in Wix CMS
**Consequences:** 
- Single webhook creates all platform links: `https://{platform}.rmm.datto.com/download-agent/{os}/{siteUid}`
- Customers can download for any platform without additional requests
- Thank-you page can display all options dynamically

## D-CLOUDIGAN-003: Wix CMS as Customer Download Registry
**Date:** 2026-03-17
**Context:** Need persistent storage for customer download links accessible from Wix site
**Decision:** Use Wix CMS collection "CustomerDownloads" with public read permissions
**Consequences:**
- Download links accessible via session ID from Stripe redirect
- Data persists for customer reference and support purposes
- Enables dynamic thank-you page without additional backend
- Field mapping: `dattoSiteUid`, `macOsDownloadLink` (capital O) required for Wix schema

## D-CLOUDIGAN-004: Datto OAuth Token Auto-Refresh Strategy
**Date:** 2026-03-17
**Context:** Datto OAuth tokens expire after 100 hours, manual refresh not scalable
**Decision:** Implemented automatic token refresh with 1-hour safety buffer using Playwright
**Consequences:**
- Token cached in `/opt/cloudigan-api/.datto-token.json`
- Every API call checks expiration, auto-refreshes if <1 hour remaining
- No manual intervention required for production operation
- Webhook remains operational 24/7 without downtime

## D-CLOUDIGAN-005: Authentik Identity Provider Branding & User Onboarding
**Date:** 2026-04-22
**Context:** Authentik needed Cloudigan branding and a scalable user onboarding system for staff/client access to internal apps
**Decision:** Custom brand at `auth.cloudigan.net` domain with Cloudigan logo/favicon; invitation-based enrollment with group auto-assignment from invite `fixed_data`
**Consequences:**
- Cloudigan branding applied to all auth flows (logo, favicon, "Welcome to Cloudigan!" titles)
- Three groups: `cloudigan-admins`, `cloudigan-staff`, `cloudigan-clients`
- Invites specify target group in `fixed_data: {"group": "cloudigan-staff"}` — expression policy assigns on enrollment
- TIP Generator access controlled via group bindings (admins + staff only)
- API token stored as `AUTHENTIK_API_TOKEN` in `.env` for programmatic invite creation
- Outpost "unhealthy" warning is cosmetic (WebSocket loopback) — non-blocking

## D-HOMELAB-001: TIP Generator Phased Rollout Strategy
**Date:** 2026-04-17
**Context:** Need AI-powered system to generate Technical Implementation Plans from customer discovery data and service orders
**Decision:** Build web application with phased rollout: v1 single-user → v2 team collaboration
**Consequences:**
- **v1 Focus:** Personal use with remote access, single reusable Word template, draft management
- **Template Intelligence:** Auto-detect structure, styles, colors from Word template on startup
- **AI Strategy:** Claude API with template-aware prompts for section-by-section generation
- **Tech Stack:** React + FastAPI + PostgreSQL (familiar, proven, scalable)
- **Authentication:** Authentik OAuth or M365 OAuth for remote access
- **v2 Expansion:** Team collaboration, blue-green deployment, multiple templates
- **Timeline:** 4 weeks for v1 (planning → deployment)
- **Plan Location:** `~/.windsurf/plans/tip-generator-webapp-424e2d.md`

## D-HOMELAB-003: Nextcloud Object Store Migration MinIO → AIStor (Free)
**Date:** 2026-05-07
**Context:** TrueNAS deprecated the community MinIO app in April 2026 because upstream MinIO transitioned to source-only/maintenance mode. Our Nextcloud instance (`10.92.5.200:9002`) uses MinIO as its **primary** S3 object store for ~1.1 TB / 137,336 objects in bucket `nc-data` (Nextcloud `oc_filecache` rows reference these by object key). A regression here breaks file access for all users.
**Decision:** Migrate to **MinIO AIStor (Free tier)** in-place against the existing on-disk data, keeping the same host path, ports, and root credentials so Nextcloud's stored S3 config required zero changes.
**Alternatives considered:**
- **SeaweedFS** — mature, Apache 2.0; rejected due to documented Nextcloud PROPFIND/dir-create instability with 100k+ objects.
- **Garage** — lovely but AGPLv3 and would have required full S3-to-S3 data migration (different on-disk format) for 1.1 TB.
- **VersityGW** — POSIX-on-S3 gateway changes storage semantics; not safe for an existing populated dataset.
- **RustFS** — too new for production data of this size.
**Consequences:**
- AIStor reuses the MinIO on-disk format → zero data movement; just remounted `/mnt/media-pool/minio` from `/export` → `/data` and chowned 473:473 → 568:568 for the AIStor `apps` user.
- Same `MINIO_ROOT_USER=admin` / same password / same `nc-data` bucket / same ports (9000 API, 9001 console) on `10.92.5.200` → Nextcloud `OBJECTSTORE_S3_*` env vars unchanged.
- Free-tier license is no-cost but **required** — without one, AIStor RELEASE.2026-05-04 boots in offline mode and blocks all S3 ops. License JWT is stored in the TrueNAS app config (`aistor.license_key`).
- Free tier limits: single-node only (fine for homelab), no multi-site replication, no object tiering, no `mc support`. Acceptable for our usage.
- Old `minio` app deleted from TrueNAS Apps; data preserved on disk + ZFS snapshot `media-pool/minio@pre-aistor-20260507` as rollback.
- Performed via `midclt` (TrueNAS middleware API) entirely from this agent — no UI clicks.
- **Migration runbook:** `documentation/AISTOR-MIGRATION-2026-05-07.md`.

## D-HOMELAB-004: Vaultwarden MSP HA — Primary + Backup, Not Active/Active
**Date:** 2026-05-12
**Context:** Plan to offer Vaultwarden as an MSP-style service on **`vault.cloudigan.com`** (`.com` branding) behind NPM and HAProxy, with redundancy expectations.
**Decision:** Use **one active Vaultwarden** at a time. HAProxy (or equivalent) routes to a **primary** backend with a **`backup`** peer and HTTP health checks on **`/alive`**. Standby holds replicated **PostgreSQL** (or promoted replica on failover) and replicated **`DATA_FOLDER`** / ZFS sync—**not** two independent writers serving the same logical instance concurrently.
**Alternatives considered:**
- **Round-robin / active-active to two Vaultwarden processes** — rejected: unsupported multi-writer semantics for Vaultwarden’s on-disk state + DB; high risk of corruption or subtle client bugs.
- **Single node + DR only** — acceptable **v1**; document RPO/RTO honestly if HA deferred.
**Consequences:**
- Marketing language should say **failover / DR**, not live/live clustering, unless architecture changes to a vendor-supported clustered Bitwarden deployment.
- **`DOMAIN`** must match the public URL users enter in Bitwarden (e.g. `https://vault.cloudigan.com`).
- White label remains **server-side** (SMTP, templates, web vault assets); clients stay Bitwarden-branded apps.

## D-HOMELAB-005: Homelab admin SSH — `homelab_root` everywhere except TP-Link switch
**Date:** 2026-05-16  
**Context:** Audit required consistent key-based SSH for automation (Ansible, MCP, scripts) across Proxmox LXCs and Windows VMs.  
**Decision:** Use `~/.ssh/homelab_root` for all LXCs (`root`) and Windows Administrator hosts. Bulk deploy via `pct exec` from `prox`. Windows domain admins use `C:\ProgramData\ssh\administrators_authorized_keys` with **one key per line**.  
**Exceptions:** TP-Link SG3428XMP (`switch`, 10.92.0.2) remains password-only until key imported in switch UI (legacy ciphers). TrueNAS uses `truenas_admin` on port 222 with same key.  
**Control plane:** Promoted as **D-041** in Cloudy-Work `DECISIONS.md`. Runbook: `_cloudy-ops/ssh/deploy-homelab-root-keys.md`.

## D-HOMELAB-006: Cloudigan Vault MSP — new product; Stripe via Cloudigan API
**Date:** 2026-05-16  
**Context:** `vault.cloudigan.com` is a paid MSP offering for customers (white-label Vaultwarden), separate from homelab TrueNAS Vaultwarden. Question whether to move Stripe automation to n8n.  
**Decision:** **New customer instance** on CT171/172 (not a cutover from TrueNAS). **Stripe checkout → Cloudigan API** webhook (extend D-038 `product_type` routing with `vault`); n8n only for optional non-critical side workflows. Proposed SMB pricing tiers documented in `documentation/CLOUDIGAN-VAULT-PRODUCT.md` (not yet in Stripe).  
**Consequences:** HAProxy MSP pool uses BLUE primary / GREEN backup only (TrueNAS excluded). Billing enforcement via invites/org seats + API automation, not Vaultwarden-native subscriptions.

## D-HOMELAB-007: NPM multi-domain certs — split when domains decommission
**Date:** 2026-05-28  
**Context:** Bitwarden clients failed with "failed to fetch" on `vaultwarden.cloudigan.net`. TrueNAS Vaultwarden was healthy; NPM proxy host 47 used expired Let's Encrypt cert #30 (expired 2026-05-24). Renewal failed because cert #30 bundled decommissioned `tautulli.cloudigan.net` (NXDOMAIN). Homelab personal vaults were never migrated to CT171/172 MSP stack (D-HOMELAB-006).  
**Decision:** Issue **dedicated per-domain (or small-group) NPM certs** for active hostnames. Do not rely on large multi-domain bundles that include retired services. Homelab personal Vaultwarden stays on TrueNAS @ `https://vaultwarden.cloudigan.net`; MSP product stays @ `https://vault.cloudigan.com`.  
**Consequences:** `vaultwarden.cloudigan.net` now uses NPM cert #103 (valid through 2026-08-26). Remaining domains on expired cert #30 need individual re-issue. Remove decommissioned hostnames from any cert before renewal attempts.

## D-HOMELAB-009: DNS redundancy — Technitium authority, dual AdGuard, no password in .env
**Date:** 2026-06-08  
**Context:** Migrate internal DNS from dc-01 to Technitium (Proxmox primary + TrueNAS secondary) with dual AdGuard filtering; DHCP cutover without dc-01 as client resolver.  
**Decision:** Clients use **AdGuard** (`10.92.3.11` / `10.92.3.204`) → **Technitium** (`10.92.3.10` / `10.92.3.203`) for resolution. Technitium holds `cloudigan.net` + product zones; **`cloudigan.com` stays on dc-01** (AD) until identity migration. Technitium admin password lives in **`auth.config` (UI only)** — not `TECHNITIUM_PASSWORD` in `.env` or Docker env after initial bootstrap. Optional `TECHNITIUM_API_TOKEN` for automation scripts.  
**Consequences:** DHCP DNS #1/#2 are AdGuard IPs only. Must add **conditional forward `cloudigan.com` → dc-01** while AD domain-joined machines exist. Per-zone Technitium permissions required for UI visibility (group membership alone insufficient). Do not decommission dc-01 for 2+ weeks. Runbook: `documentation/DNS-REDUNDANCY-MIGRATION.md`, `scripts/dns/STEPS-2-4.md`.

## D-HOMELAB-010: Reolink CX810 in Scrypted — Native plugin, uid per IP, NVR on TrueNAS NFS
**Date:** 2026-06-12  
**Context:** Three Reolink CX810 on management LAN (`10.92.0.x`); Scrypted CT180 on `10.92.3.15`; only Baichuan port 9000 open until Reolink app enables HTTP/RTSP/ONVIF.  
**Decision:** Use **`@apocaliss92/scrypted-reolink-native`** (not `@scrypted/reolink` alone). When adding multiple same-model cameras, pass **`uid` = camera IP** in `createDevice` so nativeIds do not collide. NVR recordings on existing TrueNAS NFS mount **`/mnt/recordings`** (`10.92.0.3:/mnt/media-pool/recordings`). Enable NVR via mixin **31** on each camera.  
**Consequences:** CX810 default RTMP port may be **1935** (not 9000). Disable HTTPS on camera for Scrypt compatibility. Prefer alphanumeric camera admin password for RTSP. Continuous NVR ~85 GB/camera/day at 2K — set retention explicitly when pool usage matters.

## D-HOMELAB-008: HHV production site — Next.js on standard blue-green pattern
**Date:** 2026-06-05  
**Context:** New customer-facing site at `helpfulhirschventures.com` on dedicated blue-green pair (CT198/199).  
**Decision:** Deploy as **Next.js 14 + TypeScript** on port **3001**, PM2 `hhv-blue` / `hhv-green`, MCP app id `hhv`, HAProxy ACL `is_hhv`, optional Postgres DB `hhv` on CT131 when forms/CRM needed. External DNS + NPM are operator-managed (not Ansible). App repo is **`heybearc/hhv`**.  
**Consequences:** Follows Chapter Hub / FactorPoint deploy model. `connection_limit=5` on Prisma when DB added.

## D-HOMELAB-011: TD Synnex PO numbers — Redis atomic counter + Cursor slash command
**Date:** 2026-07-08  
**Context:** Need sequential PO numbers for TD Synnex orders (`Cloud-PO-0019` was last used); no procurement/ERP in lab.  
**Decision:** Store counter in **Redis** on `redis-shared` (CT192) key `synnex:po:counter` with **`INCR`** for atomic allocation. Format **`Cloud-PO-####`** (4-digit pad). Script: `scripts/procurement/next-synnex-po.sh` (SSH fallback when local `redis-cli` missing). Cursor commands: `/next-po` (allocate), `/next-po-peek` (preview).  
**Consequences:** Next PO after seed 19 is **Cloud-PO-0020** (issued 2026-07-08). Re-seed with `--set N` where N is last issued sequence. No audit log yet — add later if needed (Postgres row or append-only file).

## D-HOMELAB-012: 3-node cluster — hybrid NFS + local; SX3016F + X520-DA2
**Date:** 2026-07-24  
**Context:** Expand to prox1/prox2/prox3 with HA, rolling upgrades, and workload balance without breaking production on current prox. SG3428XMP has only 4× SFP+ (TrueNAS LACP + prox1 dual). NFS via mgmt gateway ~104 MB/s.  
**Decision:** **Hybrid storage** — TrueNAS NFS (`truenas-proxmox`, 4T `media-pool/vms/proxmox`) for migratable/HA guests only; keep DBs/Scrypted/Plex on **local** disks (pin GPU/TPU workloads to prox1). Buy **Omada SX3016F** for storage-only SFP+/DAC fabric and **2× Intel X520-DA2** (82599) for prox2/prox3. Prefer TrueNAS+Proxmox on the storage switch (not hairpin via Omada uplink). Do **not** use Ceph on PERC RAID. Rename `prox`→`prox1` before `pvecm create`. Cluster join may proceed on 1G before 10G hardware arrives.  
**Consequences:** HA only for NFS-backed guests. Evacuate `truenas-proxmox` before TrueNAS disk rebuild. Plan: `.cursor/plans/3-node_cluster_architecture_*.plan.md`. **Guest placement for new deploys superseded by D-HOMELAB-014** (all new LXCs/VMs on `truenas-proxmox`).

## D-HOMELAB-013: Technitium is client DNS SoT — AdGuard optional filter
**Date:** 2026-08-20  
**Context:** Restarting AdGuard took out client internet/DNS because DHCP pointed only at AdGuard. Dual authority (dc-01 + Technitium) caused zone drift (`quotes` vs `jellyfin`).  
**Decision:**  
- **DHCP DNS #1/#2** = Technitium `10.92.3.10` / `10.92.3.203` (authoritative + recursive).  
- **AdGuard** (`10.92.3.11` / `.204`) is **optional** filtering only — not on the critical path.  
- Technitium owns `cloudigan.net` + product zones; lab automation writes Technitium API only (`dns-add-record.sh`).  
- Conditional forwarders on Technitium: `cloudigan.com` + `_msdcs.cloudigan.com` → `10.92.0.10` while AD remains.  
- Public recursion via Technitium forwarders `1.1.1.1` / `9.9.9.9`.  
**Consequences:** Omada DHCP must be cut over (see `documentation/DNS-TECHNITIUM-AUTHORITATIVE.md`). AdGuard outages no longer break resolution. dc-01 stays until Entra migration. Supersedes client-path portion of D-HOMELAB-009 (AdGuard-as-DHCP-DNS). Client path superseded again by D-HOMELAB-018: AdGuard stays the DHCP resolver for every client.

## D-HOMELAB-014: All new Proxmox guests on TrueNAS NFS
**Date:** 2026-09-02  
**Context:** New LXCs/VMs were still being created on local `hdd-pool` / `local-lvm` while Windows 11 and untangle already used `truenas-proxmox`.  
**Decision:** **Every new deploy** (Ansible, `provision-container.sh`, Semaphore templates) places guest disks on **`truenas-proxmox`**. Do not use `hdd-pool` or `local-lvm` for new containers or VMs.  
**Consequences:** Shared playbooks `deploy-proxmox-container.yml` / `deploy-proxmox-vm.yml` default and assert this datastore. Existing local guests are not migrated by this decision. Supercedes new-guest placement in D-HOMELAB-012 (cluster NIC/switch plan unchanged).

## D-HOMELAB-015: Omada Controller CT142 — 8 GB RAM
**Date:** 2026-09-08  
**Context:** CT142 `omada-controller` @ `10.92.0.34` wedged: Omada Java stuck in disk wait, cgroup RAM ~1.9/2 GB, only SSH :22 listening, `https://omada.cloudigan.net` 502. Access points kept serving without the controller. A 4 GB bump still sat at ~3.8 GB used right after `tpeap` started (jsvc ~2.5 GB + Java `-Xmx1024m` + mongod). Mongo logged one OOM start (`exit 127`) then recovered.  
**Decision:** Keep CT142 at **8192 MB RAM** (swap 1024). Do not run the Omada controller at 2 GB.  
**Consequences:** APs continue independently if the controller dies again; recover with `pct stop 142` (kill if I/O-stuck) then `pct start 142`. UI: `https://omada.cloudigan.net` → NPM → `10.92.0.34:8043`. Rootfs remains NFS `truenas-proxmox` (D-HOMELAB-014).

## D-HOMELAB-016: Postgres RW VIP + split-host HA + shared LXC templates
**Date:** 2026-09-15  
**Context:** After PVE 9 on all three nodes, HAProxy LIVE+STANDBY were both on prox3 and Postgres primary+replica were both on prox2. Replica CT151 was Ubuntu 24.04 / glibc 2.39 vs primary Debian 12 / glibc 2.36. Apps connected to `10.92.3.21`, so watchdog promote did not move traffic. LXC templates lived only on prox1 `local`.  
**Decision:**  
- Place HAProxy pair and Postgres pair on **different nodes** (LIVE 136 + replica 151 + monitoring 150 on **prox3**; STANDBY 139 + primary 131 on **prox2**). GPU CTs stay on prox1. Do not PVE-HA blue-green pairs.  
- Apps use keepalived **RW VIP `10.92.3.23`** (`postgres.cloudigan.net` / `postgresql.cloudigan.net`, VRID 52). Node IPs `.21`/`.31` are for replication and admin only.  
- Rebuild CT151 on **Debian 12** from shared NFS templates so libc matches the primary.  
- `truenas-proxmox` content includes **`vztmpl,iso`**; all nodes use `truenas-proxmox:vztmpl/…`.  
**Consequences:** Failover = watchdog promote on CT150 + VIP follow. Replication `primary_conninfo` must stay on `.21`/`.31`, never the VIP. 10G fabric / corosync link1 / PVE HA for NFS singletons still wait on SX3016F + X520 (D-HOMELAB-012). As of 2026-09-25 the fabric is up, but CT131 is still on prox1 so a stop does not get used as a casual migrate.

## D-HOMELAB-017: Host 10G ports stay unbonded; TrueNAS stays LACP
**Date:** 2026-09-25  
**Context:** TrueNAS bond0 moved onto the SX3016F. The open choice was whether prox1, prox2, and prox3 should LACP their two 10G DACs the same way.  
**Decision:** Keep each Proxmox host's 10G ports **separate**. One DAC is storage VLAN 922 only. The other is the guest trunk (native VLAN 920, tagged 922–925). TrueNAS stays **Active LACP** (LAG `truenas`, SX3016F ports 3 and 4). Do not adopt the Omada gateway.  
**Consequences:** One DAC failure drops that host's storage path or its guest path, not both. prox3 is the reference: `enp4s0f0` → `vmbr0922` `10.92.2.7/24`, `enp4s0f1` → `vmbr0923` `10.92.3.207/24` plus `vmbr0924` and `vmbr0925`. prox2 matches that split as of 2026-09-30: `enp4s0f0` → `vmbr0922` `10.92.2.6/24`, `enp4s0f1` → `vmbr0923` `10.92.3.206/24` plus `vmbr0924` and `vmbr0925`. prox1 storage is `10.92.2.5` on `ens3f0.922`; its guest VLAN 923 is still on `ens3f0` beside storage. Cluster NFS in `storage.cfg` is `10.92.2.200`.

## D-HOMELAB-018: AdGuard filters every DHCP client
**Date:** 2026-10-04
**Context:** D-HOMELAB-013 moved client DNS to Technitium so an AdGuard restart could not black-hole resolution. That also takes AdGuard off the path, so clients get no network-wide ad and DNS filtering. The outage happened because DHCP listed only one AdGuard.
**Decision:** Omada keeps DHCP. DHCP DNS is AdGuard `10.92.3.11` and `10.92.3.204`, so every client is filtered and one AdGuard can restart. AdGuard upstream is Technitium `10.92.3.10` and `10.92.3.203`. Technitium stays the zone authority. Clients do not query Technitium directly. Do not adopt the Omada gateway.
**Consequences:** Supersedes the client-path bullets of D-HOMELAB-013. Zone ownership, forwarders, and `dns-add-record.sh` stay as in D-HOMELAB-013. Both AdGuard servers down still means no client DNS.

## D-HOMELAB-020: PBS replaces vzdump file copies for containers on NFS
**Date:** 2026-10-30
**Context:** Job `c9d7131d` froze CT132 mid-day. Snapshot mode fell back to suspend because the root disk is a raw file on NFS. The final rsync held that freeze.
**Decision:** Do not add more vzdump-to-NFS jobs. Stand up Proxmox Backup Server with its datastore on a dedicated TrueNAS ZFS dataset. Move LXC root disks to zvols (TrueNAS Proxmox plugin, TrueNAS 25.10+) so a backup can snapshot. Keep the live blue-green container out of any job that can suspend. Postgres dumps and git stay the consistent copy of app data and code.
**Consequences:** Recorded on the Phase 3 roadmap in `IMPLEMENTATION-PLAN.md`. Jobs `c9d7131d` and `edc48ab7` stay until that cutover. Another NFS export does not enable Proxmox snapshots.

## D-HOMELAB-021: Lab servers query Technitium directly
**Date:** 2026-11-15
**Context:** `deploy-proxmox-vm.yml` set guest DNS to `10.92.3.19`, which is not a resolver. Pointing servers at AdGuard makes them depend on the client filter.
**Decision:** Proxmox guests use Technitium `10.92.3.10` and `10.92.3.203`. DHCP clients stay on AdGuard `10.92.3.11` and `10.92.3.204`. A published name in NPM resolves internally to `10.92.3.3`.

## D-HOMELAB-019: Patch cadence promotes Postgres instead of rebooting the primary
**Date:** 2026-10-12  
**Context:** A reboot of the writable primary drops RW VIP `10.92.3.23` while the replica is still in recovery. CT131 is on prox1.  
**Decision:** One ring per window. Saturday 02:00 is the only environment-down slot, and it runs the Postgres role switch when the current primary has packages: read-only, stop, promote the replica, wait for the VIP, rebuild the old primary from the new primary's node IP, then patch it. prox2 is Wednesday 21:00. prox3 is Thursday 21:00. Empty targets are logged and left running. TrueNAS is not applied by this cron.  
**Consequences:** Same rule as Cloudy-Work D-067. Do not restart the current primary outside that procedure. `touch /etc/patch-cadence/HOLD` on prox1 pauses apply mode.

## D-HOMELAB-022: Outbound mail goes through Cloudigan Mail, one mailbox per reply path
**Date:** 2026-11-25
**Context:** Apps send through a mix of direct Microsoft Graph logins and Cloudigan Mail. `noreply@cloudigan.com` cannot take a reply. Documenso already sends as `sales@`.
**Decision:** Every outbound message goes through Cloudigan Mail (`POST /v1/send`). `noreply@cloudigan.com` is only for mail that must not be replied to. An app that must handle a reply sends as its own mailbox. Monitoring and ops alerts send as `notifications@cloudigan.com`.
**Consequences:** The Alertmanager relay on CT150 stops calling Graph directly. Each sender has its own API key and from-address. Inbound mail (Zammad `help@`) and ntfy stay off this path.

## D-HOMELAB-023: SG3428XMP discovery sender does not transmit on 3.20.28
**Date:** 2026-11-26
**Context:** Inform URL is set to CT142. `controller discover` succeeds. Captures show no UDP. A syslog packet to the controller does leave the switch. Ports 29810–29817 are closed on the switch.
**Decision:** Do not adopt, cron `controller discover`, or pull the chassis for a device key to force the controller to see it. Adopt only after the switch transmits discovery.
**Consequences:** Serial `2247460000486` can be stored on the controller. A preconfigured entry stays offline until the switch sends UDP 29810 and opens TCP 29814.

## D-HOMELAB-024: Stay on PostgreSQL 17
**Date:** 2026-11-26
**Context:** Cluster is 17.12. PostgreSQL 19.0 is current. `cloudigan_n8n` is on this cluster. n8n supports only 16, 17, and 18.
**Decision:** Do not upgrade the cluster to PostgreSQL 19. Stay on 17.12 until n8n documents 19.
**Consequences:** A major upgrade still needs dump or `pg_upgrade`. MD5 auth still works and warns. `standard_conforming_strings` is already on.

## D-HOMELAB-025: Machine-created tasks go to Leantime Cloudigan Internal
**Date:** 2026-11-27
**Context:** n8n wrote every new Zammad ticket, and Prometheus alerts, into Vikunja Inbox (project 1). Untangle capture, bills, and timelog already wrote Leantime.
**Decision:** Those writers create Leantime tickets on Cloudigan Internal (project 40) under Cloudigan IT Solutions LLC. Prometheus opens the Zammad ticket only. The Zammad create trigger makes the one Leantime task. Closing either side completes the other. Existing Vikunja Inbox tasks stay there.
**Consequences:** Ops Sync `LEANTIME_PROJECT_ID=40` on CT202. Onboarding tasks stay on the new client's own project.

## D-HOMELAB-027: PBS zvol is the backup store. NFS stays until it is empty of guests and snapshots
**Date:** 2026-11-27
**Context:** PBS datastore `homelab` is `/mnt/datastore` on zvol `media-pool/proxmox/vm-110-disk-1` over iSCSI. The 29 vzdump jobs were still aimed at NFS `truenas-backups`. PBS itself only had CT191 and VM110 from 2026-11-15.
**Decision:** Jobs write to storage `pbs` (snapshot, zstd, keep 7 daily / 4 weekly / 3 monthly / 1 yearly). Do not delete `truenas-backups` until each guest has a PBS snapshot. Do not delete `truenas-proxmox` until VM105–108, CT151, CT203, and CT204 are on `truenas-zvol`.
**Consequences:** The monthly NFS cron line is commented out. Old archives stay. Live color is read from HAProxy at check time.

## D-HOMELAB-026: Offboard apps that nothing logs into
**Date:** 2026-11-27
**Context:** Authentik had no login since 2026-06-24. Kimai, Plane, Vikunja, and BookStack were replaced or unused. n8n still cannot use PostgreSQL 19.
**Decision:** Remove those five apps with `/offboard`. Stay on PostgreSQL 17.12.
**Consequences:** Containers, disks, NetBox, NPM, Technitium, and the Wix aliases are gone. Untangle time tracking uses Leantime.

## D-HOMELAB-028: Production coverage is every live guest, and patch windows stay on weeknights
**Date:** 2026-12-01
**Context:** Backup jobs overlapped, snapshot-delete locks stuck, and the lab plan only enrolled blue-green apps. Postgres primary maintenance was still tied to Saturday.
**Decision:** One PBS job per guest. A 10-minute healer clears a snapshot lock only when vzdump is not running. Critical alerts repeat every 30 minutes. Sunday promotes a pair after the standby health check. Postgres primary is Monday 21:00. A host that holds the primary is not rebooted. Windows Update is not applied by the QEMU ring.
**Consequences:** Documenso and Leantime are production. TIP stays off. The PBS OS disk backs up to `truenas-backups`.

## D-HOMELAB-029: ERPNext stays on MariaDB inside its guest
**Date:** 2026-12-02
**Context:** ERPNext CT207 was enrolled. The other apps use the Postgres RW VIP.
**Decision:** ERPNext v15 uses MariaDB 11.8 in CT207. Do not point it at `10.92.3.23`. Postgres support is not in the stable release.
**Consequences:** The guest PBS snapshot and the 1:20 MariaDB dump are the database copies.

## D-HOMELAB-030: prox1 creates NVIDIA UVM nodes before guests start
**Date:** 2026-12-06
**Context:** After the 2026-12-05 prox1 boot, the NVIDIA driver was loaded but `/dev/nvidia-uvm` and `/dev/nvidia-uvm-tools` did not exist. HA started Jellyfin CT122, the start failed, and the service stayed in error.
**Decision:** `nvidia-uvm-nodes.service` runs `nvidia-modprobe -u` and finishes before `pve-ha-lrm` and `pve-guests`.
**Consequences:** The unit is enabled on prox1. The files are `ansible/files/prox1/` and `ansible/playbooks/configure-prox1-nvidia-uvm.yml`.

## D-HOMELAB-031: Helpdesk mail is help@cloudigan.com
**Date:** 2026-12-17
**Context:** `support@cloudigan.com` is the 8x8 admin account and cannot be changed. Zammad was fetching that mailbox, so 8x8 mail opened tickets.
**Decision:** Zammad fetches and sends as `help@cloudigan.com`. `support@cloudigan.com` stays the 8x8 admin mailbox.
**Consequences:** Cloudigan Mail default Reply-To, Chapter Hub reply-to, and Cloudigan API support mail use `help@`. Shipped 2026-12-17: mail v1.0.3, API v1.3.5, Chapter Hub v0.29.5.

## D-HOMELAB-032: Single containers use Proxmox HA; GPU guests stay on prox1
**Date:** 2026-12-18
**Context:** Only Jellyfin was an HA resource. The other single containers stayed on one host after a failure. Jellyfin and Plex need the RTX 2080 SUPER on prox1.
**Decision:** Movable single containers are Proxmox HA resources and may restart on another node. Jellyfin CT122 and Plex CT128 stay pinned to prox1. Blue-green pairs, HAProxy, Postgres, and Vaultwarden stay out of HA.
**Consequences:** 27 guests are HA resources. Corosync is still one link on the management network.

## D-HOMELAB-033: Ops alert mail delivers to notifications@cloudigan.com
**Date:** 2026-12-19
**Context:** Host cron and system mail went to `root@prox.cloudigan.net`, which Microsoft accepted and then bounced. Alertmanager still mailed `cory@cloudigan.com`.
**Decision:** Host root mail on prox1, prox2, and prox3 aliases to `notifications@cloudigan.com`. Alertmanager email uses that same mailbox. Relays send to the SMTP envelope recipient so the alias rewrite is kept.
**Consequences:** Bounce notices for the old `root@` flood stay in the sender mailbox until they are deleted. Proxmox `root@pam` mail is still `cory@cloudigan.com`.

## D-HOMELAB-034: Host patch waits until vzdump finishes
**Date:** 2026-12-19
**Context:** Saturday 02:00 patch rebooted prox1 while nightly vzdump was still running. `pgrep vzdump` missed the job because vzdump runs as `perl`.
**Decision:** `patch-cadence.sh` waits for `/usr/bin/vzdump` or `proxmox-backup-client` to exit, up to 6 hours, before a host drain or reboot.
**Consequences:** A host patch that starts during backups waits. If vzdump is still running after 6 hours, the patch aborts and does not reboot.

## D-HOMELAB-035: Watchdog uses the prox2 API
**Date:** 2026-12-19
**Context:** CT150 can ping prox1, but TLS to `10.92.0.5:8006` fails. Watchdog could not read container status, so Jellyfin `HostMetricsDown` did not self-heal.
**Decision:** Watchdog on CT150 calls the Proxmox API at `10.92.0.6`. Cluster status is read from any reachable node.
**Consequences:** Container start still targets the node that holds the guest. prox1 `:8006` from the guest VLAN remains broken.

## D-HOMELAB-036: CT150 guest NIC uses MTU 1500
**Date:** 2026-12-20
**Context:** CT150 could ping prox1, but TLS 1.3 to `10.92.0.5:8006` failed. The guest NIC was MTU 9000 while the management path is 1500, so the ClientHello was dropped.
**Decision:** CT150 `net0` stays MTU 1500. Watchdog tries `10.92.0.5`, then `.6`, then `.7`. A start POST does not send `Content-Type: application/json` with an empty body.
**Consequences:** TLS from CT150 to prox1 `:8006` returns 401 without a token. D-HOMELAB-035 remains the fallback host list.

## D-HOMELAB-037: Backup and patch mail is one HTML summary
**Date:** 2026-12-20
**Context:** Overnight mail was one Proxmox message per guest to `cory@`, plus cron dumps of patch and DB-backup logs. Graph then throttled the mailbox.
**Decision:** The default Proxmox matcher skips `type=vzdump`. `backup-summary.sh` mails one HTML PBS summary to `notifications@cloudigan.com` at 06:30. Patch cadence mails an HTML summary. Cron `MAILTO` is empty so raw logs stay on disk.
**Consequences:** Per-guest vzdump mail to `cory@` stops. Failure detail stays in the morning summary and the prox1 logs.

## D-HOMELAB-040: New deployments use current stable releases
**Date:** 2026-12-25
**Context:** Ansible onboarding still created Ubuntu 22.04/24.04 guests and installed Node 20 after the fleet moved to Ubuntu 26.04 and Node 26.
**Decision:** Every new Ansible deployment or onboarding installs the current stable OS template, runtime, and packages. Pins live in `ansible/group_vars/current_stable.yml`. After create, the guest runs `apt-get update` and `apt-get upgrade`. `@latest` and `latest` image tags stay forbidden. Policy: `documentation/CURRENT-STABLE-DEPLOYMENT.md`.
**Consequences:** New guests start on Ubuntu 26.04 or Debian 13 and Node 26 LTS. Older playbook pins must be updated before the next deploy.

## D-HOMELAB-039: Offboard inventories every leftover, then deletes it
**Date:** 2026-12-23
**Context:** The 2026-12-08 RLH offboard left NPM hosts, public CNAMEs, PBS snapshots, and HAProxy state files. The old script handled one container and stopped at dry-run unless `--apply` ran.
**Decision:** `/offboard` dry-run lists every instance, discovered name, NPM host, HAProxy line, Kuma monitor, NetBox object, PBS snapshot, map entry, database, and public DNS record. `--apply` deletes that inventory, including extra names that match the app id, hostname, FQDN, or IP, and public records except apex and `www`. PBS snapshots are deleted unless `--keep-backup` keeps the newest copy of each guest. GitHub keeps the code. Local clones of archived repos move to `~/Projects/archive/<name>`.
**Consequences:** An offboard is not done until the verify inventory is empty. Resume moves the clone back to `~/Projects/<name>`.

## D-HOMELAB-038: Git rebuilds app code; PBS and Postgres dumps stay
**Date:** 2026-12-21
**Context:** Most app containers have a GitHub repo, so a deploy can restore application code. That does not restore the guest OS, `.env`, local files, or the database.
**Decision:** Keep daily PBS guest snapshots and Postgres dumps. Use Git as the code recovery path only. Do not thin or drop backup jobs because a repo exists.
**Consequences:** A failed guest still restores from PBS. Application data still restores from the Postgres dump. Lab management checklist item 4 records the same split.

## D-HOMELAB-002: TIP Generator Template Management Approach
**Date:** 2026-04-17
**Context:** Word template needs to be reusable across projects with style preservation
**Decision:** Server-side template file with intelligent parsing, not per-project upload
**Consequences:**
- Single template stored at `/data/tip-generator/templates/active-template.docx`
- Template parsed on application startup to extract structure, styles, colors
- Section taxonomy cached for fast generation
- Template updates: replace file on server (v2: admin UI)
- AI generates content that preserves original template formatting
- Export clones template and populates with AI content
- Ensures consistent branding and styling across all generated TIPs
