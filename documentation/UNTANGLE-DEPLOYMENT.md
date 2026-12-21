# Untangle Deployment

Self-hosted productivity stack: unified calendar view, Leantime tasks and time, n8n routing, ntfy push.

**App repo:** https://github.com/heybearc/untangle (`untangle/` UI + `untangle-sync/` worker). Infra stays in this repository.

## Architecture

| Component | Role | URL |
|-----------|------|-----|
| **untangle** | Next.js UI — capture, tasks, calendar, timer | https://untangle.cloudigan.net |
| **untangle-sync** | Calendar worker — ICS/Google/Graph, conflict detection | internal :3002 |
| **ntfy** | Push notifications (morning briefing) | https://push.cloudigan.net |
| **n8n** | Workflow router (already deployed CT188) | https://flows.cloudigan.net |
| **Leantime** | Projects, tasks, and time | https://work.cloudigan.net |

## n8n Workflows (deployed)

Deploy/update:

```bash
cd homelab-nexus
set -a && source .env && set +a
export N8N_API_URL=http://10.92.3.79:5678/api/v1
python3 scripts/ops/deploy-untangle-workflows.py
```

| Workflow | ID | Webhook |
|----------|-----|---------|
| Zammad → Leantime | `6mcHbtq1wHF8dzBe` | `zammad-ticket` |
| Leantime → Zammad close | `BvTrGaq18B4XcgOX` | schedule |
| Zammad → Leantime complete | `tk2rGL5ttv6To0TN` | `zammad-ticket-closed` |
| Quick capture router | `O4y0efTXpBbDOYBu` | `untangle-capture` |
| Morning briefing (7am ET) | `HmflegdeD6sDRASh` | cron → `untangle-sync /briefing/text` |
| Time gaps → Leantime (17:30 / 07:05 ET) | `Aa7Oj9ujBWl7xa0b` | cron → `untangle-sync /timelog/tasks` |
| Bill reminders → Leantime (06:00 ET) | `2UYWa3ZKvVmrP71e` | cron → `untangle-sync /bills/generate` |

Briefing, time-gap, and bill logic: see [UNTANGLE-TIME-BILLS-BRIEFING.md](UNTANGLE-TIME-BILLS-BRIEFING.md).

### Zammad ↔ Leantime sync

When you **complete a Leantime task** linked to a Zammad ticket, n8n closes the ticket automatically.

When a ticket is **closed in Zammad**, n8n marks the matching Leantime task done.

Configure Zammad close trigger:

```bash
export ZAMMAD_API_TOKEN=your-token
./scripts/ops/setup-zammad-close-trigger.sh
```

## Branding

Uses Cloudigan brand colors (`#2d388a` → `#00aeef` gradient) and the gear + `</>` cog mark from `files/Logos/`.

| Asset | Path in `heybearc/untangle` |
|-------|------|
| Favicon (SVG) | `untangle/app/icon.svg`, `untangle/public/icon.svg` |
| Favicon (ICO) | `untangle/public/favicon.ico` (from Cloudigan browser.ico) |
| Apple touch | `untangle/public/apple-icon.png` |
| Header mark | `untangle/components/BrandMark.tsx` |

## Bootstrap homelab stack

**Preferred (playbook):** Netbox + Technitium DNS + NPM per homelab standard:

```bash
cd homelab-nexus && set -a && source .env && set +a
cd ansible && ansible-playbook playbooks/deploy-untangle.yml
```

**Initial container** (if CT202 does not exist):

```bash
chmod +x scripts/ops/bootstrap-untangle.sh
./scripts/ops/bootstrap-untangle.sh
# then re-run ansible-playbook deploy-untangle.yml
```

Creates **CT202** `untangle` @ **10.92.3.83** with untangle, untangle-sync, ntfy. Bootstrap rsyncs from `~/Projects/untangle` (clone of `heybearc/untangle`).

Post-bootstrap (manual):

1. **NPM** — `untangle.cloudigan.net` → `10.92.3.83:3001`, `push.cloudigan.net` → `10.92.3.83:8080`
2. **Technitium** — A records → NPM VIP `10.92.3.3`
3. **ntfy app** (iPhone/Mac) — subscribe to topic `cory-daily-briefing` at `https://push.cloudigan.net`

## Environment variables

Copy from `.env.example`:

- `LEANTIME_API_URL` / `LEANTIME_API_KEY` — Leantime at https://work.cloudigan.net
- `ZAMMAD_API_TOKEN` — for close trigger script
- `NTFY_TOPIC=cory-daily-briefing`

## Calendar feeds (untangle-sync)

Edit `untangle-sync/feeds.json` in the untangle repo (or on the server at `/opt/untangle-sync` before rsync):

### Thrive (secular work)

1. Log into Thrive on web
2. Settings → Calendar / Integrations → **Export calendar** or **ICS subscription URL**
3. Copy the `https://…` URL (often ends in `.ics`)
4. Set in `feeds.json`:

```json
{
  "name": "Thrive (secular work)",
  "url": "PASTE_ICS_URL_HERE",
  "lifeArea": "thrive",
  "enabled": true
}
```

### Congregation / theocratic

Sources (pick what you use):

- **JW Library** app → Settings → Calendar → subscribe link (if available)
- **Congregation** shared calendar ICS from your secretary/elder
- **Bethel** / regional theocratic events ICS if provided

```json
{
  "name": "Congregation",
  "url": "PASTE_ICS_URL_HERE",
  "lifeArea": "theocratic",
  "enabled": true
}
```

### Google (all personal calendars)

Per-account OAuth from the Untangle UI (**Connect Google**) — see [UNTANGLE-GOOGLE-CALENDAR-OAUTH.md](UNTANGLE-GOOGLE-CALENDAR-OAUTH.md). Tokens live in `/opt/untangle-sync/data/google-accounts.json` (excluded from deploy rsync).

### Microsoft 365 / Entra calendars

Per-account OAuth from the Untangle UI (**Connect Cloudigan / Thrive / Bethel / JW Pub**) — see [UNTANGLE-M365-CALENDAR-OAUTH.md](UNTANGLE-M365-CALENDAR-OAUTH.md).

## Apple Calendar subscription

After untangle-sync runs, subscribe on iPhone/Mac:

```
https://untangle.cloudigan.net/api/calendar/ics
```

(or direct: `http://10.92.3.83:3002/merged.ics` at home)

## Quick capture from Untangle

Pick destinations in the UI:

- **Leantime task** — written by Untangle to Leantime
- **Personal Google calendar** — direct Google API; pick account + calendar, duration, invitees
- **Cloudigan / Entra calendar** — direct Microsoft Graph; invitees supported
- **Leantime time block** — written by Untangle to Leantime

## Remaining setup

1. **Thrive / Bethel** — reconnect from Untangle once tenant admin consent is granted
2. **JW Pub** — retry connect; capture the error text if it fails again
3. **Bills** — fill `untangle-sync/bills.json`, set `enabled: true`, redeploy
4. **LLM headline** (optional) — add a key per [UNTANGLE-TIME-BILLS-BRIEFING.md](UNTANGLE-TIME-BILLS-BRIEFING.md)
5. **Leantime projects** for Renvis, Summit, LeadIQ, Nil Doctor, Kelly's Angels, Stack Construction — until then their time logs to `Cloudy - General Work`
