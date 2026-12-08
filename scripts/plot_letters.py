"""Plot an aircraft's pen-down strokes as letters: north-up, sheared and rotated so the slant is upright.

Usage: python -I scripts/plot_letters.py data/traffic.norm.json a201a6 analysis/a201a6_letters_deskew.png

The letters lean on a 34-degree axis (all leg headings sit on 45-degree steps offset by ~33 degrees),
so "rotate -34deg" turns them upright. Pen-down = odd (low-band) strokes; stroke 6 is the pen-up hop
inside the R, shown dashed in the 5+6+7 panel.

Transform, per report: q' = R(-34deg) . S . (p - p0), an affine map from (lon, lat) to upright letters.
  to_nm:  x = (lon - LON0) * 60 * cos(LAT0),  y = (lat - LAT0) * 60   (1 deg lat = 60 nm; LAT0, LON0 = 27.9, -99.1,
          the 7700 box centre, passed to to_nm in main)
  frames: rotation by SLANT_DEG (length- and angle-preserving); the shear row is shown for comparison only.
Consecutive reports are joined by straight segments, no smoothing. Full derivation: scripts/PLOTTING.md.
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # python -I drops the script dir

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from plot_strokes import strokes

SLANT_DEG = 34
GROUPS = [("1", [1]), ("3", [3]), ("5", [5]), ("5+6+7", [5, 6, 7]), ("7", [7]), ("9", [9]), ("11", [11])]


def to_nm(leg, lat0, lon0):
    c = math.cos(math.radians(lat0))
    return [((r["lon"] - lon0) * 60 * c, (r["lat"] - lat0) * 60) for r in leg]


def frames():
    k = math.tan(math.radians(SLANT_DEG))
    ca, sa = math.cos(math.radians(SLANT_DEG)), math.sin(math.radians(SLANT_DEG))
    return [
        ("north-up", lambda x, y: (x, y)),
        (f"shear {SLANT_DEG}deg", lambda x, y: (x - y * k, y)),
        (f"rotate -{SLANT_DEG}deg", lambda x, y: (x * ca - y * sa, x * sa + y * ca)),
    ]


def main(src, hexid, out):
    rs = [r for r in json.load(open(src, encoding="utf-8")) if r["hex"] == hexid]
    _, legs = strokes(rs)
    modes = frames()
    fig, axes = plt.subplots(len(modes), len(GROUPS), figsize=(3 * len(GROUPS), 3.2 * len(modes)))
    for i, (mode, f) in enumerate(modes):
        for j, (name, ids) in enumerate(GROUPS):
            ax = axes[i][j]
            for s in ids:
                pts = [f(x, y) for x, y in to_nm(legs[s], 27.9, -99.1)]
                pen_down = s % 2 == 1
                ax.plot([p[0] for p in pts], [p[1] for p in pts], lw=2,
                        color="#C9302C" if pen_down else "#9AA5B1", ls="-" if pen_down else "--")
                ax.plot(*pts[0], "o", color="#2E9E5B")
                ax.plot(*pts[-1], "s", color="#1B1F24", ms=4)
            ax.set_aspect("equal")
            ax.set_title(f"{mode}: stroke {name}", fontsize=8)
            ax.tick_params(labelsize=5)
    fig.tight_layout()
    fig.savefig(out, dpi=90)


if __name__ == "__main__":
    main(*sys.argv[1:4])
