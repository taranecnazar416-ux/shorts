# Blender scene: "6:47 PM – Part 2" – 20 s, 24 fps, vertical, 5 shots.
# Two explorers row up to the crystal; one touches it; the sky opens; only his helmet comes back.
# Reuses the sky / ocean / crystal code of tools/scene3d_monolith.py so both parts share one world.
# Run: blender -b -P tools/scene3d_part2.py -- x <out_dir> [res_x res_y samples] [frame]
import bpy, sys, math, os
from mathutils import Vector, Euler, Matrix

# ---------- shared world from part 1 (sky, clouds, sun, glowing ocean, crystal) ----------
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "scene3d_monolith.py")).read()
head = src[: src.index("# ---------- meteor")]
emit = src[src.index("def emit_mat"): src.index("start = IMPACT")]
crystal = src[src.index("# ---------- the monolith"): src.index("# ---------- camera")]
part = head + emit + crystal
for a, b in [
    ("FPS, N = 24, 240", "FPS, N = 24, 480"),
    ("IMPACT = Vector((0, 95, 0))", "IMPACT = Vector((0, 0, 0))"),
    ("[(1, 0, 0), (F_HIT - 1, 0, 0), (F_HIT, 2, 40), (F_HIT + 6, 18, 16),\n"
     "                  (F_RISE0, 60, 7), (F_RISE1, 95, 10), (N, 105, 11)]",
     "[(1, 18, 0.9), (252, 18, 0.9), (258, 34, 5), (300, 38, 1.6), (338, 38, 1.6), (344, 110, 22),"
     " (400, 240, 6), (480, 300, 2.5)]"),
    ("mod.wave_scale = 1.5", "mod.wave_scale = 0.55"),
    ("mod.choppiness = 1.3", "mod.choppiness = 0.9"),
    ("mod.wind_velocity = 14", "mod.wind_velocity = 9"),
    ("ocean.location = (-350, -60, 0)", "ocean.location = (-210, -300, 0)"),
    ("mod.repeat_x = 10\nmod.repeat_y = 10", "mod.repeat_x = 6\nmod.repeat_y = 6"),
    ('fc.driver.expression = f"max(0,min(1,(frame-{F_RISE0})/40))*(28+10*sin(frame*0.5))"',
     'fc.driver.expression = "(26+9*sin(frame*0.5))*(1+1.4*max(0,min(1,(frame-253)/6))-0.8*max(0,min(1,(frame-300)/30))'
     '+3*max(0,min(1,(frame-338)/4))*max(0,1-(frame-338)/50))"'),
    ('ph.driver.expression = "-frame*0.35"', 'ph.driver.expression = "-frame*0.35-max(0,frame-253)*0.9"'),
    ("cr.location = IMPACT + Vector((0, 0, -80))\ncr.keyframe_insert(\"location\", frame=F_RISE0)\n"
     "cr.location = IMPACT + Vector((0, 0, 14))\ncr.keyframe_insert(\"location\", frame=F_RISE1)\n"
     "cr.location = IMPACT + Vector((0, 0, 16))\ncr.keyframe_insert(\"location\", frame=N)",
     "cr.location = IMPACT + Vector((0, 0, 16))"),
    ("cl.data.energy = 0\ncl.data.keyframe_insert(\"energy\", frame=F_RISE0 + 20)\ncl.data.energy = 4e6\n"
     "cl.data.keyframe_insert(\"energy\", frame=F_RISE1)", "cl.data.energy = 1.2e6"),
]:
    assert a in part, a
    part = part.replace(a, b)
exec(part)

T_TOUCH, T_BLAST = 253, 340

# ---------- materials ----------
def pbr(name, color, rough=0.5, metal=0.0, emit=None, bump=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    b = t.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = (*emit[0], 1)
        b.inputs["Emission Strength"].default_value = emit[1]
    if bump:  # fabric / rubber micro-texture
        nz = t.nodes.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = 180
        nz.inputs["Detail"].default_value = 6
        bm = t.nodes.new("ShaderNodeBump")
        bm.inputs["Strength"].default_value = bump
        t.links.new(nz.outputs["Fac"], bm.inputs["Height"])
        t.links.new(bm.outputs["Normal"], b.inputs["Normal"])
    return m


SUIT_A = pbr("SuitOrange", (0.85, 0.22, 0.02), 0.65, bump=0.25)
SUIT_B = pbr("SuitWhite", (0.75, 0.75, 0.72), 0.6, bump=0.25)
WHITE = pbr("Shell", (0.82, 0.82, 0.8), 0.25)
GREY = pbr("Grey", (0.08, 0.085, 0.09), 0.55, bump=0.15)
VISOR = pbr("Visor", (1.0, 0.6, 0.18), 0.07, 1.0)
LAMP = pbr("Lamp", (1, 1, 1), 0.2, emit=((1.0, 0.92, 0.8), 25))
STRIP = pbr("Strip", (0.2, 0.9, 1.0), 0.3, emit=((0.2, 0.9, 1.0), 6))
RUBBER = pbr("Rubber", (0.03, 0.03, 0.035), 0.45, bump=0.1)
RUBBER_Y = pbr("RubberY", (0.9, 0.55, 0.02), 0.45)


def mesh_obj(op, mat, parent=None, loc=(0, 0, 0), scale=(1, 1, 1), rot=(0, 0, 0), bevel=0.0, smooth=True, **kw):
    op(**kw)
    o = bpy.context.object
    o.scale = scale
    if bevel:  # bake the scale first so the rounded edges keep their real size
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.location, o.rotation_euler = loc, rot
    if bevel:
        bv = o.modifiers.new("bv", "BEVEL"); bv.width = bevel; bv.segments = 4; bv.limit_method = "NONE"
    if smooth:
        bpy.ops.object.shade_smooth()
    o.data.materials.append(mat)
    if parent:
        o.parent = parent
    return o


def empty(parent, loc, name):
    bpy.ops.object.empty_add(location=(0, 0, 0))
    e = bpy.context.object
    e.name = name
    e.empty_display_size = 0.05
    e.parent = parent
    e.location = loc
    e.rotation_mode = "XYZ"
    return e


HBM = os.environ.get("HBM_BLEND", "")  # Blender Studio "Human Base Meshes" bundle (CC0)


def load_body():
    with bpy.data.libraries.load(HBM, link=False) as (src_, dst):
        dst.objects = ["GEO-body_male_realistic"]
    o = dst.objects[0]
    bpy.context.collection.objects.link(o)
    o.parent = None
    o.matrix_world = Matrix.Identity(4)
    o.animation_data_clear()
    for m in list(o.modifiers):
        if m.type == "MULTIRES":
            m.levels = m.render_levels = 2
        else:
            o.modifiers.remove(m)
    return o


def suit_material(name, color):
    """Work suit painted by the body's rest coordinates: gloves, boots, belt, reflective tape."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    b = t.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.62
    b.inputs["Sheen Weight"].default_value = 0.3
    tc = t.nodes.new("ShaderNodeTexCoord")
    sep = t.nodes.new("ShaderNodeSeparateXYZ")
    t.links.new(tc.outputs["Generated"], sep.inputs[0])

    def band(val, lo, hi):
        g1 = t.nodes.new("ShaderNodeMath"); g1.operation = "GREATER_THAN"; g1.inputs[1].default_value = lo
        g2 = t.nodes.new("ShaderNodeMath"); g2.operation = "LESS_THAN"; g2.inputs[1].default_value = hi
        t.links.new(val, g1.inputs[0]); t.links.new(val, g2.inputs[0])
        mm = t.nodes.new("ShaderNodeMath"); mm.operation = "MULTIPLY"
        t.links.new(g1.outputs[0], mm.inputs[0]); t.links.new(g2.outputs[0], mm.inputs[1])
        return mm.outputs[0]

    ax = t.nodes.new("ShaderNodeMath"); ax.operation = "ABSOLUTE"
    xs = t.nodes.new("ShaderNodeMath"); xs.operation = "SUBTRACT"; xs.inputs[1].default_value = 0.5
    t.links.new(sep.outputs["X"], xs.inputs[0]); t.links.new(xs.outputs[0], ax.inputs[0])
    absx, z = ax.outputs[0], sep.outputs["Z"]
    gear = t.nodes.new("ShaderNodeMath"); gear.operation = "MAXIMUM"   # gloves + boots + belt
    gl = band(absx, 0.385, 1.0)
    bt = band(z, -1, 0.085)
    g0 = t.nodes.new("ShaderNodeMath"); g0.operation = "MAXIMUM"
    t.links.new(gl, g0.inputs[0]); t.links.new(bt, g0.inputs[1])
    t.links.new(g0.outputs[0], gear.inputs[0]); t.links.new(band(z, 0.545, 0.575), gear.inputs[1])
    tape = t.nodes.new("ShaderNodeMath"); tape.operation = "MAXIMUM"
    t.links.new(band(z, 0.235, 0.255), tape.inputs[0]); t.links.new(band(absx, 0.29, 0.305), tape.inputs[1])
    c1 = t.nodes.new("ShaderNodeMix"); c1.data_type = "RGBA"
    c1.inputs[6].default_value = (*color, 1); c1.inputs[7].default_value = (0.03, 0.032, 0.035, 1)
    t.links.new(gear.outputs[0], c1.inputs[0])
    c2 = t.nodes.new("ShaderNodeMix"); c2.data_type = "RGBA"
    t.links.new(c1.outputs[2], c2.inputs[6]); c2.inputs[7].default_value = (0.85, 0.88, 0.9, 1)
    t.links.new(tape.outputs[0], c2.inputs[0])
    t.links.new(c2.outputs[2], b.inputs["Base Color"])
    # tape shines (retro-reflective look)
    t.links.new(tape.outputs[0], b.inputs["Emission Strength"])
    b.inputs["Emission Color"].default_value = (0.5, 0.55, 0.6, 1)
    # fabric weave + folds
    nz = t.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 40; nz.inputs["Detail"].default_value = 8
    wv = t.nodes.new("ShaderNodeTexWave"); wv.inputs["Scale"].default_value = 3; wv.inputs["Distortion"].default_value = 9
    t.links.new(tc.outputs["Generated"], wv.inputs["Vector"])
    ad = t.nodes.new("ShaderNodeMath"); ad.operation = "ADD"
    t.links.new(nz.outputs["Fac"], ad.inputs[0]); t.links.new(wv.outputs["Fac"], ad.inputs[1])
    bm = t.nodes.new("ShaderNodeBump"); bm.inputs["Strength"].default_value = 0.18; bm.inputs["Distance"].default_value = 0.02
    t.links.new(ad.outputs[0], bm.inputs["Height"])
    t.links.new(bm.outputs["Normal"], b.inputs["Normal"])
    return m


def human(name, color, parent):
    body = load_body()
    body.name = name + "_body"
    co = [v.co.copy() for v in body.data.vertices]
    Hh = max(c.z for c in co)

    def center(zf, xmin=-9, xmax=9):
        sl = [c for c in co if abs(c.z - zf * Hh) < 0.012 * Hh and xmin < c.x < xmax]
        return Vector((sum(c.x for c in sl) / len(sl), sum(c.y for c in sl) / len(sl), zf * Hh))

    tip = max(co, key=lambda c: c.x)
    torso_y = lambda zf: center(zf, -0.15, 0.15).y
    arm = bpy.data.armatures.new(name + "_rig")
    rig = bpy.data.objects.new(name + "_rig", arm)
    bpy.context.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm.edit_bones

    def bone(n, h, tl, par=None, conn=False):
        b = eb.new(n); b.head, b.tail = h, tl
        if par:
            b.parent = eb[par]; b.use_connect = conn
        return b

    P = lambda zf: Vector((0, torso_y(zf), zf * Hh))
    bone("hips", P(0.50), P(0.62))
    bone("spine", P(0.62), P(0.73), "hips", True)
    bone("chest", P(0.73), P(0.84), "spine", True)
    bone("neck", P(0.84), P(0.895), "chest", True)
    bone("head", P(0.895), P(1.0), "neck", True)
    for s, sx in (("L", 1), ("R", -1)):
        sh = Vector((0.175 * sx, torso_y(0.815) + 0.01, 0.815 * Hh))
        tp = Vector((tip.x * sx, tip.y, tip.z))
        d = (tp - sh).normalized()
        wr = tp - d * 0.18
        el = sh + (wr - sh) * 0.56 + Vector((0, 0.025, 0))
        bone("upperarm." + s, sh, el, "chest")
        bone("forearm." + s, el, wr, "upperarm." + s, True)
        bone("hand." + s, wr, tp, "forearm." + s, True)
        kn = center(0.285, 0 if sx > 0 else -9, 9 if sx > 0 else 0)
        an = center(0.055, 0 if sx > 0 else -9, 9 if sx > 0 else 0)
        th = center(0.46, 0 if sx > 0 else -0.22, 0.22 if sx > 0 else 0)
        hip = Vector((th.x, th.y, 0.53 * Hh))
        bone("thigh." + s, hip, kn, "hips")
        bone("shin." + s, kn, an, "thigh." + s, True)
        bone("foot." + s, an, Vector((an.x, an.y - 0.15, 0.015)), "shin." + s, True)
    bpy.ops.object.mode_set(mode="OBJECT")
    # skin it
    bpy.ops.object.select_all(action="DESELECT")
    body.select_set(True); rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    print(name, "vertex groups:", len(body.vertex_groups), "weighted verts:",
          sum(1 for v in body.data.vertices if v.groups))
    body.data.materials.clear()
    body.data.materials.append(suit_material(name + "_suit", color))
    body.visible_shadow = True
    rig.parent = parent
    rig.rotation_euler = (0, 0, math.pi)  # rig faces -Y; turn it to face the bow (+Y)
    for pb in rig.pose.bones:
        pb.rotation_mode = "QUATERNION"
    J = {"rig": rig, "body": body}
    bpy.context.view_layer.update()

    def attach(o, bone_name, world):
        o.parent = rig; o.parent_type = "BONE"; o.parent_bone = bone_name
        bpy.context.view_layer.update()
        o.matrix_world = world

    # helmet + gold visor + lamp, backpack
    hc = P(0.93) + Vector((0, -0.012, 0))
    helmet = mesh_obj(bpy.ops.mesh.primitive_uv_sphere_add, WHITE, None, segments=64, ring_count=32, radius=0.165)
    import bmesh
    bm_ = bmesh.new(); bm_.from_mesh(helmet.data)
    bmesh.ops.delete(bm_, geom=[v for v in bm_.verts if v.co.z < -0.11], context="VERTS")
    bm_.to_mesh(helmet.data); bm_.free()
    sol = helmet.modifiers.new("s", "SOLIDIFY"); sol.thickness = 0.012
    visor = mesh_obj(bpy.ops.mesh.primitive_uv_sphere_add, VISOR, None, segments=64, ring_count=32, radius=0.172)
    bm_ = bmesh.new(); bm_.from_mesh(visor.data)
    bmesh.ops.delete(bm_, geom=[v for v in bm_.verts if v.co.y > -0.07 or v.co.z < -0.085 or v.co.z > 0.085],
                     context="VERTS")
    bm_.to_mesh(visor.data); bm_.free()
    print("visor verts", len(visor.data.vertices))
    visor.parent = helmet
    ring_ = mesh_obj(bpy.ops.mesh.primitive_torus_add, GREY, helmet, loc=(0, 0, -0.11), major_radius=0.155,
                     minor_radius=0.025)
    lamp = mesh_obj(bpy.ops.mesh.primitive_cylinder_add, LAMP, helmet, loc=(0.1, -0.12, 0.1),
                    rot=(math.radians(90), 0, 0), vertices=16, radius=0.024, depth=0.04)
    bpy.ops.object.light_add(type="SPOT")
    sp = bpy.context.object
    sp.parent = helmet
    sp.location = (0.1, -0.15, 0.1)
    sp.rotation_euler = (math.radians(-85), 0, 0)  # spot shines along its -Z: tip it to face -Y
    sp.data.energy = 150; sp.data.spot_size = math.radians(40); sp.data.spot_blend = 0.6
    sp.data.color = (1.0, 0.93, 0.82); sp.data.shadow_soft_size = 0.02
    attach(helmet, "head", rig.matrix_world @ Matrix.Translation(hc))
    pack = mesh_obj(bpy.ops.mesh.primitive_cube_add, WHITE, None, scale=(0.17, 0.08, 0.22), bevel=0.04)
    attach(pack, "chest", rig.matrix_world @ Matrix.Translation(P(0.74) + Vector((0, 0.16, 0))))
    for n in ("hand.R", "head", "chest"):
        e = bpy.data.objects.new(f"{name}_{n}_t", None)
        bpy.context.collection.objects.link(e)
        e.parent = rig; e.parent_type = "BONE"; e.parent_bone = n
        e.location = (0, 0, 0)  # bone tail
        J[n] = e
    J.update(helmet=helmet, visor=visor, lamp=sp, pack=pack, hc=hc)
    return J


V = lambda x, y, z: Vector((x, y, z)).normalized()
BASE = {
    "hips": V(0, 0, 1), "spine": V(0, 0.03, 1), "chest": V(0, 0.05, 1), "neck": V(0, -0.1, 1),
    "head": V(0, -0.1, 1),
    "upperarm.L": V(0.2, 0.03, -1), "upperarm.R": V(-0.2, 0.03, -1),
    "forearm.L": V(0.1, -0.2, -1), "forearm.R": V(-0.1, -0.2, -1),
    "hand.L": V(0.08, -0.2, -1), "hand.R": V(-0.08, -0.2, -1),
    "thigh.L": V(0.04, 0, -1), "thigh.R": V(-0.04, 0, -1),
    "shin.L": V(0, 0.03, -1), "shin.R": V(0, 0.03, -1),
    "foot.L": V(0.05, -1, -0.35), "foot.R": V(-0.05, -1, -0.35),
}
SIT = dict(BASE, **{
    "hips": V(0, 0.12, 1), "neck": V(0, -0.15, 1), "head": V(0, -0.1, 1),
    "thigh.L": V(0.14, -1, -0.04), "thigh.R": V(-0.14, -1, -0.04),
    "shin.L": V(0.04, 0.12, -1), "shin.R": V(-0.04, 0.12, -1),
    "foot.L": V(0.05, -1, -0.25), "foot.R": V(-0.05, -1, -0.25),
    "upperarm.L": V(0.18, -0.35, -1), "upperarm.R": V(-0.18, -0.35, -1),
    "forearm.L": V(0.02, -1, -0.45), "forearm.R": V(-0.02, -1, -0.45),
    "hand.L": V(0, -1, -0.7), "hand.R": V(0, -1, -0.7),
})
POSES = {
    "sit": (SIT, -0.33),
    "sit_look": (dict(SIT, **{"neck": V(0, 0.15, 1), "head": V(0, 0.4, 1), "chest": V(0, 0.1, 1)}), -0.33),
    "stand": (dict(BASE, **{"head": V(0, 0.25, 1), "neck": V(0, 0.05, 1)}), 0.0),
    "reach": (dict(BASE, **{"spine": V(0, -0.12, 1), "chest": V(0, -0.2, 1), "head": V(0, 0.15, 1),
                            "upperarm.R": V(-0.1, -1, 0.2), "forearm.R": V(-0.04, -1, 0.18),
                            "hand.R": V(0, -1, 0.12), "thigh.L": V(0.04, -0.25, -1),
                            "thigh.R": V(-0.04, 0.15, -1), "shin.L": V(0, 0.15, -1)}), -0.02),
    "touch": (dict(BASE, **{"spine": V(0, -0.18, 1), "chest": V(0, -0.28, 1), "head": V(0, 0.05, 1),
                            "upperarm.R": V(-0.06, -1, 0.32), "forearm.R": V(-0.02, -1, 0.3),
                            "hand.R": V(0, -1, 0.5), "thigh.L": V(0.04, -0.3, -1),
                            "thigh.R": V(-0.04, 0.18, -1), "shin.L": V(0, 0.2, -1)}), -0.04),
    "shield": (dict(SIT, **{"hips": V(0, 0.45, 1), "spine": V(0, 0.45, 1), "chest": V(0, 0.35, 1),
                            "head": V(0, 0.2, 1), "upperarm.L": V(0.35, -0.75, 0.35),
                            "upperarm.R": V(-0.35, -0.75, 0.35), "forearm.L": V(-0.55, -0.35, 0.75),
                            "forearm.R": V(0.55, -0.35, 0.75), "hand.L": V(-0.5, -0.3, 0.8),
                            "hand.R": V(0.5, -0.3, 0.8)}), -0.30),
    "stare": (dict(SIT, **{"chest": V(0, -0.15, 1), "neck": V(0, -0.35, 1), "head": V(-0.25, -0.6, 1),
                           "upperarm.R": V(-0.25, -0.5, -1), "forearm.R": V(-0.2, -1, -0.1),
                           "hand.R": V(-0.1, -1, -0.1)}), -0.33),
}


def pose(J, name, frame, base_y=0.0):
    dirs, dz = POSES[name]
    rig = J["rig"]
    rig.location = (rig.location.x, base_y, 0.18 + dz)
    rig.keyframe_insert("location", frame=frame)
    order = sorted(rig.pose.bones, key=lambda pb: len(pb.parent_recursive))
    for pb in order:
        pb.rotation_quaternion = (1, 0, 0, 0)
    for pb in order:
        bpy.context.view_layer.update()
        if pb.name not in dirs:
            continue
        m = pb.matrix.copy()
        cur = (m.to_3x3() @ Vector((0, 1, 0))).normalized()
        r = cur.rotation_difference(dirs[pb.name])
        pb.matrix = Matrix.Translation(m.translation) @ (r.to_matrix() @ m.to_3x3()).to_4x4()
    bpy.context.view_layer.update()
    for pb in order:
        pb.keyframe_insert("rotation_quaternion", frame=frame)


# ---------- boat ----------
bpy.ops.object.empty_add(location=(0, -60, 0))
boat = bpy.context.object
boat.name = "Boat"
bpy.ops.curve.primitive_bezier_circle_add(radius=1.0)
tube = bpy.context.object
tube.data.bevel_depth = 0.24
tube.data.bevel_resolution = 6
tube.data.resolution_u = 24
tube.scale = (0.95, 2.2, 1)
tube.location = (0, 0, 0.32)
tube.parent = boat
tube.data.materials.append(RUBBER)
mesh_obj(bpy.ops.mesh.primitive_cube_add, GREY, boat, loc=(0, 0, 0.12), scale=(0.8, 2.05, 0.06), bevel=0.04)
for y in (0.9, -0.7):  # benches
    mesh_obj(bpy.ops.mesh.primitive_cube_add, GREY, boat, loc=(0, y, 0.45), scale=(0.75, 0.16, 0.03), bevel=0.02)
mesh_obj(bpy.ops.mesh.primitive_cube_add, GREY, boat, loc=(0, -2.35, 0.55), scale=(0.16, 0.2, 0.3), bevel=0.05)
mesh_obj(bpy.ops.mesh.primitive_cylinder_add, GREY, boat, loc=(0, -2.4, 0.0), vertices=16, radius=0.05, depth=0.8)

A = human("A", (0.8, 0.2, 0.02), boat)   # front, the one who touches it
B = human("B", (0.78, 0.78, 0.74), boat)  # back

# timeline of poses
YA_SIT, YB_SIT = 0.9, -0.7
YA_STAND = 1.25
pose(A, "sit", 1, YA_SIT); pose(B, "sit", 1, YB_SIT)
pose(A, "sit_look", 150, YA_SIT); pose(B, "sit_look", 170, YB_SIT)
pose(A, "sit_look", 186, YA_SIT)
pose(A, "stand", 208, YA_STAND)
pose(A, "stand", 218, YA_STAND)
pose(A, "reach", 238, YA_STAND)
pose(A, "touch", T_TOUCH, YA_STAND + 0.05)
pose(A, "touch", T_BLAST, YA_STAND + 0.05)
pose(B, "sit_look", 330, YB_SIT)
pose(B, "shield", 346, YB_SIT - 0.05)
pose(B, "shield", 400, YB_SIT - 0.05)
pose(B, "stare", 425, YB_SIT)
pose(B, "stare", N, YB_SIT)
# A vanishes in the blast
for o in [A["rig"], A["body"]] + [c for c in A["rig"].children_recursive]:
    o.hide_render = False
    o.keyframe_insert("hide_render", frame=T_BLAST + 1)
    o.hide_render = True
    o.keyframe_insert("hide_render", frame=T_BLAST + 2)

# boat travel: rows in, stops at the crystal
STOP_Y = -10.0
for f, y in [(1, -62.0), (120, -26.0), (190, STOP_Y), (N, STOP_Y)]:
    boat.location = (0.0, y, 0.02)
    boat.keyframe_insert("location", frame=f)
fcy = boat.animation_data.action.fcurves.find("location", index=1)
fcy.keyframe_points[1].interpolation = "LINEAR"
fcy.keyframe_points[0].interpolation = "LINEAR"
# bob on the swell + get shoved back by the blast
boat.rotation_mode = "XYZ"
for f, rx in [(1, 0), (T_BLAST, 0), (T_BLAST + 6, math.radians(-9)), (T_BLAST + 40, math.radians(3)), (N, 0)]:
    boat.rotation_euler = (rx, 0, 0)
    boat.keyframe_insert("rotation_euler", frame=f)
for i, (sc_, st) in enumerate([(30, 0.03), (22, 0.035), (40, 0.04)]):
    fc = (boat.animation_data.action.fcurves.find("location", index=2) if i == 2 else
          boat.animation_data.action.fcurves.find("rotation_euler", index=i))
    nm = fc.modifiers.new("NOISE"); nm.scale = sc_; nm.strength = st; nm.phase = i * 5

# make the hand meet the crystal: ray-cast from the hand toward +Y at touch time
sc.frame_set(T_TOUCH)
dg = bpy.context.evaluated_depsgraph_get()
hp = A["hand.R"].matrix_world.translation.copy()
inv = cr.matrix_world.inverted()
ok, loc, nrm, idx = cr.ray_cast(inv @ (hp + Vector((0, -0.5, 0))), (inv.to_3x3() @ Vector((0, 1, 0))).normalized(),
                                depsgraph=dg)
loc = cr.matrix_world @ loc
if ok:
    gap = loc.y - (hp.y + 0.06)
    for k in fcy.keyframe_points:
        if k.co.x >= 190:
            k.co.y += gap
            k.handle_left.y += gap
            k.handle_right.y += gap
    print("touch gap corrected by", round(gap, 3))
else:
    print("WARNING: crystal not hit by ray")

# floating helmet left behind
bpy.ops.object.empty_add(location=(0, 0, 0))
fh_root = bpy.context.object
fv_m = pbr("VisorGlow", (1.0, 0.62, 0.22), 0.04, 1.0, emit=((0.2, 0.9, 1.0), 0.0))
for src_o in [A["helmet"]] + list(A["helmet"].children):
    if src_o.type != "MESH":
        continue
    c = src_o.copy()
    c.animation_data_clear()
    bpy.context.collection.objects.link(c)
    c.parent = fh_root
    c.parent_type = "OBJECT"
    c.matrix_parent_inverse = Matrix.Identity(4)
    c.matrix_basis = Matrix.Identity(4) if src_o is A["helmet"] else src_o.matrix_basis.copy()
    if src_o is not A["helmet"]:
        c.parent = [x for x in fh_root.children if x.data == A["helmet"].data][0]
    if src_o is A["visor"]:
        c.data = src_o.data.copy()
        c.data.materials[0] = fv_m
fh_root.rotation_euler = (math.radians(-55), math.radians(20), math.radians(150))
BOAT_Y = fcy.evaluate(N)
fh_root.location = (1.35, BOAT_Y - 0.2, 0.05)
for f, hz in [(T_BLAST + 1, 1.2), (T_BLAST + 30, 0.05), (N, 0.06)]:
    fh_root.location.z = hz
    fh_root.keyframe_insert("location", frame=f)
fcz = fh_root.animation_data.action.fcurves.find("location", index=2)
nm = fcz.modifiers.new("NOISE"); nm.scale = 25; nm.strength = 0.05
fh_root.hide_render = True
fh_root.keyframe_insert("hide_render", frame=T_BLAST)
fh_root.hide_render = False
fh_root.keyframe_insert("hide_render", frame=T_BLAST + 1)
for c in fh_root.children_recursive:
    c.hide_render = True; c.keyframe_insert("hide_render", frame=T_BLAST)
    c.hide_render = False; c.keyframe_insert("hide_render", frame=T_BLAST + 1)
em_in = fv_m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
d = em_in.driver_add("default_value")
d.driver.expression = "max(0,0.6+0.5*sin(frame*0.35))"

# ---------- blast: beam into the sky + shockwave ring in the clouds + flash ----------
beam_m, _ = emit_mat("Beam", (0.35, 0.95, 1.0), 60)
tip = cr.matrix_world @ Vector((0, 0, 44))
beam = mesh_obj(bpy.ops.mesh.primitive_cylinder_add, beam_m, None, loc=tip, vertices=24, radius=1.2, depth=1.0)
beam.data.transform(Matrix.Translation((0, 0, 0.5)))
beam.visible_shadow = False
for f, s in [(T_BLAST, 0.001), (T_BLAST + 1, 0.001), (T_BLAST + 8, 2500), (N, 2600)]:
    beam.scale = (1 if f > T_BLAST else 0.01, 1 if f > T_BLAST else 0.01, s)
    beam.keyframe_insert("scale", frame=f)
ring_m, ring_e = emit_mat("Shock", (0.35, 0.95, 1.0), 25)
bpy.ops.mesh.primitive_torus_add(major_radius=1, minor_radius=0.02, major_segments=128, minor_segments=8,
                                 location=(tip.x, tip.y, 1380))
ring = bpy.context.object
ring.data.materials.append(ring_m)
ring.visible_shadow = False
for f, s in [(T_BLAST + 2, 1), (T_BLAST + 70, 5200), (N, 7000)]:
    ring.scale = (s, s, s * 0.6 if s > 1 else 1)
    ring.keyframe_insert("scale", frame=f)
for f, e in [(T_BLAST + 2, 0), (T_BLAST + 6, 30), (T_BLAST + 80, 10), (N, 0)]:
    ring_e.inputs["Strength"].default_value = e
    ring_e.inputs["Strength"].keyframe_insert("default_value", frame=f)
bpy.ops.object.light_add(type="POINT", location=(0, -6.5, 3))
fl = bpy.context.object
fl.visible_camera = False; fl.visible_glossy = False
fl.data.color = (0.6, 0.95, 1.0)
fl.data.shadow_soft_size = 1.5
for f, e in [(T_TOUCH - 1, 0), (T_TOUCH, 5e3), (T_TOUCH + 20, 1.2e3), (T_BLAST - 1, 1.2e3), (T_BLAST, 2e6),
             (T_BLAST + 10, 2e5), (T_BLAST + 50, 1e4), (N, 4e3)]:
    fl.data.energy = e
    fl.data.keyframe_insert("energy", frame=f)

# ---------- cameras (one per shot, switched with markers) ----------
def camera(name, lens, path, target_path=None, target_obj=None, shake=0.0, fstop=None, focus=None):
    bpy.ops.object.camera_add()
    c = bpy.context.object
    c.name = name
    c.data.lens = lens
    c.data.sensor_width = 36
    c.data.clip_end = 60000
    for f, p in path:
        c.location = p
        c.keyframe_insert("location", frame=f)
    if target_obj is None:
        bpy.ops.object.empty_add()
        target_obj = bpy.context.object
        for f, p in target_path:
            target_obj.location = p
            target_obj.keyframe_insert("location", frame=f)
    tr = c.constraints.new("TRACK_TO")
    tr.target = target_obj
    tr.track_axis = "TRACK_NEGATIVE_Z"
    tr.up_axis = "UP_Y"
    if fstop:
        c.data.dof.use_dof = True
        c.data.dof.aperture_fstop = fstop
        c.data.dof.focus_object = focus or target_obj
    for i in range(3):
        fc = c.animation_data.action.fcurves.find("location", index=i)
        n1 = fc.modifiers.new("NOISE"); n1.scale = 20; n1.strength = 0.05 + shake; n1.phase = i * 11
    return c


sc.frame_set(T_TOUCH)
H = A["hand.R"].matrix_world.translation.copy()
sc.frame_set(315)
HA = A["helmet"].matrix_world.translation.copy()
sc.frame_set(450)
HB = B["helmet"].matrix_world.translation.copy()
FH = fh_root.matrix_world.translation.copy()
sc.frame_set(1)

shots = [
    # 1: wide behind the boat, the spire towering ahead
    (1, camera("S1", 26, [(1, (7, -80, 2.6)), (120, (5, -50, 3.4))],
               [(1, (0, -10, 24)), (120, (0, -10, 22))])),
    # 2: side orbit as they arrive and A stands up
    (121, camera("S2", 35, [(121, (7.0, BOAT_Y - 15, 2.4)), (240, (3.0, BOAT_Y - 3.6, 1.9))], target_obj=A["chest"],
                 fstop=4.0)),
    # 3: close on the hand meeting the crystal
    (241, camera("S3", 50, [(241, H + Vector((1.5, -1.3, 0.25))), (290, H + Vector((1.0, -0.9, 0.1)))],
                 target_obj=A["hand.R"], fstop=2.0)),
    # 4: visor close-up, the crystal reflected in the gold glass
    (291, camera("S4", 40, [(291, HA + Vector((0.42, 0.62, 0.02))), (340, HA + Vector((0.3, 0.52, 0.06)))],
                 [(291, HA), (340, HA)], fstop=2.2, shake=0.02, focus=A["head"])),
    # 5: wide blast, looking up at the beam and the sky ring
    (341, camera("S5", 22, [(341, (14, -42, 3)), (420, (12, -36, 3.5))],
                 [(341, (0, -5, 30)), (420, (0, -5, 45))], shake=0.15)),
    # 6: aftermath – B staring at the floating helmet
    (421, camera("S6", 32, [(421, Vector((3.4, BOAT_Y + 1.4, 1.1))), (N, Vector((2.8, BOAT_Y + 1.0, 0.95)))],
                 [(421, (FH + HB) / 2), (N, (FH * 0.55 + HB * 0.45))], fstop=4.0, focus=fh_root)),
]
for f, c in shots:
    m = sc.timeline_markers.new(c.name, frame=f)
    m.camera = c
sc.camera = shots[0][1]
sc.view_settings.exposure = -0.15

if ONLY is not None:
    sc.frame_set(ONLY)
    for f, c in shots:
        if f <= ONLY:
            sc.camera = c
    sc.render.filepath = OUT + f"/p2_{ONLY:03d}.png"
    bpy.ops.render.render(write_still=True)
else:
    if os.environ.get("FRAMES"):  # e.g. FRAMES=1-240 to split the render across processes
        sc.frame_start, sc.frame_end = map(int, os.environ["FRAMES"].split("-"))
    # several processes can share one range: each skips frames another has started
    sc.render.use_placeholder = True
    sc.render.use_overwrite = False
    bpy.ops.render.render(animation=True)
