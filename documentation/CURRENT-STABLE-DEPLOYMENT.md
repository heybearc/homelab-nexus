# Current stable deployment

**Updated:** 2026-12-25  
**Status:** Active  
**Decision:** D-HOMELAB-040  
**Pins:** `ansible/group_vars/current_stable.yml`

Every new container, VM guest OS, runtime, and package installed by Ansible onboarding or deployment uses the current stable release of that component.

## Rule

1. Look up the current stable release at deploy time.
2. Install that release. Do not reuse an older template, Node major, or image tag because a previous playbook used it.
3. After the guest exists, run `apt-get update` and `apt-get upgrade` so the new guest starts on current packages.
4. Pin the chosen versions in the deploy vars. Do not use `@latest`, `latest` Docker tags, canary, beta, or RC builds.
5. A newer major is allowed when it is the current stable or Active LTS release. Pre-release and Current-only Node majors stay out.

## Current pins (2026-12-25)

| Component | Current stable | Notes |
|---|---|---|
| Ubuntu LXC | 26.04 LTS (`ubuntu-26.04-standard_26.04-1_amd64`) | Default for new Ubuntu guests |
| Debian LXC | 13 `trixie` (`debian-13-standard_13.6-1`) | Default for new Debian guests |
| Node.js | 26.15.1 Active LTS | Official tarball or NodeSource 26.x |
| NVIDIA GPU driver | 620.70.10 | RTX 2080 SUPER on prox1. Newest production package in the Debian 13 CUDA repo. Unix production .run is 620.85.02 |
| Proxmox VE | 9.x current | Hosts stay on the 9 series |

Refresh `ansible/group_vars/current_stable.yml` when these pins move.

## Ansible

New and existing deploy playbooks load `current_stable.yml` and use those templates and the Node pin. A playbook that still names Ubuntu 22.04, Ubuntu 24.04, Debian 12, or Node 20 is out of date and must be updated before the next deploy.

## Out of scope

- Application dependency policy in Cloudy-Work still forbids unattended `@latest` and pre-release packages.
- An existing guest is not rebuilt just because a newer template exists. OS hops stay on the fleet upgrade plan.
- Postgres stays on the approved cluster version until a dedicated upgrade window.
