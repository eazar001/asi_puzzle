#!/usr/bin/env bash
# Step 2: GET /traffic?token=$TOKEN -> every position report.
# Reads BASE, EMAIL and TOKEN from .env and saves the raw body and headers (email/token scrubbed) to data/.
set -euo pipefail
cd "$(dirname "$0")/.."
set -a; source .env; set +a
: "${BASE:?BASE missing from .env}" "${TOKEN:?TOKEN missing from .env - run scripts/squawk.sh}"

mkdir -p data
tmp=$(mktemp)
status=$(curl -sS -G "$BASE/traffic" --data-urlencode "token=$TOKEN" -D "$tmp.headers" -o "$tmp" -w '%{http_code}')

ctype=$(grep -i '^content-type:' "$tmp.headers" | tr -d '\r' | cut -d' ' -f2- || true)
case "$ctype" in
  *json*) ext=json ;; *csv*) ext=csv ;; *html*) ext=html ;; *) ext=txt ;;
esac

scrub() { sed -e "s#${TOKEN}#<TOKEN>#g" ${EMAIL:+-e "s#${EMAIL}#<EMAIL>#g"}; }
scrub < "$tmp"         > "data/traffic.raw.$ext"
{ echo "HTTP $status"; scrub < "$tmp.headers"; } > data/traffic.headers.txt
rm -f "$tmp" "$tmp.headers"

echo "HTTP $status  content-type: $ctype  bytes: $(wc -c < "data/traffic.raw.$ext")  -> data/traffic.raw.$ext"
