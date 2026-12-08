---
date: 2026-12-08
purpose: Scratchpad for today's discoveries (promote on /checkpoint)
---

## Today

### Focus
- RLH University is off the homelab. Public DNS is the remaining step.

### Discoveries / Notes
- CT203 was on prox3 and CT204 was on prox1. The offboard script destroyed only CT203, then failed the database drop on CT131's local socket.
- `rlh_university` and its role were dropped on the VIP `10.92.3.23`.
- HAProxy on CT136 and CT139, NPM, Technitium, NetBox, Kuma, and the NFS file copies are gone.
- A scan of `/etc` on the other running guests found no remaining RLH config.

### Decisions to Promote
- None. This was an offboard, not a new policy.

### Blockers / Risks
- `university.cloudigan.net` is still a public CNAME to `cloudigan.net`. Wait for yes before deleting it. Do not change the apex or `www`.
- The Wix API key cannot read the zone (`DOMAINS.READ_DNS_ZONES` denied). The record was read with public DNS.
- The blue-green MCP process still has `rlh-university` until Cloudy-Work `server.js` is committed and the process restarts.

### Links / Commands
- `scripts/ops/offboard-app.sh`
- `documentation/CLOUDIGAN-LAB-MANAGEMENT.md`
