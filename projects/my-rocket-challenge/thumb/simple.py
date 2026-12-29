"""Simple thumbnail: one square per round, one car per square, one plain colour behind it.
   python simple.py 10|30|60 <out.png> [width] [samples]"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); WHICH, OUT_, W_, SM_ = int(sys.argv[1]), os.path.abspath(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 305, int(sys.argv[4]) if len(sys.argv) > 4 else 24
sys.argv0 = sys.argv[5:]; src = open(os.path.join(HERE, "scene.py")).read(); src = src[:src.index("# ---------------------------------------------------------------- world")].replace("os.path.abspath(__file__)", repr(os.path.join(HERE, "scene.py"))); sys.argv = ["scene.py", OUT_]; exec(compile(src, "scene", "exec"))
H_ = round(W_ * 1040 / 610); BG = {10: 0x2fa8ff, 30: 0xff9a14, 60: 0x6a1cff}[WHICH]


def studio(c, rough=.5, coat_=0):                         # floor and wall in one piece, no visible corner
    v, f, n = [], [], 24; prof = [(-30, 0), (5, 0)] + [(5 + 7 * math.sin(i / n * pi / 2), 7 - 7 * math.cos(i / n * pi / 2)) for i in range(1, n + 1)] + [(12, 40)]
    for y, z in prof: v += [(-40, y, z), (40, y, z)]
    f = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(prof) - 1)]; m = mat("studio", c, rough); nt = m.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Coat Roughness"].default_value = .08
    if coat_:                                             # the floor is a mirror, the wall is not
        ge, sp, mr = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeMapRange"); mr.inputs[1].default_value, mr.inputs[2].default_value, mr.inputs[3].default_value, mr.inputs[4].default_value = 1, 5, coat_, 0; nt.links.new(ge.outputs["Position"], sp.inputs[0]); nt.links.new(sp.outputs[1], mr.inputs[0]); nt.links.new(mr.outputs[0], b.inputs["Coat Weight"])
    return mesh("studio", v, f, m, True)


w = bpy.data.worlds.new("p"); sc.world = w; w.use_nodes = True; nt = w.node_tree; bgn = nt.nodes["Background"]
if WHICH == 10: bgn.inputs[0].default_value = (.75, .88, 1, 1); bgn.inputs[1].default_value = .55
else:                                                     # the painted world of that game shines on the car
    en = nt.nodes.new("ShaderNodeTexEnvironment"); en.image = bpy.data.images.load(os.path.join(ROOT, "r%d" % WHICH, "final", "sky.jpg")); nt.links.new(en.outputs[0], bgn.inputs[0]); bgn.inputs[1].default_value = .6 if WHICH == 30 else .8
studio(BG, .55 if WHICH < 60 else .35, 0 if WHICH < 60 else 1)
BP = Vector((-.66, -2.6, .44)); RZ = pi + .62; BALL = "ball" in sys.argv0


def put_ball(b, r, at, rx=.5, rz=.4): b.matrix_world = Matrix.Translation(at) @ Matrix.Rotation(rx, 4, "X") @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Scale(r, 4)
if WHICH == 10:
    car10(frame((0, 0, 0), RZ))
    if BALL:                                              # few flat triangles in two colours, like in the first game
        import bmesh; bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1); me = bpy.data.meshes.new("b"); bm.to_mesh(me); bm.free(); b = bpy.data.objects.new("b", me); sc.collection.objects.link(b); me.materials.append(mat("bw", 0xffffff, .6)); me.materials.append(mat("bo", 0xff7a1a, .6))
        for i, q in enumerate(me.polygons): q.material_index = (i // 4) % 2
        put_ball(b, .44, BP)
elif WHICH == 30:
    car30(0x7a2cff, frame((0, 0, 0), RZ, k=1.0))
    if BALL: b = B["soccer"](); b.data.materials[0] = mat("bp", 0xff6a2a, .35); b.data.materials[1] = mat("bw", 0xfff4e6, .35); b.data.materials[2] = neon(0xffa030, 3); put_ball(b, .44 / 1.85, BP)
else:
    if BALL: b = A["soccer"](); b.data.materials[0] = mat("ballp", 0x14172c, .2, .5); [b.data.materials.__setitem__(i, neon(MINT, 7)) for i, m in enumerate(b.data.materials) if m.name.startswith("neon")]; put_ball(b, .44 / 1.9, BP, .7, .3)
    MM = frame((0, 0, .0), RZ, k=1.0); car60("volt", 0x10e0ae, MM, (("duck", 1.56, -.22, 1.12), ("shades", 1.56, -.22, 1.12)))
light((-6, -8, 7), (0, 0, 1), (1, 1, 1), 1300, 5); light((7, -4, 5), (0, 0, 1), (1, .95, .9) if WHICH < 60 else (1, .3, .7), 700, 4); light((0, 3, 9), (0, 0, 1), (1, 1, 1), 700 if WHICH < 60 else 380, 6); light((0, 2, 8), (0, 12, 6), tuple(rgb(BG)), 900, 8)
c = bpy.data.cameras.new("c"); c.sensor_fit = "HORIZONTAL"; c.lens = 54; o = bpy.data.objects.new("c", c); o.location = (.20, -7.2, 1.85); o.rotation_euler = (Vector((.20, 0, 1.74)) - Vector(o.location)).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(o); sc.camera = o
A["cycles"](SM_, W_, H_, 6); sc.render.image_settings.file_format = "PNG"; sc.render.filepath = OUT_; bpy.ops.render.render(write_still=True); print("rendered", OUT_)
