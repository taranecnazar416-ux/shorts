# Blender: every model of the game, built with code. Usage: python models.py geo|sky|light <out folder>
import bpy, bmesh, math, random, sys, os
from mathutils import Vector, Matrix, noise
JOB, OUT = sys.argv[-2], sys.argv[-1]; W, L, H, RC, RF, GW, GH, GD = 40, 54, 20, 14, 5, 11, 7.2, 8; R = random.Random(4); pi = math.pi
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; col = sc.collection
def mat(n, c, r=.5, m=0, e=0):
    M = bpy.data.materials.new(n); M.use_nodes = True; b = M.node_tree.nodes['Principled BSDF']; c = tuple(((c >> s & 255) / 255) ** 2.2 for s in (16, 8, 0)) if isinstance(c, int) else c; b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = r; b.inputs['Metallic'].default_value = m; M.diffuse_color = (*c, 1)
    if e: b.inputs['Emission Color'].default_value = (*c, 1); b.inputs['Emission Strength'].default_value = e
    return M
def obj(n, vs, fs, M, smooth=False, mods=()):
    me = bpy.data.meshes.new(n); me.from_pydata([tuple(v) for v in vs], [], fs); me.validate(); o = bpy.data.objects.new(n, me); col.objects.link(o); me.materials.append(M); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    for k, a in mods:
        q = o.modifiers.new(k, k); [setattr(q, x, y) for x, y in a.items()]
    if smooth: me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    return o
BEV = lambda w=.04, s=2: ('BEVEL', dict(width=w, segments=s, limit_method='ANGLE')); SUB = lambda k=1: ('SUBSURF', dict(levels=k, render_levels=k))
def box(n, c, s, M, bev=.04, rot=None, taper=1):
    v = [Vector((x * s[0] / 2 * (taper if z > 0 else 1), y * s[1] / 2 * (taper if z > 0 else 1), z * s[2] / 2)) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]; m = Matrix.Rotation(rot[1], 3, rot[0]) if rot else Matrix.Identity(3); return obj(n, [m @ p + Vector(c) for p in v], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], M, bev > 0, [BEV(bev)] if bev else ())
def loft(n, secs, M, k=20, sub=1, mods=()):       # rings of rounded rectangles along y
    v, f = [], []
    for y, w, a, b, e in secs:
        for i in range(k):
            t = i / k * 2 * pi; c, s = math.cos(t), math.sin(t); v.append((w * math.copysign(abs(c) ** (2 / e), c), y, (a + b) / 2 + (b - a) / 2 * math.copysign(abs(s) ** (2 / e), s)))
    for j in range(len(secs) - 1): f += [(j * k + i, j * k + (i + 1) % k, (j + 1) * k + (i + 1) % k, (j + 1) * k + i) for i in range(k)]
    f += [tuple(range(k)), tuple(range((len(secs) - 1) * k, len(secs) * k))]; return obj(n, v, f, M, True, [*mods, SUB(sub)])
def lathe(n, prof, M, k=28, axis='X', at=(0, 0, 0), smooth=True):   # profile (radius, along) turned around an axis
    v, f = [], []
    for r, z in prof:
        for i in range(k):
            a = i / k * 2 * pi; p = (r * math.cos(a), r * math.sin(a), z); p = {'X': (p[2], p[0], p[1]), 'Y': (p[0], p[2], p[1]), 'Z': p}[axis]; v.append(Vector(p) + Vector(at))
    for j in range(len(prof) - 1): f += [(j * k + i, j * k + (i + 1) % k, (j + 1) * k + (i + 1) % k, (j + 1) * k + i) for i in range(k)]
    return obj(n, v, f, M, smooth)
def ball(n, c, s, M, k=20): return lathe(n, [(max(1e-3, math.sin(j / k * pi)) * 1.0, -math.cos(j / k * pi)) for j in range(k + 1)], M, k + 4, 'Z') if s is None else xf(lathe(n, [(max(1e-3, math.sin(j / k * pi)), -math.cos(j / k * pi)) for j in range(k + 1)], M, k + 4, 'Z'), c, s)
def xf(o, c, s=(1, 1, 1), rot=None):
    m = Matrix.Translation(c) @ (Matrix.Rotation(rot[1], 4, rot[0]) if rot else Matrix.Identity(4)) @ Matrix.Diagonal((*s, 1)); o.data.transform(m); return o
def join(name, objs):
    for o in objs:                                   # apply modifiers, then one mesh
        if o.modifiers: dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data = me
    with bpy.context.temp_override(active_object=objs[0], selected_editable_objects=objs, selected_objects=objs, object=objs[0]): bpy.ops.object.join()
    objs[0].name = objs[0].data.name = name; return objs[0]
P = dict(paint=mat('paint', 0x8a3cff, .28, .35), accent=mat('accent', 0xffffff, .35), dark=mat('dark', 0x15151c, .6), chrome=mat('chrome', 0xd8dde6, .18, 1), glass=mat('glass', 0x10202e, .06, .5), tire=mat('tire', 0x17171a, .85), lamp=mat('lamp', 0xfff2c8, .3, 0, 4), tail=mat('tail', 0xff2418, .3, 0, 3), duck=mat('duck', 0xffcf12, .35), beak=mat('beak', 0xff7a12, .4), eye=mat('eye', 0x0a0a0c, .1), cone=mat('cone', 0xff5a14, .5), glow=mat('glow', 0xffffff, .4, 0, 5))
# ------------------------------------------------------------------ car: nose looks to +Y
def car():
    q = [loft('body', [(-2.02, .78, .46, .92, 4), (-1.9, .94, .36, 1.06, 5), (-1.2, 1.0, .30, 1.10, 6), (-.3, .97, .28, 1.02, 6), (.7, .99, .28, .98, 6), (1.45, .97, .30, .90, 6), (1.95, .90, .34, .76, 5), (2.16, .72, .42, .64, 4)], P['paint']),
         loft('roof', [(-1.12, .60, 1.46, 1.58, 4), (-.9, .72, 1.50, 1.70, 5), (-.3, .74, 1.54, 1.74, 5), (.12, .68, 1.50, 1.64, 4)], P['paint'])]
    q += [loft('cabin', [(-1.62, .60, .92, 1.08, 4), (-1.2, .76, .92, 1.50, 5), (-.35, .80, .92, 1.62, 5), (.22, .76, .92, 1.52, 5), (.92, .62, .86, .98, 4)], P['glass']), loft('scoop', [(.95, .30, .9, 1.02, 4), (1.1, .34, .88, 1.12, 5), (1.6, .26, .82, .95, 4)], P['dark']), box('st1', (-.42, .95, .985), (.16, 1.5, .03), P['accent'], .01, ('X', -.09)), box('st2', (.42, .95, .985), (.16, 1.5, .03), P['accent'], .01, ('X', -.09))]
    for x in (-1, 1):
        for y in (-1.25, 1.28):                       # chunky wheel arches
            v, f, n = [], [], 14
            for i in range(n + 1):
                a = pi * (-.06 + 1.12 * i / n)
                for r, dx in ((.60, 0), (.80, 0), (.80, .40), (.60, .46)): v.append((x * (.74 + dx), y + r * math.cos(a), .52 + r * math.sin(a)))
            for i in range(n): f += [(i * 4 + j, i * 4 + (j + 1) % 4, i * 4 + 4 + (j + 1) % 4, i * 4 + 4 + j) for j in range(4)]
            q.append(obj('arch', v, f + [(0, 1, 2, 3), (n * 4, n * 4 + 1, n * 4 + 2, n * 4 + 3)], P['paint'], True, [BEV(.05, 3)]))
        q += [box('skirt', (x * 1.0, 0, .36), (.16, 1.5, .2), P['dark']), box('post', (x * .62, -1.82, 1.28), (.08, .26, .5), P['dark'], .02, ('X', .25)), box('plate', (x * 1.02, -1.98, 1.62), (.07, .62, .34), P['paint'], .03), ball('lamp', (x * .62, 2.02, .70), (.20, .14, .13), P['lamp']), box('tail', (x * .60, -2.04, .82), (.42, .1, .13), P['tail'], .03), lathe('pipe', [(.10, 0), (.13, 0), (.13, .34), (.09, .34), (.09, .05)], P['chrome'], 16, 'Y', (x * .3, -2.28, .52)), box('mir', (x * .92, .35, 1.18), (.26, .14, .16), P['paint'], .04)]
    q += [box('wing', (0, -1.98, 1.60), (2.0, .52, .07), P['paint'], .03, ('X', -.14)), box('bump', (0, 2.12, .42), (1.5, .2, .16), P['dark'], .05), box('grill', (0, 2.10, .60), (.66, .16, .12), P['dark'], .03), box('diff', (0, -2.0, .40), (1.3, .24, .16), P['dark'], .04)]
    return join('car', q)
def truck():
    q = [loft('body', [(-2.12, .90, .44, .98, 7), (-2.0, .98, .36, 1.04, 8), (0, .99, .34, 1.06, 8), (1.2, .98, .36, 1.12, 8), (1.9, .95, .40, 1.08, 7), (2.12, .86, .50, .98, 6)], P['paint']), loft('cab', [(-.62, .74, 1.0, 1.70, 6), (-.45, .82, 1.0, 1.80, 7), (.45, .82, 1.0, 1.82, 7), (.72, .78, 1.0, 1.72, 6), (1.25, .74, 1.0, 1.14, 5)], P['glass']), loft('roof', [(-.66, .74, 1.76, 1.88, 5), (-.4, .84, 1.76, 1.92, 6), (.35, .84, 1.76, 1.92, 6), (.66, .74, 1.74, 1.84, 5)], P['paint']), box('bed', (0, -1.36, 1.05), (1.5, 1.3, .04), P['dark'], .01), box('gate', (0, -2.08, 1.16), (1.86, .13, .40), P['paint']), box('stripe', (0, 1.30, 1.135), (.5, 1.1, .03), P['accent'], .01, ('X', -.05)), box('bump', (0, 2.24, .52), (1.9, .22, .30), P['chrome'], .08), box('bumpb', (0, -2.26, .52), (1.9, .18, .24), P['chrome'], .07), box('grill', (0, 2.13, .80), (1.0, .1, .26), P['dark'], .03), box('rail', (0, -.80, 2.02), (1.62, .12, .12), P['dark'], .04), xf(lathe('spare', [(.18, -.13), (.40, -.15), (.44, 0), (.40, .15), (.18, .13)], P['tire'], 22, 'Z'), (0, -1.35, 1.24))]
    for i in range(6): q.append(box('g', (-.4 + i * .16, 2.19, .80), (.05, .04, .24), P['chrome'], .01))
    for x in (-1, 1):
        for y in (-1.25, 1.28):
            v, f, n = [], [], 8
            for i in range(n + 1):
                a = pi * (-.04 + 1.08 * i / n)
                for r, dx in ((.60, 0), (.78, 0), (.78, .42), (.60, .46)): v.append((x * (.74 + dx), y + r * math.cos(a) * 1.06, .52 + min(.70, r * math.sin(a) * 1.12)))
            for i in range(n): f += [(i * 4 + j, i * 4 + (j + 1) % 4, i * 4 + 4 + (j + 1) % 4, i * 4 + 4 + j) for j in range(4)]
            q.append(obj('arch', v, f + [(0, 1, 2, 3), (n * 4, n * 4 + 1, n * 4 + 2, n * 4 + 3)], P['dark'], True, [BEV(.05, 3)]))
        q += [box('side', (x * .92, -1.36, 1.18), (.13, 1.36, .36), P['paint']), box('leg', (x * .76, -.80, 1.54), (.11, .11, .98), P['dark'], .03), box('lamp', (x * .72, 2.10, .82), (.34, .12, .26), P['lamp'], .05), box('tail', (x * .80, -2.15, .86), (.22, .08, .26), P['tail'], .03), box('step', (x * 1.02, 0, .34), (.22, 1.5, .1), P['chrome'], .04), lathe('stack', [(.07, 0), (.09, 0), (.09, 1.0), (.06, 1.02), (.06, .9)], P['chrome'], 14, 'Z', (x * .60, -.66, 1.05)), box('mir', (x * .98, .72, 1.36), (.2, .1, .26), P['dark'], .03)] + [lathe('spot', [(.001, 0), (.12, 0), (.14, .08), (.001, .09)], P['lamp'], 14, 'Y', (x * (.22 + .36 * k), -.74, 2.14)) for k in (0, 1)]
    return join('truck', q)
def wheel():
    q = [lathe('tire', [(.36, -.17), (.50, -.20), (.56, -.15), (.575, 0), (.56, .15), (.50, .20), (.36, .17)], P['tire'], 30), lathe('rim', [(.37, -.16), (.40, -.18), (.40, .18), (.37, .16), (.34, .05)], P['chrome'], 30), lathe('hub', [(.001, .15), (.10, .15), (.12, .08), (.12, -.1), (.001, -.1)], P['accent'], 14)]
    for i in range(5): a = i / 5 * 2 * pi; q.append(box('sp', (.08, math.cos(a) * .22, math.sin(a) * .22), (.08, .12, .32), P['chrome'], .02, ('X', a - pi / 2)))
    for i in range(22):
        a = i / 22 * 2 * pi; q.append(box('tr', ((.09 if i % 2 else -.09), math.cos(a) * .575, math.sin(a) * .575), (.17, .07, .035), P['tire'], 0, ('X', a - pi / 2)))
    return join('wheel', q)
def duck():
    q = [ball('b', (0, 0, .30), (.36, .46, .30), P['duck']), ball('h', (0, .26, .72), (.27, .27, .26), P['duck']), xf(ball('t', (0, 0, 0), (.16, .24, .12), P['duck']), (0, -.42, .46), (1, 1, 1), ('X', -.7)), ball('k', (0, .54, .68), (.15, .17, .05), P['beak']), ball('k2', (0, .50, .63), (.12, .13, .04), P['beak'])]
    for x in (-1, 1): q += [ball('e', (x * .15, .46, .80), (.05, .04, .06), P['eye'], 10), xf(ball('w', (0, 0, 0), (.09, .28, .17), P['duck']), (x * .35, -.04, .36), (1, 1, 1), ('X', .3))]
    return join('duck', q)
def cone(): return join('cone', [box('c0', (0, 0, .05), (.86, .86, .1), P['cone'], .04), lathe('c1', [(.32, .1), (.25, .38)], P['cone'], 24, 'Z'), lathe('c2', [(.25, .38), (.17, .70)], P['accent'], 24, 'Z'), lathe('c3', [(.17, .70), (.08, 1.02), (.001, 1.04)], P['cone'], 24, 'Z')])
def soccer(r=1.85):                                     # 42 raised panels over a glowing core
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1); bm.verts.ensure_lookup_table(); A, B = [[], []], [[], []]
    for v in bm.verts:
        c = [f.calc_center_median().normalized() for f in v.link_faces]; n = v.co.normalized(); u = (c[0] - n * c[0].dot(n)).normalized(); w = n.cross(u); c.sort(key=lambda p: math.atan2(p.dot(w), p.dot(u))); V, F = A if len(c) == 5 else B; m = sum(c, Vector()) / len(c); k = len(c); b = len(V)
        for s, h in ((.90, .975), (.90, 1.0), (.80, 1.018)): V += [(m + (p - m) * s).normalized() * r * h for p in c]
        V.append(n * r * 1.024)
        for a in range(2): F += [(b + a * k + i, b + a * k + (i + 1) % k, b + a * k + k + (i + 1) % k, b + a * k + k + i) for i in range(k)]
        F += [(b + 2 * k + i, b + 2 * k + (i + 1) % k, b + 3 * k) for i in range(k)]
    bm.free(); return join('ball', [obj('p5', *A, P['paint']), obj('p6', *B, P['accent']), ball('core', (0, 0, 0), (r * .982,) * 3, P['glow'], 24)])
def weed():                                              # tumbleweed: a ball of messy twigs
    v, f = [], []
    for k in range(30):
        n = Vector((R.gauss(0, 1), R.gauss(0, 1), R.gauss(0, 1))).normalized(); u = n.orthogonal().normalized(); w = n.cross(u); r = R.uniform(.45, .72); c = n * R.uniform(-.55, .55); b = len(v); m = 13
        for i in range(m):
            a = i / m * 2 * pi; q = r * (1 + R.uniform(-.14, .14)); d = u * math.cos(a) + w * math.sin(a); p = c + d * q + n * R.uniform(-.09, .09)
            for e in range(3): z = e / 3 * 2 * pi; v.append(p + d * math.cos(z) * .028 + n * math.sin(z) * .028)
        for i in range(m): f += [(b + i * 3 + e, b + i * 3 + (e + 1) % 3, b + (i + 1) % m * 3 + (e + 1) % 3, b + (i + 1) % m * 3 + e) for e in range(3)]
    return obj('weed', v, f, mat('twig', 0xb98a4c, .9))
def pip(): return join('pip', [lathe('b', [(.001, 0), (.26, 0), (.30, .2), (.27, .55), (.12, .72), (.001, .74)], P['paint'], 9, 'Z'), ball('h', (0, 0, .95), (.22, .22, .23), P['beak'], 8)])
# ------------------------------------------------------------------ arena
def contour(o=0, step=2.0):                             # rounded rectangle, points with outward normal, exact points at the goal posts
    r = RC + o; w, l = W - RC, L - RC; pts = []
    def line(a, b, n, cuts=()):
        d = (Vector(b) - Vector(a)).length; ts = sorted({0, *[i / max(1, round(d / step)) for i in range(max(1, round(d / step)))], *cuts}); pts.extend([(*Vector(a).lerp(Vector(b), t), *n) for t in ts])
    def arc(cx, cy, a0): k = max(6, round(r * pi / 2 / step)); pts.extend([(cx + r * math.cos(a0 + i / k * pi / 2), cy + r * math.sin(a0 + i / k * pi / 2), math.cos(a0 + i / k * pi / 2), math.sin(a0 + i / k * pi / 2)) for i in range(k)])
    g = [(w - GW) / (2 * w), (w + GW) / (2 * w)]; line((w, l + r), (-w, l + r), (0, 1), g); arc(-w, l, pi / 2); line((-w - r, l), (-w - r, -l), (-1, 0)); arc(-w, -l, pi); line((-w, -l - r), (w, -l - r), (0, -1), g); arc(w, -l, 1.5 * pi); line((w + r, -l), (w + r, l), (1, 0)); arc(w, l, 0); return pts
def arena():
    C = contour(0, 2); n = len(C); pr = [(RF - RF * math.sin(i / 8 * pi / 2), RF - RF * math.cos(i / 8 * pi / 2)) for i in range(9)] + [(0, GH), (0, 10), (0, H - RF)] + [(RF - RF * math.cos(i / 6 * pi / 2), H - RF + RF * math.sin(i / 6 * pi / 2)) for i in range(1, 7)]; m = len(pr); v = [(x - nx * o, y - ny * o, z) for x, y, nx, ny in C for o, z in pr]; lo, hi = [], []
    for i in range(n):
        a, b = C[i], C[(i + 1) % n]; mouth = abs(a[1]) > L - .01 and abs(b[1]) > L - .01 and max(abs(a[0]), abs(b[0])) < GW + .01
        for j in range(m - 1):
            if not (mouth and pr[j + 1][1] < GH + .01): (lo if pr[j + 1][1] < 2.2 else hi).append((i * m + j, (i + 1) % n * m + j, (i + 1) % n * m + j + 1, i * m + j + 1))
    for sx in (-1, 1):
        for sy in (-1, 1): b = len(v); v += [(sx * GW, sy * (L - o), z) for o, z in pr[:9]] + [(sx * GW, sy * L, 0)]; lo += [(b + i, b + i + 1, b + 9) for i in range(8)]
    return obj('curb', v, lo, mat('curb', 0xe8d9c4, .5), True), obj('glasswall', v, hi, mat('glasswall', 0xffffff), True)
def goal():
    q = []
    for sy in (-1, 1):
        y0, y1 = sy * L, sy * (L + GD); M = P['accent']
        for x in (-1, 1): q += [box('post', (x * (GW + .25), y0, GH / 2), (.5, .6, GH + .5), M, .12)]
        q += [box('bar', (0, y0, GH + .25), (GW * 2 + 1, .6, .5), M, .12)]
    return join('posts', q)
def bowl():
    T = 12; sand, wood, dk = mat('sand', 0xe2b27c, .9), mat('wood', 0x8c4f2b, .8), mat('dkwood', 0x4a2a1c, .8); q = []; V, F, F2 = [], [], []; base = None
    for k in range(T):
        C0, C1 = contour(4 + k * 1.9, 2.2), contour(4 + (k + 1) * 1.9, 2.2); h = 1.4 + k * 1.15; h0 = -1 if k == 0 else h - 1.15; n = min(len(C0), len(C1)); C0 = contour(4 + k * 1.9, (4 + k * 1.9 + RC) * pi / 2 / 10); C1 = contour(4 + (k + 1) * 1.9, (4 + (k + 1) * 1.9 + RC) * pi / 2 / 10); C0, C1 = resample(C0, 150), resample(C1, 150)
        b = len(V); n = 150; V += [(x, y, h0) for x, y, *_ in C0] + [(x, y, h) for x, y, *_ in C0] + [(x, y, h) for x, y, *_ in C1]; ok = lambda i: k > 3 or not all(abs(C0[j % n][0]) < GW + 2.4 and abs(C0[j % n][1]) > L for j in (i, i + 1)); F += [(b + i, b + (i + 1) % n, b + n + (i + 1) % n, b + n + i) for i in range(n) if ok(i)]; F2 += [(b + n + i, b + n + (i + 1) % n, b + 2 * n + (i + 1) % n, b + 2 * n + i) for i in range(n) if ok(i)]
    b = len(V); C1 = resample(contour(4 + T * 1.9, 2), 150); hh = 1.4 + 11 * 1.15; V += [(x, y, z) for z in (hh, hh + 2.2) for x, y, *_ in C1] + [(x + nx * 1.4, y + ny * 1.4, z) for z in (hh + 2.2, -2) for x, y, nx, ny in C1]; W2 = [(b + r * 150 + i, b + r * 150 + (i + 1) % 150, b + r * 150 + 150 + (i + 1) % 150, b + r * 150 + 150 + i) for r in range(3) for i in range(150)]
    q = [obj('riser', V, F, wood), obj('tread', V, F2, sand), obj('rim', V, W2, sand)]
    for sy in (-1, 1): q += [box('gb', (0, sy * (L + 11.3), 2.6), (GW * 2 + 8, .6, 7.4), wood, .05)] + [box('gs', (x * (GW + 2.7), sy * (L + 7.6), 2.6), (1.6, 7.6, 6.6), sand, .05) for x in (-1, 1)]
    C = resample(contour(4 + T * 1.9 - .5, 2), 44)
    for i, (x, y, nx, ny) in enumerate(C):               # beams with cloth sails between them
        a = math.atan2(ny, nx); q.append(box('beam', (x, y, 11), (.6, .6, 26), dk, .06, ('Z', a))); q.append(box('beam2', (x - nx * 6.5, y - ny * 6.5, 24.4), (15, .4, .5), dk, .05, ('Z', a)))
        if i % 2 == 0:
            x2, y2, nx2, ny2 = C[(i + 1) % 44]; v = []; f = []
            for s in range(9):
                for t in range(7): u, w = s / 8, t / 6; d = w * 13; v.append(((x - nx * d) * (1 - u) + (x2 - nx2 * d) * u, (y - ny * d) * (1 - u) + (y2 - ny2 * d) * u, 24.5 - math.sin(u * pi) * 1.8 + w * .6 - math.sin(w * pi) * .8))
            for s in range(8): f += [(s * 7 + t, s * 7 + t + 1, s * 7 + t + 8, s * 7 + t + 7) for t in range(6)]
            q.append(obj('sail', v, f, mat('sail%d' % (i % 3), (0x8a3cff, 0xffc414, 0xfff1dc)[i // 2 % 3], .8), True))
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * (W + 21), sy * (L + 17); q += [box('tw', (x, y, 17), (1.4, 1.4, 38), dk, .1, None, .6), box('lb', (x - sx * .8, y - sy * .8, 37), (7, 1, 4.4), dk, .1, ('Z', math.atan2(y, x) + pi / 2))] + [xf(box('lamp', (0, 0, 0), (1.1, .3, 1.0), P['glow'], .05), Vector((x - sx * 1.3, y - sy * 1.3, 35.9 + 1.3 * j)) + Matrix.Rotation(math.atan2(y, x) + pi / 2, 3, 'Z') @ Vector(((i - 1.5) * 1.6, 0, 0)), (1, 1, 1), ('Z', math.atan2(y, x) + pi / 2)) for i in range(4) for j in range(3)]
    return join('bowl', q)
def resample(C, n):
    P_ = [Vector(c[:2]) for c in C]; N = [Vector(c[2:]) for c in C]; d = [0]
    for i in range(len(P_)): d.append(d[-1] + (P_[(i + 1) % len(P_)] - P_[i]).length)
    out, j = [], 0
    for i in range(n):
        s = i / n * d[-1]
        while d[j + 1] < s: j += 1
        t = (s - d[j]) / max(1e-6, d[j + 1] - d[j]); a, b = j, (j + 1) % len(P_); out.append((*P_[a].lerp(P_[b], t), *N[a].lerp(N[b], t).normalized()))
    return out
SUN = Vector((-.62, -.42, .52)).normalized()
def light(sky=1.0):
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes['Background']; tc = nt.nodes.new('ShaderNodeTexCoord'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); cr = nt.nodes.new('ShaderNodeValToRGB'); nt.links.new(tc.outputs['Generated'], sp.inputs[0]); nt.links.new(sp.outputs['Z'], cr.inputs[0]); e = cr.color_ramp; e.elements[0].position = 0; e.elements[0].color = (1.0, .42, .16, 1); e.elements[1].position = .75; e.elements[1].color = (.10, .13, .42, 1)
    for p, c in ((.06, (1.0, .50, .24, 1)), (.18, (.95, .42, .38, 1)), (.38, (.42, .27, .52, 1))): k = e.elements.new(p); k.color = c
    nt.links.new(cr.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = sky; l = bpy.data.lights.new('sun', 'SUN'); l.energy = 5.2; l.angle = .02; l.color = (1, .74, .46); o = bpy.data.objects.new('sun', l); o.rotation_euler = SUN.to_track_quat('Z', 'Y').to_euler(); col.objects.link(o)
def cycles(s, w=0, h=0):
    sc.render.engine = 'CYCLES'; c = sc.cycles; c.samples = s; c.use_denoising = True; c.max_bounces = 4; sc.view_settings.view_transform = 'Standard'; sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 93
    if w: sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100
def canyon():
    M = mat('rock', 0xc4622f, .95); nt = M.node_tree; g = nt.nodes.new('ShaderNodeNewGeometry'); s = nt.nodes.new('ShaderNodeSeparateXYZ'); no = nt.nodes.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = .03; ad = nt.nodes.new('ShaderNodeMath'); ad.operation = 'MULTIPLY_ADD'; ad.inputs[1].default_value = .035; m2 = nt.nodes.new('ShaderNodeMath'); m2.operation = 'ADD'; fr = nt.nodes.new('ShaderNodeMath'); fr.operation = 'FRACT'; cr = nt.nodes.new('ShaderNodeValToRGB'); L_ = nt.links.new; L_(g.outputs['Position'], s.inputs[0]); L_(g.outputs['Position'], no.inputs['Vector']); L_(s.outputs['Z'], ad.inputs[0]); L_(no.outputs[0], ad.inputs[2]); L_(ad.outputs[0], fr.inputs[0]); L_(fr.outputs[0], cr.inputs[0]); e = cr.color_ramp; e.elements[0].color = (.52, .16, .06, 1); e.elements[1].color = (.62, .24, .09, 1); [setattr(e.elements.new(p), 'color', c) for p, c in ((.2, (.68, .29, .12, 1)), (.38, (.42, .11, .05, 1)), (.55, (.76, .40, .20, 1)), (.72, (.50, .15, .07, 1)))]; L_(cr.outputs[0], nt.nodes['Principled BSDF'].inputs['Base Color'])
    n = 150; S = 1500; v = []
    for j in range(n):
        for i in range(n): x, y = (i / (n - 1) - .5) * 2 * S, (j / (n - 1) - .5) * 2 * S; d = math.hypot(x, y); v.append((x, y, -14 + 26 * noise.fractal(Vector((x, y, 0)) * .004, 1, 2, 5) * min(1, max(0, (d - 90) / 200))))
    obj('ground', v, [(j * n + i, j * n + i + 1, j * n + n + i + 1, j * n + n + i) for j in range(n - 1) for i in range(n - 1)], M, True)
    for k in range(34):
        a = k / 34 * 2 * pi + R.uniform(-.08, .08); d = R.uniform(260, 900) if k % 3 else R.uniform(190, 280); r = R.uniform(28, 80) * (d / 420 + .35); h = R.uniform(60, 190) * (d / 520 + .4); v, f = [], []; K, J = 64, 26; o = Vector((R.uniform(0, 99), R.uniform(0, 99), 0))
        for j in range(J):
            z = j / (J - 1); step = (1.55 - .55 * min(1, z * 2.2)) if z < .45 else 1 - .08 * math.floor((z - .45) * 7) / 3
            for i in range(K): t = i / K * 2 * pi; q = 1 + .34 * noise.fractal(Vector((math.cos(t) * 1.6, math.sin(t) * 1.6, z * .6)) + o, 1, 2, 5) + .05 * noise.noise(Vector((math.cos(t) * 9, math.sin(t) * 9, z * 2)) + o); v.append((math.cos(a) * d + math.cos(t) * r * step * q, math.sin(a) * d + math.sin(t) * r * step * q, -20 + z * h + (4 * noise.noise(Vector((math.cos(t) * 3, math.sin(t) * 3, 5)) + o) if j == J - 1 else 0)))
        for j in range(J - 1): f += [(j * K + i, j * K + (i + 1) % K, (j + 1) * K + (i + 1) % K, (j + 1) * K + i) for i in range(K)]
        obj('mesa', v, f + [tuple(range((J - 1) * K, J * K))], M, False)
def pano(f, w, s, z=9):
    cycles(s, w, w // 2); c = bpy.data.cameras.new('c'); c.type = 'PANO'; c.panorama_type = 'EQUIRECTANGULAR'; o = bpy.data.objects.new('c', c); o.location = (0, 0, z); o.rotation_euler = (pi / 2, 0, 0); col.objects.link(o); sc.camera = o; sc.render.filepath = os.path.join(OUT, f); bpy.ops.render.render(write_still=True)
if __name__ == '__main__':
    if JOB == 'sky': light(1.0); canyon(); pano('sky.jpg', 4096, 40, 14)
    if JOB in ('geo', 'light'):
        cb, gl = arena(); posts = goal(); B = bowl(); fl = obj('field', [(-60, -72, 0), (60, -72, 0), (60, 72, 0), (-60, 72, 0)], [(0, 1, 2, 3)], mat('field', 0x9a7a44, .9)); light(1.25); cycles(24)
        if JOB == 'light':                                # light of the field as a picture, plus a small panorama for reflections
            gl.hide_render = True; u = fl.data.uv_layers.new(name='u'); [setattr(u.data[i], 'uv', c) for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1)))]; im = bpy.data.images.new('lm', 1280, 1536, float_buffer=True); nt = fl.data.materials[0].node_tree; t = nt.nodes.new('ShaderNodeTexImage'); t.image = im; nt.nodes.active = t; bpy.context.view_layer.objects.active = fl; fl.select_set(True); sc.cycles.samples = 40; bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, margin=2)
            import numpy as np; a = np.array(im.pixels[:], dtype=np.float32).reshape(1536, 1280, 4); print('light max', a[..., :3].max(), 'mean', a[..., :3].mean()); a[..., :3] = np.clip(a[..., :3] / 4, 0, 1) ** (1 / 2.2); o = bpy.data.images.new('o', 1280, 1536); o.colorspace_settings.name = 'Non-Color'; o.pixels.foreach_set(a.ravel()); o.filepath_raw = os.path.join(OUT, 'light.png'); o.file_format = 'PNG'; o.save(); pano('env.jpg', 768, 48, 3)
        else:
            for o in (cb, posts, B):                      # light of the stands goes into the corners of the meshes
                a = o.data.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER'); o.data.color_attributes.active_color = a; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; sc.cycles.samples = 64; gl.hide_render = True; bpy.ops.object.bake(type='COMBINED', target='VERTEX_COLORS')
                import numpy as np; n = len(o.data.loops); c = np.zeros(n * 4, np.float32); a.data.foreach_get('color', c); c = c.reshape(-1, 4); c[:, :3] = np.clip(c[:, :3] / 4, 0, 1); c[:, 3] = 1; a.data.foreach_set('color', c.ravel())
            fl.hide_set(True); bpy.data.objects.remove(fl); [f() for f in (car, truck, wheel, duck, cone, soccer, pip, weed)]; bpy.ops.object.select_all(action='SELECT'); bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'models.glb'), export_format='GLB', export_apply=True, export_yup=True, export_lights=False, export_cameras=False, export_vertex_color='ACTIVE', export_all_vertex_colors=False)
            print({o.name: len(o.data.polygons) for o in bpy.data.objects if o.type == 'MESH'}); print('glb', os.path.getsize(os.path.join(OUT, 'models.glb')) // 1024, 'KB')
