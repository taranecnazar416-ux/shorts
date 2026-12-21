# Blender scene: "It wasn't a meteor" – 10 s, 24 fps, vertical.
# Run: blender -b -P tools/scene3d_monolith.py -- <sky.hdr> <out_dir> [res_x res_y samples] [frame]
import bpy, sys, math, numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
HDR, OUT = argv[0], argv[1]
RX, RY, SPP = (int(argv[2]), int(argv[3]), int(argv[4])) if len(argv) >= 5 else (720, 1280, 32)
ONLY = int(argv[5]) if len(argv) >= 6 else None

FPS, N = 24, 240
IMPACT = Vector((0, 95, 0))
F_HIT, F_RISE0, F_RISE1 = 62, 140, 228

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = SPP
sc.cycles.use_denoising = True
sc.cycles.denoiser = "OPENIMAGEDENOISE"
sc.cycles.max_bounces = 6
sc.cycles.glossy_bounces = 3
sc.cycles.transmission_bounces = 6
sc.render.resolution_x, sc.render.resolution_y = RX, RY
sc.render.fps = FPS
sc.frame_start, sc.frame_end = 1, N
sc.render.use_motion_blur = True
sc.render.motion_blur_shutter = 0.6
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Punchy"
sc.view_settings.exposure = 0.45
sc.render.image_settings.file_format = "PNG"
sc.render.filepath = OUT + "/f_"


# ---------- world: physical sunset sky (Nishita) + low sun ----------
SUN_EL, SUN_AZ = math.radians(2.5), math.radians(14)  # azimuth: 0 = straight ahead (+Y)
world = bpy.data.worlds.new("W")
sc.world = world
world.use_nodes = True
nt = world.node_tree
nt.nodes.clear()
sky = nt.nodes.new("ShaderNodeTexSky")
sky.sky_type = "NISHITA"
sky.sun_elevation = SUN_EL
sky.sun_rotation = SUN_AZ
sky.air_density = 1.4
sky.dust_density = 4.0
sky.ozone_density = 1.5
sky.sun_size = math.radians(1.2)
bg = nt.nodes.new("ShaderNodeBackground")
bg.inputs["Strength"].default_value = 0.22
wo = nt.nodes.new("ShaderNodeOutputWorld")
nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
nt.links.new(bg.outputs["Background"], wo.inputs["Surface"])

# cloud layer: big plane high up, noise alpha, warm light from below
bpy.ops.mesh.primitive_plane_add(size=30000, location=(0, 0, 1400))
clouds = bpy.context.object
clm = bpy.data.materials.new("Clouds")
clm.use_nodes = True
t = clm.node_tree
t.nodes.clear()
o = t.nodes.new("ShaderNodeOutputMaterial")
tcn = t.nodes.new("ShaderNodeTexCoord")
mpn = t.nodes.new("ShaderNodeMapping")
mpn.inputs["Scale"].default_value = (0.0006, 0.0028, 1)
nz = t.nodes.new("ShaderNodeTexNoise")
nz.inputs["Scale"].default_value = 1.6
nz.inputs["Detail"].default_value = 12
nz.inputs["Roughness"].default_value = 0.62
nz.inputs["Distortion"].default_value = 0.4
mr = t.nodes.new("ShaderNodeMapRange")
mr.inputs["From Min"].default_value = 0.5
mr.inputs["From Max"].default_value = 0.75
cr_ramp = t.nodes.new("ShaderNodeValToRGB")
cr_ramp.color_ramp.elements[0].color = (1.0, 0.42, 0.12, 1)
cr_ramp.color_ramp.elements[1].color = (0.16, 0.05, 0.12, 1)
cr_ramp.color_ramp.elements[1].position = 0.7
em = t.nodes.new("ShaderNodeEmission")
em.inputs["Strength"].default_value = 2.4
tr = t.nodes.new("ShaderNodeBsdfTransparent")
mx = t.nodes.new("ShaderNodeMixShader")
t.links.new(tcn.outputs["Object"], mpn.inputs["Vector"])
t.links.new(mpn.outputs["Vector"], nz.inputs["Vector"])
t.links.new(nz.outputs["Fac"], mr.inputs["Value"])
t.links.new(mr.outputs[0], cr_ramp.inputs[0])
t.links.new(cr_ramp.outputs["Color"], em.inputs["Color"])
# fade clouds out toward the horizon so the sunset glow stays clear
gl = t.nodes.new("ShaderNodeVectorMath"); gl.operation = "LENGTH"
t.links.new(tcn.outputs["Object"], gl.inputs[0])
gf = t.nodes.new("ShaderNodeMapRange")
gf.inputs["From Min"].default_value = 4000
gf.inputs["From Max"].default_value = 9000
gf.inputs["To Min"].default_value = 1.0
gf.inputs["To Max"].default_value = 0.0
t.links.new(gl.outputs["Value"], gf.inputs["Value"])
cm2 = t.nodes.new("ShaderNodeMath"); cm2.operation = "MULTIPLY"
t.links.new(mr.outputs[0], cm2.inputs[0]); t.links.new(gf.outputs[0], cm2.inputs[1])
t.links.new(cm2.outputs[0], mx.inputs["Fac"])
t.links.new(tr.outputs[0], mx.inputs[1])
t.links.new(em.outputs[0], mx.inputs[2])
t.links.new(mx.outputs[0], o.inputs[0])
clm.blend_method = "BLEND"
clouds.data.materials.append(clm)
clouds.visible_shadow = False

bpy.ops.object.light_add(type="SUN", location=(0, 0, 50))
sun = bpy.context.object
d = Vector((math.sin(SUN_AZ) * math.cos(SUN_EL), math.cos(SUN_AZ) * math.cos(SUN_EL), math.sin(SUN_EL)))
sun.rotation_mode = "QUATERNION"
sun.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d)
sun.data.color = (1.0, 0.45, 0.18)
sun.data.energy = 2.5
sun.data.angle = math.radians(1.5)

# ---------- impact locator + water glow driver ----------
bpy.ops.object.empty_add(location=IMPACT)
hit = bpy.context.object
hit.name = "Hit"
# custom props animate the glow: radius of the light front and brightness
hit["front"] = 0.0
hit["glow"] = 0.0
for f, fr, gl in [(1, 0, 0), (F_HIT - 1, 0, 0), (F_HIT, 2, 40), (F_HIT + 6, 18, 16),
                  (F_RISE0, 60, 7), (F_RISE1, 95, 10), (N, 105, 11)]:
    hit["front"], hit["glow"] = fr, gl
    hit.keyframe_insert('["front"]', frame=f)
    hit.keyframe_insert('["glow"]', frame=f)


def water_material():
    m = bpy.data.materials.new("Water")
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    out = t.nodes.new("ShaderNodeOutputMaterial")
    bsdf = t.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.004, 0.02, 0.03, 1)
    bsdf.inputs["Roughness"].default_value = 0.04
    bsdf.inputs["IOR"].default_value = 1.333
    bsdf.inputs["Emission Color"].default_value = (0.05, 0.85, 1.0, 1)
    # distance to impact point
    geo = t.nodes.new("ShaderNodeNewGeometry")
    vsub = t.nodes.new("ShaderNodeVectorMath"); vsub.operation = "SUBTRACT"
    vsub.inputs[1].default_value = IMPACT
    vlen = t.nodes.new("ShaderNodeVectorMath"); vlen.operation = "LENGTH"
    t.links.new(geo.outputs["Position"], vsub.inputs[0])
    t.links.new(vsub.outputs[0], vlen.inputs[0])
    d = vlen.outputs["Value"]

    # hit object's props are read through a driver on value nodes instead (object attrs are per-object)
    front = t.nodes.new("ShaderNodeValue"); front.name = "front"
    glow = t.nodes.new("ShaderNodeValue"); glow.name = "glow"
    for node, prop in [(front, "front"), (glow, "glow")]:
        fc = node.outputs[0].driver_add("default_value")
        var = fc.driver.variables.new()
        var.targets[0].id = hit
        var.targets[0].data_path = f'["{prop}"]'
        fc.driver.expression = var.name

    def math_node(op, a, b=None):
        n = t.nodes.new("ShaderNodeMath"); n.operation = op
        for i, v in enumerate([a, b]):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                t.links.new(v, n.inputs[i])
        return n.outputs[0]

    # inside the light front: smooth mask
    inside = math_node("SUBTRACT", front.outputs[0], d)
    inside = math_node("MULTIPLY", inside, 0.08)
    inside = math_node("MINIMUM", math_node("MAXIMUM", inside, 0.0), 1.0)
    # rings moving outward: sin(d*0.35 - t*speed)
    tval = t.nodes.new("ShaderNodeValue"); tval.name = "time"
    fc = tval.outputs[0].driver_add("default_value")
    fc.driver.expression = "frame/24"
    ring = math_node("MULTIPLY", d, 0.32)
    ring = math_node("SUBTRACT", ring, math_node("MULTIPLY", tval.outputs[0], 9.0))
    ring = math_node("SINE", ring)
    ring = math_node("POWER", math_node("MAXIMUM", ring, 0.0), 14.0)
    ring = math_node("ADD", math_node("MULTIPLY", ring, 0.92), 0.04)
    # falloff from center
    fall = math_node("EXPONENT", math_node("MULTIPLY", d, -0.03))
    # bright edge right at the front
    edge = math_node("ABSOLUTE", math_node("SUBTRACT", d, front.outputs[0]))
    edge = math_node("EXPONENT", math_node("MULTIPLY", edge, -0.25))
    mask = math_node("ADD", math_node("MULTIPLY", math_node("MULTIPLY", inside, ring), fall),
                     math_node("MULTIPLY", math_node("MULTIPLY", edge, fall), 0.8))
    # only troughs/flat water glow from below (facing: brighter on slopes facing camera = fresnel inverse)
    lw = t.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.4
    facing = math_node("SUBTRACT", 1.0, lw.outputs["Fresnel"])
    mask = math_node("MULTIPLY", mask, math_node("ADD", math_node("MULTIPLY", facing, 0.7), 0.3))
    strength = math_node("MULTIPLY", mask, glow.outputs[0])
    t.links.new(strength, bsdf.inputs["Emission Strength"])
    t.links.new(bsdf.outputs[0], out.inputs[0])
    return m


water = water_material()

# ---------- ocean ----------
bpy.ops.mesh.primitive_plane_add(size=2, location=(0, 0, 0))
ocean = bpy.context.object
mod = ocean.modifiers.new("Ocean", "OCEAN")
mod.geometry_mode = "GENERATE"
mod.resolution = 12
mod.spatial_size = 70
mod.size = 1.0
mod.repeat_x = 10
mod.repeat_y = 10
mod.wave_scale = 1.5
mod.choppiness = 1.3
mod.wind_velocity = 14
mod.wave_alignment = 0.3
mod.wave_direction = math.radians(250)
mod.damping = 0.4
mod.use_normals = True
mod.time = 0
mod.keyframe_insert("time", frame=1)
mod.time = N / FPS
mod.keyframe_insert("time", frame=N)
for fc in ocean.animation_data.action.fcurves:
    for k in fc.keyframe_points:
        k.interpolation = "LINEAR"
ocean.location = (-350, -60, 0)  # grid grows toward +x,+y from here
ocean.data.materials.append(water)
bpy.ops.object.shade_smooth()

# far flat sea to the horizon
bpy.ops.mesh.primitive_plane_add(size=20000, location=(0, 0, -2.0))
far = bpy.context.object
fm = bpy.data.materials.new("FarWater")
fm.use_nodes = True
ft = fm.node_tree
fb = ft.nodes["Principled BSDF"]
fb.inputs["Base Color"].default_value = (0.004, 0.02, 0.03, 1)
fb.inputs["Roughness"].default_value = 0.08
fb.inputs["IOR"].default_value = 1.333
fn = ft.nodes.new("ShaderNodeTexNoise")
fn.inputs["Scale"].default_value = 0.08
fn.inputs["Detail"].default_value = 10
fbump = ft.nodes.new("ShaderNodeBump")
fbump.inputs["Strength"].default_value = 0.35
ft.links.new(fn.outputs["Fac"], fbump.inputs["Height"])
ft.links.new(fbump.outputs["Normal"], fb.inputs["Normal"])
far.data.materials.append(fm)

# ---------- meteor ----------
def emit_mat(name, color, strength):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    e = t.nodes.new("ShaderNodeEmission")
    e.inputs["Color"].default_value = (*color, 1)
    e.inputs["Strength"].default_value = strength
    o = t.nodes.new("ShaderNodeOutputMaterial")
    t.links.new(e.outputs[0], o.inputs[0])
    return m, e


start = IMPACT + Vector((-70, 60, 95))
bpy.ops.mesh.primitive_uv_sphere_add(radius=2.4, location=start)
met = bpy.context.object
met_m, met_e = emit_mat("Meteor", (1.0, 0.35, 0.08), 35)
met.data.materials.append(met_m)
bpy.ops.object.shade_smooth()
# tail: a long cone pointing back along the path
bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=2.6, radius2=0.0, depth=60, location=(0, 0, 30))
tail = bpy.context.object
tail_m = bpy.data.materials.new("Tail")
tail_m.use_nodes = True
tn = tail_m.node_tree
tn.nodes.clear()
tco = tn.nodes.new("ShaderNodeTexCoord")
sep = tn.nodes.new("ShaderNodeSeparateXYZ")
ramp = tn.nodes.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].color = (1.0, 0.85, 0.5, 1)
ramp.color_ramp.elements[1].color = (0.6, 0.12, 0.02, 1)
ramp.color_ramp.elements[1].position = 0.9
em = tn.nodes.new("ShaderNodeEmission")
tr = tn.nodes.new("ShaderNodeBsdfTransparent")
mix = tn.nodes.new("ShaderNodeMixShader")
mo = tn.nodes.new("ShaderNodeOutputMaterial")
inv = tn.nodes.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0
stren = tn.nodes.new("ShaderNodeMath"); stren.operation = "MULTIPLY"; stren.inputs[1].default_value = 14
tn.links.new(tco.outputs["Generated"], sep.inputs[0])
tn.links.new(sep.outputs["Z"], ramp.inputs[0])
tn.links.new(ramp.outputs["Color"], em.inputs["Color"])
tn.links.new(sep.outputs["Z"], inv.inputs[1])
tn.links.new(inv.outputs[0], stren.inputs[0])
tn.links.new(stren.outputs[0], em.inputs["Strength"])
fadep = tn.nodes.new("ShaderNodeMath"); fadep.operation = "POWER"; fadep.inputs[1].default_value = 0.6
tn.links.new(inv.outputs[0], fadep.inputs[0])
tn.links.new(fadep.outputs[0], mix.inputs["Fac"])
tn.links.new(tr.outputs[0], mix.inputs[1])
tn.links.new(em.outputs[0], mix.inputs[2])
tn.links.new(mix.outputs[0], mo.inputs[0])
tail_m.blend_method = "BLEND"
tail.data.materials.append(tail_m)
# put tail origin at its tip (the head end) and aim it back up the path
bpy.context.scene.cursor.location = (0, 0, 0)
tail.location = (0, 0, 0)
tail.data.transform(__import__("mathutils").Matrix.Translation((0, 0, 30)))
tail.parent = met
back = (start - IMPACT).normalized()
tail.rotation_mode = "QUATERNION"
tail.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(back)
tail.location = (0, 0, 0)

met.location = start
met.keyframe_insert("location", frame=1)
met.location = IMPACT + Vector((0, 0, -1))
met.keyframe_insert("location", frame=F_HIT)
for fc in met.animation_data.action.fcurves:
    for k in fc.keyframe_points:
        k.interpolation = "QUAD"
        k.easing = "EASE_IN"
met.hide_render = False
met.keyframe_insert("hide_render", frame=F_HIT)
met.hide_render = True
met.keyframe_insert("hide_render", frame=F_HIT + 1)
met.keyframe_insert("hide_render", frame=N)
tail.hide_render = False
tail.keyframe_insert("hide_render", frame=F_HIT)
tail.hide_render = True
tail.keyframe_insert("hide_render", frame=F_HIT + 1)

# meteor light that travels with it
bpy.ops.object.light_add(type="POINT", location=(0, 0, 0))
ml = bpy.context.object
ml.parent = met
ml.data.color = (1.0, 0.6, 0.25)
ml.visible_camera = False
ml.visible_glossy = False
ml.data.shadow_soft_size = 2
ml.data.energy = 3e5
ml.data.keyframe_insert("energy", frame=F_HIT)
ml.data.energy = 0
ml.data.keyframe_insert("energy", frame=F_HIT + 1)

# impact flash
bpy.ops.object.light_add(type="POINT", location=IMPACT + Vector((0, 0, 6)))
flash = bpy.context.object
flash.visible_camera = False
flash.visible_glossy = False
flash.data.shadow_soft_size = 8
flash.data.color = (0.75, 0.95, 1.0)
for f, e in [(F_HIT - 1, 0), (F_HIT, 6e7), (F_HIT + 3, 2.5e7), (F_HIT + 18, 2e6), (F_HIT + 40, 3e5), (N, 2e5)]:
    flash.data.energy = e
    flash.data.keyframe_insert("energy", frame=f)

# ---------- the monolith (crystal) ----------
bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=7, depth=60, location=(0, 0, 0))
cr = bpy.context.object
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.object.mode_set(mode="OBJECT")
for v in cr.data.vertices:  # sharpen top into a point, slight twist taper
    if v.co.z > 0:
        v.co.x *= 0.05
        v.co.y *= 0.05
        v.co.z += 14
bev = cr.modifiers.new("b", "BEVEL"); bev.width = 0.25; bev.segments = 2
cm = bpy.data.materials.new("Crystal")
cm.use_nodes = True
ct = cm.node_tree
ct.nodes.clear()
co = ct.nodes.new("ShaderNodeOutputMaterial")
p = ct.nodes.new("ShaderNodeBsdfPrincipled")
p.inputs["Base Color"].default_value = (0.02, 0.03, 0.06, 1)
p.inputs["Metallic"].default_value = 0.6
p.inputs["Roughness"].default_value = 0.12
p.inputs["Coat Weight"].default_value = 1.0
p.inputs["Emission Color"].default_value = (0.1, 0.9, 1.0, 1)
tcc = ct.nodes.new("ShaderNodeTexCoord")
vor = ct.nodes.new("ShaderNodeTexVoronoi")
vor.feature = "DISTANCE_TO_EDGE"
vor.inputs["Scale"].default_value = 0.22
ct.links.new(tcc.outputs["Object"], vor.inputs["Vector"])
vr = ct.nodes.new("ShaderNodeMapRange")
vr.inputs["From Min"].default_value = 0.0
vr.inputs["From Max"].default_value = 0.012
vr.inputs["To Min"].default_value = 1.0
vr.inputs["To Max"].default_value = 0.0
vr.clamp = True
ct.links.new(vor.outputs["Distance"], vr.inputs["Value"])
# pulse: veins brighten over time
pulse = ct.nodes.new("ShaderNodeValue")
fc = pulse.outputs[0].driver_add("default_value")
fc.driver.expression = f"max(0,min(1,(frame-{F_RISE0})/40))*(28+10*sin(frame*0.5))"
vm = ct.nodes.new("ShaderNodeMath"); vm.operation = "MULTIPLY"
ct.links.new(pulse.outputs[0], vm.inputs[1])
# energy bands scrolling up the spire
bands = ct.nodes.new("ShaderNodeTexWave")
bands.wave_type = "BANDS"
bands.bands_direction = "Z"
bands.wave_profile = "SAW"
bands.inputs["Scale"].default_value = 0.035
bands.inputs["Distortion"].default_value = 1.5
bands.inputs["Detail"].default_value = 3
ph = bands.inputs["Phase Offset"].driver_add("default_value")
ph.driver.expression = "-frame*0.35"
ct.links.new(tcc.outputs["Object"], bands.inputs["Vector"])
bp = ct.nodes.new("ShaderNodeMath"); bp.operation = "POWER"; bp.inputs[1].default_value = 40
ct.links.new(bands.outputs["Fac"], bp.inputs[0])
# glowing rim
fr = ct.nodes.new("ShaderNodeLayerWeight"); fr.inputs["Blend"].default_value = 0.25
rp = ct.nodes.new("ShaderNodeMath"); rp.operation = "POWER"; rp.inputs[1].default_value = 3
ct.links.new(fr.outputs["Facing"], rp.inputs[0])
add1 = ct.nodes.new("ShaderNodeMath"); add1.operation = "ADD"
ct.links.new(vr.outputs[0], add1.inputs[0])
ct.links.new(bp.outputs[0], add1.inputs[1])
add2 = ct.nodes.new("ShaderNodeMath"); add2.operation = "MULTIPLY_ADD"
ct.links.new(rp.outputs[0], add2.inputs[0]); add2.inputs[1].default_value = 0.1
ct.links.new(add1.outputs[0], add2.inputs[2])
ct.links.new(add2.outputs[0], vm.inputs[0])
ct.links.new(vm.outputs[0], p.inputs["Emission Strength"])
ct.links.new(p.outputs[0], co.inputs[0])
cr.data.materials.append(cm)
cr.rotation_euler = (math.radians(4), math.radians(-3), math.radians(20))
cr.location = IMPACT + Vector((0, 0, -80))
cr.keyframe_insert("location", frame=F_RISE0)
cr.location = IMPACT + Vector((0, 0, 14))
cr.keyframe_insert("location", frame=F_RISE1)
cr.location = IMPACT + Vector((0, 0, 16))
cr.keyframe_insert("location", frame=N)

# cyan light rising with the crystal tip
bpy.ops.object.light_add(type="POINT", location=(0, 0, 50))
cl = bpy.context.object
cl.parent = cr
cl.data.color = (0.2, 0.9, 1.0)
cl.visible_camera = False
cl.visible_glossy = False
cl.data.shadow_soft_size = 4
cl.data.energy = 0
cl.data.keyframe_insert("energy", frame=F_RISE0 + 20)
cl.data.energy = 4e6
cl.data.keyframe_insert("energy", frame=F_RISE1)

# ---------- camera ----------
bpy.ops.object.camera_add(location=(0, 0, 2.2))
cam = bpy.context.object
sc.camera = cam
cam.data.lens = 24
cam.data.clip_end = 60000
cam.data.sensor_width = 36
bpy.ops.object.empty_add(location=(0, 200, 8))
tgt = bpy.context.object
trk = cam.constraints.new("TRACK_TO")
trk.target = tgt
trk.track_axis = "TRACK_NEGATIVE_Z"
trk.up_axis = "UP_Y"
for f, loc in [(1, (0, -10, 9)), (F_HIT, (0, 2, 8)), (F_RISE0, (2, 16, 6.5)), (N, (4, 34, 5.5))]:
    cam.location = loc
    cam.keyframe_insert("location", frame=f)
for f, loc in [(1, IMPACT + Vector((-25, 20, 45))), (F_HIT - 8, IMPACT + Vector((0, 0, 6))),
               (F_HIT + 20, IMPACT + Vector((0, 0, 4))), (F_RISE0, IMPACT + Vector((0, 0, 6))),
               (F_RISE1, IMPACT + Vector((0, 0, 42))), (N, IMPACT + Vector((0, 0, 46)))]:
    tgt.location = loc
    tgt.keyframe_insert("location", frame=f)
# handheld feel + shake at impact
for i in range(3):
    fc = cam.animation_data.action.fcurves.find("location", index=i)
    n = fc.modifiers.new("NOISE")
    n.scale = 18
    n.strength = 0.12
    n.phase = i * 7
    n2 = fc.modifiers.new("NOISE")
    n2.scale = 1.5
    n2.strength = 0.9
    n2.phase = i * 3
    n2.use_restricted_range = True
    n2.frame_start, n2.frame_end = F_HIT, F_HIT + 22
    n2.blend_in, n2.blend_out = 1, 16

if ONLY is not None:
    sc.frame_set(ONLY)
    sc.render.filepath = OUT + f"/test_{ONLY:03d}.png"
    bpy.ops.render.render(write_still=True)
else:
    bpy.ops.render.render(animation=True)
