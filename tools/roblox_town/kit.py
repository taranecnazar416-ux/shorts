"""Blocky-town building kit for Blender (bpy): materials, studs, characters, schools, fire, props."""
import math, os, random
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix, Euler
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, "..", "assets", "InterDisplay-Black.otf")
TMP = os.environ.get("TOWN_TMP", "/tmp")
D, C = bpy.data, bpy.context

def lin(c):
    """'#rrggbb' or sRGB tuple -> linear rgba"""
    if isinstance(c, str): c = [int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple((x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4) for x in c[:3]) + (1,)
def lerp(a, b, u): return a + (b - a) * u
def clamp(x, a=0., b=1.): return max(a, min(b, x))
def ease(u): u = clamp(u); return u * u * (3 - 2 * u)
def back(u): u = clamp(u); c = 1.9; return 1 + (c + 1) * (u - 1) ** 3 + c * (u - 1) ** 2
def mixc(a, b, u): return tuple(lerp(x, y, u) for x, y in zip(a, b))

# ---------------------------------------------------------------- materials
_m = {}
def mat(color, rough=.45, metal=0., emit=0., key=None):
    k = key or (color, rough, metal, emit)
    if k in _m: return _m[k]
    m = D.materials.new(str(k)); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = lin(color); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = lin(color); b.inputs["Emission Strength"].default_value = emit
    m.cycles.emission_sampling = "NONE"
    _m[k] = m; return m
def setm(m, color=None, emit=None, ecol=None):
    b = m.node_tree.nodes["Principled BSDF"]
    if color is not None: b.inputs["Base Color"].default_value = color
    if ecol is not None: b.inputs["Emission Color"].default_value = ecol
    if emit is not None: b.inputs["Emission Strength"].default_value = emit
def fire_mat():
    if "fire" in _m: return _m["fire"]
    m = D.materials.new("fire"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    o = nt.nodes.new("ShaderNodeOutputMaterial"); e = nt.nodes.new("ShaderNodeEmission"); i = nt.nodes.new("ShaderNodeObjectInfo")
    e.inputs[1].default_value = 1.25; nt.links.new(i.outputs["Color"], e.inputs[0]); nt.links.new(e.outputs[0], o.inputs[0])
    m.cycles.emission_sampling = "NONE"; _m["fire"] = m; return m
def smoke_mat():
    if "smoke" in _m: return _m["smoke"]
    m = mat("#555555", .9, key="smoke"); nt = m.node_tree; i = nt.nodes.new("ShaderNodeObjectInfo")
    nt.links.new(i.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"]); return m
def img_mat(path, key):
    if key in _m: return _m[key]
    m = D.materials.new(key); m.use_nodes = True; nt = m.node_tree
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = D.images.load(path)
    b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = .55
    nt.links.new(t.outputs[0], b.inputs["Base Color"]); _m[key] = m; return m

# ---------------------------------------------------------------- objects
_mesh = {}
def link(ob, parent=None):
    C.scene.collection.objects.link(ob)
    if parent: ob.parent = parent
    return ob
def empty(loc=(0, 0, 0), parent=None):
    o = D.objects.new("e", None); o.location = loc; return link(o, parent)
def box(size, loc=(0, 0, 0), m=None, parent=None, bev=.06, org=(0, 0, 0), rot=(0, 0, 0), seg=1):
    """bevelled box; org = offset of the box centre from the object's origin (for limb pivots)"""
    k = (tuple(round(s, 3) for s in size), bev, org, m.name if m else "", seg)
    me = _mesh.get(k)
    if me is None:
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
        for v in bm.verts: v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
        b = min(bev, min(size) * .45)
        if b > .004: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=b, segments=seg, affect="EDGES", profile=.5)
        for v in bm.verts: v.co += Vector(org)
        me = D.meshes.new("box"); bm.to_mesh(me); bm.free()
        if seg > 1:
            for p in me.polygons: p.use_smooth = True
        if m: me.materials.append(m)
        _mesh[k] = me
    o = D.objects.new("box", me); o.location = loc; o.rotation_euler = rot
    return link(o, parent)
def prism(w, d, h, loc, m, parent=None):
    """gable roof prism"""
    me = D.meshes.new("pr"); a, b = w / 2, d / 2
    me.from_pydata([(-a, -b, 0), (a, -b, 0), (0, -b, h), (-a, b, 0), (a, b, 0), (0, b, h)], [], [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)])
    me.materials.append(m); o = D.objects.new("pr", me); o.location = loc; return link(o, parent)
def cyl(r, h, loc, m, parent=None, rot=(0, 0, 0), n=20):
    k = ("cyl", r, h, m.name, n); me = _mesh.get(k)
    if me is None:
        bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=n, radius1=r, radius2=r, depth=h)
        me = D.meshes.new("cyl"); bm.to_mesh(me); bm.free(); me.materials.append(m); _mesh[k] = me
    o = D.objects.new("cyl", me); o.location = loc; o.rotation_euler = rot; return link(o, parent)
_font = None
def text(s, size, loc, m, parent=None, rot=(math.pi / 2, 0, 0), ext=.06, maxw=None):
    global _font
    if _font is None: _font = D.fonts.load(FONT)
    cu = D.curves.new("t", "FONT"); cu.body = s; cu.font = _font; cu.size = size; cu.extrude = ext
    cu.align_x = "CENTER"; cu.align_y = "CENTER"; cu.materials.append(m); cu.resolution_u = 3
    o = D.objects.new("t", cu); o.location = loc; o.rotation_euler = rot; link(o, parent)
    if maxw:
        C.view_layer.update(); w = o.dimensions.x
        if w > maxw: o.scale = (maxw / w,) * 3
    return o
def studs(x0, x1, y0, y1, z, color, skip=None, r=.3, h=.14):
    """one mesh with real studs on a 1-unit grid"""
    n = 10; ang = [2 * math.pi * i / n for i in range(n)]
    ring = [(math.cos(a) * r, math.sin(a) * r) for a in ang]; V, F = [], []
    for ix in range(int(x0), int(x1)):
        for iy in range(int(y0), int(y1)):
            cx, cy = ix + .5, iy + .5
            if skip and skip(cx, cy): continue
            b = len(V)
            V += [(cx + a, cy + c, z) for a, c in ring] + [(cx + a, cy + c, z + h) for a, c in ring]
            F += [(b + i, b + (i + 1) % n, b + n + (i + 1) % n, b + n + i) for i in range(n)] + [tuple(b + n + i for i in range(n))]
    me = D.meshes.new("studs"); me.from_pydata(V, [], F); me.materials.append(mat(color, .5))
    return link(D.objects.new("studs", me))

# ---------------------------------------------------------------- faces
def face_png(expr, skin, extra=""):
    p = os.path.join(TMP, f"face_{expr}_{skin[1:]}_{extra}.png")
    if not os.path.exists(p):
        S = 512; im = Image.new("RGB", (S, S), skin); d = ImageDraw.Draw(im); K = (28, 24, 30); W = (255, 255, 255)
        ex, ey = 128, 205
        def eyes(rx, ry, white=False, pr=20, dx=0, dy=0):
            for sx in (-1, 1):
                x = 256 + sx * ex * .8
                if white:
                    d.ellipse([x - rx, ey - ry, x + rx, ey + ry], fill=W, outline=K, width=9)
                    d.ellipse([x + dx - pr, ey + dy - pr, x + dx + pr, ey + dy + pr], fill=K)
                else:
                    d.ellipse([x - rx, ey - ry, x + rx, ey + ry], fill=K); d.ellipse([x - rx * .1, ey - ry * .7, x + rx * .6, ey - ry * .1], fill=W)
        def brows(inner, outer, y=112, w=17):
            for sx in (-1, 1): d.line([256 + sx * 60, y + inner, 256 + sx * 150, y + outer], fill=K, width=w)
        def mouth(kind):
            if kind == "smile": d.arc([150, 250, 362, 410], 20, 160, fill=K, width=17)
            if kind == "grin":
                d.chord([140, 225, 372, 435], 0, 180, fill=K); d.rectangle([165, 331, 347, 357], fill=W); d.ellipse([205, 380, 307, 432], fill=(225, 70, 80))
            if kind == "open": d.ellipse([196, 305, 316, 425], fill=K); d.ellipse([220, 372, 292, 420], fill=(225, 70, 80))
            if kind == "small": d.ellipse([226, 325, 286, 375], fill=K)
            if kind == "scream":
                d.rounded_rectangle([150, 285, 362, 480], 80, fill=K); d.ellipse([190, 400, 322, 476], fill=(225, 70, 80)); d.rectangle([195, 290, 317, 312], fill=W)
            if kind == "smug": d.arc([165, 250, 375, 400], 25, 130, fill=K, width=18)
            if kind == "wob": d.line([(170, 370), (200, 345), (230, 370), (260, 345), (290, 370), (320, 345), (345, 368)], fill=K, width=16, joint="curve")
            if kind == "teeth":
                d.rounded_rectangle([150, 315, 362, 410], 28, fill=W, outline=K, width=12)
                for x in range(192, 350, 42): d.line([x, 320, x, 405], fill=K, width=6)
                d.line([155, 362, 357, 362], fill=K, width=6)
        if expr == "happy": eyes(27, 42); mouth("grin")
        if expr == "smile": eyes(27, 42); mouth("smile")
        if expr == "talk": eyes(27, 42); mouth("open")
        if expr == "shock": eyes(56, 62, True, 16); brows(-28, -14, 100); mouth("small")
        if expr == "scream": eyes(58, 66, True, 13); brows(-38, 4, 100); mouth("scream")
        if expr == "panic": eyes(52, 58, True, 15, 6); brows(-30, 8, 104); mouth("wob")
        if expr == "smug": eyes(30, 30); brows(18, -12, 135); mouth("smug")
        if expr == "smugtalk": eyes(30, 30); brows(26, -16, 135); mouth("grin")
        if expr == "smugtalk2": eyes(30, 30); brows(26, -16, 135); mouth("teeth")
        if expr == "cool":
            d.rounded_rectangle([78, 150, 244, 262], 34, fill=K); d.rounded_rectangle([268, 150, 434, 262], 34, fill=K); d.rectangle([60, 158, 452, 184], fill=K)
            d.polygon([(105, 178), (150, 178), (120, 235)], fill=(95, 100, 120)); d.polygon([(295, 178), (340, 178), (310, 235)], fill=(95, 100, 120)); mouth("smug")
        if expr == "tears":
            eyes(54, 60, True, 15, 0, 14); brows(-34, 10, 104); mouth("scream")
            for x in (120, 352): d.rounded_rectangle([x, 262, x + 38, 512], 16, fill=(90, 185, 255))
        if "g" in extra:       # glasses
            for sx in (-1, 1): x = 256 + sx * 102; d.rounded_rectangle([x - 76, 138, x + 76, 272], 22, outline=(45, 45, 55), width=13)
            d.line([232, 190, 280, 190], fill=(45, 45, 55), width=13)
        if "m" in extra: d.polygon([(256, 268), (150, 322), (170, 334), (256, 312), (342, 334), (362, 322)], fill=(120, 120, 128))
        if "s" in extra: im = simple_face(expr, skin)
        im.save(p)
    return p
def simple_face(e, skin):
    """main character: tall oval eyes, small mouth"""
    S = 512; im = Image.new("RGB", (S, S), skin); d = ImageDraw.Draw(im); K = (62, 22, 26); T = (215, 88, 92)
    wide = e in ("shock", "scream", "panic", "tears"); h = {"happy": 62, "smile": 62, "talk": 62}.get(e, 78 if wide else 62)
    for sx in (-1, 1):
        x = 256 + sx * 92; w = 31 if not wide else 35
        d.rounded_rectangle([x - w, 205 - h, x + w, 205 + h], w, fill=K)
        d.ellipse([x - w + 8, 205 - h + 12, x + w - 18, 205 - h + 52], fill=(255, 255, 255))
        if wide: d.line([256 + sx * 52, 76, 256 + sx * 138, 104], fill=K, width=15)
        else: d.line([256 + sx * 60, 112, 256 + sx * 132, 106], fill=K, width=13)
    if e in ("neutral", "smile"): d.rounded_rectangle([222, 338, 290, 368], 14, fill=K)
    if e == "happy": d.chord([186, 262, 326, 412], 0, 180, fill=K); d.chord([216, 350, 296, 410], 0, 180, fill=T)
    if e == "talk": d.ellipse([206, 312, 306, 412], fill=K); d.ellipse([224, 366, 288, 408], fill=T)
    if e == "shock": d.ellipse([230, 330, 282, 386], fill=K)
    if e == "panic": d.line([(186, 366), (210, 346), (234, 366), (258, 346), (282, 366), (306, 346), (326, 362)], fill=K, width=17, joint="curve")
    if e in ("scream", "tears"): d.rounded_rectangle([184, 300, 328, 452], 62, fill=K); d.ellipse([208, 388, 304, 448], fill=T)
    if e == "tears":
        for x in (142, 326): d.rounded_rectangle([x, 286, x + 42, 512], 18, fill=(90, 185, 255))
    if e == "cool":
        for x in (70, 270): d.rounded_rectangle([x, 140, x + 172, 262], 40, fill=(28, 24, 34)); d.polygon([(x + 34, 160), (x + 78, 160), (x + 46, 226)], fill=(100, 108, 130))
        d.rectangle([40, 150, 472, 176], fill=(28, 24, 34)); d.arc([190, 290, 330, 392], 25, 130, fill=K, width=18)
    return im
def knit(color):
    """sweater: ribbed wool bump"""
    m = mat(color, .85, key=("knit", color)); nt = m.node_tree
    if "Bump" not in nt.nodes:
        tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); wv = nt.nodes.new("ShaderNodeTexWave"); bp = nt.nodes.new("ShaderNodeBump")
        wv.inputs["Scale"].default_value = 2.6; wv.inputs["Distortion"].default_value = 1.2; wv.inputs["Detail"].default_value = 1; wv.inputs["Detail Scale"].default_value = 5; bp.inputs["Strength"].default_value = .45; bp.inputs["Distance"].default_value = .05
        nt.links.new(tc.outputs["Object"], mp.inputs[0]); nt.links.new(mp.outputs[0], wv.inputs[0]); nt.links.new(wv.outputs[1], bp.inputs["Height"]); nt.links.new(bp.outputs[0], nt.nodes["Principled BSDF"].inputs["Normal"])
    return m
def messy_hair(parent, base, tip):
    """low-poly swept hair: faceted cap + spikes (own design: swept to his left, two cowlicks, light tips)"""
    r = random.Random(11); V, F, M = [], [], []; R = Vector((.84, .84, .8)); cz = .86; N = 11
    rows = [(1.42, .0), (1.15, .5), (.72, .86), (.3, 1.02), (-.12, 1.03)]      # (elevation, radius)
    ring = []
    for ri, (el, rad) in enumerate(rows):
        n = 1 if ri == 0 else N; ring.append(len(V))
        for i in range(n):
            a = 2 * math.pi * (i + .5 * (ri % 2)) / N; j = r.uniform(.95, 1.06); z = math.sin(el) if ri else 1.0
            front = -math.sin(a) > .35; zz = max(z, .42) if front and ri >= 3 else z       # raise the hairline over the face
            V.append((math.cos(a) * rad * R.x * j, math.sin(a) * rad * R.y * j, cz + zz * R.z * j))
    for i in range(N): F.append((0, ring[1] + i, ring[1] + (i + 1) % N)); M.append(0)
    for q in range(1, 4):
        for i in range(N):
            a, b, c, e = ring[q] + i, ring[q] + (i + 1) % N, ring[q + 1] + i, ring[q + 1] + (i + 1) % N
            if (q % 2): F += [(a, c, b), (b, c, e)]
            else: F += [(a, c, e), (a, e, b)]
            M += [0, 0]
    def spike(p, tipp, w, dirw, th=.16):           # p root, tip point, width along dirw
        p, tipp, dw = Vector(p), Vector(tipp), Vector(dirw).normalized() * w / 2; out = (p - Vector((0, 0, cz))).normalized() * th; b = len(V); mid = p.lerp(tipp, .62); k = .5
        V.extend([tuple(v) for v in (p - dw, p + dw, p + out, mid - dw * k, mid + dw * k, mid + out * .8, tipp)])
        F.extend([(b, b + 3, b + 5, b + 2), (b + 2, b + 5, b + 4, b + 1), (b, b + 1, b + 4, b + 3), (b + 3, b + 6, b + 5), (b + 5, b + 6, b + 4), (b + 3, b + 4, b + 6)]); M.extend([0, 0, 0, 1, 1, 1])
    for x, tx, tz, w in ((-.6, -.66, .74, .46), (-.32, -.2, .86, .46), (.0, .22, .80, .5), (.34, .55, .86, .46), (.6, .8, .66, .4)):   # fringe, swept sideways
        spike((x, -.62 + .25 * abs(x) ** 2, 1.42), (tx, -.86 + .3 * abs(tx) ** 2, tz + .1), w, (1, 0, 0), .2)
    for x in (-.5, 0, .5): spike((x, .74 - .3 * x * x, .75), (x * 1.15, .98, -.02), .56, (1, 0, 0))
    for s in (-1, 1): spike((s * .78, -.3, 1.1), (s * .84, -.42, .32), .42, (0, 1, 0)); spike((s * .82, .15, 1.05), (s * 1.02, .2, .22), .5, (0, 1, 0)); spike((s * .62, .55, 1.0), (s * .86, .85, .15), .5, (1, -s, 0))
    for x in (-.28, .28): spike((x, .8, 1.0), (x * 1.3, 1.12, .12), .52, (1, 0, 0))
    for p, t in (((-.42, .1, 1.5), (-.95, .25, 1.82)), ((.45, .15, 1.5), (1.0, .3, 1.75)), ((0, .5, 1.45), (.1, 1.12, 1.62)), ((.12, -.12, 1.6), (.5, -.2, 2.2)), ((-.1, .1, 1.6), (-.28, .2, 2.08))): spike(p, t, .42, (0, 1, 0) if abs(p[0]) > .2 else (1, .3, 0), .2)
    me = D.meshes.new("hair"); me.from_pydata(V, [], F); me.materials.append(mat(base, .5)); me.materials.append(mat(tip, .5)); me.polygons.foreach_set("material_index", M)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); return link(D.objects.new("hair", me), parent)

class Char:
    """R6-style block person, 5.3 units tall, faces -Y."""
    def __init__(s, loc=(0, 0, 0), rot=0, skin="#ffcc88", shirt="#e8352e", pants="#2457c5", hair="#5a3214", hat=None, extra="", face="happy", scale=1., style="short"):
        s.skin, s.extra = skin, extra; s.root = empty(loc); s.root.rotation_euler.z = rot; s.root.scale = (scale,) * 3; s.base = Vector(loc)
        S, T, P = mat(skin, .55), (knit(shirt) if style == "main" else mat(shirt, .5)), mat(pants, .5)
        s.body = empty((0, 0, 2), s.root)
        s.torso = box((2, 1, 2), (0, 0, 1), T, s.body, .08)
        s.neck = empty((0, 0, 2.0), s.body)
        main = style == "main"; w, h = .53, .53
        if main:                                   # classic rounded-cylinder head
            bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=40, radius1=.74, radius2=.74, depth=1.34)
            rim = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-4]; bmesh.ops.bevel(bm, geom=rim, offset=.24, segments=5, affect="EDGES", profile=.5)
            hm = D.meshes.new("head"); bm.to_mesh(hm); bm.free(); hm.materials.append(S)
            for p in hm.polygons: p.use_smooth = True
            s.head = link(D.objects.new("head", hm), s.neck); s.head.location = (0, 0, .69)
        else: s.head = box((1.36, 1.3, 1.3), (0, 0, .68), S, s.neck, .24, seg=3)
        me = D.meshes.new("face")
        n = 16 if main else 1; xs = [-w + 2 * w * i / n for i in range(n + 1)]; h = .41 if main else h      # face follows the head's curve
        yc = (lambda x: -math.sqrt(.746 ** 2 - x * x)) if main else (lambda x: -.656)
        me.from_pydata([(x, yc(x), z) for x in xs for z in (-h, h)], [], [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n)])
        uv = me.uv_layers.new(); v0 = .5 - h / 1.06 if main else 0
        for i in range(n):
            for j, c in enumerate([(i / n, v0), ((i + 1) / n, v0), ((i + 1) / n, 1 - v0), (i / n, 1 - v0)]): uv.data[i * 4 + j].uv = c
        if main:
            for p in me.polygons: p.use_smooth = True
        me.materials.append(S); s.faceob = link(D.objects.new("face", me), s.neck); s.faceob.location = (0, 0, .68)
        s.faceob.material_slots[0].link = "OBJECT"; s.cur = None; s.face(face)
        s.arm, s.leg = [], []
        for sx in (-1, 1):
            a = empty((sx * 1.5, 0, 1.75), s.body); box((.96, .96, 1.1), (0, 0, -.3), T, a, .08); box((.94, .94, .92), (0, 0, -1.3), S, a, .08); s.arm.append(a)
            l = empty((sx * .5, 0, 0), s.body); box((.97, .97, 1.96), (0, 0, -1), P, l, .08); box((1.0, 1.1, .35), (0, -.05, -1.83), mat("#2b2b33"), l, .06); s.leg.append(l)
        H = mat(hair, .6)
        if main:                                   # sweater details: collar, chest + sleeve stripes, cuffs
            messy_hair(s.neck, hair, "#ffe2a0"); cr, bl = knit("#fff4e0"), mat("#39a0e8", .8)
            cyl(.62, .2, (0, 0, 1.98), cr, s.body, n=24); box((2.04, 1.04, .34), (0, 0, 1.12), bl, s.body, .06); box((2.05, 1.05, .2), (0, 0, .1), cr, s.body, .06)
            for a in s.arm: box((1.0, 1.0, .2), (0, 0, -.1), bl, a, .05); box((1.03, 1.03, .24), (0, 0, -.76), cr, a, .06)
        elif style != "none":
            box((1.5, 1.42, .42), (0, .02, 1.3), H, s.neck, .12); box((1.5, .4, .95), (0, .56, .95), H, s.neck, .12)
            for i, x in enumerate((-.5, 0, .5)): box((.46, .3, .34), (x, -.62, 1.24 - .06 * (i % 2)), H, s.neck, .08)
            if style == "long":
                for x in (-.74, .74): box((.26, .9, 1.7), (x, .2, .55), H, s.neck, .08)
            if style == "spiky":
                for x, y in ((-.45, 0), (0, -.2), (.45, 0), (-.2, .4), (.25, .4)): box((.4, .4, .5), (x, y, 1.6), H, s.neck, .08, rot=(.2, x * .8, .5))
        if hat == "top":
            k = mat("#1d1d26", .35); box((2.0, 2.0, .16), (0, 0, 1.45), k, s.neck, .05); box((1.3, 1.3, 1.4), (0, 0, 2.1), k, s.neck, .08); box((1.36, 1.36, .3), (0, 0, 1.66), mat("#e2b227"), s.neck, .04)
        if hat == "cap":
            k = mat("#ff4133"); box((1.5, 1.45, .5), (0, .02, 1.38), k, s.neck, .15); box((1.2, .8, .14), (0, -.95, 1.2), k, s.neck, .05)
    def face(s, e):
        if e == s.cur: return
        s.cur = e; s.faceob.material_slots[0].material = img_mat(face_png(e, s.skin, s.extra), f"f_{e}_{s.skin}_{s.extra}")
    def tie(s, c="#d02030"):
        m = mat(c); box((.34, .1, 1.3), (0, -.54, 1.15), m, s.body, .03); box((.46, .12, .28), (0, -.55, 1.82), m, s.body, .03)
        w = mat("#ffffff"); box((1.0, .06, .5), (0, -.51, 1.78), w, s.body, .02)
    def pose(s, L=(0, 0), R=(0, 0), ll=0, rl=0, head=(0, 0, 0), lean=(0, 0, 0), up=0):
        """L/R=(raise forward, raise outward) in radians; L is the character's screen-left arm"""
        f = lambda a: -1 if a > 1.9 else 1           # overhead arms: outward lean flips sign
        s.arm[0].rotation_euler = (-L[0], L[1] * f(L[0]), 0); s.arm[1].rotation_euler = (-R[0], -R[1] * f(R[0]), 0)
        s.leg[0].rotation_euler.x = ll; s.leg[1].rotation_euler.x = rl
        s.neck.rotation_euler = head; s.body.rotation_euler = lean; s.body.location.z = 2 + up
    def idle(s, t, ph=0): b = math.sin(t * 5 + ph) * .05; s.pose((b, .08), (-b, .08), head=(0, 0, b * 1.5), up=0)
    def jump(s, t, ph=0, h=1.5):
        u = (t * 1.9 + ph) % 1; z = 4 * h * u * (1 - u); w = math.sin(t * 17 + ph) * .25
        s.pose((math.pi - .15 + w, .35), (math.pi - .15 - w, .35), .35 * math.sin(u * 6.28), -.35 * math.sin(u * 6.28), (-.12, 0, w * .5), up=z)
    def run(s, t, ph=0, sp=13, arms=None):
        a = math.sin(t * sp + ph); z = abs(math.cos(t * sp + ph)) * .25
        L, R = arms or ((a * 1.1, .1), (-a * 1.1, .1)); s.pose(L, R, a * .95, -a * .95, lean=(.18, 0, 0), up=z)
    def wave(s, t): s.pose((.05, .08), (math.pi - .2, .25 + .35 * math.sin(t * 14)), head=(0, .12 * math.sin(t * 5), 0))

# ---------------------------------------------------------------- particles
YEL, ORG, RED = lin("#ffe04a"), lin("#ff8a12"), lin("#f03a0c")
class Fire:
    def __init__(s, emit, n=110, size=1.5, h=7, seed=1, parent=None, spread=1.0, smoke=30, t0=0., wind=0.):
        r = random.Random(seed); s.t0, s.h, s.size, s.wind = t0, h, size, wind; fm, sm = fire_mat(), smoke_mat(); s.p, s.s = [], []
        def rec(o, lo, hi): return (o, r.uniform(lo, hi), r.random(), [(r.choice(emit), r.uniform(-spread, spread), r.uniform(-spread, spread), r.uniform(.55, 1.25), r.uniform(-3, 3)) for _ in range(9)])
        for i in range(n):
            o = box((1, 1, 1), (0, 0, -50), fm, parent, 0); o.visible_shadow = False; o.visible_diffuse = False; o.scale = (0, 0, 0); s.p.append(rec(o, .9, 1.7))
        for i in range(smoke):
            o = box((1, 1, 1), (0, 0, -50), sm, parent, .04); o.visible_shadow = False; o.scale = (0, 0, 0); s.s.append(rec(o, .3, .5))
    def update(s, t, k=1.):
        q = t - s.t0
        for lst, sm in ((s.p, 0), (s.s, 1)):
            for o, rate, off, tab in lst:
                ph = q * rate + off; n = math.floor(ph); a = ph - n
                if q <= 0 or a / rate > q or k <= 0: o.scale = (0, 0, 0); continue
                (ex, ey, ez), jx, jy, sz, rt = tab[n % 9]
                if not sm:
                    g = s.size * sz * min(1, a * 7) * (1 - a) ** .75 * k
                    o.location = (ex + jx * (1 - .45 * a) + s.wind * a * a, ey + jy * (1 - .45 * a), ez + s.h * sz * a * k + g * .3)
                    o.rotation_euler = (rt * .3 + a * 2, rt + a, rt * a); o.color = mixc(YEL, ORG, a / .38) if a < .38 else mixc(ORG, RED, min(1, (a - .38) / .45))
                else:
                    g = s.size * sz * 1.25 * min(1, a * 3) * (1 - max(0, a - .55) / .45) * min(1, k)
                    o.location = (ex + jx * 1.2 + (s.wind + 1.5) * a * 2, ey + jy + 1, ez + s.h * (.55 + 2.1 * a)); o.rotation_euler = (rt * .2, rt * a * .6, rt)
                    c = lerp(.012, .075, a); o.color = (c * .8, c * .92, c * 1.25, 1)
                o.scale = (g, g, g)
class Boom:
    """instant block explosion: flash cubes + sparks"""
    def __init__(s, loc, t0, R=7, n=34, seed=3, parent=None, light=True):
        r = random.Random(seed); s.t0, s.R, s.loc = t0, R, Vector(loc); s.p = []
        for i in range(n):
            o = box((1, 1, 1), (0, 0, -50), fire_mat(), parent, 0); o.visible_shadow = False; o.visible_diffuse = False; o.scale = (0, 0, 0)
            v = Vector((r.gauss(0, 1), r.gauss(0, 1), abs(r.gauss(.3, .8)))).normalized(); s.p.append((o, v, r.uniform(.4, 1.15), r.uniform(.5, 1), r.uniform(-4, 4)))
        s.L = None
        if light:
            l = D.lights.new("L", "POINT"); l.color = (1, .5, .15); l.shadow_soft_size = 1.5; s.L = link(D.objects.new("L", l), parent); s.L.location = s.loc + Vector((0, -R * .9, R * .6)); l.energy = 0
    def update(s, t, glow=9000):
        q = t - s.t0
        for o, v, sp, sz, rt in s.p:
            if q <= 0 or q > .95: o.scale = (0, 0, 0); continue
            d = s.R * sp * (1 - math.exp(-q * 6)); g = s.R * .42 * sz * min(1, q * 14) * max(0, 1 - q / .95) ** 1.3
            o.location = s.loc + v * d; o.scale = (g, g, g); o.rotation_euler = (rt * q, rt, rt * q * 2); o.color = mixc((3, 2.6, 1.7, 1), ORG, q / .2) if q < .2 else mixc(ORG, RED, (q - .2) / .6)
        if s.L: s.L.data.energy = 0 if q <= 0 else glow * (6 * math.exp(-q * 7) + .28 + .07 * math.sin(t * 31) + .05 * math.sin(t * 47))

# ---------------------------------------------------------------- school
class School:
    """Every wall is made of loose blocks, so it can blow apart."""
    def __init__(s, loc, name, wall="#d2452f", trim="#fff3dc", roof="#7a3f2a", W=20, Dp=10, Hh=10, seed=5, metal=False, t0=None, door_sign=None, rot=0):
        r = random.Random(seed); s.t0 = t0; s.root = empty(loc); s.root.rotation_euler.z = rot; s.parts = []; s.W, s.D, s.H = W, Dp, Hh
        mk = lambda c, tag: mat(c, .34 if metal else .5, .75 if metal else 0, key=f"sch{seed}{tag}{c}")
        s.mw, s.mw2, s.mt, s.mr = mk(wall, "w"), mk("#%02x%02x%02x" % tuple(int(int(wall[i:i + 2], 16) * .88) for i in (1, 3, 5)), "w2"), mk(trim, "t"), mk(roof, "r")
        s.mg = mat("#7fd4ff", .12, key=f"sch{seed}g"); s.tint = [(m, tuple(m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value)) for m in (s.mw, s.mw2, s.mt, s.mr, s.mg)]
        s.core = box((W - 2.2, Dp - 2.2, Hh * .62), (0, 0, Hh * .31), mat("#17100d", .9), s.root, 0)
        def add(size, p, m, w=1., bev=.07): s.parts.append([box(size, p, m, s.root, bev), Vector(p), w])
        for ix in range(W // 2):
            for iz in range(Hh // 2):
                x, z = -W / 2 + 1 + ix * 2, 1 + iz * 2
                win = iz in (1, 3) and ix % 2 == (0 if ix < W // 4 else 1) and abs(x) > 3
                m = s.mw if (ix + iz) % 2 else s.mw2
                add((1.98, 1, 1.98), (x, -Dp / 2 + .5, z), s.mg if win else m)
                if win: add((2.3, .3, .3), (x, -Dp / 2 - .1, z - 1.05), s.mt, bev=.04); add((.16, .2, 1.9), (x, -Dp / 2 - .02, z), s.mt, bev=.02); add((1.9, .2, .16), (x, -Dp / 2 - .02, z), s.mt, bev=.02)
        for sx in (-1, 1):
            for iy in range(1, Dp // 2):
                for iz in range(Hh // 2): add((1, 1.98, 1.98), (sx * (W / 2 - .5), -Dp / 2 + 1 + iy * 2, 1 + iz * 2), s.mg if (iz in (1, 3) and iy % 2) else (s.mw if (iy + iz) % 2 else s.mw2))
        for ix in range(W // 2 + 1):
            for iy in range(Dp // 2): add((1.98, 1.98, .7), (-W / 2 + ix * 2, -Dp / 2 + 1 + iy * 2, Hh + .35), s.mr)
        for ix in range(W // 2 + 1): add((1.98, .5, .7), (-W / 2 + ix * 2, -Dp / 2 - .25, Hh + .35), s.mt)
        # entrance
        for x in (-3, 3): add((1, 1, 7), (x, -Dp / 2 - 2, 3.5), s.mt)
        add((8, 3.4, .8), (0, -Dp / 2 - 1.2, 7.4), s.mt); g = prism(8.4, 3.4, 3, (0, -Dp / 2 - 1.2, 7.8), s.mw, s.root); s.parts.append([g, Vector(g.location), 1.])
        add((4.4, .5, 5.2), (0, -Dp / 2 - .1, 2.8), s.mt); dm = mk("#6b3a1c", "d")
        for x in (-1, 1): add((1.85, .4, 4.7), (x, -Dp / 2 - .3, 2.6), dm); add((.16, .3, .8), (x * .35, -Dp / 2 - .6, 2.6), mat("#ffd23c", .3, .6), bev=.03)
        s.steps = [box((7.5, 1.2, .35), (0, -Dp / 2 - 3.2, .18), s.mt, s.root), box((7.5, 1.2, .7), (0, -Dp / 2 - 2.2, .35), s.mt, s.root)]
        c = cyl(.95, .2, (0, -Dp / 2 - 2.95, 9.0), mat("#ffffff"), s.root, (math.pi / 2, 0, 0)); s.parts.append([c, Vector(c.location), 1.])
        for a, l in ((0, .65), (1.9, .45)): h = box((.12, .08, l), (0, -Dp / 2 - 3.1, 9.0), mat("#222222"), s.root, 0, org=(0, 0, l / 2), rot=(0, a, 0)); s.parts.append([h, Vector(h.location), 1.])
        # name board on the roof
        s.board = empty((0, -Dp / 2 - .2, Hh + 2.4), s.root); bw = min(W * .98, 19.5)
        box((bw, .6, 2.9), (0, 0, 0), mk("#fffffe", "bw"), s.board, .12); box((bw - .5, .62, 2.4), (0, -.03, 0), mk(wall, "b"), s.board, .1)
        s.tint += [(m, tuple(m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value)) for m in (mk("#fffffe", "bw"), mk(wall, "b"))]
        text(name, 1.9, (0, -.38, -.05), mat("#ffffff", .4, emit=.25), s.board, maxw=bw - 1.3); s.parts.append([s.board, Vector(s.board.location), 1.])
        cyl(.12, 7, (W / 2 - 1, 0, Hh + 4), mat("#dddddd"), s.root); s.flag = box((2.6, .1, 1.5), (W / 2 - 1, 0, Hh + 6.6), mat("#ffd23c"), s.root, .03, org=(1.3, 0, 0))
        if door_sign:
            b = empty((0, -Dp / 2 - .75, 3.6), s.root); box((3.9, .2, 1.9), (0, 0, 0), mat("#fff8e0"), b, .05); text(door_sign, .85, (0, -.13, 0), mat("#e02020"), b, maxw=3.4)
        s.fl = []
        for o, p, w in s.parts:                       # flight plan of every block
            top = p.z / Hh; fly = r.random() < (.95 if p.z > Hh else .15 + .5 * top) or o in (g, s.board)
            d = Vector((p.x * r.uniform(.5, 1.4) + r.gauss(0, 2.5), (p.y + 2) * r.uniform(.6, 1.6) - r.uniform(0, 7), 0)); v = Vector((d.x * .95, d.y * .95, r.uniform(8, 21) * (.5 + .6 * top)))
            v.y = max(v.y, -5)
            if o is g: v = Vector((-7, 7, 17))
            if o is s.board: v = Vector((3.5, -2.5, 15))
            s.fl.append((fly, v, Vector((r.uniform(-9, 9), r.uniform(-9, 9), r.uniform(-9, 9))), (p - Vector((0, 0, Hh))).length / 55))
        s.rot0 = [tuple(o.rotation_euler) for o, _, _ in s.parts]
        em = [(x, y, Hh * .75) for x in np.linspace(-W / 2 + 1.5, W / 2 - 1.5, 7) for y in (-Dp / 2 + 1, 0, Dp / 2 - 1)] + [(x, -Dp / 2 - .4, z) for x in np.linspace(-W / 2 + 2, W / 2 - 2, 6) for z in (2, 5.5)]
        s.fire = s.boom = None
        if t0 is not None: s.fire = Fire(em, 190, 1.65, 9, seed, s.root, 1.2, 54, t0 + .05); s.boom = Boom((0, -2, Hh), t0, 10, 44, seed, s.root)
    def flagwave(s, t): s.flag.rotation_euler = (0, .06 * math.sin(t * 7), .35 * math.sin(t * 5))
    def update(s, t, fire=1.):
        s.flagwave(t)
        if s.t0 is None: return
        q = t - s.t0; s.fire.update(t, fire * ease(q * 2.5) if q > 0 else 0); s.boom.update(t)
        u = ease(q / 1.6) * .82 if q > 0 else 0; ch = lin("#1c1412")
        for m, c in s.tint: setm(m, mixc(c, ch, u))
        for (o, p, _), (fly, v, w, dl), r0 in zip(s.parts, s.fl, s.rot0):
            tt = q - dl
            if tt <= 0 or not fly: o.location = p; o.rotation_euler = r0; continue
            G = 30; tl = (v.z + math.sqrt(max(0, v.z ** 2 + 2 * G * max(0, p.z - .6)))) / G; k = min(tt, tl); z = p.z + v.z * k - G * k * k / 2
            sl = (1 - math.exp(-(tt - tl) * 5)) * .22 if tt > tl else 0; hop = abs(math.sin(min(1, (tt - tl) / .3) * math.pi)) * .9 if tl < tt < tl + .3 else 0
            o.location = (p.x + v.x * (k + sl), p.y + v.y * (k + sl), max(z, .5 if o is not s.board else 1.0) + hop); o.rotation_euler = tuple(a + b * k for a, b in zip(r0, w))

# ---------------------------------------------------------------- icons & props
def thumb(scale=1., color="#1e8bff", dark="#1467d8"):
    """3D LIKE hand; origin = centre"""
    r = empty(); m = mat(color, .25); d = mat(dark, .25); w = mat("#ffffff", .4)
    box((1.1, 1.7, 2.7), (-2.35, 0, -.75), w, r, .12); box((2.6, 1.6, 2.6), (-.3, 0, -.75), m, r, .3, seg=2)
    for i in range(4): box((1.9 - .14 * abs(i - 1), 1.9, .72), (1.35 - .1 * i, 0, .45 - i * .74), m if i % 2 else d, r, .22, seg=2)
    box((1.05, 1.3, 2.6), (-.25, 0, 1.45), m, r, .3, rot=(0, .28, 0), seg=2); r.scale = (scale,) * 3; return r
class Trail:
    def __init__(s, n=22, size=1.6, seed=2, cols=("#ffffff", "#8fd0ff", "#ffe04a")):
        r = random.Random(seed); s.p = []
        for i in range(n):
            o = box((1, 1, 1), (0, 0, -50), fire_mat(), None, 0); o.visible_shadow = False; o.visible_diffuse = False; o.color = lin(r.choice(cols)); s.p.append((o, i / n, r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(.4, 1) * size))
    def update(s, pos, dirv, L, on=True):
        for o, u, a, b, z in s.p:
            g = z * (1 - u) if on else 0; o.scale = (g * .6, g * .6, g * 1.9); o.location = pos + dirv * (3.2 + L * u) + Vector((a * 1.7, 1.6 + b * .8, 0)); 
def tree(x, y, s=1., pal=("#2fa836", "#43c24a")):
    box((1 * s, 1 * s, 3.4 * s), (x, y, 1.7 * s), mat("#7b4a26", .7)); box((4 * s, 4 * s, 2.2 * s), (x, y, 4.2 * s), mat(pal[0], .6), None, .12); box((2.8 * s, 2.8 * s, 1.8 * s), (x, y, 6 * s), mat(pal[1], .6), None, .12); box((1.4 * s, 1.4 * s, 1 * s), (x, y, 7.3 * s), mat(pal[0], .6), None, .1)
def house(x, y, col, roof, s=1., rot=0):
    r = empty((x, y, 0)); r.rotation_euler.z = rot; r.scale = (s,) * 3; w = mat("#ffffff"); g = mat("#8fdcff", .15)
    box((9, 8, 7), (0, 0, 3.5), mat(col), r, .1); prism(10.4, 9, 4.2, (0, 0, 7), mat(roof), r); box((2, .3, 4), (0, -4.1, 2), mat("#7a431f"), r); box((1.2, 1.2, 3), (2.8, 1, 9.5), mat("#a05038"), r)
    for sx in (-2.9, 2.9): box((2.3, .25, 2.3), (sx, -4.05, 3.8), w, r); box((1.8, .3, 1.8), (sx, -4.1, 3.8), g, r)
    return r
def cloud(x, y, z, s=1., seed=0):
    r = random.Random(seed); m = mat("#ffffff", .9, emit=.35); e = empty((x, y, z))
    for i in range(5): o = box((r.uniform(4, 8) * s, 3 * s, r.uniform(1.8, 3.4) * s), ((i - 2) * 3 * s, r.uniform(-1, 1), r.uniform(-.4, .9) * s), m, e, .25); o.visible_shadow = False
    return e
def car(x, y, col, rot=0):
    r = empty((x, y, 0)); r.rotation_euler.z = rot; m = mat(col, .25); k = mat("#1c1c22")
    box((7, 3.4, 1.5), (0, 0, 1.5), m, r, .2); box((3.8, 3, 1.4), (-.2, 0, 2.9), m, r, .25); box((3.2, 3.1, .95), (-.2, 0, 2.9), mat("#a9e2ff", .1), r, .05)
    for a in (-2.2, 2.2):
        for b in (-1.6, 1.6): cyl(.8, .5, (a, b, .8), k, r, (math.pi / 2, 0, 0))
    return r

# ---------------------------------------------------------------- world
def reset(sky=("#bfe9ff", "#3a9bff"), sun=(3.6, "#fff0d2", (.85, .1, .55)), amb=.95):
    bpy.ops.wm.read_factory_settings(use_empty=True); _m.clear(); _mesh.clear(); global _font; _font = None
    s = C.scene; w = D.worlds.new("w"); s.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes["Background"]
    tc = nt.nodes.new("ShaderNodeTexCoord"); sp = nt.nodes.new("ShaderNodeSeparateXYZ"); cr = nt.nodes.new("ShaderNodeValToRGB")
    nt.links.new(tc.outputs["Generated"], sp.inputs[0]); nt.links.new(sp.outputs[2], cr.inputs[0]); nt.links.new(cr.outputs[0], bg.inputs[0])
    cr.color_ramp.elements[0].color = lin(sky[0]); cr.color_ramp.elements[1].color = lin(sky[1]); cr.color_ramp.elements[1].position = .55; bg.inputs[1].default_value = amb
    l = D.lights.new("sun", "SUN"); l.energy = sun[0]; l.color = lin(sun[1])[:3]; l.angle = .03; o = link(D.objects.new("sun", l)); o.rotation_euler = sun[2]
    cam = D.cameras.new("c"); co = link(D.objects.new("c", cam)); cam.sensor_fit = "VERTICAL"; cam.sensor_height = 24; cam.clip_end = 900; s.camera = co
    return co
def aim(cam, pos, tgt, fov=55, roll=0, shake=0, t=0):
    p, q = Vector(pos), Vector(tgt)
    if shake:
        j = Vector((math.sin(t * 61) + math.sin(t * 37 + 1), 0, math.sin(t * 53 + 2) + math.sin(t * 43))) * shake * .5; p = p + j; q = q + j * 1.3
    cam.location = p; cam.rotation_mode = "QUATERNION"; r = (q - p).to_track_quat("-Z", "Y").to_matrix() @ Matrix.Rotation(roll, 3, "Z"); cam.rotation_quaternion = r.to_quaternion(); cam.data.lens = 12 / math.tan(math.radians(fov) / 2)
def town(seed=1, road=True, front=-34, houses=True, stud=(-30, 30, -30, 14), green="#55c040", skip=None):
    r = random.Random(seed); box((400, 400, 1), (0, 100, -.5), mat(green, .6), None, 0)
    if road:
        box((400, 9, .12), (0, -20, .06), mat("#5b5f68", .8), None, 0)
        for x in range(-60, 61, 6): box((3, .5, .06), (x, -20, .14), mat("#ffffff"), None, 0)
        for y in (-14.6, -25.4): box((400, 1.8, .4), (0, y, .2), mat("#c9ccd2", .7), None, .05)
        box((7, 9, .14), (0, -9.5, .07), mat("#d9cfa8", .7), None, 0)
    sk = lambda x, y: (road and (-26.5 < y < -13.6 or (abs(x) < 3.6 and y > -14 and y < -5))) or (skip(x, y) if skip else False)
    studs(*stud, 0, green, sk)
    if houses:
        cols = [("#ffd35c", "#c9452f"), ("#7fc8ff", "#34539b"), ("#ff9d7a", "#7a3f2a"), ("#b9e56a", "#3f7a3a"), ("#e6a4ff", "#6a3a9b"), ("#ffffff", "#2f8f8a")]
        for i, x in enumerate((-52, -36, -22, 22, 36, 52)): a = cols[(i + seed) % 6]; house(x, r.uniform(12, 20), *a, s=1.15)
        for i in range(9): a = cols[(i * 5 + seed) % 6]; house(-64 + i * 16, 42 + r.uniform(-4, 4), *a, s=1.5)
        for x in (-17, 17, -29, 29, -44, 44): tree(x + r.uniform(-1, 1), r.uniform(4, 9), r.uniform(.9, 1.3))
    for i in range(7): h = r.uniform(8, 20); box((r.uniform(30, 50), 20, h), (-120 + i * 40, 120 + 4 * (i % 2), h / 2 - .3), mat(("#46ad3c", "#3b9a37")[i % 2], .7), None, .5)
    for i in range(6): cloud(-60 + i * 24 + r.uniform(-6, 6), 90, r.uniform(38, 66), r.uniform(1.1, 1.9), i)
