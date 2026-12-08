"""Build the radar-scope replay: pack the feed into viz/radar.template.html -> viz/radar.html.

Usage: python -I scripts/build_radar.py data/traffic.norm.json viz/radar.template.html viz/radar.html

The page is self-contained (data inlined), so it opens from disk with no server.
For the emergency aircraft each report carries its stroke number (scripts/plot_strokes.py), and
off-track single reports are dropped, so the page can draw pen-down ink and build the letters.
"""
import collections
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # python -I drops the script dir

from plot_strokes import strokes

WRITER = "a201a6"
# Pen-down strokes grouped into letters; stroke 6 is the pen lift inside the R (no hold).
LETTERS = [("G", [1]), ("N", [3]), ("R", [5, 6, 7]), ("V", [9]), ("J", [11])]
SLANT_DEG = 34

# Approximate airport positions, for orientation only.
AIRPORTS = {
    "KLRD": (27.544, -99.462), "KMFE": (26.176, -98.239), "KSAT": (29.534, -98.470),
    "KBRO": (25.907, -97.426), "KCRP": (27.770, -97.501), "MMMY": (25.779, -100.107),
    "KAUS": (30.195, -97.670), "KHDO": (29.360, -99.175), "KCOT": (28.458, -99.220),
    "KSSF": (29.337, -98.471), "KVCT": (28.853, -96.919), "KBAZ": (29.705, -98.042),
    "KALI": (27.741, -98.027), "KHBV": (27.350, -98.737), "KPEZ": (28.954, -98.520),
    "MMNL": (27.444, -99.571),
}


def most_common(values):
    values = [v for v in values if v]
    return collections.Counter(values).most_common(1)[0][0] if values else ""


def pack_aircraft(rs, t0):
    if rs[0]["hex"] == WRITER:
        track, legs = strokes(rs)
        stroke_of = {id(r): k for k, leg in enumerate(legs) for r in leg}
        rs = track
    else:
        stroke_of = {}
    return {
        "hex": rs[0]["hex"],
        "cs": most_common(r["callsign"] for r in rs),
        "type": most_common(r["aircraft_type_icao"] for r in rs),
        "from": most_common(r["origin_airport_icao"] for r in rs),
        "to": most_common(r["destination_airport_icao"] for r in rs),
        "t": [round(r["ts"] - t0, 1) for r in rs],
        "lat": [round(r["lat"], 4) for r in rs],
        "lon": [round(r["lon"], 4) for r in rs],
        "alt": [r["alt_ft"] for r in rs],
        "gs": [r["gs_kt"] for r in rs],
        "sq": [r["squawk"] for r in rs],
        **({"stroke": [stroke_of[id(r)] for r in rs]} if stroke_of else {}),
    }


def main(src, template, out):
    reports = json.load(open(src, encoding="utf-8"))
    t0 = min(r["ts"] for r in reports)
    by_hex = collections.defaultdict(list)
    for r in reports:
        by_hex[r["hex"]].append(r)
    data = {
        "t0": t0,
        "tEnd": max(r["ts"] for r in reports) - t0,
        "writer": WRITER,
        "letters": [{"ch": ch, "strokes": ids} for ch, ids in LETTERS],
        "slant": SLANT_DEG,
        "airports": AIRPORTS,
        "aircraft": [pack_aircraft(rs, t0) for rs in by_hex.values()],
    }
    html = open(template, encoding="utf-8").read()
    marker = "/*__DATA__*/null"
    assert html.count(marker) == 1, "template must contain the data marker exactly once"
    html = html.replace(marker, json.dumps(data, separators=(",", ":")))
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"wrote {out}: {len(data['aircraft'])} aircraft, {len(html) / 1024:.0f} KiB")


if __name__ == "__main__":
    main(*sys.argv[1:4])
