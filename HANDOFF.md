# Handoff: current state of the Squawk puzzle

> Living document for agents starting a fresh session. Read this first, then `CLAUDE.md` (rules and
> reference) and `README.md` (background, API, file layout). Maintained with the `handoff` skill.

**Last updated:** 2026-12-08 (end of session 2) · **Repo HEAD at update:** see `git log -1` · **Stage:** reading the drawn letters (4 wrong guesses so far)

## Where we are

We have the token and the full radar feed. The aircraft "having a very bad day" is almost certainly
**`a201a6` (callsign AAL3388)**, which appears to **write letters with its track**. Splitting its path at
the altitude jumps (`analysis/a201a6_strokes.png`) shows letter-like shapes on the low-altitude strokes,
with holds and repositioning on the high ones.
- **The user's reading** of the six pen-down (odd, low-band) strokes 1, 3, 5, 7, 9, 11 is **G N P I V J**
  (stroke 7 read as I, since digits aren't allowed). The agent agreed with this reading.
- The user believes the answer is **a real word**, not a letter jumble.
- Four real guesses are wrong: `emergency`, `gnpvj`, `GNPIVJ` and `GNPLVJ` (stroke 7 as L). `/check` only answers true/false, with no hints.
- Nothing has been sent to `/apply`.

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
  (27.74–28.02N, 99.28–98.89W). Straight legs between sharp corners, with a hub near 27.855N 98.99W.
  It ends **mid-air** at 5,800 ft (27.89N 99.26W) and never lands.
- **Stepped altitude:** the track splits at jumps > 500 ft into 12 strokes. Stroke 0 is the 4436 leg;
  strokes 1–11 alternate between a **low** and a **high** band ~1,200 ft apart, each sinking ~−70 fpm.

  | Stroke | Start (min into flight) | Length (min) | Band | Shape (`analysis/a201a6_strokes.png`) |
  |---:|---:|---:|---|---|
  | 1 | 23.7 | 10.1 | low | open loop, anticlockwise, hooks inward at the end |
  | 2 | 34.1 | 14.3 | high | to the hub, the SE hold loop, long line west |
  | 3 | 48.7 | 11.2 | low | up a diagonal, straight down, up a diagonal |
  | 4 | 60.0 | 13.6 | high | to the hub, the SE hold loop, line west |
  | 5 | 73.7 | 9.1 | low | diagonal stem up, bowl round the right back to the middle, short tail |
  | 6 | 83.0 | 0.9 | high | tiny zigzag |
  | 7 | 84.1 | 1.9 | low | small hook, then straight down |
  | 8 | 86.2 | 13.9 | high | to the hub, the SE hold loop, diagonal NW to the top |
  | 9 | 100.3 | 7.2 | low | down from the top (zigzag), then a long diagonal up to the right |
  | 10 | 107.7 | 10.9 | high | to the hub, the SE hold loop, back |
  | 11 | 118.8 | 5.7 | low | down-left, along the bottom, up a little at the left |

  Every **high** stroke except the tiny 6 flies the same rounded SE loop (a hold). Every **low** stroke
  draws a distinct shape.
- **Vertical-rate spikes** (|vr| 6,144–8,448 fpm): single reports at the stroke boundaries. Ground speed
  drops to 64–178 kt, then the aircraft takes a new heading. 9 are on the track, and their signs strictly
  alternate. They recur at the same few points: spikes 1 and 3 at the western tip; 2, 8 and 9 at the NE apex.
- **5 off-track reports** (>20 nm from both neighbours, single reports, normal alt/speed/heading),
  all in the 7700 phase, labelled A–E in the plots:

  | | Time into 7700 phase | lat, lon | Nearest airports (approx. coords) |
  |---|---|---|---|
  | A | +8.2 min | 27.769, −99.789 | KLRD 22 nm, MMNL 23 nm |
  | B | +10.2 min | 28.324, −99.370 | KCOT 11 nm (also carries a +6,144 fpm spike) |
  | C | +24.1 min | 28.117, −98.922 | KCOT 26 nm |
  | D | +65.3 min | 28.681, −99.098 | KCOT 15 nm, KPEZ 16 nm |
  | E | +89.2 min | 27.516, −98.229 | KALI 17 nm, KHBV 29 nm (KMFE is ~80 nm away) |

- `a201a6` holds **8 of the 10 exact-duplicate rows** in the feed (`a700b2` has the other 2). Meaning unknown.
- Small **sawtooth jumps** are ~12 single displaced reports (1.4–3.2 nm); see Ruled out.

**`/check` behaviour**: log in `data/checks/log.tsv`

| Request | Response |
|---|---|
| blank POST | `401 {"error":"unknown token"}` |
| form, `token` only | `400 {"error":"guess must be letters A-Z"}` |
| `guess=emergency` (9 letters) | `200 {"correct":false}` |
| `guess=gnpvj` | `200 {"correct":false}` |
| `guess=GNPIVJ` | `200 {"correct":false}` |
| `guess=GNPLVJ` | `200 {"correct":false}` |
| `guess=GOLFNOVEMBERPAPAVICTORJULIETT` (29) | `400 {"error":"guess must be letters A-Z"}` |
| `guess=golfnovemberpapavictorjuliett` (29) | `400 {"error":"guess must be letters A-Z"}` |

- Form-encoded `token` + `guess` is the confirmed format.
- Both lowercase (`emergency`, `gnpvj`) and uppercase (`GNPIVJ`) are accepted. Whether the comparison ignores case is unknown.
- **There is a maximum length between 9 and 28 letters.** Longer guesses get the same misleading "letters A-Z"
  error. The exact limit hasn't been probed (doing so would spend guesses; ask the user first).
- A wrong guess returns only `{"correct":false}`. No lockout or counter seen after 4 wrong guesses.

## Ruled out (with reasons, so they can be re-checked)

- `a700b2` ASA4338: squawks 7700 on all 747 reports, but it's parked at KLRD for the whole window
  (alt 0, gs 0, track 92, position jitter within ~35 m). A decoy; it can't "tell" anything.
- `a13eae` FFT2323: its only 7600 is a 5-report (~50 s) blip mid-climb, with nothing else changing. Decoy or noise.
- Single-report 7700 blips on DAL595, ENY1303, FFT3712, SKW3101, AAY879: noise.
- `N7700J`: a registration that contains "7700" but squawks 1200. A decoy.
- Blank callsigns and ms timestamps as a hidden channel: they occur at similar rates on every aircraft
  (blank ~1–7%, ms ~5–12%), so they're background noise.
- vrate in 64-fpm multiples and the −64/−128 flicker: ADS-B encoding plus noise. Every aircraft does
  it, and `a201a6`'s mean reported vr matches its actual altitude slope on each leg.
- **Phonetic (NATO) readback as the answer:** too long for `/check`'s length limit (29 letters rejected in both
  cases). A short phonetic word could still pass, but spelling out the letters is effectively ruled out.
- `GNPIVJ` as-is (false), and ciphers on it: no Caesar shift (ROT13 → TACVIW), Atbash (TMKREQ), reversal (JVIPNG)
  or Vigenère with key SIERRA (OFLREJ) gives a word, and with one vowel no anagram is English. The only real
  word one letter away is JIVING (P → I), probably a coincidence.
- Simple ciphers on GNPVJ: no Caesar shift (including ROT13 → TACIW), Atbash (TMKEQ) or reversal gives a word.
  ROT13 over all 288/1,152 alternative readings of the strokes gives no English word either.
- Altitude legs as Morse: weak fit. The lengths spread continuously (5.7–14.4 min apart from strokes 6–7),
  with no 1:3 dot/dash ratio, and there are too few elements. Superseded by the pen-up/pen-down reading.
- Sawtooth jumps as Morse: no fit. About 12 single displaced reports (jump out, jump back), offset
  1.4–3.2 nm in no consistent direction, at irregular times (into 7700: 0.3, 35.8, 46.5, 57.6, 58.8,
  59.7, 60.3, 65.7, 78.9, 84.5, 89.0, 93.1 min). They look like injected position noise.

## Hypotheses (unconfirmed)

- **Low band = pen down, high band = pen up.** The message would be the six low strokes (1, 3, 5, 7, 9, 11)
  in time order, with the holds as separators. Possible readings (my guesses; the user says they can see
  letters but hasn't settled on a word):

  | Letter # | Stroke | Possible letters |
  |---|---|---|
  | 1 | 1 | G, C, O, Q |
  | 2 | 3 | N, M, (mirrored) Z |
  | 3 | 5 | P, R, D, B |
  | 4 | 7 | I, J, T, L (very short; may be a fragment) |
  | 5 | 9 | V, U |
  | 6 | 11 | J, U, L |

  Ways this could be wrong:
  - the stroke boundaries may not match letter boundaries;
  - travel lines may be mixed into the letters;
  - the letters may be rotated or mirrored (north-up is an assumption);
  - the order may differ;
  - the answer may not be English (e.g. an aviation fix name or code).
- The off-track reports A–E may carry part of the message. The user wondered whether they point at
  airports (KLRD, KCOT, KMFE) to concatenate. Measured distances make that a weak fit (see the table).
- The 4436 → 7700 switch marks where the message starts.

## Open decisions waiting on the user

- None pending. Earlier offers (hex/callsign guesses, airport strings like `LRDCOTMFE`) were never taken up;
  the user's direction is that the answer is a real word read from the drawing.

Don't send any guess the user hasn't named exactly.

## Next steps

1. Keep the reading G N P I V J as the baseline, but question what turns it into a word:
   - **orientation**: re-plot the pen-down strokes mirrored (E–W, N–S) and rotated, as a pilot or radar might see
     them (extend `scripts/plot_strokes.py`);
   - **order**: the letters overlap in one area, so only time fixes the sequence;
   - **letter shapes**: especially stroke 5 (P?) and stroke 9 (V or U?).
2. Check candidate letter sets against an English word list (none installed; fetch a public one or ask the
   user), including anagrams, before spending guesses.
3. Send guesses only through the `check-guess` skill, using exactly the string the user names.

## Gotchas

- `.env` (untracked) must contain `EMAIL`, `BASE=https://squawk-challenge.airspace-intelligence.com`
  and `TOKEN`. On a new machine, ask the user for their existing token; re-running `/squawk` might issue a new one.
- Never print or commit the token or the email. The scripts scrub both.
- Never call `/apply` unless the user explicitly says to submit.
- Plot colours differ between images: the overview maps colour by **squawk** (orange 4436 / red 7700); the
  zoom panel and `a201a6_7700.drawio` colour by **time** (purple → yellow), where every line is 7700.

## Session log

- **2026-12-08 (session 1):**
  - Captured the page and decoded the hidden ATIS text.
  - Got a token and pulled `/traffic` (12,137 reports, 40 aircraft).
  - Normalised the timestamps and isolated the emergency-squawk aircraft.
  - Ruled out `a700b2`, the 7600 blip, vr flicker, Morse readings and the noise fields.
  - Probed `/check` (format confirmed, letters only).
  - Plotted `a201a6` as a map, a time-coloured zoom, and per-stroke panels; found the pen-up/pen-down
    banding and six candidate letters.
  - Built the `check-guess` and `handoff` skills.
- **2026-12-08 (session 2):**
  - User read the clear strokes as G N P V J; ciphers on it gave no word.
  - Guessed `emergency` and `gnpvj` (both false).
  - Found `/check`'s max length is under 29, so a spelled-out phonetic readback can't be the answer.
  - User read the six pen-down strokes as G N P I V J; `GNPIVJ` and `GNPLVJ` (stroke 7 as L) were false.
