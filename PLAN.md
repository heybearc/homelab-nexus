# homelab-nexus Plan

**Last updated:** 2026-12-29
**Current phase:** Omada gateway. Access points are in Cloudigan Lab on CT142. Gateway adopt is still open.
**Status:** Access points moved into Cloudigan Lab. SG3428XMP has never appeared. ER7206 is still standalone. Zvol cutover is in progress.

---

## Current Phase

### Active Work
- [x] Move access points with Site Migration onto CT142 (2026-11-14). Site name is Home Network. Do not use Controller Migration.
- [x] Move those access points from Home Network into Cloudigan Lab (2026-11-17).
- [ ] Get the SG3428XMP to show Pending. Capture its standalone config before any Adopt click.
- [ ] Capture the ER7206 and adopt it last, after the controller site matches.
- [ ] Close the security, efficiency, and functionality gaps listed below.
- [x] Patch cadence installed (2026-10-12). Cron on prox1 and n8n. Saturday promotes Postgres. See D-HOMELAB-019.
- [x] First Saturday promote ran 2026-10-17. Rebuild failed on quoted replicator password, then CT131 was restored streaming. Script fix is `91b1596`.
- [x] Read patch logs through 2026-11-09. Saturday 2026-11-07 promoted CT131. CT151 was rebuilt as the replica.
- [x] CT151 datadir was empty on 2026-11-26. Rebuilt again from CT131. Streaming. Stay on PostgreSQL 17.12 (D-HOMELAB-024).
- [x] CT131 datadir was empty on 2026-12-18. Rebuilt from CT151. Streaming on slot `replica_131`. VIP stayed on CT151.
- [x] CT151 datadir was empty on 2026-12-23. Rebuilt from CT131 on 2026-12-24. Streaming on slot `replica_151`. VIP stayed on CT131.
- [x] Single-container HA, Postgres dumps, WAL archive, and backup `lockwait` 720 (2026-12-18).
- [ ] 2026-12-20 midnight backup proof. Morning summary: 36 guests have a PBS snapshot from the last 18 hours, 1 failed. CT201 later succeeded after the leftover TrueNAS `@vzdump` clone was deleted. CT139 retry was not rechecked on 2026-12-21.
- [x] Disk, backup, and patch self-heal on prox1 (2026-12-20, `8ad3f6e`). Git rebuilds app code only; PBS and Postgres dumps stay (D-HOMELAB-038).
- [x] Current-stable Ansible deploy policy (2026-12-25, D-HOMELAB-040). Ubuntu 26.04, Debian 13, Node 26.15.1, NVIDIA 620.70.10.
- [x] Technitium, AdGuard, Plex, Jellyfin NVIDIA, and DevAscent OS hops (2026-12-25). QuantShift v1 CT100/101/137/138 stopped, archived, not offboarded.
- [x] Postgres Debian 13 hop (2026-12-25). CT151 primary, CT131 replica, PostgreSQL 17.12.
- [x] Linux guest and Proxmox host patch (2026-12-27). Windows VMs skipped. Hosts on PVE 9.3.1 / kernel 7.0.14-36. Quote Builder LIVE switched to GREEN CT201.
- [x] Remaining updates except TrueNAS and dc-01 CU (2026-12-28). Node 26.15.1, Vaultwarden 1.38.0, Zammad 7.3.1, Kuma 2.5.13, Grafana 13.4.1, Prometheus 3.17.0, Loki 3.7.11, n8n 2.50.20, Quote Builder CT200 Ubuntu 26.04 hop, Windows VM105/106/107.
- [ ] dc-01 December CU still installing. TrueNAS 25.10.10 downloaded; apply Saturday.
- [ ] PBS catch-up still open for CT153, CT200, CT196, CT185, and CT133 after leftover TrueNAS `@vzdump` snapshots were deleted.
- [x] DevAscent Woodpecker native CI advisory path (2026-12-29). Pipeline 11 passed on `67b3bc3`. qa-01 classified gate remains release authority. Candidate branch is local and unpushed. LIVE was not switched.

### Completed This Phase
- ✅ Cluster NFS on vlan 922, server `10.92.2.200` (2026-09-30)
- ✅ prox2 guest VLANs `vmbr0923/924/925` on `enp4s0f1` (2026-09-30)
- ✅ SX3016F cutover and guest balance (2026-09-25)
- ✅ SX3016F adopted and managed from the Omada controller (2026-10-04)
- ✅ DHCP clients already use AdGuard (D-HOMELAB-018) (2026-10-04)
- ✅ Patch cadence and Postgres role switch (D-HOMELAB-019, D-067) (2026-10-12)

---

## Prioritized Backlog

### High Priority
- [x] **AP site migration** — access points are in Cloudigan Lab on CT142 (2026-11-17).
- [ ] **SG3428XMP discovery** — hardware 3.20, firmware 3.20.28 Build 20260509 (2026-11-26). `V3.36` `3.30.7` does not apply. Inform URL is CT142. `controller discover` sends no UDP. Serial `2247460000486` is in software; the device key is only on the sticker and does not make it announce. Adopt only after it transmits and port/VLAN profiles exist.
- [ ] **ER7206 capture and adopt** — last. Pre-build WAN, VLAN, DHCP, and firewall on the controller first.
- [ ] **Rotate the ER7206 and switch passwords.** The current docs no longer contain them. Git history still does.
- [ ] **PBS and snapshot-capable container disks** — VM105–108 and CT151 are on `truenas-zvol`. CT203 and CT204 were destroyed with RLH University on 2026-12-08. NFS `truenas-proxmox` still has the PBS cloud-init image and unused `151-pre-debian12`. Backup jobs target PBS. Do not remove either export yet. D-HOMELAB-027.
- [x] **Documenso** — CT205 https://sign.cloudigan.net (2026-11-18). Confirmation mail is accepted by Graph and not yet seen in the mailbox.
- [x] **Chatwoot** — CT208 https://chat.cloudigan.net (2026-12-18). Single guest in Proxmox HA. Community Edition login is email or Google. Zammad stays the ticket desk. Public site widget is unchanged. Login, favicon, and widget title use Cloudigan branding (2026-12-19, `1f116fa`).

### Medium Priority
- [x] **Postgres replica rebuild** — 2026-12-24 CT151 rebuilt from CT131. Streaming on slot `replica_151`. VIP stayed on CT131 `10.92.3.23`.
- [ ] **prox1 guest VLAN layout** — storage `10.92.2.5` is up, but guest VLAN 923 still shares `ens3f0` with storage.

### Low Priority
- [x] **HHV** — offboarded 2026-11-30. CT198 and CT199 destroyed. Public DNS left on Cloudflare.
- [x] **RLH University** — offboarded 2026-12-08. Leftover NPM, DNS, PBS, and Wix names removed 2026-12-23. Local clone is `~/Projects/archive/rlh-university`.
- [x] **help@cloudigan.com** — Zammad fetches and sends as this mailbox (2026-12-17). `support@cloudigan.com` stays the 8x8 admin mailbox.
- [x] **Zammad Cloudigan brand** — live on CT186 (2026-12-21). Login, favicon, and agent sidebar use the Cloudigan kit. Shipped `b414929` and `33cffd9`.
- [ ] **dc-01 Server 2025** — backlog (2026-12-25). Guest is still Windows Server 2022. ISO remains mounted on VM108 `D:`. Do not start Setup.
- [ ] **Cloudigan Vault MSP**
- [x] **TIP Generator** — archived. CT190 and CT191 are stopped and removed from the patch rotation (2026-11-10).
- [x] **Personal Ops Center** — live as Untangle, CT202, https://untangle.cloudigan.net (D-065, 2026-10-06). Planner follow-up stays in the untangle repo.
- [ ] **LDC / QuantShift / chapter-hub-dev destroy** — approved retire later only

---

## Gaps to close

Security: gateway and switch passwords remain in git history; expired NPM cert #30; five client VMs with no working SSH. SG3428XMP and ER7206 are still outside the controller.

Efficiency: prox1 guest VLAN 923 still shares `ens3f0` with storage; `hdd-pool` is ONLINE as of 2026-12-26 after the `ZAD8KXQN` resilver; TrueNAS media-pool is interim. Host mail queues are still draining after the 2026-12-18 relay cutover.

Functionality: SG3428XMP never appears for adoption; Intro Skipper analysis not confirmed; joel-win11 has no OS; Scrypted disconnects under load. n8n is `https://flows.cloudigan.net`. Keep empty `vmbr0925`. SX3016F stays on the controller. Corosync is still one link.

## Update train

The cadence in `documentation/PATCH-RINGS.md` is the update train. Sunday patches the standby and promotes that pair when health passes. Postgres primary is Monday 21:00. A host reboot is skipped while that node holds the primary. Saturday is prox1 only. TrueNAS is checked and not rebooted. TIP Generator is not in the rotation.

---

## Known Issues

- **Postgres HA** — CT131 is primary and holds VIP `10.92.3.23`. CT151 is streaming on `replica_151`. Both guests are Debian 13 and PostgreSQL 17.12. Do not restart CT131 outside the Monday procedure.
- **Outstanding updates** — 2026-12-28 Node, third-party apps, CT200 hop, and Windows VM105/106/107 done. Remaining: dc-01 December CU, TrueNAS 25.10.10 on Saturday, PBS vzdump rerun for CT153/200/196/185/133.
- **patch-cadence.sh** — prox1 copy repaired 2026-12-28; `bash -n` succeeds.
- **Five client VMs still have no SSH**
- **joel-win11** — OS not installed
- **Scrypted** — Baichuan disconnects under multi-stream load
- **TrueNAS media-pool** — interim; evacuate before disk rebuild
- **NPM cert #30 expired** — tautulli NXDOMAIN
- **Intro Skipper** — plugin loaded; analysis completion not confirmed
- **prox1 NVIDIA UVM nodes** — created by `nvidia-uvm-nodes.service` before HA and onboot guests (D-HOMELAB-030). The unit now waits up to 90 seconds and starts after `nvidia-persistenced`. The 2026-12-19 boot failed until `nvidia-modprobe -u` was run by hand. Host driver is 620.70.10 as of 2026-12-25.
- **Jellyfin dbus reboot** — 2026-12-25. CT122 flagged a reboot after the package upgrade. Service is active.
- **Midnight backups** — 2026-12-20 run started incomplete. CT201 later succeeded after the leftover TrueNAS `@vzdump` clone was deleted. TrueNAS clone teardown can return EBUSY. Lock heal does not yet remove a TrueNAS `@vzdump` snapshot when Proxmox has no matching snapshot.
- **CT139 backup retry** — catch-up failed at 05:41 on 2026-12-20 after the leftover lock was cleared during the run. HAProxy standby stayed up. Not rechecked on 2026-12-21.
- **dc-01 Server 2025** — backlog. ISO is mounted. Guest is still Windows Server 2022. Do not start Setup.
- **Corosync is one link** — membership still uses the management network only.
