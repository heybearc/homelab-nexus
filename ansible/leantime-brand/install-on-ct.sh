#!/bin/bash
set -euo pipefail

src=/tmp/CloudiganBrand
plugin=/var/www/html/app/Plugins/CloudiganBrand

rm -rf "$src"
mkdir -p "$src"
tar -C "$src" -xf /tmp/cloudigan-brand.tar

docker cp "$src" leantime:/var/www/html/app/Plugins/

copy() {
  docker cp "$src/$1" "leantime:$2"
}

copy cloudigan-logo.png /var/www/html/public/userfiles/cloudigan-logo.png
copy favicon.png /var/www/html/public/userfiles/cloudigan-favicon.png
copy apple-touch-icon.png /var/www/html/public/userfiles/cloudigan-apple-touch.png
copy favicon.png /var/www/html/public/dist/images/favicon.png
copy favicon.png /var/www/html/public/assets/images/favicon.png
copy apple-touch-icon.png /var/www/html/public/dist/images/apple-touch-icon.png
copy apple-touch-icon.png /var/www/html/public/assets/images/apple-touch-icon.png
copy favicon.ico /var/www/html/public/favicon.ico
copy icon-192.png /var/www/html/public/dist/images/icon-192.png
copy icon-192.png /var/www/html/public/assets/images/icon-192.png
copy icon-192.png /var/www/html/public/images/icon-192.png
copy icon-512.png /var/www/html/public/dist/images/icon-512.png
copy icon-512.png /var/www/html/public/assets/images/icon-512.png
copy icon-512.png /var/www/html/public/images/icon-512.png

docker exec -u root leantime chown -R www-data:www-data \
  "$plugin" \
  /var/www/html/public/userfiles \
  /var/www/html/public/favicon.ico \
  /var/www/html/public/dist/images \
  /var/www/html/public/assets/images \
  /var/www/html/public/images

docker exec -u root leantime php "$plugin/enable.php"
docker exec -u root leantime rm -f \
  "$plugin/enable.php" \
  "$plugin/cloudigan-logo.png" \
  "$plugin/favicon.png" \
  "$plugin/favicon.ico" \
  "$plugin/apple-touch-icon.png" \
  "$plugin/icon-192.png" \
  "$plugin/icon-512.png"

# Plugin PHP is cached by php-fpm. Reload workers so the new register.php is served.
docker exec -u root leantime sh -c 'kill -USR2 "$(pgrep -o php-fpm)"'

rm -rf "$src" /tmp/cloudigan-brand.tar /tmp/install-leantime-brand.sh
