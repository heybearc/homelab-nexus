#!/bin/bash
# Isolated INF-CI-001 hold-across-restart check.
# Uses an owned private dockerd. Does not restart the host Docker daemon,
# create guests, or mount a job socket into Woodpecker.
set -euo pipefail

ROOT="$(mktemp -d /tmp/inf-ci-001-hold.XXXXXX)"
PROJECT=infci001hold
SOCK="$ROOT/docker.sock"
SERVER_IMAGE="woodpeckerci/woodpecker-server:v3.21.0@sha256:54000bd06b022dcac0b8fd987072c43766ed10b7643cf25ad9ff70af51196f08"
POSTGRES_IMAGE="postgres:17.12-bookworm@sha256:b05ed042e6779f57c6a9b67eb475035c254a7ac8b6dfb1280491aa5bd83da3b8"
AGENT_IMAGE="woodpeckerci/woodpecker-agent:v3.21.0@sha256:9cf65859a977c20b44f27d4a1d69a5d1fcb2dfae21d2f6a08711f2b3cfac4e72"

cleanup() {
  if [ -S "$SOCK" ]; then
    docker -H "unix://$SOCK" compose -p "$PROJECT" -f "$ROOT/docker-compose.yml" down -v --remove-orphans >/dev/null 2>&1 || true
  fi
  if [ -f "$ROOT/docker.pid" ]; then
    kill "$(cat "$ROOT/docker.pid")" >/dev/null 2>&1 || true
    sleep 1
  fi
  rm -rf -- "$ROOT"
}
trap cleanup EXIT

start_dockerd() {
  dockerd \
    --data-root "$ROOT/data" \
    --exec-root "$ROOT/exec" \
    --pidfile "$ROOT/docker.pid" \
    --host "unix://$SOCK" \
    --iptables=false \
    --ip6tables=false \
    --bridge=none \
    --ip-forward=false \
    --ip-masq=false \
    >"$ROOT/dockerd.log" 2>&1 &
  for _ in $(seq 1 30); do
    if docker -H "unix://$SOCK" info >/dev/null 2>&1; then
      return 0
    fi
    sleep 1
  done
  echo "private-dockerd-failed"
  tail -n 40 "$ROOT/dockerd.log" || true
  exit 1
}

echo "===== PRESTATE ====="
hostname
date -Iseconds
echo "host-docker-containers=$(docker ps -aq | wc -l | tr -d ' ')"

echo "===== LOAD PINNED IMAGES INTO OWNED DAEMON ====="
docker pull "$SERVER_IMAGE" >/dev/null
docker pull "$POSTGRES_IMAGE" >/dev/null
docker pull "$AGENT_IMAGE" >/dev/null
start_dockerd
docker save "$SERVER_IMAGE" "$POSTGRES_IMAGE" "$AGENT_IMAGE" | docker -H "unix://$SOCK" load >/dev/null

cat >"$ROOT/docker-compose.yml" <<EOF
services:
  postgres:
    image: $POSTGRES_IMAGE
    container_name: infci001-hold-postgres
    restart: unless-stopped
    network_mode: none
    environment:
      POSTGRES_DB: woodpecker
      POSTGRES_USER: woodpecker
      POSTGRES_PASSWORD: validate-db-not-for-lab
  server:
    image: $SERVER_IMAGE
    container_name: infci001-hold-server
    restart: unless-stopped
    network_mode: none
    environment:
      WOODPECKER_HOST: http://127.0.0.1:18000
      WOODPECKER_OPEN: "false"
      WOODPECKER_GITHUB: "false"
      WOODPECKER_AGENT_SECRET: validate-agent-secret-not-for-lab
      WOODPECKER_GRPC_SECRET: validate-grpc-secret-not-for-lab
  agent:
    image: $AGENT_IMAGE
    container_name: infci001-hold-agent
    restart: unless-stopped
    network_mode: none
    environment:
      WOODPECKER_SERVER: 127.0.0.1:9000
      WOODPECKER_AGENT_SECRET: validate-agent-secret-not-for-lab
      WOODPECKER_BACKEND: local
      WOODPECKER_HEALTHCHECK: "false"
EOF

echo "===== CREATE AND STOP ====="
docker -H "unix://$SOCK" compose -p "$PROJECT" -f "$ROOT/docker-compose.yml" create
docker -H "unix://$SOCK" compose -p "$PROJECT" -f "$ROOT/docker-compose.yml" stop
test -z "$(docker -H "unix://$SOCK" ps -q --filter name=infci001-hold)"
echo "held-before-restart-ok"

echo "===== RESTART PRIVATE DOCKERD ====="
kill "$(cat "$ROOT/docker.pid")"
for _ in $(seq 1 20); do
  if ! docker -H "unix://$SOCK" info >/dev/null 2>&1; then
    break
  fi
  sleep 1
done
start_dockerd
sleep 3
running="$(docker -H "unix://$SOCK" ps -q --filter name=infci001-hold)"
test -z "$running"
status="$(docker -H "unix://$SOCK" ps -a --filter name=infci001-hold --format '{{.Names}} {{.Status}}')"
echo "$status"
echo "$status" | grep -vq Restarting
echo "$status" | grep -Eq 'Created|Exited'
echo "held-across-restart-ok"
