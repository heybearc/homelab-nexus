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
