"""Render one aircraft's squawk-7700 phase as a draw.io map (x = lon*cos(mean_lat), y = -lat).

Usage: python -I scripts/drawio_7700.py data/traffic.norm.json a201a6 analysis/a201a6_7700.drawio

Window: first squawk-7700 report through the last report. Off-track reports (>5 nm from both
neighbours, computed over the aircraft's full track) are left out of the path and drawn as lettered
markers when they fall in the window. The path is split into equal-time segments coloured on a
purple->yellow ramp; |vrate| >= 4000 fpm spikes are numbered white circles.
"""
import json
import math
import sys
from xml.sax.saxutils import escape

OUTLIER_NM = 5
SPIKE_FPM = 4000
EMERGENCY = "7700"
WIDTH = 760
LEFT, TOP, PAD_DEG = 60, 70, 0.01
INSET_W = 220
SPIKE_D = 16
RAMP = ["#440154", "#414487", "#2A788E", "#22A884", "#7AD151", "#E8D21D"]  # viridis-like, last darkened for contrast
TITLE_FMT = "{hexid} {callsign}: squawk 7700 phase only"


def esc(s):
    return escape(str(s), {'"': "&quot;"})


def nm(a, b):
    return math.hypot((a["lat"] - b["lat"]) * 60, (a["lon"] - b["lon"]) * 60 * math.cos(math.radians(a["lat"])))


def off_track(rs):
    return {i for i in range(1, len(rs) - 1)
            if nm(rs[i], rs[i - 1]) > OUTLIER_NM and nm(rs[i], rs[i + 1]) > OUTLIER_NM}


def nice_step(span, target=5):
    raw = span / target
    mag = 10 ** math.floor(math.log10(raw))
    return next(m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw)


class Proj:
    """Equirectangular projection fitted to a lat/lon box, WIDTH px wide, true aspect."""

    def __init__(self, lat_min, lat_max, lon_min, lon_max, mean_lat, width=WIDTH, left=LEFT, top=TOP):
        self.lat_min, self.lat_max, self.lon_min, self.lon_max = lat_min, lat_max, lon_min, lon_max
        self.kx = math.cos(math.radians(mean_lat))
        self.s = width / ((lon_max - lon_min) * self.kx)
        self.height = (lat_max - lat_min) * self.s
        self.left, self.top = left, top

    def xy(self, lat, lon):
        return self.left + (lon - self.lon_min) * self.kx * self.s, self.top + (self.lat_max - lat) * self.s


class Doc:
    def __init__(self):
        self.cells, self.n = [], 1

    def nid(self):
        self.n += 1
        return f"c{self.n}"

    def line(self, pts, style):
        (x0, y0), (x1, y1) = pts[0], pts[-1]
        mids = "".join(f'<mxPoint x="{x:.1f}" y="{y:.1f}"/>' for x, y in pts[1:-1])
        self.cells.append(
            f'<mxCell id="{self.nid()}" value="" style="{esc("endArrow=none;html=1;" + style)}" edge="1" parent="1">'
            f'<mxGeometry relative="1" as="geometry"><mxPoint x="{x0:.1f}" y="{y0:.1f}" as="sourcePoint"/>'
            f'<mxPoint x="{x1:.1f}" y="{y1:.1f}" as="targetPoint"/><Array as="points">{mids}</Array></mxGeometry></mxCell>')

    def box(self, x, y, w, h, label, style):
        self.cells.append(
            f'<mxCell id="{self.nid()}" value="{esc(label)}" style="{esc("html=1;" + style)}" vertex="1" parent="1">'
            f'<mxGeometry x="{x:.1f}" y="{y:.1f}" width="{w}" height="{h}" as="geometry"/></mxCell>')

    def dot(self, x, y, d, label, style, label_pos="right"):
        lp = {"right": "labelPosition=right;align=left;spacingLeft=4;",
              "top": "verticalLabelPosition=top;verticalAlign=bottom;"}[label_pos]
        self.box(x - d / 2, y - d / 2, d, d, label, f"{style};{lp}fontSize=12;")

    def xml(self):
        return ('<mxGraphModel adaptiveColors="auto"><root><mxCell id="0"/><mxCell id="1" parent="0"/>'
                + "".join(self.cells) + "</root></mxGraphModel>")


def select(rs):
    """Return (path indices, outlier indices in window, spike indices) for the 7700 window."""
    start = next(i for i, r in enumerate(rs) if r["squawk"] == EMERGENCY)
    out = off_track(rs)
    window = range(start, len(rs))
    path = [i for i in window if i not in out]
    outliers = [i for i in window if i in out]
    spikes = [i for i in path if abs(rs[i]["vrate_fpm"]) >= SPIKE_FPM]
    same = lambda a, b: all(rs[a][k] == rs[b][k] for k in ("lat", "lon", "alt_ft", "vrate_fpm", "track_deg"))
    spikes = [i for k, i in enumerate(spikes) if k == 0 or not same(i, spikes[k - 1])]
    return start, path, outliers, spikes


def segments(rs, path, n):
    t0, t1 = rs[path[0]]["ts"], rs[path[-1]]["ts"]
    bounds = [t0 + (t1 - t0) * k / n for k in range(n + 1)]
    segs = [[] for _ in range(n)]
    for i in path:
        segs[min(n - 1, int((rs[i]["ts"] - t0) / (t1 - t0) * n))].append(i)
    for k in range(1, n):  # share the boundary point so the path stays continuous
        if segs[k] and segs[k - 1]:
            segs[k].insert(0, segs[k - 1][-1])
    return [(s, (bounds[k] - t0) / 60, (bounds[k + 1] - t0) / 60) for k, s in enumerate(segs) if len(s) > 1]


def place_spikes(pts, min_px=SPIKE_D + 2):
    """Fan out spike circles whose centres would overlap; returns (true xy, drawn xy) pairs."""
    placed = []
    for x, y in pts:
        cx, cy, k = x, y, 0
        while any(math.hypot(cx - px, cy - py) < min_px for _, (px, py) in placed):
            k += 1
            ang = math.radians(-45 + 60 * (k - 1))
            cx, cy = x + 22 * math.cos(ang), y + 22 * math.sin(ang)
        placed.append(((x, y), (cx, cy)))
    return placed


def draw_inset(d, rs, path, outliers, mean_lat, left, top):
    """True-scale locator: path bounding box plus the off-track reports A, B, ..."""
    idx = path + outliers
    lats, lons = [rs[i]["lat"] for i in idx], [rs[i]["lon"] for i in idx]
    q = Proj(min(lats) - PAD_DEG, max(lats) + PAD_DEG, min(lons) - PAD_DEG, max(lons) + PAD_DEG,
             mean_lat, INSET_W, left, top + 18)
    d.box(left, top, INSET_W + 60, 18, "Locator (true scale): off-track reports", "text;fontSize=11;fontStyle=1;align=left;")
    d.box(left, top + 18, INSET_W, round(q.height, 1), "", "rounded=0;fillColor=#FFFFFF;strokeColor=#D5DAE1;")
    plat, plon = [rs[i]["lat"] for i in path], [rs[i]["lon"] for i in path]
    (x0, y0), (x1, y1) = q.xy(max(plat), min(plon)), q.xy(min(plat), max(plon))
    d.box(x0, y0, round(x1 - x0, 1), round(y1 - y0, 1), "", "rounded=0;fillColor=#E3E7F0;strokeColor=#414487;")
    d.box(x0, y0 - 14, 80, 14, "main map", "text;fontSize=9;fontColor=#414487;align=left;verticalAlign=bottom;")
    for k, i in enumerate(outliers):
        d.dot(*q.xy(rs[i]["lat"], rs[i]["lon"]), 10, chr(65 + k),
              "shape=cross;fillColor=#C9302C;strokeColor=none;fontColor=#C9302C;fontStyle=1", "top")
    return q.height + 18


def draw_frame(d, p):
    d.box(LEFT, TOP, WIDTH, round(p.height, 1), "", "rounded=0;fillColor=#F7F8FA;strokeColor=#D5DAE1;")
    st = nice_step(p.lat_max - p.lat_min)
    lat = math.ceil(p.lat_min / st) * st
    while lat <= p.lat_max:
        x, y = p.xy(lat, p.lon_min)
        d.box(x - 56, y - 8, 52, 16, f"{lat:.2f}°N", "text;fontSize=10;fontColor=#5A626E;align=right;verticalAlign=middle;")
        d.line([(x - 4, y), (x, y)], "strokeColor=#B8C0CC;")
        lat += st
    st = nice_step(p.lon_max - p.lon_min)
    lon = math.ceil(p.lon_min / st) * st
    while lon <= p.lon_max:
        x, y = p.xy(p.lat_min, lon)
        d.box(x - 30, y + 5, 60, 16, f"{abs(lon):.2f}°W", "text;fontSize=10;fontColor=#5A626E;align=center;verticalAlign=top;")
        d.line([(x, y), (x, y + 4)], "strokeColor=#B8C0CC;")
        lon += st


def main(src, hexid, dst):
    rs = [r for r in json.load(open(src, encoding="utf-8")) if r["hex"] == hexid]
    start, path, outliers, spikes = select(rs)
    lats, lons = [rs[i]["lat"] for i in path], [rs[i]["lon"] for i in path]
    mean_lat = sum(lats) / len(lats)
    p = Proj(min(lats) - PAD_DEG, max(lats) + PAD_DEG, min(lons) - PAD_DEG, max(lons) + PAD_DEG, mean_lat)
    d = Doc()
    callsign = next((rs[i]["callsign"] for i in path if rs[i]["callsign"]), "")
    t0 = rs[start]["ts"]

    d.box(LEFT, 20, WIDTH, 30, TITLE_FMT.format(hexid=hexid, callsign=callsign), "text;fontSize=20;fontStyle=1;align=left;")
    draw_frame(d, p)

    segs = segments(rs, path, len(RAMP))
    for (seg, _, _), color in zip(segs, RAMP):
        d.line([p.xy(rs[i]["lat"], rs[i]["lon"]) for i in seg], f"strokeColor={color};strokeWidth=2.5;")

    placed = place_spikes([p.xy(rs[i]["lat"], rs[i]["lon"]) for i in spikes])
    for (x, y), (cx, cy) in placed:
        if (cx, cy) != (x, y):
            d.line([(x, y), (cx, cy)], "strokeColor=#1B1F24;strokeWidth=1;")
            d.box(x - 2, y - 2, 4, 4, "", "ellipse;fillColor=#1B1F24;strokeColor=none;")
    for n, (_, (cx, cy)) in enumerate(placed, 1):
        h = SPIKE_D / 2
        d.box(cx - h, cy - h, SPIKE_D, SPIKE_D, str(n),
              "ellipse;fillColor=#FFFFFF;strokeColor=#1B1F24;strokeWidth=1.5;fontSize=9;fontStyle=1;align=center;verticalAlign=middle;")
    in_frame = [i for i in outliers if p.lat_min <= rs[i]["lat"] <= p.lat_max and p.lon_min <= rs[i]["lon"] <= p.lon_max]
    for i in in_frame:
        d.dot(*p.xy(rs[i]["lat"], rs[i]["lon"]), 12, chr(65 + outliers.index(i)),
              "shape=cross;fillColor=#C9302C;strokeColor=none;fontColor=#C9302C;fontStyle=1", "top")

    sx, sy = p.xy(rs[path[0]]["lat"], rs[path[0]]["lon"])
    d.dot(sx, sy, 14, f"7700 start {rs[path[0]]['alt_ft']:,} ft",
          "ellipse;fillColor=#2E9E5B;strokeColor=#FFFFFF;fontColor=#1E7F3E;fontStyle=1")
    last = rs[path[-1]]
    ex, ey = p.xy(last["lat"], last["lon"])
    d.dot(ex, ey, 12, f"END {last['alt_ft']:,} ft", "rounded=0;fillColor=#1B1F24;strokeColor=#FFFFFF;fontStyle=1")

    ly = TOP + p.height + 34
    if outliers:
        draw_inset(d, rs, path, outliers, mean_lat, LEFT, ly + 56)
    swatches = " &nbsp; ".join(f"<font color='{c}'>━━</font> {a:.0f}–{b:.0f}" for (_, a, b), c in zip(segs, RAMP))
    legend = (f"<b>Minutes after first 7700 report:</b> {swatches}<br>"
              "ⓝ |vertical rate| ≥ 4,000 fpm, in time order &nbsp; "
              "<font color='#C9302C'>✚</font> off-track report (&gt;5 nm from both neighbours), lettered in time order"
              + (f"; {len(outliers) - len(in_frame)} outside this map, all shown at true position in the locator below"
                 if outliers else "")
              + ". A leader line means the spike circle was moved off a position shared with another spike.")
    d.box(LEFT, ly, WIDTH, 50, legend, "text;fontSize=12;align=left;verticalAlign=top;whiteSpace=wrap;")

    xml = d.xml()
    with open(dst, "w", encoding="utf-8", newline="\n") as f:
        f.write(xml)
    span = (rs[-1]["ts"] - t0) / 60
    print(f"{len(xml)} bytes -> {dst}")
    print(f"window idx {start}..{len(rs) - 1} ({len(rs) - start} reports, {span:.1f} min); "
          f"path points={len(path)} excluded off-track={len(outliers)} spikes={len(spikes)} segments={len(segs)}")
    for k, i in enumerate(outliers):
        print(f"  {chr(65 + k)}: idx {i} t+{(rs[i]['ts'] - t0) / 60:.1f} min {rs[i]['lat']},{rs[i]['lon']}")
    for n, i in enumerate(spikes, 1):
        print(f"  spike {n}: idx {i} t+{(rs[i]['ts'] - t0) / 60:.1f} min vr={rs[i]['vrate_fpm']} alt={rs[i]['alt_ft']}"
              f" moved={placed[n - 1][0] != placed[n - 1][1]}")


if __name__ == "__main__":
    main(*sys.argv[1:4])
