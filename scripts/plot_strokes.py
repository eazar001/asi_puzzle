"""Draw an aircraft's track as one panel per altitude leg ("stroke"), all on the same map frame.

Usage: python -I scripts/plot_strokes.py data/traffic.norm.json a201a6 analysis/a201a6_strokes
Writes <out>.svg and <out>.png.

A new stroke starts wherever altitude jumps by more than ALT_JUMP_FT between consecutive reports.
Reports > OUTLIER_NM from both neighbours are dropped. Each panel shows the whole flight faintly in grey,
the stroke itself in colour with direction arrows, a green start dot and a black end square.
"""
import json
import math
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ALT_JUMP_FT = 500
OUTLIER_NM = 5


def nm(a, b):
    return math.hypot((a["lat"] - b["lat"]) * 60, (a["lon"] - b["lon"]) * 60 * math.cos(math.radians(a["lat"])))


def strokes(rs):
    out = {i for i in range(1, len(rs) - 1) if nm(rs[i], rs[i - 1]) > OUTLIER_NM and nm(rs[i], rs[i + 1]) > OUTLIER_NM}
    track = [r for i, r in enumerate(rs) if i not in out]
    legs = [[track[0]]]
    for a, b in zip(track, track[1:]):
        if abs(b["alt_ft"] - a["alt_ft"]) > ALT_JUMP_FT:
            legs.append([])
        legs[-1].append(b)
    return track, legs


def arrows(ax, leg, color, every=12):
    for k in range(every // 2, len(leg) - 1, every):
        a, b = leg[k], leg[k + 1]
        ax.annotate("", xy=(b["lon"], b["lat"]), xytext=(a["lon"], a["lat"]),
                    arrowprops=dict(arrowstyle="-|>", color=color, lw=1.2, mutation_scale=12))


def main(src, hexid, out):
    rs = [r for r in json.load(open(src, encoding="utf-8")) if r["hex"] == hexid]
    track, legs = strokes(rs)
    t0 = rs[0]["ts"]
    focus = [r for r in track if r["squawk"] == "7700"]     # frame on the 7700 box
    pad = 0.02
    xlim = (min(r["lon"] for r in focus) - pad, max(r["lon"] for r in focus) + pad)
    ylim = (min(r["lat"] for r in focus) - pad, max(r["lat"] for r in focus) + pad)
    aspect = 1 / math.cos(math.radians(sum(ylim) / 2))

    cols = 4
    rows = math.ceil(len(legs) / cols)
    fig, axes = plt.subplots(rows, cols, figsize=(4.6 * cols, 4.4 * rows))
    for k, ax in enumerate(axes.flat):
        if k >= len(legs):
            ax.axis("off")
            continue
        leg = legs[k]
        sq = "/".join(sorted({r["squawk"] for r in leg}))
        color = "#E07B00" if sq == "4436" else "#C9302C"
        ax.plot([r["lon"] for r in track], [r["lat"] for r in track], color="#D5DAE1", lw=0.6, zorder=1)
        ax.plot([r["lon"] for r in leg], [r["lat"] for r in leg], color=color, lw=2, zorder=2)
        arrows(ax, leg, color)
        ax.plot(leg[0]["lon"], leg[0]["lat"], "o", color="#2E9E5B", ms=7, zorder=3)
        ax.plot(leg[-1]["lon"], leg[-1]["lat"], "s", color="#1B1F24", ms=5, zorder=3)
        dur = (leg[-1]["ts"] - leg[0]["ts"]) / 60
        ax.set_title(f"stroke {k}  sq {sq}\n+{(leg[0]['ts'] - t0) / 60:.1f} min, {dur:.1f} min, "
                     f"{leg[0]['alt_ft']:,}->{leg[-1]['alt_ft']:,} ft", fontsize=9)
        ax.set_xlim(*xlim)
        ax.set_ylim(*ylim)
        ax.set_aspect(aspect)
        ax.tick_params(labelsize=6)
        ax.grid(alpha=0.25)
    fig.suptitle(f"{hexid}: track split at altitude jumps > {ALT_JUMP_FT} ft ({len(legs)} strokes). "
                 "Green = start, black = end, arrows = direction, grey = whole flight. "
                 "Stroke 0 (4436) runs off-frame.", fontsize=11)
    fig.tight_layout()
    fig.savefig(f"{out}.svg")
    fig.savefig(f"{out}.png", dpi=150)
    print(f"{len(legs)} strokes -> {out}.svg, {out}.png")


if __name__ == "__main__":
    main(*sys.argv[1:4])
