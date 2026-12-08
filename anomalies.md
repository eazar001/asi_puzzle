# Data anomalies in the `/traffic` feed

The `/traffic` feed contains several deliberate traps. This file lists each one: its size across the whole feed, how it
affects the answer aircraft `a201a6` (AAL3388), and how it was handled. Counts come from
`data/traffic.raw.json` (untouched capture) and `data/traffic.norm.json` (made by `scripts/normalize.py`).

## Summary

| Anomaly | Whole feed (12,137 reports) | `a201a6` (755 reports) | Handling |
|---|---|---|---|
| Timestamps in milliseconds | 922 | **58** (51 in the 7700 phase, 7 in the 4436 phase) | ÷1000 in `normalize.py` |
| Blank callsign and metadata | 458 | **27** (25 in the 7700 phase, 2 in the 4436 phase) | Group by `hex`; kept |
| Callsign `AAL3388` on two airframes | `a201a6`, `a80abc` | `a80abc` overlaps it in time | Group by `hex` |
| Exact duplicate rows | 5 | **4** (all in the 7700 phase) | Kept, harmless |

## 1. Timestamps in milliseconds

- **What:** `ts` is normally a 10-digit Unix time in seconds. 922 reports have 13-digit millisecond values instead.
- **Check:** divided by 1000, they fall inside the same time window as the rest of the feed and onto each
  aircraft's own track (920 of 922 verified; see `CLAUDE.md`).
- **Effect on `a201a6`:** 58 reports. Left uncorrected, they would sort about 55,000 years into the future, so
  points would drop out of each letter and the pen-up/pen-down splits at altitude jumps would fall in the wrong places.
- **Handling:** `scripts/normalize.py` divides any `ts` ≥ 1e11 by 1000. It stores the result as a float, so the
  sub-second part is kept. In `analysis/aircraft/a201a6_AAL3388.txt` these rows show up as a fractional `ts`
  (for example `1792051619.639`).

## 2. Blank callsign and metadata

- **What:** 458 reports have empty `callsign`, `aircraft_type_icao`, `origin_airport_icao` and
  `destination_airport_icao`. The `hex` field is always present.
- **Effect on `a201a6`:** 27 reports carry hex `a201a6` exactly. 25 of them fall in the 7700 (letter-drawing) phase.
  If you filter by `callsign == "AAL3388"`, you lose them, which is why an early note counted "7700 on 620 of 728"
  where the true count by hex is 645 of 755.
- **On-track check:** for each report, the detour from the straight line between its neighbours in time:

  | Reports | Median detour | Worst |
  |---|---|---|
  | Blank callsign (27) | 0.000 nm | 0.79 nm |
  | Named, same aircraft | 0.000 nm | 0.27 nm (95th percentile) |

  So they are ordinary position reports with the labels stripped. They are not strays.
- **Handling:** group by `hex`. The per-aircraft tables in `analysis/aircraft/` show the callsign of these rows in
  parentheses, `(AAL3388)`, filled in from the same hex.

## 3. Shared callsign `AAL3388`

- **What:** two different transponders use the callsign `AAL3388`:

  | Hex | Type | Route | Squawk | Reports | Time span (Unix s) |
  |---|---|---|---|---|---|
  | `a201a6` | A319 | KLRD → KMFE | 4436, then 7700 | 755 | 1792051432 – 1792058901 |
  | `a80abc` | A321 | KELP → KBRO | 0335 | 185 | 1792056768 – 1792059208 |

- **Effect on `a201a6`:** the two flights overlap by about 36 minutes, the last part of the 7700 phase. If you filter
  by callsign, the two tracks interleave, and the points jump between them in the last letters.
- **Handling:** group by `hex`.

## 4. Exact duplicate rows

- **What:** 5 rows in the feed are byte-identical copies of another row.
- **Effect on `a201a6`:** 4 duplicate pairs (8 rows in all, as `HANDOFF.md` phrases it), all in the 7700 phase:

  | `ts` | Squawk | Altitude (ft) |
  |---|---|---|
  | 1792053135 | 7700 | 12,575 |
  | 1792053235 | 7700 | 12,475 |
  | 1792056595 | 7700 | 8,525 |
  | 1792058167 | 7700 | 7,925 |

- **Handling:** kept in `traffic.norm.json`. A repeated point adds nothing to a drawn path. The spike detection in
  `plot_track.py` and `drawio_track.py` collapses a duplicated row so it isn't counted twice.

## Other noise on `a201a6`, not needed for the answer

Listed in `HANDOFF.md`, none of it explained or needed for the answer: vertical-rate spikes at stroke boundaries,
5 off-track single reports (A–E), and about 12 sawtooth displaced reports. All of it looks like injected noise.

## Net effect

None of the anomalies changed the answer, because the analysis grouped by `hex` and used normalised timestamps
from the start. Without those two choices, the `a201a6` track would have lost 85 points (58 out of time order and
27 filtered out) and picked up 185 from another aircraft, and the letters `GNRVJ` would not be readable.
