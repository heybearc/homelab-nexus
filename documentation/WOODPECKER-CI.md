# Woodpecker CI lab (INF-CI-001)

**Status:** Implementation prepared. Guests, DNS, NPM, TLS, and GitHub access are held for review.  
**Date:** 2026-12-28  
**Repo:** `heybearc/homelab-nexus`  
**Public UI:** `https://ci.cloudigan.net`

This is a standalone lab service. It is not enrolled with `enroll-production.yml`. Fleet GitHub Actions stay disabled. qa-01 CT115 stays with the QA agent.

## Placement (verified 2026-12-28, not applied)

| Guest | ID | Address | Node | Storage | Size |
|---|---|---|---|---|---|
| `woodpecker-01` controller LXC | CT213 | `10.92.3.88` | prox2 | `truenas-zvol` | 2c / 4 GB / 32 GB |
| `ci-01` isolated worker VM | VM214 | `10.92.3.89` | prox3 | `truenas-proxmox` | 4c / 8 GB / 64 GB |

Ubuntu 26.04. Woodpecker `v3.21.0`. Controller Postgres is local `postgres:17.12-bookworm`, not the shared cluster.

VMIDs 213 and 214 were free. NetBox had no records for `.88` or `.89`. Technitium, public DNS, and NPM had no `ci.cloudigan.net` host.

## Routing plan (held)

| Interface | FQDN / address | Path | Exposure |
|---|---|---|---|
| Woodpecker UI | `https://ci.cloudigan.net` | Public/split DNS → NPM `10.92.3.3` → `10.92.3.88:8000` | HTTPS, GitHub OAuth, `WOODPECKER_OPEN=false` |
| OAuth callback | `https://ci.cloudigan.net/authorize` | Same NPM host | GitHub OAuth2 app, not a GitHub App |
| Webhook | `https://ci.cloudigan.net/api/hook` | Same NPM host | Public to GitHub; Woodpecker verifies the forge signature |
| Controller hostname | `woodpecker-01.cloudigan.net` | Technitium A `10.92.3.88` | Lab only |
| Worker hostname | `ci-01.cloudigan.net` | Technitium A `10.92.3.89` | Lab only, no NPM |
| gRPC | `10.92.3.88:9000` | Worker `10.92.3.89` only | Not on NPM |
| Database | controller Docker network | unpublished | Not on NPM |
| Agent health | `127.0.0.1:3000` on `ci-01` | loopback | Not on NPM |

Split DNS: Technitium `ci.cloudigan.net` → `10.92.3.3`.  
Public DNS: Wix A `ci.cloudigan.net` → `174.104.207.3`.  
TLS: NPM Let's Encrypt on the existing edge.

## Security holds

- Do not create guests until placement is approved.
- Do not change Technitium, Wix DNS, NPM, or firewall until the routing plan is approved.
- Do not create a GitHub OAuth app or webhook until identity review.
- Worker has no deploy credentials, kubeconfig, or app `.env` files.
- Unexpected guest SSH keys fail closed and stay in place. Apply does not delete `/root/.ssh/id_rsa` or other key files, and it does not print key material.
- Remote writes bind CT213 and VM214 to Proxmox config, guest-agent address, and the guest SSH host public key. Existing guests are bound before package, key, or cloud-init writes. Reruns use the same evidence. `StrictHostKeyChecking=accept-new` is not used.
- Controller `authorized_keys` is preserved. Apply adds only `homelab_root.pub` when it is missing and refuses unexpected public keys before writes. Worker first boot uses that same intended public key, not prox3 `authorized_keys`.
- Worker first boot uses a per-VM NoCloud seed ISO on `local` ISO storage. prox3 `local` content is `iso,vztmpl,backup`, so snippets are not used and host storage settings stay unchanged. Generated Proxmox cloud-init is not used because the Ubuntu 26.04 cloud image does not include `qemu-guest-agent`. Apply puts only the intended lab public key on root, locks the default `ubuntu` user, leaves unexpected key files in place, verifies the seed ISO and its root `0600` ownership with `stat -c %U:%G:%a`, then waits for QGA. Unexpected root or ubuntu keys fail closed.
- `WOODPECKER_GITHUB` stays false until OAuth client values exist in `ansible/secrets/woodpecker.env`.
- Private provision copies compose files and leaves the controller and worker stopped. After `docker compose create && docker compose stop`, Docker is restarted and the stacks must still be stopped. Woodpecker 3.21 exits with `forge not configured` when GitHub is off, and `restart: unless-stopped` would otherwise loop.
- Do not add Woodpecker pipelines to fleet app repos while CI-off remains in force.

## Image provenance

Pinned index digests, verified 2026-12-28:

- server `woodpeckerci/woodpecker-server:v3.21.0@sha256:54000bd06b022dcac0b8fd987072c43766ed10b7643cf25ad9ff70af51196f08` reports `3.21.0`
- agent `woodpeckerci/woodpecker-agent:v3.21.0@sha256:9cf65859a977c20b44f27d4a1d69a5d1fcb2dfae21d2f6a08711f2b3cfac4e72`

The official agent image is built from `v3.21.0` commit `ba33b167d0`. Its Makefile sets `VERSION=next-<sha10>` when `CI_COMMIT_TAG` is empty, so the agent binary reports `next-ba33b167d0`. That string is the pinned image, not a different release.

The planned worker backend is Docker: `WOODPECKER_BACKEND=docker` plus `/var/run/docker.sock` on dedicated VM `ci-01`. The 2026-12-28 controller rehearsal extracted the pinned agent binary, left the host Docker socket unmounted, and set `WOODPECKER_BACKEND=local`. That proved controller dispatch. It did not prove the planned Docker backend.

Docker-backend dispatch needs a Docker daemon. A nested daemon without the host socket requires privileged DinD, which this review will not use. Verify controller dispatch on `ci-01` after the worker exists, with the agent talking only to that VM's Docker socket.

## First apply (held)

This is the private provisioning path. It does not publish `https://ci.cloudigan.net`.

```bash
cd ansible
# source the original lab .env; do not copy secrets into this clone
ansible-playbook playbooks/check-woodpecker.yml
ansible-playbook playbooks/deploy-woodpecker.yml --check --diff
ansible-playbook playbooks/deploy-woodpecker.yml -e woodpecker_provision=true
```

Leave `woodpecker_publish_edge`, `woodpecker_github_oauth`, and `woodpecker_enroll_monitoring` false.

Expected result:

- CT213 `woodpecker-01` on prox2 and VM214 `ci-01` on prox3 exist, or a rerun reuses those owned guests
- conflicting IDs or names fail closed
- IP and SSH identity match Proxmox evidence before remote writes, including reruns
- unexpected guest SSH keys fail closed and are preserved
- existing `authorized_keys` stay in place; apply does not `pct push` over that file
- worker cloud-init and the intended homelab public key are attached before QGA wait
- compose files are present; `woodpecker-server`, `woodpecker-postgres`, and `woodpecker-agent` stay stopped across Docker restart
- no restart loop, no public DNS, no NPM host, no GitHub OAuth app
- qa-01 CT115 and DevAscent CT211/CT212 stay untouched

Rerun is allowed only when CT213 is already `woodpecker-01` LXC on prox2 and VM214 is already `ci-01` QEMU on prox3.

## Verification after first apply

- `pct config 213` hostname `woodpecker-01`, IP `10.92.3.88`
- `qm config 214` name `ci-01`, IP `10.92.3.89`
- controller and worker: `docker ps` shows no Woodpecker containers; `docker ps -a` shows Created or Exited, not Restarting, including after Docker restart
- guest SSH directories contain only expected public files; unexpected keys remain and fail the apply
- `dig +short ci.cloudigan.net A @1.1.1.1` is empty
- Technitium and NPM have no `ci.cloudigan.net` host
- CT115, CT211, and CT212 remain running

## Rollback before first backup

Destroy CT213 and VM214, remove the NetBox rows, and leave DNS/NPM untouched. Do not touch CT115 or DevAscent.

## Playbooks

```bash
cd ansible
# source the original lab .env; do not copy secrets into this clone
ansible-playbook playbooks/check-woodpecker.yml
ansible-playbook playbooks/validate-woodpecker.yml
ansible-playbook playbooks/deploy-woodpecker.yml --check --diff
```

Playbooks load `ansible/group_vars/current_stable.yml` and keep Ubuntu 26.04 / Node 26.15.1 aligned with those pins.

`validate-woodpecker.yml` is non-mutating. It exercises includes, dummy secret rendering, VM vs CT inventory, PBS datastore `homelab`, pinned image digests, Docker port plans, fail-closed identity, idempotent fixtures, and mock rollback. It never sets `woodpecker_provision`.

Apply flags, all default false:

- `woodpecker_provision`
- `woodpecker_publish_edge`
- `woodpecker_github_oauth`
- `woodpecker_enroll_monitoring`

## Backups, restore, patching, monitoring, rollback

- PBS daily snapshot jobs for CT213 and VM214 after provision. Retention `keep-daily=7,keep-weekly=4,keep-monthly=3,keep-yearly=1`, lockwait 720. Planned guest disks are 96 GiB.
- Restore: PBS restore to the same VMID, then `docker compose up -d` in `/opt/woodpecker` and `/opt/woodpecker-agent`.
- Patching: Tuesday business ring after enrollment. Ubuntu `apt-get update && apt-get upgrade`. Image bumps stay pinned.
- Monitoring: node_exporter on both guests; Uptime Kuma watches `https://ci.cloudigan.net` only.
- Rollback before first backup: destroy CT213 and VM214, remove NetBox rows, leave DNS/NPM untouched if they were never published.
- Rollback after publish: disable the NPM host, remove Technitium and Wix `ci.cloudigan.net`, then destroy the guests.
- First apply does not publish DNS or NPM, so rollback stays on the pre-backup path.

## Smoke pipeline

`ansible/playbooks/files/woodpecker-smoke/.woodpecker.yml` is a synthetic pipeline: digest-pinned Postgres and Mailpit services, bounded SQL readiness, captured synthetic email, Playwright browser assertion, SHA check, sanitized artifact, and cleanup. `.woodpecker-fail.yml` is the deliberate failing run. Lab fixture runner: `scripts/ops/run-woodpecker-smoke-fixture.sh`. It is not attached to DevAscent or any other app. Image digests are pinned in `ansible/group_vars/woodpecker_deploy.yml`.

## Advisory DevAscent

See `documentation/WOODPECKER-DEVASCENT-ADVISORY.md`. No DevAscent repo or guest changes.
