"""Thumbnail scene: the three cars of the video (really built from the code of the three rounds) in one night stadium.
   python scene.py <out.png> [width] [samples]"""
import bpy, math, os, random, sys
from mathutils import Matrix, Vector
OUTF = os.path.abspath(sys.argv[1]); WW = int(sys.argv[2]) if len(sys.argv) > 2 else 480; SM = int(sys.argv[3]) if len(sys.argv) > 3 else 24; ARGS = sys.argv[4:]
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "rounds"); pi = math.pi; sys.argv = ["x", "none", os.path.join(ROOT, "r60", "final")]
A = {"__name__": "r60"}; exec(compile(open(os.path.join(ROOT, "r60", "final", "models.py")).read(), "r60", "exec"), A)
B = {"__name__": "r30"}; exec(compile(open(os.path.join(ROOT, "r30", "final", "models.py")).read().replace("bpy.ops.wm.read_factory_settings(use_empty=True); ", ""), "r30", "exec"), B)
sc = bpy.context.scene; sc.unit_settings.system = "NONE"; mat, mesh, orb, lathe, MT, rgb = (A[k] for k in ("mat", "mesh", "orb", "lathe", "MT", "rgb")); MINT, PINK, YEL = 0x1cf2c0, 0xff2e63, 0xffc21c; R = random.Random(5)
for o in list(bpy.data.objects): bpy.data.objects.remove(o)


def neon(c, e=5): return MT.get("tn%x%s" % (c, e)) or mat("tn%x%s" % (c, e), c, .4, 0, e)
def frame(at, rz, rx=0, ry=0, k=1.0): return Matrix.Translation(at) @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Rotation(rx, 4, "X") @ Matrix.Rotation(ry, 4, "Y") @ Matrix.Scale(k, 4)
def coat(m): b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Coat Weight"].default_value = 1; b.inputs["Coat Roughness"].default_value = .04; return m


def paint(o, c, team):
    for i, m in enumerate(o.data.materials):
        if m.name.split(".")[0] == "paint": k = "tp%x" % c; o.data.materials[i] = MT.get(k) or coat(mat(k, c, .22, .25))
        if m.name.split(".")[0] == "neon": o.data.materials[i] = neon(team, 6)


def car60(fn, c, M, hats=(), team=MINT, steer=.3):
    q = [(A[fn](), Matrix())]
    for x in (-1, 1):
        for y in (-1.28, 1.28): q.append((A["wheel"](False), Matrix.Translation((x * .96, y, .57)) @ Matrix.Rotation((0 if x > 0 else pi) + (steer if y > 0 else 0), 4, "Z") @ Matrix.Scale(.94, 4)))
    for h, z, y, k in hats: q.append((A[h](), Matrix.Translation((0, y, z)) @ Matrix.Scale(k, 4)))
    for o, m in q: o.matrix_world = M @ m; paint(o, c, team)


def car30(c, M, steer=.3):
    q = [(B["car"](), Matrix())]
    for x in (-1, 1):
        for y in (-1.25, 1.28): q.append((B["wheel"](), Matrix.Translation((x * .93, y, .54)) @ Matrix.Rotation((0 if x > 0 else pi) + (steer if y > 0 else 0), 4, "Z")))
    q.append((B["duck"](), Matrix.Translation((0, -.35, 1.70)) @ Matrix.Scale(1.25, 4)))
    for o, m in q: o.matrix_world = M @ m; paint(o, c, MINT)


def cube(c, s, at, m, M):                                 # the ten minute car is made of plain boxes, exactly like in the game
    o = mesh("cb", [(x * s[0] / 2, y * s[1] / 2, z * s[2] / 2) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], m, False); o.matrix_world = M @ Matrix.Translation(at); return o


def car10(M):
    p, g, d, w, y, og, k = (mat(n, c, r) for n, c, r in (("b1", 0xff4896, .55), ("b2", 0x223044, .3), ("b3", 0x333333, .7), ("b4", 0xdddddd, .5), ("b5", 0xffd21f, .55), ("b6", 0xff8a1f, .55), ("b7", 0x111111, .5))); lamp = neon(0xfff2c0, 5)
    # three.js (x, y up, z back) -> Blender (x, -z, y)
    for s, at, m in (((2, 3.6, .7), (0, 0, .75), p), ((1.5, 1.7, .6), (0, -.25, 1.35), g), ((1.6, 1.5, .12), (0, -.3, 1.7), p), ((2.2, .5, .12), (0, -1.7, 1.6), p)): cube(0, s, at, m, M)
    for x in (-.8, .8): cube(0, (.12, .3, .5), (x, -1.7, 1.3), d, M); cube(0, (.4, .1, .25), (x * .8, 1.82, .8), lamp, M)
    for x in (-1.05, 1.05):
        for z in (-1.15, 1.15): o = lathe([(.001, -.225), (.5, -.225), (.5, .225), (.001, .225)], mat("b8", 0x1c1c22, .8), 14, "X", (0, 0, 0), False); o.matrix_world = M @ Matrix.Translation((x, z, .5)) @ Matrix.Rotation(.3 if z > 0 else 0, 4, "Z"); cube(0, (.5, .18, .18), (x, z, .5), w, M)
    h = lambda s, at, m: cube(0, s, (at[0], at[1] - .35, at[2] + 1.76), m, M); h((.8, 1, .5), (0, 0, .25), y); h((.55, .55, .5), (0, .3, .72), y); h((.36, .3, .12), (0, .68, .66), og); h((.4, .25, .22), (0, -.55, .5), y)
    for x in (-.28, .28): h((.04, .12, .12), (x, .38, .82), k)


def flame(M, at, n=1.0, cols=((0xff4a10, .34, 3.4, 5), (0xffa020, .22, 2.6, 14), (0xfff0c0, .12, 1.6, 34))):
    for i, (c, r, l, e) in enumerate(cols): o = lathe([(r * .6, 0), (r, l * .14), (r * .72, l * .45), (.001, l * n)], mat("tf%x" % c, c, .5, 0, e), 18); o.matrix_world = M @ Matrix.Translation(at) @ Matrix.Rotation(pi / 2, 4, "X") @ Matrix.Translation((0, 0, -.05 * i))


def light(at, to, c, e, s):
    l = bpy.data.lights.new("a", "AREA"); l.energy, l.color, l.size = e, c, s; o = bpy.data.objects.new("a", l); o.location = at; o.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(o)


# ---------------------------------------------------------------- world: the painted neon city of the one hour game
w = bpy.data.worlds.new("p"); sc.world = w; w.use_nodes = True; nt = w.node_tree; N, K = nt.nodes.new, nt.links.new; tc, mp, en, gm = N("ShaderNodeTexCoord"), N("ShaderNodeMapping"), N("ShaderNodeTexEnvironment"), N("ShaderNodeGamma"); mp.inputs["Rotation"].default_value = (0, 0, 5.42); en.image = bpy.data.images.load(os.path.join(ROOT, "r60", "final", "sky.jpg")); gm.inputs[1].default_value = 1.2
K(tc.outputs["Generated"], mp.inputs[0]); K(mp.outputs[0], en.inputs[0]); K(en.outputs[0], gm.inputs[0]); K(gm.outputs[0], nt.nodes["Background"].inputs[0]); nt.nodes["Background"].inputs[1].default_value = 1.5
f = mesh("floor", [(-90, -40, 0), (90, -40, 0), (90, 140, 0), (-90, 140, 0)], [(0, 1, 2, 3)], mat("wet", 0x1c1f42, .12)); nt = f.data.materials[0].node_tree; no = nt.nodes.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = .55; no.inputs["Detail"].default_value = 6; ge = nt.nodes.new("ShaderNodeNewGeometry"); cr = nt.nodes.new("ShaderNodeValToRGB"); e = cr.color_ramp.elements; e[0].position, e[1].position = .42, .62; e[0].color, e[1].color = (.03,) * 3 + (1,), (.30,) * 3 + (1,)
nt.links.new(ge.outputs["Position"], no.inputs["Vector"]); nt.links.new(no.outputs[0], cr.inputs[0]); nt.links.new(cr.outputs[0], nt.nodes["Principled BSDF"].inputs["Roughness"])

# ---------------------------------------------------------------- the three cars
GROUP = {}
def group(n, fn):                                         # remember which objects belong to which thing, for the masks
    a = set(bpy.data.objects); fn(); GROUP[n] = [o for o in bpy.data.objects if o not in a]


group("ten", lambda: car10(frame((-3.95, -3.5, 0), pi + .78, k=1.0)))
group("thirty", lambda: car30(0x8a3cff, frame((-1.35, -1.6, .0), pi + .55, k=1.12)))
MM = frame((1.72, -4.2, 1.98), pi - .98, .20, -.36, 1.10)
group("hero", lambda: car60("volt", 0x10d8a8, MM, (("duck", 1.56, -.22, 1.12), ("shades", 1.56, -.22, 1.12))))
group("fire", lambda: None and [flame(MM, (x, -2.15, .62), 1.7, ((0xff3a10, .46, 3.4, 5), (0xffa020, .32, 2.7, 14), (0xfff0c0, .18, 1.7, 34))) for x in (-.45, .45)])
b = A["soccer"](); GROUP["ball"] = [b]; BP = Vector((-1.32, -3.4, 4.12)); b.matrix_world = Matrix.Translation(BP) @ Matrix.Rotation(.7, 4, "X") @ Matrix.Rotation(.3, 4, "Z") @ Matrix.Scale(.64, 4); b.data.materials[0] = mat("ballp", 0x14172c, .2, .5)
g = A["goal"](); g.matrix_world = Matrix.Translation((.5, 21, 0)) @ Matrix.Scale(1.15, 4); g.data.materials[0] = neon(PINK, 7)
for i in range(150):
    a = R.uniform(0, 2 * pi); d = R.uniform(.9, 1) ** 1 * R.uniform(1.8, 7.5); p = BP + Vector((math.cos(a) * d, R.uniform(-1.5, 2.5), math.sin(a) * d * .62))
    if p.z > .1: o = orb((0, 0, 0), (.018, .018, R.uniform(.08, .30)), neon(R.choice((MINT, PINK, YEL, 0xffffff)), 16), 5); o.matrix_world = Matrix.Translation(p) @ (p - BP).to_track_quat("Z", "Y").to_matrix().to_4x4()
light((-11, -9, 6), (-3, -3, 1), (.55, .9, 1), 1500, 5); light((12, -9, 5), (3, -4, 2), (1, .25, .5), 1900, 5); light((1, -15, 9), (0, -4, 1), (1, .96, .9), 1500, 7); light((0, 13, 12), (0, 0, 1), (.7, .5, 1), 3200, 9); light(tuple(BP + Vector((0, -.2, -2.2))), tuple(BP + Vector((0, 0, -9))), (.2, 1, .8), 160, 2)
# ---------------------------------------------------------------- the times, as real letters standing on the wet floor
FT = bpy.data.fonts.load(os.path.join(ROOT, "..", "fonts", "KanitBlackItalic.ttf"))


def grad(n, lo, hi, h, e=1.15):
    m = bpy.data.materials.new(n); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; tc = nt.nodes.new("ShaderNodeTexCoord"); sp = nt.nodes.new("ShaderNodeSeparateXYZ"); mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs[1].default_value, mr.inputs[2].default_value = 0, h; cr = nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color, cr.color_ramp.elements[1].color = (*rgb(lo), 1), (*rgb(hi), 1); cr.color_ramp.elements[0].position, cr.color_ramp.elements[1].position = .15, .8
    L = nt.links.new; L(tc.outputs["Object"], sp.inputs[0]); L(sp.outputs[1], mr.inputs[0]); L(mr.outputs[0], cr.inputs[0]); L(cr.outputs[0], b.inputs["Base Color"]); L(cr.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = e; b.inputs["Roughness"].default_value = .5; b.inputs["Specular IOR Level"].default_value = .25; return m


def word(txt, size, at, rz, lo, hi, lean=.12, roll=0):
    M = Matrix.Translation(at) @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Rotation(roll, 4, "Y") @ Matrix.Rotation(pi / 2 - lean, 4, "X")
    for off, ext, z, m in ((.070 * size, .16 * size, -.14 * size, mat("tw%s" % txt, 0x0a0820, .3)), (.0, .10 * size, .10 * size, grad("tg" + txt, lo, hi, size * .66))):
        cu = bpy.data.curves.new("t", "FONT"); cu.body, cu.font, cu.size, cu.extrude, cu.bevel_depth, cu.bevel_resolution, cu.offset, cu.align_x, cu.space_character = txt, FT, size, ext, .018 * size, 3, off, "CENTER", 1.03; cu.materials.append(m); o = bpy.data.objects.new("t", cu); sc.collection.objects.link(o); o.matrix_world = M @ Matrix.Translation((0, 0, z))


group("text", lambda: (word("10 MIN", .80, (-2.52, -7.0, .10), .08, 0xff1470, 0xff8cc4), word("30 MIN", .88, (-.66, -6.9, .13), .03, 0x6a18ff, 0xb98cff), word("1 HOUR", 1.36, (1.92, -7.0, .10), -.06, 0xff8a00, 0xffe640)))
c = bpy.data.cameras.new("c"); c.lens = 25; c.dof.use_dof = True; c.dof.focus_distance = 7.3; c.dof.aperture_fstop = 2.2; o = bpy.data.objects.new("c", c); o.location = (.1, -12.0, 1.75); o.rotation_euler = (Vector((.1, 2, 2.2)) - Vector(o.location)).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(o); sc.camera = o
A["cycles"](SM, WW, WW * 9 // 16, 6); sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"; sc.render.film_transparent = "city" not in ARGS
if "city" in ARGS: [setattr(o, "hide_render", True) for o in bpy.data.objects if o.type in ("MESH", "FONT")]; sc.cycles.samples = 8; OUTF = OUTF.replace(".png", "_city.png")
if "masks" in ARGS:                                  # flat colours: red = hero, green = ball, blue = the two small cars; yellow = text
    flat = lambda n, c: (lambda m: (m.node_tree.nodes.clear(), (lambda e, o: (setattr(e.inputs[0], "default_value", (*c, 1)), m.node_tree.links.new(e.outputs[0], o.inputs[0])))(m.node_tree.nodes.new("ShaderNodeEmission"), m.node_tree.nodes.new("ShaderNodeOutputMaterial")), m)[2])((lambda m: (setattr(m, "use_nodes", True), m)[1])(bpy.data.materials.new(n)))
    col = {"hero": (1, 0, 0), "fire": (0, 0, 0), "ball": (0, 1, 0), "ten": (0, 0, 1), "thirty": (0, 0, 1), "text": (1, 1, 0)}; of = {o: flat("m" + g, c) for g, c in col.items() for o in [None]}; mm = {g: flat("m_" + g, c) for g, c in col.items()}; blk = flat("m_black", (0, 0, 0)); own = {o.name: g for g, l in GROUP.items() for o in l}
    for o in bpy.data.objects:
        if o.type in ("MESH", "FONT"):
            for i in range(len(o.data.materials)): o.data.materials[i] = mm.get(own.get(o.name), blk)
    sc.cycles.samples = 12; sc.cycles.use_denoising = False; sc.view_settings.view_transform = "Raw"; sc.cycles.max_bounces = 0; OUTF = OUTF.replace(".png", "_mask.png")
sc.render.filepath = OUTF; bpy.ops.render.render(write_still=True); print("rendered", OUTF)
