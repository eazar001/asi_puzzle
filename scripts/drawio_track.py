"""Render one aircraft's track as a draw.io map (equirectangular, cos(lat)-corrected).

Usage: python -I scripts/drawio_track.py data/traffic.norm.json a201a6 analysis/a201a6_track.drawio

Draws: the track split by squawk phase (reports >5 nm from both neighbours are excluded from the line
and plotted as lettered outliers), vertical-rate spikes (|vr| >= 4000 fpm) as numbered corner markers,
start/end, nearby airports, and an approximate Rio Grande / Gulf coast for orientation.
"""
import json
import math
import sys
from xml.sax.saxutils import escape

OUTLIER_NM = 5
SPIKE_FPM = 4000
WIDTH = 760
FRAME = dict(lat_min=25.95, lat_max=28.85, lon_min=-99.95, lon_max=-96.95)
AIRPORTS = {  # approx. published coordinates
    "KLRD Laredo": (27.5438, -99.4616), "KMFE McAllen": (26.1758, -98.2386),
    "KCRP Corpus Christi": (27.7704, -97.5012), "KCOT Cotulla": (28.4567, -99.2203),
    "KBRO Brownsville": (25.9068, -97.4259),
}
RIO_GRANDE = [(28.0, -99.95), (27.75, -99.60), (27.50, -99.51), (27.10, -99.44), (26.91, -99.27),
              (26.56, -99.17), (26.40, -99.02), (26.38, -98.82), (26.10, -98.26), (25.95, -97.80)]
COAST = [(25.96, -97.15), (26.60, -97.30), (27.20, -97.38), (27.60, -97.20), (27.85, -97.05), (28.10, -96.95)]
PHASE_COLOR = {"4436": "#E07B00", "7700": "#C9302C"}


def nm(a, b):
    return math.hypot((a["lat"] - b["lat"]) * 60, (a["lon"] - b["lon"]) * 60 * math.cos(math.radians(a["lat"])))


class Proj:
    def __init__(self, f):
        self.f = f
        kx = math.cos(math.radians((f["lat_min"] + f["lat_max"]) / 2))
        self.s = WIDTH / ((f["lon_max"] - f["lon_min"]) * kx)
        self.kx = kx
        self.height = (f["lat_max"] - f["lat_min"]) * self.s

    def xy(self, lat, lon):
        return (40 + (lon - self.f["lon_min"]) * self.kx * self.s, 80 + (self.f["lat_max"] - lat) * self.s)


class Doc:
    def __init__(self):
        self.cells, self.n = [], 1

    def nid(self):
        self.n += 1
        return f"c{self.n}"

    def line(self, pts, style, label=""):
        (x0, y0), (x1, y1) = pts[0], pts[-1]
        mids = "".join(f'<mxPoint x="{x:.1f}" y="{y:.1f}"/>' for x, y in pts[1:-1])
        self.cells.append(
            f'<mxCell id="{self.nid()}" value="{escape(label)}" style="endArrow=none;html=1;{style}" edge="1" parent="1">'
            f'<mxGeometry relative="1" as="geometry"><mxPoint x="{x0:.1f}" y="{y0:.1f}" as="sourcePoint"/>'
            f'<mxPoint x="{x1:.1f}" y="{y1:.1f}" as="targetPoint"/><Array as="points">{mids}</Array></mxGeometry></mxCell>')

    def box(self, x, y, w, h, label, style):
        self.cells.append(
            f'<mxCell id="{self.nid()}" value="{escape(label, {chr(34): "&quot;"})}" style="html=1;{style}" vertex="1" parent="1">'
            f'<mxGeometry x="{x:.1f}" y="{y:.1f}" width="{w}" height="{h}" as="geometry"/></mxCell>')

    def dot(self, x, y, d, label, style, label_pos="right"):
        lp = {"right": "labelPosition=right;align=left;", "top": "verticalLabelPosition=top;verticalAlign=bottom;"}[label_pos]
        self.box(x - d / 2, y - d / 2, d, d, label, f"{style};{lp}fontSize=12;")

    def xml(self):
        return ('<mxGraphModel adaptiveColors="auto"><root><mxCell id="0"/><mxCell id="1" parent="0"/>'
                + "".join(self.cells) + "</root></mxGraphModel>")


def main(src, hexid, dst):
    rs = [r for r in json.load(open(src, encoding="utf-8")) if r["hex"] == hexid]
    outlier = {i for i in range(1, len(rs) - 1) if nm(rs[i], rs[i - 1]) > OUTLIER_NM and nm(rs[i], rs[i + 1]) > OUTLIER_NM}
    spikes = [i for i, r in enumerate(rs) if abs(r["vrate_fpm"]) >= SPIKE_FPM and i not in outlier]
    spikes = [i for k, i in enumerate(spikes) if k == 0 or i != spikes[k - 1] + 1]  # collapse the duplicated row
    p, d = Proj(FRAME), Doc()
    cs = next(r["callsign"] for r in rs if r["callsign"])

    d.box(40, 20, WIDTH, 30, f"{hexid} {cs} - radar track", "text;fontSize=20;fontStyle=1;align=left;")
    d.box(40, 80, WIDTH, p.height, "", "rounded=0;fillColor=#F7F8FA;strokeColor=#D5DAE1;")
    d.line([p.xy(*q) for q in RIO_GRANDE], "strokeColor=#7EA6E0;strokeWidth=2;dashed=1;")
    d.box(*p.xy(26.62, -99.45), 150, 20, "Rio Grande (approx.)", "text;fontSize=11;fontColor=#4A78C2;")
    d.box(*p.xy(26.95, -97.75), 70, 20, "MEXICO", "text;fontSize=13;fontColor=#8A94A6;fontStyle=1;")
    d.line([p.xy(*q) for q in COAST], "strokeColor=#7EA6E0;strokeWidth=2;")
    d.box(*p.xy(26.9, -97.22), 110, 20, "Gulf coast (approx.)", "text;fontSize=11;fontColor=#4A78C2;")

    for name, (lat, lon) in AIRPORTS.items():
        x, y = p.xy(lat, lon)
        d.dot(x, y, 12, name, "shape=triangle;direction=north;fillColor=#1B1F24;strokeColor=none;fontColor=#1B1F24")

    # track: one polyline per squawk phase, every 3rd point plus every spike corner
    keep = [i for i in range(len(rs)) if i not in outlier]
    runs, cur = [], [keep[0]]
    for i in keep[1:]:
        if rs[i]["squawk"] != rs[cur[-1]]["squawk"]:
            runs.append(cur)
            cur = [cur[-1]]
        cur.append(i)
    runs.append(cur)
    for run in runs:
        pts = [i for k, i in enumerate(run) if k % 3 == 0 or i in spikes or k == len(run) - 1]
        sq = rs[run[-1]]["squawk"]
        d.line([p.xy(rs[i]["lat"], rs[i]["lon"]) for i in pts], f"strokeColor={PHASE_COLOR.get(sq, '#555')};strokeWidth=2;")

    for n, i in enumerate(spikes, 1):
        x, y = p.xy(rs[i]["lat"], rs[i]["lon"])
        d.dot(x, y, 16, "", "ellipse;fillColor=#FFFFFF;strokeColor=#1B1F24;strokeWidth=2")
        d.box(x - 8, y - 8, 16, 16, str(n), "text;fontSize=10;fontStyle=1;align=center;verticalAlign=middle;")
    for k, i in enumerate(sorted(outlier)):
        x, y = p.xy(rs[i]["lat"], rs[i]["lon"])
        d.dot(x, y, 14, chr(65 + k), "shape=cross;fillColor=#7B3FC4;strokeColor=none;fontColor=#7B3FC4;fontStyle=1", "top")

    sx, sy = p.xy(rs[0]["lat"], rs[0]["lon"])
    d.dot(sx, sy, 16, f"START {rs[0]['alt_ft']:,} ft", "ellipse;fillColor=#2E9E5B;strokeColor=none;fontColor=#1E7F3E;fontStyle=1")
    ex, ey = p.xy(rs[-1]["lat"], rs[-1]["lon"])
    d.dot(ex, ey, 14, f"END {rs[-1]['alt_ft']:,} ft (lost)", "rounded=0;fillColor=#1B1F24;strokeColor=none;fontStyle=1")

    ly = 80 + p.height + 16
    legend = ("<b>Legend</b>&nbsp; <font color='#E07B00'>━ squawk 4436</font> &nbsp; <font color='#C9302C'>━ squawk 7700</font>"
              " &nbsp; ⓝ vertical-rate spike (±1,200 ft step, turn) &nbsp; <font color='#7B3FC4'>✚</font> off-track report (A–E, &gt;20 nm away)"
              " &nbsp; ▲ airport")
    d.box(40, ly, WIDTH, 40, legend, "text;fontSize=12;align=left;verticalAlign=top;whiteSpace=wrap;")

    xml = d.xml()
    open(dst, "w", encoding="utf-8", newline="\n").write(xml)
    print(f"{len(xml)} bytes -> {dst}; spikes={len(spikes)} outliers={len(outlier)} runs={[rs[r[-1]]['squawk'] for r in runs]}")


if __name__ == "__main__":
    main(*sys.argv[1:4])
