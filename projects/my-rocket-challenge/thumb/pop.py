"""Cars for the three cards, on a transparent background, so they can jump out of their card.
   python pop.py 10|30|60 car|ball <out.png> [width] [samples]"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); WHICH, LAYER, OUT_ = int(sys.argv[1]), sys.argv[2], os.path.abspath(sys.argv[3]); W_, SM_ = int(sys.argv[4]) if len(sys.argv) > 4 else 400, int(sys.argv[5]) if len(sys.argv) > 5 else 24
src = open(os.path.join(HERE, "scene.py")).read(); src = src[:src.index("# ---------------------------------------------------------------- world")].replace("os.path.abspath(__file__)", repr(os.path.join(HERE, "scene.py"))); sys.argv = ["scene.py", OUT_]; exec(compile(src, "scene", "exec"))
from bpy_extras.object_utils import world_to_camera_view
H_ = round(W_ * 1080 / 800); w = bpy.data.worlds.new("p"); sc.world = w; w.use_nodes = True; nt = w.node_tree; bgn = nt.nodes["Background"]; R2 = random.Random(3)
if WHICH == 10: bgn.inputs[0].default_value = (.72, .86, 1, 1); bgn.inputs[1].default_value = .7
else: en = nt.nodes.new("ShaderNodeTexEnvironment"); en.image = bpy.data.images.load(os.path.join(ROOT, "r%d" % WHICH, "final", "sky.jpg")); nt.links.new(en.outputs[0], bgn.inputs[0]); bgn.inputs[1].default_value = .75 if WHICH == 30 else 1.0


def put(b, r, at, rx=.5, rz=.4): b.matrix_world = Matrix.Translation(at) @ Matrix.Rotation(rx, 4, "X") @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Scale(r, 4)


def catcher(): f = mesh("floor", [(-30, -20, 0), (30, -20, 0), (30, 40, 0), (-30, 40, 0)], [(0, 1, 2, 3)], mat("fl", 0x4fae3a, .9)); f.is_shadow_catcher = True


EXH = []
if WHICH == 10:                                           # stands on the grass, and burns (it really did in the first test)
    M = frame((.05, 0, 0), pi + .62); BR, BP = .46, Vector((-1.08, -2.2, .46)); CAM, AIM, LENS, SH = (0, -8.6, 1.95), (0, 0, 1.2), 50, .02
    if LAYER == "car":
        car10(M); catcher(); red, org, yel, g1, g2 = neon(0xff2a08, 1.5), neon(0xff5a08, 1.7), neon(0xff9408, 1.9), mat("sm1", 0x30323c, .9), mat("sm2", 0x4a4d5a, .9)
        for i in range(60):                               # flames and smoke made of cubes
            u = R2.random(); a = R2.uniform(-.7, .7); s = R2.uniform(.30, .52) * (1 - .60 * u); m = yel if u < .34 else org if u < .80 else red; cube(0, (s, s, s), (0, 0, 0), m, M @ Matrix.Translation((a * 1.2 * (1 - .5 * u) + .32, -1.72 + R2.uniform(-.40, .50), .95 + u * 2.1)) @ Matrix.Rotation(R2.uniform(0, 3), 4, (R2.random(), R2.random(), 1)))
        for i in range(8): u = i / 7; s = .46 - .26 * abs(u - .35); cube(0, (s, s, s), (0, 0, 0), g1 if i % 2 else g2, M @ Matrix.Translation((R2.uniform(-.35, .35) - .5 * u, -1.85 - u * .9, 2.95 + 1.55 * u)) @ Matrix.Rotation(R2.uniform(0, 3), 4, (R2.random(), 1, R2.random())))
elif WHICH == 30:                                         # a jump with boost
    M = frame((-.12, 0, 0), pi + .70, .30, -.14, 1.0); BR, BP = .46, Vector((1.12, -2.0, 3.02)); CAM, AIM, LENS, SH = (0, -8.4, 2.25), (0, 0, 1.25), 49, -.10
    if LAYER == "car": car30(0x7a2cff, M)
    EXH = [M @ Vector((x, -2.35, .52)) for x in (-.3, .3)]; TAIL = M @ Vector((0, -4.6, .30))
else:                                                     # flies straight at you
    M = frame((-.52, 0, 0), pi + .60, .27, -.24, 1.0); BR, BP = .44, Vector((.84, -.9, 2.86)); CAM, AIM, LENS, SH = (0, -5.5, 2.15), (0, 0, 1.3), 40, -.165
    if LAYER == "car": car60("volt", 0x10e0ae, M, (("duck", 1.56, -.22, 1.15), ("shades", 1.56, -.22, 1.15)), steer=.42)
    EXH = [M @ Vector((x, -2.25, .62)) for x in (-.42, .42)]; TAIL = M @ Vector((0, -5.2, .35))
if LAYER == "ball":
    if WHICH == 10:
        import bmesh; bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1); me = bpy.data.meshes.new("b"); bm.to_mesh(me); bm.free(); b = bpy.data.objects.new("b", me); sc.collection.objects.link(b); me.materials.append(mat("bw", 0xffffff, .6)); me.materials.append(mat("bo", 0xff7a1a, .6))
        for i, q in enumerate(me.polygons): q.material_index = (i // 4) % 2
        put(b, BR, BP); catcher()
    elif WHICH == 30: b = B["soccer"](); b.data.materials[0] = mat("bp", 0xff6a2a, .35); b.data.materials[1] = mat("bw", 0xfff4e6, .35); b.data.materials[2] = neon(0xffa030, 3); put(b, BR / 1.85, BP)
    else: b = A["soccer"](); b.data.materials[0] = mat("ballp", 0x14172c, .2, .5); [b.data.materials.__setitem__(i, neon(MINT, 7)) for i, m in enumerate(b.data.materials) if m.name.startswith("neon")]; put(b, BR / 1.9, BP, .7, .3)
C_ = Vector((0, 0, 1)); rim = {10: (1, 1, 1), 30: (1, .62, .25), 60: (1, .2, .75)}[WHICH]; rim2 = {10: (1, 1, 1), 30: (1, .8, .5), 60: (.2, .9, 1)}[WHICH]
light(C_ + Vector((-5, -8, 5)), C_, (1, 1, 1), 1250 if WHICH < 60 else 950, 5 if WHICH < 60 else 9); light(C_ + Vector((6, 3.5, 3)), C_, rim, 1500, 3); light(C_ + Vector((-6, 3.5, 2.5)), C_, rim2, 1300, 3); light(C_ + Vector((0, 2, 7)), C_, (1, 1, 1), 500, 5); light(C_ + Vector((3, -6, -2.0)), C_, rim, 160 if WHICH > 10 else 0, 4)
c = bpy.data.cameras.new("c"); c.sensor_fit = "HORIZONTAL"; c.lens = LENS; c.shift_y = SH; o = bpy.data.objects.new("c", c); o.location = CAM; o.rotation_euler = (Vector(AIM) - Vector(CAM)).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(o); sc.camera = o
A["cycles"](SM_, W_, H_, 6); sc.render.film_transparent = True; sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"; bpy.context.view_layer.update()
pr = lambda v: (lambda q: [round(q.x, 4), round(1 - q.y, 4)])(world_to_camera_view(sc, o, v)); json.dump(dict(exh=[pr(v) for v in EXH], tail=pr(TAIL) if EXH else None, ball=pr(BP)), open(OUT_.replace(".png", ".json"), "w"))
sc.render.filepath = OUT_; bpy.ops.render.render(write_still=True); print("rendered", OUT_)
