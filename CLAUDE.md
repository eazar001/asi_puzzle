# ASI "Squawk" login puzzle

A website presents a login page ("Squawk") that is really a puzzle. The page asks for a
**Token** and an **Access Code**; its hint says "Everything you need to get them is on this page."
This repo holds the captured page, our analysis, and any tooling/data we build to solve it.

> **Fresh session? Read `HANDOFF.md` first.** It holds the current state, findings, open decisions and next
> steps; keep it current with the `handoff` skill. This file holds stable rules and reference.

## Files

| Path | What it is |
|---|---|
| `source.txt` | Raw HTML source of the page, exactly as captured. Treat as read-only evidence. |
| `out.txt` | Pretty-printed version of `source.txt`: indented element tree, CSS preserved, ghost text split one sentence per line with `# --- repeat N ---` markers. Generated; the parser lowercases attribute names (`viewBox` → `viewbox`). |

## Page structure (26 elements)

```
html > head > meta ×2, title("Squawk"), style
     > body > div.ghost            (hidden text layer)
            > main > form.card [POST /apply]
                     ├ div.card-head > h1("Squawk"), p.hint
                     ├ div.card-logo > svg[aria-label=ASI] > path ×3
                     └ div.card-body > div.field > label + input[name=token]
                                       div.field > label + input[name=access_code]
                                       button[type=submit] "Enter →"
```

- No `<script>`, no HTML comments, no `onsubmit`/`formaction` overrides — plain browser form behaviour.
- Form submits `application/x-www-form-urlencoded`: `token=…&access_code=…` to `/apply` (same origin).
  `required` is client-side only.

## The hidden ("ghost") text

`div.ghost` is a fixed, full-viewport layer behind the card. Its text colour `--squawk-ghost: #0b0d0e`
sits two steps off the background `#090b0c`; a CSS comment confirms it is deliberate
("hidden ATIS hint: 2 steps off the background, off-kit on purpose"). `.ghost::selection` makes it
readable when highlighted.

The text is one 9-sentence message repeated **60 times, byte-identical** (no variation hidden in the
repeats):

```
ATIS INFORMATION SIERRA.
Identify yourself: GET /squawk?email=<your email> returns your token.
Radar feed: GET /traffic?token=<token> returns every position report we have.
Forty aircraft on frequency.
One of them is having a very bad day.
Read back what it is telling you.
Unsure of your readback?
POST /check with token and guess.
Advise you have information SIERRA.
```

## Endpoints

| Step | Endpoint | Sends | Returns | Source |
|---|---|---|---|---|
| 1 | `GET /squawk?email=<email>` | email | token | ghost text |
| 2 | `GET /traffic?token=<token>` | token | position reports for 40 aircraft | ghost text |
| 3 | `POST /check` | token + guess | verdict (unknown shape) | ghost text only — **not** wired to the form |
| 4 | `POST /apply` | `token`, `access_code` | unknown | the visible form |

`/check` confirmed: form-encoded `token` + `guess`; guess must be letters A-Z (400 otherwise); unknown token -> 401. Still unknown:
and whether it only validates or returns the access code itself.

## Theme / working hypothesis

Everything is aviation ATC vocabulary:
- **ATIS** = Automatic Terminal Information Service, a looped recorded broadcast tagged with a
  phonetic letter (SIERRA). "Advise you have information SIERRA" is the standard closing line —
  hence the 60× loop.
- **Squawk** = 4-digit transponder code. **Readback** = repeating a message to confirm it.
- **"Having a very bad day"** most likely means an emergency squawk:
  `7500` hijack, `7600` radio failure (lost comms), `7700` general emergency.

Hypothesis (unverified until we see `/traffic`): one of the 40 aircraft is distinguished by an
emergency squawk or anomalous behaviour, and its position reports (positions, altitudes, codes,
ordering, etc.) encode a message. That message — the "readback" — is probably the access code,
checkable via `/check` before submitting to `/apply`.

Unused CSS hints at later pages sharing this stylesheet: `.alert` (error), `.bonus` and `.state`
(success/extra), `table`/`th`/`td`, `ol` with counter `ask`, `.search`/`.lookup`, `.wrap`.

## Conventions

- **Secrets stay out of git.** The token is tied to the user's email. Keep the token and email in
  `.env` (gitignored) and read them from there; never hard-code them in committed scripts or data,
  and scrub them from captured responses before committing.
- Commit raw captures (e.g. `/traffic` responses) as evidence alongside any derived/analysed data,
  and keep the scripts that derive one from the other.
- Calling `/squawk` sends the user's email to a third-party site — confirm with the user before doing it.

## `/traffic` data notes (see README §3 for the schema)

- `data/traffic.raw.json` is the untouched (token-scrubbed) capture. Never edit it; derive cleaned data with scripts.
- **Group by `hex`**, not `callsign`: `AAL3388` is shared by two airframes, and 458 reports have blank metadata.
- `ts` mixes seconds and milliseconds (922 in ms, 13 digits; verified: /1000 lands in the same window and on each aircraft's track for 920/922). **Use `data/traffic.norm.json`** (scripts/normalize.py): all ts in seconds, time-sorted, duplicates kept (5 exact dups).
- Emergency-squawk candidates: `a201a6` AAL3388 (7700, 620 of 728 reports, otherwise 4436), `a700b2` ASA4338 (7700 on all 718),
  `a13eae` FFT2323 (7600 on 5 of 149), plus single-report 7700 blips on several others. `N7700J` is a registration decoy (squawks 1200). Resolved: see HANDOFF.md.

## Checking answers

- Test guesses only with the `check-guess` skill (`.claude/skills/check-guess/`), which runs `scripts/check.sh` -> `POST /check`
  and logs every attempt (scrubbed) to `data/checks/`.
- **Never call `POST /apply`** (the real form submission) unless the user explicitly says to submit, in their own words.

