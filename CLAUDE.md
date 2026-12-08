# ASI "Squawk" login puzzle

A website presents a login page ("Squawk") that is really a puzzle. The page asks for a
**Token** and an **Access Code**; its hint says "Everything you need to get them is on this page."
This repo holds the captured page, our analysis, and any tooling/data we build to solve it.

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
  `a13eae` FFT2323 (7600 on 5 of 149), plus single-report 7700 blips on several others. `N7700J` is a registration decoy (squawks 1200). Resolved: see "Findings so far" below.

## Checking answers

- Test guesses only with the `check-guess` skill (`.claude/skills/check-guess/`), which runs `scripts/check.sh` -> `POST /check`
  and logs every attempt (scrubbed) to `data/checks/`.
- **Never call `POST /apply`** (the real form submission) unless the user explicitly says to submit, in their own words.

## Findings so far (as of 2026-12-08)

**The bad-day aircraft is almost certainly `a201a6` (AAL3388, A319, filed KLRD -> KMFE).** Ruled out:
- `a700b2` ASA4338: squawks 7700 on all 747 reports but is parked on the ground at KLRD the whole time
  (alt 0, gs 0, track 92 constant, position jitter within ~35 m). Decoy: it can't "tell" anything.
- `a13eae` FFT2323: its only 7600 is a 5-report (~50 s) blip mid-climb; nothing else changes. Decoy/noise.
- Single-report 7700 blips on DAL595, ENY1303, FFT3712, SKW3101, AAY879: noise.

**`a201a6` profile** (`analysis/aircraft/a201a6_AAL3388.txt`, plots `analysis/a201a6_track.{svg,png}`, `analysis/a201a6_7700.drawio`):
- Phase 1, squawk **4436** (110 reports, ~24 min): one straight descending leg from 28.62N 97.36W (NE of KCRP)
  heading SW, 18,875 -> ~13,000 ft. 4436 is in the US 4400-4477 special-use block (meaning unverified; FAA PDF was 403).
- Phase 2, squawk **7700** (645 reports, 101 min): stays inside a ~25 x 18 nm box NE of Laredo
  (27.74-28.02N, 99.28-98.89W), flying straight legs between sharp corners, re-flying the same legs repeatedly.
  Recurring elements: a rounded six-sided loop in the SE, a north-pointing triangle, a N-S line near 99.15W,
  an E-W line along ~27.87N, an inverted V; most strokes meet at a hub near 27.855N 98.99W.
  Ends mid-air at 5,800 ft, 27.89N 99.26W; never lands. No letter/digit read off the combined track yet.
- **Altitude is stepped:** ~11 flat legs, each sinking slowly (~-70 fpm), separated by jumps of ~+/-1,200 ft.
  The jumps coincide with **vertical-rate spikes** (|vr| 6,144-8,448 fpm, single reports, gs drops to 64-178 kt, then
  a new heading). 9 on-track spikes; signs strictly alternate (-,+,-,+,...). They recur at the same few points
  (spikes 1 & 3 at the western tip; 2, 8, 9 at the NE apex). Hypothesis: "pen up / pen down" stroke separators.
- **5 off-track reports** (>20 nm from both neighbours), all in the 7700 phase, labelled A-E in the plots:
  +8.2 min 27.769,-99.789 | +10.2 28.324,-99.370 (also a +6,144 fpm spike) | +24.1 28.117,-98.922 |
  +65.3 28.681,-99.098 | +89.2 27.516,-98.229. Meaning unknown.
- Small sawtooth jumps (1-3.6 nm within ~10 s) on several legs, below the 5 nm outlier cutoff. Unexamined.
- **Not a signal:** vrate in multiples of 64 and the -64/-128 flicker. That is ADS-B's 64 fpm encoding plus noise; every
  aircraft does it, and a201a6's reported mean vr matches its actual altitude slope per leg (~-65 to -80 fpm).

**`/check` attempts** (log: `data/checks/log.tsv`): blank POST -> 401 unknown token; token only -> 400
"guess must be letters A-Z". **No real guess has been sent yet.** The answer is letters only, so identifiers with
digits (hex `a201a6`, callsign `AAL3388`) can't be valid as-is.

## Next steps

1. Split a201a6's 7700 path at the vertical-rate spikes (or at altitude steps) and draw each stroke as its own panel,
   in time order, to see whether the strokes are letters.
2. Look at whether the off-track reports A-E and the sawtooth jumps encode something (order, positions, timing).
3. Only then spend real guesses via the `check-guess` skill, confirming each exact guess with the user first.

## Resuming on a fresh machine

`.env` is not in git. It needs `EMAIL=`, `BASE=https://squawk-challenge.airspace-intelligence.com` and `TOKEN=`.
The token is tied to the email; re-running `/squawk` may or may not issue the same token, so ask the user for
their existing token before calling it again.
