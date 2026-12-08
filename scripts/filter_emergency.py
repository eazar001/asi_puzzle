"""Keep every report from aircraft that squawked 7600 or higher at least once, sorted by time.

Usage: python -I scripts/filter_emergency.py data/traffic.norm.json analysis/emergency_aircraft

Input is the normalised feed (scripts/normalize.py): ts in seconds, already time-sorted.
Writes:
  <out>.json                      all flagged reports, one per line
  <out>.txt                       same, as an aligned table
  <out dir>/aircraft/<hex>_<callsign>.txt   one table per aircraft, with dt (s since its previous report)
Duplicates are kept.
"""
import json
import os
import sys
from collections import Counter

THRESHOLD = "7600"   # squawks are 4-digit strings, so string comparison orders them correctly
CALLSIGN_NOTE = "# callsign in (parentheses) = blank in this report, filled from the same hex"


def fmt_row(r: dict, callsign: dict[str, str]) -> str:
    cs = r["callsign"] or f"({callsign.get(r['hex'], '?')})"
    return (f"{r['ts']:>14.3f} {r['hex']:6} {cs:9} {r['squawk']:>4} {r['lat']:>9} {r['lon']:>10} "
            f"{r['alt_ft']:>6} {r['gs_kt']:>4} {r['track_deg']:>4} {r['vrate_fpm']:>6}")


HEADER = f"{'ts':>14} {'hex':6} {'callsign':9} {'sq':>4} {'lat':>9} {'lon':>10} {'alt':>6} {'gs':>4} {'trk':>4} {'vr':>6}"


def write_text(path: str, preamble: list[str], header: str, rows: list[str]) -> None:
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(preamble) + "\n" + header + "\n" + "\n".join(rows) + "\n")


def write_aircraft(path: str, hexid: str, reps: list[dict], callsign: dict[str, str]) -> None:
    first = next((r for r in reps if r["callsign"]), reps[0])
    squawks = Counter(r["squawk"] for r in reps)
    preamble = [
        f"# {hexid} {callsign.get(hexid, '?')}  {first['aircraft_type_icao']}  "
        f"{first['origin_airport_icao']} -> {first['destination_airport_icao']}",
        f"# {len(reps)} reports, {reps[0]['ts']} .. {reps[-1]['ts']} ({reps[-1]['ts'] - reps[0]['ts']:.0f} s)",
        "# squawks: " + ", ".join(f"{c} x{n}" for c, n in sorted(squawks.items())),
        CALLSIGN_NOTE,
        "# dt = seconds since this aircraft's previous report",
    ]
    rows, prev = [], None
    for r in reps:
        dt = "" if prev is None else f"{r['ts'] - prev:.3f}"
        rows.append(f"{dt:>8} {fmt_row(r, callsign)}")
        prev = r["ts"]
    write_text(path, preamble, f"{'dt':>8} {HEADER}", rows)


def main(src: str, out: str) -> None:
    reports = json.load(open(src, encoding="utf-8"))
    flagged = {r["hex"] for r in reports if r["squawk"] >= THRESHOLD}
    keep = [r for r in reports if r["hex"] in flagged]
    callsign = {r["hex"]: r["callsign"] for r in keep if r["callsign"]}

    with open(f"{out}.json", "w", encoding="utf-8", newline="\n") as f:
        f.write("[\n" + ",\n".join("  " + json.dumps(r, separators=(", ", ": ")) for r in keep) + "\n]\n")
    write_text(f"{out}.txt",
               [f"# {len(keep)} reports from {len(flagged)} aircraft that squawked >= {THRESHOLD}; sorted by time (s)",
                CALLSIGN_NOTE],
               HEADER, [fmt_row(r, callsign) for r in keep])

    ac_dir = os.path.join(os.path.dirname(out), "aircraft")
    os.makedirs(ac_dir, exist_ok=True)
    for h in sorted(flagged, key=lambda h: callsign.get(h, h)):
        reps = [r for r in keep if r["hex"] == h]
        path = os.path.join(ac_dir, f"{h}_{callsign.get(h, 'unknown')}.txt")
        write_aircraft(path, h, reps, callsign)
        print(f"{h} {callsign.get(h, '?'):8} {len(reps):4} reports -> {path}")
    print(f"total {len(keep)} reports -> {out}.json, {out}.txt")


if __name__ == "__main__":
    main(*sys.argv[1:3])
