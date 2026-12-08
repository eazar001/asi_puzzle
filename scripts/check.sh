#!/usr/bin/env bash
# POST /check with the token and a guess. Never touches /apply.
#
# Usage: scripts/check.sh [--json] [--field NAME] "<guess>"
#   --json        send a JSON body instead of form-encoded (default: form, matching /apply)
#   --field NAME  name of the guess field (default: guess)
#
# Reads BASE, TOKEN (and EMAIL, for scrubbing) from .env.
# Every attempt is logged, with the token and email scrubbed:
#   data/checks/log.tsv              one line per attempt: utc time, encoding, field, guess, http status, body
#   data/checks/<utc>.response.txt   full headers + body
set -euo pipefail
cd "$(dirname "$0")/.."
set -a; source .env; set +a
: "${BASE:?BASE missing from .env}" "${TOKEN:?TOKEN missing from .env - run scripts/squawk.sh}"

encoding=form field=guess
while [[ $# -gt 1 ]]; do
  case "$1" in
    --json)  encoding=json; shift ;;
    --field) field="$2"; shift 2 ;;
    *) echo "unknown option: $1" >&2; exit 2 ;;
  esac
done
guess="${1:?usage: scripts/check.sh [--json] [--field NAME] \"<guess>\"}"

mkdir -p data/checks
stamp=$(date -u +%Y%m%dT%H%M%SZ)
tmp=$(mktemp)
if [[ $encoding == json ]]; then
  body=$(python -I -c 'import json,sys; print(json.dumps({"token": sys.argv[1], sys.argv[2]: sys.argv[3]}))' "$TOKEN" "$field" "$guess")
  status=$(curl -sS -X POST "$BASE/check" -H 'Content-Type: application/json' --data-binary "$body" \
           -D "$tmp.h" -o "$tmp" -w '%{http_code}')
else
  status=$(curl -sS -X POST "$BASE/check" --data-urlencode "token=$TOKEN" --data-urlencode "$field=$guess" \
           -D "$tmp.h" -o "$tmp" -w '%{http_code}')
fi

scrub() { sed -e "s#${TOKEN}#<TOKEN>#g" ${EMAIL:+-e "s#${EMAIL}#<EMAIL>#g"}; }
{ echo "POST /check  encoding=$encoding  $field=$guess"; echo "HTTP $status"; scrub < "$tmp.h"; scrub < "$tmp"; echo; } \
  > "data/checks/$stamp.response.txt"
[[ -f data/checks/log.tsv ]] || printf 'utc\tencoding\tfield\tguess\thttp\tbody\n' > data/checks/log.tsv
printf '%s\t%s\t%s\t%s\t%s\t%s\n' "$stamp" "$encoding" "$field" "$guess" "$status" \
  "$(scrub < "$tmp" | tr '\n\t' '  ' | cut -c1-500)" >> data/checks/log.tsv

echo "HTTP $status"
scrub < "$tmp"; echo
echo ">> logged to data/checks/$stamp.response.txt"
rm -f "$tmp" "$tmp.h"
