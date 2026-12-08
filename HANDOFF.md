# Handoff: current state of the Squawk puzzle

> Living document for agents starting a fresh session. Read this first, then `CLAUDE.md` (rules and
> reference) and `README.md` (background, API, file layout). Maintained with the `handoff` skill.

**Last updated:** 2026-12-08 · **Repo HEAD at update:** see `git log -1` · **Stage:** decoding the message (no real guess sent yet)

## Where we are

We have the token and the full radar feed. The aircraft "having a very bad day" is almost certainly
**`a201a6` (callsign AAL3388)**. Its track and altitude look deliberately constructed, apparently drawn
strokes separated by "pen up/down" altitude jumps, but we haven't read a word from it yet. The answer
`/check` wants is **letters A–Z only**. No real guess has been submitted to `/check`, and nothing has
been sent to `/apply`.

## Verified findings

**Data handling**
- `data/traffic.norm.json` is the working dataset: `ts` normalised to seconds (922 reports were in ms,
  verified by time window and track continuity for 920/922), time-sorted, duplicates kept.
- Group aircraft by `hex`, never by `callsign` (AAL3388 is shared by `a201a6` and `a80abc`).

**`a201a6` (AAL3388, A319, filed KLRD → KMFE)**: `analysis/aircraft/a201a6_AAL3388.txt`
- **Phase 1, squawk 4436** (110 reports, ~24 min): one straight descending leg from 28.62N 97.36W
  (NE of KCRP) heading SW, 18,875 → ~13,000 ft. 4436 is in the US 4400–4477 special-use block (exact
  meaning unverified; the FAA order PDF returned 403).
- **Phase 2, squawk 7700** (645 reports, 101 min): stays in a ~25 × 18 nm box NE of Laredo
  (27.74–28.02N, 99.28–98.89W). Straight legs between sharp corners, re-flying the same legs
  repeatedly. Recurring elements:
  - a rounded six-sided loop in the SE;
  - a north-pointing triangle;
  - a N–S line near 99.15W;
  - an E–W line along ~27.87N;
  - an inverted V.

  Most strokes meet at a hub near 27.855N 98.99W. It ends **mid-air** at 5,800 ft (27.89N 99.26W) and never lands.
- **Stepped altitude:** about 11 flat legs, each sinking ~−70 fpm, separated by ~±1,200 ft jumps.
- **Vertical-rate spikes** (|vr| 6,144–8,448 fpm):
  - Each is a single report: ground speed drops to 64–178 kt, then the aircraft takes a new heading.
  - 9 are on the track, and their signs strictly alternate (−,+,−,+,…).
  - They recur at the same few points: spikes 1 and 3 at the western tip; 2, 8 and 9 at the NE apex.
- **5 off-track reports** (>20 nm from both neighbours), all in the 7700 phase, labelled A–E in the plots:

  | | Time into 7700 phase | lat, lon | Note |
  |---|---|---|---|
  | A | +8.2 min | 27.769, −99.789 | |
  | B | +10.2 min | 28.324, −99.370 | also a +6,144 fpm spike |
  | C | +24.1 min | 28.117, −98.922 | |
  | D | +65.3 min | 28.681, −99.098 | |
  | E | +89.2 min | 27.516, −98.229 | |

- Small **sawtooth jumps** are ~12 single displaced reports (1.4–3.2 nm); see Ruled out (not Morse, likely noise).
- Two ms-timestamp reports on `a201a6` are ~2 nm off-track (position jumps, timestamps fine).

**`/check` behaviour**: log in `data/checks/log.tsv`

| Request | Response |
|---|---|
| blank POST | `401 {"error":"unknown token"}` |
| form, `token` only | `400 {"error":"guess must be letters A-Z"}` |

Form-encoded `token` + `guess` is the confirmed format. Case sensitivity is unknown.

## Ruled out (with reasons, so they can be re-checked)

- `a700b2` ASA4338: squawks 7700 on all 747 reports, but it's parked at KLRD for the whole window
  (alt 0, gs 0, track 92, position jitter within ~35 m). A decoy; it can't "tell" anything.
- `a13eae` FFT2323: its only 7600 is a 5-report (~50 s) blip mid-climb, with nothing else changing. Decoy or noise.
- Single-report 7700 blips on DAL595, ENY1303, FFT3712, SKW3101, AAY879: noise.
- Altitude legs as Morse (high/low band = on/off): weak fit. The 7700 legs last 10.1, 14.4, 11.2, 13.6,
  9.1, **0.95, 1.93**, 13.9, 7.2, 10.9, 5.7 min. The long legs spread continuously from 5.7 to 14.4 min, with
  no 1:3 dot/dash ratio, and 11 elements is too few for a word. Not fully excluded; the short pair
  (legs at +83 to +86 min of the flight) is unexplained.
- Sawtooth jumps as Morse: no fit. They are about 12 **single displaced reports** (jump out, then jump back
  the next report), offset 1.4–3.2 nm from the interpolated track in no consistent direction. Times into
  the 7700 phase: 0.3, 35.8, 46.5, 57.6, 58.8, 59.7, 60.3, 65.7, 78.9, 84.5, 89.0, 93.1 min.
  - No two-way split in offset size or spacing, so no dot/dash.
  - There's a cluster at 57–61 min, overlapping spikes 4–5.
  - They look like injected position noise, the same family as the ms timestamps and duplicate rows.
- `N7700J`: a registration that contains "7700" but squawks 1200. A decoy.
- vrate in 64-fpm multiples and the −64/−128 flicker: ADS-B encoding plus noise. Every aircraft does
  it, and `a201a6`'s mean reported vr matches its actual altitude slope on each leg.

## Hypotheses (unconfirmed)

- The 7700 path writes letters. The altitude steps or vr spikes separate strokes ("pen up/down"),
  and the strokes overlap because they share an origin or are drawn over each other.
- The off-track reports A–E may carry part of the message (order, position, timing).
- The 4436 → 7700 switch marks where the "message" starts.

## Open decisions waiting on the user

- **Identifier guesses:** the user asked to guess the hex `a201a6` and callsign `AAL3388`. Both contain
  digits, which `/check` rejects. The options offered:
  1. send them as-is to confirm the rule;
  2. send letters-only versions (`AA`, `AAL`);
  3. skip them.

  No answer yet. Don't send either until the user picks.

## Next steps

1. Split `a201a6`'s 7700 path at the vr spikes (or the altitude steps) and draw each stroke as its own
   panel, in time order, to check for letters. Generators to reuse: `scripts/plot_track.py`, `scripts/drawio_7700.py`.
2. Examine the off-track reports A–E for an encoding.
3. Send guesses only through the `check-guess` skill, confirming each exact guess with the user first.

## Gotchas

- `.env` (untracked) must contain `EMAIL`, `BASE=https://squawk-challenge.airspace-intelligence.com`
  and `TOKEN`. On a new machine, ask the user for their existing token; re-running `/squawk` might issue a new one.
- Never print or commit the token or the email. The scripts scrub both.
- Never call `/apply` unless the user explicitly says to submit.

## Session log

- **2026-12-08:**
  - Captured the page and decoded the hidden ATIS text.
  - Got a token and pulled `/traffic` (12,137 reports, 40 aircraft).
  - Normalised the timestamps and isolated the emergency-squawk aircraft.
  - Plotted `a201a6`; ruled out `a700b2` and the 7600 blip.
  - Probed `/check` (format confirmed, letters only).
  - Built the `check-guess` and `handoff` skills.
