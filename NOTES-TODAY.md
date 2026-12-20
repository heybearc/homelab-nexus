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

### Decisions to Promote
- D-HOMELAB-033, D-HOMELAB-034, and D-HOMELAB-035 are recorded.

### Blockers / Risks
- TrueNAS clone delete returned EBUSY for CT205 and CT100. snapshot-lock-heal is retrying `@vzdump` deletes that return not found.
- Replace faulted disk `ZAD8KXQN` before another disk in that pool fails.
- Do not reboot CT151 outside the Monday Postgres procedure.

### Links / Commands
- Catch-up log: prox1 `/var/log/vzdump-catchup-20261219.log` 
