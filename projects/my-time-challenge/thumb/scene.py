#!/usr/bin/env python3
"""1 HOUR part of the thumbnail in Blender (Cycles): the real castle, island and dragon that thumb/export.js took out of the game, with real light.
Usage: python-with-bpy thumb/scene.py out.png [--w 960] [--s 16] [--only dragon|robot|letters] [--part name]"""
import argparse, json, math, os, sys, time
import bpy, numpy as np
from mathutils import Euler, Matrix, Vector
HERE = os.path.dirname(os.path.abspath(__file__)); T3 = os.path.join(HERE, "..", "build", "t3"); P = argparse.ArgumentParser(); P.add_argument("out"); P.add_argument("--w", type=int, default=960); P.add_argument("--h", type=int, default=0); P.add_argument("--s", type=int, default=16); P.add_argument("--only", default=""); P.add_argument("--t", type=int, default=4); P.add_argument("--cam", default=""); P.add_argument("--look", default=""); P.add_argument("--fov", type=float, default=62); P.add_argument("--dragon", default=""); P.add_argument("--robot", default=""); P.add_argument("--fire", type=int, default=1); P.add_argument("--exp", type=float, default=-.74); A = P.parse_args(); t0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; LAY = json.load(open(os.path.join(T3, "layers.json"))); B = lambda x, y, z: Vector((x, -z, y))       # game (y up) -> Blender (z up)
floats = lambda s, d: [float(v) for v in s.split(",")] if s else d

# ---- textures: all the painted tiles of the game in one picture
tx = np.fromfile(os.path.join(T3, "texels.bin"), np.uint8).reshape(-1, 32, 32, 4); G = 8; at = np.zeros((G * 32, G * 32, 4), np.float32)
for i, t in enumerate(tx): r, c = divmod(i, G); at[r * 32:r * 32 + 32, c * 32:c * 32 + 32] = t / 255
img = bpy.data.images.new("atlas", G * 32, G * 32, alpha=True, float_buffer=False); img.alpha_mode = "CHANNEL_PACKED"; img.pixels.foreach_set(at[::-1].reshape(-1)); img.pack()


def tree(name): m = bpy.data.materials.new(name); m.use_nodes = True; n = m.node_tree; n.nodes.clear(); return m, n
class N:                                                                       # short way to write shader nodes
    def __init__(s, t): s.t = t
    def __call__(s, kind, *inp, out=0, **kw):
        n = s.t.nodes.new(kind)
        for k, v in kw.items(): setattr(n, k, v)
        for i, v in enumerate(inp):
            if v is None: continue
            if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, n.inputs[i])
            else: n.inputs[i].default_value = v
        return n.outputs[out]
    def m(s, op, *a): return s("ShaderNodeMath", *a, operation=op)
    def mix(s, f, a, b, mode="MIX"):
        n = s.t.nodes.new("ShaderNodeMix"); n.data_type = "RGBA"; n.blend_type = mode
        for q, v in zip((n.inputs[0], n.inputs[6], n.inputs[7]), (f, a, b)): s.t.links.new(v, q) if isinstance(v, bpy.types.NodeSocket) else setattr(q, "default_value", v)
        return n.outputs[2]


def bsdf(q, color, rough=.8, spec=.3, emit=None, power=0., alpha=None, normal=None, metal=None, trans=0.):
    n = q.t.nodes.new("ShaderNodeBsdfPrincipled"); L = q.t.links
    def put(k, v):
        if v is None: return
        L.new(v, n.inputs[k]) if isinstance(v, bpy.types.NodeSocket) else setattr(n.inputs[k], "default_value", v)
    put("Base Color", color); put("Roughness", rough); put("Specular IOR Level", spec); put("Emission Color", emit); put("Emission Strength", power); put("Alpha", alpha); put("Normal", normal); put("Metallic", metal); put("Transmission Weight", trans); o = q.t.nodes.new("ShaderNodeOutputMaterial"); L.new(n.outputs[0], o.inputs[0]); return n


def blocks(cut):
    m, t = tree("cut" if cut else "blocks"); q = N(t); uv = q("ShaderNodeSeparateXYZ", q("ShaderNodeUVMap", uv_map="uv")); X = [uv.node.outputs[i] for i in range(2)]; at_ = lambda n, o=0: q("ShaderNodeAttribute", attribute_name=n, out=o); lay = at_("lay", 2); kind = at_("kind", 2); col = at_("col", 0)
    c = q.m("MODULO", lay, float(G)); r = q.m("FLOOR", q.m("DIVIDE", lay, float(G))); u = q.m("DIVIDE", q.m("ADD", c, q.m("MULTIPLY", q.m("FRACT", X[0]), .9999)), float(G)); v = q.m("SUBTRACT", 1., q.m("DIVIDE", q.m("ADD", r, q.m("MULTIPLY", q.m("FRACT", X[1]), .9999)), float(G)))
    n = t.nodes.new("ShaderNodeTexImage"); n.image = img; n.interpolation = "Closest"; t.links.new(q("ShaderNodeCombineXYZ", u, v, 0.), n.inputs[0]); rgb, a = n.outputs[0], n.outputs[1]
    is_ = lambda k: q.m("COMPARE", kind, float(k), .4); glow = q.m("MINIMUM", q.m("ADD", q.m("ADD", is_(4), is_(5)), is_(2)), 1.)
    tint = q.mix(q.m("MULTIPLY", is_(0), 1.), (1, 1, 1, 1), a) if not cut else (1, 1, 1, 1); full = q.mix(q.m("SUBTRACT", 1., is_(4)), (1, 1, 1, 1), col); k0 = q.mix(a, (1, 1, 1, 1), col); C = q.mix(is_(0), full, k0) if not cut else col; base = q.mix(1., rgb, C, "MULTIPLY")
    lum = q("ShaderNodeRGBToBW", base); bump = q("ShaderNodeBump", .35 if not cut else .1, .05, None, lum); L = q("ShaderNodeSeparateColor", base); hot = q.m("MAXIMUM", q.m("MAXIMUM", L.node.outputs[0], L.node.outputs[1]), L.node.outputs[2]); pw = q.m("ADD", q.m("MULTIPLY", q.m("MINIMUM", q.m("ADD", is_(4), is_(2)), 1.), q.m("MULTIPLY", q.m("POWER", hot, 2.), GLOW)), q.m("MULTIPLY", is_(5), 1.5))
    isc = lambda *names: __import__("functools").reduce(lambda x, y: q.m("ADD", x, y), [q.m("COMPARE", lay, float(LAY[k]), .4) for k in names]); metal = isc("gold"); smooth = isc("gold", "crystal", "roof", "marble", "glass", "ice", "scales")
    bsdf(q, base, q.m("SUBTRACT", .82, q.m("MULTIPLY", smooth, .5)), .35, emit=base, power=pw, alpha=q.m("GREATER_THAN", a, .5) if cut else None, normal=bump, metal=q.m("MULTIPLY", metal, .75)); return m


def water():
    m, t = tree("water"); q = N(t); co = q("ShaderNodeTexCoord", out=3); w1 = q("ShaderNodeTexNoise", None, None, .55, 3., out=0); t.links.new(co, w1.node.inputs["Vector"]); b = q("ShaderNodeBump", .10, .35, None, w1); bsdf(q, (.012, .10, .16, 1), .04, .6, normal=b, emit=(.02, .25, .35, 1), power=.12); return m


def fall():
    m, t = tree("fall"); q = N(t); co = q("ShaderNodeTexCoord", out=3); mp = q("ShaderNodeMapping", co); mp.node.inputs["Scale"].default_value = (2.2, 2.2, .22); w1 = q("ShaderNodeTexNoise", None, None, 1.2, 4., out=0); t.links.new(mp, w1.node.inputs["Vector"]); f = q("ShaderNodeMapRange", w1, .35, .68, 0., 1.); c = q.mix(f, (.12, .45, .95, 1), (.85, .97, 1, 1)); bsdf(q, c, .3, .5, emit=c, power=1.1); return m


GLOW = 9.; MAT = dict(solid=blocks(False), cut=blocks(True), water=water(), fall=fall())


def mesh(name, D, keep=None, tf=None, coll=None):
    """D: quads from the game. Splits them by material and makes Blender objects (tf = matrix in Blender space)."""
    if keep is not None: D = D[keep]
    out = []; kind = D[:, 24]
    for part, sel in (("solid", (kind == 0) | ((kind >= 3) & (kind <= 5))), ("cut", (kind == 1) | (kind == 2)), ("water", kind == 9), ("fall", kind == 10)):
        d = D[sel]
        if not len(d): continue
        v = d[:, :20].reshape(-1, 4, 5); co = v[:, :, [0, 2, 1]].reshape(-1, 3).copy(); co[:, 1] *= -1; n = len(d); me = bpy.data.meshes.new(name + part); me.vertices.add(n * 4); me.vertices.foreach_set("co", co.reshape(-1)); me.loops.add(n * 4); me.loops.foreach_set("vertex_index", np.arange(n * 4, dtype=np.int32)); me.polygons.add(n); me.polygons.foreach_set("loop_start", np.arange(0, n * 4, 4, dtype=np.int32)); me.polygons.foreach_set("loop_total", np.full(n, 4, np.int32))
        uv = me.uv_layers.new(name="uv"); uv.data.foreach_set("uv", v[:, :, 3:5].reshape(-1).copy()); c = me.attributes.new("col", "FLOAT_COLOR", "FACE"); c.data.foreach_set("color", (np.c_[np.clip(d[:, 21:24], 0, 1) ** 2.2, np.ones(n)]).astype(np.float32).reshape(-1))
        for a, k in (("lay", 20), ("kind", 24)): q = me.attributes.new(a, "FLOAT", "FACE"); q.data.foreach_set("value", d[:, k].astype(np.float32).copy())
        me.update(); me.validate(); o = bpy.data.objects.new(name + "_" + part, me); me.materials.append(MAT[part]); sc.collection.objects.link(o)
        if tf is not None: o.matrix_world = tf
        out.append(o)
    return out


load = lambda n: np.fromfile(os.path.join(T3, n + ".bin"), "<f4").reshape(-1, 25)
CAM = floats(A.cam, [594, 95, 214]); LOOK = floats(A.look, [602, 101.5, 150]); cp, lk = B(*CAM), B(*LOOK)
W = load("world"); c4 = W[:, [0, 5, 10, 15]].mean(1), W[:, [1, 6, 11, 16]].mean(1), W[:, [2, 7, 12, 17]].mean(1); f = (lk - cp).normalized(); dx, dz = c4[0] - CAM[0], c4[2] - CAM[2]; fx, fz = LOOK[0] - CAM[0], LOOK[2] - CAM[2]; L = math.hypot(fx, fz); dep = (dx * fx + dz * fz) / L; side = abs(dx * fz - dz * fx) / L; keep = (dep > -30) & (side < 40 + np.maximum(dep, 0) * 1.15); 
v0 = np.array(CAM)[None] ; dd = np.sqrt((c4[0] - CAM[0]) ** 2 + (c4[1] - CAM[1]) ** 2 + (c4[2] - CAM[2]) ** 2); tree_ = np.isin(W[:, 20], [LAY[k] for k in ("leaves", "blossom", "needles", "log", "log_top", "birch", "birch_top", "pine", "cherry", "cherry_top")]); inside = (np.abs(c4[0] - 622) < 15.6) & (np.abs(c4[2] - 152) < 21.6); up = c4[1] > 82
clear = (np.abs(c4[0] - 618) < 34) & (c4[2] > 150) & up & tree_ & ~inside; far = (W[:, 24] == 3) & (np.maximum(np.abs(c4[0] - 622), np.abs(c4[2] - 152)) < 178); ship = (np.abs(c4[0] - 606) < 17) & (np.abs(c4[1] - 111) < 14) & (np.abs(c4[2] - 60) < 15) & ~tree_; keep &= ~clear & (dd > 5) & ~far & ~ship; print("land", keep.sum())
land = mesh("land", W, keep)
# ---- far away: soft hills so the horizon is never empty

# ---- things in front of the camera: placed by screen position (0..1, 0..1 from the top left), distance, then turn / nose up / lean (degrees; turn 0 = looks at the camera, + = to the left of the picture)
VQ = (lk - cp).to_track_quat("-Z", "Y"); HW = math.tan(math.radians(A.fov) / 2); AR = 9 / 16 if not A.h else A.h / A.w


def spot(sx, sy, dist): return cp + VQ @ Vector(((sx - .5) * 2 * HW * dist, (.5 - sy) * 2 * HW * AR * dist, -dist))


def hero(name, pos, model=None):
    sx, sy, dist, turn, nose, lean, k = pos; tf = Matrix.Translation(spot(sx, sy, dist)) @ Matrix.Rotation(math.radians(180 - turn), 4, "Z") @ Matrix.Rotation(math.radians(nose), 4, "X") @ Matrix.Rotation(math.radians(lean), 4, "Y") @ Matrix.Scale(k, 4); return mesh(name, load(model or name), tf=tf)


DP = floats(A.dragon, [.655, .39, 23, 20, -9, -12, 1.0]); dragon = hero("dragon", DP) if A.dragon != "none" else []; robot = hero("robot", floats(A.robot, [.905, .685, 6.9, 24, 0, -4, 1.0])) if A.robot != "none" else []

# ---- crystal fire: glowing little blocks that fly out of the mouth
rng = np.random.default_rng(5); fire = []


def glow(name, col, power):
    m, t = tree(name); q = N(t); n = t.nodes.new("ShaderNodeEmission"); n.inputs[0].default_value = col; nz = q("ShaderNodeSeparateXYZ", q("ShaderNodeNewGeometry", out=1)); t.links.new(q("ShaderNodeMapRange", q.m("ADD", q.m("MULTIPLY", nz.node.outputs[2], .8), q.m("MULTIPLY", nz.node.outputs[0], -.5)), -1., 1., power * .45, power * 1.35), n.inputs[1]); o = t.nodes.new("ShaderNodeOutputMaterial"); t.links.new(n.outputs[0], o.inputs[0]); return m


if A.fire and dragon:
    HD = json.load(open(os.path.join(T3, "dragon.json"))); tf = dragon[0].matrix_world; h = np.array(HD["head"]); m0 = tf @ B(*(h + np.array(HD["f"]) / np.linalg.norm(HD["f"]) * 2.6 + np.array([0, -.75, 0]))); d0 = (tf.to_3x3() @ B(*HD["f"])).normalized(); d0 = (d0 + Vector((.02, 0, -.95))).normalized(); MF = [glow("f0", (.72, 1, 1, 1), 2.0), glow("f1", (.03, .62, 1, 1), 1.75), glow("f2", (0, .22, 1, 1), 1.7), glow("f3", (.03, .05, .9, 1), 1.6)]; cube = bpy.data.meshes.new("cube"); cube.from_pydata([(x, y, z) for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)], [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]); cs = []
    for m in MF: c = cube.copy(); c.materials.append(m); cs.append(c)
    side = d0.cross(Vector((0, 0, 1))).normalized(); upv = side.cross(d0)
    for i in range(520):
        u = rng.random() ** .8; r = (.06 + .98 * u ** 1.1) * math.sqrt(rng.random()); a = rng.random() * 6.283; p = m0 + d0 * (u * 5.0) + side * (math.cos(a) * r) + upv * (math.sin(a) * r + .35 * u * u); k = min(3, int(u * 2.5 + r * 1.1 + rng.random() * .6)); z = (.24 - .13 * u) * (.4 + 1.1 * rng.random()); o = bpy.data.objects.new("fire", cs[k]); sc.collection.objects.link(o); o.location = p; o.scale = (z, z, z); o.rotation_euler = tuple(rng.random(3) * 6.28); fire.append(o)
    pl = bpy.data.lights.new("mouth", "POINT"); pl.energy = 420; pl.color = (.3, .8, 1); pl.shadow_soft_size = .8; o = bpy.data.objects.new("mouth", pl); sc.collection.objects.link(o); o.location = m0 + d0 * 2

# ---- the rider gets pilot goggles and a long red scarf (boxes in the head's own pixels, like the models of the game)
if dragon:
    e = json.load(open(os.path.join(T3, "dragon.json")))["man"]; HM = dragon[0].matrix_world @ Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1))) @ Matrix([[e[c * 4 + r] for c in range(4)] for r in range(4)]); unit = bpy.data.meshes.new("unit"); unit.from_pydata([(x, y, z) for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)], [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])

    def plain(name, col, power=0., rough=.6): m, t = tree(name); q = N(t); bsdf(q, col, rough, .3, emit=col, power=power); return m

    def box(m, x, y, z, w_, h_, d_, turn=(0, 0, 0)): me = unit.copy(); me.materials.append(m); o = bpy.data.objects.new("extra", me); sc.collection.objects.link(o); o.matrix_world = HM @ Matrix.Translation(Vector((x + w_ / 2, y + h_ / 2, z + d_ / 2)) / 16) @ Euler([math.radians(v) for v in turn]).to_matrix().to_4x4() @ Matrix.Diagonal((w_ / 16, h_ / 16, d_ / 16, 1)); fire.append(o)
    dk, gd, ln, rd, rd2 = plain("strap", (.03, .02, .06, 1)), plain("rim", (1, .52, .04, 1), .15, .3), plain("lens", (.02, .75, 1, 1), 1.1, .1), plain("scarf", (.85, .02, .05, 1), .12), plain("scarf2", (.55, .01, .05, 1), .08)
    box(dk, -4.8, 5.5, -4.8, 9.6, 1.9, 9.6)
    for x in (-4.1, .5): box(gd, x, 4.9, -5.7, 3.6, 3.1, 1.2); box(ln, x + .6, 5.4, -6.0, 2.4, 2.1, .7)
    box(rd, -4.9, -1.3, -4.4, 9.8, 2.3, 8.8)
    for i in range(7): box((rd, rd2)[i % 2], -5.6 - i * 2.9, -1.4 + 1.5 * math.sin(i * .95) + i * .25, 2.4 + i * 1.0, 3.2, 2.7, 1.1, (0, -18, 12 * math.cos(i * .95)))

# ---- light: a low golden sun from the left, a violet sky
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; q = N(w.node_tree); nt = w.node_tree; bg = nt.nodes["Background"]; d = q("ShaderNodeSeparateXYZ", q("ShaderNodeTexCoord", out=0)); z = d.node.outputs[2]; ramp = nt.nodes.new("ShaderNodeValToRGB"); nt.links.new(q.m("ADD", q.m("MULTIPLY", z, .9), .08), ramp.inputs[0]); e = ramp.color_ramp; e.elements[0].position = 0; e.elements[0].color = (1.0, .42, .16, 1); e.elements[1].position = 1; e.elements[1].color = (.02, .025, .16, 1)
for pos, c in ((.10, (1.0, .36, .22, 1)), (.22, (.78, .20, .42, 1)), (.42, (.24, .10, .52, 1)), (.7, (.06, .05, .32, 1))): x = e.elements.new(pos); x.color = c
nt.links.new(ramp.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 1.0
sun = bpy.data.lights.new("sun", "SUN"); sun.energy = 2.7 if A.only == "dragon" else 6.0; sun.angle = .02; sun.color = (1, .72, .42); so = bpy.data.objects.new("sun", sun); sc.collection.objects.link(so); so.rotation_euler = (B(-.62, -.42, -.66) * -1).to_track_quat("Z", "Y").to_euler() if False else B(.62, -.46, -.64).to_track_quat("-Z", "Y").to_euler()

cam = bpy.data.cameras.new("c"); co = bpy.data.objects.new("c", cam); sc.collection.objects.link(co); sc.camera = co; co.location = cp; co.rotation_euler = (lk - cp).to_track_quat("-Z", "Y").to_euler(); cam.angle = math.radians(A.fov); cam.clip_end = 3000
r = sc.render; r.engine = "CYCLES"; sc.cycles.device = "CPU"; r.threads_mode = "FIXED"; r.threads = A.t; sc.cycles.samples = A.s; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = .02; sc.cycles.use_denoising = True; sc.cycles.denoiser = "OPENIMAGEDENOISE"; sc.cycles.max_bounces = 6; sc.cycles.transparent_max_bounces = 16; sc.cycles.sample_clamp_indirect = 6; r.resolution_x = A.w; r.resolution_y = A.h or round(A.w * 9 / 16); r.image_settings.file_format = "PNG"; sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Punchy"; sc.view_settings.exposure = .35
if A.only:
    r.film_transparent = True; r.image_settings.color_mode = "RGBA"
    if A.only == "mist":                                                       # how far away everything is: 0 near .. 1 far
        m, t = tree("mist"); q = N(t); v = q("ShaderNodeMapRange", q("ShaderNodeCameraData", out=1), 30., 170., 0., 1.); n = t.nodes.new("ShaderNodeEmission"); t.links.new(v, n.inputs[0]); o = t.nodes.new("ShaderNodeOutputMaterial"); t.links.new(n.outputs[0], o.inputs[0]); sc.view_layers[0].material_override = m; sc.cycles.samples = 8; sc.cycles.use_denoising = False; sc.view_settings.view_transform = "Raw"; sc.view_settings.look = "None"; sc.view_settings.exposure = 0
        for o in dragon + robot + fire: o.visible_camera = False
    else:                                                                      # heroes keep their own strong colours
        sc.view_settings.view_transform = "Standard"; sc.view_settings.look = "None"; sc.view_settings.exposure = A.exp
        for o in land + (robot if A.only == "dragon" else dragon + fire): o.visible_camera = False
else:
    for o in dragon + robot + fire: o.visible_camera = False
# ---- extra light on the heroes: a big soft lamp from the front left, a violet one from behind
for sx, sy, dist, e, size, col in ((.25, -.35, 12, 6200, 10, (1, .93, .84)), (1.1, -.2, 30, 5200, 9, (.85, .55, 1))): l = bpy.data.lights.new("key", "AREA"); l.energy = e; l.size = size; l.color = col; o = bpy.data.objects.new("key", l); sc.collection.objects.link(o); o.location = spot(sx, sy, dist); o.rotation_euler = (spot(.55, .45, 20) - o.location).to_track_quat("-Z", "Y").to_euler()
r.filepath = os.path.abspath(A.out); print("built", round(time.time() - t0, 1)); t0 = time.time(); bpy.ops.render.render(write_still=True); print("rendered", round(time.time() - t0, 1))
