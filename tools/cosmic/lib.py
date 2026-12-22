"""Shared Blender building blocks for the cosmic Christmas lyric Short (no voxels: smooth, glossy, glowing)."""
import bpy, math, random, os
import numpy as np
from mathutils import Vector, Matrix, Quaternion, Euler, noise

FPS = 30
BEAT0, BEAT = 0.79, 0.6122
V = Vector


def reset(w, h, spp):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    c = s.cycles
    c.device = 'CPU'
    c.samples = spp
    c.use_adaptive_sampling = True
    c.adaptive_threshold = 0.06
    c.use_denoising = True
    c.denoiser = 'OPENIMAGEDENOISE'
    c.denoising_prefilter = 'FAST'
    c.max_bounces = 3
    c.diffuse_bounces = 1
    c.glossy_bounces = 2
    c.transmission_bounces = 3
    c.transparent_max_bounces = 6
    c.sample_clamp_indirect = 3
    c.sample_clamp_direct = 12
    c.caustics_reflective = c.caustics_refractive = False
    s.render.use_persistent_data = True
    s.render.use_motion_blur = True
    s.render.motion_blur_shutter = 0.45
    s.render.resolution_x, s.render.resolution_y = w, h
    s.render.fps = FPS
    s.view_settings.view_transform = 'Standard'
    s.view_settings.exposure = -0.05
    s.render.image_settings.file_format = 'PNG'
    s.render.image_settings.compression = 10
    # bloom, before the view transform
    s.use_nodes = True
    n, l = s.node_tree.nodes, s.node_tree.links
    n.clear()
    rl, gl, out = n.new('CompositorNodeRLayers'), n.new('CompositorNodeGlare'), n.new('CompositorNodeComposite')
    gl.glare_type = 'BLOOM'
    gl.quality = 'MEDIUM'
    for k, v in dict(Threshold=1.0, Strength=0.45, Size=0.5, Saturation=1.0).items():
        if k in gl.inputs:
            gl.inputs[k].default_value = v
    l.new(rl.outputs['Image'], gl.inputs['Image'])
    l.new(gl.outputs['Image'], out.inputs['Image'])
    return s


def world(path, strength=1.0, rot=0.0):
    w = bpy.data.worlds.new('W')
    bpy.context.scene.world = w
    w.use_nodes = True
    n, l = w.node_tree.nodes, w.node_tree.links
    e = n.new('ShaderNodeTexEnvironment')
    e.image = bpy.data.images.load(path)
    m, tc = n.new('ShaderNodeMapping'), n.new('ShaderNodeTexCoord')
    m.inputs['Rotation'].default_value = (0, 0, rot)
    l.new(tc.outputs['Generated'], m.inputs[0]); l.new(m.outputs[0], e.inputs[0])
    b = n['Background']
    b.inputs[1].default_value = strength
    l.new(e.outputs[0], b.inputs[0])


# ---------- materials ----------
_m = {}


def mat(name, col=(1, 1, 1), rough=.4, metal=0., emit=None, es=0., trans=0., coat=0., ior=1.45, sheen=0.):
    if name in _m:
        return _m[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']
    i = p.inputs
    i['Base Color'].default_value = (*col, 1)
    i['Roughness'].default_value = rough
    i['Metallic'].default_value = metal
    i['Transmission Weight'].default_value = trans
    i['Coat Weight'].default_value = coat
    i['Coat Roughness'].default_value = .05
    i['IOR'].default_value = ior
    i['Sheen Weight'].default_value = sheen
    if emit:
        i['Emission Color'].default_value = (*emit, 1)
        i['Emission Strength'].default_value = es
    m.cycles.emission_sampling = 'NONE'
    _m[name] = m
    return m


def glow(name, col, s):
    return mat(name, (0, 0, 0), .5, emit=col, es=s)


def snowmix(name, base, rough=.6, lo=.25, hi=.6, sparkle=False):
    """base colour with snow lying on every surface that faces up (object space z)"""
    if name in _m:
        return _m[name]
    m = mat(name, base, rough)
    n, l = m.node_tree.nodes, m.node_tree.links
    g, s, r, mx = n.new('ShaderNodeNewGeometry'), n.new('ShaderNodeSeparateXYZ'), n.new('ShaderNodeMapRange'), n.new('ShaderNodeMix')
    mx.data_type = 'RGBA'
    r.inputs[1].default_value, r.inputs[2].default_value = lo, hi
    l.new(g.outputs['Normal'], s.inputs[0]); l.new(s.outputs[2], r.inputs[0]); l.new(r.outputs[0], mx.inputs[0])
    mx.inputs[6].default_value = (*base, 1); mx.inputs[7].default_value = (.82, .9, 1, 1)
    l.new(mx.outputs[2], n['Principled BSDF'].inputs['Base Color'])
    return m


def bubble(name, tint=(1, 1, 1)):
    """thin glass shell: fresnel reflections over full transparency, so it never darkens what is inside"""
    if name in _m:
        return _m[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    n.clear()
    o, mx, tr, gl, lw, pw = (n.new('ShaderNode' + k) for k in ('OutputMaterial', 'MixShader', 'BsdfTransparent', 'BsdfAnisotropic', 'LayerWeight', 'Math'))
    gl.inputs['Roughness'].default_value = .03
    lw.inputs[0].default_value = .22
    pw.operation = 'MULTIPLY_ADD'; pw.inputs[1].default_value = .8; pw.inputs[2].default_value = .035
    l.new(lw.outputs['Facing'], pw.inputs[0]); l.new(pw.outputs[0], mx.inputs[0])
    l.new(tr.outputs[0], mx.inputs[1]); l.new(gl.outputs[0], mx.inputs[2]); l.new(mx.outputs[0], o.inputs[0])
    _m[name] = m
    return m


def stripes(name, a, b, scale=3., twist=1.):
    """candy-cane stripes along local z"""
    if name in _m:
        return _m[name]
    m = mat(name, a, .18, coat=1)
    n, l = m.node_tree.nodes, m.node_tree.links
    tc, w, r = n.new('ShaderNodeTexCoord'), n.new('ShaderNodeTexWave'), n.new('ShaderNodeValToRGB')
    mp = n.new('ShaderNodeMapping')
    mp.inputs['Rotation'].default_value = (0, .75 * twist, 0)
    w.bands_direction = 'Z'; w.inputs['Scale'].default_value = scale
    r.color_ramp.interpolation = 'CONSTANT'
    r.color_ramp.elements[0].color = (*a, 1); r.color_ramp.elements[1].color = (*b, 1); r.color_ramp.elements[1].position = .5
    l.new(tc.outputs['Object'], mp.inputs[0]); l.new(mp.outputs[0], w.inputs[0]); l.new(w.outputs[0], r.inputs[0])
    l.new(r.outputs[0], n['Principled BSDF'].inputs['Base Color'])
    return m


RED = lambda: mat('red', (.62, .008, .02), .22, coat=1)
GOLD = lambda: mat('gold', (1, .58, .16), .18, 1)
WHITE = lambda: mat('snow', (.86, .92, 1), .55, sheen=.4)
WARM = lambda: glow('warm', (1, .40, .07), 7)
ICE = lambda: glow('ice', (.16, .55, 1), 5.5)
BLACK = lambda: mat('coal', (.01, .01, .015), .35)


# ---------- meshes ----------
def link(o, par=None):
    bpy.context.scene.collection.objects.link(o)
    if par:
        o.parent = par
    return o


def empty(loc=(0, 0, 0), par=None, name='E'):
    o = bpy.data.objects.new(name, None)
    o.location = loc
    return link(o, par)


def mesh(name, v, f, m=None, smooth=True, par=None, loc=(0, 0, 0)):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, x)) for x in v], [], [tuple(map(int, x)) for x in f])
    if smooth:
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    for x in (m if isinstance(m, (list, tuple)) else [m] if m else []):
        me.materials.append(x)
    o = bpy.data.objects.new(name, me)
    o.location = loc
    return link(o, par)


def inst(o, loc=(0, 0, 0), rot=(0, 0, 0), sc=1, par=None):
    n = bpy.data.objects.new(o.name, o.data)
    n.location = loc; n.rotation_euler = rot
    n.scale = (sc,) * 3 if isinstance(sc, (int, float)) else sc
    return link(n, par)


_sph = {}


def sphere_data(seg=32, ring=18):
    if (seg, ring) not in _sph:
        v, f = [(0, 0, 1)], []
        for i in range(1, ring):
            a = math.pi * i / ring
            for j in range(seg):
                b = 2 * math.pi * j / seg
                v.append((math.sin(a) * math.cos(b), math.sin(a) * math.sin(b), math.cos(a)))
        v.append((0, 0, -1))
        for j in range(seg):
            k = (j + 1) % seg
            f.append((0, 1 + j, 1 + k))
            f.append((len(v) - 1, 1 + (ring - 2) * seg + k, 1 + (ring - 2) * seg + j))
            for i in range(ring - 2):
                f.append((1 + i * seg + j, 1 + (i + 1) * seg + j, 1 + (i + 1) * seg + k, 1 + i * seg + k))
        _sph[seg, ring] = np.array(v), f
    return _sph[seg, ring]


def ball(r, m, loc=(0, 0, 0), par=None, seg=40, sc=(1, 1, 1)):
    v, f = sphere_data(seg, seg // 2)
    return mesh('ball', v * r * np.array(sc), f, m, True, par, loc)


def dots(pts, r, m, par=None, seg=8, name='dots'):
    """many small spheres merged in one mesh; r scalar or array"""
    v, f = sphere_data(seg, max(4, seg // 2))
    pts = np.asarray(pts, float)
    r = np.broadcast_to(np.asarray(r, float), (len(pts),))
    allv = (v[None] * r[:, None, None] + pts[:, None]).reshape(-1, 3)
    F = [tuple(a + k * len(v) for a in q) for k in range(len(pts)) for q in f]
    return mesh(name, allv, F, m, True, par)


def lathe(prof, m, par=None, seg=40, loc=(0, 0, 0)):
    v, f = [], []
    for r, z in prof:
        for j in range(seg):
            b = 2 * math.pi * j / seg
            v.append((r * math.cos(b), r * math.sin(b), z))
    for i in range(len(prof) - 1):
        for j in range(seg):
            k = (j + 1) % seg
            f.append((i * seg + j, i * seg + k, (i + 1) * seg + k, (i + 1) * seg + j))
    return mesh('lathe', v, f, m, True, par, loc)


def tube(pts, r, m, par=None, cyc=False, res=4):
    c = bpy.data.curves.new('tube', 'CURVE')
    c.dimensions = '3D'; c.bevel_depth = r; c.bevel_resolution = res; c.use_fill_caps = True
    sp = c.splines.new('POLY')
    sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts):
        p.co = (*q, 1)
    sp.use_cyclic_u = cyc; sp.use_smooth = True
    c.materials.append(m)
    return link(bpy.data.objects.new('tube', c), par)


def star(r, m, par=None, loc=(0, 0, 0), depth=.35, inner=.45, n=5):
    v = [(0, -depth * r, 0), (0, depth * r, 0)]
    for i in range(2 * n):
        a = math.pi / 2 + math.pi * i / n
        q = r if i % 2 == 0 else r * inner
        v.append((q * math.cos(a), 0, q * math.sin(a)))
    f = []
    for i in range(2 * n):
        k = (i + 1) % (2 * n)
        f += [(0, 2 + i, 2 + k), (1, 2 + k, 2 + i)]
    return mesh('star', v, f, m, False, par, loc)


def stars(n=2600, R=(120, 420), seed=1, size=.075):
    rng = np.random.default_rng(seed)
    d = rng.normal(size=(n, 3)); d /= np.linalg.norm(d, axis=1)[:, None]
    r = rng.uniform(*R, n)
    s = r * size / 60 * rng.pareto(2.6, n).clip(.25, 3.2)
    g = rng.random(n)
    for k, (lo, hi, c, e) in enumerate(((0, .6, (.6, .8, 1), 4), (.6, .85, (1, .65, .3), 4), (.85, 1, (1, .3, .7), 4))):
        q = (g >= lo) & (g < hi)
        dots((d * r[:, None])[q], s[q], glow('star%d' % k, c, e), seg=5, name='stars')


def flakes(box, n, seed=2, r=.02, m=None):
    rng = np.random.default_rng(seed)
    p = rng.uniform(np.array(box[0]), np.array(box[1]), (n, 3))
    return dots(p, r * rng.uniform(.5, 1.6, n), m or glow('flake', (.75, .88, 1), 1.6), seg=5, name='flakes')


def pine(h=2., seed=0, nb=170, nn=60, mats=None, snow=True, w=.42, nl=1., fr=.42):
    """conifer built from drooping branches with real needles (not cones, not cubes)"""
    rng = np.random.default_rng(seed)
    tris, F = [], 0
    k = np.arange(nb)
    t = 1 - np.sqrt(rng.random(nb))            # more branches low
    t = np.sort(t) * .97
    ang = k * 2.39996 + rng.normal(0, .15, nb)
    L = h * w * (1 - t) ** .85 * rng.uniform(.82, 1.08, nb) + h * .03
    z0 = h * (.1 + .9 * t)
    s = rng.uniform(.06, 1, (nb, nn))
    droop = .5
    d = np.stack([np.cos(ang), np.sin(ang)], 1)
    # points on branches
    rad = s * L[:, None]
    P = np.stack([d[:, None, 0] * rad, d[:, None, 1] * rad, z0[:, None] - droop * rad * s * .9 + .12 * rad], -1).reshape(-1, 3)
    D = np.repeat(d[:, None], nn, 1).reshape(-1, 2)
    LL = np.repeat(L[:, None], nn, 1).ravel()
    ln = (.16 * LL + .035 * h) * rng.uniform(.6, 1.1, len(P)) * (1.15 - .6 * s.ravel()) * nl
    side = rng.normal(size=(len(P), 3)) * (1, 1, .5)
    dirn = side + np.c_[D * 1.1, np.full(len(P), -.05)]
    dirn /= np.linalg.norm(dirn, axis=1)[:, None]
    up = np.cross(dirn, rng.normal(size=dirn.shape)); up /= np.linalg.norm(up, axis=1)[:, None]
    wd = ln * .17
    a, b, c = P + up * wd[:, None], P - up * wd[:, None], P + dirn * ln[:, None]
    VV = np.stack([a, b, c], 1).reshape(-1, 3)
    FF = np.arange(len(VV)).reshape(-1, 3)
    m = mats or [mat('needle', (.012, .13, .075), .5), mat('needlesnow', (.75, .87, 1), .6)]
    o = mesh('pine', VV, FF, m, False)
    if snow:
        idx = ((s.ravel() > .45) & (rng.random(len(P)) < fr)).astype(int)
        o.data.polygons.foreach_set('material_index', idx)
    o.data.update()
    return o


def spiral(h, turns, w=.42, n=160, ph=0, off=.02):
    t = np.linspace(0.02, .96, n)
    # evenly spaced along the visible length
    u = 1 - np.sqrt(1 - t)
    r = h * (w * (1 - u) ** .85 + off) * .93
    a = 2 * np.pi * turns * u + ph
    return np.stack([r * np.cos(a), r * np.sin(a), h * (.1 + .9 * u) - .3 * r], 1)


def xmas_tree(h, par=None, seed=0, big=False):
    e = empty(par=par, name='tree')
    p = pine(h, seed, 1000, 150, nl=.42, fr=.3) if big else pine(h, seed, 170, 60, nl=.75)
    p.parent = e
    tube([(0, 0, -.02 * h), (0, 0, .9 * h)], .018 * h, mat('bark', (.07, .03, .015), .8), e)
    if big:
        for j, (c, s) in enumerate((((1, .40, .07), 10), ((.12, .5, 1), 8), ((1, .06, .28), 8))):
            q = spiral(h, 7, n=230, ph=j * 2.09)
            dots(q, .0062 * h, glow('fairy%d' % j, c, s), e, 8)
        rng = np.random.default_rng(3)
        for j, m in enumerate((RED(), GOLD(), mat('bblue', (.03, .2, .9), .12, .6, coat=1), mat('bpink', (.95, .1, .4), .15, .5, coat=1))):
            q = spiral(h, 5.3, n=26, ph=j * 1.57 + .5, off=.012)
            q += rng.normal(0, .008 * h, q.shape)
            dots(q, .021 * h * rng.uniform(.75, 1.2, len(q)), m, e, 20)
    else:
        q = spiral(h, 5, n=70, ph=seed)
        dots(q, .011 * h, WARM(), e, 6)
    star(.085 * h if big else .1 * h, glow('topstar', (1, .5, .1), 4), e, (0, 0, 1.03 * h))
    return e


def snowman(par=None, helmet=True):
    """hero: snowman astronaut with santa hat. ~2 units tall, faces -y. returns dict of joints"""
    r = empty(par=par, name='snowman')
    sn = WHITE()
    ball(.62, sn, (0, 0, .52), r, 48, (1, 1, .92))
    body = empty((0, 0, .95), r)
    ball(.46, sn, (0, 0, .25), body, 48, (1, 1, .95))
    for z in (.08, .27, .46):
        ball(.045, BLACK(), (0, -.455 + abs(z - .25) * .22, z), body, 16)
    # scarf
    tube([(.36 * math.cos(a), .36 * math.sin(a), .6 + .02 * math.sin(3 * a)) for a in np.linspace(0, 2 * math.pi, 40)[:-1]], .085, RED(), body, True)
    tail = empty((.2, -.3, .58), body)
    tube([(0, -.02, 0), (.04, -.12, -.16), (.05, -.13, -.34), (.09, -.14, -.52)], .075, RED(), tail)
    arms = []
    for sx in (-1, 1):
        a = empty((sx * .4, 0, .38), body)
        tube([(0, 0, 0), (sx * .25, -.02, .1), (sx * .5, -.04, .3)], .035, mat('bark', (.07, .03, .015), .8), a)
        ball(.115, RED(), (sx * .53, -.04, .34), a, 24)
        arms.append(a)
    head = empty((0, 0, .72), body)
    ball(.34, sn, (0, 0, .22), head, 48)
    for sx in (-1, 1):
        ball(.05, BLACK(), (sx * .125, -.305, .3), head, 20)
        ball(.014, glow('eyeglint', (1, 1, 1), 5), (sx * .125 + .018, -.352, .32), head, 8)
        ball(.055, mat('cheek', (1, .28, .3), .6), (sx * .2, -.275, .17), head, 16, (1, .35, .7))
    for a in np.linspace(-.75, .75, 7):
        ball(.02, BLACK(), (.17 * math.sin(a), -.325 + .04 * abs(a), .185 - .09 * math.cos(a)), head, 10)
    n = lathe([(.055, 0), (.04, .12), (.02, .24), (0.001, .3)], mat('carrot', (1, .22, .02), .45), head, 20, (0, -.31, .23))
    n.rotation_euler = (math.radians(95), 0, 0)
    # santa hat
    hat = empty((0, .03, .45), head)
    hat.rotation_euler = (.12, .12, 0)
    tube([(.25 * math.cos(a), .25 * math.sin(a), 0) for a in np.linspace(0, 2 * math.pi, 30)[:-1]], .065, WHITE(), hat, True)
    vs, fs, sg = [], [], 24
    for i, u in enumerate(np.linspace(0, 1, 12)):
        c = (.3 * u ** 2, .04 * u, .48 * u - .30 * u ** 3)
        rr = .255 * (1 - u) ** .8 + .02
        for j in range(sg):
            b = 2 * math.pi * j / sg
            vs.append((c[0] + rr * math.cos(b), c[1] + rr * math.sin(b), c[2]))
    for i in range(11):
        for j in range(sg):
            fs.append((i * sg + j, i * sg + (j + 1) % sg, (i + 1) * sg + (j + 1) % sg, (i + 1) * sg + j))
    mesh('hat', vs, fs, mat('felt', (.6, .01, .02), .7, sheen=.5), True, hat)
    ball(.085, WHITE(), (.31, .04, .17), hat, 20)
    if helmet:
        ball(.66, bubble('visor'), (0, 0, .34), head, 48).visible_shadow = False
        tube([(.42 * math.cos(a), .42 * math.sin(a), -.15) for a in np.linspace(0, 2 * math.pi, 40)[:-1]], .05, GOLD(), head, True)
    return dict(root=r, body=body, head=head, arms=arms, tail=tail)


def house(par=None, loc=(0, 0, 0), rot=0, sc=1, seed=0):
    e = empty(loc, par); e.rotation_euler = (0, 0, rot); e.scale = (sc,) * 3
    wall = mat('wall%d' % (seed % 3), ((.28, .1, .04), (.36, .13, .1), (.2, .1, .07))[seed % 3], .7)
    w, d, h, rf = .7, .6, .75, .62
    mesh('h', [(-w, -d, 0), (w, -d, 0), (w, d, 0), (-w, d, 0), (-w, -d, h), (w, -d, h), (w, d, h), (-w, d, h), (0, -d, h + rf), (0, d, h + rf)],
         [(0, 1, 5, 8, 4), (2, 3, 7, 9, 6), (1, 2, 6, 5), (3, 0, 4, 7)], wall, False, e)
    # thick rounded snow roof
    for s in (-1, 1):
        o = mesh('roof', [(x, y, z) for z in (-.07, .07) for x in (-.56, .56) for y in (-.78, .78)],
                 [(0, 1, 3, 2), (4, 6, 7, 5), (0, 2, 6, 4), (1, 5, 7, 3), (0, 4, 5, 1), (2, 3, 7, 6)], WHITE(), False, e,
                 (s * .42, 0, h + rf / 2 + .02))
        o.rotation_euler = (0, s * math.atan2(rf, w), 0)
        b = o.modifiers.new('b', 'BEVEL'); b.width = .06; b.segments = 4
        q = np.linspace(0, 1, 9)[:, None]
        dots(np.array([[0, -d - .2, h + rf + .02]]) * (1 - q) + np.array([[s * .86, -d - .2, h - .14]]) * q, .035, WARM(), e, 8)
    win = glow('window', (1, .5, .13), 5)
    for x, z, a, b in ((-.36, .42, .13, .15), (.36, .42, .13, .15), (0, .95, .1, .12)):
        mesh('win', [(x - a, -d - .012, z - b), (x + a, -d - .012, z - b), (x + a, -d - .012, z + b), (x - a, -d - .012, z + b)], [(0, 1, 2, 3)], win, False, e)
        for q in ([(x, -d - .02, z - b), (x, -d - .02, z + b)], [(x - a, -d - .02, z), (x + a, -d - .02, z)]):
            tube(q, .014, mat('frame', (.75, .7, .65), .6), e, res=1)
    mesh('door', [(-.13, -d - .012, 0), (.13, -d - .012, 0), (.13, -d - .012, .46), (-.13, -d - .012, .46)], [(0, 1, 2, 3)], RED(), False, e)
    return e


# ---------- lyric words ----------
FONT = None


def word(txt, size=1., style='gold', par=None, loc=(0, 0, 0), track=.02):
    """one object per letter, centred on the parent empty; faces -y"""
    root = empty(loc, par, 'W_' + txt)
    face, side = {
        'gold': (glow('t_gold', (1, .40, .03), 1.35), mat('t_golds', (.9, .32, .05), .25, .9)),
        'ice': (glow('t_ice', (.45, .82, 1), 1.25), mat('t_ices', (.05, .28, .8), .2, .5, coat=1)),
        'red': (glow('t_red', (1, .015, .03), 1.5), mat('t_reds', (.95, .8, .7), .3)),
        'pink': (glow('t_pink', (1, .07, .36), 1.35), mat('t_pinks', (.3, .02, .5), .2, .5, coat=1)),
    }[style]
    x, out = 0., []
    for ch in txt:
        if ch == ' ':
            x += .3 * size
            continue
        c = bpy.data.curves.new('L_' + ch, 'FONT')
        c.body = ch; c.font = FONT; c.size = size
        c.extrude = .11 * size; c.bevel_depth = .022 * size; c.bevel_resolution = 2
        c.align_x = 'LEFT'
        tmp = link(bpy.data.objects.new('tmp', c))
        dg = bpy.context.evaluated_depsgraph_get(); dg.update()
        me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
        bpy.data.objects.remove(tmp)
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
        x0, x1 = co[:, 0].min(), co[:, 0].max()
        cx, cy = (x0 + x1) / 2, size * .36
        co -= (cx, cy, 0)
        me.vertices.foreach_set('co', co.ravel())
        me.materials.clear(); me.materials.append(side); me.materials.append(face)
        nz = np.empty(len(me.polygons) * 3); me.polygons.foreach_get('normal', nz)
        me.polygons.foreach_set('material_index', (nz.reshape(-1, 3)[:, 2] > .9).astype(int))
        o = link(bpy.data.objects.new('L', me), root)
        o.rotation_euler = (math.pi / 2, 0, 0)
        o.location = (x + (x1 - x0) / 2, 0, 0)
        x += (x1 - x0) + (track + .045) * size
        out.append(o)
    for o in out:
        o.location.x -= (x - (track + .045) * size) / 2
    root['w'] = x
    return dict(root=root, letters=out, base=[o.location.copy() for o in out], size=size)


def ease_out_back(u, s=2.2):
    u = min(max(u, 0), 1) - 1
    return 1 + (s + 1) * u ** 3 + s * u ** 2


def smooth(u):
    u = min(max(u, 0), 1)
    return u * u * (3 - 2 * u)


def lerp(a, b, u):
    return a + (b - a) * u


def kick(t, k=7.):
    """1 on every beat, decays"""
    b = (t - BEAT0) / BEAT
    if b < 0:
        return 0.
    return math.exp(-k * (b - math.floor(b)) * BEAT)


def pop(w, t, t0, t1=99, stagger=.03, dur=.2):
    """letters slam in one by one from t0, blow apart at t1"""
    for i, (o, b) in enumerate(zip(w['letters'], w['base'])):
        u = (t - t0 - i * stagger) / dur
        s = max(ease_out_back(u), 0.0001) if u > 0 else .0001
        out = max(0, (t - t1) / .22)
        rng = random.Random(i * 7 + 1)
        o.location = b + V((rng.uniform(-1, 1), -1.5 * rng.random(), rng.uniform(-.6, 1.2))) * w['size'] * 1.6 * out ** 1.5
        sc = s * max(.0001, 1 - out) * (1 + .10 * kick(t) * (u > 1))
        o.scale = (sc,) * 3
        k = max(0, 1 - max(u, 0))
        o.rotation_euler = (math.pi / 2 + k * 1.6 + out * rng.uniform(-3, 3), k * rng.uniform(-1.5, 1.5) + out * rng.uniform(-2, 2), 0)


# ---------- camera / animation ----------
def camera(lens=24):
    c = bpy.data.cameras.new('cam')
    c.lens = lens; c.sensor_fit = 'VERTICAL'; c.sensor_height = 36
    c.clip_end = 2000; c.clip_start = .02
    o = link(bpy.data.objects.new('cam', c))
    o.rotation_mode = 'QUATERNION'
    bpy.context.scene.camera = o
    return o


def look(cam, pos, tgt, roll=0.):
    q = (V(tgt) - V(pos)).to_track_quat('-Z', 'Y')
    q = q @ Quaternion((0, 0, 1), roll)
    if cam.rotation_quaternion.dot(q) < 0:
        q.negate()
    cam.location = pos
    cam.rotation_quaternion = q


def light(kind, loc, col, power, size=1., par=None):
    l = bpy.data.lights.new('l', kind)
    l.color = col; l.energy = power
    if kind == 'AREA':
        l.size = size
    elif kind == 'SUN':
        l.angle = size
    else:
        l.shadow_soft_size = size
    return link(bpy.data.objects.new('l', l), par)if loc is None else _pl(l, loc, par)


def _pl(l, loc, par):
    o = link(bpy.data.objects.new('l', l), par)
    o.location = loc
    return o


def aim(o, tgt):
    o.rotation_euler = (V(tgt) - o.location).to_track_quat('-Z', 'Y').to_euler()


def bake(update, f0, f1, extra=()):
    """evaluate update(t) on every frame and key whatever moved -> gives Cycles real motion blur"""
    s = bpy.context.scene
    obs = list(s.objects)
    prev, moved = {}, set()
    rec = []
    for f in range(f0 - 1, f1 + 2):
        update(f / FPS)
        cur = {}
        for o in obs:
            rot = tuple(o.rotation_quaternion) if o.rotation_mode == 'QUATERNION' else tuple(o.rotation_euler)
            cur[o.name] = (tuple(o.location), rot, tuple(o.scale))
        for k, v in cur.items():
            if prev and prev[k] != v:
                moved.add(k)
        prev = cur
        rec.append((f, cur, [getattr(a, b) for a, b in extra]))
    for name in moved:
        o = s.objects[name]
        act = bpy.data.actions.new(name)
        o.animation_data_create().action = act
        q = o.rotation_mode == 'QUATERNION'
        for pi, path, n in ((0, 'location', 3), (1, 'rotation_quaternion' if q else 'rotation_euler', 4 if q else 3), (2, 'scale', 3)):
            for i in range(n):
                fc = act.fcurves.new(path, index=i)
                fc.keyframe_points.add(len(rec))
                a = np.empty(2 * len(rec))
                a[0::2] = [r[0] for r in rec]; a[1::2] = [r[1][name][pi][i] for r in rec]
                fc.keyframe_points.foreach_set('co', a)
                for kp in fc.keyframe_points:
                    kp.interpolation = 'LINEAR'
        if hasattr(o.animation_data, 'action_slot') and o.animation_data.action_slot is None and act.slots:
            o.animation_data.action_slot = act.slots[0]
    for j, (a, b) in enumerate(extra):
        for f, _, vals in rec:
            setattr(a, b, vals[j])
            a.keyframe_insert(b, frame=f)
