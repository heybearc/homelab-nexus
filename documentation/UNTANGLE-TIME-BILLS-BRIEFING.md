# Untangle — Time Gaps, Bill Reminders, Briefing

Phase 2–4 of the Untangle plan. All logic lives in **untangle-sync** in https://github.com/heybearc/untangle (`/opt/untangle-sync` on CT 10.92.3.83); n8n workflows are thin schedulers that call untangle-sync and push to ntfy.

| Feature | untangle-sync endpoint | n8n workflow | Schedule (ET) |
|---|---|---|---|
| Morning briefing | `GET /briefing/text` | Untangle · Morning Briefing | 07:00 daily |
| Unlogged client time → Leantime tasks | `POST /timelog/tasks` | Untangle · Time Gaps | 17:30 Mon–Fri (today) · 07:05 daily (yesterday) |
| Bill reminders → Leantime tasks | `POST /bills/generate` | Untangle · Bill Reminders | 06:00 daily (idempotent) |
| Timer from timeline | `POST /timer`, `GET /timelog/active` | Untangle website / phone | on click |

Redeploy after edits:

```bash
cd homelab-nexus && set -a && source .env && set +a
bash scripts/ops/bootstrap-untangle.sh          # untangle-sync + untangle
python3 scripts/ops/deploy-untangle-workflows.py      # n8n
```

## 1. Leantime gap detection

`untangle-sync/leantime.js` compares **calendar work blocks** against **Leantime timesheets** for a day.

- A *work block* is a timed event whose `lifeArea` is in `project-map.json → lifeAreas` (default `["cloudigan"]`), not matching `ignoreTitles` (lunch, focus, hold, OOO…), shorter than 12 h.
- Coverage = union of Leantime entries overlapping the block. `gap = scheduled − covered`.
- A block becomes a **gap** when `gap ≥ gapThresholdMinutes` (30) **and the block has ended**.
- `POST /timelog/tasks {date}` creates one Leantime task per gap (due next day 17:00), tracked in `data/timelog-tasks.json` so it never duplicates. Task body links to Leantime timesheets and the calendar event.
- n8n nudges ntfy **only when new tasks were created**.

### Mapping events → Leantime projects (`untangle-sync/project-map.json`)

```json
"customers": { "Renvis": ["renvis"], "Highpoint Electric": ["highpoint", "high point"] }
```

- Aliases match event titles case-insensitively as whole words.
- Project prefixes are derived automatically: `HPE - General Work` → `HPE` matches case-sensitively (so "be careful" ≠ BudgetEase).
- Project chosen per customer: `projectOverrides[customer]` → first project containing `preferProjectContaining` ("General Work") → first project.
- Customer with **no Leantime project** (Renvis, Summit, LeadIQ…) → logged to `defaultProject` (`Cloudy - General Work`), customer name kept; the UI shows it as matched. Create the project in Leantime and it's picked up within 10 min (catalog cache).
- Unmatched Cloudigan events → `defaultProject`, shown with `?` in the UI.

Check a day by hand:

```bash
curl -s "http://10.92.3.83:3002/timelog?date=yesterday" | jq '.totals, .gaps[].title'
curl -s -X POST http://10.92.3.83:3002/timelog/tasks -d '{"date":"yesterday","createTasks":false}'   # dry run
```

## 2. Timer from the timeline

Events with a Leantime suggestion show **⏱ Start** in the Today card. It calls `untangle-sync` `POST /timer` with `project`, `projectId`, and `description = event title`, so the entry lands on the right project. The header shows the running timer (customer — description · since · elapsed) with **Stop**; the event row gets a `tracking` badge.

The **Time today** card shows logged / scheduled / unlogged, gaps with **Log in Leantime**, and today's entries.

## 3. Bill reminders (`untangle-sync/bills.json`)

```json
{ "name": "Electric", "day": 15, "enabled": true, "autopay": false, "amount": "$140", "url": "https://…", "notes": "" }
```

- `day` clamps to month length; `months: [1,7]` for semi-annual, `[3]` yearly.
- `autopay: true` → task titled *Confirm autopay: …*, priority low.
- Tasks are created for **this month + next**, never for past due dates, deduped in `data/bills-created.json` (key `YYYY-MM|name`). Safe to run daily.
- Task project: `bills.json → projectId`, else `LEANTIME_PROJECT_ID` (Cloudigan Internal).
- Briefing includes **💳 Bills this week** (next 7 days).

All sample bills ship `enabled: false` — edit, set `enabled: true`, redeploy untangle-sync (rsync copies the file).

## 4. Briefing composition (`untangle-sync/briefing.js`)

`GET /briefing/text` returns `{ title, topic, priority, click, message, llm, structured }`. Sections: tasks (open / due today / overdue), bills this week, all-day, timed events (⚠ = in a conflict), cross-calendar conflicts (same-calendar overlaps counted only), Leantime yesterday (logged / scheduled / unlogged by customer) and week-to-date.

Priority 5 when there is a cross-calendar conflict, ≥ 1 h unlogged yesterday, or overdue tasks; else 4.

Query params: `?conflicts=all` (include same-calendar overlaps), `?llm=0` (skip LLM), `?test=1` (label as test).

### Optional LLM headline

Set one of these on the host `.env` and redeploy untangle-sync; the briefing gets a 2–4 sentence prioritized summary above the lists. Unset = template only. Failures/timeouts fall back silently (`structured.llmError`).

| Provider | Env | Default model |
|---|---|---|
| Anthropic | `ANTHROPIC_API_KEY` | `claude-3-5-haiku-latest` |
| OpenAI | `OPENAI_API_KEY` (+ `OPENAI_BASE_URL` for compatible APIs) | `gpt-4o-mini` |
| Ollama (homelab) | `OLLAMA_URL=http://host:11434` | `llama3.1` |

`UNTANGLE_LLM_PROVIDER` forces one; `UNTANGLE_LLM_MODEL` overrides the model; `UNTANGLE_LLM_TIMEOUT_MS` (25000).

Test: `curl -s "http://10.92.3.83:3002/briefing/text?test=1" | jq -r .message`

## 5. New Leantime project + onboarding tasks

From Untangle Quick capture → **New Leantime project**:

1. New or existing customer
2. Optional prefix + project name (default `PREFIX - General Work`)
3. Hours purchased → Leantime customer `timeBudget`
4. Optional second project `PREFIX - M365 Management`
5. untangle-sync creates the Leantime records and the seed tasks in `untangle-sync/client-template.json`

n8n workflow **Untangle · New Client** (`POST https://flows.cloudigan.net/webhook/untangle-new-client`) does the same for automations. Edit the template and redeploy untangle-sync to change the default task list.

Calendar matching aliases are written to `/opt/untangle-sync/data/project-map-extra.json` so the next deploy does not wipe them.

## 6. Hours remaining + quota alerts

Leantime customer **time budget** is the purchased pool (already set on BudgetEase, Cleveland Wrap, Fastener, etc.). untangle-sync sums billable timesheets against it.

| Level | Default |
|---|---|
| warn | ≥ 80% used |
| critical | ≥ 95% used or ≤ 1h left |
| over | used ≥ purchased |

- **Hours remaining** card on Untangle
- Morning briefing lists clients that are warn/critical/over
- n8n **Untangle · Hours Quota** weekdays 08:00 → ntfy, snoozed 3 days per customer+level (`UNTANGLE_QUOTA_SNOOZE_DAYS`)

`GET /quotas` · `POST /quotas/alerts` (set `force: true` to ignore snooze).

## Files

| Path | Purpose |
|---|---|
| `untangle-sync/leantime.js` | Leantime client and `analyzeDay` |
| `untangle-sync/project-map.js`, `project-map.json` | Customer aliases, ignore list, defaults |
| `untangle-sync/timelog.js` | Gap → Leantime task, nudge text |
| `untangle-sync/bills.js`, `bills.json` | Bill schedule → tasks |
| `untangle-sync/briefing.js` | Briefing composer |
| `untangle-sync/llm.js` | Anthropic / OpenAI / Ollama |
| `untangle-sync/tz.js` | Timezone helpers |
| `untangle-sync/onboard.js`, `client-template.json` | New Leantime project + seed tasks |
| `untangle-sync/quotas.js` | Hours-quota alerts / snooze |
| `untangle/app/api/timelog/route.ts` | Proxy for the Time card |
| `untangle/components/TodayTimeline.tsx` | Timeline with ⏱ Start/Stop |
| `scripts/ops/deploy-untangle-workflows.py` | n8n: briefing, time gaps, bills |

State on host (excluded from rsync): `/opt/untangle-sync/data/{timelog-tasks,bills-created}.json`.
