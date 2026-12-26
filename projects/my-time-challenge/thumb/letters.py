#!/usr/bin/env python3
"""The three 3D labels of the thumbnail (Blender Cycles, transparent picture, 1 unit = 100 px of a 1920 x 1080 frame). Usage: letters.py out.png [--w 1920] [--s 64] [--row]"""
import argparse, json, math, os
import bpy
from mathutils import Matrix
HERE = os.path.dirname(os.path.abspath(__file__)); P = argparse.ArgumentParser(); P.add_argument("out"); P.add_argument("--w", type=int, default=1920); P.add_argument("--s", type=int, default=64); P.add_argument("--t", type=int, default=4); A = P.parse_args(); TJ = json.load(open(os.path.join(HERE, "..", "build", "t3", "title.json"))); D = math.pi / 180
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; lin = lambda v: v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4; hx = lambda h: (*[lin((h >> k & 255) / 255) for k in (16, 8, 0)], 1)


def shape(name, rings, size, extrude, bevel, m, M):
    c = bpy.data.curves.new(name, "CURVE"); c.dimensions = "2D"; c.fill_mode = "BOTH"; c.extrude = extrude; c.bevel_depth = bevel; c.bevel_resolution = 4
    for r in rings: p = c.splines.new("POLY"); p.points.add(len(r) - 1); p.points.foreach_set("co", [v for x, y in r for v in (x * size, y * size, 0, 1)]); p.use_cyclic_u = True
    c.materials.append(m); o = bpy.data.objects.new(name, c); sc.collection.objects.link(o); o.matrix_world = M; return o


def mat(name, stops=None, lo=0, hi=1, color=None, e=.2, rough=.3, side=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; b = t.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = rough; b.inputs["Coat Weight"].default_value = .6; b.inputs["Coat Roughness"].default_value = .08; b.inputs["Specular IOR Level"].default_value = .4
    if color: b.inputs["Base Color"].default_value = color; b.inputs["Emission Color"].default_value = color; b.inputs["Emission Strength"].default_value = e; return m
    N = lambda k: t.nodes.new(k); g, s, r, x = N("ShaderNodeTexCoord"), N("ShaderNodeSeparateXYZ"), N("ShaderNodeMapRange"), N("ShaderNodeValToRGB"); r.inputs["From Min"].default_value = lo; r.inputs["From Max"].default_value = hi; el = x.color_ramp.elements; el[0].color = stops[0][1]; el[0].position = stops[0][0]; el[1].color = stops[-1][1]; el[1].position = stops[-1][0]
    for p, c in stops[1:-1]: el.new(p).color = c
    L = t.links.new; L(g.outputs["Object"], s.inputs[0]); L(s.outputs["Y"], r.inputs[0]); L(r.outputs[0], x.inputs[0]); geo, sep, cm, mx = N("ShaderNodeTexCoord"), N("ShaderNodeSeparateXYZ"), N("ShaderNodeMath"), N("ShaderNodeMix"); cm.operation = "GREATER_THAN"; cm.inputs[1].default_value = .5; mx.data_type = "RGBA"
    L(geo.outputs["Normal"], sep.inputs[0]); L(sep.outputs["Z"], cm.inputs[0]); L(cm.outputs[0], mx.inputs[0]); mx.inputs[6].default_value = side; L(x.outputs[0], mx.inputs[7]); L(mx.outputs[2], b.inputs["Base Color"]); L(mx.outputs[2], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = e; return m


def label(key, px, py, k, stops, side, tilt=0, turn=0, dark=0x0b0820, white=0xffffff, nose=-16):
    T = TJ[key]; x0, y0, x1, y1 = T["box"]; M = Matrix.Translation(((px - 960) / 100, (540 - py) / 100, 0)) @ Matrix.Rotation(tilt * D, 4, "Z") @ Matrix.Rotation(turn * D, 4, "Y") @ Matrix.Rotation(nose * D, 4, "X"); fm = mat("f" + key, stops, y0 * k, y1 * k, side=hx(side), e=.32)
    for l in T["letters"]: shape("l", l, k, .16 * k, .014 * k, fm, M @ Matrix.Translation((0, 0, .16 * k)))
    shape("line", T["line"], k, .15 * k, .02 * k, mat("d" + key, color=hx(dark), e=0, rough=.45), M @ Matrix.Translation((0, 0, -.02 * k))); shape("rim", T["glow"], k, .05 * k, .01 * k, mat("w" + key, color=hx(white), e=.55), M @ Matrix.Translation((0, 0, -.24 * k)))


label("m10", 226, 838, 1.86, [(0, hx(0x39b800)), (.5, hx(0x86ea12)), (1, hx(0xe9ff5c))], 0x1c6a00, 4, 7)
label("m30", 690, 838, 1.86, [(0, hx(0xff3d00)), (.5, hx(0xff8a12)), (1, hx(0xffd23a))], 0x9a2400, -3, 2)
label("h1", 1432, 912, 2.24, [(0, hx(0xffa200)), (.42, hx(0xffd21a)), (1, hx(0xfffbb0))], 0xb35a00, 2.5, -5)
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.62, .72, 1, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .55
for loc, e, size, col in (((-9, 9, 10), 1500, 5, (1, .95, .85)), ((12, 6, 8), 700, 6, (1, .75, .95)), ((0, -10, 9), 260, 9, (.8, .85, 1))): l = bpy.data.lights.new("a", "AREA"); l.energy = e; l.size = size; l.color = col; o = bpy.data.objects.new("a", l); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = (-o.location).to_track_quat("-Z", "Y").to_euler()
c = bpy.data.cameras.new("c"); o = bpy.data.objects.new("c", c); sc.collection.objects.link(o); sc.camera = o; o.location = (0, 0, 60); c.sensor_width = 36; c.lens = 36 * 60 / 19.2; c.clip_end = 200
r = sc.render; r.engine = "CYCLES"; sc.cycles.device = "CPU"; r.threads_mode = "FIXED"; r.threads = A.t; sc.cycles.samples = A.s; sc.cycles.use_denoising = True; r.film_transparent = True; r.image_settings.color_mode = "RGBA"; r.resolution_x = A.w; r.resolution_y = A.w * 9 // 16; sc.view_settings.view_transform = "Standard"; r.filepath = os.path.abspath(A.out); bpy.ops.render.render(write_still=True)
