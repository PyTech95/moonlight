#!/usr/bin/env bash
# Install deploy/nginx-moonlight.conf as the Nginx site for moonlightneurocare.com, keeping this server's
# API port, site folder and SSL certificate. Safe to re-run. Usage (as root, from the project folder):
#
#   bash deploy/apply-nginx.sh
#
# It backs up the current site file to /root/, checks the new config with "nginx -t" and puts the old one
# back if anything is wrong. Only the file that serves moonlightneurocare.com is touched.
set -euo pipefail
DOMAIN=moonlightneurocare.com
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
TEMPLATE=$HERE/nginx-moonlight.conf

[[ $EUID -eq 0 ]] || { echo "Run as root (sudo bash deploy/apply-nginx.sh)."; exit 1; }
command -v nginx >/dev/null || { echo "Nginx is not installed."; exit 1; }

mapfile -t FILES < <(grep -RlE "server_name[^;]*\\b${DOMAIN//./\\.}\\b" /etc/nginx/sites-enabled/ /etc/nginx/conf.d/ 2>/dev/null | xargs -r -n1 readlink -f | sort -u)
if [[ ${#FILES[@]} -ne 1 ]]; then
  echo "Expected one Nginx file for $DOMAIN, found ${#FILES[@]}: ${FILES[*]:-none}"
  echo "Tell your developer which file serves the site; nothing was changed."
  exit 1
fi
SITE=${FILES[0]}
OTHER=$(grep -oE 'server_name[^;]*' "$SITE" | tr ' ' '\n' | grep -vE "^(server_name|$DOMAIN|www\\.$DOMAIN)$" || true)
if [[ -n $OTHER ]]; then
  echo "$SITE also serves other sites ($OTHER); nothing was changed. Move $DOMAIN into its own file first."
  exit 1
fi

PORT=$(grep -oE 'proxy_pass http://127\.0\.0\.1:[0-9]+' "$SITE" | head -1 | grep -oE '[0-9]+$' || true)
APP_ROOT=$(grep -oE 'root [^;]+/frontend/build' "$SITE" | head -1 | sed -E 's#^root ##; s#/frontend/build$##' || true)
PORT=${PORT:-8001}
APP_ROOT=${APP_ROOT:-/var/www/moonlight}
SSL=$(grep -E '^\s*(ssl_certificate|ssl_certificate_key|ssl_dhparam|include\s+/etc/letsencrypt/options-ssl-nginx\.conf)\b' "$SITE" | sed -E 's/^\s+//' | awk '!seen[$0]++' || true)
if ! grep -q '^ssl_certificate ' <<<"$SSL"; then
  echo "No SSL certificate lines found in $SITE. Run certbot for $DOMAIN first; nothing was changed."
  exit 1
fi
[[ -f $APP_ROOT/frontend/build/_app.html ]] || echo "Note: $APP_ROOT/frontend/build/_app.html is missing — run the prerender step after the build."
[[ -f $APP_ROOT/frontend/build/404.html ]] || echo "Note: $APP_ROOT/frontend/build/404.html is missing — run the prerender step after the build."

BACKUP=/root/nginx-$DOMAIN-$(date +%Y%m%d-%H%M%S).conf
cp "$SITE" "$BACKUP"
IPV6=$(grep -qE 'listen\s+\[::\]' "$BACKUP" && echo yes || echo no)   # keep IPv6 only if the server already used it
python3 - "$TEMPLATE" "$SITE" "$PORT" "$APP_ROOT" "$SSL" "$IPV6" <<'PY'
import sys
template, site, port, app_root, ssl, ipv6 = sys.argv[1:7]
ssl_block = '\n'.join('    ' + line for line in ssl.splitlines() if line.strip())
text = open(template).read().replace('__API_PORT__', port).replace('__APP_DIR__', app_root).replace('__SSL_LINES__', ssl_block)
if ipv6 != 'yes':
    text = '\n'.join(l for l in text.splitlines() if 'listen [::]' not in l) + '\n'
open(site, 'w').write(text)
PY

if nginx -t 2>/tmp/moonlight-nginx-test.log; then
  systemctl reload nginx 2>/dev/null || nginx -s reload
  echo "Nginx updated for $DOMAIN (API port $PORT, site $APP_ROOT). Old file saved as $BACKUP"
else
  cp "$BACKUP" "$SITE"
  cat /tmp/moonlight-nginx-test.log
  echo "The new config did not pass 'nginx -t', so the old one was put back. Nothing changed for visitors."
  exit 1
fi
