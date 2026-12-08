"""Keep every report from aircraft that squawked 7600 or higher at least once, sorted by time.

Usage: python -I scripts/filter_emergency.py data/traffic.raw.json analysis/emergency_aircraft

Writes <out>.json (one report per line) and <out>.txt (aligned table).
Duplicates are kept. Raw `ts` is unchanged; a `ts_s` field (ts in seconds) is added
because some reports are in milliseconds and sorting needs a single unit.
"""
import json
import sys

THRESHOLD = "7600"   # squawks are 4-digit strings, so string comparison orders them correctly


def ts_seconds(ts: int) -> float:
    return ts / 1000 if ts > 1e11 else ts


def main(src: str, out: str) -> None:
    reports = json.load(open(src, encoding="utf-8"))
    flagged = {r["hex"] for r in reports if r["squawk"] >= THRESHOLD}
    keep = [dict(r, ts_s=ts_seconds(r["ts"])) for r in reports if r["hex"] in flagged]
    keep.sort(key=lambda r: (r["ts_s"], r["hex"]))

    with open(f"{out}.json", "w", encoding="utf-8", newline="\n") as f:
        f.write("[\n" + ",\n".join("  " + json.dumps(r, separators=(", ", ": ")) for r in keep) + "\n]\n")

    callsign = {r["hex"]: r["callsign"] for r in keep if r["callsign"]}
    head = f"{'ts_s':>14} {'hex':6} {'callsign':8} {'sq':>4} {'lat':>9} {'lon':>10} {'alt':>6} {'gs':>4} {'trk':>4} {'vr':>6}"
    rows = [
        f"{r['ts_s']:>14.3f} {r['hex']:6} {(r['callsign'] or '(' + callsign.get(r['hex'], '?') + ')'):8} "
        f"{r['squawk']:>4} {r['lat']:>9} {r['lon']:>10} {r['alt_ft']:>6} {r['gs_kt']:>4} {r['track_deg']:>4} {r['vrate_fpm']:>6}"
        for r in keep
    ]
    with open(f"{out}.txt", "w", encoding="utf-8", newline="\n") as f:
        f.write(f"# {len(keep)} reports from {len(flagged)} aircraft that squawked >= {THRESHOLD}; sorted by time\n")
        f.write("# callsign in (parentheses) = blank in this report, filled from the same hex\n")
        f.write(head + "\n" + "\n".join(rows) + "\n")

    for h in sorted(flagged, key=lambda h: callsign.get(h, h)):
        n = sum(r["hex"] == h for r in keep)
        print(f"{h} {callsign.get(h, '?'):8} {n:4} reports")
    print(f"total {len(keep)} reports -> {out}.json, {out}.txt")


if __name__ == "__main__":
    main(*sys.argv[1:3])
