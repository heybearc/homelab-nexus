# Cloudigan Lab Management

**Name:** Cloudigan Lab Management  
**What it is:** The production list for apps that run on this homelab. An enrolled app is production. The agent owns the activities below for every enrolled app.  
**Updated:** 2026-12-02  
**Canonical:** Cloudy-Work `_cloudy-ops/policy/cloudigan-lab-management.md`. This file is the homelab copy. Keep the enrolled table and the status table the same in both.

This is not a Leantime project. Client time for RL Hill Management stays on Leantime project 37, RLHill Work.

## What is production

Production is every guest that serves this homelab. A blue-green pair is one shape. A single container, a VM, and a Proxmox host are the others. `enroll-production.yml` is only for a live and standby pair. It requires `bg_blue` and `bg_green`.

Leave off the plan: TIP Generator (CT190, CT191, Level B archive, offboard pending), chapter-hub-dev (CT119), and qa-01 (CT115). CT101 is the stopped QuantShift bot standby. It is not scraped, so the watchdog does not start it.

| System | Guest | Where | Ring |
|---|---|---|---|
| TheoShift | CT134 / CT132 | prox2 / prox3 | Sunday standby, then promote |
| FactorPoint | CT185 / CT187 | prox3 / prox1 | Sunday standby, then promote |
| Chapter Hub | CT193 / CT194 | prox3 / prox1 | Sunday standby, then promote |
| Cloudigan API | CT181 / CT182 | prox3 / prox1 | Sunday standby, then promote |
| Cloudigan Mail | CT196 / CT197 | prox3 / prox1 | Sunday standby, then promote |
| Quote Builder | CT200 / CT201 | prox3 / prox1 | Sunday standby, then promote |
| RLH University | CT203 / CT204 | prox3 / prox1 | Sunday standby, then promote |
| LDC Tools | CT133 / CT135 | prox3 / prox2 | Tuesday apps group |
| QuantShift web | CT137 / CT138 | prox3 / prox2 | Tuesday apps group |
| QuantShift bot | CT100 running, CT101 stopped | prox2 | Tuesday apps group |
| Documenso | CT205 | prox2 | Tuesday business group |
| Leantime | CT206 | prox2 | Tuesday business group |
| ERPNext | CT207 | prox2 | Tuesday business group |
| HAProxy | CT136 / CT139 | prox3 / prox1 | Friday ring 2 |
| Postgres primary | CT131 | prox2 | Monday 21:00 |
| Postgres replica | CT151 | prox3 | Friday ring 2 |
| Vaultwarden | CT171 / CT172 | prox3 / prox1 | Friday ring 2 |
| Edge | AdGuard CT140, Technitium CT145, NPM CT121, Omada CT142 | | Tuesday edge group |
| Data and automation | Redis CT192, Ansible CT183, monitoring CT150, n8n CT188 | | Tuesday |
| Business | NetBox CT141, Uptime Kuma CT153, LibreNMS CT152, Zammad CT186, Ops Hub CT202 | | Tuesday business group |
| Media and GPU | Readarr, Radarr, Sonarr, SABnzbd, Calibre-Web, Plex CT128, Jellyfin CT122, Scrypted CT180 | | Tuesday |
| PBS | VM110 | prox3 | Friday 19:30 qemu. OS disk backs up to `truenas-backups`, not to itself |
| Windows | VM105 justin-win11, VM106 cloudy-renvis01, VM107 cory-win, VM108 dc-01 | | Friday 19:30 qemu. The agent is checked. Windows Update is not applied by this cron |
| Proxmox | prox1, prox2, prox3 | | prox2 Wednesday, prox3 Thursday, prox1 Saturday. A node that holds the Postgres primary is skipped |
| TrueNAS | `10.92.0.3` | | Saturday check only. The cron does not reboot it |

## How an app gets on the plan

The user says the app is production, or says to put it on Cloudigan Lab Management. Add the app vars, then run the enroll playbook. Do not wait for a second confirmation.

```bash
cd ansible && ansible-playbook playbooks/enroll-production.yml \
  -e @group_vars/<app>_deploy.yml
```

`deploy-bluegreen-app.yml` calls the same playbook after it creates the two containers. The playbook carries this checklist. It does not switch traffic. A database password, when the app has one, is read from `ansible/secrets/<app-id>-db-password` and is not committed.

## Enrolled

| App | Live | Standby | Public URL | Enrolled |
|---|---|---|---|---|
| FactorPoint (`factorpoint`) | CT185 `10.92.3.183` prox3 | CT187 `10.92.3.187` prox1 | https://factorpoint.io | 2026-11-30 |
| The RLH University (`rlh-university`) | CT203 `10.92.3.102` prox3 | CT204 `10.92.3.103` prox1 | https://university.cloudigan.net | 2026-11-27 |
| Documenso (`documenso`) | CT205 `10.92.3.5` prox2 | none | https://sign.cloudigan.net | 2026-12-01 |
| Leantime (`leantime`) | CT206 `10.92.3.84` prox2 | none | https://work.cloudigan.net | 2026-12-01 |
| ERPNext (`erpnext`) | CT207 `10.92.3.86` prox2 | none | https://erp.cloudigan.net | 2026-12-02 |

RLH listens on port 3001. Health path is `/`. Database `rlh_university` is on the Postgres VIP `10.92.3.23`. Root disks are `truenas-zvol` (16G). Repo `https://github.com/heybearc/rlh-university`. Local `~/Projects/rlh-university`. APP-MAP has the container record.

Documenso listens on port 3000. Database `documenso` is on the Postgres VIP. Vars file `ansible/group_vars/documenso_deploy.yml` still says node prox1. The running container is on prox2. Leantime listens on port 8080 and uses MySQL inside CT206, not the shared Postgres VIP. Image pin `leantime/leantime:3.17.0`. Vars file `ansible/group_vars/leantime_deploy.yml`.

## Checklist

Do these for each enrolled app. Order is the order to work them. Skip an item only when the evidence shows it already exists.

1. **Identity.** APP-MAP section: live, standby, port, domain, database, disk, repo. Blue-green MCP app id matches the repo.
2. **Edge.** Technitium name, NPM host, Let's Encrypt cert, HAProxy ACL and backends on CT136 and CT139. Read the live color from HAProxy at check time. It changes on every traffic switch. Both container IDs stay in the enrolled table.
3. **Data.** Database on the shared Postgres VIP. App role is not a superuser. The database is inside the Postgres backup of CT131. App secrets stay out of git.
4. **Guest backup.** The enroll playbook writes a PBS job on storage `pbs`, datastore `homelab` (`10.92.3.35`), and starts the backup when no snapshot exists. A job is not done until that snapshot is in the datastore. Do not delete the old NFS copies on `truenas-backups` until that snapshot exists. No OS hop before it exists.
5. **Boot.** `onboot=1` on live and standby. The enroll playbook sets this.
6. **Metrics.** `monitoring/apps-registry.yaml` tier `production`, both instances, and an `uptime` URL for the public name. `node_exporter` and `promtail` on each container. Run `scripts/monitoring/sync-monitoring-stack.sh`. Confirm both targets are up on CT150.
7. **Uptime.** Public URL is a monitor on Uptime Kuma CT153. Sync from the registry `uptime` block.
8. **Patch ring.** `scripts/ops/patch-cadence.sh` `PAIRS` line: `app|acl|blue_ct|green_ct|port|health_path`. The same app is on the SSH allow-list for `promote <app>`. Sunday `patch-standby` may patch the standby. It does not switch traffic.
9. **Alerts.** ContainerDown and the public check already flow Alertmanager → n8n → Zammad, then Leantime project 40. No separate inbox.
10. **Release path.** Standby deploys through `deploy_to_standby`. Live switches only when the user asks.

## FactorPoint status (2026-11-30)

Live is blue. HAProxy `use_backend` for `is_factorpoint` is `factorpoint_blue`. Traffic was not switched.

| Item | State |
|---|---|
| 1 Identity | Done. APP-MAP MCP id `factorpoint`. Deployed repo `https://github.com/heybearc/factorpoint-app.git` at `/opt/factorpoint`, branch `main`. |
| 2 Edge | Done. Public `https://factorpoint.io` returned 307 from OpenResty. Existing HAProxy backends `factorpoint_blue` and `factorpoint_green` were left in place on CT136 and CT139. Public DNS stays outside Technitium. |
| 3 Data | Done. Database `factorpoint` on `10.92.3.23`, role `factorpoint_user` (`rolsuper=false`, `rolcreatedb=true`, `rolcreaterole=false`). Password stays in the container `.env`. |
| 4 Guest backup | Jobs `9fce7a8a-0aba-45a4-8155-ae3d23e9de10` (CT185) and `d3679c4e-6406-4785-9141-0fe8c814b1de` (CT187) target PBS. CT187 snapshot `2026-11-30T06:17:49Z`. CT185's `snapshot-delete` lock was cleared on 2026-11-30 and the stuck `vzdump` snapshot was removed. Newest CT185 snapshot remains `2026-11-28T05:13:30Z` until the next daily job. |
| 5 Boot | Done. `onboot=1` on CT185 and CT187. Root disks are `truenas-zvol`. |
| 6 Metrics | Done. Registry tier `production`. `node_exporter` returned 200 on both guests. Promtail on CT185 was missing its binary after the 2026-11-21 OS hop; it is active again. CT150 shows `factorpoint-blue` and `factorpoint-green` up. |
| 7 Uptime | Done. Uptime Kuma already had `FactorPoint Production (Public)` for `https://factorpoint.io`. No second monitor was added. |
| 8 Patch ring | Done. `factorpoint\|is_factorpoint\|185\|187\|3001\|/` is in `PAIRS` and the promote allow-list. `/usr/local/sbin/patch-cadence.sh` on prox1 includes `factorpoint`. |
| 9 Alerts | Public 307 is an accepted code. ContainerDown uses the node exporter targets, which are up. |
| 10 Release path | Registered for `deploy_to_standby`. Both nodes were healthy at enrollment. The last standby deploy, 2026-11-21, failed after the build because PM2 on blue had no process named `factorpoint`. |

## RLH status (2026-11-27)

| Item | State |
|---|---|
| 1 Identity | Done. APP-MAP and MCP id `rlh-university`. |
| 2 Edge | Names, NPM, and the cert exist. On 2026-11-27 the public URL returned 503 from OpenResty. HAProxy `use_backend rlh-university-green` is the public rule. Neither container is listening on 3001. |
| 3 Data | Done. `rlh_university` is not a superuser (`rolsuper=false`, `rolcreatedb=false`, `rolcreaterole=false`). Password stays in the gitignored secret and the container `.env`. |
| 4 Guest backup | Jobs for CT203 and CT204 now target PBS. Neither guest is in the datastore yet, so the NFS file copies from 2026-11-27 stay: `file-backups/rlh-university-blue-203-2026-11-27.tar.zst` (735M) and `rlh-university-green-204-2026-11-27.tar.zst` (738M). |
| 5 Boot | Done. `onboot=1` on CT203 and CT204. |
| 6 Metrics | Done. Registry has the public URL. `node_exporter` and `promtail` were already active. After sync, CT150 shows both `10.92.3.102` and `10.92.3.103` up. |
| 7 Uptime | Done. Uptime Kuma monitor `RLH University (Public)` for `https://university.cloudigan.net`. Service restarted. |
| 8 Patch ring | Done. `rlh-university\|is_rlh_university\|203\|204\|3001\|/` is in `PAIRS` and the promote allow-list, including `/usr/local/sbin/patch-cadence.sh` on prox1. |
| 9 Alerts | Kuma will see the 503. Node exporter stays up while the app process is down, so ContainerDown does not cover that. |
| 10 Release path | Registered for `deploy_to_standby`. The containers have the source tree and `.env`, and no `node_modules` or `.next` build. Blue has no `node` binary. Green has Node 20.19.2. Nothing is listening on 3001. |

## Documenso status (2026-12-01)

Single guest. `enroll-production.yml` does not apply.

| Item | State |
|---|---|
| 1 Identity | Vars file says prox2. APP-MAP section `Documenso (CT205 @ 10.92.3.5)`. |
| 2 Edge | NPM has `sign.cloudigan.net`. No HAProxy pair. |
| 3 Data | Database `documenso` is on the Postgres VIP. Role privileges were not rechecked. |
| 4 Guest backup | Daily PBS job. `vzdump 205` finished TASK OK at 2026-12-01 08:16:40. |
| 5 Boot | Not rechecked this pass. |
| 6 Metrics | `node_exporter` on `10.92.3.5:9100` is up. Promtail is active and tailing syslog and Docker logs to Loki `10.92.3.2:3100`. |
| 7 Uptime | Kuma monitor `Documenso (Public)`. |
| 8 Patch ring | Tuesday business group, with CT141, CT153, CT152, CT186, and CT202. |
| 9 Alerts | Host metrics and the public URL are in the critical and warning routes. |
| 10 Release path | Not a blue-green app. |

## Leantime status (2026-12-01)

Single guest. `enroll-production.yml` does not apply. This file is still not a Leantime project for client time.

| Item | State |
|---|---|
| 1 Identity | Vars file says prox2, `10.92.3.84`. APP-MAP section `Leantime (CT206 @ 10.92.3.84)`. |
| 2 Edge | NPM has `work.cloudigan.net`. No HAProxy pair. |
| 3 Data | MySQL 8.4 runs in CT206. The guest PBS job is the database backup. |
| 4 Guest backup | Daily PBS job. `vzdump 206` finished TASK OK at 2026-12-01 08:10:55. |
| 5 Boot | Not rechecked this pass. |
| 6 Metrics | `node_exporter` on `10.92.3.84:9100` is up. Promtail is active and tailing syslog and Docker logs to Loki `10.92.3.2:3100`. |
| 7 Uptime | Kuma monitor `Leantime (Public)`. |
| 8 Patch ring | Tuesday business group. The pinned image is not an apt upgrade. Monday `check` names a newer image and does not pull it. |
| 9 Alerts | Host metrics and the public URL are in the critical and warning routes. |
| 10 Release path | Not a blue-green app. |

## ERPNext status (2026-12-02)

Single guest. `enroll-production.yml` does not apply. MariaDB stays inside CT207. It does not use the Postgres VIP.

| Item | State |
|---|---|
| 1 Identity | Done. APP-MAP section `ERPNext (CT207 @ 10.92.3.86)`. |
| 2 Edge | Done. Public `https://erp.cloudigan.net/login` returned 200. NPM proxies to `10.92.3.86:8080`. Technitium A is `10.92.3.3`. Public alias is a CNAME to `cloudigan.net`. No HAProxy pair. |
| 3 Data | MariaDB 11.8 and Redis run in CT207. Site `erp.cloudigan.net` has Frappe 15.128.0 and ERPNext 15.127.0. Passwords stay in `ansible/secrets/erpnext.env`. |
| 4 Guest backup | Daily PBS job. First `vzdump 207` finished TASK OK at 2026-12-02 16:08:14. A MariaDB dump is scheduled at 1:20 on prox2. |
| 5 Boot | Done. `onboot=1`. Root disk is `truenas-zvol`, 48G. |
| 6 Metrics | `node_exporter` and Promtail are active. Registry target `10.92.3.86:9100` was synced to CT150. |
| 7 Uptime | Kuma monitor `ERPNext (Public)` for `https://erp.cloudigan.net/login`. |
| 8 Patch ring | Tuesday business group, including `/usr/local/sbin/patch-cadence.sh` on prox1. |
| 9 Alerts | Host metrics and the public URL use the existing critical and warning routes. |
| 10 Release path | Not a blue-green app. |

## Out of scope

Product features, homepage copy, and the first release slice belong to `~/Projects/rlh-university` and `_cloudy-ops/handoffs/rlh-university.md`. This plan keeps the app running. It does not build the product.
