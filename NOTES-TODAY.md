---
date: 2026-12-17
purpose: Scratchpad for today's discoveries (promote on /checkpoint)
---

## Today

### Focus
- `help@cloudigan.com` is the Zammad helpdesk mailbox. `support@cloudigan.com` stays the 8x8 admin mailbox.

### Discoveries / Notes
- Alert mail failed because Postfix on CT150 had an empty `relayhost` and delivered to the public address of cloudigan.com. `relayhost` is now `[127.0.0.1]:2525`, which posts to mail.cloudigan.net. Live on the container only. D-HOMELAB-022 already required this path.
- Zammad Microsoft login failed because the container saw HTTPS as HTTP and did not trust the Docker proxy. `NGINX_SERVER_SCHEME=https` and `RAILS_TRUSTED_PROXIES` now includes `172.18.0.0/16`. A login POST redirects to Microsoft. Live in `/opt/zammad/.env` on CT186.
- CT187 and CT134 were down after pre-start hook 255. Manual start worked. Traffic was not switched.
- Spectrum's first hop was the slow internet. The homelab gateway was not the cause.

### Decisions to Promote
- None. Outbound mail already follows D-HOMELAB-022. Zammad now fetches and sends as `help@cloudigan.com`.

### Blockers / Risks
- 8x8 admin mail stays on `support@cloudigan.com`. Zammad no longer fetches that mailbox.
- `university.cloudigan.net` is still a public CNAME. Wait for yes before deleting it.
- CT150 `relayhost` and the Zammad `.env` change are not in git.

### Links / Commands
- `scripts/monitoring/alertmanager-email-relay.js`
- CT186 `/opt/zammad/.env`
- qa-01 `/opt/tests/shared/detect-standby.sh` now resolves `chapter-hub` to blue-hub and green-hub. The repo copy is `.cloudy-work/_cloudy-ops/scripts/qa-01-shared/detect-standby.sh`.
- Shipped 2026-12-17: Cloudigan Mail v1.0.3 LIVE blue, Cloudigan API v1.3.5 LIVE blue, Chapter Hub v0.29.5 LIVE green. Both colors match. n8n workflows do not name the helpdesk address.
- D-HOMELAB-031 records the mailbox split.
