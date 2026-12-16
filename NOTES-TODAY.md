---
date: 2026-12-16
purpose: Scratchpad for today's discoveries (promote on /checkpoint)
---

## Today

### Focus
- `support@cloudigan.com` is both the Zammad inbox and the 8x8 admin account.

### Discoveries / Notes
- Alert mail failed because Postfix on CT150 had an empty `relayhost` and delivered to the public address of cloudigan.com. `relayhost` is now `[127.0.0.1]:2525`, which posts to mail.cloudigan.net. Live on the container only. D-HOMELAB-022 already required this path.
- Zammad Microsoft login failed because the container saw HTTPS as HTTP and did not trust the Docker proxy. `NGINX_SERVER_SCHEME=https` and `RAILS_TRUSTED_PROXIES` now includes `172.18.0.0/16`. A login POST redirects to Microsoft. Live in `/opt/zammad/.env` on CT186.
- CT187 and CT134 were down after pre-start hook 255. Manual start worked. Traffic was not switched.
- Spectrum's first hop was the slow internet. The homelab gateway was not the cause.

### Decisions to Promote
- None. Outbound mail already follows D-HOMELAB-022. The mailbox split is not decided yet.

### Blockers / Risks
- `support@cloudigan.com` still opens a Zammad ticket for every message, including 8x8 admin mail.
- `university.cloudigan.net` is still a public CNAME. Wait for yes before deleting it.
- CT150 `relayhost` and the Zammad `.env` change are not in git.

### Links / Commands
- `scripts/monitoring/alertmanager-email-relay.js`
- CT186 `/opt/zammad/.env`
