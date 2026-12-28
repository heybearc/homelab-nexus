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
- `WOODPECKER_GITHUB` stays false until OAuth client values exist in `ansible/secrets/woodpecker.env`.
- Do not add Woodpecker pipelines to fleet app repos while CI-off remains in force.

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

## Smoke pipeline

`ansible/playbooks/files/woodpecker-smoke/.woodpecker.yml` is a synthetic pipeline: digest-pinned Postgres and Mailpit services, bounded SQL readiness, captured synthetic email, Playwright browser assertion, SHA check, sanitized artifact, and cleanup. `.woodpecker-fail.yml` is the deliberate failing run. Lab fixture runner: `scripts/ops/run-woodpecker-smoke-fixture.sh`. It is not attached to DevAscent or any other app. Image digests are pinned in `ansible/group_vars/woodpecker_deploy.yml`.

## Advisory DevAscent

See `documentation/WOODPECKER-DEVASCENT-ADVISORY.md`. No DevAscent repo or guest changes.
