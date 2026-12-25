#!/usr/bin/env python3
"""The thumbnail scene (Blender Cycles): a giant phone, the two players bursting out of it, the ball, the 3D title.
scene.py <out.png> [--w 1920] [--s 256] [--hair 1] [--t 4] [--no title,people,shards] [--crop x0,x1,y0,y1]"""
import argparse, sys, time
from people import *
A = argparse.ArgumentParser(); A.add_argument("out"); A.add_argument("--w", type=int, default=640); A.add_argument("--s", type=int, default=16); A.add_argument("--hair", type=float, default=.15); A.add_argument("--t", type=int, default=4); A.add_argument("--no", default=""); A.add_argument("--crop", default=""); A.add_argument("--sub", type=int, default=1); A = A.parse_args(); NO = A.no.split(",")
clear(); rng = np.random.default_rng(12); t0 = time.time(); D = math.pi / 180

# ---- phone ----
PW, PH, PT, TILT = 2.10, .955, .085, 28 * D; ROOT = Matrix.Translation((0, 0, 0)) @ Matrix.Rotation(TILT, 4, "X"); SX, SY = PW - .085, PH - .085


def rring(w, h, r, n=14):
    p = []
    for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)): p += [(sx * (w / 2 - r) + r * math.cos((a0 + 90 * j / n) * D), sy * (h / 2 - r) + r * math.sin((a0 + 90 * j / n) * D)) for j in range(n + 1)]
    return np.array(p)


def slab(name, w, h, r, z0, z1, er, m, steps=6):
    """Rounded plate with rounded edges."""
    L = [(er * (1 - math.sin(a)), z0 + er * (1 - math.cos(a))) for a in np.linspace(0, math.pi / 2, steps)] + [(er * (1 - math.cos(a)), z1 - er * (1 - math.sin(a))) for a in np.linspace(0, math.pi / 2, steps)]; V, F = [], []
    for i, z in L: q = rring(w - 2 * i, h - 2 * i, max(r - i, .001)); V.append(np.c_[q, np.full(len(q), z)])
    n = len(V[0]); k = len(L); V = np.vstack(V)
    for a in range(k - 1): F += [(a * n + i, a * n + (i + 1) % n, (a + 1) * n + (i + 1) % n) for i in range(n)] + [(a * n + i, (a + 1) * n + (i + 1) % n, (a + 1) * n + i) for i in range(n)]
    c0, c1 = len(V), len(V) + 1; V = np.vstack([V, [[0, 0, z0], [0, 0, z1]]]); F += [(c0, (i + 1) % n, i) for i in range(n)] + [(c1, (k - 1) * n + i, (k - 1) * n + (i + 1) % n) for i in range(n)]
    o = mesh(name, V, np.array(F), None, m); o.data.set_sharp_from_angle(angle=50 * D); return o


frame = mat("frame", Base_Color=(.72, .78, .92, 1), Metallic=1., Roughness=.24)[0]; glass = mat("glass", Base_Color=(.004, .005, .010, 1), Roughness=.06, Coat_Weight=1.)[0]
ph = [slab("phone", PW, PH, .150, -PT, 0, .026, frame), slab("bezel", PW - .034, PH - .034, .134, -.02, .004, .004, glass)]
for x, w in ((-.42, .20), (-.15, .10), (.05, .10)): b = slab("btn", w, .026, .0125, -.008, .008, .006, frame); b.matrix_world = Matrix.Translation((x, -PH / 2 - .001, -PT / 2)) @ Matrix.Rotation(90 * D, 4, "X"); ph.append(b)
q = rring(SX, SY, .112, 20); V = np.vstack([np.c_[q, np.full(len(q), .0055)], [[0, 0, .0055]]]); n = len(q); F = np.array([(n, i, (i + 1) % n) for i in range(n)]); m, t, b = mat("screen", Base_Color=(0, 0, 0, 1), Roughness=.07, Coat_Weight=.5, Coat_Roughness=.02); i = img(t, os.path.join(T3, "screen.png"), ext="EXTEND"); t.links.new(i.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 1.05
UV = np.c_[V[F].reshape(-1, 3)[:, 0] / SX + .5, V[F].reshape(-1, 3)[:, 1] / SY + .5]; ph.append(mesh("screen", V, F, UV, m)); cam_hole = slab("pill", .030, .085, .0149, .005, .0065, .0005, glass); cam_hole.location = (-SX / 2 + .045, 0, 0); ph.append(cam_hole)
for o in ph: o.matrix_world = ROOT @ o.matrix_world
on = lambda x, y, z=0: ROOT @ Vector((x, y, z))

# ---- players ----
WAIST = np.array([0, 0, .93]); PL = {}
SET = {0: dict(x=-.43, y=.03, yaw=4, pitch=2, roll=-6), 1: dict(x=.43, y=.03, yaw=-4, pitch=2, roll=6)}; ZOOM = 1.08
if "people" not in NO:
    for w, c in SET.items():
        R, O = person(w, sub=A.sub, hair=A.hair); R.matrix_world = Matrix.Translation(on(c["x"], c["y"])) @ Matrix.Rotation(c["yaw"] * D, 4, "Z") @ Matrix.Rotation(c["pitch"] * D, 4, "X") @ Matrix.Rotation(c["roll"] * D, 4, "Y") @ Matrix.Scale(ZOOM, 4) @ Matrix.Translation(-Vector(WAIST)); bpy.context.view_layer.update(); PL[w] = (R, O, R.matrix_world @ Vector(R["head"])); nrm = ROOT.to_3x3() @ Vector((0, 0, 1))
        for k in ("body", "shirt", "shorts", "socks", "boots"):                        # what is still inside the phone is not needed
            o = O[k]; me = o.data; n = len(me.vertices); v = np.empty(n * 3); me.vertices.foreach_get("co", v); W_ = np.array(R.matrix_world); v = v.reshape(-1, 3) @ W_[:3, :3].T + W_[:3, 3]; low = v @ np.array(nrm) < -.02
            if low.all(): bpy.data.objects.remove(o, do_unlink=True)
            elif low.any():
                import bmesh; bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.where(low)[0]], context="VERTS"); bm.to_mesh(me); bm.free()
        print("head", w, [round(x, 3) for x in PL[w][2]])

# ---- broken glass: the pieces of the screen fly out of the two holes ----
if "shards" not in NO:
    C = np.load(os.path.join(T3, "cracks.npz")); sm, t, b = mat("shard", Base_Color=(.01, .02, .03, 1), Roughness=.04, Coat_Weight=1.); i = img(t, os.path.join(T3, "screen_clean.png"), ext="EXTEND"); t.links.new(i.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = .85; gm, t, b = mat("glass piece", Base_Color=(.55, .85, 1, 1), Roughness=.03, Metallic=.35, Coat_Weight=1., Emission_Color=(.25, .65, 1, 1), Emission_Strength=.12, Alpha=.42); em = mat("shard edge", Base_Color=(.5, .9, 1, 1), Roughness=.1, Emission_Color=(.55, .92, 1, 1), Emission_Strength=1.7)[0]
    for k in C.files:
        c = C[k]; cx = c.mean(0); s = 0 if cx[0] < .5 else 1; hole = np.array([(.285, .715)[s], .5]); P = np.c_[(c[:, 0] - .5) * SX, (.5 - c[:, 1]) * SY]; ce = P.mean(0); dr = ce - np.array([(hole[0] - .5) * SX, 0]); dist = np.linalg.norm(dr); dr /= max(dist, 1e-6)
        for h in range(1 if len(c) == 4 else 3):
            if rng.random() < (.22 if len(c) == 4 else .0) or (len(c) == 4 and abs(ce[0]) > (.56 if s else .60)): continue
            sc = rng.uniform(.62, 1.05) if len(c) == 4 else rng.uniform(.7, 1.25); Q = (P - ce) * sc; n = len(Q); th = .008; V = np.vstack([np.c_[Q, np.full(n, th / 2)], np.c_[Q, np.full(n, -th / 2)]]); F, U = [], []
            uv = lambda i: (P[i % n][0] / SX + .5, P[i % n][1] / SY + .5)
            ar = (Q[1][0] - Q[0][0]) * (Q[2][1] - Q[0][1]) - (Q[1][1] - Q[0][1]) * (Q[2][0] - Q[0][0]); od = list(range(n)) if ar > 0 else list(range(n))[::-1]
            F = [(od[0], od[a], od[a + 1]) for a in range(1, n - 1)] + [(od[0] + n, od[a + 1] + n, od[a] + n) for a in range(1, n - 1)]; nt = len(F)
            for a in range(n): p_, q_ = od[a], od[(a + 1) % n]; F += [(p_ + n, q_ + n, q_), (p_ + n, q_, p_)]
            U = np.array([uv(i) for f in F for i in f]); o = mesh("shard", V, np.array(F), U, gm if rng.random() < .55 else sm, smooth=False); o.data.materials.append(em); o.data.polygons.foreach_set("material_index", np.r_[np.zeros(nt, int), np.ones(len(F) - nt, int)].astype(np.int32))
            up = rng.uniform(.02, .16) if len(c) == 4 else rng.uniform(.10, .60); out = rng.uniform(.0, .05) if len(c) == 4 else rng.uniform(.10, .34); tilt = rng.uniform(34, 72) if len(c) == 4 else rng.uniform(20, 160); ax = Vector((-dr[1], dr[0], 0)) if len(c) == 4 else Vector(rng.normal(0, 1, 3)).normalized()
            o.matrix_world = Matrix.Translation(on(ce[0] + dr[0] * out, ce[1] + dr[1] * out, up)) @ ROOT.to_3x3().to_4x4() @ Matrix.Rotation(-tilt * D, 4, ax)

# ---- ball: a classic one, white hexagons + dark pentagons with sewn edges ----
def ball(loc, R, rot, m):
    g = (1 + 5 ** .5) / 2; P5 = np.array([(0, a, b * g) for a in (1, -1) for b in (1, -1)]); P5 = np.vstack([P5, P5[:, [2, 0, 1]], P5[:, [1, 2, 0]]]) / math.hypot(1, g); T = [(a, b, c) for a in range(12) for b in range(a) for c in range(b) if P5[a] @ P5[b] > .4 and P5[b] @ P5[c] > .4 and P5[a] @ P5[c] > .4]; P6 = np.array([P5[list(t)].sum(0) for t in T]); P6 /= np.linalg.norm(P6[0]); h5, h6 = .93923, .91496                    # distance of the pentagons / hexagons of a truncated icosahedron
    import bmesh; bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=7, radius=1); me = bpy.data.meshes.new("ball"); bm.to_mesh(me); bm.free(); n = len(me.vertices); v = np.empty(n * 3); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3); a = np.c_[v @ P5.T / h5, v @ P6.T / h6]; b = np.sort(a, 1); e = b[:, -1] - b[:, -2]; top = a.argmax(1)
    s = np.clip(e / .035, 0, 1); s = s * s * (3 - 2 * s); me.vertices.foreach_set("co", (v * (1 - .028 * (1 - s) ** 2)[:, None] * R).ravel()); me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool)); c = me.attributes.new("pent", "FLOAT", "POINT"); c.data.foreach_set("value", ((top < 12) * 1.0).astype(np.float32)); c = me.attributes.new("seam", "FLOAT", "POINT"); c.data.foreach_set("value", (1 - np.clip(e / .010, 0, 1)).astype(np.float32)); me.materials.append(m); me.update()
    o = bpy.data.objects.new("ball", me); bpy.context.collection.objects.link(o); o.location = loc; o.rotation_euler = rot; return o


if "ball" not in NO:
    m, t, b = mat("ball", Roughness=.26, Coat_Weight=.5, Coat_Roughness=.08); x = node(t, "ShaderNodeMix", data_type="RGBA"); x.inputs[6].default_value = (.90, .91, .94, 1); x.inputs[7].default_value = (.008, .011, .030, 1); y = node(t, "ShaderNodeMix", data_type="RGBA"); y.inputs[7].default_value = (.05, .06, .10, 1); p5, se = node(t, "ShaderNodeAttribute", attribute_name="pent"), node(t, "ShaderNodeAttribute", attribute_name="seam")
    t.links.new(p5.outputs["Fac"], x.inputs["Factor"]); t.links.new(x.outputs[2], y.inputs[6]); t.links.new(se.outputs["Fac"], y.inputs["Factor"]); t.links.new(y.outputs[2], b.inputs["Base Color"]); BALL = ball((0, -.62, .655), .158, (.35, .25, .2), m)
    for x, c, e in ((-.20, (.20, .55, 1), 2.2), (.20, (1, .35, .07), 2.6)): l = bpy.data.lights.new("bl", "POINT"); l.energy = e; l.color = c; l.shadow_soft_size = .1; o = bpy.data.objects.new("bl", l); bpy.context.collection.objects.link(o); o.location = (x, -.36, .74)

# ---- title ---- (letter polygons from title.py)
import json
TJ = json.load(open(os.path.join(HERE, "title.json")))


def shape(name, rings, size, extrude, bevel, m, M):
    """Polygons (with holes) -> bevelled solid; its front face lies at z = extrude + bevel."""
    c = bpy.data.curves.new(name, "CURVE"); c.dimensions = "2D"; c.fill_mode = "BOTH"; c.extrude = extrude; c.bevel_depth = bevel; c.bevel_resolution = 4
    for r in rings: p = c.splines.new("POLY"); p.points.add(len(r) - 1); p.points.foreach_set("co", [v for x, y in r for v in (x * size, y * size, 0, 1)]); p.use_cyclic_u = True
    c.materials.append(m); o = bpy.data.objects.new(name, c); bpy.context.collection.objects.link(o); o.matrix_world = M; return o


def face_mat(name, stops, lo, hi, e=.12):
    m, t, b = mat(name, Roughness=.38, Specular_IOR_Level=.35, Coat_Weight=.25, Coat_Roughness=.12); g = node(t, "ShaderNodeTexCoord"); s = node(t, "ShaderNodeSeparateXYZ"); r = node(t, "ShaderNodeMapRange"); r.inputs["From Min"].default_value = lo; r.inputs["From Max"].default_value = hi; x = node(t, "ShaderNodeValToRGB"); x.color_ramp.elements[0].color = stops[0][1]; x.color_ramp.elements[1].color = stops[-1][1]
    for p, c in stops[1:-1]: x.color_ramp.elements.new(p).color = c
    t.links.new(g.outputs["Object"], s.inputs[0]); t.links.new(s.outputs["Y"], r.inputs[0]); t.links.new(r.outputs[0], x.inputs[0]); t.links.new(x.outputs[0], b.inputs["Base Color"]); t.links.new(x.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = e; return m


def title(key, size, M, stops, d=.030, front=.012, e=.12, line=True):
    T = TJ[key]; h = T["size"][1] * size / 2; fm = face_mat("face " + key, stops, -h, h, e)
    for k, l in enumerate(T["letters"]): shape("letter", l, size, d, .0055, fm, M @ Matrix.Translation((0, 0, front)))
    if line: shape("line", T["line"], size, d + .004, .007, NAVY, M @ Matrix.Translation((0, 0, -d - .012)))


NAVY = mat("navy", Base_Color=hx(0x070d2c), Roughness=.42, Specular_IOR_Level=.3, Coat_Weight=.2, Coat_Roughness=.2)[0]; FACE = lambda x, y, z, rx=90, rz=0: Matrix.Translation((x, y, z)) @ Matrix.Rotation(rx * D, 4, "X") @ Matrix.Rotation(rz * D, 4, "Z")
if "title" not in NO:
    title("fc27", .282, FACE(0, -.60, .236, 90, 2), [(0, hx(0xff6a00)), (.45, hx(0xffb000)), (1, hx(0xfff02a))]); title("mobile", .203, FACE(.004, -.63, .026, 90, 2), [(0, hx(0x1e8cff)), (.42, hx(0xb4deff)), (1, hx(0xf2f8ff))], e=.05)

# ---- PART 3 badge ----
if "badge" not in NO:
    B = FACE(0, -.42, .984, 95, -3) @ Matrix.Scale(.82, 4); red = mat("red", Base_Color=hx(0xe3061a), Roughness=.35, Coat_Weight=.4, Emission_Color=hx(0xe3061a), Emission_Strength=.22)[0]; wh = mat("white", Base_Color=(.86, .88, .93, 1), Roughness=.35, Emission_Color=(1, 1, 1, 1), Emission_Strength=.22)[0]
    for o in (slab("b0", .555, .178, .054, -.03, 0, .010, wh), slab("b1", .525, .148, .042, -.01, .014, .008, red)): bpy.context.view_layer.update(); o.matrix_world = B @ o.matrix_world
    for l in TJ["part3"]["letters"]: shape("letter", l, .118, .006, .003, wh, B @ Matrix.Translation((0, 0, .020)))

FIST = [PL[k][0].matrix_world @ Vector(PL[k][0]["fist" + "RL"[k]]) for k in PL]
for f, c in zip(FIST, ((.10, .42, 1), (1, .28, .05))):                                     # burning fists
    for dy, e in ((-.13, .9 if c[0] < .5 else .35), (.12, 3.0 if c[0] < .5 else 1.8)): l = bpy.data.lights.new("fl", "POINT"); l.energy = e; l.color = c; l.shadow_soft_size = .06; o = bpy.data.objects.new("fl", l); bpy.context.collection.objects.link(o); o.location = f + Vector((0, dy, .10))
# ---- light + camera ----
world((.05, .07, .14), .6); h = Vector((0, -.35, .68))
area((-.2, -2.6, 2.0), h, 1.4, 52, (1, .95, .89)); area((-1.7, .75, 1.25), (-.45, -.25, .72), .6, 210, (.12, .42, 1)); area((1.7, .75, 1.25), (.45, -.25, .72), .6, 200, (1, .24, .06)); area((-2.0, -1.0, .75), (-.45, -.3, .65), .8, 20, (.30, .60, 1)); area((2.0, -1.0, .75), (.45, -.3, .65), .8, 20, (1, .45, .25)); area((0, 1.1, 1.9), (0, -.2, .7), 1.2, 22, (1, 1, 1))
area((0, -2.2, -.35), (0, -.4, -.2), 1.8, 14, (.75, .88, 1), sy=.3)
cam = camera((0, -2.50, .93), (0, 0, .365), 34); s = setup(A.w, round(A.w * 9 / 16), A.s, A.t); s.render.film_transparent = True; s.render.image_settings.color_mode = "RGBA"
if A.crop: x0, x1, y0, y1 = map(float, A.crop.split(",")); s.render.use_border = True; s.render.use_crop_to_border = True; s.render.border_min_x, s.render.border_max_x, s.render.border_min_y, s.render.border_max_y = x0, x1, y0, y1
from bpy_extras.object_utils import world_to_camera_view as w2c
import json
def px(p): q = w2c(bpy.context.scene, cam, Vector(p)); return [round(q.x, 5), round(1 - q.y, 5)]
bpy.context.view_layer.update(); J = dict(phone=[px(on(sx * PW / 2, sy * PH / 2)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))], heads=[px(PL[k][2]) for k in PL], holes=[px(on(SET[k]["x"], SET[k]["y"])) for k in SET])
if "ball" not in NO: J["ball"] = px(BALL.location); J["ball_r"] = px(BALL.location + Vector((.158, 0, 0)))[0] - J["ball"][0]
if PL: J["fists"] = [px(FIST[0]), px(FIST[1])]
clear_ = [(h_, .092) for h_ in J["heads"]] + ([(J["ball"], J["ball_r"] * 1.3)] if "ball" in J else []) + [(px(on((u / 2048 - .5) * SX, (.5 - v_ / 946) * SY)), r_) for u, v_, r_ in ((292, 648, .078), (1760, 660, .078), (1860, 330, .045))] + [((.815, .50), .062)]; n = 0
for o in [o for o in bpy.data.objects if o.name.startswith("shard")]:                      # no glass in front of faces, ball or buttons
    q = px(o.matrix_world.translation)
    if any(math.hypot(q[0] - c[0], (q[1] - c[1]) * 9 / 16) < r_ for c, r_ in clear_): bpy.data.objects.remove(o, do_unlink=True); n += 1
print("glass removed", n); json.dump(J, open(os.path.join(T3, "layout.json"), "w")); s.render.filepath = os.path.abspath(A.out); print("built", round(time.time() - t0, 1)); t0 = time.time(); bpy.ops.render.render(write_still=True); print("rendered", round(time.time() - t0, 1))
