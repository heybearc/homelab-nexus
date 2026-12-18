# Handoff: Chatwoot install

**Status:** done
**Priority:** medium
**Created:** 2026-12-18
**Updated:** 2026-12-18
**Source:** cloudigan-www chat session, 2026-12-18

## Objective

Install self-hosted Chatwoot Community Edition as a single LXC, publish it at https://chat.cloudigan.net, and leave Zammad as the ticket desk.

## Why this exists

Zammad chat only appears while an agent has Customer Chat on. There is no native offline leave-a-message, no chat hours, and the mobile view omits Live Chat. Cory almost never has Zammad open. Chatwoot is the chat inbox: widget stays available, visitors can leave a message, official iPhone and Android apps can connect to this server. Zammad at https://support.cloudigan.net stays the helpdesk for `help@`.

## Blockers

None. CT208 `10.92.3.87` on prox2 is enrolled as production.

## Agent prompt

Closed 2026-12-18. Chatwoot is live at https://chat.cloudigan.net. Do not swap the public site widget from this repo. Do not change Quote Builder CT200/CT201.

## Acceptance

- [x] Chatwoot is one LXC, not a blue-green pair, and it is not in the blue-green registry
- [x] Postgres and Redis for Chatwoot run in that LXC; shared Postgres connection count was not increased
- [x] https://chat.cloudigan.net serves the login page over HTTPS
- [x] Signup is off; Cory can sign in as admin
- [x] Website inbox requires name, email, and company before chat starts
- [x] Allowed domains match the current Zammad chat list
- [x] Agent mail goes through the local relay into Cloudigan Mail
- [x] Zammad at https://support.cloudigan.net is unchanged
- [x] Quote Builder CT200/CT201 are unchanged
- [x] Public cloudigan.com DNS is unchanged
- [x] Webhook URL and secret are ready for Quote Builder; the public site still uses Zammad

## Notes

- CT208 `chatwoot` @ `10.92.3.87` on prox2. Playbook `ansible/playbooks/deploy-chatwoot.yml`. Image `chatwoot/chatwoot:v4.21.0-ce`.
- Admin password and webhook secret stay in `ansible/secrets/chatwoot.env`.
- Webhook: `https://quotes.cloudigan.net/api/webhooks/chatwoot` for `conversation_created` and `message_created`.
- Official mobile apps: install Chatwoot on the phone and point it at https://chat.cloudigan.net.
- Leave `cloudigan-www` alone. A later site session replaces `ZammadChatWidget`.

## Out of scope

- Embedding the widget on the public site
- Building the Quote Builder webhook
- Replacing Zammad
- Paying to remove Chatwoot branding

## History

- 2026-12-18 — created from the cloudigan-www chat session. Chatwoot is not installed.
- 2026-12-18 — installed and enrolled as production. Public `/api` returned 200. Login succeeded. Password-reset mail was accepted by the local relay.
