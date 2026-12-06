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
