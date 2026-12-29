"""All 3D shots of the video. Each shot is a function t -> frame state (t = seconds since the shot starts, always called in order)."""
import math, random
from anim import *
from game import FORM

BOOTS = [0x15161a, 0xf2f2f2, 0xff5a1f, 0x19d3ff, 0xd6ff3a, 0xff3d8b]
K_PIX = dict(base=0x1f5fe8, second=0x35c8ff, trim=0xffffff, shorts=0xf6f6f6, socks=0x1f5fe8, pattern="pixel", word="PIXELIA")
K_BEL = dict(base=0xd8202c, second=0x8c0f1a, trim=0xffd23c, shorts=0x16161a, socks=0xd8202c, pattern="stripes", word="BELGIUM")
K_GKH = dict(base=0x16b36a, second=0x0c7a47, trim=0xffffff, shorts=0x16b36a, socks=0x16b36a, pattern="chev", word="PIXELIA")
K_GKA = dict(base=0xf0b429, second=0xd08a10, trim=0x16161a, shorts=0xf0b429, socks=0xf0b429, pattern="chev", word="BELGIUM")
K_ROV = dict(base=0x8a6a44, second=0x5c4227, trim=0xefe2bd, shorts=0x4a3822, socks=0x8a6a44, pattern="hoops", word="ROVERS")
K_ROY = dict(base=0xf4f4f6, second=0xe0ac28, trim=0x1c1c28, shorts=0xf4f4f6, shortsTrim=0xe0ac28, socks=0xf4f4f6, pattern="sash", word="ROYAL")
K_P2 = dict(K_BEL, word="PLAYER 2")
NUMS = [1, 2, 4, 5, 3, 6, 8, 10, 7, 9, 11]
NH = ["MURO", "COSTA", "ADEBAYO", "STONE", "LINDT", "MORENO", "KOVAC", "RIVA", "ZANE", "VOLTA", "OKORO"]
NA = ["PEETERS", "MAES", "CLAES", "WOUTERS", "LAMBERT", "SIMON", "DELVAUX", "DUBOIS", "NOEL", "BRANT", "HENDRIK"]
LOOKH, HAIRH = [4, 1, 7, 6, 5, 0, 2, 8, 9, 3, 1], [0, 1, 7, 6, 5, 4, 2, 0, 1, 3, 1]
LOOKA, HAIRA = [2, 6, 0, 9, 5, 4, 8, 5, 3, 1, 7], [5, 4, 0, 1, 2, 6, 5, 2, 7, 1, 1]


def man(team, i, lod=1, kit=None, **k):
    gk = i == 0
    base = kit or ((K_GKH if gk else K_PIX) if team == 0 else (K_GKA if gk else K_BEL))
    r = random.Random(team * 50 + i)
    b = r.choice(BOOTS)
    return dict(look=(LOOKH, LOOKA)[team][i], hair=(HAIRH, HAIRA)[team][i], gk=gk, lod=lod, height=1.78 + r.random() * 0.14,
                kit=dict(base, num=NUMS[i], name=(NH, NA)[team][i]), boots=[b, 0x111111 if b != 0x15161a else 0xffffff], **k)


VOLTA = man(0, 9); DUBOIS = man(1, 7); MURO = man(0, 0); PEET = man(1, 0)
CAST22 = [man(t, i, 0) for t in (0, 1) for i in range(11)]
CLUB22 = [man(0, i, 0, dict(K_ROV)) if i else man(0, 0, 0) for i in range(11)] + [man(1, i, 0) for i in range(11)]
TRIO = [VOLTA, DUBOIS, MURO, PEET, man(0, 2), man(1, 4), man(0, 7), man(1, 9)]          # slots 0..7 for close shots
SIM_T = {}


def st(t, c, a, b=None, _k=None, **k):
    k.update(_k or {})
    d = dict(t=round(t + k.pop("t0", 3.0), 3), cam=c, a=a, b=b, u=-1, hype=0.4, scr=dict(s=[0, 0], time="12'"))
    d.update(k)
    return d


def dribble(x, y, d, phase, v):
    """Ball pushed in front of the runner, one touch per stride."""
    f = 0.55 + 0.45 * abs(math.sin(phase * math.pi))
    return [round(x + math.cos(d) * f + 0.12 * math.sin(d), 3), round(y + math.sin(d) * f, 3), 0, round(phase * stride(v) / 0.13, 2), d]


# ------------------------------------------------------------------ hero moments
def hero_run(t, dur=2.0, x0=58, y=33, v=6.6, **k):
    x = x0 + v * t
    ph = v * t / stride(v)
    a = [[0, x, y, 0, v, ph, None, 0, 1], [1, x - 2.6, y + 1.5, -0.05, v * 1.02, ph + 0.4, None, 0, 1], [5, x - 4.6, y - 2.0, 0.05, v, ph + 0.7, None, 0, 1], [6, x - 7, y + 4.4, 0, v, ph + .2, None, 0, 1]]
    u = t / dur
    c = shaky(cam([x + lerp(5.4, 3.5, ss(u)), lerp(0.55, 1.35, ss(u)), y + lerp(2.6, 1.0, ss(u))], [x + 0.1, lerp(0.95, 1.4, ss(u)), y + 0.05], lerp(40, 30, u), lerp(-4, 2, u)), t, 0.008)
    return st(t, c, a, dribble(x, y, 0, ph, v), dof=[lerp(5.8, 3.6, ss(u)), 0.6], hype=0.7, _k=k)


def duel(t, dur=1.6, x0=60, y=36, v=6.8, **k):
    """Side-on sprint duel."""
    x = x0 + v * t; ph = v * t / stride(v)
    a = [[0, x, y, 0.02, v, ph, None, 0, 1], [1, x - 0.7, y - 0.95, 0.03, v, ph + 0.45, None, 0, 1]]
    c = shaky(cam([x + 1.4, 0.8, y + 6.0 - 0.8 * t], [x + 0.2, 1.0, y], 30), t)
    return st(t, c, a, dribble(x, y, 0, ph, v), dof=[5.8, 0.5], hype=0.6, _k=k)


def portraits(t, dur, slots, z=36, gap=1.25, **k):
    """Slow dolly past a row of faces."""
    a = [[s, 52.5 + (j - (len(slots) - 1) / 2) * gap, z - (j % 2) * 0.45, PI / 2 + (0.10 if j % 2 else -0.10), 0, 0, "crossed" if j % 3 == 1 else None, 0.4 + 0.3 * math.sin(t), 1] for j, s in enumerate(slots)]
    w = (len(slots) - 1) / 2 * gap
    x = 52.5 + lerp(-w, w, cl(t / dur))
    return st(t, cam([x + 0.35, 1.68, z + 2.5], [x, 1.62, z - 0.2], 27), a, dof=[2.6, 0.75], _k=k)


def trophy_spin(t, dur, z=44, **k):
    u = t / dur
    a = 0.9 + 0.5 * u
    r = lerp(2.0, 1.25, ss(u))
    return st(t, cam([52.5 + r * math.cos(a), lerp(1.0, 1.35, u), z + r * math.sin(a)], [52.5, 1.24, z], 27, lerp(-3, 1, u)), [], trophy=dict(p=[52.5, 1.0, z], r=t * 1.3, s=1.25), dof=[r, 0.7], _k=k)


def kit_show(t, dur, slot=0, z=40, act="crossed", r0=3.6, r1=2.7, smoke=1, **k):
    u = cl(t / dur)
    r = lerp(r0, r1, ss(u)); an = PI / 2 + lerp(0.5, -0.25, u)
    return st(t, orbit(52.5, z, r, lerp(1.0, 1.55, u), an, lerp(1.15, 1.42, u), 30), [[slot, 52.5, z, PI / 2, 0, 0, act, cl(t / 1.1), 1]], smoke=smoke, dof=[r, 0.6], _k=k)


# ------------------------------------------------------------------ penalties
def pen(t, team=0, gy=36.6, gz=1.0, result="goal", view="behind", tk=1.45, right=True, celebrate=True, slots=(0, 3), **k):
    """One penalty at the right-hand goal; contact at tk. slots = (taker, keeper)."""
    tr = 1.02
    tx, ty = 93.35, 33.82
    sx, sy = 90.6, 32.3
    th = math.atan2(ty - sy, tx - sx)
    q = cl((t - (tk - tr)) / (tr - 0.12))
    v = 3.6 * min(1, q * 4) if q < 1 else 0.4
    pt = [slots[0], lerp(sx, tx, q ** 1.25), lerp(sy, ty, q ** 1.25), th * (1 - 0.6 * q), v, 0.15 + 2.6 * q ** 1.25 / 2.2, None, 0, 1]
    if tk - 0.30 <= t < tk + 0.30:
        u = (t - tk + 0.30) / 0.56; pt[6], pt[7], pt[8] = "kick", cl(u), cl(min(u, 1.07 - u) / 0.15); pt[3] = th * 0.4 + (gy - 34) * 0.02
    fl = 0.52
    gx = 106.35 if result == "goal" else (104.95 if result == "post" else 103.9)
    if t < tk:
        b = [94, 34, 0, 0, 0]
    else:
        u = (t - tk) / fl
        if u < 1:
            b = [lerp(94, gx, u), lerp(34, gy, u), gz * u + 0.7 * u * (1 - u), u * 60, 0]
        elif result == "goal":
            w = t - tk - fl; h = max(0, gz - 4.9 * w * w); b = [gx - min(0.35, w * 0.8), gy, h, 60, 0]
        else:
            w = t - tk - fl; b = [gx - 6.5 * w * math.exp(-w * 0.4), gy + (3.4 if gy > 34 else -3.4) * w * (1 if result == "save" else -0.7), max(0, gz + 1.2 * w - 4.9 * w * w), 60 - w * 30, PI]
    save = result == "save"
    dy = (gy - 34) * (1 if save else (-1 if result == "goal" else 0.8))
    ku = cl((t - tk + 0.05) / 1.05)
    kp = [slots[1], 104.5 - 0.35 * ku, 34 + dy * 0.42 * ss(ku * 2), PI, 0, 0, "bounce", t, 1]
    if t > tk - 0.05:
        kp[6], kp[7] = ("dive" if dy > 0 else "dive~"), ku
    if t > tk + fl + 0.25 and result == "goal" and celebrate:
        w = t - tk - fl - 0.25; pt[6], pt[7], pt[8] = "jump", w, cl(w / 0.25); pt[3] = th + w * 1.2
    if t > tk + fl + 0.2 and result in ("post", "save"):
        w = t - tk - fl - 0.2; pt[6], pt[7], pt[8] = "despair", cl(w / 1.0), cl(w / 0.3)
    if view == "behind":
        c = cam([lerp(86.2, 87.4, cl(t / 2)), 1.35, 32.4 + 0.2 * t], [101, 1.25, 34], 34); dof = [6.2, 0.25]
    elif view == "net":
        c = cam([109.4, 1.1, 34 - (gy - 34) * 0.45], [97, 1.15, 34 + (gy - 34) * 0.12], 44); dof = None
    elif view == "side":
        c = cam([96.5, 1.3, 42.4], [lerp(94, 101, ss((t - tk + 0.2) / 0.7)), 1.2, 34], 38); dof = [9, 0.3]
    elif view == "face":
        c = cam([97.6, 0.5, 34.9], [92.4, 1.2, 33.3], 26); dof = [5, 0.6]
    elif view == "tv":
        c = cam([84, 9, 60], [99.5, 0.9, 34], 21); dof = None
    d = st(t, shaky(c, t, 0.004), [pt, kp], b, hype=0.35 if t < tk + 0.5 else (1.0 if result == "goal" else 0.6), _k=k)
    if dof:
        d["dof"] = dof
    return d


# ------------------------------------------------------------------ moves
def slide_tackle(t, **k):
    """Blue runs with the ball, red slides in and wins it. Contact at 0.85 s."""
    v = 6.2; tc = 0.85; x = 52 + v * t; y = 34
    hit = max(0, t - tc)
    vb = v * math.exp(-hit * 1.6)
    x = 52 + v * min(t, tc) + (v / 1.6) * (1 - math.exp(-hit * 1.6))
    a0 = [0, x, y, 0, vb, x / stride(v), None, 0, 1]
    if hit > 0:
        a0[6], a0[7], a0[8] = "header", cl(0.35 + hit * 0.8), cl(hit / 0.18)
    cx = 52 + v * tc + 0.8
    s = lerp(6.8, 0, cl(t / tc)) if t < tc else -(2.6 * (1 - math.exp(-hit * 1.8)))
    dx, dy = 0.62, 0.78                                              # comes in from the near side
    px, py = cx + dx * s, y + 0.25 + dy * s
    d = math.atan2(-dy, -dx)
    u = cl((t - tc + 0.45) / 1.7)
    a1 = [1, px, py, d, 6.5 if t < tc - 0.45 else 0, px / 3.6, "slide" if u > 0 else None, u, cl(u / 0.06)]
    b = dribble(x, y, 0, x / stride(v), v) if t < tc else [cx - 0.3 - 7 * hit * math.exp(-hit * 0.6), y - 5.5 * hit * math.exp(-hit * 0.6), 0.25 * abs(math.sin(hit * 5)) * math.exp(-hit * 2), hit * 40, d]
    return st(t, shaky(cam([cx + 1.6, 0.55, y + 5.6], [lerp(x, cx, 0.6), 0.75, y], 36), t, 0.006), [a0, a1], b, dof=[5.8, 0.4], _k=k)


def diving_header(t, tc=0.85, **k):
    """Cross from the right, contact at tc."""
    u = cl((t - tc + 0.62) / 1.25)
    x = 96.2 + 4.2 * (cl(t / tc) - 1) + 1.2 * cl((t - tc) / 0.5); y = 32.6
    a = [0, x, y, 0.1, 6 if u == 0 else 0, x / 3.4, "header" if u > 0 else None, u, cl(u / 0.1)]
    if t < tc:
        q = t / tc; b = [lerp(99, 97.45, q), lerp(50, 32.75, q), lerp(1.2, 1.12, q) + 6.5 * q * (1 - q), t * 20, -PI / 2]
    else:
        q = min(1, (t - tc) / 0.42); w = max(0, t - tc - 0.42); b = [lerp(97.45, 106.3, q), lerp(32.75, 36.4, q), max(0, lerp(1.12, 0.9, q) - 4.9 * w * w), 40 + q * 20, 0.3]
    kp = [3, 104.3, 33.6, PI, 0, 0, "bounce" if t < tc else "dive", t if t < tc else cl((t - tc) / 0.9), 1]
    df = [1, x - 1.5, y - 1.4, 0.2, 3.5, t * 1.2, None, 0, 1]
    return st(t, shaky(cam([92.4, 0.75, 38.6], [98.6, 1.0, 33.2], 40), t, 0.005), [a, kp, df], b, dof=[7, 0.25], hype=0.9 if t > tc + .4 else .5, _k=k)


def knee_slide(t, dur=2.0, act=True, **k):
    s = 5.5 * t if t < 0.45 else 5.5 * 0.45 + 5.5 / 1.8 * (1 - math.exp(-(t - 0.45) * 1.8))
    x, y = 96 + s * 0.72, 56 + s * 0.62
    d = math.atan2(0.62, 0.72); u = cl((t - 0.4) / 1.8)
    a = [[0, x, y, d, 5.5 if t < 0.45 else 0, s / 3, "kneeslide" if u > 0 else None, u, cl(u / 0.08)]]
    for j, sl in enumerate((4, 6)):
        r = max(0, t - 0.15) * 5.8
        a.append([sl, 90.5 + j * 1.2 + r * 0.70, 53.5 - j * 2.2 + r * 0.6, d, 5.8, r / 3.4 + j * .4, None, 0, 1])
    return st(t, shaky(cam([x + 3.6, 0.45, y + 2.1], [x - 0.1, 0.9, y], 36), t, 0.008), a, None, hype=1, smoke=1, dof=[4.2, 0.5], _k=k)


def bicycle(t, view=0, tc=1.25, **k):
    """Overhead kick; contact at tc (u = 0.5 of a 1.35 s action)."""
    u = cl((t - tc + 0.675) / 1.35)
    x, y = 95.2, 34.2
    a = [0, x - 0.25 * (1 - u), y, PI, 0, 0, "bicycle", u, 1]
    cxp, czp = x + 0.35, 2.2
    if t < tc:
        q = t / tc; b = [lerp(90, cxp, q), lerp(58, y, q), lerp(0.4, czp, q) + 11 * q * (1 - q), t * 16, -PI / 2]
    else:
        q = min(1, (t - tc) / 0.48); w = max(0, t - tc - 0.48); b = [lerp(cxp, 106.4, q), lerp(y, 31.3, q), max(0, lerp(czp, 1.75, q) - 4.9 * w * w), 30 + q * 50, -0.25]
    kp = [3, 104.4, 33.6, PI, 0, 0, "bounce" if t < tc + .1 else "dive~", t if t < tc + .1 else cl((t - tc - .1) / 0.95), 1]
    df = [1, x - 2.0, y - 1.7, 0.4, 1.0, t * .5, None, 0, 1]
    df2 = [5, x + 1.2, y + 3.2, PI + 0.8, 0.6, t * .5, None, 0, 1]
    if view == 0:
        c = cam([90.6, 1.0, 41.8], [96.6, 1.55, 34], 41); dof = [8.6, 0.25]
    elif view == 1:                                                   # replay: orbit, low
        an = lerp(1.9, 1.05, cl((t - tc + 0.7) / 1.3)); c = cam([x + 5.6 * math.cos(an), 0.9, y + 5.6 * math.sin(an)], [x + 0.1, 1.65, y], 34); dof = [5.6, 0.55]
    else:                                                             # replay: from inside the goal
        c = cam([108.6, 1.35, 33.4], [96.4, 1.6, 33.7], 34); dof = None
    d = st(t, shaky(c, t, 0.004), [a, kp, df] + ([df2] if view != 1 else []), b, hype=1.0 if t > tc + 0.45 else 0.55, _k=k)
    if dof:
        d["dof"] = dof
    return d


# ------------------------------------------------------------------ team shots
def walkout(t, dur, **k):
    """Two lines come out of the tunnel (cast = CAST22)."""
    a = []
    for tm in (0, 1):
        for i in range(8):
            y = 77.5 + i * 1.7 - 1.7 * t; a.append([tm * 11 + (0 if i == 0 else i + 1), 51.4 + tm * 2.2, y, -PI / 2, 1.7, 1.7 * t / stride(1.7) + i * 0.27 + tm * 0.5, None, 0, 1])
    u = t / dur
    return st(t, cam([lerp(50.2, 52.0, u), lerp(1.0, 1.5, u), lerp(70.8, 66.5, u)], [52.5, 1.35, 82], 36), a, smoke=1, hype=0.8, dof=[8, 0.25], _k=k)


def anthem(t, dur, slots=(2, 0, 6, 4), **k):
    a = [[s, 50.2 + j * 0.86, 40, PI / 2, 0, 0, "anthem", cl(t / 2), 1] for j, s in enumerate(slots)]
    x = lerp(50.6, 52.6, t / dur)
    return st(t, cam([x + 1.4, 1.6, 42.4], [x - 0.35, 1.52, 40], 29), a, dof=[2.7, 0.7], smoke=1, hype=0.3, _k=k)


def huddle_lift(t, dur, view=0, cf=1.0, **k):
    """Trophy lift with the team jumping around (cast = TEAM)."""
    u = cl(t / 1.0)
    a = [[0, 52.5, 40, PI / 2, 0, 0, "lift", u, 1]]
    ps = [(-1.15, .1), (1.15, .05), (-2.2, .5), (2.25, .45), (-.65, -1.05), (.7, -1.1), (-1.8, -.95), (1.85, -1.0), (-3.1, -.2), (3.1, -.3)]
    for j, (dx, dz) in enumerate(ps):
        a.append([j + 1, 52.5 + dx, 40 + dz, PI / 2 - dx * 0.16, 0, 0, "jump" if t > 0.55 else "clap", t + j * 0.37, 1])
    q = t / dur
    if view == 0:
        c = cam([lerp(51.0, 53.6, ss(q)), lerp(0.8, 1.6, q), lerp(47.2, 45.4, ss(q))], [52.5, lerp(1.35, 1.7, q), 40], 37); dof = [6, 0.25]
    else:
        an = PI / 2 + lerp(-0.9, 0.9, q); c = cam([52.5 + 9 * math.cos(an), lerp(2.2, 5.5, q), 40 + 9 * math.sin(an)], [52.5, 1.7, 40], 38); dof = None
    d = st(t, c, a, trophy=dict(by=0), conf=[cf * cl(t * 3 + .1), max(0, t), 52.5, 40.5], smoke=1, hype=1, scr=dict(big="CHAMPIONS", hot=1), _k=k)
    if dof:
        d["dof"] = dof
    return d


TEAM = [VOLTA] + [man(0, i, 0) for i in (2, 7, 8, 5, 10, 6, 1, 3, 4)] + [man(0, 0, 0)]


def FORM22(t):
    """Everybody jogging around in formation (for the aerial shots)."""
    a = []
    for tm in (0, 1):
        for i, (x, y) in enumerate(FORM):
            x, y = (x, y) if tm == 0 else (PW - x, PH - y); s = tm * 11 + i; v = 0 if i == 0 else 2.4 + (s % 3) * 0.8; d = (s * 2.4) % 6.28
            a.append([s, x + v * t * math.cos(d) * (1 if tm else 1), y + v * t * math.sin(d), d if i else (0 if tm == 0 else PI), v, (v * t / stride(max(v, 1.2)) + s * 0.31) % 1, None, 0, 1])
    return a


def drone(t, dur, a0=0.4, a1=0.9, r=62, h0=27, h1=21, fov=52, **k):
    an = lerp(a0, a1, t / dur)
    return st(t, cam([52.5 + r * 0.78 * math.cos(an), lerp(h0, h1, t / dur), 34 + r * 0.60 * math.sin(an)], [52.5, 3.5, 34 - 6 * math.sin(an)], fov), FORM22(t), hype=0.6, _k=k)


# ------------------------------------------------------------------ matches (22 players)
def sim_play(kind, dur, seed=1, gy=36.5, tg=1.7, home=0):
    """Short scripted attack that starts in full flow. tg = moment of the goal/save."""
    m = Match(seed=seed); tm = home
    X = (lambda x: x) if tm == 0 else (lambda x: PW - x)
    if kind == "goal":
        p = Play(m, 0, (X(72), 45), tm, 7); p.drib(max(0.15, tg - 1.75), 3, -1); p.pass_(9, 0.7, (X(88), 35), h=0.2); p.drib(0.45, 2.6, -0.4); p.shoot(0.6, gy, "goal", h=1.4); p.net(0.8); p.celebrate(4)
    elif kind in ("save", "post"):
        p = Play(m, 0, (X(74), 24), tm, 8); p.drib(max(0.15, tg - 1.6), 4, 1); p.pass_(9, 0.6, (X(89), 31), h=0.2); p.drib(0.42, 2, 0.6); p.shoot(0.58, gy, kind, h=1.6); p.auto(p.t + 5, seed)
    else:                                                            # open play
        p = Play(m, 0, (X(48), 30), tm, 5); p.auto(dur + 2, seed, zone=(40, 82))
    return Sim(m, p)


def match(kind, dur, view="tv", seed=1, gy=36.5, tg=1.7, home=0, fov=13.5, zoom=(1.0, 1.12), user=True, **k):
    s = sim_play(kind, dur, seed, gy, tg, home); tv = TvCam(fov)
    for j in range(8):
        a, b = s.step(-0.4 + j * 0.05)

    def f(t):
        a, b = s.step(t)
        if view == "tv":
            c = tv(b, zoom=lerp(zoom[0], zoom[1], cl(t / dur)))
        elif view == "goal":
            gx = PW + 5.5 if home == 0 else -5.5; c = cam([gx, 2.2, 34 - (gy - 34) * 0.7], [cl(b[0], *( (88, 104) if home == 0 else (1, 17))), 1.1, lerp(34, b[1], 0.6)], 42)
        elif view == "low":
            tv.f = 30; c0 = tv(b); c = shaky(cam([c0["l"][0] - 3, 1.7, PH + 2.2], [c0["l"][0], 1.0, c0["l"][2]], 14), t, 0.004)
        elif view == "high":
            c = cam([52.5, 34, PH + 16], [lerp(52.5, b[0], 0.35), 0, 33], 44)
        us = -1
        if user:
            us = min(range(11 * home, 11 * home + 11), key=lambda q: math.dist(a[q][1:3], b[:2]))
        d = dict(hype=0.45 if t < tg else (1.0 if kind == "goal" else 0.7)); d.update(k)
        return st(t, c, a, b, **dict(d, u=us))
    f.sim = s
    return f
