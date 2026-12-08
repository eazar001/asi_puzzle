"""Plot one aircraft's track: regional overview, zoom on the emergency phase, and altitude over time.

Usage: python -I scripts/plot_track.py data/traffic.norm.json a201a6 analysis/a201a6_track
Writes <out>.svg (vector, zoomable) and <out>.png (200 dpi).

Reports > OUTLIER_NM from both neighbours are drawn as separate markers, not joined into the line.
Vertical-rate spikes (|vr| >= SPIKE_FPM) are numbered in time order.
"""
import json
import math
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection

OUTLIER_NM = 5
SPIKE_FPM = 4000
EMERGENCY = "7700"
AIRPORTS = {"KLRD": (27.5438, -99.4616), "KMFE": (26.1758, -98.2386), "KCRP": (27.7704, -97.5012),
            "KCOT": (28.4567, -99.2203), "KBRO": (25.9068, -97.4259)}
RIO_GRANDE = [(28.0, -99.95), (27.75, -99.60), (27.50, -99.51), (27.10, -99.44), (26.91, -99.27),
              (26.56, -99.17), (26.40, -99.02), (26.38, -98.82), (26.10, -98.26), (25.95, -97.80)]
PHASE_COLOR = {"4436": "#E07B00", "7700": "#C9302C"}


def nm(a, b):
    return math.hypot((a["lat"] - b["lat"]) * 60, (a["lon"] - b["lon"]) * 60 * math.cos(math.radians(a["lat"])))


def classify(rs):
    outliers = [i for i in range(1, len(rs) - 1)
                if nm(rs[i], rs[i - 1]) > OUTLIER_NM and nm(rs[i], rs[i + 1]) > OUTLIER_NM]
    spikes = [i for i, r in enumerate(rs) if abs(r["vrate_fpm"]) >= SPIKE_FPM and i not in outliers]
    spikes = [i for k, i in enumerate(spikes) if k == 0 or i != spikes[k - 1] + 1]   # collapse duplicated row
    return outliers, spikes


def square_aspect(ax, lat):
    ax.set_aspect(1 / math.cos(math.radians(lat)))


def overview(ax, rs, track, outliers, spikes):
    ax.plot([p[1] for p in RIO_GRANDE], [p[0] for p in RIO_GRANDE], "--", color="#7EA6E0", lw=1.2, label="Rio Grande (approx.)")
    for name, (lat, lon) in AIRPORTS.items():
        ax.plot(lon, lat, "^", color="#1B1F24", ms=6)
        ax.annotate(name, (lon, lat), xytext=(4, 3), textcoords="offset points", fontsize=8)
    for sq, color in PHASE_COLOR.items():
        seg = [r for r in track if r["squawk"] == sq]
        ax.plot([r["lon"] for r in seg], [r["lat"] for r in seg], ".-", color=color, lw=1, ms=1.5, label=f"squawk {sq}")
    for k, i in enumerate(outliers):
        ax.plot(rs[i]["lon"], rs[i]["lat"], "P", color="#7B3FC4", ms=8, label="off-track report" if k == 0 else None)
        ax.annotate(chr(65 + k), (rs[i]["lon"], rs[i]["lat"]), xytext=(5, 4), textcoords="offset points",
                    color="#7B3FC4", fontsize=9, fontweight="bold")
    ax.plot(rs[0]["lon"], rs[0]["lat"], "o", color="#2E9E5B", ms=8, label=f"start {rs[0]['alt_ft']:,} ft")
    ax.plot(rs[-1]["lon"], rs[-1]["lat"], "s", color="#1B1F24", ms=7, label=f"end {rs[-1]['alt_ft']:,} ft")
    ax.set_title("Regional overview")
    ax.set_xlabel("longitude")
    ax.set_ylabel("latitude")
    ax.legend(fontsize=7, loc="lower right")
    square_aspect(ax, 27.5)
    ax.grid(alpha=0.3)


def zoom(ax, rs, track, spikes, fig):
    emerg = [r for r in track if r["squawk"] == EMERGENCY]
    t0, t1 = emerg[0]["ts"], emerg[-1]["ts"]
    pts = [(r["lon"], r["lat"]) for r in emerg]
    lc = LineCollection([[pts[i], pts[i + 1]] for i in range(len(pts) - 1)], cmap="viridis", lw=1.6)
    lc.set_array([(r["ts"] - t0) / 60 for r in emerg[:-1]])
    ax.add_collection(lc)
    cb = fig.colorbar(lc, ax=ax, fraction=0.04, pad=0.02)
    cb.set_label("minutes into 7700 phase")
    for n, i in enumerate(spikes, 1):
        r = rs[i]
        ax.plot(r["lon"], r["lat"], "o", mfc="white", mec="#1B1F24", ms=11, zorder=3)
        ax.annotate(str(n), (r["lon"], r["lat"]), ha="center", va="center", fontsize=7, fontweight="bold", zorder=4)
    ax.plot(emerg[0]["lon"], emerg[0]["lat"], ">", color="#2E9E5B", ms=9, label="7700 begins")
    ax.plot(rs[-1]["lon"], rs[-1]["lat"], "s", color="#1B1F24", ms=7, label="end")
    ax.autoscale()
    ax.set_title(f"Zoom: squawk {EMERGENCY} phase ({(t1 - t0) / 60:.0f} min), coloured by time; circles = vertical-rate spikes")
    ax.set_xlabel("longitude")
    ax.legend(fontsize=7, loc="upper right")
    square_aspect(ax, emerg[0]["lat"])
    ax.grid(alpha=0.3)


def altitude(ax, rs, track, outliers, spikes):
    t0 = rs[0]["ts"]
    for sq, color in PHASE_COLOR.items():
        seg = [r for r in track if r["squawk"] == sq]
        ax.plot([(r["ts"] - t0) / 60 for r in seg], [r["alt_ft"] for r in seg], ".", color=color, ms=2, label=f"squawk {sq}")
    for n, i in enumerate(spikes, 1):
        x, y = (rs[i]["ts"] - t0) / 60, rs[i]["alt_ft"]
        ax.annotate(f"{n}\n{rs[i]['vrate_fpm']:+,}", (x, y), xytext=(0, 14), textcoords="offset points",
                    ha="center", fontsize=6, arrowprops=dict(arrowstyle="-", lw=0.5))
    ax.set_title("Altitude over time (labels: spike # and vertical rate, fpm)")
    ax.set_xlabel("minutes since first report")
    ax.set_ylabel("altitude (ft)")
    ax.legend(fontsize=7)
    ax.grid(alpha=0.3)


def main(src, hexid, out):
    rs = [r for r in json.load(open(src, encoding="utf-8")) if r["hex"] == hexid]
    outliers, spikes = classify(rs)
    track = [r for i, r in enumerate(rs) if i not in set(outliers)]
    callsign = next(r["callsign"] for r in rs if r["callsign"])

    fig = plt.figure(figsize=(16, 14))
    gs = fig.add_gridspec(2, 2, height_ratios=[3, 1.2], width_ratios=[1, 1.25])
    overview(fig.add_subplot(gs[0, 0]), rs, track, outliers, spikes)
    zoom(fig.add_subplot(gs[0, 1]), rs, track, spikes, fig)
    altitude(fig.add_subplot(gs[1, :]), rs, track, outliers, spikes)
    fig.suptitle(f"{hexid} {callsign}: {len(rs)} reports, {len(spikes)} vertical-rate spikes, {len(outliers)} off-track reports",
                 fontsize=14, fontweight="bold")
    fig.tight_layout()
    fig.savefig(f"{out}.svg")
    fig.savefig(f"{out}.png", dpi=200)
    print(f"-> {out}.svg, {out}.png")


if __name__ == "__main__":
    main(*sys.argv[1:4])
