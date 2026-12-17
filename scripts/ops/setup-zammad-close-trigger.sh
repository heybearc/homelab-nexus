#!/usr/bin/env bash
# Configure Zammad trigger: ticket closed → n8n → Leantime task complete.
# Finds the existing webhook and trigger (including the old Vikunja names) and updates them.
set -euo pipefail

ZAMMAD_URL="${ZAMMAD_URL:-https://support.cloudigan.net}"
ZAMMAD_TOKEN="${ZAMMAD_API_TOKEN:-${ZAMMAD_TOKEN:-}}"
N8N_WEBHOOK="${N8N_ZAMMAD_CLOSE_WEBHOOK:-https://flows.cloudigan.net/webhook/zammad-ticket-closed}"
WEBHOOK_NAME="n8n Leantime Task Complete"
TRIGGER_NAME="Complete Leantime Task on Ticket Close"

if [[ -z "$ZAMMAD_TOKEN" ]]; then
  echo "Set ZAMMAD_API_TOKEN (Zammad → Profile → Token Access)" >&2
  exit 1
fi

auth=(-H "Authorization: Token token=${ZAMMAD_TOKEN}" -H "Content-Type: application/json")

webhook_id=$(curl -sf "${auth[@]}" "${ZAMMAD_URL}/api/v1/webhooks" | N8N_WEBHOOK="$N8N_WEBHOOK" python3 -c "
import json, os, sys
want = os.environ['N8N_WEBHOOK']
names = ('n8n Leantime Task Complete', 'n8n Vikunja Task Complete')
for w in json.load(sys.stdin):
    if w.get('endpoint') == want or w.get('name') in names:
        print(w['id'])
        break
")

webhook_payload=$(cat <<EOF
{
  "name": "${WEBHOOK_NAME}",
  "endpoint": "${N8N_WEBHOOK}",
  "note": "Marks the linked Leantime task done when a Zammad ticket is closed",
  "ssl_verify": true,
  "active": true
}
EOF
)

if [[ -n "$webhook_id" ]]; then
  echo "Updating webhook ${webhook_id}…"
  curl -sf "${auth[@]}" -X PUT "${ZAMMAD_URL}/api/v1/webhooks/${webhook_id}" -d "$webhook_payload" >/dev/null
else
  echo "Creating webhook…"
  webhook_id=$(curl -sf "${auth[@]}" -X POST "${ZAMMAD_URL}/api/v1/webhooks" -d "$webhook_payload" | python3 -c "import sys,json; print(json.load(sys.stdin)['id'])")
fi
echo "Webhook ID: $webhook_id"

trigger_id=$(curl -sf "${auth[@]}" "${ZAMMAD_URL}/api/v1/triggers" | WEBHOOK_ID="$webhook_id" python3 -c "
import json, os, sys
want = str(os.environ['WEBHOOK_ID'])
names = ('Complete Leantime Task on Ticket Close', 'Complete Vikunja Task on Ticket Close')
for t in json.load(sys.stdin):
    hook = str((t.get('perform') or {}).get('notification.webhook', {}).get('webhook_id', ''))
    if hook == want or t.get('name') in names:
        print(t['id'])
        break
")

trigger_payload=$(cat <<EOF
{
  "name": "${TRIGGER_NAME}",
  "note": "Marks the linked Leantime task done when the ticket is closed",
  "condition": {
    "ticket.state_id": { "operator": "is", "value": "4" },
    "ticket.action": { "operator": "is", "value": "update" }
  },
  "perform": {
    "notification.webhook": { "webhook_id": "${webhook_id}" }
  },
  "active": true
}
EOF
)

if [[ -n "$trigger_id" ]]; then
  echo "Updating trigger ${trigger_id}…"
  curl -sf "${auth[@]}" -X PUT "${ZAMMAD_URL}/api/v1/triggers/${trigger_id}" -d "$trigger_payload" | python3 -c "import sys,json; t=json.load(sys.stdin); print(t['id'], t['name'], t['active'])"
else
  echo "Creating trigger…"
  curl -sf "${auth[@]}" -X POST "${ZAMMAD_URL}/api/v1/triggers" -d "$trigger_payload" | python3 -c "import sys,json; t=json.load(sys.stdin); print(t['id'], t['name'], t['active'])"
fi
echo "Zammad close → Leantime sync trigger configured"
