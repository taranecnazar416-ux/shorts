"""Shots of part 3: the two legends, the mobile match, the upgrades."""
from shots import *

K10 = dict(base=0x23a9e8, second=0xffffff, trim=0x14245e, shorts=0x14245e, shortsTrim=0xffffff, socks=0xffffff, pattern="stripes", word="TEAM TEN")
K7 = dict(base=0xe01f2d, second=0x7d0a19, trim=0xffd23c, shorts=0xffffff, shortsTrim=0xe01f2d, socks=0xe01f2d, pattern="sash", word="TEAM SEVEN")
TEN = dict(look=10, hair=8, big=1.72, gk=False, lod=1, height=1.62, kit=dict(K10, num=10, name="TEN"), boots=[0xffc23a, 0xffffff], eye="#5a3a1c")
SEVEN = dict(look=11, hair=9, big=1.6, gk=False, lod=1, height=1.94, kit=dict(K7, num=7, name="SEVEN"), boots=[0xf4f4f4, 0xffc23a], eye="#3a2412")


def m3(team, i, lod=0):
    if i == 9:
        return dict((TEN, SEVEN)[team], lod=lod)
    return man(team, i, lod, None if i == 0 else (K10, K7)[team])


CAST3 = [m3(t, i) for t in (0, 1) for i in range(11)]
# close shots: 0 TEN, 1 SEVEN, 2 keeper home, 3 keeper away, 4-6 and 11 team seven, 7-10 team ten
LEG = [TEN, SEVEN, MURO, PEET, m3(1, 2, 1), m3(1, 4, 1), m3(1, 7, 1), m3(0, 5, 1), m3(0, 7, 1), m3(0, 8, 1), m3(0, 4, 1), m3(1, 8, 1)]
for C_, a_, b_ in ((CAST3, 0, 11), (LEG, 2, 3)):
    for i_, w_ in ((a_, "TEAM TEN"), (b_, "TEAM SEVEN")):
        C_[i_] = dict(C_[i_], kit=dict(C_[i_]["kit"], word=w_))
K_SUIT = dict(base=0x15161c, second=0xffffff, trim=0xffffff, shorts=0x15161c, shortsTrim=0x15161c, socks=0x15161c, pattern="suit", word=" ")
SZ = (1560, 720)
CY, GO = 0x35c8ff, 0xffb52e
COLT = {0: 0x35c8ff, 1: 0xff5a2a}


def trail(fn, t, t0, col, n=46, dt=1 / 110):
    """Glowing streak: fn(t) -> ball [x, y, z...]."""
    p = [[round(float(v), 3) for v in fn(t - k * dt)[:3]] for k in range(n) if t - k * dt >= t0]
    return [col, p] if len(p) > 1 else None


def strike(t, tk=0.9, start=(84, 40), goal=(37.0, 1.9), curve=0.0, arc=1.4, fl=0.85, who=0, kp=None, react="late", wall=0, view="mobile", tr=1, run=2.6, extra=(), **k):
    """Any shot at the right-hand goal. curve > 0 bends towards +y. react: dive, late, None (keeper just watches), save."""
    kp = kp if kp is not None else (2 if who else 3); bx, by = start; gy, gz = goal; gx = 106.3 if react != "save" else 104.0
    th = math.atan2(gy - by, gx - bx); c, s_ = math.cos(th), math.sin(th)

    def ball(q):
        if q < tk:
            return [bx, by, 0, 0, 0]
        u = (q - tk) / fl
        if u < 1:
            w = curve * math.sin(math.pi * u ** 0.85); return [lerp(bx, gx, u) - s_ * w, lerp(by, gy, u) + c * w, max(0, gz * u + arc * 4 * u * (1 - u)), u * 55, th]
        w = q - tk - fl
        if react == "save":
            return [gx - 6 * w, gy + (4 if gy > 34 else -4) * w, max(0, gz + 1.5 * w - 4.9 * w * w), 55 - w * 30, PI]
        return [gx - 0.25 * min(1, w * 3), gy, max(0, gz - 4.9 * w * w), 55, 0]
    q = cl((t - tk + 1.05) / 0.93); a0 = th - (0.5 if who else -0.5)                       # run-up from an angle
    px, py = bx - 0.42 * c - math.cos(a0) * run * (1 - q ** 1.2), by - 0.42 * s_ - math.sin(a0) * run * (1 - q ** 1.2)
    pt = [who, px, py, lerp(a0, th, q), 3.8 * min(1, q * 4) if 0 < q < 1 else 0, 2.6 * q, None, 0, 1]
    if tk - 0.30 <= t < tk + 0.30:
        u = (t - tk + 0.30) / 0.56; pt[6:9] = ["kick" if who else "kick~", cl(u), cl(min(u, 1.07 - u) / 0.15)]
    d = gy - 34; ku = cl((t - tk - (0.28 if react == "late" else 0.05)) / max(0.75, fl)); K = [kp, 104.6, 34, PI, 0, 0, "bounce", t, 1]
    if react is None:
        K[6:8] = [None, 0]
    elif ku > 0:
        K[2] = 34 + d * (0.62 if react == "save" else 0.36) * ss(ku * 2); K[6:8] = ["dive" if d > 0 else "dive~", ku]
    A = [pt, K]
    for j in range(wall):
        A.append([4 + j if who == 0 else 7 + j, bx + 9.2 * c - (j - (wall - 1) / 2) * 0.62 * s_, by + 9.2 * s_ + (j - (wall - 1) / 2) * 0.62 * c, th + PI, 0, 0, "jump" if 0.1 < t - tk < 0.55 else None, (t - tk - 0.1), 1])
    A += [list(e) for e in extra]; b = ball(t); dof = None
    if view == "mobile":
        c_ = cam([bx - 7.4 * c - 1.2 * s_, 3.1, by - 7.4 * s_ + 1.2 * c], [bx + 8 * c, 1.5, by + 8 * s_], 44)
    elif view == "low":
        c_ = cam([bx - 5.2 * c + 1.3 * s_, 0.75, by - 5.2 * s_ - 1.3 * c], [bx + 9 * c, 2.0, by + 9 * s_], 42); dof = [5.4, 0.2]
    elif view == "follow":
        q_ = ball(max(tk, t) - 0.16) if t > tk + 0.16 else [bx, by, 0]; c_ = cam([q_[0] - 4.2 * c, max(0.7, q_[2] * 0.8 + 0.9), q_[1] - 4.2 * s_], [b[0] + 3 * c, b[2] * 0.85 + 0.3, b[1] + 3 * s_], 48)
    elif view == "net":
        c_ = cam([109.2, 1.0, 34 - d * 0.35], [96, 1.4, lerp(34, b[1], 0.4)], 46)
    elif view == "top":
        c_ = cam([lerp(bx, 105, 0.5) - 1, 21, lerp(by, 34, 0.5) + 13], [lerp(bx, 105, 0.5), 0, lerp(by, 34, 0.5)], 48)
    elif view == "keeper":
        c_ = cam([99.4, 1.5, 34 + d * 0.3], [104.6, 1.35, 34.0], 34); dof = [5.2, 0.4]
    elif view == "side":
        c_ = cam([lerp(bx, 105, 0.45), 1.6, max(by, gy) + 11], [lerp(bx, b[0], 0.8) + 1, 1.5, 35], 44)
    r = st(t, shaky(c_, t, 0.004), A, b, hype=0.5 if t < tk + fl else 1.0, _k=k)
    if dof:
        r["dof"] = dof
    if tr and t > tk:
        q = trail(ball, min(t, tk + fl + 0.02), tk, COLT[who]) if t < tk + fl + 0.35 else None
        if q:
            r["trail"] = q
    return r


def slalom(t, times, v=5.6, x0=56, view="behind", who=0, side=1, **k):
    """Runs through defenders; one of them is beaten at each of `times`."""
    def path(q):
        x = x0 + v * q; y = 34.0
        for i, ti in enumerate(times):
            y += side * (1 if i % 2 else -1) * 1.25 * math.exp(-((q - ti) / 0.30) ** 2)
        return x, y
    x, y = path(t); x1, y1 = path(t + 0.05); d = math.atan2(y1 - y, x1 - x); ph = v * t / stride(v)
    A = [[who, x, y, d, v, ph, None, 0, 1]]; D = (4, 5, 6, 11) if who == 0 else (7, 8, 9, 10)
    for i, ti in enumerate(times):
        X_ = x0 + v * ti + 0.4; s_ = side * (1 if i % 2 else -1); u = cl((t - ti + 0.42) / 1.35); go = cl((t - ti + 0.75) / 0.75)
        px, py = X_ + 2.6 * (1 - go), 34 - s_ * (0.25 - 1.5 * cl((t - ti) / 0.5)) + s_ * 0.9 * (1 - go)
        A.append([D[i % 4], px, py, PI + s_ * 0.35 * go, 3.5 if 0 < go < 0.45 else 0, t * 1.3, "slide" if u > 0 else None, u, cl(u / 0.08)])
    b = dribble(x, y, d, ph, v); b[0] = round(x + (b[0] - x) * 0.72, 3); b[1] = round(y + (b[1] - y) * 0.72, 3)
    if view == "behind":
        c = cam([x - 4.6, 2.3, 34 + (y - 34) * 0.4 + 1.5], [x + 3.5, 0.75, 34 + (y - 34) * 0.5], 48)
    elif view == "front":
        c = cam([x + 5.2, 0.8, 34 + 2.4], [x + 0.3, 0.95, y], 40)
    elif view == "mobile":
        c = cam([x - 1.5, 6.2, 34 + 11.5], [x + 1.8, 0.6, 34], 38)
    elif view == "feet":
        c = cam([x + 1.9, 0.32, y + 1.5], [x + 0.35, 0.28, y], 44)
    r = st(t, shaky(c, t, 0.006), A, b, hype=0.6, u=who if view == "mobile" else -1, _k=k)
    if view in ("front", "feet"):
        r["dof"] = [5.4 if view == "front" else 2.3, 0.5]
    return r


def chip(t, tk=0.75, fl=1.05, **k):
    v = 5.0; bx, by = 90.0, 34.6; q = min(t, tk); x = bx - 0.5 - v * (tk - q); a = [0, x, by, 0, v if t < tk - 0.25 else 0.5, q * v / stride(v), None, 0, 1]
    if tk - 0.22 < t < tk + 0.3:
        u = (t - tk + 0.22) / 0.52; a[6:9] = ["pass~", cl(u), cl(min(u, 1.1 - u) / 0.15)]
    if t > tk + fl + 0.1:
        a[6:9] = ["vee", cl((t - tk - fl - 0.1) / 0.6), cl((t - tk - fl - 0.1) / 0.2)]

    def ball(p):
        if p < tk:
            return dribble(bx - 0.5 - v * (tk - p), by, 0, p * v / stride(v), v) if p < tk - 0.3 else [bx - 0.1 * (tk - p) * 10 * 0.5, by, 0, p * 8, 0]
        u = (p - tk) / fl
        if u < 1:
            return [lerp(bx, 106.2, u), lerp(by, 33.6, u), 4.1 * 4 * u * (1 - u) * (1 - 0.25 * u) + 0.4 * u, u * 30, 0]
        w = p - tk - fl; return [106.1, 33.6, max(0, 0.4 - 4.9 * w * w), 30, 0]
    kx = lerp(103, 96.6, ss(t / (tk + 0.1))); kact = ["bounce", t, 1] if t < tk + 0.1 else (["dive~", cl((t - tk - 0.1) / 1.0), 1])
    b = ball(t); r = st(t, shaky(cam([96.5, 1.1, 44.5], [lerp(94.5, 98.5, cl((t - tk) / fl)), 1.75, 34], 42), t, 0.004), [a, [3, kx, 34.0, PI, 3 if t < tk else 0, t * 1.2] + kact], b, dof=[10, 0.2], hype=0.5 if t < tk + fl else 1, _k=k)
    if tk < t < tk + fl + 0.3:
        q = trail(ball, min(t, tk + fl), tk, CY)
        if q:
            r["trail"] = q
    return r


def siu(t, x=90, y=57, view=0, tj=0.45, dur=1.75, boost=0, hs=None, pals=True, **k):
    """The big jump: short run, leap with a turn, wide landing (at tj + 0.55 * dur)."""
    s = 5.0 * min(t, tj); u = cl((t - tj) / dur); yy = 0
    if boost and u > 0.3:
        yy = boost * (t - tj - 0.3 * dur) ** 1.7; u = 0.32 + 0.02 * math.sin(t * 9)
    a = [[1, x - 5.0 * tj + s, y, 0 if t < tj else lerp(0, PI / 2 - 0.1, ss((t - tj) / 0.3)), 5 if t < tj else 0, s / 3, "siu" if t >= tj else None, u, cl((t - tj) / 0.1), None, yy]]
    if pals:
        a += [[4, x - 4.2, y - 3.8, PI / 2 - 0.4, 0, 0, "jump", t, 1], [5, x + 3.6, y - 4.6, PI / 2 + 0.3, 0, 0, "clap", t, 1], [6, x + 1.2, y - 5.6, PI / 2, 0, 0, "vee", cl(t), 1]]
    if view == 0:
        c = cam([x + 0.9, 0.55, y + 6.0 - 0.5 * t], [x, 1.5, y], 42); dof = [5.6, 0.35]
    elif view == 1:
        c = cam([x + 5.0, 1.2, y + 5.6], [x, 1.5 + yy, y], 44); dof = None
    d = st(t, shaky(c, t, 0.006), a, hype=1, smoke=1, _k=k)
    if hs:
        d["hs"] = {1: hs}
    if dof:
        d["dof"] = dof
    return d


def both(t, dur, a0="crossed", a1="hips", z=40, r0=4.2, r1=3.3, turn=0.0, **k):
    u = cl(t / dur); r = lerp(r0, r1, ss(u)); an = PI / 2 + lerp(0.22, -0.14, u)
    return st(t, orbit(52.45, z, r, lerp(0.8, 1.25, u), an, 1.2, 35), [[0, 51.75, z, PI / 2 - 0.1 + turn, 0, 0, a0, cl(t / 1.1), 1], [1, 53.15, z - 0.1, PI / 2 + 0.1 + turn, 0, 0, a1, cl(t / 1.1), 1]], smoke=1, hype=0.8, lights=0.8, dof=[r, 0.45], ex=1.25, _k=k)


def solo(t, dur, who, act="crossed", r0=3.4, r1=2.5, hs=None, z=40, **k):
    u = cl(t / dur); r = lerp(r0, r1, ss(u)); h = 1.28 if who == 0 else 1.62; d = st(t, orbit(52.5, z, r, h * 0.75, PI / 2 + lerp(0.5, -0.25, u), h * 0.82, 34), [[who, 52.5, z, PI / 2, 0, 0, act, cl(t / 1.1), 1]], smoke=1, hype=0.7, lights=0.8, dof=[r, 0.5], ex=1.2, _k=k)
    if hs:
        d["hs"] = {who: hs}
    return d


def bighead(t, times, **k):
    """His head grows a step at every goal."""
    s = 1.6
    for i, ti in enumerate(times):
        s += (0.9 + 0.55 * i) * ease_out((t - ti) / 0.3)
    r = 3.6 + (s - 1.6) * 0.62; top = 1.9 + (s - 1.6) * 0.30
    return st(t, cam([52.9, 1.2 + 0.1 * s, 40 + r], [52.5, lerp(1.4, top, 0.7), 40], 40), [[1, 52.5, 40, PI / 2, 0, 0, "hips", .5, 1]], hs={1: round(s, 3)}, hype=0.6, lights=0.6, ex=1.2, _k=k)


def ease_out(u):
    u = cl(u); return 1 - (1 - u) ** 3 + 0.12 * math.sin(u * PI)


def tunnel(t, v=6.0, y0=61, gone=False, **k):
    """Number Ten dribbles off the pitch and into the tunnel."""
    y = y0 + v * t; x = 52.5 + 0.6 * math.sin(t * 3.4); ph = v * t / stride(v)
    return st(t, shaky(cam([52.1, 1.5, lerp(56.5, 63, cl(t / 2.6))], [52.5, 1.15, 80], 40), t, 0.006), [] if gone else [[0, x, y, PI / 2 - 0.2 * math.cos(t * 3.4), v, ph, None, 0, 1]], None if gone else dribble(x, y, PI / 2, ph, v), hype=0.4, _k=k)


def offpitch(t, v=6.4, **k):
    """TV shot: he keeps going over the touchline while everybody stares."""
    y = 52 + v * t; x = 66 - 1.4 * t; d = math.atan2(v, -1.4); ph = v * t / stride(v)
    A = [[0, x, y, d, v, ph, None, 0, 1]] + [[s, a, b, math.atan2(y - b, x - a), 0, 0, act, cl(t), 1] for s, a, b, act in ((4, 62, 50, None), (5, 70, 52, "despair"), (6, 66.5, 48, None), (7, 73, 57, None))]
    return st(t, shaky(cam([58.5, 2.4, 71.2], [x, 1.0, y - 1], 25), t, 0.004), A, dribble(x, y, d, ph, v), hype=0.3, _k=k)


def skyheader(t, tc=1.1, view=0, **k):
    """Cross from the right; Seven meets it far above everybody (contact at tc)."""
    x, y, zc = 97.6, 33.2, 2.95; u = cl((t - tc + 0.62) / 1.24)
    A = [[1, x - 0.35, y, 0.15, 0 if u > 0 else 3, t, "sky" if u > 0 else None, u, cl(u / 0.1)], [7, x - 0.9, y - 1.0, 0.3, 0, 0, "jump", t, 1], [8, x + 0.4, y + 1.2, 0.6, 0, 0, "jump", t + 0.4, 1], [2, 104.3, 34.4, PI, 0, 0, "bounce" if t < tc else "dive", t if t < tc else cl((t - tc) / 0.9), 1]]

    def ball(p):
        if p < tc:
            q = p / tc; return [lerp(101, x + 0.1, q), lerp(61, y, q), lerp(0.2, zc, q) + 12 * q * (1 - q), p * 16, -PI / 2]
        q = min(1, (p - tc) / 0.38); w = max(0, p - tc - 0.38); return [lerp(x + 0.1, 106.2, q), lerp(y, 36.6, q), max(0, lerp(zc, 0.9, q) - 4.9 * w * w), 40 + q * 20, 0.3]
    c = cam([93.2, 0.9, 40.5], [98.2, 1.9, 33.4], 44) if view == 0 else cam([94, 5.2, 46], [98.6, 1.6, 34.4], 40)
    r = st(t, shaky(c, t, 0.005), A, ball(t), hype=0.5 if t < tc + 0.35 else 1, _k=k)
    if t > tc:
        q = trail(ball, min(t, tc + 0.38), tc, COLT[1])
        if q and t < tc + 0.7:
            r["trail"] = q
    return r


def cross(t, tk, **k):
    """Winger on the right sends the ball into the box (kick at tk)."""
    v = 6.0; x0, y = 97.0, 58.5; q = min(t, tk); x = x0 - v * (tk - q); w = max(0, t - tk); ph = v * q / stride(v); a = [4, x - 0.4, y, 0 if t < tk - .25 else -.5 * cl((t - tk + .25) / .2), v if t < tk - .2 else 0.5, ph, None, 0, 1]
    if tk - .26 < t < tk + .4:
        u = (t - tk + .26) / .62; a[6:9] = ["kick", cl(u), cl(min(u, 1.06 - u) / .12)]
    b = dribble(x - .4, y, 0, ph, v) if t < tk - .25 else [x0, y, 0, 6, 0] if t < tk else [x0 + 2 * w, y - 20 * w, 9 * w - 4.9 * w * w, w * 40, -PI / 2]
    return st(t, shaky(cam([x + 3.2, 1.0, 63.6], [x - .2, 1.1, 58], 40), t, .006), [a, [9, x - 2.6, y - 1.6, .2, v if t < tk else 1, ph + .4, None, 0, 1]], b, hype=.6, dof=[6, .3], _k=k)


def bike7(t, view=0, **k):
    """Part 2's overhead kick, now by Number Seven."""
    d = bicycle(t, view, **k); m = {0: 1, 1: 7, 3: 2, 5: 8}
    for a in d["a"]:
        a[0] = m[a[0]]
    if t > 1.25:
        f = lambda p: bicycle(p, view)["b"]; q = trail(f, min(t, 1.73), 1.25, COLT[1], 30)
        if q and t < 2.0:
            d["trail"] = q
    return d


def last_run(t, x0=66, v=6.3, **k):
    """Ten with the ball, Seven right behind."""
    x = x0 + v * t; ph = v * t / stride(v); y = 36 + 0.4 * math.sin(t * 2)
    return st(t, shaky(cam([x + 4.6, 1.0, y + 3.6], [x - 0.5, 1.15, y], 40), t, 0.01), [[0, x, y, 0, v, ph, None, 0, 1], [1, x - 1.5, y - 0.75, 0.03, v, ph + 0.45, None, 0, 1]], dribble(x, y, 0, ph, v), dof=[5.6, 0.4], hype=0.8, lights=0.7, _k=k)


def far(t, fps=0, **k):
    """The whole pitch from very far away: the first mobile version."""
    if fps:
        t = int(t * fps) / fps
    d = st(t, cam([52.5, 78, 34 + 52], [52.5, 0, 32], 36), FORM22(t % 6), [52.5 + 6 * math.sin(t), 34 + 4 * math.cos(t * 1.3), 0, t * 5, 0], hype=0.4); d.update(k); return d


def chop(fn, fps):
    return lambda t: fn(int(t * fps) / fps)


def knee10(t, **k):
    d = knee_slide(t, **k)
    for a, s in zip(d["a"], (0, 7, 9)):
        a[0] = s
    return d
