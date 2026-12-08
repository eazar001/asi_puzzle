#!/usr/bin/env bash
# Step 1: GET /squawk?email=$EMAIL -> token.
# Reads BASE and EMAIL from .env, saves the raw response (email/token scrubbed) to data/squawk.response.txt,
# and stores the token in .env as TOKEN=... when it can be extracted.
set -euo pipefail
cd "$(dirname "$0")/.."
set -a; source .env; set +a
: "${BASE:?BASE missing from .env}" "${EMAIL:?EMAIL missing from .env}"

mkdir -p data
tmp=$(mktemp)
status=$(curl -sS -G "$BASE/squawk" --data-urlencode "email=$EMAIL" -D "$tmp.headers" -o "$tmp" -w '%{http_code}')
echo "HTTP $status"
echo "--- headers ---"; cat "$tmp.headers"
echo "--- body ---";    cat "$tmp"; echo

# Extract token: JSON {"token": "..."} first, otherwise a bare single-line body.
token=$(python -I -c 'import json,sys
b=open(sys.argv[1],encoding="utf-8").read().strip()
try: d=json.loads(b); print(d.get("token","") if isinstance(d,dict) else "")
except Exception: print(b if b and "\n" not in b and " " not in b and len(b)<200 else "")' "$tmp")

scrub() { sed -e "s#${EMAIL}#<EMAIL>#g" ${token:+-e "s#${token}#<TOKEN>#g"}; }
{ echo "HTTP $status"; scrub < "$tmp.headers"; scrub < "$tmp"; } > data/squawk.response.txt

if [[ -n "$token" ]]; then
  sed -i '/^TOKEN=/d' .env && echo "TOKEN=$token" >> .env
  echo ">> token saved to .env"
else
  echo ">> could not auto-extract a token; inspect the body above"
fi
rm -f "$tmp" "$tmp.headers"
