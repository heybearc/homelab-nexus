---
date: 2026-12-19
purpose: Scratchpad for today's discoveries (promote on /checkpoint)
---

## Today

### Focus
- Confirm last night's midnight backups, then replace the faulted prox1 disk.

### Discoveries / Notes
- Chatwoot CT208 is HA resource `ct:208` with comment `singleton HA`. PBS lockwait is 720. First Postgres dump is `chatwoot-20261218-172340.sql.gz`.
- Chatwoot Community Edition login is email or Google. Microsoft SAML needs Enterprise. Admin sign-in as `cory@cloudigan.com` succeeded.
- Chatwoot sets `SAFE_FETCH_ALLOW_PRIVATE_NETWORK=true` so webhooks can reach `quotes.cloudigan.net` at NPM `10.92.3.3`.
- Quote Builder webhook work stays on the `cloudigan-quote-builder` handoff. Public site chat stays on the Zammad widget.
- Chatwoot at https://chat.cloudigan.net now uses Cloudigan branding: logo, Login to Cloudigan, navy `#103e63`, blue-deep `#1d6baa`, favicon, and widget title Cloudigan IT.
- Brand files live in `ansible/chatwoot-brand/`. The Chatwoot playbook copies them onto CT208 and reapplies installation config. Shipped `1f116fa`.
- Chatwoot Community Edition still shows the Powered by Chatwoot widget line. Removing it needs a paid plan.

### Decisions to Promote
- 

### Blockers / Risks
- Confirm CT172, CT194, and CT197 after last night's midnight backup run.
- Replace faulted disk `ZAD8KXQN` before another disk in that pool fails.
- Do not reboot CT151 outside the Monday Postgres procedure.

### Links / Commands
- PBS snapshots from 2026-12-18: CT194 `2026-12-18T18:14:01Z`, CT172 `2026-12-18T18:19:11Z`, CT197 `2026-12-18T18:25:00Z`, CT208 `2026-12-18T21:48:51Z`
