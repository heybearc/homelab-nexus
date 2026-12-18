# Handoff: Chatwoot install

**Status:** pending
**Priority:** medium
**Created:** 2026-12-18
**Updated:** 2026-12-18
**Source:** cloudigan-www chat session, 2026-12-18

## Objective

Install self-hosted Chatwoot Community Edition as a single LXC, publish it at https://chat.cloudigan.net, and leave Zammad as the ticket desk.

## Why this exists

Zammad chat only appears while an agent has Customer Chat on. There is no native offline leave-a-message, no chat hours, and the mobile view omits Live Chat. Cory almost never has Zammad open. Chatwoot is the chat inbox: widget stays available, visitors can leave a message, official iPhone and Android apps can connect to this server. Zammad at https://support.cloudigan.net stays the helpdesk for `help@`.

Chatwoot is not installed today. Public site chat is still the Zammad widget in `cloudigan-www` (`src/components/zammad-chat.tsx`, shipped in `c8f263c`).

## Blockers

- Pick a free CTID, IP on `10.92.3.0/24`, and node. Do not reuse an existing guest. Do not invent the CTID in the playbook until `get_available_ctid` (or the current inventory) confirms it.
- Shared Postgres is already tight (`PostgresTooManyConnections` was firing at 83 of about 100). Chatwoot 4.x also needs `pgvector`. Run `pgvector/pgvector` and Redis inside the Chatwoot LXC, the same way ERPNext keeps MariaDB and Redis on CT207. Do not put Chatwoot on the shared VIP `10.92.3.23`. Do not use shared Redis CT192.
- Chatwoot mail is SMTP. Cloudigan Mail is HTTP. Reuse the Documenso pattern: a local mail-relay on port 2525 that posts to https://mail.cloudigan.net/v1/send. From address: `hello@cloudigan.com` unless Cory names another mailbox. Do not send Chatwoot mail as `help@` — that mailbox belongs to Zammad.
- Public DNS for `cloudigan.net` must get a record for `chat.cloudigan.net` the same way `support.cloudigan.net` and `quotes.cloudigan.net` are published. Internal Technitium A record points at NPM `10.92.3.3`.
- Community Edition keeps “Powered by Chatwoot” on the widget. Removing that badge is a paid feature or a source change that has to be redone on upgrades. Leave the badge.
- Do not change public DNS for `cloudigan.com`. Do not touch Quote Builder CT200/CT201. Do not swap the public site widget from this repo.

## Agent prompt

1. Open `~/Projects/homelab-nexus` and read `TASK-STATE.md`, `ansible/playbooks/deploy-erpnext.yml`, `ansible/group_vars/erpnext_deploy.yml`, and the Documenso mail-relay files under `ansible/playbooks/files/documenso-mail-relay/` and `ansible/playbooks/templates/documenso.env.j2`.
2. Add a single-node Chatwoot playbook modeled on ERPNext: Ubuntu LXC, disk on `truenas-zvol`, subnet `10.92.3.0/24`, bridge `vmbr0923`, NetBox, NPM, Technitium, PBS backup, monitoring, SSH alias. Not blue-green. Do not add Chatwoot to `scripts/cursor-hooks/blue-green-apps.json`.
3. Pin a Chatwoot CE image (`chatwoot/chatwoot:vX.Y.Z-ce` or the current `latest-ce` after you confirm the tag). Compose services: rails, sidekiq, local pgvector Postgres, local Redis with a password, and the SMTP mail-relay. Bind Rails to `127.0.0.1:3000` only if NPM can still reach the published port; otherwise publish the app port on the container IP the way ERPNext publishes 8080. NPM must pass WebSocket upgrade headers and `underscores_in_headers`.
4. Secrets live in `ansible/secrets/chatwoot.env` (gitignored) and `/opt/chatwoot/.env` on the guest. Required: alphanumeric `SECRET_KEY_BASE`, `FRONTEND_URL=https://chat.cloudigan.net`, Postgres and Redis passwords, `ENABLE_ACCOUNT_SIGNUP=false`, mail-relay key. Never commit secrets.
5. Create database `chatwoot` with `rails db:chatwoot_prepare`. Create the first admin for Cory. Create one Cloudigan account. Create one website inbox named for the public site.
6. Inbox settings: allowed domains `www.cloudigan.com`, `cloudigan.com`, `cloudigan.vercel.app`, `localhost`. Enable the pre-chat form. Require full name, email, and a custom company attribute. Enable business hours and the offline leave-a-message path. Leave identity HMAC optional; the public marketing site has no logged-in visitor.
7. Point SMTP at the local relay. Confirm an agent invite or password-reset mail is accepted by Cloudigan Mail.
8. After the public hostname answers, create a Chatwoot webhook to `https://quotes.cloudigan.net/api/webhooks/chatwoot` for `conversation_created` and `message_created`. Store the webhook secret for the Quote Builder session. Do not build the Quote Builder endpoint in this repo.
9. Record CTID, IP, domain, playbook path, and image tag in `TASK-STATE.md` and APP-MAP. Confirm `https://chat.cloudigan.net/api` returns 200 and the login page loads.
10. Leave `cloudigan-www` alone. A later site session replaces `ZammadChatWidget` after this install is live.

## Acceptance

- [ ] Chatwoot is one LXC, not a blue-green pair, and it is not in the blue-green registry
- [ ] Postgres and Redis for Chatwoot run in that LXC; shared Postgres connection count was not increased
- [ ] https://chat.cloudigan.net serves the login page over HTTPS
- [ ] Signup is off; Cory can sign in as admin
- [ ] Website inbox requires name, email, and company before chat starts
- [ ] Allowed domains match the current Zammad chat list
- [ ] Agent mail goes through the local relay into Cloudigan Mail
- [ ] Zammad at https://support.cloudigan.net is unchanged
- [ ] Quote Builder CT200/CT201 are unchanged
- [ ] Public cloudigan.com DNS is unchanged
- [ ] Webhook URL and secret are ready for Quote Builder; the public site still uses Zammad

## Notes

- Follow Chatwoot Docker production. Prepare with `db:chatwoot_prepare`, not `db:migrate` on a fresh install. `sidekiq` must run or mail and webhooks never leave.
- Official mobile apps: install Chatwoot on the phone and point it at https://chat.cloudigan.net.
- Zammad stays ticket-first: `help@`, SLAs, ticket history. Chatwoot is the conversation inbox.
- Quote Builder already has prospects, contacts, inbound source, and touch notes. The CRM link is a separate packet in `~/Projects/cloudigan-quote-builder`.
- Do not enable Wix Chat. Do not revive `/chat-desk`. Do not set `CHAT_DESK_KEY` or Upstash.
- Fleet OS upgrade stays the current homelab task. This install is queued until Cory opens it.

## Out of scope

- Embedding the widget on the public site
- Building the Quote Builder webhook
- Replacing Zammad
- Paying to remove Chatwoot branding

## History

- 2026-12-18 — created from the cloudigan-www chat session. Chatwoot is not installed.
