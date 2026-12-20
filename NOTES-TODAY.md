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
