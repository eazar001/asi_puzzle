---
name: check-guess
description: Test a candidate answer for the Squawk puzzle against POST /check (the safe verification endpoint) and record the result. Use whenever the user wants to check, test or verify a guess, readback or access code. Never submits the real login form (/apply).
---

# Check a guess against `/check`

The puzzle's hidden text says: *"Unsure of your readback? POST /check with token and guess."*
`/check` is the safe place to test answers. `/apply` (the visible login form) is the real submission
and is **out of scope for this skill**.

## Rules

1. **Never call `/apply`.** Not with curl, not through a script, not "just to see". Only the user
   decides when to submit, and they will say so explicitly in their own words.
2. **Confirm the exact guess with the user before sending it**, unless they gave the exact string
   in their request. Each call goes to the puzzle's server and may be counted or rate-limited.
3. **One guess per call.** Don't loop through candidates or brute-force variants (case, spacing,
   separators) without the user approving that specific list.
4. **Never print the token.** The script reads it from `.env` and scrubs it from everything it logs.
5. Run only `scripts/check.sh`. Don't hand-write curl calls to `/check`, so every attempt is logged.

## Steps

1. Make sure `.env` has `BASE` and `TOKEN` (if `TOKEN` is missing, `scripts/squawk.sh` gets one;
   ask the user first, because it sends their email).
2. Check `data/checks/log.tsv` for earlier attempts, so you don't repeat a guess or a known-bad format.
3. Run:
   ```sh
   bash scripts/check.sh "<guess>"                 # form-encoded: token=…&guess=…
   bash scripts/check.sh --json "<guess>"          # JSON body: {"token": …, "guess": …}
   bash scripts/check.sh --field readback "<guess>"  # different field name
   ```
   The request format is not yet confirmed. Start with the default (form, field `guess`). If the
   response says the field or body is missing or invalid (typically a 400 or 422 naming the
   problem), adjust the format, not the guess, and say which you're trying.
4. Report to the user: the HTTP status, the response body verbatim, and what it means: correct,
   wrong, format error, or unclear. Don't over-interpret a vague response.
5. The first time the response format becomes clear, update the `/check` entry in `README.md` §3
   (mark fields **Confirmed**) and the endpoints notes in `CLAUDE.md`.
6. Commit `data/checks/` with the attempt (the log is scrubbed), using a message like
   `Check: "<guess>" -> <result>`.

## Reading results

- A correct guess may return the access code itself, or just a verdict. If it returns a code, show it
  to the user and stop. Submitting it to `/apply` is the user's call.
- If the response hints at partial correctness (e.g. right length, wrong letters), quote it exactly;
  that is evidence for the next guess.
