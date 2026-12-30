"""Shots of the 'like = school burns' Short. Render: python shots.py TIMING.json OUTDIR [--shots a,b] [--step N] [--res 720] [--stills]
Every shot is a function(T, dur) that builds its scene and returns update(t) with t = seconds from the shot's start."""
import argparse, json, math, os, random, sys, time
import bpy
from mathutils import Vector
from kit import *

FPS = 30
ap = argparse.ArgumentParser(); ap.add_argument("timing"); ap.add_argument("out"); ap.add_argument("--shots"); ap.add_argument("--step", type=int, default=1)
ap.add_argument("--res", type=int, default=720); ap.add_argument("--spp", type=int, default=3); ap.add_argument("--part", default="0/1"); ap.add_argument("--stills", type=int, default=0)
A = ap.parse_args(); os.makedirs(A.out, exist_ok=True)
TM = json.load(open(A.timing)); LN = {l["id"]: l for l in TM["lines"]}
def W(l, i): return LN[l]["words"][i][0]
CUTS = [("hook", 0), ("sat", LN["sat"]["start"] - .06), ("elem", LN["elem"]["start"] - .08), ("middle", LN["middle"]["start"] - .08), ("sub", LN["sub"]["start"] - .08),
        ("launch", LN["space"]["start"] - .05), ("space", W("space", 6) - .08), ("party", LN["party"]["start"] - .1), ("bucket", LN["bucket"]["start"] - .08),
        ("steel", LN["steel"]["start"] - .1), ("one", LN["one"]["start"] - .08), ("news", LN["news"]["start"] - .08), ("house", LN["house"]["start"] - .06),
        ("boss", W("house", 6) - .08), ("nooo", LN["nooo"]["start"] - .05), ("last", LN["last"]["start"] - .08), ("thumb", LN["thumb"]["start"] - .06), ("END", TM["duration"])]
# KIDS[0] is the main character
KIDS = [dict(skin="#ffe3bd", shirt="#f7ecd9", pants="#3a4668", hair="#e3a02c", style="main", extra="s"), dict(skin="#8d5a34", shirt="#ffd21f", pants="#1f8f4d", hair="#1d1410"),
        dict(skin="#ffdcb4", shirt="#ff5fb0", pants="#6a3fc4", hair="#f0b429", style="long"), dict(skin="#e0a56e", shirt="#22b8e6", pants="#32343f", hair="#2a1a10", hat="cap"), dict(skin="#ffcf96", shirt="#58c93a", pants="#7a4a22", hair="#c4491a")]
def kid(i, loc, **k): return Char(loc, **{**KIDS[i], **k})
def principal(loc, **k): return Char(loc, **{**dict(skin="#ffd2a6", shirt="#3a3f58", pants="#2a2d3d", hair="#9a9aa4", extra="gm", face="panic"), **k})
def fly(th, tr, t, t0, a, b, d=1.0, spin=0, yaw=0):
    """thumb falls from a to b, landing at t0"""
    a, b = Vector(a), Vector(b); u = clamp((t - (t0 - d)) / d); p = a.lerp(b, u ** 1.7); th.location = p if t < t0 else (0, 0, -60)
    th.rotation_euler = (.15 * math.sin(t * 9), spin * (1 - u), yaw); tr.update(p, (a - b).normalized(), 13, 0 < u and t < t0)

# ---------------------------------------------------------------- shots
def hook(T, dur):
    cam = reset(); town(1); hit = W("hook", 9) - T - .1; s = School((0, 0, 0), "TOWN SCHOOL", t0=hit); th, tr = thumb(2.0), Trail(30, 2.4)
    ks = [kid(0, (-5.2, -16.5, 0), rot=math.pi - .4, face="shock"), kid(2, (5.4, -17.5, 0), rot=math.pi + .4, face="shock"), kid(1, (8.4, -15, 0), rot=math.pi + .5)]
    def up(t):
        fly(th, tr, t, hit, (1.5, -8, 25), (0, -3, 12), hit + .25, 0, .1 * math.sin(t * 3)); s.update(t)
        for i, k in enumerate(ks):
            if t < hit: k.pose((.1, .1), (math.pi * .8, .2) if i == 0 else (.1, .1), head=(-.35, 0, 0))
            else: k.jump(t, i * .3, .8)
        u = ease(t / hit); q = t - hit
        ks[0].root.rotation_euler.z = lerp(.25, math.pi - .4, ease((t - .75) / .45))      # meets the camera, then turns to look
        aim(cam, (lerp(-9, 0, u), lerp(-37, -42, u) + (ease(q / 1.4) * 3 if q > 0 else 0), lerp(3.5, 7, u)), (0, -2, lerp(12.5, 8.2, u)), lerp(58, 52, u), lerp(.07, 0, u), .55 * math.exp(-q * 3) if q > 0 else .05, t)
    return up
def sat(T, dur):
    cam = reset(); town(2, houses=True); s = School((0, 6, 0), "TOWN SCHOOL", t0=-3.2); k = kid(0, (2.1, -21.0, .1), rot=-.25, face="cool")
    c = empty((-2.35, -20.2, 0)); box((.35, .35, 5.2), (0, .15, 2.6), mat("#8a5a30"), c); box((5.2, .3, 3.1), (0, 0, 5), mat("#ffffff"), c, .08); box((4.9, .32, 2.8), (0, -.02, 5), mat("#e02c2c"), c, .06)
    text("CLOSED", 1.15, (0, -.24, 5.5), mat("#ffffff", emit=.3), c, maxw=4.3); text("IT'S SATURDAY", .62, (0, -.24, 4.35), mat("#ffe04a", emit=.4), c, maxw=4.3)
    st = box((.12, .12, 5.4), (0, -.3, -1.75), mat("#8a5a30"), k.arm[1], 0, org=(0, 0, -2.2)); ms = box((.55, .55, .7), (0, 0, -5.1), mat("#fff6e8", .8), st, .12)
    def up(t):
        s.update(t); k.pose((.2, .55), (1.75 + .08 * math.sin(t * 5), .1), head=(0, 0, .1 * math.sin(t * 4)), lean=(0, .04 * math.sin(t * 5), 0)); u = t / dur
        c.scale = (.84 * back(clamp(t / .3)),) * 3; aim(cam, (lerp(-1.2, .3, u), lerp(-40.5, -38.5, u), 4.6), (-.1, -15, lerp(5.3, 5.6, u)), 47)
    return up
def elem(T, dur):
    cam = reset(("#cdefff", "#3fa2ff")); town(3); hit = W("elem", 2) - T; s = School((0, 0, 0), "ELEMENTARY", "#ffb91f", roof="#d2542a", seed=8, t0=hit); th, tr = thumb(1.5), Trail(26, 2)
    def up(t):
        fly(th, tr, t, hit, (-9, -26, 30), (0, -2, 12), hit + .2, 0, .2); s.update(t); u = t / dur; q = t - hit
        aim(cam, (lerp(-24, -13, ease(u)), lerp(-33, -39, u), lerp(5, 9, u)), (0, -2, 8.8), 52, .05, .6 * math.exp(-q * 3) if q > 0 else 0, t)
    return up
def middle(T, dur):
    cam = reset(); town(4); h1 = W("middle", 2) - T; h2 = h1 + .42; s = School((0, 0, 0), "MIDDLE SCHOOL", "#2f7de0", roof="#23407f", seed=12, t0=h1); b2 = Boom((-5, -3, 8), h2, 9, 34, 77)
    a, b, tr, tr2 = thumb(1.4), thumb(1.4), Trail(24, 2), Trail(24, 2, 5)
    ks = [kid(0, (3.9, -18.5, .2), rot=math.pi + .35), kid(2, (-2.6, -18.5, .2), rot=math.pi - .35)]
    def up(t):
        fly(a, tr, t, h1, (14, -16, 40), (3, -2, 12), h1 + .3); fly(b, tr2, t, h2, (-20, -14, 40), (-5, -3, 9), h2 + .1, 0, .3); s.update(t); b2.update(t, 5000)
        for i, k in enumerate(ks): k.jump(t, i * .4) if t > h1 else k.idle(t, i)
        u = t / dur; q = t - (h2 if t > h2 else h1); aim(cam, (lerp(15, 7, u), lerp(-37, -34, u), lerp(20, 15, u)), (0, -3, 7.4), 54, -.05, .6 * math.exp(-q * 3) if q > 0 else 0, t)
    return up
def _high(t0=None, loc=(0, 0, 0)): return School(loc, "HIGH SCHOOL", "#8a43d6", roof="#4b2390", seed=16, t0=t0)
def _button(loc, sc=1.):
    e = empty(loc); e.scale = (sc,) * 3; box((13, 6, 1.2), (0, 0, .6), mat("#3a3c46"), e, .25); top = empty((0, 0, 1.2), e)
    box((12, 5, 1.7), (0, 0, .4), mat("#ff1f1f", .3), top, .4, seg=2); text("SUBSCRIBE", 1.9, (0, -.1, 1.29), mat("#ffffff", emit=.4), top, (0, 0, 0), maxw=10.6); return e, top
def sub(T, dur):
    cam = reset(); town(5, road=False, skip=lambda x, y: abs(x) < 9 and -20 < y < -9); s = _high(); e, top = _button((0, -14.5, 1.2), .92); e.rotation_euler.x = .62; hit = W("sub", 3) - T + .1
    th = thumb(1.35, "#ffcf96", "#f2b878"); em = [(x, y, .5) for x in range(-9, 10, 3) for y in (-6, 0)]; f = Fire(em, 70, 1.8, 3, 4, None, 1, 14, hit + .12)
    def up(t):
        u = clamp((t - hit + .55) / .55); d = clamp((t - hit) / .08); r = clamp((t - hit - .25) / .3); th.location = (1.2, -15.2, lerp(17, 6.0, u ** 2) - .8 * d + 14 * r * r); th.rotation_euler = (math.pi * .86, 0, 0)
        top.location.z = 1.2 - .75 * d * (1 - r * .6); q = t - hit; s.flagwave(t); f.update(t, ease(q * 3) if q > 0 else 0)
        j = .16 if q > 0 else 0; s.root.location = (j * math.sin(t * 70), 0, abs(j * math.sin(t * 55)))
        k = t / dur; aim(cam, (lerp(-5, -2, k), lerp(-45, -42, k), lerp(15, 13, k)), (0, -8, 6.0), 49, .03, .35 if q > 0 else 0, t)
    return up
def launch(T, dur):
    cam = reset(); town(5, road=False); s = _high(); em = [(x, y, -1) for x in range(-9, 10, 3) for y in (-3, 0, 3)]; f = Fire(em, 130, 3, -15, 4, s.root, 1.2, 0, -2); g = Fire([(x, y, 0) for x in range(-10, 11, 4) for y in (-6, 0, 4)], 40, 2.6, 5, 9, None, 4, 60, -1.5)
    ks = [kid(0, (-4.4, -21, 0), rot=math.pi - .3), kid(3, (4.6, -21.5, 0), rot=math.pi + .3)]
    def up(t):
        z = 1 + 3.5 * t + 26 * t * t; s.root.location = (.2 * math.sin(t * 60), 0, z); s.root.rotation_euler = (0, .05 * math.sin(t * 9), .1 * t); f.update(t); g.update(t, max(.0, 1 - t * .6)); s.flagwave(t)
        for i, k in enumerate(ks): k.pose((.2, .4), (2.6, .2), head=(-.2 - .35 * clamp(t), 0, 0))
        aim(cam, (0, -40, 3.2), (0, 0, 8 + min(z, 60) * .82), 56, 0, .45 * math.exp(-t * .8), t)
    return up
def voxel_ball(loc, R, n, colf, em=0):
    bm = {}; st = 2 * R / n; h = st * .985; V, F, M = [], [], []; pal = []
    for x in range(n):
        for y in range(n):
            for z in range(n):
                p = Vector(((x + .5) * st - R, (y + .5) * st - R, (z + .5) * st - R)); 
                if not R * .78 < p.length < R: continue
                c = colf(p / R); 
                if c not in pal: pal.append(c)
                b = len(V); V += [(p.x + a * h / 2, p.y + q * h / 2, p.z + w * h / 2) for a in (-1, 1) for q in (-1, 1) for w in (-1, 1)]
                F += [tuple(b + i for i in f) for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))]; M += [pal.index(c)] * 6
    me = D.meshes.new("ball"); me.from_pydata(V, [], F)
    for c in pal: me.materials.append(mat(c, .7, emit=em))
    me.polygons.foreach_set("material_index", M); o = link(D.objects.new("ball", me)); o.location = loc; return o
def space(T, dur):
    cam = reset(("#0a0b22", "#05050f"), (4.2, "#ffffff", (.9, -.3, -.4)), .6); r = random.Random(4); s = _high(0); s.root.scale = (.62,) * 3
    s.fire.t0 = -3; s.boom.t0 = -50; 
    for i in range(170): o = box((1, 1, 1), (r.uniform(-120, 120), 150, r.uniform(-150, 170)), mat("#ffffff", emit=2.5), None, 0); o.scale = (r.uniform(.4, 1.3),) * 3
    earth = voxel_ball((-9, 30, -34), 26, 22, lambda p: "#ffffff" if abs(p.z) > .86 else ("#3fbf4a" if math.sin(p.x * 7 + p.y * 5 + 1) + math.sin(p.z * 9 + p.x * 4) + math.sin(p.y * 8 - p.x * 6) > .3 else "#1f7be8"))
    moon = voxel_ball((12, 40, 32), 8, 12, lambda p: "#b9bcc8" if (int(p.x * 5) * 7 + int(p.z * 5) * 3) % 4 else "#8f93a3")
    astro = Char((4.6, -12, 9), rot=-.5, skin="#ffcf96", shirt="#f2f4f8", pants="#e4e7ee", face="shock", style="none", scale=.8); box((1.9, 1.8, 1.9), (0, .28, .7), mat("#ffffff"), astro.neck, .3)
    def up(t):
        s.fire.update(t); s.flagwave(t); s.root.location = (-1.5 + 1.6 * t, 0, 1 + 2 * t); s.root.rotation_euler = (.25 + .25 * t, -.35 + .45 * t, .4 + .35 * t); earth.rotation_euler.z = t * .25
        astro.pose((1.2, .8), (2.6, .5 + .3 * math.sin(t * 12)), .3, -.3); astro.root.rotation_euler = (.1, .5 * math.sin(t * 1.4) - .3, -.5); astro.root.location.z = 9 - t * .8
        aim(cam, (0, -44 + 3 * t, 4), (0, 0, 3.5), 54, .06 * t, .1, t)
    return up
def party(T, dur):
    cam = reset(); town(6); s = School((0, 16, 0), "SCHOOL", t0=-4); r = random.Random(3); ks = [kid(1, (-4.8, -10, 0), rot=.15), kid(0, (0, -13.4, 0)), kid(2, (4.8, -10, 0), rot=-.15), kid(3, (-2.6, -5.5, 0)), kid(4, (3, -5.5, 0))]; P = []
    for i in range(70):
        pap = i % 2; c = "#ffffff" if pap else r.choice(["#ff3b30", "#ffd21f", "#22b8e6", "#58c93a", "#ff5fb0"]); o = box((1.05, .05, 1.35) if pap else (.4, .06, .4), (0, 0, 0), mat(c, .7, emit=.1), None, 0); P.append((o, r.uniform(-9, 9), r.uniform(-15, 0), r.random(), r.uniform(.25, .5), r.uniform(-4, 4)))
    tk = LN["kid1"]["start"] - T
    def up(t):
        s.update(t)
        for i, k in enumerate(ks): k.jump(t, i * .27, 1.7 if i % 2 else 1.3)
        ks[1].face(("talk" if int(t * 11) % 2 else "happy") if t > tk else "happy")
        for o, x, y, ph, sp, rt in P: u = (t * sp + ph) % 1; o.location = (x + math.sin(u * 9 + rt) * .9, y, 15 * (1 - u)); o.rotation_euler = (rt + t * rt, t * 2, rt * t * .5)
        p = ease((t - tk + .1) / .25); u = t / dur; aim(cam, (lerp(2.5, 0, p), lerp(-33, -28 + .8 * (t - tk) if t > tk else -28, p), lerp(3.2, 4.4, p)), (0, -12, lerp(5.6, 5.4, p)), 50, .05 * math.sin(t * 2.2))
    return up
def bucket(T, dur):
    cam = reset(); town(7); s = School((0, 0, 0), "SCHOOL", seed=8, wall="#ffb91f", roof="#d2542a", t0=-4); p = principal((0, -16, 0)); p.tie()
    h = empty((0, -.5, -1.9), p.arm[1]); b = mat("#ffd21f", .3); box((1.05, 1.05, .9), (0, 0, -.45), b, h, .1); box((.8, .8, .08), (0, 0, -.05), mat("#2f9bff", .1), h, 0); tth = W("bucket", 8) - T + .25
    dr = [box((.5, .5, .5), (0, 0, -50), mat("#39a5ff", .1, emit=.3), None, .1) for _ in range(5)]; sm = Fire([(1, -6, 1)], 0, 1, 4, 3, None, .4, 0, 0)
    def up(t):
        s.update(t)
        if t < tth:
            x = 3.1 * math.cos(t * 3.1); dx = -math.sin(t * 3.1); p.root.location = (x, -16, 0); p.root.rotation_euler.z = math.pi / 2 * (1 if dx > 0 else -1) * .55; p.run(t, 0, 17, ((3.2, .5 + .3 * math.sin(t * 20)), (1.05 + .15 * math.sin(t * 17), .55))); p.face("scream" if int(t * 4) % 2 else "panic")
            for d in dr: d.location.z = -50
        else:
            q = t - tth; x0 = 3.1 * math.cos(tth * 3.1); xx = lerp(x0, 1.9, ease(q / .15)); p.root.location = (xx, -16, 0); p.root.rotation_euler.z = -math.pi * .62; a = lerp(-.5, 1.75, ease(q / .16)); p.pose((.4, .5), (a, .1), .3, -.3, lean=(.12, 0, 0)); p.face("panic")
            for i, d in enumerate(dr): v = q - .08; d.location = (xx - 1.6 - v * (5 + .5 * i), -15.5 + v * 7, 4.3 + v * (8 + .8 * i) - 15 * v * v) if 0 < v < .85 else (0, 0, -50)
        u = t / dur; aim(cam, (p.root.location.x * .35, lerp(-36, -33.5, u), 4.6), (p.root.location.x * .45, -8, 7.2), 50, .03 * math.sin(t * 3), .08, t)
    return up
def _steel(loc=(0, 0, 0)): return School(loc, "STEEL SCHOOL", "#ccd6e4", "#e8edf4", "#77828f", seed=21, metal=True)
def _mayor(loc, **k): m = Char(loc, skin="#c98d5a", shirt="#1f2f6b", pants="#1d1d26", hair="#5b5b62", hat="top", face="happy", extra="m", **k); box((.5, .08, 2.5), (0, -.54, 1), mat("#ffd23c"), m.body, .02, rot=(0, .75, 0)); return m
def steel(T, dur):
    cam = reset(); town(8); s = _steel(); m = _mayor((3.4, -18.5, .1), rot=-.25); tf = W("steel", 11) - T; b = empty((-2.6, -17, 0)); b.scale = (.72,) * 3
    box((.5, .5, 5), (0, .2, 2.5), mat("#77828f"), b); box((7.4, .5, 4.6), (0, 0, 6.2), mat("#ffffff"), b, .1); box((7, .52, 4.2), (0, -.03, 6.2), mat("#18a34a"), b, .1); text("100%", 1.9, (0, -.34, 7.2), mat("#ffffff", emit=.3), b, maxw=6); text("FIREPROOF", 1.2, (0, -.34, 5.4), mat("#ffe04a", emit=.4), b, maxw=6.3)
    pz = [(o, p, clamp(p.z / 14) * .85 + random.Random(i).uniform(0, .15)) for i, (o, p, _) in enumerate(s.parts)]
    def up(t):
        s.flagwave(t)
        s.core.scale.z = max(.001, clamp((t - .6) / .8)); s.core.location.z = 3.1 * s.core.scale.z      # interior appears behind the walls
        for o, p, d in pz: u = clamp((t - d * 1.3) / .3); o.location = p + Vector((0, 0, 26 * (1 - u) ** 2)); 
        q = t - tf; b.location = (-2.6, -17, 30 * (1 - clamp((q + .22) / .22)) ** 1 if q < 0 else .35 * abs(math.sin(q * 16)) * math.exp(-q * 7)); talk = int(t * 9) % 2
        m.pose((.2, .3) if q < 0 else (1.4, 1.1), (math.pi * .62 + .15 * math.sin(t * 8), .5) if q < 0 else (.5, .6), head=(0, 0, .15 * math.sin(t * 4)), up=.12 * abs(math.sin(t * 7))); m.face("happy" if talk else "talk")
        u = ease(t / dur); aim(cam, (lerp(-10, 0, u), lerp(-47, -40.5, u), lerp(12, 5.6, u)), (0, -6, lerp(8, 7.4, u)), lerp(52, 50, u), 0, .4 * math.exp(-q * 6) if q > 0 else 0, t)
    return up
def one(T, dur):
    cam = reset(); town(8); s = _steel(); th = thumb(.42); m = _mayor((4.3, -17.5, .1), rot=math.pi + .5); hit = W("one", 3) - T + .32; g = hit + .28
    can = empty((0, 0, 3.2), th); box((5, 3, .5), (0, 0, 2.4), mat("#ff5f5f"), can, .2); box((3.4, 2.2, .6), (0, 0, 2.8), mat("#ffffff"), can, .2)
    for x in (-1.8, 1.8): box((.08, .08, 3.2), (x * .6, 0, .9), mat("#eeeeee"), can, 0, rot=(0, x * .3, 0))
    f = Fire([(x, y, 3) for x in range(-9, 10, 3) for y in (-5, 0, 3)], 110, 1.9, 9, 6, None, 1.2, 26, g + .5); hot = lin("#ff5a0a"); bm = Boom((0, -3, 7), g + .55, 9, 34, 9)
    def up(t):
        u = clamp(t / hit); th.location = (1.4 * math.sin(t * 4) * (1 - u), -6, lerp(20.5, 14.9, u)) if t < g + .4 else (0, 0, -60); th.rotation_euler = (0, .2 * math.sin(t * 4) * (1 - u), 0)
        q = t - g; k = ease(q / .55)
        for mm, c in s.tint: setm(mm, mixc(c, lin("#b5330a"), k), 1.5 * k, hot)
        ml = ease((q - .3) / .75); s.root.scale = (1 + .3 * ml, 1 + .3 * ml, 1 - .8 * ml); s.root.rotation_euler = (0, .06 * math.sin(t * 20) * (1 if 0 < q < .8 else 0), 0); f.update(t, ease((q - .5) * 3)); bm.update(t)
        if q < 0: m.pose((.1, .3), (.1, .3), head=(-.25, 0, 0))
        else: m.pose((math.pi * .85, .4 + .2 * math.sin(t * 25)), (math.pi * .85, .4 - .2 * math.sin(t * 25)), up=.3 * abs(math.sin(t * 14)))
        z = ease(u * 1.1); r = ease(q / .4); aim(cam, (lerp(2, 0, r), lerp(lerp(-34, -30, z), -39, r), lerp(13, 9, r)), (0, -3, lerp(lerp(14.5, 13.6, z), 7.4, r)), lerp(40, 50, r), 0, .4 * math.exp(-(q - .5) * 2) if q > .5 else 0, t)
    return up
def news(T, dur):
    cam = reset(); town(9); s = School((0, 18, 0), "SCHOOL", t0=-5); ks = [kid(1, (-3.3, -10, 0), rot=.12), kid(0, (0, -12, 0)), kid(2, (3.3, -10, 0), rot=-.12)]; tb = W("news", 6) - T
    def up(t):
        s.update(t)
        for i, k in enumerate(ks):
            if t < tb + .06 * i: k.jump(t, i * .3, 1.0); k.face("happy")
            else: k.pose((.05, .06), (.05, .06), head=(0, .0, .03 * math.sin(t * 50))); k.face("shock")
        q = t - tb; z = ease(q / .18); aim(cam, (0, lerp(-31, -28 + q, z), 4.6), (0, -11, lerp(5.4, 5.2, z)), lerp(48, 42, z), .04 * z)
    return up
def _phouse():
    house(0, 0, "#f3d9a4", "#8a2f2f", 1.75); b = empty((0, -10.6, 11.7)); box((13, .5, 3.4), (0, 0, 0), mat("#ffffff"), b, .1); box((12.6, .52, 3), (0, -.03, 0), mat("#2b8a5a"), b, .1); text("PRINCIPAL'S HOUSE", 1.35, (0, -.34, .55), mat("#ffffff", emit=.3), b, maxw=11.6); text("(NOW A SCHOOL)", .95, (0, -.34, -.75), mat("#ffe04a", emit=.4), b, maxw=9)
def houseshot(T, dur):
    cam = reset(); town(10, houses=False); _phouse(); 
    for x in (-15, 15): tree(x, 2, 1.4)
    p = principal((0, -16.2, .1), face="smugtalk"); p.tie(); L = []
    for i in range(6): L.append(kid(i % 5, ((-1) ** i * (4.6 + 1.7 * (i // 2)), -20.5 - 2.2 * (i // 2), 0), rot=math.pi + (-1) ** i * -.35, face="shock"))
    def up(t):
        p.pose((1.0, 1.3 + .15 * math.sin(t * 7)), (1.0, 1.3 - .15 * math.sin(t * 7)), head=(0, 0, .15 * math.sin(t * 5)), up=.1 * abs(math.sin(t * 8))); p.face("smugtalk" if int(t * 9) % 2 else "smug")
        for i, k in enumerate(L): k.pose((.2, .1), (.2, .1), head=(.25, 0, .1 * math.sin(t * 3 + i)), lean=(.12, 0, 0))
        u = t / dur; aim(cam, (lerp(5, 1.5, u), lerp(-46, -40, u), lerp(9, 7, u)), (0, -10, 7.6), 46)
    return up
def boss(T, dur):
    cam = reset(); town(10, houses=False); _phouse(); p = principal((0, -16.2, .1)); p.tie(); t2 = W("house", 8) - T; cal = empty((2.7, -17.2, 4.6)); box((2.5, .25, 2.7), (0, 0, 0), mat("#ffffff"), cal, .08); box((2.5, .27, .8), (0, -.01, .97), mat("#e02c2c"), cal, .05)
    text("SUNDAY", .5, (0, -.18, .97), mat("#ffffff", emit=.3), cal, maxw=2.1); text("SCHOOL", .56, (0, -.17, -.25), mat("#222222"), cal, maxw=2.1)
    def up(t):
        q = t - t2; k = t < LN["house"]["end"] - T - .1; p.face(("smugtalk2" if int(t * 9) % 2 else "smugtalk") if k else "smug"); cal.scale = (max(.001, back(clamp(q / .25))),) * 3; cal.rotation_euler = (0, .1 * math.sin(t * 6), 0)
        p.pose((.6, .3) if q > 0 else (1.5, .1), (1.5, .5) if q > 0 else (.4 + .5 * abs(math.sin(t * 6)), .2), head=(.08, .1 * math.sin(t * 4), .1 * math.sin(t * 3)), up=.08 * abs(math.sin(t * 8)))
        z = ease(q / .15); u = t / dur; aim(cam, (lerp(-2, 1, z), lerp(-26.5 + .5 * u, -29.5, z), lerp(3.6, 4.4, z)), (lerp(0, 1.05, z), -16, lerp(5.0, 4.6, z)), lerp(42, 44, z), lerp(-.12, .09, z))
    return up
def nooo(T, dur):
    cam = reset(); town(11, road=False, houses=True); k = kid(0, (0, -14, -1.9), face="tears"); r = random.Random(2); P = [(box((1.05, .05, 1.35), (0, 0, 0), mat("#ffffff", .7, emit=.1), None, 0), r.uniform(-7, 7), r.uniform(-19, -8), r.random(), r.uniform(-4, 4)) for _ in range(26)]
    kid(1, (-4, -9, 0), rot=.4, face="shock"); kid(2, (4, -9, 0), rot=-.4, face="shock")
    def up(t):
        k.pose((3.3, .95 + .06 * math.sin(t * 40)), (3.3, .95 - .06 * math.sin(t * 40)), 1.5, 1.5, head=(-.75, 0, .06 * math.sin(t * 45)), lean=(-.12, 0, 0))
        for o, x, y, ph, rt in P: u = (t * .3 + ph) % 1; o.location = (x + math.sin(u * 9 + rt), y, 13 * (1 - u)); o.rotation_euler = (rt + t * rt, t * 2, rt * t * .5)
        u = ease(t / dur); aim(cam, (0, lerp(-21.5, -23.5, u), lerp(8, 20, u)), (0, -13.6, 3.6), 48, .5 * u - .1, .12, t)
    return up
def last(T, dur):
    cam = reset(("#ffd9a0", "#5a8fe8"), (4.2, "#ffc77a", (1.05, .1, .75)), .9); town(12, houses=False, stud=(-22, 22, -46, 10)); s = School((0, 0, 0), "YOUR SCHOOL", "#e2452f", seed=30)
    for x in (-27, 27): tree(x, 3, 1.5)
    for x, w in ((-14.5, .5), (14.5, -.4)):         # burnt ruins either side
        for i in range(9): rr = random.Random(i * 7 + int(x)); box((rr.uniform(1.5, 3), 2, rr.uniform(1, 5)), (x + rr.uniform(-4, 4), rr.uniform(-6, 2), 1), mat("#2a211d", .9), None, .05, rot=(0, rr.uniform(-.2, .2), w))
    f = Fire([(-14, -4, 2), (-16, -2, 1), (14, -4, 2), (16, -2, 1)], 50, 1.5, 6, 5, None, 1.5, 16, -4)
    def up(t): s.flagwave(t); f.update(t); u = ease(t / dur); aim(cam, (lerp(-6, 0, u), lerp(-52, -44, u), lerp(3.5, 5, u)), (0, 0, lerp(9, 8.2, u)), 60)
    return up
def thumbshot(T, dur):
    cam = reset(("#ffc48a", "#5f7be6"), (4.4, "#ffdcb0", (.95, .1, .6)), .95); town(12, houses=False, stud=(-22, 22, -46, 10)); s = School((0, 0, 0), "YOUR SCHOOL", "#e2452f", seed=30); th = thumb(2.7); ks = [kid(1, (-4.2, -18, .1), rot=.2, face="panic"), kid(2, (4.2, -18, .1), rot=-.2, face="panic"), kid(0, (0, -19.2, .1), face="scream")]
    for x in (-27, 27): tree(x, 3, 1.5)
    td = W("thumb", 5) - T
    def up(t):
        s.flagwave(t); u = clamp(t / dur); z = lerp(34, 23, ease(clamp(t / (td + .3)))) + .5 * math.sin(t * 5) - (7.5 * clamp((t - dur + .3) / .3) ** 2); th.location = (.15 * math.sin(t * 43), -2, z); th.rotation_euler = (0, .06 * math.sin(t * 7), 0)
        for i, k in enumerate(ks):
            w = math.sin(t * 22 + i) * .35; k.pose((3.2, .6 + w), (3.2, .6 - w), head=(0, .15 * math.sin(t * 18 + i), 0), up=.35 * abs(math.sin(t * 11 + i))); k.face("scream" if (int(t * 5) + i) % 2 else "panic")
        aim(cam, (0, lerp(-46, -40, ease(u)), 4.2), (0, -4, 11.5), 58, 0, .06 + .2 * u, t)
    return up
FN = dict(hook=hook, sat=sat, elem=elem, middle=middle, sub=sub, launch=launch, space=space, party=party, bucket=bucket, steel=steel, one=one, news=news, house=houseshot, boss=boss, nooo=nooo, last=last, thumb=thumbshot)

def setup():
    s = C.scene; s.render.engine = "CYCLES"; c = s.cycles; c.samples = A.spp; c.use_adaptive_sampling = False; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"
    try: c.denoising_quality = "FAST"; c.denoising_prefilter = "FAST"
    except Exception: pass
    c.max_bounces = 1; c.diffuse_bounces = 1; c.glossy_bounces = 1; c.transmission_bounces = 0; c.sample_clamp_indirect = 2; c.caustics_reflective = c.caustics_refractive = False
    s.render.use_persistent_data = True; s.render.resolution_x, s.render.resolution_y = A.res, A.res * 16 // 9; s.view_settings.view_transform = "Standard"; s.view_settings.exposure = -.12
    s.render.image_settings.file_format = "PNG"; s.render.image_settings.compression = 15; s.render.use_overwrite = True
if __name__ == "__main__":
    want = A.shots.split(",") if A.shots else list(FN); pi, pn = map(int, A.part.split("/")); t0 = time.time()
    for (n, a), (_, b) in zip(CUTS, CUTS[1:]):
        if n not in want: continue
        fa, fb = round(a * FPS), round(b * FPS); T = fa / FPS; fr = list(range(fa, fb, A.step))
        if A.stills: fr = [fa + int((fb - fa - 1) * (i + .5) / A.stills) for i in range(A.stills)]
        fr = [f for i, f in enumerate(fr) if i % pn == pi]; fr = [f for f in fr if not os.path.exists(f"{A.out}/f{f:05d}.png")]
        if not fr: continue
        up = FN[n](T, (fb - fa) / FPS); setup()
        for f in fr:
            up(f / FPS - T); tmp = f"{A.out}/tmp{pi}_{n}.png"; C.scene.render.filepath = tmp; bpy.ops.render.render(write_still=True); os.replace(tmp, f"{A.out}/f{f:05d}.png")
        print(f"SHOT {n} {fa}-{fb} {len(fr)}f elapsed {time.time() - t0:.0f}s", flush=True)
