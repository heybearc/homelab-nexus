#!/usr/bin/env bash
# Apply the Cloudigan brand to the Zammad compose stack on this host.
set -euo pipefail

BRAND_SRC="${1:-/opt/zammad/brand-src}"
COMPOSE=/opt/zammad/docker-compose.yml
BRAND_DIR=/opt/zammad/brand

install -d -m 755 "$BRAND_DIR"
for name in brand.css favicon.ico apple-touch-icon.png logo.png logo-thumbnail.png zammad.conf; do
  install -m 644 "$BRAND_SRC/$name" "$BRAND_DIR/$name"
done

python3 - "$COMPOSE" <<'PY'
from pathlib import Path
import sys

path = Path(sys.argv[1])
text = path.read_text()
mounts = """    volumes:
      - zammad-backup:/var/tmp/zammad:ro
      - zammad-storage:/opt/zammad/storage
      - ./brand:/opt/zammad/public/cloudigan:ro
      - ./brand/zammad.conf:/opt/zammad/contrib/nginx/zammad.conf:ro
"""
needle = """  zammad-nginx:
    <<: *zammad-service
    command: ["zammad-nginx"]
    expose:
      - "${NGINX_PORT:-8080}"
    ports:
      - "${NGINX_EXPOSE_PORT:-8080}:${NGINX_PORT:-8080}"
    depends_on:
      - zammad-railsserver
"""
replacement = needle + mounts
if "./brand/zammad.conf:/opt/zammad/contrib/nginx/zammad.conf:ro" in text:
    print("compose already mounts the Cloudigan brand")
elif needle not in text:
    raise SystemExit("zammad-nginx service block was not found")
else:
    path.write_text(text.replace(needle, replacement, 1))
    print("compose now mounts the Cloudigan brand")
PY

cd /opt/zammad
# Recreate nginx so the zammad.conf file bind-mount picks up the new inode.
docker compose up -d --force-recreate zammad-nginx
docker compose exec -T zammad-nginx nginx -t
