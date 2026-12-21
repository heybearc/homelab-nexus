---
date: 2026-12-21
purpose: Scratchpad for today's discoveries (promote on /checkpoint)
---

## Today

### Focus
- Commit the Zammad Cloudigan brand when asked. Then recheck PBS snapshots and replace prox1 disk `ZAD8KXQN`.

### Discoveries / Notes
- Zammad CT186 login, favicon, and agent sidebar now use the Cloudigan kit. Brand files are mounted into nginx so a recreate keeps them.
- Self-heal for disk, backup metrics, backup retry, PBS verify, and post-patch health is on prox1 (`8ad3f6e`).
- CT201 backup succeeded on 2026-12-20 after the leftover TrueNAS `@vzdump` clone was deleted. Proxmox had no matching snapshot, so lock heal did not run.
- A GitHub repo rebuilds application code only. PBS guest snapshots and Postgres dumps stay (D-HOMELAB-038).

### Decisions to Promote
- D-HOMELAB-038 is recorded.

### Blockers / Risks
- Zammad brand files are live and not committed.
- CT139 backup retry from 2026-12-20 was not rechecked.
- Replace faulted disk `ZAD8KXQN` before another disk in that pool fails.
- Do not reboot CT151 outside the Monday Postgres procedure.

### Links / Commands
- Zammad: https://support.cloudigan.net
- Brand apply: `ansible/zammad-brand/apply.sh` on CT186
