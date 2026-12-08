# Handoff: current state of the Squawk puzzle

> Living document for agents starting a fresh session. Read this first, then `CLAUDE.md` (rules and
> reference) and `README.md` (background, API, file layout). Maintained with the `handoff` skill.

**Last updated:** 2026-12-08 (end of session 3) · **Repo HEAD at update:** see `git log -1` · **Stage:** DONE: CLEARED, and the user emailed ASI on 2026-12-08

## Where we are

**The readback is `GNRVJ`. `/check` returned `200 {"correct":true}`.** The aircraft "having a very bad day" is
`a201a6` (AAL3388). Its 7700 track draws five letters at low altitude (pen down) and flies a hold at high
altitude between letters (pen up). The letters are drawn rotated ~34° clockwise. `/check` returns only a
verdict, not a separate access code, so `GNRVJ` is presumably the **access code** for `/apply` (unconfirmed).
The user submitted `/apply` themselves (token + `GNRVJ`) and got a **CLEARED** page. It said to email
the ASI contact named on that page, subject `Squawk!`, with (1) the success code, (2) how they got there
(zip, repo link, AI transcript…), (3) two sentences on how they cleaned the data. **Bonus:** a fun visualisation
(animated replay, radar scope, map). The success code is in `.env` as `SUCCESS_CODE` (kept out of git like the token).

Context (from the user): the puzzle is a hiring "fast-track" linked from an ASI job posting
(`http://asi.com/squawk`). Solving it moves the applicant up the interview queue, so `/apply` probably goes
into their hiring pipeline. Treat it as a real, one-shot submission.

## Verified findings

**The answer**
- `GNRVJ` is correct per `/check` (`data/checks/log.tsv`, commit `8bada56`).
- How to read it (`analysis/a201a6_letters_deskew.png`, made by `scripts/plot_letters.py`):
  - **Orientation:** every straight leg's heading sits on 45° steps offset by ~33° (33/78/123/168/213/258/303/348).
    Rotating the track −34° stands the letters upright and turns the hold into a flat horizontal racetrack.
  - **Letters = pen-down strokes, grouped by holds.** High strokes 2, 4, 8 and 10 each fly the hold, so each
    separates two letters. High stroke 6 has **no** hold: it's a pen lift *inside* a letter.
  - Stroke 1 = **G**, 3 = **N**, 5+6+7 = **R** (5 is the P-shaped upright and loop; 7 is the diagonal leg),
    9 = **V**, 11 = **J**.
  - The feed runs ~5 min past a201a6's last report (1792058901 vs 1792059208), so the J isn't cut off.

**Data handling**
- `data/traffic.norm.json` is the working dataset: `ts` normalised to seconds, time-sorted, duplicates kept.
- Group aircraft by `hex`, never by `callsign` (AAL3388 is shared by `a201a6` and `a80abc`).

**`a201a6` (AAL3388, A319, filed KLRD → KMFE)**: `analysis/aircraft/a201a6_AAL3388.txt`
- Phase 1, squawk 4436 (110 reports): one straight descending leg from NE of KCRP heading SW.
- Phase 2, squawk 7700 (645 reports, 101 min): stays in a ~25 × 18 nm box NE of Laredo. It ends mid-air at 5,800 ft.
- The track splits at altitude jumps > 500 ft into 12 strokes (`analysis/a201a6_strokes.png`). The odd strokes
  are the low band; the even ones are the high band, ~1,200 ft higher.
- Not needed for the answer and left unexplained: vertical-rate spikes at stroke boundaries, 5 off-track
  single reports (A–E), ~12 sawtooth displaced reports, and 8 exact-duplicate rows. All look like injected noise.

**`/check` behaviour**: log in `data/checks/log.tsv`

| Request | Response |
|---|---|
| blank POST | `401 {"error":"unknown token"}` |
| form, `token` only | `400 {"error":"guess must be letters A-Z"}` |
| `guess=emergency` | `200 {"correct":false}` |
| `guess=gnpvj` | `200 {"correct":false}` |
| `guess=GNPIVJ` | `200 {"correct":false}` |
| `guess=GNPLVJ` | `200 {"correct":false}` |
| `guess=GOLFNOVEMBERPAPAVICTORJULIETT` (29) | `400 {"error":"guess must be letters A-Z"}` (too long) |
| `guess=golfnovemberpapavictorjuliett` (29) | `400 {"error":"guess must be letters A-Z"}` (too long) |
| **`guess=GNRVJ`** | **`200 {"correct":true}`** |

- The format is form-encoded `token` + `guess`. A correct guess returns only `{"correct":true}`, with no access code.

## Ruled out (with reasons)

- `a700b2` ASA4338 (7700 but parked at KLRD), `a13eae` FFT2323 (7600 blip), single-report 7700 blips,
  `N7700J` (registration decoy): decoys or noise.
- Blank callsigns, ms timestamps, vrate flicker: background noise on every aircraft.
- Readings `GNPVJ`, `GNPIVJ` and `GNPLVJ`: wrong, because stroke 7 is the R's leg, not its own letter.
- Ciphers or word-list matching: unnecessary. The answer is not an English word, probably a code made per token.
- Morse readings of leg lengths or sawtooth jumps: no fit.

## Open decisions waiting on the user

- None. The user sent the email (subject `Squawk!`, success code, repo link, cleaning notes, bonus pointer) on 2026-12-08.
  The repo was made public for it, so keep secrets out of every future commit.

## Next steps

1. Draft the two sentences on data cleaning (done in session 3 chat; see the session log) if the user wants changes.
2. Bonus visualisation **built**: `viz/radar.html` (self-contained, open in any browser). It is generated by
   `python -I scripts/build_radar.py data/traffic.norm.json viz/radar.template.html viz/radar.html`; edit the
   template, then rebuild. It replays the whole feed as a phosphor radar scope. Its Director view zooms to AAL3388 at
   the 7700 switch and rotates 34° after the G. Pen-down ink glows and finished letters fade. A readback panel builds
   G N R V J. Chrome blocks `file://` for the browser tool, so to test it serve `viz/` with `python -m http.server`.

## Gotchas

- `.env` (untracked) holds `EMAIL`, `BASE` and `TOKEN`. Never print or commit the token or the email.
- `/apply` is done (the user submitted it). Don't re-submit.
- The overview maps colour by squawk (orange 4436 / red 7700). The zoom and drawio diagrams colour by time.
- Run scripts with `python -I`. `plot_letters.py` adds its own directory to `sys.path` to import `plot_strokes`.

## Session log

- **2026-12-08 (session 1):** captured and decoded the page; got a token and `/traffic`; isolated `a201a6`;
  found the pen-up/pen-down banding; built the `check-guess` and `handoff` skills.
- **2026-12-08 (session 2):** guesses `emergency`, `gnpvj`, `GNPIVJ` and `GNPLVJ` were false; found `/check`'s length limit.
- **2026-12-08 (session 3):** found the ~34° rotation (leg headings on 45° steps), saw that stroke 6 (no hold)
  joins strokes 5+7 into an R, and read **GNRVJ**. `/check` said correct. The user explained the hiring context, submitted `/apply` themselves and got CLEARED.
  The user made the repo public and emailed ASI. The puzzle is complete.
