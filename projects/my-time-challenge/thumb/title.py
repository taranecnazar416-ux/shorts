#!/usr/bin/env python3
"""Letter shapes of the three labels as clean polygons (needs shapely + fonttools) -> build/t3/title.json"""
import json, os
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont
from shapely import affinity
from shapely.geometry import Polygon
from shapely.ops import unary_union
HERE = os.path.dirname(os.path.abspath(__file__)); f = TTFont(os.path.join(HERE, "..", "fonts", "Bungee.ttf")); gs, cm, up = f.getGlyphSet(), f.getBestCmap(), f["head"].unitsPerEm


def glyph(ch, n=12):
    pen = DecomposingRecordingPen(gs); gs[cm[ord(ch)]].draw(pen); C, p = [], None
    for op, a in pen.value:
        if op == "moveTo": C.append([a[0]]); p = a[0]
        elif op == "lineTo": C[-1].append(a[0]); p = a[0]
        elif op == "curveTo":
            b, c, d = a; C[-1] += [tuple((1 - t) ** 3 * p[k] + 3 * (1 - t) ** 2 * t * b[k] + 3 * (1 - t) * t * t * c[k] + t ** 3 * d[k] for k in (0, 1)) for t in (i / n for i in range(1, n + 1))]; p = d
        elif op == "qCurveTo":
            q = [p] + list(a)
            for i in range(1, len(q) - 1):
                e = q[i + 1] if i == len(q) - 2 else tuple((q[i][k] + q[i + 1][k]) / 2 for k in (0, 1)); C[-1] += [tuple((1 - t) ** 2 * p[k] + 2 * (1 - t) * t * q[i][k] + t * t * e[k] for k in (0, 1)) for t in (j / n for j in range(1, n + 1))]; p = e
    P = [Polygon(c).buffer(0) for c in C if len(c) > 2]; P.sort(key=lambda s: -s.area); r = P[0]
    for q in P[1:]: r = r.difference(q) if r.contains(q.representative_point()) else r.union(q)
    return affinity.scale(r, 1 / up, 1 / up, origin=(0, 0)), gs[cm[ord(ch)]].width / up


def line(s, space=0.0, k=1.0):
    x, L = 0, []
    for ch in s:
        if ch == " ": x += .22; continue
        g, w = glyph(ch); L.append(affinity.translate(g, x)); x += w + space
    b = unary_union(L).bounds; return [affinity.scale(affinity.translate(g, -(b[0] + b[2]) / 2, -(b[1] + b[3]) / 2), k, k, origin=(0, 0)) for g in L]


def rings(g): return [[[round(v, 5) for v in c] for c in list(r.coords)[:-1]] for p in (g.geoms if hasattr(g, "geoms") else [g]) for r in [p.exterior, *p.interiors]]


OUT = {}
for key, rows in (("m10", [("10", 1.5, .52), ("MIN", .82, -.42)]), ("m30", [("30", 1.5, .52), ("MIN", .82, -.42)]), ("h1", [("1 HOUR", 1, 0)]), ("m10r", [("10 MIN", 1, 0)]), ("m30r", [("30 MIN", 1, 0)])):
    L = [affinity.translate(g, 0, dy) for s, k, dy in rows for g in line(s, .01, k)]; g = unary_union(L); o = g.buffer(.085, join_style="round", quad_segs=8).buffer(.06, join_style="mitre", mitre_limit=1.5).buffer(-.06, join_style="mitre", mitre_limit=1.5)
    o = unary_union([Polygon(p.exterior) for p in (o.geoms if hasattr(o, "geoms") else [o])]); o2 = o.buffer(.04, join_style="round", quad_segs=8); b = g.bounds; OUT[key] = dict(letters=[rings(l) for l in L], line=rings(o.simplify(.0008)), glow=rings(o2.simplify(.0008)), box=b)
json.dump(OUT, open(os.path.join(HERE, "..", "build", "t3", "title.json"), "w")); print({k: [round(x, 2) for x in v["box"]] for k, v in OUT.items()})
