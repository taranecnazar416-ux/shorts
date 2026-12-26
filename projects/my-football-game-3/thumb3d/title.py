#!/usr/bin/env python3
"""Letter shapes of the title as clean polygons (needs shapely + fonttools) -> thumb3d/title.json. The outline is a real offset of the joined letters, so it has no spikes."""
import json, math, os
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont
from shapely import affinity
from shapely.geometry import Polygon
from shapely.ops import unary_union
HERE = os.path.dirname(os.path.abspath(__file__)); FN = os.path.join(HERE, "..", "..", "..", "tools", "assets", "InterDisplay-Black.otf"); f = TTFont(FN); gs, cm, up = f.getGlyphSet(), f.getBestCmap(), f["head"].unitsPerEm; CAP = f["OS/2"].sCapHeight / up


def glyph(ch, n=14):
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


def word(s, space=-.035, shear=9, grow=None):
    x, L = 0, []
    for i, ch in enumerate(s):
        if ch == " ": x += .20; continue
        g, w = glyph(ch); k = grow(i / max(1, len(s) - 1)) if grow else 1; g = affinity.scale(g, k, k, origin=(0, CAP / 2)); L.append(affinity.translate(g, x)); x += w * k + space
    L = [affinity.skew(g, xs=shear, origin=(0, 0)) for g in L]; b = unary_union(L).bounds; return [affinity.translate(g, -(b[0] + b[2]) / 2, -(b[1] + b[3]) / 2) for g in L]


def rings(g):
    out = []
    for p in (g.geoms if hasattr(g, "geoms") else [g]): out += [[list(map(lambda v: round(v, 5), c)) for c in list(r.coords)[:-1]] for r in [p.exterior, *p.interiors]]
    return out


def closed(g, r): return g.buffer(r, join_style="mitre", mitre_limit=2).buffer(-r, join_style="mitre", mitre_limit=2)


OUT = {}
for key, s, grow, space in (("fc27", "FC 27", None, -.03), ("mobile", "MOBILE", None, -.02), ("part3", "PART 3", None, 0)):
    L = word(s, space, grow=grow); g = unary_union(L); o1 = closed(g.buffer(.084, join_style="round", quad_segs=10), .13); o1 = unary_union([Polygon(p.exterior) for p in (o1.geoms if hasattr(o1, "geoms") else [o1])]); o2 = o1.buffer(.040, join_style="round", quad_segs=12)
    OUT[key] = dict(letters=[rings(l) for l in L], line=rings(o1.simplify(.0008)), glow=rings(o2.simplify(.0008)), size=[g.bounds[2] - g.bounds[0], g.bounds[3] - g.bounds[1]])
json.dump(OUT, open(os.path.join(HERE, "title.json"), "w")); print({k: [round(x, 3) for x in v["size"]] for k, v in OUT.items()})
