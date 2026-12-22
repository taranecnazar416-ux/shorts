"""blender -b -P shots.py -- SHOT OUTDIR WIDTH SPP [frame,frame,... | a-b | all]"""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib
from lib import *

ASSETS = os.environ.get('COSMIC_ASSETS', '.')
SHOTS = dict(A=(0, 124), B=(124, 222), C=(222, 316), D=(316, 391), E=(391, 463), F=(463, 529),
             G=(529, 612), H=(612, 685), I=(685, 758), J=(758, 819))   # frame ranges, end exclusive
CH1 = [10.59 + .15305 * k for k in range(16)]
CH2 = [15.49 + .15305 * k for k in range(14)]
CH3 = [25.29 + .15305 * k for k in range(6)]


def sky(rot=0, st=1.0, seed=1, R=(120, 420)):
    world(os.path.join(ASSETS, 'neb.png'), st, rot)
    stars(seed=seed, R=R)


def dance(s, t, amp=1.):
    """bounce, hip sway and arm pump locked to the beat"""
    b = (t - BEAT0) / BEAT * math.pi
    k = abs(math.sin(b))
    s['body'].location.z = .95 + .10 * k * amp - .05
    s['body'].rotation_euler = (0, .20 * math.sin(b) * amp, .25 * math.sin(b) * amp)
    s['head'].rotation_euler = (-.12 * k * amp, -.26 * math.sin(b) * amp, 0)
    s['arms'][0].rotation_euler = (0, (.5 * math.sin(b) + .35) * amp, 0)
    s['arms'][1].rotation_euler = (0, (.5 * math.sin(b) - .35) * amp, 0)
    s['tail'].rotation_euler = (0, .4 * math.sin(b + .6) * amp, 0)
    s['root'].scale = (1 + .05 * (1 - k), 1 + .05 * (1 - k), 1 - .06 * (1 - k))


def bauble(r, m, par=None, loc=(0, 0, 0), ring=True, seg=72):
    e = empty(loc, par)
    ball(r, m, par=e, seg=seg)
    lathe([(.16 * r, .97 * r), (.17 * r, 1.12 * r), (.13 * r, 1.14 * r), (.001, 1.14 * r)], GOLD(), e)
    c = tube([(.09 * r * math.cos(a), 0, 1.22 * r + .09 * r * math.sin(a)) for a in np.linspace(0, 6.28, 24)[:-1]], .018 * r, GOLD(), e, True)
    if ring:
        rg = empty(par=e); rg.rotation_euler = (.38, .22, 0)
        for q, n, m2, s in ((1.42, 110, WARM(), .017), (1.55, 130, ICE(), .012), (1.68, 120, glow('pinkl', (1, .05, .35), 5), .014)):
            a = np.linspace(0, 2 * np.pi, n, False)
            dots(np.c_[q * r * np.cos(a), q * r * np.sin(a), .02 * r * np.sin(9 * a)], s * r, m2, rg)
        e['ring'] = rg.name
    return e


def shot_A():
    """snowman astronaut rides a candy-cane rocket out of a bauble planet"""
    sky(.4)
    pl = bauble(15, mat('planet', (.55, .01, .05), .16, .35, coat=1), loc=(9, 62, 2))
    band = pl.children[0]
    for z, m in ((5, GOLD()), (-5, GOLD())):
        q = math.sqrt(225 - z * z) + .02
        tube([(q * math.cos(a), q * math.sin(a), z) for a in np.linspace(0, 6.283, 90)[:-1]], .32, m, pl, True)
    for a in np.linspace(0, 6.283, 13)[:-1]:
        st = star(1.9, GOLD(), pl, (15 * math.cos(a), 15 * math.sin(a), 0), .12)
        st.rotation_euler = (0, 0, a + math.pi / 2)
    rk = empty()
    cane = stripes('cane', (.85, .9, .95), (.65, .005, .02), 1.1)
    # rocket along y, nose at -y
    c = empty(par=rk); c.rotation_euler = (math.radians(90), 0, 0)
    tube([(0, 0, z) for z in np.linspace(-1.8, 1.7, 30)], .36, cane, c, res=8)
    ball(.37, RED(), (0, 0, 1.75), c, 32, (1, 1, 1.5))
    lathe([(.3, -1.8), (.5, -2.15), (.42, -2.15), (.2, -1.8)], GOLD(), c)
    for a in range(3):
        f = mesh('fin', [(.3, -.03, -1.0), (.3, -.03, -1.9), (.95, -.03, -2.3), (.95, -.03, -1.8), (.3, .03, -1.0), (.3, .03, -1.9), (.95, .03, -2.3), (.95, .03, -1.8)],
                 [(0, 1, 2, 3), (7, 6, 5, 4), (0, 3, 7, 4), (3, 2, 6, 7), (2, 1, 5, 6)], RED(), False, c)
        f.rotation_euler = (0, 0, math.radians(90 + 120 * a))
    fl = ball(.30, glow('flame', (1, .3, .04), 6), (0, 0, -2.7), c, 24, (1, 1, 2.4))
    fl2 = ball(.19, glow('flame2', (.35, .65, 1), 9), (0, 0, -2.4), c, 24, (1, 1, 2))
    rng = np.random.default_rng(4)
    z = rng.uniform(2.6, 26, 420)
    sp = np.c_[rng.normal(0, 1, 420) * .05 * z, z, rng.normal(0, 1, 420) * .05 * z]
    dots(sp[:210], rng.uniform(.015, .05, 210), WARM(), rk, 6)
    dots(sp[210:], rng.uniform(.015, .05, 210), ICE(), rk, 6)
    s = snowman(rk); s['root'].location = (0, .1, .22); s['root'].scale = (.8,) * 3
    light('AREA', (-3, -4, 4), (.75, .85, 1), 420, 3, rk).rotation_euler = (math.radians(50), 0, math.radians(-38))
    light('AREA', (4, 3, 2), (1, .2, .55), 700, 3, rk).rotation_euler = (math.radians(70), 0, math.radians(130))
    light('AREA', (-4, 3, 1), (.1, .5, 1), 600, 3, rk).rotation_euler = (math.radians(80), 0, math.radians(-130))
    aim(light('AREA', (-40, 10, 40), (1, .8, .6), 60000, 14), (9, 62, 2))
    w1 = word('HÁBLAME', .92, 'gold', loc=(0, 0, 0))
    w2 = word('NO HAY', .95, 'ice'); w3 = word('ESTRÉS', 1.02, 'gold')
    for w in (w1, w2, w3):
        w['root'].scale = (.52,) * 3
    cam = camera(24)

    def up(t):
        rk.location = (.15 * math.sin(t * 2.1), 0, .12 * math.sin(t * 3.3) + .06 * kick(t))
        rk.rotation_euler = (.05 * math.sin(t * 2), .16 * math.sin(t * 2.4), .10 * math.sin(t * 1.7))
        dance(s, t, .55)
        s['tail'].rotation_euler = (-1.1 + .25 * math.sin(t * 23), .2 * math.sin(t * 17), 0)
        f = 1 + .25 * math.sin(t * 61) + .3 * kick(t)
        fl.scale = (1, 1, f); fl2.scale = (1, 1, f)
        pl.rotation_euler = (.1, .12, t * .25)
        # helmet close-up -> snap back on the first kick -> orbit -> dive to the planet
        u = smooth((t - .55) / .5)
        a = lerp(-.32, .62, smooth((t - .4) / 3.4))
        d = lerp(2.15, 6.3, u)
        d -= .22 * kick(t) * u
        p = V((d * math.sin(a), -d * math.cos(a), lerp(1.95, 1.5, u)))
        tg = V((0, 0, lerp(1.98, 1.35, u)))
        look(cam, p, tg, lerp(.18, -.10, smooth(t / 3.8)))
        # words live in front of the lens plane, in the scene
        R = cam.rotation_quaternion
        def place(w, x, y, dist, rx=0):
            w['root'].location = p + R @ V((x, y, -dist))
            w['root'].rotation_mode = 'QUATERNION'
            w['root'].rotation_quaternion = R @ Quaternion((1, 0, 0), -math.pi / 2) @ Quaternion((0, 0, 1), rx)
        place(w1, 0, -1.32, 3.5, .1)
        place(w2, 0, 1.62, 3.5, -.1); place(w3, 0, -1.32, 3.5, .1)
        pop(w1, t, 1.46, 2.72); pop(w2, t, 2.86); pop(w3, t, 3.08)
    return up, ()


def on_sphere(R, lat, lon):
    """position + euler for something standing on a sphere (pole = +z)"""
    n = V((math.sin(lat) * math.cos(lon), math.sin(lat) * math.sin(lon), math.cos(lat)))
    return n * R, n


def stand(o, R, lat, lon, spin=0):
    p, n = on_sphere(R, lat, lon)
    o.location = p
    q = V((0, 0, 1)).rotation_difference(n)
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = q @ Quaternion((0, 0, 1), spin)


def snowground(name='ground', col=(.62, .76, 1)):
    if name in lib._m:
        return lib._m[name]
    m = mat(name, col, .55, sheen=.3)
    n, l = m.node_tree.nodes, m.node_tree.links
    tx, b = n.new('ShaderNodeTexNoise'), n.new('ShaderNodeBump')
    tc = n.new('ShaderNodeTexCoord')
    tx.inputs['Scale'].default_value = 3; tx.inputs['Detail'].default_value = 6
    b.inputs['Strength'].default_value = .35; b.inputs['Distance'].default_value = .2
    l.new(tc.outputs['Object'], tx.inputs[0]); l.new(tx.outputs[0], b.inputs['Height']); l.new(b.outputs[0], n['Principled BSDF'].inputs['Normal'])
    return m


def shot_B():
    """tiny snow planet: the whole village switches on at LIGHT"""
    sky(2.2)
    R = 9.
    v, f = sphere_data(160, 80)
    rad = np.array([R + .35 * noise.noise(V(p) * 3.2) + .1 * noise.noise(V(p) * 9) for p in v])
    mesh('planet', v * rad[:, None], f, snowground())
    rng = random.Random(5)
    base = [pine(1.7, i) for i in range(3)]
    for b in base:
        b.location = (0, 0, -500)
    lit = [xmas_tree(1.8, seed=i) for i in range(6)]
    spots = []

    def free(la, lo, d):
        p, _ = on_sphere(R, la, lo)
        if any((p - q).length < d + e for q, e in spots):
            return False
        spots.append((p, d)); return True
    # path along lon=-90deg (towards the camera) kept clear
    houses = []
    for i, (la, off) in enumerate(((.22, -1.5), (.22, 1.5), (.36, -1.75), (.36, 1.75), (.52, -1.7), (.52, 1.7), (.68, -1.9), (.68, 1.9), (.30, -3.4), (.30, 3.4), (.50, -3.7), (.50, 3.7))):
        lo = -math.pi / 2 + off / (R * math.sin(la))
        h = house(sc=1.15, seed=i); free(la, lo, .8)
        stand(h, R - .05, la, lo, 0)
        # face the path
        n = on_sphere(1, la, lo)[1]
        q = V((0, 0, 1)).rotation_difference(n)
        want = q.inverted() @ (on_sphere(R, max(la - .05, .02) + .22, -math.pi / 2)[0] - on_sphere(R, la, lo)[0])
        h.rotation_quaternion = q @ Quaternion((0, 0, 1), math.atan2(want.y, want.x) + math.pi / 2)
        houses.append(h)
    for i, tr in enumerate(lit):
        la, lo = ((.02, 0), (.44, -1.5708 - .235), (.44, -1.5708 + .235), (.60, -1.5708 - .2), (.60, -1.5708 + .2), (.12, 1.6))[i]
        free(la, lo, .5); stand(tr, R - .05, la, lo)
    lit[0].scale = (1.75,) * 3
    for i in range(520):
        la, lo = math.acos(1 - rng.random() * 1.9), rng.uniform(0, 6.283)
        if abs((lo + math.pi / 2 + math.pi) % 6.283 - math.pi) * math.sin(la) < .16:
            continue
        if free(la, lo, .42):
            o = inst(rng.choice(base)); stand(o, R - .05, la, lo, rng.uniform(0, 6)); o.scale = (rng.uniform(.7, 1.25),) * 3
    # lamp path + garlands
    bulbs = []
    for la in np.linspace(.12, 1.3, 26):
        for s in (-1, 1):
            p, n = on_sphere(R + .28, la, -math.pi / 2 + s * .11 / max(math.sin(la), .1))
            bulbs.append(p)
    dots(bulbs, .06, WARM())
    cc = stripes('cane3', (.85, .9, .95), (.65, .005, .02), 2.2)
    hook = [(0, 0, z) for z in np.linspace(-.1, .75, 14)] + [(0, -.17 + .17 * math.cos(b), .75 + .17 * math.sin(b)) for b in np.linspace(.2, 2.9, 12)]
    c0 = tube(hook, .055, cc); c0.location = (0, 0, -500)
    for la in np.linspace(.3, 1.2, 9):
        for sd in (-1, 1):
            o = inst(c0); stand(o, R, la, -math.pi / 2 + sd * .72 / (R * math.sin(la)), 0)
    for k in range(3):
        a = np.linspace(0, 6.283, 150, False); q = 12.2 + k * .55
        rr = dots(np.c_[q * np.cos(a), q * np.sin(a), 0 * a], .06, [WARM(), ICE(), glow('pinkl', (1, .05, .35), 5)][k])
        rr.rotation_euler = (.5, .35, 0)
    mo = light('SUN', (0, 0, 30), (.35, .5, 1), .42, .05); aim(mo, (12, 14, 0))
    aim(light('AREA', (20, 22, 8), (1, .15, .6), 3000, 8), (0, 0, 6))
    aim(light('AREA', (-20, 22, 8), (.1, .6, 1), 3000, 8), (0, 0, 6))
    lamps = [light('POINT', on_sphere(R + .9, la, lo)[0], (1, .5, .15), 0, .3) for la, lo in ((.13, -1.57), (.33, -1.57), (.55, -1.57), (.8, -1.57), (.3, 3.3), (.3, 0))]
    flakes(((-7, -14, 7), (7, 4, 17)), 900, r=.022)
    w0 = word('GIMME THE', .62, 'ice', loc=(0, -2.2, 13.55)); w1 = word('LIGHT', 1.28, 'gold', loc=(0, -2.2, 12.4))
    w2 = word('VAMO\'', .95, 'ice', loc=(0, -.4, 13.6)); w3 = word('A TOMAR', .86, 'gold', loc=(0, -.4, 12.6))
    cam = camera(23)
    sw = [m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'] for m in (WARM(), glow('window', (), 0), glow('topstar', (), 0))]
    full = [7, 4, 4]

    def up(t):
        on = smooth((t - 4.42) / .08) * (1 + .55 * kick(t, 6)) * (.35 + .65 * min(1, abs(t - 4.55) * 9)) if t > 4.42 else .015
        for a, b in zip(sw, full):
            a.default_value = b * on
        for l in lamps:
            l.data.energy = 30 * on
        for h in houses:
            pass
        u = smooth((t - 4.1) / 3.4)
        la = lerp(1.02, .60, u)
        h = lerp(1.35, 2.7, smooth((t - 4.1) / 1.2)) + 1.0 * smooth((t - 6.3) / 1)
        x = 1.0 * math.sin((t - 4.1) * 1.0) * (1 - u)
        p = on_sphere(R + h, la, -math.pi / 2)[0] + V((x, 0, 0))
        look(cam, p, (0, -1.4 + 1.0 * u, lerp(11.2, 11.7, u)), .10 * math.sin((t - 4.1) * 1.3) + .02 * kick(t))
        pop(w0, t, 4.1, 6.15, .015, .13); pop(w1, t, 4.42, 6.2, .02, .15)
        pop(w2, t, 6.40); pop(w3, t, 6.66)
    return up, [(a, 'default_value') for a in sw] + [(l.data, 'energy') for l in lamps]


def shot_C():
    """snow globe drifting through the nebula"""
    sky(4.1)
    g = empty()
    ball(2, bubble('glass'), (0, 0, 0), g, 96).visible_shadow = False
    lathe([(1.25, -1.5), (1.5, -1.62), (1.62, -1.9), (1.62, -2.1), (1.85, -2.25), (1.9, -2.55), (1.9, -2.65), (.001, -2.65)], RED(), g, 72)
    for r, z in ((1.60, -1.72), (1.88, -2.3), (1.92, -2.62)):
        tube([(r * math.cos(a), r * math.sin(a), z) for a in np.linspace(0, 6.283, 80)[:-1]], .055, GOLD(), g, True)
    a = np.linspace(0, 6.283, 28, False)
    dots(np.c_[1.70 * np.cos(a), 1.70 * np.sin(a), 0 * a - 2.0], .055, WARM(), g)
    v, f = sphere_data(64, 32)
    mesh('mound', v * (1.62, 1.62, .42), f, snowground(), par=g, loc=(0, 0, -1.28))
    house(g, (-.62, .05, -.93), .35, .85, 0)
    tr = xmas_tree(2.1, g); tr.location = (.55, .3, -.95)
    for i, (x, y, s) in enumerate(((-1.2, .6, .5), (1.25, .1, .42), (-.2, 1.1, .6), (.95, 1.0, .5))):
        p = pine(1.7, i); p.parent = g; p.location = (x, y, -1.05); p.scale = (s,) * 3
    s = snowman(g, False); s['root'].location = (.08, -.75, -.92); s['root'].scale = (.30,) * 3
    rng = np.random.default_rng(3)
    d = rng.normal(size=(420, 3)); d /= np.linalg.norm(d, axis=1)[:, None]
    fl = dots(d * 1.85 * rng.random(420)[:, None] ** (1 / 3), rng.uniform(.012, .028, 420), glow('flake2', (.85, .93, 1), 2.4), g, 6)
    light('POINT', (.1, -.9, .5), (1, .6, .25), 40, .15, g)
    aim(light('AREA', (-5, -5, 5), (.6, .8, 1), 500, 3), (0, 0, 0)); aim(light('AREA', (5, 4, 2), (1, .15, .6), 900, 3), (0, 0, 0))
    aim(light('AREA', (-5, 4, 0), (.1, .5, 1), 900, 3), (0, 0, 0))
    ms = [RED(), GOLD(), mat('bblue', (.03, .2, .9), .12, .6, coat=1), mat('bpink', (.95, .1, .4), .15, .5, coat=1)]
    fb = []
    for i in range(16):
        a = i * 2.4; b = bauble(rng.uniform(.22, .6), ms[i % 4], loc=(rng.uniform(3, 7.5) * math.cos(a), rng.uniform(1, 9), rng.uniform(-6, 6)), ring=False, seg=36)
        fb.append(b)
    w1 = word('TE', 1.25, 'ice', loc=(-1.05, -1.9, 2.95)); w1b = word('QUITO', 1.0, 'gold', loc=(0, -2.1, 2.75))
    w1['root'].location = (0, -1.9, 3.75)
    w2 = word('LA', .9, 'ice', loc=(0, -2.5, -2.35)); w3 = word('COMBINA', .92, 'pink', loc=(0, -2.6, -3.4))
    cam = camera(24)

    def up(t):
        q = t - 7.4
        g.rotation_euler = (.10 * math.sin(q * 2.2), .10 * math.sin(q * 1.7), lerp(-.7, .3, smooth(q / 2.2)) + .1 * q)
        g.location = (0, 0, .12 * math.sin(q * 2.6))
        fl.rotation_euler = (q * 1.9, q * 1.3, q * 2.6)
        dance(s, t)
        for i, b in enumerate(fb):
            b.rotation_euler = (q * (.4 + i % 3 * .3), q * .5, i)
        # from inside the glass, burst out
        u = smooth(q / .75)
        z = smooth((t - 9.4) / 1.15) ** 2
        p = V((lerp(1.0, .9 * math.cos(q * 1.1), u), lerp(-1.45, -9.2, u) + z * 6.3, lerp(-.35, .25, u) - z * .2))
        look(cam, p, (0, 0, lerp(-.45, .1, u) - .25 * z), .12 * math.sin(q * 1.2) + z * 1.2)
        pop(w1, t, 8.34, 9.9); pop(w1b, t, 8.48, 9.92); pop(w2, t, 8.86, 9.9); pop(w3, t, 8.98, 9.94)
    return up, ()


def shot_D():
    """hyperspace tunnel of Christmas lights, one BA per syllable"""
    sky(.9, 1.2)
    cam = camera(17)
    T0, T1 = 10.5, 13.07
    Y = lambda t: 5 + 26 * (t - T0) + 17 * (t - T0) ** 2
    end = Y(T1) + 30
    rng = np.random.default_rng(8)
    cols = [WARM(), ICE(), glow('pinkl', (1, .05, .35), 5), glow('redl', (1, .02, .03), 6), glow('greenl', (.03, 1, .2), 3)]
    cx = lambda y: 2.2 * math.sin(y * .028)
    cz = lambda y: 1.6 * math.sin(y * .021 + 1)
    rings = []
    for i, y in enumerate(np.arange(0, end + 30, 4.2)):
        e = empty((cx(y), y, cz(y)))
        n = 30; a = np.linspace(0, 6.283, n, False)
        q = 5.2 + (.5 if i % 2 else 0)
        dots(np.c_[q * np.cos(a), 0 * a, q * np.sin(a)], .13, cols[i % 5], e, 8)
        if i % 3 == 0:
            tube([(5.9 * math.cos(b), 0, 5.9 * math.sin(b)) for b in np.linspace(0, 6.283, 60)[:-1]], .24, stripes('cane2', (.85, .9, .95), (.65, .005, .02), 1.0), e, True)
        rings.append((e, .8 if i % 2 else -.8))
    for k in range(6):   # long light streaks
        ys = np.linspace(0, end + 20, 200)
        a = k * math.pi / 3 + ys * .035
        tube([(cx(y) + 6.6 * math.cos(b), y, cz(y) + 6.6 * math.sin(b)) for y, b in zip(ys, a)], .045, cols[k % 3])
    ms = [RED(), GOLD(), mat('bblue', (.03, .2, .9), .12, .6, coat=1), mat('bpink', (.95, .1, .4), .15, .5, coat=1)]
    fl = []
    for i, y in enumerate(np.arange(12, end, 3.1)):
        a = i * 2.4
        loc = (cx(y) + 3.9 * math.cos(a), y, cz(y) + 3.9 * math.sin(a))
        o = bauble(rng.uniform(.3, .6), ms[i % 4], loc=loc, ring=False, seg=28) if i % 3 else star(.7, GOLD(), loc=loc)
        fl.append(o)
    big = star(7, glow('endstar', (1, .55, .15), 5), loc=(cx(end), end, cz(end)))
    lamp = light('POINT', (0, 0, 0), (1, .8, .7), 900, .5); lamp2 = light('POINT', (0, 0, 0), (.5, .4, 1), 2500, .5)
    ws = []
    for k, h in enumerate(CH1):
        ws.append((word('BA', 1.25 if k % 4 else 1.6, ('gold', 'ice', 'pink', 'red')[k % 4]), h, k))

    def up(t):
        y = Y(t)
        for e, r in rings:
            e.rotation_euler = (0, r * (t - T0) * 1.6, 0)
        for i, o in enumerate(fl):
            o.rotation_euler = (t * 2 + i, t * 1.5, i)
        big.rotation_euler = (0, t * 2, 0)
        p = V((cx(y), y, cz(y)))
        look(cam, p, (cx(y + 14), y + 14, cz(y + 14)), .9 * (t - T0) ** 1.5 * .35)
        lamp.location = p + V((0, 5, 1.5)); lamp2.location = p + V((0, 16, -1))
        for w, h, k in ws:      # each syllable is thrown at the lens
            dd = lerp(8, 2.6, min(max((t - h + .05) / .20, 0), 1.25))
            cam_word(cam, w, (0, -.13, .13, 0)[k % 4] * dd, (.10, .24, -.24, -.08)[k % 4] * dd, dd, (0, .25, -.25, 0)[k % 4])
            pop(w, t, h - .06, 99, .0, .06)
            if t > h + .15:
                w['root'].scale = (.0001,) * 3
            else:
                w['root'].scale = (1,) * 3
    return up, ()


# ---------- the giant tree sitting in a galaxy ----------
TH = 20.


def tree_set(wide=False):
    sky(3.0, 1.0)
    v, f = sphere_data(128, 40)
    vv = []
    for p in v:
        n = noise.noise(V(p) * 2.6) + .5 * noise.noise(V(p) * 6)
        z = p[2] * (1.0 if p[2] > 0 else 9.0 * (1 + .8 * n))
        r = 17 * (1 + .10 * n)
        vv.append((p[0] * r, p[1] * r, z * 1.0 - .55))
    isl = mesh('island', vv, f, snowground())
    tr = xmas_tree(TH, big=True); tr.location.z = .2
    # spiral galaxy disc
    rng = np.random.default_rng(7)
    n = 9000
    r = 21 + 75 * rng.random(n) ** 1.35
    arm = rng.integers(0, 3, n) * 2 * np.pi / 3
    a = arm + np.log(r / 15) * 2.6 + rng.normal(0, .23, n)
    P = np.c_[r * np.cos(a), r * np.sin(a), rng.normal(0, .8, n) - 4]
    gal = empty()
    sz = r * .0019 * rng.uniform(.6, 2.3, n)
    k = rng.random(n)
    for lo, hi, m in ((0, .4, WARM()), (.4, .75, ICE()), (.75, 1, glow('pinkl', (1, .05, .35), 5))):
        q = (k >= lo) & (k < hi)
        dots(P[q], sz[q], m, gal, 5)
    base = [pine(2.4, i) for i in range(3)]
    for b in base:
        b.location = (0, 0, -500)
    R2 = random.Random(3)
    for i in range(46):
        an = i / 46 * 6.283 + R2.uniform(-.05, .05)
        if abs((an - 4.712 + math.pi) % 6.283 - math.pi) < .55:
            continue
        o = inst(R2.choice(base), (R2.uniform(12.6, 15.5) * math.cos(an), R2.uniform(12.6, 15.5) * math.sin(an), -.15), (0, 0, i), R2.uniform(.7, 1.4))
    for i in range(7):
        an = 4.712 + (i - 3) * .62 + (.31 if i > 2 else -.31) * 1
        if abs(an - 4.712) < .5:
            continue
        house(loc=(12.1 * math.cos(an), 12.1 * math.sin(an), .05), rot=an - math.pi / 2, sc=1.35, seed=i)
    a = np.linspace(0, 6.283, 90, False)
    for q, m in ((11.3, WARM()), (11.9, ICE())):
        dots(np.c_[q * np.cos(a), q * np.sin(a), 0 * a + .42], .075, m)
    for i in range(26):  # presents
        an, q, s = R2.uniform(0, 6.283), R2.uniform(4.6, 8.6), R2.uniform(.35, .8)
        e = empty((q * math.cos(an), q * math.sin(an), .3)); e.rotation_euler = (0, 0, an * 3)
        cm = [RED(), mat('gblue', (.02, .12, .6), .3, coat=1), mat('ggreen', (.01, .28, .1), .3, coat=1), mat('gpurple', (.25, .02, .5), .3, coat=1)][i % 4]
        cube = [(x, y, z) for z in (0, 1) for x in (-.5, .5) for y in (-.5, .5)]
        F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 2, 6, 4), (1, 5, 7, 3), (0, 4, 5, 1), (2, 3, 7, 6)]
        for sx, sy, sz_, m in ((1, 1, .9, cm), (1.02, .16, .92, GOLD()), (.16, 1.02, .92, GOLD())):
            o = mesh('gift', [(x * s * sx, y * s * sy, z * s * sz_) for x, y, z in cube], F, m, False, e)
            b = o.modifiers.new('b', 'BEVEL'); b.width = .025 * s; b.segments = 2
        ball(.12 * s, GOLD(), (-.1 * s, 0, .98 * s), e, 14); ball(.12 * s, GOLD(), (.1 * s, 0, .98 * s), e, 14)
    sn = snowman(helmet=True); sn['root'].location = (0, -10.4, .42)
    key = light('SUN', (0, 0, 40), (.5, .62, 1), 1.0, .05); aim(key, (14, 18, 0))
    for an, c in ((-1.0, (1, .5, .18)), (-2.1, (1, .5, .18)), (.6, (1, .3, .5)), (2.6, (.3, .5, 1))):
        light('POINT', (9 * math.cos(an), 9 * math.sin(an), 3), c, 900, .8)
    aim(light('AREA', (26, 20, 14), (1, .1, .55), 16000, 12), (0, 0, 8))
    aim(light('AREA', (-26, 20, 14), (.05, .5, 1), 16000, 12), (0, 0, 8))
    top = light('POINT', (0, -1.6, TH * 1.03 + .2), (1, .7, .3), 700, .6)
    flakes(((-16, -24, 0), (16, 10, 26)), 1500, r=.035)
    # burst of sparks from the star
    d = rng.normal(size=(500, 3)); d /= np.linalg.norm(d, axis=1)[:, None]
    bur = dots(d * rng.uniform(.5, 1, 500)[:, None], .010 * rng.uniform(.5, 1.6, 500), glow('burst', (1, .5, .12), 7), None, 5)
    bur.location = (0, 0, TH * 1.03)
    tw = [lib._m[k].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'] for k in ('fairy0', 'fairy1', 'fairy2')]
    return dict(tree=tr, gal=gal, sn=sn, burst=bur, tw=tw)


def tree_common(S, t, t0):
    S['gal'].rotation_euler = (0, 0, t * .22)
    b = int(max(0, (t - BEAT0) / BEAT) * 2)
    for i, a in enumerate(S['tw']):
        a.default_value = (10, 8, 8)[i] * ((1.7 if b % 3 == i else .55) + .8 * kick(t))
    q = max(0, t - t0)
    r = 14 * (1 - math.exp(-q * 3.2)) + .01
    S['burst'].scale = (r * max(.001, 1 - q / 2),) * 3 if q < 2 else (.001,) * 3
    S['burst'].scale = (r,) * 3 if q < 1.2 else (.001,) * 3
    dance(S['sn'], t)


def cam_word(cam, w, x, y, dist, tilt=0., near=1.):
    """near<1 pulls the word towards the lens without changing its size on screen"""
    if near != 1:
        x, y, dist = x * near, y * near, dist * near
        w['root'].scale = (near,) * 3
    R = cam.rotation_quaternion
    w['root'].location = cam.location + R @ V((x, y, -dist))
    w['root'].rotation_mode = 'QUATERNION'
    w['root'].rotation_quaternion = R @ Quaternion((1, 0, 0), -math.pi / 2) @ Quaternion((0, 1, 0), tilt)


def shot_E():
    S = tree_set()
    cam = camera(20)
    w1 = word('MAMA', 1.0, 'gold'); w2 = word('CITAS', 1.0, 'pink'); w3 = word('DANZAR', .98, 'ice')

    def up(t):
        q = t - 13.03
        tree_common(S, t, 13.03)
        # plunge from the star down to the snowman, then swing low
        u = smooth(q / 1.25)
        a = lerp(-2.6, -math.pi / 2, u) + .20 * smooth((q - 1.0) / 1.5)
        d = lerp(7, 16.6, u) - .35 * kick(t)
        p = V((d * math.cos(a), d * math.sin(a), lerp(24.5, 1.6, u ** .8)))
        look(cam, p, (0, -5.0 * smooth((q - 1.0) / 1.5), lerp(19.5, 8.6, u)), lerp(.5, 0, u) + .05 * math.sin(q * 4))
        cam_word(cam, w1, 0, 2.55, 6, .08); cam_word(cam, w2, 0, 1.45, 6, .08); cam_word(cam, w3, 0, 2.3, 6, -.08)
        pop(w1, t, 13.36, 14.42); pop(w2, t, 13.56, 14.44); pop(w3, t, 14.60)
    return up, [(a, 'default_value') for a in S['tw']]


def shot_F():
    S = tree_set()
    cam = camera(20)
    ws = [(word('BA', 1.45 if k % 4 else 1.9, ('gold', 'ice', 'pink', 'red')[k % 4]), h) for k, h in enumerate(CH2)]

    def up(t):
        tree_common(S, t, 15.48)
        n = min(3, int((t + 1e-4 - 15.4) / BEAT) if t > 15.4 else 0)
        q = (t - 15.4) / BEAT - n
        k = kick(t)
        if n == 0:      # up under the star
            a = -1.9 + q * .7
            look(cam, (4.2 * math.cos(a), 4.2 * math.sin(a), 18.2 + q * 1.4), (0, 0, 20.2), .35 - q * .5)
        elif n == 1:    # skim up the lights
            a = -.9 - q * 1.1; z = 5.5 + q * 5
            r = 8.9 * (1 - z / 21) ** .85 + 2.6
            look(cam, (r * math.cos(a), r * math.sin(a), z), (.35 * r * math.cos(a - .5), .35 * r * math.sin(a - .5), z + 2.2), -.4 + q * .3)
        elif n == 2:    # snowman hero shot
            a = -2.0 + q * .8
            look(cam, (4.3 * math.cos(a), -10.4 + 4.3 * math.sin(a), 1.0), (0, -10.4, 1.75), .15 - .25 * q)
        else:           # straight down on the star
            look(cam, (.6, -1.5, 31 - q * 4), (0, 0, 5), q * .9)
        for i, (w, h) in enumerate(ws):
            cam_word(cam, w, (0, -1.0, 1.0, 0)[i % 4], (-2.1, 1.9, 1.2, -2.5)[i % 4], 5.2, (0, .2, -.2, 0)[i % 4], .35)
            pop(w, t, h - .05, h + .11, 0, .08)
    return up, [(a, 'default_value') for a in S['tw']]


def shot_J():
    S = tree_set()
    cam = camera(20)
    ws = [(word('BA', 1.45 if k % 4 else 1.9, ('gold', 'ice', 'pink', 'red')[k % 4]), h) for k, h in enumerate(CH3)]
    w1 = word('¡FELIZ', 1.05, 'ice'); w2 = word('NAVIDAD!', .92, 'gold')

    def up(t):
        q = t - 25.27
        tree_common(S, t, 25.89)
        u = smooth(q / 1.55)
        a = -math.pi / 2 - .5 + .75 * u
        d = lerp(15.0, 47, u ** 1.3) - .8 * kick(t)
        look(cam, (d * math.cos(a), d * math.sin(a), lerp(1.5, 19, u ** 1.4)), (0, 0, lerp(4.5, 9.0, u)), .2 * (1 - u))
        for i, (w, h) in enumerate(ws):
            cam_word(cam, w, (0, -1.0, 1.0, 0)[i % 4], (2.4, 1.9, 1.2, 2.5)[i % 4], 5.2, (0, .2, -.2, 0)[i % 4], .35)
            pop(w, t, h - .05, h + .11, 0, .08)
        cam_word(cam, w1, 0, 2.75, 6, .05); cam_word(cam, w2, 0, -2.35, 6, -.05)
        pop(w1, t, 26.16, stagger=.02); pop(w2, t, 26.30, stagger=.02)
    return up, [(a, 'default_value') for a in S['tw']]


def reindeer(par, m_line, m_star):
    """constellation reindeer, runs along -x ... returns leg empties"""
    e = empty(par=par)
    P = dict(rump=(1.0, 0, 1.25), hip=(.95, 0, .95), back=(.2, 0, 1.3), sh=(-.6, 0, 1.4), chest=(-.7, 0, .9), belly=(.2, 0, .8),
             neck=(-1.0, 0, 1.85), head=(-1.15, 0, 2.2), nose=(-1.65, 0, 2.02), jaw=(-1.2, 0, 1.92), tail=(1.25, 0, 1.45),
             a1=(-1.0, .22, 2.6), a2=(-1.2, .4, 3.0), a3=(-.7, .38, 2.95), b1=(-1.0, -.22, 2.6), b2=(-1.2, -.4, 3.0), b3=(-.7, -.38, 2.95), a4=(-1.45, .3, 2.7), b4=(-1.45, -.3, 2.7))
    L = 'rump-back back-sh sh-neck neck-head head-nose nose-jaw jaw-chest chest-belly belly-hip hip-rump rump-tail sh-chest back-belly head-a1 a1-a2 a1-a3 head-b1 b1-b2 b1-b3 a1-a4 b1-b4'.split()
    for l in L:
        a, b = l.split('-')
        tube([P[a], P[b]], .022, m_line, e, res=2)
    dots([v for k, v in P.items() if k != 'nose'], .062, m_star, e, 10)
    ball(.14, glow('nose', (1, .02, .02), 8), P['nose'], e, 16)
    legs = []
    for i, (x, z, y) in enumerate(((.95, .95, .14), (.95, .95, -.14), (-.68, .92, .14), (-.68, .92, -.14))):
        j = empty((x, y, z), e)
        k = empty((0, 0, -.5), j)
        tube([(0, 0, 0), (0, 0, -.5)], .022, m_line, j, res=2); tube([(0, 0, 0), (0, 0, -.5)], .022, m_line, k, res=2)
        dots([(0, 0, 0), (0, 0, -.5)], .055, m_star, k, 8)
        legs.append((j, k, i))
    return e, legs


def shot_G():
    """constellation reindeer pull the snowman's sleigh; shades drop on STYLE"""
    sky(5.2, 1.1)
    team = empty()
    ln, stt = glow('cline', (.08, .38, 1), 1.6), glow('cstar', (.75, .88, 1), 6)
    rd = []
    for i in range(3):
        for s in (-1, 1):
            e, legs = reindeer(team, ln, stt)
            e.location = (-4.2 - i * 3.6, s * .85, 0)
            rd.append((e, legs, i * 1.3 + (s > 0) * .8))
    for s in (-1, 1):
        q = np.linspace(-13, -1.3, 40)
        dots(np.c_[q, 0 * q + s * .55, 1.0 + .08 * np.sin(q * 2)], .035, WARM(), team, 6)
    # sleigh: smooth swept body
    sl = empty((.6, 0, .35), team)
    prof = [(-1.5, .95), (-1.45, .55), (-1.2, .3), (-.5, .2), (.6, .2), (1.15, .35), (1.4, .8), (1.5, 1.5), (1.72, 1.75)]
    for s in (-1, 1):
        n = len(prof)
        top = [(x, s * .75, min(z + .05, 9)) for x, z in prof]
        upz = [1.05, .95, .85, .8, .85, 1.0, 1.3, 1.62, 1.8]
        vs = [(x, s * y, z) for y in (.72, .8) for x, z in prof] + [(x, s * y, max(z, u)) for y in (.72, .8) for (x, z), u in zip(prof, upz)]
        fs = []
        for i in range(n - 1):
            fs += [(i, i + 1, 2 * n + i + 1, 2 * n + i), (n + i, 3 * n + i, 3 * n + i + 1, n + i + 1), (2 * n + i, 2 * n + i + 1, 3 * n + i + 1, 3 * n + i)]
        mesh('side', vs, fs, RED(), True, sl)
        tube([(x, s * .77, max(z, u) + .02) for (x, z), u in zip(prof, upz)], .055, GOLD(), sl)
        tube([(-2.0, s * .6, .25), (-1.95, s * .6, 0), (-1.7, s * .6, -.12), (0, s * .6, -.15), (1.5, s * .6, -.12)], .05, GOLD(), sl)
        for x in (-.8, .8):
            tube([(x, s * .6, -.13), (x, s * .65, .3)], .04, GOLD(), sl)
        dots([(x, s * .83, max(z, u) - .14) for (x, z), u in zip(prof, upz)], .045, WARM(), sl)
    mesh('floor', [(x, s * .78, z) for x, z in prof for s in (-1, 1)], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(prof) - 1)], RED(), True, sl)
    bag = ball(.85, mat('bag', (.2, .06, .02), .8), (.85, 0, 1.0), sl, 40, (.75, .8, 1.05))
    for i in range(7):
        ball(.2, [RED(), GOLD(), mat('bblue', (.03, .2, .9), .12, .6, coat=1)][i % 3], (.85 + .35 * math.cos(i * 2.4), .35 * math.sin(i * 2.4), 1.8), sl, 20)
    s = snowman(sl); s['root'].location = (-.35, 0, .3); s['root'].rotation_euler = (0, 0, -math.pi / 2)
    # shades
    sh = empty((0, 0, 0), s['head'])
    lens = mat('lens', (.003, .003, .006), .05, coat=1)
    for x in (-.145, .145):
        ball(.125, lens, (x, -.345, 0), sh, 28, (1, .25, .82))
        tube([(x + .125 * math.cos(a), -.358, .102 * math.sin(a)) for a in np.linspace(0, 6.283, 26)[:-1]], .016, GOLD(), sh, True)
        tube([(x * 1.8, -.34, .02), (x * 2.35, -.05, .04)], .016, GOLD(), sh)
    tube([(-.04, -.37, .02), (.04, -.37, .02)], .016, GOLD(), sh)
    # sparkle wake
    rng = np.random.default_rng(6)
    x = rng.uniform(2, 34, 900)
    wake = np.c_[x, rng.normal(0, .5 + x * .04), rng.normal(0, .3 + x * .035) + .4]
    dots(wake[:450], rng.uniform(.02, .07, 450), WARM(), team, 5); dots(wake[450:], rng.uniform(.02, .07, 450), ICE(), team, 5)
    # snowy planet limb below
    v, f = sphere_data(160, 80)
    pl = mesh('limb', v * 60, f, mat('limbm', (.25, .45, .95), .5), loc=(-6, 22, -68))
    P = v[(v[:, 2] > .5) & (np.random.default_rng(1).random(len(v)) < .5)] * 60.1
    dots(P + np.random.default_rng(2).normal(0, .5, P.shape), .13, WARM(), pl, 5)
    moon = ball(9, glow('moon', (1, .82, .55), 1.5), (-34, 70, 24), seg=64)
    aim(light('AREA', (-7, -6, 6), (.7, .82, 1), 1100, 4, team), (0, 0, 1)); aim(light('AREA', (5, 6, 4), (1, .15, .6), 1400, 4, team), (0, 0, 1))
    aim(light('AREA', (-4, 7, 3), (1, .6, .25), 900, 4, team), (0, 0, 1))
    w1 = word('EL', 1.0, 'ice'); w2 = word('STYLE', 1.18, 'gold')
    cam = camera(24)

    def up(t):
        q = t - 17.63
        team.location = (0, 0, .25 * math.sin(q * 2.6)); team.rotation_euler = (0, .07 * math.sin(q * 2.2), 0)
        for e, legs, ph in rd:
            c = 2 * math.pi * (t - BEAT0) / BEAT + ph
            e.location.z = .22 * math.sin(c)
            e.rotation_euler = (0, .09 * math.cos(c), 0)
            for j, k, i in legs:
                a = c + (0 if i < 2 else 2.4) + (i % 2) * .5
                j.rotation_euler = (0, .75 * math.sin(a), 0); k.rotation_euler = (0, (-.6 if i < 2 else .7) * (1 + math.cos(a)) * .7, 0)
        dance(s, t, .6)
        d = ease_out_back((t - 19.50) / .16, 1.2) if t > 19.5 else 0
        sh.location = (0, 0, lerp(1.7, .30, d)); sh.scale = (1, 1, 1) if t > 19.45 else (.001,) * 3
        # fly past the reindeer, land on the face
        u, z = smooth(q / 1.75), smooth((t - 18.75) / .7)
        p = V((lerp(-17.5, -4.6, u), lerp(-5.8, -3.1, u), lerp(-.2, 2.3, u)))
        tg = V((lerp(-9.5, 0, u), 0, lerp(2.0, 2.1, u)))
        p = p.lerp(V((-3.5 - .15 * kick(t), -1.0, 2.35)), z); tg = tg.lerp(V((.2, 0, 2.12)), z)
        look(cam, p + team.location * .8, tg + team.location, lerp(-.3, .06, u))
        cam_word(cam, w1, 0, 1.02, 1.9, .08); cam_word(cam, w2, 0, -.80, 1.9, -.06)
        for w in (w1, w2):
            w['root'].scale = (.33,) * 3
        pop(w1, t, 19.33, 20.32); pop(w2, t, 19.52, 20.34)
    return up, ()


def shot_H():
    """three snowmen dance on the moon under a mirror-ball bauble"""
    sky(1.6, 1.0)
    v, f = sphere_data(200, 100)
    rng = np.random.default_rng(9)
    cr = rng.normal(size=(70, 3)); cr[:, 2] = np.abs(cr[:, 2]) * 1.2; cr /= np.linalg.norm(cr, axis=1)[:, None]
    cs = rng.uniform(.04, .15, 70)
    keep = np.linalg.norm(cr - (0, -.12, .99), axis=1) > cs + .26
    r = np.array([14 + .12 * noise.noise(V(p) * 7) for p in v])
    for c, q in zip(cr[keep], cs[keep]):
        d = np.linalg.norm(v - c, axis=1) / q
        r += np.where(d < 1, -.55 * q * 7 * (1 - d ** 2) * .5, 0) + .10 * np.exp(-((d - 1.05) / .12) ** 2) * q * 9
    mesh('moon', v * r[:, None], f, snowground('moong', (.55, .58, .85)), loc=(0, 0, -14))
    S = []
    for x, y, k in ((0, -.6, 1.0), (-1.75, 1.1, .8), (1.75, 1.1, .8)):
        s = snowman(); s['root'].location = (x, y, -.08 - .036 * (x * x + y * y)); s['k'] = k
        h = empty(s['root'].location); s['root'].parent = h; s['root'].location = (0, 0, 0); h.scale = (k,) * 3; s['h'] = h
        S.append(s)
    # mirror ball, flat facets
    vb, fb = sphere_data(30, 16)
    mb = mesh('mirror', vb * 1.0, fb, mat('mirror', (.9, .92, 1), .06, 1), False, loc=(0, .8, 5.6))
    tube([(0, .8, 6.6), (0, .8, 14)], .02, GOLD())
    lathe([(.16, .97), (.17, 1.12), (.13, 1.14), (.001, 1.14)], GOLD(), mb)
    a = np.linspace(0, 6.283, 70, False)
    for q, m in ((3.4, WARM()), (4.0, glow('pinkl', (1, .05, .35), 5)), (4.6, ICE())):
        dots(np.c_[q * np.cos(a), q * np.sin(a), .05 - .036 * q * q + 0 * a], .06, m)
    for i in range(12):
        an = i / 12 * 6.283 + .26
        if abs((an - 4.712 + math.pi) % 6.283 - math.pi) < .6:
            continue
        x = xmas_tree(2.6, seed=i); q = 6.1
        x.location = (q * math.cos(an), q * math.sin(an), -.036 * q * q - .15); x.rotation_euler = (.42 * -math.sin(an), .42 * math.cos(an), 0)
    spots = []
    for i, c in enumerate(((1, .1, .5), (.1, .5, 1), (1, .6, .15), (.5, .15, 1))):
        l = light('SPOT', (0, .5, 7.5), c, 2600, .15); l.data.spot_size = .55; l.data.spot_blend = .5
        spots.append(l)
    aim(light('AREA', (-3, -7, 5), (.85, .9, 1), 420, 3), (0, 0, 1))
    aim(light('AREA', (6, 6, 4), (1, .15, .6), 900, 3), (0, 0, 1)); aim(light('AREA', (-6, 6, 4), (.1, .5, 1), 900, 3), (0, 0, 1))
    flakes(((-6, -7, -1), (6, 6, 9)), 700, r=.018)
    w1 = word('BAILAS', 1.0, 'pink', loc=(0, -.2, 3.55)); w2 = word('UNA', .7, 'ice', loc=(0, -2.2, 3.6)); w3 = word('CHIMBA', 1.0, 'gold', loc=(0, -.2, 3.55))
    w2['root'].location = (0, -.2, 4.55)
    cam = camera(24)

    def up(t):
        q = t - 20.4
        for i, s in enumerate(S):
            dance(s, t, 1.35)
            b = (t - BEAT0) / BEAT
            j = abs(math.sin(b * math.pi)) * .28
            s['root'].location = (0, 0, j)
            full = smooth((t - 21.6) / .5) if i else 1
            s['root'].rotation_euler = (0, 0, (2 * math.pi * smooth((t - 21.98) / .5)) * (1 if i != 1 else -1) + .25 * math.sin(b * math.pi))
        mb.rotation_euler = (0, 0, t * 1.6); mb.location.z = 5.6 + .1 * kick(t)
        for i, l in enumerate(spots):
            an = t * 2.4 + i * math.pi / 2
            l.rotation_euler = (V((3.0 * math.cos(an), 3.0 * math.sin(an), 0)) - l.location).to_track_quat('-Z', 'Y').to_euler()
        u = smooth(q / 1.1)
        a = lerp(-2.35, -1.25, smooth(q / 2.5))
        d = lerp(3.6, 7.2, u) - .3 * kick(t)
        look(cam, (d * math.cos(a), d * math.sin(a), lerp(.35, 1.15, u)), (0, 0, lerp(1.6, 2.35, u)), .12 * math.sin(q * 2.5))
        a2 = a + math.pi / 2
        for w in (w1, w2, w3):
            w['root'].rotation_euler = (0, 0, a2 * .8)
        pop(w1, t, 21.38, 21.98); pop(w2, t, 21.86, stagger=.02); pop(w3, t, 22.08)
    return up, ()


def shot_I():
    """whip between three ornament worlds"""
    sky(2.7, 1.1)
    X = [V((-26, 10, -6)), V((0, 0, 0)), V((25, 12, 7))]
    col = [mat('pl0', (.01, .06, .55), .14, .4, coat=1), mat('pl1', (.9, .06, .30), .14, .4, coat=1), stripes('pl2', (.8, .85, .95), (.6, .005, .02), .42, .0)]
    st = [GOLD(), GOLD(), GOLD()]
    B = []
    for i, (x, m) in enumerate(zip(X, col)):
        b = bauble(3.2, m, loc=x)
        for z in (-.55, .55) if i != 1 else (-.8, 0, .8):
            n = 9
            for a in np.linspace(0, 6.283, n + 1)[:-1]:
                c = math.sqrt(1 - (z * .7) ** 2)
                p = V((3.21 * c * math.cos(a + z), 3.21 * c * math.sin(a + z), 3.21 * z * .7))
                if i == 1:
                    ball(.22, GOLD(), p, b, 16)
                else:
                    s = star(.62 if i == 0 else .5, st[i], b, p, .1)
                    s.rotation_mode = 'QUATERNION'; s.rotation_quaternion = p.to_track_quat('Y', 'Z')
        B.append(b)
        aim(light('AREA', x + V((-6, -8, 6)), (.9, .93, 1), 1500, 4), x)
        aim(light('AREA', x + V((7, 6, 2)), (1, .15, .6), 2600, 4), x); aim(light('AREA', x + V((-7, 6, 0)), (.05, .5, 1), 2600, 4), x)
    s = snowman(); s['root'].location = X[1] + V((0, 0, 3.9)); s['root'].scale = (.9,) * 3
    rng = np.random.default_rng(1)
    ms = [RED(), GOLD(), mat('bblue', (.03, .2, .9), .12, .6, coat=1)]
    small = [bauble(rng.uniform(.25, .8), ms[i % 3], loc=(rng.uniform(-32, 32), rng.uniform(9, 26), rng.uniform(-14, 16)), ring=False, seg=28) for i in range(34)]
    flakes(((-34, -9, -14), (34, 12, 14)), 1500, r=.03)
    cam = camera(24)
    W = [word('EUROPEAS', .86, 'ice'), word('LATINAS', 1.0, 'gold'), word('GRINGAS', .98, 'red')]
    for w, x in zip(W, X):
        w['root'].location = x + V((0, -4.6, -1.2))
    hits = (23.10, 23.78, 24.62); wh = (23.56, 24.30)

    def up(t):
        q = t - 22.83
        dance(s, t)
        for i, b in enumerate(B):
            b.rotation_euler = (.12, .1 * (1 - i), t * .9 + i)
            k = 1 + .05 * kick(t); b.scale = (k,) * 3
        for i, b in enumerate(small):
            b.rotation_euler = (t + i, t * .7, i)
        c = X[0].lerp(X[1], smooth((t - wh[0]) / .26)).lerp(X[2], smooth((t - wh[1]) / .30))
        swing = math.sin(q * 2.2) * 1.3
        d = 11.2 - .5 * kick(t) + 5 * math.exp(-q * 7)
        look(cam, c + V((swing, -d, 1.0 - .4 * q)), c + V((0, 0, .3)), .16 * math.cos(q * 2.6))
        for w, h, e in zip(W, hits, (99, 99, 99)):
            pop(w, t, h, e, .022, .15)
            w['root'].rotation_euler = (0, 0, .12 * math.sin(t * 3))
    return up, ()


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]
    name, out, width, spp = a[0], a[1], int(a[2]), int(a[3])
    sel = a[4] if len(a) > 4 else 'all'
    f0, f1 = SHOTS[name]
    if sel == 'all':
        frames = range(f0, f1)
    elif '-' in sel:
        x, y = map(int, sel.split('-')); frames = range(max(x, f0), min(y, f1))
    else:
        frames = [int(x) for x in sel.split(',')]
    sc = reset(width, width * 16 // 9, spp)
    lib.FONT = bpy.data.fonts.load(os.path.join(ASSETS, 'TitanOne-Regular.ttf'))
    up, extra = globals()['shot_' + name]()
    bake(up, f0, f1, extra)
    os.makedirs(out, exist_ok=True)
    import time
    for f in frames:
        p = os.path.join(out, 'f%04d.png' % f)
        if os.path.exists(p) and sel == 'all':
            continue
        t0 = time.time()
        sc.frame_set(f)
        sc.render.filepath = p
        bpy.ops.render.render(write_still=True)
        print('FRAME', name, f, round(time.time() - t0, 1), flush=True)
