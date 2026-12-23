# Offboard an app

Remove one homelab app completely. Invoke as `/offboard <app-id>`.

GitHub keeps the code. A PBS snapshot is kept only when the guest itself may need to be restored. Pass `--keep-backup` in that case.

## Run

From the homelab-nexus repo root, dry-run first. Read the inventory. Then apply:

```bash
./scripts/ops/offboard-app.sh <app-id> --fqdn <published-name> --database <db-or-omit>
./scripts/ops/offboard-app.sh <app-id> --fqdn <published-name> --database <db-or-omit> --apply
```

`<app-id>` is the `id` in `monitoring/apps-registry.yaml`. If that entry is already gone, pass every `--ctid` and `--fqdn` still known. Last-known IPs are recovered from APP-MAP and Ansible group vars when the containers are already gone. Add `--ip` if a leftover address is still missing. Add `--fqdn` once per published name. Add `--database` only when the app has its own database on the Postgres VIP. `--db-user` defaults to the database name.

`--keep-backup` keeps the newest PBS snapshot of each container and deletes the older ones. Without it, the jobs and every snapshot for those container IDs are deleted.

## What the dry-run must list

The dry-run talks to the live systems and prints every match. Do not apply until that list is complete.

- every registry instance: CT id, hostname, IP, node, present or already gone
- Technitium records whose name matches the app id, an instance hostname, a passed FQDN, or whose address is an app IP
- NPM proxy hosts for those names, or whose forward host is an app IP
- HAProxy ACL, backend, and `use_backend` lines on live and standby, plus `/var/lib/haproxy/<app-id>-deployment-state.json`
- Uptime Kuma monitors for those names, URLs, or IPs
- NetBox VMs and IPs
- PBS jobs and snapshots for those CT ids
- the dedicated database and role, when `--database` is set
- operational maps that still name the app: registry, APP-MAP, SSH config, blue-green apps JSON, blue-green MCP, qa-01 standby detect, patch cadence
- public DNS records for the discovered names, on Wix or Cloudflare

A name that only shares a short prefix is not enough. `rlh-learning.cloudigan.net` is in scope for `rlh-university` when its NPM backend is the old app IP.

## What `--apply` removes

- Technitium A and CNAME records for the discovered names
- those NPM proxy hosts, their nginx files, and a certificate used only by that host
- HAProxy lines and the deployment-state file on CT136 and CT139, after `haproxy -c`
- Uptime Kuma monitors
- NetBox VMs, interfaces, and IPs
- public DNS records for the discovered names. Leave the zone apex and `www`
- PBS jobs that contain only those CT ids, then the snapshots, unless `--keep-backup`
- leftover `vzdump-lxc-<ctid>` files on `truenas-backups`
- Proxmox snapshots, then every container in the pair and its disk
- the named Postgres database and role on the writable primary
- the registry entry, then a monitoring sync
- the operational map entries listed above

## After `--apply`

The script inventories again. It fails if a container, Technitium record, NPM host, HAProxy line, Kuma monitor, PBS snapshot, database, or public record is still present.

Then:

1. Search the other guests for a live config that still calls the app. Backup copies can go. Do not change a live login that points somewhere else.
2. Say what is left in old docs. Do not rewrite history files unless they are an operational map.
3. Move the local clone from `~/Projects/<app-id>` to `~/Projects/archive/<app-id>` if it is still in Projects.

## Do not

- Drop a shared database.
- Delete a certificate that another proxy host still uses.
- Destroy a container that is not in the inventory.
- Change the public apex or `www`.
- Delete PBS snapshots when `--keep-backup` was requested, except older copies of the same CT.
