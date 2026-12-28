#!/bin/bash
# Isolated smoke fixture for INF-CI-001. Run on a lab Docker host, not the Mac.
# Binds published ports to loopback only. Does not provision Woodpecker guests.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
SMOKE_DIR="$ROOT/ansible/playbooks/files/woodpecker-smoke"
PROJECT="infci001smoke"
WORKDIR="${TMPDIR:-/tmp}/inf-ci-001-smoke"
FAIL_MODE="${1:-success}"

POSTGRES_IMAGE="postgres:17.12-bookworm@sha256:b05ed042e6779f57c6a9b67eb475035c254a7ac8b6dfb1280491aa5bd83da3b8"
MAILPIT_IMAGE="axllent/mailpit:v1.35.1@sha256:1f1a10999bb1ff72519f4d2693b1e08d878dd90f3beeb6abb5ecf1889f960721"
PYTHON_IMAGE="python:3.13-alpine@sha256:2dafa4c95926379dcc636436837cce19e084c7c42cf65f141e011529febca06e"
PLAYWRIGHT_IMAGE="mcr.microsoft.com/playwright:v1.66.1-resolute-amd64@sha256:344d40c9d1fbbe2d17ca69c7fa63e679718d2736f5c566fa9707e34e9a2e1c1e"

cleanup() {
  docker compose -p "$PROJECT" -f "$WORKDIR/compose.yml" down -v --remove-orphans >/dev/null 2>&1 || true
}
trap cleanup EXIT

mkdir -p "$WORKDIR/artifacts"
cat > "$WORKDIR/compose.yml" <<EOF
services:
  db:
    image: ${POSTGRES_IMAGE}
    environment:
      POSTGRES_DB: smoke
      POSTGRES_USER: smoke
      POSTGRES_PASSWORD: smoke
    ports:
      - "127.0.0.1:55432:5432"
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U smoke -d smoke"]
      interval: 2s
      timeout: 3s
      retries: 15
  mail:
    image: ${MAILPIT_IMAGE}
    ports:
      - "127.0.0.1:58025:8025"
      - "127.0.0.1:51025:1025"
EOF

echo "== published port plan =="
python3 - "$WORKDIR/compose.yml" <<'PY'
import sys
text = open(sys.argv[1]).read()
if "0.0.0.0" in text:
    raise SystemExit("fixture compose publishes a wildcard port")
for needle in ("127.0.0.1:55432:5432", "127.0.0.1:58025:8025", "127.0.0.1:51025:1025"):
    if needle not in text:
        raise SystemExit(f"missing loopback bind {needle}")
print("fixture-port-bind-ok")
PY

echo "== effective listeners before start =="
ss -lnt | awk 'NR==1 || /:55432|:58025|:51025|:5432|:8025|:1025/'

docker compose -p "$PROJECT" -f "$WORKDIR/compose.yml" pull
docker compose -p "$PROJECT" -f "$WORKDIR/compose.yml" up -d

echo "== effective listeners after start =="
ss -lnt | awk 'NR==1 || /:55432|:58025|:51025/'
python3 - <<'PY'
import socket
for port in (55432, 58025, 51025):
    s = socket.socket()
    s.settimeout(2)
    try:
        s.connect(("127.0.0.1", port))
    finally:
        s.close()
print("loopback-listeners-ok")
PY

echo "== bounded readiness =="
for i in $(seq 1 30); do
  if docker compose -p "$PROJECT" -f "$WORKDIR/compose.yml" exec -T -e PGPASSWORD=smoke db \
    psql -U smoke -d smoke -tA -c "select 1;" >/dev/null; then
    echo "db-ready-${i}s"
    break
  fi
  if [ "$i" -eq 30 ]; then
    echo "database not ready after 30s"
    exit 1
  fi
  sleep 1
done
for i in $(seq 1 30); do
  if curl -fsS -m 2 http://127.0.0.1:58025/api/v1/info >/dev/null; then
    echo "mail-ready-${i}s"
    break
  fi
  if [ "$i" -eq 30 ]; then
    echo "mail sink not ready after 30s"
    exit 1
  fi
  sleep 1
done

echo "== sha check =="
(cd "$ROOT" && sha256sum -c ansible/playbooks/files/woodpecker-smoke/smoke-fixture.sha256)

if [ "$FAIL_MODE" = "fail" ]; then
  echo "== deliberate failure =="
  echo fail-marker > "$WORKDIR/smoke-fail-marker"
  test -f "$WORKDIR/smoke-fail-marker"
  docker compose -p "$PROJECT" -f "$WORKDIR/compose.yml" exec -T -e PGPASSWORD=smoke db \
    psql -U smoke -d smoke -v ON_ERROR_STOP=1 -c "select note from smoke_missing_table;"
  echo "deliberate failure did not fail"
  exit 1
fi

echo "== sql assertion =="
docker compose -p "$PROJECT" -f "$WORKDIR/compose.yml" exec -T -e PGPASSWORD=smoke db \
  psql -U smoke -d smoke -v ON_ERROR_STOP=1 -c "create table smoke_run(id int primary key, note text);"
docker compose -p "$PROJECT" -f "$WORKDIR/compose.yml" exec -T -e PGPASSWORD=smoke db \
  psql -U smoke -d smoke -v ON_ERROR_STOP=1 -c "insert into smoke_run values (1, 'ok');"
note="$(docker compose -p "$PROJECT" -f "$WORKDIR/compose.yml" exec -T -e PGPASSWORD=smoke db \
  psql -U smoke -d smoke -tA -c "select note from smoke_run where id=1;")"
test "$note" = "ok"
echo "sql-assert-ok"

echo "== mail assertion =="
docker run --rm -i --network "${PROJECT}_default" "$PYTHON_IMAGE" python - <<'PY'
import json, smtplib, urllib.request
from email.message import EmailMessage
msg = EmailMessage()
msg["From"] = "smoke@ci.local"
msg["To"] = "assert@ci.local"
msg["Subject"] = "inf-ci-001-smoke"
msg.set_content("synthetic-mail-ok")
with smtplib.SMTP("mail", 1025, timeout=10) as smtp:
    smtp.send_message(msg)
with urllib.request.urlopen("http://mail:8025/api/v1/messages", timeout=10) as resp:
    data = json.load(resp)
messages = data.get("messages") or []
match = [m for m in messages if m.get("Subject") == "inf-ci-001-smoke"]
if not match:
    raise SystemExit("synthetic email was not captured")
snippet = match[0].get("Snippet") or ""
if "synthetic-mail-ok" not in snippet:
    raise SystemExit("captured email body mismatch")
print("mail-assert-ok")
PY

echo "== playwright browser assertion =="
docker run --rm --network "${PROJECT}_default" "$PLAYWRIGHT_IMAGE" bash -lc '
  set -euo pipefail
  mkdir -p /tmp/pw
  cd /tmp/pw
  npm init -y >/dev/null
  npm install --no-fund --no-audit playwright@1.66.1 >/dev/null
  node - <<"JS"
const { chromium } = require("playwright");
(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage();
  await page.goto("http://mail:8025", { waitUntil: "domcontentloaded", timeout: 30000 });
  await page.getByText("inf-ci-001-smoke").first().waitFor({ timeout: 15000 });
  await browser.close();
  console.log("browser-assert-ok");
})().catch((err) => {
  console.error(err);
  process.exit(1);
});
JS
'

echo "== sanitized artifact =="
printf 'smoke-ok\n' > "$WORKDIR/artifacts/result.txt"
if grep -E 'SECRET|TOKEN|PASSWORD|BEGIN ' "$WORKDIR/artifacts/result.txt"; then
  echo "artifact contains a secret marker"
  exit 1
fi
grep -qx 'smoke-ok' "$WORKDIR/artifacts/result.txt"
echo "artifact-ok"

echo "== cleanup proof =="
echo cleanup-marker > "$WORKDIR/cleanup-marker"
rm -f "$WORKDIR/cleanup-marker"
test ! -f "$WORKDIR/cleanup-marker"
docker compose -p "$PROJECT" -f "$WORKDIR/compose.yml" down -v --remove-orphans
leftover="$(docker ps -a --filter "name=${PROJECT}" --format '{{.Names}}')"
test -z "$leftover"
echo "success-cleanup-ok"
