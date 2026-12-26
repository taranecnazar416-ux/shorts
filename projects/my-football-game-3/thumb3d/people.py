"""Blender side: materials + objects of the two characters (reads build/t3/<name>.npz written by bake.py)."""
import math, os
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector
HERE = os.path.dirname(os.path.abspath(__file__)); T3 = os.path.join(HERE, "..", "build", "t3"); AS = os.path.join(HERE, "..", "web", "assets")
lin = lambda c: tuple(((v / 12.92) if v <= .04045 else ((v + .055) / 1.055) ** 2.4) for v in c)
def hx(h, a=1): return (*lin(((h >> 16 & 255) / 255, (h >> 8 & 255) / 255, (h & 255) / 255)), a)


def mat(name, **kw):
    m = bpy.data.materials.new(name); m.use_nodes = True; N = m.node_tree.nodes; b = next(n for n in N if n.type == "BSDF_PRINCIPLED"); setp(b, **kw); return m, m.node_tree, b


def setp(b, **kw):
    for k, v in kw.items():
        s = b.inputs[k.replace("_", " ")]; s.default_value = v


def node(t, kind, **kw):
    n = t.nodes.new(kind)
    for k, v in kw.items():
        if k in n.inputs: n.inputs[k].default_value = v
        else: setattr(n, k, v)
    return n


def img(t, path, data=False, uv="uv", scale=None, ext="REPEAT"):
    n = t.nodes.new("ShaderNodeTexImage"); n.image = bpy.data.images.load(os.path.abspath(path), check_existing=True); n.extension = ext
    if data: n.image.colorspace_settings.name = "Non-Color"
    if scale:
        u = node(t, "ShaderNodeUVMap", uv_map=uv); m = node(t, "ShaderNodeMapping"); m.inputs["Scale"].default_value = scale; t.links.new(u.outputs[0], m.inputs[0]); t.links.new(m.outputs[0], n.inputs[0])
    return n


def loop(v, f, corner=(), point=()):
    """One step of Loop subdivision (Blender's own modifier needs 10 GB for these meshes). corner / point = extra data that is only interpolated."""
    v = np.asarray(v, float); f = np.asarray(f); n, m = len(v), len(f); E = np.sort(np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1); op = np.r_[f[:, 2], f[:, 0], f[:, 1]]; e, inv, cnt = np.unique(E, axis=0, return_inverse=True, return_counts=True); inv = inv.ravel(); k = len(e)
    far = np.zeros((k, 3)); np.add.at(far, inv, v[op]); ab = v[e[:, 0]] + v[e[:, 1]]; bd = cnt == 1; mid = np.where(bd[:, None], ab / 2, .375 * ab + .125 * far * (2 / np.maximum(cnt, 1))[:, None])
    s = np.zeros((n, 3)); d = np.zeros(n); np.add.at(s, e[:, 0], v[e[:, 1]]); np.add.at(s, e[:, 1], v[e[:, 0]]); np.add.at(d, e.ravel(), 1); b = np.where(d == 3, 3 / 16, 3 / (8 * np.maximum(d, 1))); old = v * (1 - d * b)[:, None] + s * b[:, None]
    q = e[bd]; sb = np.zeros((n, 3)); db = np.zeros(n); np.add.at(sb, q[:, 0], v[q[:, 1]]); np.add.at(sb, q[:, 1], v[q[:, 0]]); np.add.at(db, q.ravel(), 1); old = np.where((db == 2)[:, None], .75 * v + .125 * sb, np.where((db > 0)[:, None], v, old))
    x, y, z = (n + inv[i * m:(i + 1) * m] for i in range(3)); F = np.stack([np.stack([f[:, 0], x, z], 1), np.stack([x, f[:, 1], y], 1), np.stack([z, y, f[:, 2]], 1), np.stack([x, y, z], 1)], 1).reshape(-1, 3); out = []
    for c in corner: c = np.asarray(c, float).reshape(m, 3, -1); A, B, C = c[:, 0], c[:, 1], c[:, 2]; X, Y, Z = (A + B) / 2, (B + C) / 2, (C + A) / 2; out.append(np.stack([A, X, Z, X, B, Y, Z, Y, C, X, Y, Z], 1).reshape(m * 12, -1))
    return np.vstack([old, mid]), F, out, [np.r_[p, (p[e[:, 0]] + p[e[:, 1]]) / 2] for p in (np.asarray(p, float) for p in point)]


def mesh(name, v, f, uv=None, m=None, smooth=True, sub=0, corner={}, point={}):
    """Triangle mesh; corner / point = extra attributes. sub = how many times it is made finer."""
    corner, point = dict(corner), dict(point)
    for _ in range(sub):
        v, f, c, p = loop(v, f, ([uv] if uv is not None else []) + list(corner.values()), point.values()); uv, c = (c[0], c[1:]) if uv is not None else (None, c); corner, point = dict(zip(corner, c)), dict(zip(point, p))
    me = bpy.data.meshes.new(name); me.from_pydata([], [], []); me.vertices.add(len(v)); me.vertices.foreach_set("co", np.asarray(v, np.float32).ravel()); n = len(f); me.loops.add(n * 3); me.loops.foreach_set("vertex_index", np.asarray(f, np.int32).ravel()); me.polygons.add(n); me.polygons.foreach_set("loop_start", np.arange(0, n * 3, 3, dtype=np.int32))
    if uv is not None: me.uv_layers.new(name="uv").data.foreach_set("uv", np.asarray(uv, np.float32).ravel())
    for k, a in corner.items():
        if k.startswith("uv"): me.uv_layers.new(name=k).data.foreach_set("uv", np.asarray(a, np.float32).ravel())
        else: me.attributes.new(k, "FLOAT", "CORNER").data.foreach_set("value", np.asarray(a, np.float32).ravel())
    for k, a in point.items(): me.attributes.new(k, "FLOAT", "POINT").data.foreach_set("value", np.asarray(a, np.float32).ravel())
    me.update(calc_edges=True); me.polygons.foreach_set("use_smooth", np.full(n, smooth)); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    if m: me.materials.append(m)
    return o


def curves(name, P, r, m, tip=.12):
    n, s = P.shape[:2]; c = bpy.data.hair_curves.new(name); c.add_curves([s] * n); c.points.foreach_set("position", P.astype(np.float32).ravel()); t = np.linspace(0, 1, s); rad = np.tile(r * (1 - (1 - tip) * t ** 1.6), n).astype(np.float32); c.points.foreach_set("radius", rad); o = bpy.data.objects.new(name, c); bpy.context.collection.objects.link(o); c.materials.append(m); return o


def skin_mat(name, tex, beard=(.1, .05, .02), lip=(.45, .12, .10), flat=(.7, .4, .3, 1), sat=1.12, val=1.06):
    m, t, b = mat(name, Roughness=.44, Subsurface_Weight=.22, Subsurface_Scale=.05, Specular_IOR_Level=.5, Coat_Weight=.16, Coat_Roughness=.22); L = t.links.new
    i = img(t, tex); h = node(t, "ShaderNodeHueSaturation", Saturation=sat, Value=val); fa, fm = node(t, "ShaderNodeAttribute", attribute_name="flat"), node(t, "ShaderNodeMix", data_type="RGBA"); L(fa.outputs["Fac"], fm.inputs["Factor"]); L(i.outputs[0], fm.inputs[6]); fm.inputs[7].default_value = flat; L(fm.outputs[2], h.inputs["Color"]); a = node(t, "ShaderNodeAttribute", attribute_name="mouth"); x = node(t, "ShaderNodeMix", data_type="RGBA"); L(a.outputs["Fac"], x.inputs["Factor"]); x.inputs[7].default_value = (.16, .010, .012, 1); L(x.outputs[2], b.inputs["Base Color"])
    for at, col, k in (("beard", beard, .62), ("lip", lip, .85)):                       # painted per vertex: shadow under the beard, lips
        a = node(t, "ShaderNodeAttribute", attribute_name=at); q = node(t, "ShaderNodeMath", operation="MULTIPLY"); q.inputs[1].default_value = k; L(a.outputs["Fac"], q.inputs[0]); y = node(t, "ShaderNodeMix", data_type="RGBA"); L(q.outputs[0], y.inputs["Factor"]); L(h.outputs[0] if at == "beard" else pre, y.inputs[6]); y.inputs[7].default_value = (*col, 1); pre = y.outputs[2]
    L(pre, x.inputs[6]); b.inputs["Subsurface Radius"].default_value = (1, .32, .16); n = node(t, "ShaderNodeTexNoise", Scale=520., Detail=3.); tc = node(t, "ShaderNodeTexCoord"); L(tc.outputs["Object"], n.inputs["Vector"]); u = node(t, "ShaderNodeBump", Strength=.10, Distance=.002); L(n.outputs[0], u.inputs["Height"]); L(u.outputs[0], b.inputs["Normal"]); return m


def cloth_mat(name, tex=None, col=None, folds=.9, rough=.62, uvs=(1, 1, 1), weave=900, arm=None):
    m, t, b = mat(name, Roughness=rough, Sheen_Weight=.25, Sheen_Roughness=.4, Specular_IOR_Level=.35); L = t.links.new
    if arm:                                                                              # shirt: torso picture / plain sleeve with a clean seam between them
        i, j = img(t, tex, uv="uvt", scale=(1, 1, 1)), img(t, tex, uv="uv", scale=(1, 1, 1)); at, ar = node(t, "ShaderNodeAttribute", attribute_name="atl"), node(t, "ShaderNodeAttribute", attribute_name="arm"); s1 = node(t, "ShaderNodeMix", data_type="RGBA"); s1.inputs[6].default_value = arm; L(at.outputs["Fac"], s1.inputs["Factor"]); L(j.outputs[0], s1.inputs[7])
        st = node(t, "ShaderNodeMapRange"); st.inputs["From Min"].default_value = .485; st.inputs["From Max"].default_value = .515; L(ar.outputs["Fac"], st.inputs[0]); s2 = node(t, "ShaderNodeMix", data_type="RGBA"); L(st.outputs[0], s2.inputs["Factor"]); L(i.outputs[0], s2.inputs[6]); L(s1.outputs[2], s2.inputs[7]); L(s2.outputs[2], b.inputs["Base Color"])
    elif tex: i = img(t, tex); L(i.outputs[0], b.inputs["Base Color"])
    else: b.inputs["Base Color"].default_value = col
    tc = node(t, "ShaderNodeTexCoord"); w = node(t, "ShaderNodeTexVoronoi", Scale=float(weave)); L(tc.outputs["Object"], w.inputs["Vector"]); u = node(t, "ShaderNodeBump", Strength=.16, Distance=.0015); L(w.outputs[0], u.inputs["Height"])
    if folds: f = img(t, os.path.join(AS, "folds.jpg"), True, scale=uvs); nm = node(t, "ShaderNodeNormalMap", Strength=folds, uv_map="uv"); L(f.outputs[0], nm.inputs["Color"]); L(nm.outputs[0], u.inputs["Normal"])
    if folds and arm: a = node(t, "ShaderNodeAttribute", attribute_name="fold"); q = node(t, "ShaderNodeMath", operation="MULTIPLY"); q.inputs[1].default_value = folds; L(a.outputs["Fac"], q.inputs[0]); L(q.outputs[0], nm.inputs["Strength"])
    L(u.outputs[0], b.inputs["Normal"]); return m


def hair_mat(name, col, rough=.34, var=.35):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); o = node(t, "ShaderNodeOutputMaterial"); h = node(t, "ShaderNodeBsdfHairPrincipled"); h.parametrization = "COLOR"; h.inputs["Roughness"].default_value = rough; h.inputs["Radial Roughness"].default_value = .45; h.inputs["Random Roughness"].default_value = .2
    i = node(t, "ShaderNodeHairInfo"); r = node(t, "ShaderNodeMapRange"); r.inputs["To Min"].default_value = 1 - var; r.inputs["To Max"].default_value = 1 + var; t.links.new(i.outputs["Random"], r.inputs[0]); x = node(t, "ShaderNodeVectorMath", operation="SCALE"); x.inputs[0].default_value = col[:3]; t.links.new(r.outputs[0], x.inputs["Scale"]); t.links.new(x.outputs[0], h.inputs["Color"]); t.links.new(h.outputs[0], o.inputs[0]); return m


KIT = [dict(skin=hx(0xe2ae8c), trim=hx(0x14245e), base=hx(0x23a9e8), lip=(.52, .19, .15), hair=(.105, .044, .017), brow=(.07, .030, .014), face=10, sat=1.14, val=1.08), dict(skin=hx(0xca9069), trim=hx(0xffd23c), base=hx(0xe01f2d), lip=(.34, .105, .080), hair=(.022, .012, .008), brow=(.012, .007, .005), face=11, sat=1.10, val=1.10)]


def person(who, name=None, sub=1, hair=1.0):
    """Builds one character; everything hangs from an empty that is returned (move / rotate / scale it)."""
    d = np.load(os.path.join(T3, f"{name or who}.npz")); K = KIT[who]; p = lambda s: os.path.join(T3, f"{who}_{s}.png"); R = bpy.data.objects.new(f"P{who}", None); bpy.context.collection.objects.link(R); O = {}
    sk = skin_mat(f"skin{who}", os.path.join(T3, f"face_{K['face']}.jpg"), beard=[v * .8 for v in K["hair"]], lip=K["lip"], flat=K["skin"], sat=K["sat"], val=K["val"]); O["body"] = mesh("body", d["body_v"], d["body_f"], d["body_uv"], sk, sub=sub, point={k: d["body_" + k] for k in ("mouth", "lip", "beard", "flat")})
    M = dict(shirt=cloth_mat(f"shirt{who}", p("shirt"), arm=K["base"]), collar=cloth_mat(f"collar{who}", col=K["trim"], folds=0), shorts=cloth_mat(f"shorts{who}", p("shorts"), folds=.8, uvs=(2, 1, 1)), socks=cloth_mat(f"socks{who}", p("socks"), folds=0))
    O["shirt"] = mesh("shirt", d["shirt_v"], d["shirt_f"], d["shirt_uv"], M["shirt"], sub=sub, corner=dict(uvt=d["shirt_uvt"], atl=d["shirt_atl"]), point=dict(arm=d["shirt_arm"], fold=d["shirt_fold"]))
    for k in ("collar", "shorts", "socks"): O[k] = mesh(k, d[k + "_v"], d[k + "_f"], d[k + "_uv"], M[k], sub=sub)
    m, t, b = mat(f"boots{who}", Roughness=.22, Coat_Weight=.6, Coat_Roughness=.08); t.links.new(img(t, p("boots")).outputs[0], b.inputs["Base Color"]); O["boots"] = mesh("boots", d["boots_v"], d["boots_f"], d["boots_uv"], m, sub=sub)
    m, t, b = mat(f"eyes{who}", Roughness=.10, Coat_Weight=1., Coat_Roughness=.0, Subsurface_Weight=.08, Subsurface_Scale=.01); t.links.new(img(t, p("eyes"), ext="EXTEND").outputs[0], b.inputs["Base Color"]); O["eyes"] = mesh("eyes", d["eyes_v"], d["eyes_f"], d["eyes_uv"], m, sub=1)
    O["teeth"] = mesh("teeth", d["teeth_v"], d["teeth_f"], None, mat(f"teeth{who}", Base_Color=(.92, .87, .78, 1), Roughness=.16, Subsurface_Weight=.25, Subsurface_Scale=.02, Coat_Weight=.6)[0]); O["tongue"] = mesh("tongue", d["tongue_v"], d["tongue_f"], None, mat(f"tongue{who}", Base_Color=(.52, .09, .09, 1), Roughness=.28, Subsurface_Weight=.3, Subsurface_Scale=.03, Coat_Weight=.5)[0], sub=1)
    hm, bm = hair_mat(f"hair{who}", K["hair"]), hair_mat(f"brow{who}", K["brow"], .4)
    for k in ("hair", "beard", "brow", "lash"):
        if k in d: P = d[k]; P = P[: int(len(P) * hair)]; O[k] = curves(k, P, float(d[k + "_r"]) * (hair ** -.5), hm if k in ("hair", "beard") else bm)
    for o in O.values(): o.parent = R
    R["head"] = [float(v) for v in d["head_c"]]; R["fistL"] = [float(v) for v in d["fistL"]]; R["fistR"] = [float(v) for v in d["fistR"]]; return R, O


def look(o, target, roll=0):
    d = Vector(target) - o.location; o.rotation_mode = "QUATERNION"; o.rotation_quaternion = d.to_track_quat("-Z", "Y") @ Euler((0, 0, roll)).to_quaternion()


def camera(loc, target, lens=50, roll=0, dof=None, fstop=2.8):
    c = bpy.data.cameras.new("cam"); o = bpy.data.objects.new("cam", c); bpy.context.collection.objects.link(o); o.location = loc; c.lens = lens; look(o, target, roll); bpy.context.scene.camera = o
    if dof: c.dof.use_dof = True; c.dof.focus_distance = dof; c.dof.aperture_fstop = fstop
    return o


def area(loc, target, size, power, col=(1, 1, 1), spread=None, sy=None):
    l = bpy.data.lights.new("area", "AREA"); l.energy = power; l.color = col; l.size = size; l.shape = "RECTANGLE" if sy else "SQUARE"
    if sy: l.size_y = sy
    if spread: l.spread = math.radians(spread)
    o = bpy.data.objects.new("area", l); bpy.context.collection.objects.link(o); o.location = loc; look(o, target); return o


def setup(w, h, samples, threads=4, bounces=6, exposure=0.0, view="Khronos PBR Neutral", lookname="None"):
    s = bpy.context.scene; s.render.engine = "CYCLES"; c = s.cycles; c.samples = samples; c.use_adaptive_sampling = True; c.adaptive_threshold = .015; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.denoising_input_passes = "RGB_ALBEDO_NORMAL"; c.max_bounces = bounces; c.diffuse_bounces = 3; c.glossy_bounces = 4; c.transmission_bounces = 6; c.volume_bounces = 0; c.transparent_max_bounces = 16; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 6
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = w, h, 100; s.render.threads_mode = "FIXED"; s.render.threads = threads; s.render.use_persistent_data = False; s.view_settings.view_transform = view; s.view_settings.look = lookname; s.view_settings.exposure = exposure; s.render.image_settings.file_format = "PNG"; return s


def clear():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)


def world(col=(.02, .03, .06), strength=1.0, hdri=None, rot=0):
    w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.use_nodes = True; t = w.node_tree; b = next(n for n in t.nodes if n.type == "BACKGROUND"); b.inputs[0].default_value = (*col, 1); b.inputs[1].default_value = strength
    if hdri: e = node(t, "ShaderNodeTexEnvironment"); e.image = bpy.data.images.load(os.path.abspath(hdri)); m = node(t, "ShaderNodeMapping"); m.inputs["Rotation"].default_value = (0, 0, rot); c = node(t, "ShaderNodeTexCoord"); t.links.new(c.outputs["Generated"], m.inputs[0]); t.links.new(m.outputs[0], e.inputs[0]); t.links.new(e.outputs[0], b.inputs[0])
    return w
