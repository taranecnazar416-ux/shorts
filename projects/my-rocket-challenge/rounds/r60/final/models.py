# NITRO QUACK: every car, light and building is made here, in Blender, with code.   python models.py geo|light|sky|env <folder>
import bpy, bmesh, math, os, random, sys
import numpy as np
from mathutils import Matrix, Vector, noise
JOB, OUT = sys.argv[-2:]; W, L, H, RC, RF, GW, GH, GD = 44, 60, 22, 18, 6.5, 11, 7.4, 8.5; pi = math.pi; R = random.Random(7); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; MT = {}
MINT, PINK = 0x1cf2c0, 0xff2e63; rgb = lambda h: tuple(((h >> s & 255) / 255) ** 2.2 for s in (16, 8, 0))
def mat(n, c=0xffffff, r=.5, m=0., e=0.):
    if n not in MT:
        q = MT[n] = bpy.data.materials.new(n); q.use_nodes = True; b = q.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*rgb(c), 1); b.inputs['Roughness'].default_value = r; b.inputs['Metallic'].default_value = m
        if e: b.inputs['Emission Color'].default_value = (*rgb(c), 1); b.inputs['Emission Strength'].default_value = e
    return MT[n]
def mesh(n, v, f, m, smooth=True, bev=0, seg=2, sub=0):
    me = bpy.data.meshes.new(n); me.from_pydata([tuple(p) for p in v], [], f); me.validate(); o = bpy.data.objects.new(n, me); sc.collection.objects.link(o); me.materials.append(m); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); me.polygons.foreach_set('use_smooth', [smooth] * len(me.polygons))
    if bev: b = o.modifiers.new('b', 'BEVEL'); b.width, b.segments, b.limit_method = bev, seg, 'ANGLE'
    if sub: s = o.modifiers.new('s', 'SUBSURF'); s.levels = s.render_levels = sub
    return o
def put(o, at=(0, 0, 0), s=1, rot=None): s = (s,) * 3 if not isinstance(s, tuple) else s; o.data.transform(Matrix.Translation(at) @ (Matrix.Rotation(rot[1], 4, rot[0]) if rot else Matrix()) @ Matrix.Diagonal((*s, 1))); return o
def box(at, s, m, bev=.03, rot=None, tp=1):              # tp = how much thinner the top is
    v = [(x * s[0] / 2 * (tp if z > 0 else 1), y * s[1] / 2 * (tp if z > 0 else 1), z * s[2] / 2) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]; return put(mesh('box', v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], m, bev > 0, bev), at, 1, rot)
def loft(secs, m, k=24, sub=1):                          # rounded sections along y: (y, half width, bottom, top, roundness)
    v, f = [], []
    for y, w, a, b, e in secs:
        for i in range(k): t = (i + .5) / k * 2 * pi; c, s = math.cos(t), math.sin(t); v.append((w * math.copysign(abs(c) ** (2 / e), c), y, (a + b) / 2 + (b - a) / 2 * math.copysign(abs(s) ** (2 / e), s)))
    n = len(secs); f = [(j * k + i, j * k + (i + 1) % k, (j + 1) * k + (i + 1) % k, (j + 1) * k + i) for j in range(n - 1) for i in range(k)] + [tuple(range(k)), tuple(range((n - 1) * k, n * k))]; return mesh('loft', v, f, m, True, 0, 2, sub)
def lathe(prof, m, k=28, ax='Z', at=(0, 0, 0), smooth=True):
    v = [{'X': (z, r * math.cos(a), r * math.sin(a)), 'Y': (r * math.cos(a), z, r * math.sin(a)), 'Z': (r * math.cos(a), r * math.sin(a), z)}[ax] for r, z in prof for a in (i / k * 2 * pi for i in range(k))]; return put(mesh('lathe', v, [(j * k + i, j * k + (i + 1) % k, (j + 1) * k + (i + 1) % k, (j + 1) * k + i) for j in range(len(prof) - 1) for i in range(k)], m, smooth), at)
def orb(at, s, m, k=18, rot=None): return put(lathe([(max(1e-3, math.sin(j / k * pi)), -math.cos(j / k * pi)) for j in range(k + 1)], m, k + 6), at, s, rot)
def tube(path, r, m, k=8, closed=False):
    P = [Vector(p) for p in path]; v, n = [], len(P)
    for i, p in enumerate(P):
        d = (P[(i + 1) % n] - P[i - 1] if closed or 0 < i < n - 1 else P[1] - P[0] if i == 0 else P[-1] - P[-2]).normalized(); u = d.cross(Vector((0, 0, 1)) if abs(d.z) < .95 else Vector((1, 0, 0))).normalized(); w = u.cross(d); v += [p + (u * math.cos(a) + w * math.sin(a)) * r for a in (j / k * 2 * pi for j in range(k))]
    f = [(i * k + j, i * k + (j + 1) % k, (i + 1) % n * k + (j + 1) % k, (i + 1) % n * k + j) for i in range(n if closed else n - 1) for j in range(k)]; return mesh('tube', v, f if closed else f + [tuple(range(k)), tuple(range((n - 1) * k, n * k))], m)
def join(name, q):
    q = [o for o in q if o]
    for o in q:
        if o.modifiers: me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = me
    if len(q) > 1:
        with bpy.context.temp_override(active_object=q[0], selected_editable_objects=q, selected_objects=q, object=q[0]): bpy.ops.object.join()
    q[0].name = q[0].data.name = name; return q[0]
paint, dark, chrome, glass, white, neon, lamp, tail, duckm, beak, black = mat('paint', PINK, .3, .3), mat('dark', 0x14151f, .55, .2), mat('chrome', 0xdde3ee, .15, 1), mat('glass', 0x0c1422, .05, .6), mat('white', 0xf6f4ee, .35), mat('neon', MINT, .4, 0, 4), mat('lamp', 0xeaf6ff, .3, 0, 5), mat('tail', 0xff1c30, .3, 0, 4), mat('duck', 0xffcc10, .3), mat('beak', 0xff7410, .35), mat('black', 0x08080c, .08)
# ------------------------------------------------------------------ the garage. noses look to +y, wheels at y +-1.28
def arch(x, y, m, ro=.80, ri=.61, w=.44, x0=.72, sq=1.0, n=16):
    v = []
    for i in range(n + 1):
        a = pi * (-.05 + 1.1 * i / n)
        for r, d in ((ri, 0), (ro, 0), (ro, w - .08), (ro - .06, w), (ri, w + .03)): v.append((x * (x0 + d), y + r * math.cos(a) * sq, .54 + r * math.sin(a)))
    return mesh('arch', v, [(i * 5 + j, i * 5 + (j + 1) % 5, i * 5 + 5 + (j + 1) % 5, i * 5 + 5 + j) for i in range(n) for j in range(5)] + [(0, 1, 2, 3, 4), tuple(n * 5 + j for j in range(5))], m, True, .02)
def volt():                                              # low, wide and angry
    q = [loft([(-2.12, .78, .52, .90, 5), (-1.96, .98, .34, 1.10, 6), (-1.25, 1.03, .27, 1.14, 6), (-.3, .98, .25, 1.02, 6), (.45, .98, .25, .98, 6), (1.2, 1.0, .25, 1.02, 5), (1.75, .97, .27, .88, 5), (2.15, .88, .29, .66, 5), (2.38, .66, .33, .52, 4)], paint), loft([(-1.62, .50, .92, 1.04, 4), (-1.1, .70, .92, 1.40, 5), (-.25, .76, .90, 1.50, 5), (.4, .70, .86, 1.38, 5), (1.35, .50, .90, 1.02, 4)], glass), loft([(-1.5, .30, 1.20, 1.28, 4), (-1.0, .56, 1.42, 1.50, 5), (-.2, .60, 1.48, 1.57, 5), (.1, .50, 1.44, 1.50, 4)], paint)]
    q += [loft([(-1.35, .16, 1.50, 1.60, 4), (-1.1, .20, 1.50, 1.74, 5), (-.62, .19, 1.52, 1.74, 5), (-.35, .13, 1.50, 1.58, 4)], dark), box((0, 2.19, .305), (1.56, .46, .07), dark, .02), box((0, 1.62, .935), (.60, .55, .03), dark, .01, ('X', -.27)), box((0, -2.02, 1.70), (2.16, .46, .05), paint, .02, ('X', -.2)), box((0, -2.16, 1.84), (2.16, .20, .04), neon, .01, ('X', -.4)), box((0, -2.13, .80), (1.66, .07, .07), tail, .02), box((0, -2.1, .58), (1.0, .10, .16), dark, .02), box((0, 2.10, .715), (.9, .06, .03), neon, .01, ('X', -.5))]
    for i in range(5): q.append(box((-.44 + i * .22, -2.12, .34), (.04, .42, .22), dark, .01))
    for x in (-1, 1):
        q += [arch(x, -1.28, paint, .74, .60, .42), arch(x, 1.28, paint, .70, .60, .40), box((x * 1.02, 0, .30), (.14, 1.7, .14), dark, .03), box((x * 1.085, 0, .24), (.03, 1.6, .05), neon, .01), box((x * .62, 2.08, .72), (.46, .16, .05), lamp, .02, ('Z', -x * .3)), box((x * .66, 2.24, .55), (.26, .10, .04), lamp, .01, ('Z', -x * .3)), box((x * .60, -1.90, 1.34), (.05, .30, .74), dark, .02, ('X', .2)), box((x * 1.08, -2.06, 1.72), (.05, .66, .34), paint, .02), loft([(-1.2, .001, .60, .62, 4), (-1.1, .10, .52, .80, 4), (-.55, .13, .46, .86, 5), (-.2, .001, .60, .62, 4)], dark), lathe([(.13, .1), (.17, 0), (.19, .06), (.19, .32), (.12, .34), (.10, .12)], chrome, 20, 'Y', (x * .28, -2.42, .60)), orb((x * .28, -2.22, .60), (.12, .05, .12), neon, 10), box((x * .93, .50, 1.17), (.26, .13, .13), paint, .03), box((x * .78, .50, 1.08), (.05, .08, .20), dark, .01, ('Y', x * .9))]; put(q[-5], (x * 1.0, 0, 0))
    return join('volt', q)
def toasty():                                            # a toaster with an engine
    q = [loft([(-1.94, .80, .40, 1.34, 6), (-1.82, .95, .34, 1.46, 8), (-.6, .98, .32, 1.50, 9), (.6, .98, .32, 1.50, 9), (1.72, .95, .34, 1.44, 8), (1.94, .80, .40, 1.32, 6)], chrome), loft([(-2.0, .70, .30, .60, 5), (-1.85, 1.0, .24, .66, 7), (0, 1.03, .22, .66, 8), (1.85, 1.0, .24, .66, 7), (2.06, .74, .30, .58, 5)], paint), loft([(1.30, .72, .92, 1.40, 7), (1.90, .74, .88, 1.36, 7), (1.98, .70, .92, 1.30, 6)], glass), box((0, -.25, 1.50), (1.5, 2.3, .05), paint, .02)]
    for x in (-1, 1): q += [box((x * .30, -.25, 1.525), (.30, 1.9, .03), black, .01), arch(x, -1.28, paint), arch(x, 1.28, paint), orb((x * .56, 2.02, .56), (.17, .08, .13), lamp, 12), box((x * .62, -2.02, .56), (.34, .06, .12), tail, .02), box((x * 1.04, 0, .28), (.05, 1.5, .06), neon, .01), lathe([(.09, 0), (.12, 0), (.12, .3), (.08, .3)], chrome, 16, 'Y', (x * .3, -2.24, .40))]
    q += [box((1.05, .55, 1.10), (.05, .10, .62), black, .01), box((1.14, .55, 1.22), (.22, .30, .10), dark, .04), lathe([(.001, .10), (.17, .10), (.19, 0)], dark, 20, 'X', (.98, -.62, 1.0)), box((1.09, -.62, 1.08), (.03, .03, .16), neon, .005), box((0, 2.12, .40), (1.7, .14, .14), chrome, .05), box((0, -2.08, .40), (1.7, .12, .14), chrome, .05)]; return join('toasty', q)
def toast():
    n, v = 22, []; p = [(-.40, 0), (.40, 0)] + [(.40 + .07 * math.sin(i / 8 * pi), .50 + .02 * i + .0) for i in range(4)] + [(.46 * math.cos(a), .60 + .17 * math.sin(a)) for a in (i / 10 * pi for i in range(11))] + [(-.40 - .07 * math.sin((3 - i) / 8 * pi), .50 + .02 * (3 - i)) for i in range(4)]
    f = lambda s, d, m: mesh('t', [(x, y * s, .38 + (z - .38) * s) for x in (-d, d) for y, z in p], [tuple(range(len(p))), tuple(range(len(p), 2 * len(p)))] + [(i, (i + 1) % len(p), len(p) + (i + 1) % len(p), len(p) + i) for i in range(len(p))], m, False, .02); return join('toast', [f(1, .10, mat('crust', 0xa0591c, .8)), f(.86, .108, mat('bread', 0xf3c987, .9)), orb((.12, -.14, .46), (.02, .05, .07), black, 8), orb((.12, .14, .46), (.02, .05, .07), black, 8), tube([(.115, -.12 + .024 * i, .30 - .05 * math.sin(i / 10 * pi)) for i in range(11)], .015, black, 6)])
def hotdog():                                            # fast food
    bun, saus = mat('bun', 0xe9a552, .6), mat('sausage', 0xc8402a, .28); q = [loft([(-2.0, .60, .30, .62, 4), (-1.8, .92, .24, .72, 5), (0, .96, .22, .74, 6), (1.8, .92, .24, .72, 5), (2.05, .60, .30, .60, 4)], paint), loft([(-2.42, .10, .98, 1.14, 2.2), (-2.3, .30, .78, 1.36, 2.2), (-1.7, .40, .70, 1.50, 2.2), (0, .43, .70, 1.56, 2.2), (1.7, .40, .70, 1.50, 2.2), (2.3, .30, .78, 1.36, 2.2), (2.44, .10, .98, 1.14, 2.2)], saus, 24, 2)]
    for x in (-1, 1): q += [put(loft([(-2.02, .16, .62, .86, 2.4), (-1.85, .32, .52, 1.14, 2.4), (-1.0, .40, .48, 1.26, 2.4), (1.0, .40, .48, 1.26, 2.4), (1.85, .32, .52, 1.14, 2.4), (2.02, .16, .62, .86, 2.4)], bun, 24, 2), (x * .56, 0, 0)), arch(x, -1.28, paint), arch(x, 1.28, paint), orb((x * .52, 2.05, .56), (.15, .09, .13), lamp, 12), box((x * .55, -2.04, .52), (.36, .06, .11), tail, .02), box((x * 1.0, 0, .27), (.05, 1.5, .06), neon, .01), lathe([(.09, 0), (.12, 0), (.12, .3), (.08, .3)], chrome, 16, 'Y', (x * .26, -2.3, .38))]
    q += [tube([(.20 * math.sin(i * .92), -1.75 + i * .1, 1.52 + .05 * math.cos(i * .92) - .0004 * (i - 17) ** 2 * (1 if i < 30 else 1)) for i in range(35)], .065, mat('mustard', 0xffc814, .3), 8), orb((0, .55, 1.42), (.42, .62, .40), glass, 16), box((0, 2.12, .38), (1.5, .12, .13), chrome, .05)]; return join('hotdog', q)
def chonk():                                             # big, loud, no manners
    q = [loft([(-2.06, .86, .80, 1.24, 7), (-1.94, .94, .70, 1.32, 8), (0, .95, .68, 1.32, 8), (1.3, .94, .70, 1.38, 8), (1.92, .90, .74, 1.30, 7), (2.10, .80, .82, 1.20, 6)], paint), loft([(-1.0, .72, 1.28, 1.98, 7), (-.85, .80, 1.28, 2.06, 8), (.35, .80, 1.28, 2.06, 8), (.55, .76, 1.28, 1.98, 7), (1.0, .70, 1.28, 1.40, 5)], glass), box((0, -.24, 2.08), (1.66, 1.36, .10), paint, .05), box((0, 1.25, 1.42), (.56, .9, .16), dark, .05, ('X', -.05)), box((0, -1.55, 1.36), (1.6, .9, .08), dark, .02), put(lathe([(.18, -.15), (.44, -.17), (.50, 0), (.44, .17), (.18, .15)], dark, 22, 'Y'), (0, -2.24, 1.36)), box((0, 0, .58), (.9, 3.4, .22), dark, .05), box((0, .42, 2.22), (1.5, .16, .20), dark, .05), tube([(-.62, 2.1, .70), (-.62, 2.36, .92), (-.62, 2.34, 1.34), (.62, 2.34, 1.34), (.62, 2.36, .92), (.62, 2.1, .70)], .055, chrome), tube([(-.62, 2.36, 1.02), (.62, 2.36, 1.02)], .05, chrome)]
    for i in range(4): q.append(lathe([(.001, .02), (.12, 0), (.13, -.10), (.001, -.12)], lamp, 14, 'Y', (-.54 + i * .36, .54, 2.24)))
    for x in (-1, 1): q += [arch(x, -1.28, dark, .92, .72, .52, .72, 1.02), arch(x, 1.28, dark, .92, .72, .52, .72, 1.02), box((x * .70, 2.08, 1.06), (.28, .08, .24), lamp, .05), box((x * .80, -2.06, 1.06), (.18, .06, .34), tail, .03), tube([(x * .82, -1.02, 1.3), (x * .82, -1.05, 2.0), (x * .82, -1.9, 1.40)], .05, dark), box((x * 1.0, 0, .62), (.24, 1.3, .08), chrome, .03), box((x * 1.06, 0, .54), (.05, 1.2, .05), neon, .01), tube([(x * .86, .9, 1.38), (x * .86, .72, 1.6), (x * .86, .72, 2.35), (x * .86, .60, 2.42)], .055, dark), box((x * .98, .50, 1.56), (.18, .08, .26), dark, .03)]
    return join('chonk', q)
def robo():                                              # the car of Claude: round, cream and orange
    cream = mat('cream', 0xfbf0dd, .32); q = [loft([(-2.12, .50, .56, .84, 3), (-1.8, .86, .36, 1.08, 3.2), (-.8, 1.0, .28, 1.22, 3.6), (.5, 1.0, .28, 1.18, 3.6), (1.5, .90, .30, .98, 3.4), (2.08, .62, .42, .74, 3), (2.24, .30, .52, .64, 2.6)], cream, 28, 2), loft([(-1.95, .44, .60, .80, 3), (-1.6, .30, .80, 1.17, 3), (-.7, .30, 1.0, 1.27, 3), (.6, .30, .98, 1.23, 3), (1.6, .28, .76, 1.0, 3), (2.14, .2, .55, .74, 3)], paint, 20, 2), orb((0, -.16, 1.12), (.62, .86, .52), glass, 22), tube([(.64 * math.cos(a), -.16 + .88 * math.sin(a), 1.17) for a in (i / 36 * 2 * pi for i in range(36))], .045, chrome, 8, True)]
    for x in (-1, 1): q += [arch(x, -1.28, paint, .82, .61, .40), arch(x, 1.28, paint, .80, .61, .40), lathe([(.001, .06), (.16, .05), (.20, 0), (.20, -.1)], lamp, 20, 'Y', (x * .52, 2.04, .66)), lathe([(.19, .05), (.23, .03), (.23, -.12)], chrome, 20, 'Y', (x * .52, 2.04, .66)), orb((x * .56, -2.0, .74), (.15, .06, .15), tail, 12), box((x * 1.02, 0, .34), (.05, 1.5, .06), neon, .01), loft([(-2.2, .03, .9, 1.0, 3), (-1.9, .05, .9, 1.42, 3), (-1.3, .05, .9, 1.16, 3), (-1.0, .03, .9, 1.0, 3)], paint)]; put(q[-1], (x * .62, 0, 0))
    return join('robo', q)
def wheel(off=False):
    r, w = (.70, .27) if off else (.57, .21); q = [lathe([(r * .64, -w * .8), (r * .88, -w), (r * .97, -w * .8), (r, -w * .3), (r, w * .3), (r * .97, w * .8), (r * .88, w), (r * .64, w * .8)], mat('tire', 0x101014, .85), 34, 'X'), lathe([(r * .66, -w * .7), (r * .70, -w * .86), (r * .70, w * .86), (r * .66, w * .7), (r * .60, w * .1)], chrome, 34, 'X'), lathe([(.001, w * .74), (r * .16, w * .74), (r * .20, w * .5), (r * .20, -w * .3), (.001, -w * .3)], paint, 16, 'X'), lathe([(r * .74, w * .97), (r * .79, w * 1.0), (r * .79, w * .9), (r * .74, w * .9)], neon, 34, 'X')]
    for i in range(6 if off else 10): a = i / (6 if off else 10) * 2 * pi; q.append(box((w * .45, math.cos(a) * r * .42, math.sin(a) * r * .42), (w * .4, r * (.18 if off else .07), r * .52), chrome, .012, ('X', a - pi / 2)))
    for i in range(20 if off else 30): a = i / (20 if off else 30) * 2 * pi; k = 1 if i % 2 else -1; q.append(box((k * w * .5, math.cos(a) * r, math.sin(a) * r), (w * .92, .10 if off else .05, .09 if off else .03), mat('tire'), 0, ('X', a - pi / 2)))
    return join('wheelb' if off else 'wheela', q)
# ------------------------------------------------------------------ hats, ball, small things
def duck():
    q = [put(loft([(-.62, .05, .56, .66, 2.4), (-.46, .22, .30, .66, 2.4), (-.2, .36, .06, .62, 2.6), (.12, .39, .02, .60, 2.6), (.38, .30, .06, .52, 2.4), (.50, .12, .20, .38, 2.2)], duckm, 24, 2)), orb((0, .26, .78), (.28, .28, .27), duckm, 22), orb((0, .56, .73), (.17, .17, .045), beak, 14), orb((0, .53, .675), (.13, .13, .035), beak, 12), loft([(.0, .001, 1.0, 1.02, 3), (.10, .05, 1.0, 1.10, 3), (.2, .001, 1.02, 1.05, 3)], duckm, 12)]
    for x in (-1, 1): q += [orb((x * .125, .485, .855), (.055, .045, .075), black, 12), orb((x * .14, .52, .885), (.02, .015, .022), white, 8), orb((x * .37, -.04, .36), (.09, .30, .18), duckm, 16, ('X', .28))]
    return join('duck', q)
def shades(): return join('shades', [box((x * .15, .53, .86), (.25, .05, .15), black, .03) for x in (-1, 1)] + [box((0, .545, .90), (.12, .04, .035), black, .01)] + [box((x * .285, .36, .90), (.03, .36, .035), black, .01) for x in (-1, 1)])
def cone(): o = mat('cone', 0xff5410, .45); return join('cone', [box((0, 0, .05), (.90, .90, .10), o, .04), lathe([(.33, .1), (.27, .34)], o), lathe([(.275, .34), (.20, .60)], white), lathe([(.20, .60), (.155, .78)], o), lathe([(.155, .78), (.115, .92)], white), lathe([(.115, .92), (.075, 1.08), (.03, 1.12), (.001, 1.12)], o)])
def crown():
    g = mat('gold', 0xffc02a, .2, 1); n = 40; pr = [(.44 + .05 * t, .02 + (.30 + .24 * max(0, 1 - abs((i % 8) - 4) / 2.4 if True else 0)) * t) for i in range(n) for t in (0, 1)]; v = [(r * math.cos(i // 2 / n * 2 * pi) * s, r * math.sin(i // 2 / n * 2 * pi) * s, z) for s in (1, .92) for i, (r, z) in enumerate(pr)]; m = 2 * n; f = []
    for i in range(n): a, b = 2 * i, 2 * ((i + 1) % n); f += [(a, b, b + 1, a + 1), (m + a, m + b, m + b + 1, m + a + 1), (a + 1, b + 1, m + b + 1, m + a + 1), (a, b, m + b, m + a)]
    q = [mesh('c', v, f, g, False), lathe([(.45, 0), (.49, .02), (.49, .08), (.45, .10)], g, 40)]
    for i in range(5): a = (i * 8 + 4) / 40 * 2 * pi; q += [orb((.49 * math.cos(a), .49 * math.sin(a), .60), .055, white, 10), orb((.47 * math.cos(a + .63), .47 * math.sin(a + .63), .17), .06, mat('gem%d' % (i % 2), (PINK, MINT)[i % 2], .1, 0, .6), 10)]
    return join('crown', q)
def cap():
    q = [lathe([(.44, 0), (.43, .12), (.36, .27), (.22, .37), (.04, .40), (.001, .40)], paint, 24), orb((0, .44, .06), (.30, .26, .035), white, 14), lathe([(.03, .4), (.03, .56), (.001, .56)], chrome, 8)]; q[0].data.materials.append(white)
    for p in q[0].data.polygons: p.material_index = int(math.atan2(p.center.y, p.center.x) / (pi / 3) + 6) % 2
    return join('cap', q)
def prop(): return join('prop', [orb((x * .26, 0, 0), (.26, .085, .02), mat('red2', 0xff2440 if x > 0 else 0x1cf2c0, .3) if x > 0 else mat('mint2', MINT, .3), 12, ('Y', x * .3)) for x in (-1, 1)] + [orb((0, 0, .01), .06, duckm, 10)])
def fin(): return join('fin', [loft([(-.62, .03, 0, .10, 3), (-.5, .05, 0, .92, 3), (-.36, .07, 0, .86, 3), (-.1, .10, 0, .58, 3), (.25, .10, 0, .26, 3), (.55, .04, 0, .06, 3)], mat('shark', 0x6d8297, .35), 16, 2)])
def star():                                              # twelve rays, a little uneven
    ln = [1, .82, .95, .78, .98, .85, .93, .8, 1, .84, .9, .79]; q = [put(lathe([(.001, -.07), (.13, -.06), (.13, .06), (.001, .07)], paint, 20, 'Y'), (0, 0, .62)), lathe([(.025, 0), (.025, .5)], chrome, 8)]
    for i, l in enumerate(ln): a = i / 12 * 2 * pi; b = box((0, 0, .27 * l + .02), (.105, .10, .54 * l), paint, .02, None, .55); q.append(put(b, (0, 0, .62), 1, ('Y', a)))
    return join('star', q)
def soccer(r=1.9):                                       # raised panels over a glowing core
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1); A, B = ([], []), ([], [])
    for v in bm.verts:
        n = v.co.normalized(); c = [f.calc_center_median().normalized() for f in v.link_faces]; u = (c[0] - n * c[0].dot(n)).normalized(); w = n.cross(u); c.sort(key=lambda p: math.atan2(p.dot(w), p.dot(u))); k = len(c); vs, fs = A if k == 5 else B; m = sum(c, Vector()) / k; b = len(vs); E = []
        for i in range(k):                               # rounded corners: three points for every corner
            p, a, d = c[i], c[i - 1], c[(i + 1) % k]; E += [p.lerp(a, .13), p.lerp((a + d) / 2, .06), p.lerp(d, .13)]
        for s, h in ((.915, .965), (.915, .992), (.87, 1.012), (.45, 1.02)): vs += [(m + (p - m) * s).normalized() * r * h for p in E]
        vs.append(n * r * 1.022); K = 3 * k; fs += [(b + a * K + i, b + a * K + (i + 1) % K, b + a * K + K + (i + 1) % K, b + a * K + K + i) for a in range(3) for i in range(K)] + [(b + 3 * K + i, b + 3 * K + (i + 1) % K, b + 4 * K) for i in range(K)]
    bm.free(); return join('ball', [mesh('p5', *A, paint), mesh('p6', *B, white), orb((0, 0, 0), r * .975, neon, 28)])
def nitro(): return join('nitro', [lathe([(.001, 0), (.42, 0), (.50, .08), (.50, 1.05), (.40, 1.28), (.20, 1.40), (.20, 1.52), (.001, 1.52)], neon, 24), lathe([(.52, .10), (.54, .12), (.54, .24), (.52, .26)], chrome, 24), lathe([(.52, .92), (.54, .94), (.54, 1.06), (.52, 1.08)], chrome, 24), lathe([(.24, 1.46), (.26, 1.5), (.26, 1.70), (.12, 1.76), (.12, 1.9), (.001, 1.9)], chrome, 18), tube([(.0, 0, 1.84), (.2, 0, 1.86), (.34, 0, 1.78)], .05, dark)])
def pads(): return join('padb', [lathe([(2.5, 0), (2.42, .13), (2.15, .17), (2.10, .10), (.001, .10)], dark, 40), lathe([(2.02, .11), (1.98, .16), (1.78, .16), (1.74, .11)], neon, 40)]), join('pads', [lathe([(1.35, 0), (1.28, .10), (1.05, .13), (1.02, .08), (.001, .08)], dark, 30), lathe([(.82, .08), (.80, .13), (.001, .15)], neon, 30)])
def fan(): sk = mat('skin', 0xf0b080, .7); return join('fan', [lathe([(.001, 0), (.27, 0), (.31, .22), (.26, .58), (.10, .70), (.001, .71)], paint, 8), orb((0, 0, .92), (.21, .21, .23), sk, 7)] + [tube([(x * .26, 0, .52), (x * .40, .05, .78), (x * .36, .05, 1.10)], .065, paint, 5) for x in (-1, 1)])
def blimp():
    q = [loft([(-9, .4, -.4, .4, 2), (-8, 1.7, -1.7, 1.7, 2), (-5, 2.9, -2.9, 2.9, 2), (0, 3.5, -3.5, 3.5, 2), (5, 3.0, -3.0, 3.0, 2), (8, 1.8, -1.8, 1.8, 2), (9, .4, -.4, .4, 2)], paint, 28, 1), loft([(-1.8, .5, -4.4, -3.5, 5), (-1.4, .8, -4.6, -3.2, 6), (1.4, .8, -4.6, -3.2, 6), (1.9, .5, -4.4, -3.5, 5)], white, 16)] + [box((0, -7.6, 0), (6.6, 2.2, .16), white, .05), box((0, -7.6, 0), (.16, 2.2, 6.6), white, .05)]; return join('blimp', q)
# ------------------------------------------------------------------ stadium on the roof of a skyscraper
def ring(o, n=None, step=2.2):                           # rounded rectangle at distance o outside the wall: (x, y, normal x, normal y)
    r, w, l = RC + o, W - RC, L - RC; seg = [((w + r, -l), (0, 1), 2 * l, 0), ((w, l), 0, r * pi / 2, 1), ((w, l + r), (-1, 0), 2 * w, 0), ((-w, l), pi / 2, r * pi / 2, 1), ((-w - r, l), (0, -1), 2 * l, 0), ((-w, -l), pi, r * pi / 2, 1), ((-w, -l - r), (1, 0), 2 * w, 0), ((w, -l), 1.5 * pi, r * pi / 2, 1)]; per = sum(s[2] for s in seg)
    def at(s):
        for p, d, ln, arc in seg:
            if s <= ln + 1e-6:
                if arc: a = d + s / r; return p[0] + r * math.cos(a), p[1] + r * math.sin(a), math.cos(a), math.sin(a)
                return p[0] + d[0] * s, p[1] + d[1] * s, d[1], -d[0]
            s -= ln
        return at(0)
    if n: return [at(i / n * per) for i in range(n)]
    out, t = [], 0                                       # exact corners and goal posts
    for p, d, ln, arc in seg:
        cuts = {i / max(1, round(ln / step)) for i in range(max(1, round(ln / step)))} | ({(w - GW) / (2 * w), (w + GW) / (2 * w)} if not arc and abs(p[1]) > l + 1 else set()); out += [at(t + c * ln) for c in sorted(cuts)]; t += ln
    return out
def shell():
    C = ring(0); n = len(C); pr = [(RF - RF * math.sin(i / 10 * pi / 2), RF - RF * math.cos(i / 10 * pi / 2)) for i in range(11)] + [(0, GH), (0, 11), (0, H - RF)] + [(RF - RF * math.cos(i / 7 * pi / 2), H - RF + RF * math.sin(i / 7 * pi / 2)) for i in range(1, 8)]; m = len(pr); v = [(x - nx * o, y - ny * o, z) for x, y, nx, ny in C for o, z in pr]; lo, hi = [], []
    for i in range(n):
        a, b = C[i], C[(i + 1) % n]; mouth = abs(a[1]) > L - .01 and abs(b[1]) > L - .01 and max(abs(a[0]), abs(b[0])) < GW + .01
        for j in range(m - 1):
            if not (mouth and pr[j + 1][1] < GH + .01): (lo if pr[j + 1][1] < 2.4 else hi).append((i * m + j, (i + 1) % n * m + j, (i + 1) % n * m + j + 1, i * m + j + 1))
    for sx in (-1, 1):
        for sy in (-1, 1): b = len(v); v += [(sx * GW, sy * (L - o), z) for o, z in pr[:11]] + [(sx * GW, sy * L, 0)]; lo += [(b + i, b + i + 1, b + 11) for i in range(10)]
    c = mesh('curb', v, lo, mat('curb', 0x2b3050, .35, .3)); z = next(q for q in pr if q[1] >= 2.3); c = join('curb', [c] + [strip([(x - nx * (z[0] - .06), y - ny * (z[0] - .06)) for x, y, nx, ny in C], z[1] - .16, z[1] + .06, True)]); return c, mesh('glasswall', v, hi, mat('glasswall'))
led = lambda y: mat('ledm', MINT, .4, 0, 3.4) if y < -6 else mat('ledp', PINK, .4, 0, 3.4) if y > 6 else mat('ledw', 0xb8c8ff, .4, 0, 2.6)
def strip(P, z0, z1, skip=False):                        # glowing line all around: mint on one side, pink on the other
    n = len(P); q = {}
    for i in range(n):
        a, b = P[i], P[(i + 1) % n]
        if skip and abs(a[1]) > L - 5 and abs(b[1]) > L - 5 and max(abs(a[0]), abs(b[0])) < GW + 1: continue
        m = led((a[1] + b[1]) / 2); v, f = q.setdefault(m.name, ([], [])); k = len(v); v += [(*a, z0), (*b, z0), (*b, z1), (*a, z1)]; f.append((k, k + 1, k + 2, k + 3))
    return join('strip', [mesh('s', v, f, MT[k], False) for k, (v, f) in q.items()])
XY = lambda o, n: [(x, y) for x, y, *_ in ring(o, n)]
def tier(o0, h0, rows, dx, dz, n, cut):
    q = []; V, F1, F2 = [], [], []
    for k in range(rows):
        A, B = XY(o0 + k * dx, n), XY(o0 + (k + 1) * dx, n); h = h0 + k * dz; b = len(V); V += [(x, y, h - dz - (1.6 if k == 0 else 0)) for x, y in A] + [(x, y, h) for x, y in A] + [(x, y, h) for x, y in B]
        for i in range(n):
            j = (i + 1) % n
            if cut and k < cut and abs(A[i][1]) > L and abs(A[j][1]) > L and max(abs(A[i][0]), abs(A[j][0])) < GW + 2.6: continue
            F1.append((b + i, b + j, b + n + j, b + n + i)); F2.append((b + n + i, b + n + j, b + 2 * n + j, b + 2 * n + i))
        if k % 2 == 0: P = XY(o0 + k * dx - .03, n); q.append(strip(P, h - .16, h - .04, cut and k < cut))
    return q + [mesh('riser', V, F1, mat('riser', 0x20243c, .7), False), mesh('tread', V, F2, mat('tread', 0x474e78, .8), False)]
def bowl():
    N = 176; q = tier(4, 1.6, 6, 1.9, 1.1, N, 4) + tier(16.4, 11.2, 5, 1.8, 1.45, N, 0); con, dk = mat('conc', 0x343a5c, .7), mat('steel', 0x1a1d30, .4, .6)
    def wall(o, z0, o2, z1, m): A, B = XY(o, N), XY(o2, N); return mesh('w', [(*p, z0) for p in A] + [(*p, z1) for p in B], [(i, (i + 1) % N, N + (i + 1) % N, N + i) for i in range(N)], m, True)
    q += [wall(15.4, 7.1, 15.4, 7.8, con), wall(15.4, 10.0, 15.4, 10.8, con), wall(15.4, 10.8, 16.4, 10.8, con), wall(25.4, 17, 25.4, 19.6, con), wall(25.4, 19.6, 26.6, 19.6, con), wall(26.6, 19.6, 25, -14, con), wall(25, -14, 40, -14, dk), strip(XY(25.36, N), 19.1, 19.4), strip(XY(26.66, N), 18.6, 19.2)]
    for sy in (-1, 1): q += [box((0, sy * (L + 11.6), 3), (GW * 2 + 9, .6, 8.6), con, .05)] + [box((x * (GW + 3), sy * (L + 7.8), 3), (1.8, 7.8, 8.6), con, .05) for x in (-1, 1)]
    P = ring(25.8, 60)
    for i, (x, y, nx, ny) in enumerate(P):               # fins with light on the outside wall
        a = math.atan2(ny, nx); q.append(box((x + nx * .9, y + ny * .9, 2.75), (1.6, .35, 33.5), dk, 0, ('Z', a)))
        if i % 2: q.append(box((x + nx * 1.75, y + ny * 1.75, 2.75), (.12, .16, 32.5), led(y), 0, ('Z', a)))
    n = 28; P = ring(0, n)                               # open roof: ribs that hold a ring of light
    for i, (x, y, nx, ny) in enumerate(P):
        pt = lambda t, dz=0: Vector((x + nx * (25.8 - 15.2 * t), y + ny * (25.8 - 15.2 * t), 19.4 + 14.5 * math.sin(t * pi / 2) + dz)); q += [tube([pt(j / 7) for j in range(8)], .32, dk, 6), tube([pt(j / 7, 1.5 * math.sin(j / 7 * pi)) for j in range(8)], .16, dk, 5)]
    q += [tube([(*p, 33.9) for p in XY(10.6, 96)], .75, dk, 8, True), tube([(*p, 31.6) for p in XY(10.2, 96)], .5, dk, 8, True), strip(XY(9.7, 96), 31.4, 31.8)]
    for x, y, nx, ny in ring(10.0, 44): a = math.atan2(ny, nx); m = Matrix.Rotation(a, 4, 'Z') @ Matrix.Rotation(-.62, 4, 'Y'); b = box((0, 0, 0), (.7, 3.0, 1.5), dk, .08); b.data.transform(Matrix.Translation((x, y, 30.6)) @ m); g = box((-.38, 0, 0), (.06, 2.7, 1.2), mat('flood', 0xe8f0ff, .4, 0, 34), 0); g.data.transform(Matrix.Translation((x, y, 30.6)) @ m); q += [b, g]
    for x, y, z, w, h, a in SCR: b = box((0, 0, 0), (w + 1.6, .9, h + 1.6), dk, .15); b.data.transform(Matrix.Translation((x, y, z)) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Translation((0, .6, 0))); q.append(b)
    return join('bowl', q)
SCR = [(0, L + 26, 26.4, 34, 12.75, 0), (0, -L - 26, 26.4, 34, 12.75, pi), (W + 26, 0, 26.4, 34, 12.75, -pi / 2), (-W - 26, 0, 26.4, 34, 12.75, pi / 2)]
def quads(name, items, m):                               # flat pictures with uv 0..1: big screens and the ribbon board
    v, f, uv = [], [], []
    for x, y, z, w, h, a in items: k = len(v); M_ = Matrix.Translation((x, y, z)) @ Matrix.Rotation(a, 4, 'Z'); v += [M_ @ Vector((sx * w / 2, 0, sz * h / 2)) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; f.append((k, k + 1, k + 2, k + 3)); uv += [(0, 0), (1, 0), (1, 1), (0, 1)]
    return withuv(name, v, f, uv, m)
def withuv(name, v, f, uv, m): me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in v], [], f); u = me.uv_layers.new(name='uv'); [setattr(u.data[i], 'uv', c) for i, c in enumerate(uv)]; o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); me.materials.append(m); return o
def ribbon():
    P = XY(15.36, 176); d, v, f, uv = 0, [], [], []
    for i in range(176): a, b = Vector(P[i]), Vector(P[(i + 1) % 176]); l = (b - a).length; k = len(v); v += [(*a, 7.8), (*b, 7.8), (*b, 10.0), (*a, 10.0)]; f.append((k + 1, k, k + 3, k + 2)); uv += [(-(d + l) / 26, 0), (-d / 26, 0), (-d / 26, 1), (-(d + l) / 26, 1)]; d += l
    return withuv('ribbon', v, f, uv, mat('ribbon', 0x8890ff, .5, 0, 1.2))
def goal(at=None):
    p = lambda x, y, z: (x, y, z); q = [tube([(-GW - .3, 0, 0), (-GW - .3, 0, GH - .7), (-GW - .1, 0, GH + .1), (-GW + .7, 0, GH + .3), (GW - .7, 0, GH + .3), (GW + .1, 0, GH + .1), (GW + .3, 0, GH - .7), (GW + .3, 0, 0)], .34, neon, 12), tube([(-GW - .3, .55, 0), (-GW - .3, .55, GH - .5), (-GW + .2, .55, GH + .45), (GW - .2, .55, GH + .45), (GW + .3, .55, GH - .5), (GW + .3, .55, 0)], .42, dark, 10)] + [tube([(x * (GW + .1), .3, GH + .2), (x * (GW + .1), GD, GH + .1), (x * (GW + .1), GD, 0)], .16, chrome, 8) for x in (-1, 1)] + [tube([(-GW, GD, GH + .1), (GW, GD, GH + .1)], .16, chrome, 8)]; return join('goal', q)
def world(k=1.0):
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; N, K = nt.nodes.new, nt.links.new; bg = nt.nodes['Background']; tc = N('ShaderNodeTexCoord'); sp = N('ShaderNodeSeparateXYZ'); cr = N('ShaderNodeValToRGB'); K(tc.outputs['Generated'], sp.inputs[0]); K(sp.outputs['Z'], cr.inputs[0]); e = cr.color_ramp; e.elements[0].position = 0; e.elements[0].color = (.95, .30, .22, 1); e.elements[1].position = .8; e.elements[1].color = (.012, .016, .07, 1)
    for p, c in ((.05, (.80, .16, .30, 1)), (.14, (.36, .07, .34, 1)), (.30, (.09, .04, .22, 1)), (.5, (.03, .026, .12, 1))): e.elements.new(p).color = c
    mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.4, 1.4, 5.5); no = N('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 2.1; no.inputs['Detail'].default_value = 7; c2 = N('ShaderNodeValToRGB'); c2.color_ramp.elements[0].position = .50; c2.color_ramp.elements[1].position = .72; c2.color_ramp.elements[1].color = (.42, .13, .30, 1); mx = N('ShaderNodeMixRGB'); mx.blend_type = 'ADD'; mx.inputs[0].default_value = .85; K(tc.outputs['Generated'], mp.inputs[0]); K(mp.outputs[0], no.inputs['Vector']); K(no.outputs[0], c2.inputs[0]); K(cr.outputs[0], mx.inputs[1]); K(c2.outputs[0], mx.inputs[2]); K(mx.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = k
def cycles(s, w=0, h=0, b=3):
    sc.render.engine = 'CYCLES'; c = sc.cycles; c.samples, c.use_denoising, c.max_bounces = s, True, b; sc.view_settings.view_transform = 'Standard'; sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 94
    if w: sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100
def pano(f, w, s, z, b=0): cycles(s, w, w // 2, b); c = bpy.data.cameras.new('c'); c.type = 'PANO'; c.panorama_type = 'EQUIRECTANGULAR'; c.clip_end = 9000; o = bpy.data.objects.new('c', c); o.location = (0, 0, z); o.rotation_euler = (pi / 2, 0, 0); sc.collection.objects.link(o); sc.camera = o; sc.render.filepath = os.path.join(OUT, f); bpy.ops.render.render(write_still=True)
def city():                                              # thousands of windows, painted by a shader
    M_ = bpy.data.materials.new('city'); M_.use_nodes = True; nt = M_.node_tree; nt.nodes.clear(); N, K = nt.nodes.new, nt.links.new
    def ma(op, a, b=None):
        n = N('ShaderNodeMath'); n.operation = op
        for i, x in enumerate((a, b)):
            if x is None: continue
            if isinstance(x, (int, float)): n.inputs[i].default_value = x
            else: K(x, n.inputs[i])
        return n.outputs[0]
    g = N('ShaderNodeNewGeometry'); s = N('ShaderNodeSeparateXYZ'); K(g.outputs['Position'], s.inputs[0]); nn = N('ShaderNodeSeparateXYZ'); K(g.outputs['Normal'], nn.inputs[0]); ob = N('ShaderNodeObjectInfo'); rnd = ob.outputs['Random']; side = ma('GREATER_THAN', ma('ABSOLUTE', nn.outputs[0]), .5); u = ma('ADD', ma('MULTIPLY', s.outputs[1], side), ma('MULTIPLY', s.outputs[0], ma('SUBTRACT', 1, side))); cu, cv = ma('DIVIDE', u, 5.4), ma('DIVIDE', s.outputs[2], 5.6); fu, fv = ma('FRACT', cu), ma('FRACT', cv); win = ma('MULTIPLY', ma('MULTIPLY', ma('GREATER_THAN', fu, .2), ma('LESS_THAN', fu, .84)), ma('MULTIPLY', ma('GREATER_THAN', fv, .24), ma('LESS_THAN', fv, .80))); flat = ma('LESS_THAN', ma('ABSOLUTE', nn.outputs[2]), .5)
    cb = N('ShaderNodeCombineXYZ'); K(ma('FLOOR', cu), cb.inputs[0]); K(ma('FLOOR', cv), cb.inputs[1]); K(ma('MULTIPLY', rnd, 91.7), cb.inputs[2]); wn = N('ShaderNodeTexWhiteNoise'); K(cb.outputs[0], wn.inputs[0]); lit = ma('MULTIPLY', ma('GREATER_THAN', wn.outputs['Value'], ma('ADD', .52, ma('MULTIPLY', rnd, .34))), ma('MULTIPLY', win, flat)); cr = N('ShaderNodeValToRGB'); cr.color_ramp.interpolation = 'CONSTANT'; sc2 = N('ShaderNodeSeparateColor'); K(wn.outputs['Color'], sc2.inputs[0]); K(sc2.outputs[1], cr.inputs[0]); e = cr.color_ramp; e.elements[0].color = (1, .56, .22, 1); e.elements[1].position = .93; e.elements[1].color = (*rgb(MINT), 1)
    for p, c in ((.34, (1, .74, .42, 1)), (.58, (.62, .78, 1, 1)), (.76, (.95, .90, .80, 1)), (.87, (*rgb(PINK), 1))): e.elements.new(p).color = c
    k = ma('ADD', ma('MULTIPLY', ma('MULTIPLY', lit, ma('ADD', .35, sc2.outputs[2])), 1.5), .0); em = N('ShaderNodeEmission'); K(cr.outputs[0], em.inputs[0]); K(k, em.inputs[1]); bs = N('ShaderNodeEmission'); bs.inputs[0].default_value = (.020, .016, .055, 1); ad = N('ShaderNodeAddShader'); K(em.outputs[0], ad.inputs[0]); K(bs.outputs[0], ad.inputs[1]); cd = N('ShaderNodeCameraData'); hz = ma('SUBTRACT', 1, ma('EXPONENT', ma('DIVIDE', cd.outputs['View Distance'], -1900))); h2 = N('ShaderNodeEmission'); hr = N('ShaderNodeValToRGB'); K(ma('ADD', ma('DIVIDE', s.outputs[2], 700), .45), hr.inputs[0]); hr.color_ramp.elements[0].color = (.62, .15, .26, 1); hr.color_ramp.elements[1].color = (.16, .045, .24, 1); K(hr.outputs[0], h2.inputs[0]); mx = N('ShaderNodeMixShader'); K(hz, mx.inputs[0]); K(ad.outputs[0], mx.inputs[1]); K(h2.outputs[0], mx.inputs[2]); o = N('ShaderNodeOutputMaterial'); K(mx.outputs[0], o.inputs[0]); rf = mat('sign', PINK, .5, 0, 5)
    box((0, 0, -345), (16000, 16000, 10), M_, 0)
    for i in range(1500):
        a = R.uniform(0, 2 * pi); d = 390 * (R.uniform(1, 9) ** .95); w, l = R.uniform(26, 58) * (1 + d / 3000), R.uniform(26, 58) * (1 + d / 3000); el = R.uniform(-4, 13) if R.random() < .72 else R.uniform(13, 26) * (1 if d < 1300 else .6); top = min(d * math.tan(math.radians(el)), 420); x, y = math.cos(a) * d, math.sin(a) * d; h = top + 345; b = box((x, y, top - h / 2), (w, l, h), M_, 0, ('Z', R.choice((0, .2, .5, .8, 1.1))))
        if R.random() < .3 and top > 40: box((x, y, top + 9), (w * .5, l * .5, 18), M_, 0); box((x, y, top + 40), (1.2, 1.2, 60), mat('mast', 0x141428), 0); orb((x, y, top + 70), 2.2, mat('red', 0xff2030, .5, 0, 12), 8)
        if R.random() < .16 and d < 1500: c = R.choice(((MINT, 'n1'), (PINK, 'n2'), (0xffc21c, 'n3'), (0x7a5cff, 'n4'))); m = mat(c[1], c[0], .5, 0, 5); t = Vector((-math.cos(a), -math.sin(a), 0)); u_ = Vector((-t.y, t.x, 0)); [box(Vector((x, y, top - 4)) + t * max(w, l) * .74 + u_ * k * w * .42, (1.6, 1.6, 60), m, 0) for k in (-1, 1)]
    for i, (txt, c) in enumerate((('QUACK', 0xffc21c), ('NOODLES', PINK), ('TURBO', MINT), ('BOING!', 0xffc21c), ('OPEN 25H', PINK), ('DUCK SOAP', MINT), ('HONK', 0xff7a1a), ('ZOOM', 0x7a5cff))):
        a = i / 8 * 2 * pi + .3; cu = bpy.data.curves.new(txt, 'FONT'); cu.body = txt; cu.size = 42; cu.extrude = 1.5; cu.align_x = 'CENTER'; o = bpy.data.objects.new(txt, cu); sc.collection.objects.link(o); o.location = (math.cos(a) * 322, math.sin(a) * 322, 92 + 16 * (i % 3)); o.rotation_euler = (pi / 2, 0, a - pi / 2); cu.materials.append(mat('t%x' % c, c, .5, 0, 6)); box((math.cos(a) * 346, math.sin(a) * 346, -120 + 16 * (i % 3)), (96, 34, 420), M_, 0, ('Z', a - pi / 2))
def poster(w=1920, h=1080, sm=72):                       # the box art: every ray of light is calculated
    W_ = bpy.data.worlds.new('p'); sc.world = W_; W_.use_nodes = True; nt = W_.node_tree; N, K = nt.nodes.new, nt.links.new; tc = N('ShaderNodeTexCoord'); mp = N('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (0, 0, 2.35); en = N('ShaderNodeTexEnvironment'); en.image = bpy.data.images.load(os.path.join(OUT, 'sky.jpg')); gm = N('ShaderNodeGamma'); gm.inputs[1].default_value = 1.25; K(tc.outputs['Generated'], mp.inputs[0]); K(mp.outputs[0], en.inputs[0]); K(en.outputs[0], gm.inputs[0]); K(gm.outputs[0], nt.nodes['Background'].inputs[0]); nt.nodes['Background'].inputs[1].default_value = 1.15
    f = mesh('floor', [(-90, -40, 0), (90, -40, 0), (90, 140, 0), (-90, 140, 0)], [(0, 1, 2, 3)], mat('wet', 0x161a30, .12)); nt = f.data.materials[0].node_tree; no = nt.nodes.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = .55; no.inputs['Detail'].default_value = 6; tc = nt.nodes.new('ShaderNodeNewGeometry'); cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position, cr.color_ramp.elements[1].position = .42, .62; cr.color_ramp.elements[0].color, cr.color_ramp.elements[1].color = (.03,) * 3 + (1,), (.36,) * 3 + (1,); nt.links.new(tc.outputs['Position'], no.inputs['Vector']); nt.links.new(no.outputs[0], cr.inputs[0]); nt.links.new(cr.outputs[0], nt.nodes['Principled BSDF'].inputs['Roughness'])
    def neonof(c): return mat('neon%x' % c, c, .4, 0, 5)
    def car(fn, col, at, rz, hats=(), off=False, tilt=(0, 0), team=MINT):
        M = Matrix.Translation(at) @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Rotation(tilt[0], 4, 'X') @ Matrix.Rotation(tilt[1], 4, 'Y'); pm = MT.get('p%x' % col) or mat('p%x' % col, col, .22, .25); pm.node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value = 1; q = [(fn(), Matrix())]
        for x in (-1, 1):
            for y in (-1.28, 1.28): q.append((wheel(off), Matrix.Translation((x * (1.05 if off else .96), y, .70 if off else .57)) @ Matrix.Rotation((0 if x > 0 else pi) + (.38 if y > 0 else 0), 4, 'Z') @ Matrix.Scale(1 if off else .94, 4)))
        for hf, z, y, k in hats: q.append((hf(), Matrix.Translation((0, y, z)) @ Matrix.Scale(k, 4)))
        for o, m in q:
            o.matrix_world = M @ m
            for i, mt in enumerate(o.data.materials):
                if mt.name == 'paint': o.data.materials[i] = pm
                if mt.name == 'neon': o.data.materials[i] = neonof(team)
    def flame(at, d, c, n=1.0):
        d = Vector(d).normalized(); o = lathe([(.17, 0), (.24, .35), (.16, 1.3), (.001, 2.7 * n)], mat('fl%x' % c, c, .5, 0, 14), 16); o.matrix_world = Matrix.Translation(at) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    car(volt, 0x10d8a8, (-1.75, -4.4, 0), pi + .52, ((duck, 1.56, -.22, 1), (shades, 1.56, -.22, 1)), tilt=(0, -.05)); car(robo, 0xe0714a, (3.0, -2.2, 0), pi - .42, ((star, 1.62, -.16, 1),), team=PINK); car(chonk, 0xff2e63, (-7.0, 1.6, 0), pi + .55, ((cone, 2.12, -.25, .85),), True, team=PINK); car(toasty, 0x3ce08a, (8.0, 1.6, 0), pi - .7, ((toast, 1.42, .2, 1.2),)); car(hotdog, 0xffb020, (4.9, 5.6, 5.3), pi - .95, ((cap, 1.54, -.75, 1), (prop, 2.1, -.75, 1)), tilt=(.42, .5))
    b = soccer(); b.matrix_world = Matrix.Translation((-.6, 4.4, 5.6)) @ Matrix.Rotation(.6, 4, 'X') @ Matrix.Scale(1.05, 4); b.data.materials[0] = mat('ballp', 0x14172c, .2, .5); g = goal(); g.matrix_world = Matrix.Translation((0, 21, 0)) @ Matrix.Scale(1.15, 4); g.data.materials[0] = neonof(PINK)
    for x in (-.28, .28): flame(Vector((4.9, 5.6, 5.3)) + Matrix.Rotation(pi - .95, 3, 'Z') @ Matrix.Rotation(.42, 3, 'X') @ Vector((x, -2.3, .4)), Matrix.Rotation(pi - .95, 3, 'Z') @ Matrix.Rotation(.42, 3, 'X') @ Vector((0, -1, 0)), 0xffa020)
    for i in range(90): a = R.uniform(0, 2 * pi); d = R.uniform(1, 13); orb((-.6 + math.cos(a) * d, R.uniform(-3, 9), max(.08, 3.2 + math.sin(a) * d * .45)), R.uniform(.02, .06), neonof(R.choice((MINT, PINK, 0xffc21c))), 5)
    for at, c, e, s, to in (((-11, -9, 6), (.25, 1, .85), 1500, 5, (-2, -3, 1)), ((12, -8, 5), (1, .22, .45), 1700, 5, (3, -1, 1)), ((0, -14, 9), (1, .95, .9), 900, 7, (0, -2, 1)), ((0, 13, 12), (.7, .5, 1), 2600, 9, (0, 0, 1))):
        l = bpy.data.lights.new('a', 'AREA'); l.energy, l.color, l.size = e, c, s; o = bpy.data.objects.new('a', l); o.location = at; o.rotation_euler = (Vector(to) - Vector(at)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(o)
    c = bpy.data.cameras.new('c'); c.lens = 25; c.dof.use_dof = True; c.dof.focus_distance = 8.4; c.dof.aperture_fstop = 1.6; o = bpy.data.objects.new('c', c); o.location = (.4, -12.2, 1.15); o.rotation_euler = (Vector((.5, 2, 2.75)) - Vector(o.location)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(o); sc.camera = o; cycles(sm, w, h, 5); sc.render.filepath = os.path.join(OUT, 'poster.jpg'); bpy.ops.render.render(write_still=True)
if __name__ == '__main__':
    if JOB == 'poster': poster(); sys.exit()
    if JOB == 'small':                                   # a duck with few triangles, so there can be two thousand of them
        def weenie(): bun = mat('bun2', 0xf0a848, .6); return join('weenie', [orb((x * .19, 0, .2), (.2, .62, .2), bun, 10) for x in (-1, 1)] + [orb((0, 0, .33), (.16, .8, .16), mat('saus', 0xd8301c, .35), 10), tube([(math.sin(i * 1.9) * .08, -.6 + i * .12, .5) for i in range(11)], .04, mat('must', 0xffd21c, .4), 5)])
        for f, nm, r in ((duck, 'duck_lo', .055), (toast, 'toast_lo', .5), (weenie, 'dog', 1), (weenie, 'dog_lo', .5), (star, 'star_lo', .3), (cone, 'cone_lo', .3)): o = f(); o.name = o.data.name = nm; d = o.modifiers.new('d', 'DECIMATE'); d.ratio = r; print('small', nm, int(len(o.data.polygons) * r))
        bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'small.glb'), export_format='GLB', export_apply=True, export_yup=True); sys.exit()
    if JOB == 'sky': world(1.0); city(); pano('sky.jpg', 4096, 20, 8)
    else:
        curb, gl = shell(); B = bowl(); scr = quads('screen', SCR, mat('screen', 0x5060c0, .5, 0, 1.0)); rib = ribbon(); fl = mesh('field', [(-70, -84, 0), (70, -84, 0), (70, 84, 0), (-70, 84, 0)], [(0, 1, 2, 3)], mat('field', 0x4a5078, .8), False); world(.5); cycles(24); gl.hide_render = True; gs = []
        for s, c in ((-1, 'ledm'), (1, 'ledp')): o = goal(); o.data.transform(Matrix.Translation((0, s * L, 0)) @ Matrix.Rotation(0 if s > 0 else pi, 4, 'Z')); o.data.materials[0] = MT[c]; o.name = 'tmp'; gs.append(o)
        if JOB == 'env': pano('env.jpg', 1024, 64, 5, 3)
        if JOB == 'light':
            u = fl.data.uv_layers.new(name='u'); [setattr(u.data[i], 'uv', c) for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1)))]; im = bpy.data.images.new('lm', 1120, 1344, float_buffer=True); nt = fl.data.materials[0].node_tree; t = nt.nodes.new('ShaderNodeTexImage'); t.image = im; nt.nodes.active = t; bpy.context.view_layer.objects.active = fl; fl.select_set(True); sc.cycles.samples = 48; bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, margin=2); a = np.array(im.pixels[:], np.float32).reshape(1344, 1120, 4); print('light max', a[..., :3].max(), 'mean', a[..., :3].mean()); a[..., :3] = np.clip(a[..., :3] / 4, 0, 1) ** (1 / 2.2); o = bpy.data.images.new('o', 1120, 1344); o.colorspace_settings.name = 'Non-Color'; o.pixels.foreach_set(a.ravel()); o.filepath_raw = os.path.join(OUT, 'light.png'); o.file_format = 'PNG'; o.save()
        if JOB == 'geo':
            fast = os.environ.get('FAST')
            for o in (curb, B):                          # paint the light into the corners of every wall and seat row
                a = o.data.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER'); o.data.color_attributes.active_color = a; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; sc.cycles.samples = 4 if fast else 48; bpy.ops.object.bake(type='COMBINED', target='VERTEX_COLORS'); n = len(o.data.loops); c = np.zeros(n * 4, np.float32); a.data.foreach_get('color', c); c = c.reshape(-1, 4); c[:, :3] = np.clip(c[:, :3] / 4, 0, 1); c[:, 3] = 1; a.data.foreach_set('color', c.ravel())
            for o in gs + [fl]: bpy.data.objects.remove(o)
            [f() for f in (volt, toasty, toast, hotdog, chonk, robo, wheel, duck, shades, cone, crown, cap, prop, fin, star, soccer, nitro, pads, goal, fan, blimp)]; wheel(True); bpy.ops.object.select_all(action='SELECT'); p = os.path.join(OUT, 'models.glb'); bpy.ops.export_scene.gltf(filepath=p, export_format='GLB', export_apply=True, export_yup=True, export_lights=False, export_cameras=False, export_vertex_color='ACTIVE', export_all_vertex_colors=False); print({o.name: len(o.data.polygons) for o in bpy.data.objects if o.type == 'MESH'}); print('glb', os.path.getsize(p) // 1024, 'KB')
