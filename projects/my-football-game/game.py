"""Pixel Strikers: a tiny original top-down football match used to film the video.

The match is scripted: a Play builder lays down ball segments (dribble, pass, shot ...)
on a timeline, and Match.step() moves the 12 players around that ball every frame.
render_match() draws one 1920x1080 frame in one of several graphics levels.
"""
import math, random
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1920, 1080
PW, PH = 105.0, 68.0
S = 14.0
OX, OY = (W - PW * S) / 2, (H - PH * S) / 2
FONT_BOLD = __import__("os").path.join(__import__("os").path.dirname(__file__), "..", "..", "tools", "assets", "InterDisplay-Black.otf")

HOME, AWAY = (38, 108, 235), (226, 52, 64)
GK_HOME, GK_AWAY = (30, 196, 120), (245, 176, 34)
FORM = [(4, 34), (22, 18), (22, 50), (42, 34), (62, 22), (62, 46)]


def px(x, y):
    return OX + x * S, OY + y * S


def form_pos(team, i):
    x, y = FORM[i]
    return (x, y) if team == 0 else (PW - x, PH - y)


def adir(team):
    return 1 if team == 0 else -1


# ======================================================================== timeline
class Seg:
    def __init__(self, t0, t1, p0, p1, kind, team, rcv, h=0.0, result=None, path=None):
        self.t0, self.t1, self.p0, self.p1 = t0, t1, np.array(p0, float), np.array(p1, float)
        self.kind, self.team, self.rcv, self.h, self.result, self.path = kind, team, rcv, h, result, path


class Match:
    def __init__(self, seed=1, t0=0.0):
        self.rng = random.Random(seed)
        self.segs, self.events = [], []          # events: (sim_t, kind, data)
        self.t = t0
        self.pos = [np.array([form_pos(tm, i) for i in range(6)], float) for tm in (0, 1)]
        self.vel = [np.zeros((6, 2)) for _ in (0, 1)]
        self.swarm = [False, False]
        self.celebrate = None
        self.score = [0, 0]
        self.frozen = set()                      # (team, i) that stand still
        self.idle = False                        # everyone stays on formation, no shifting
        self._ev_i = 0
        self._placed = False

    # ---------------------------------------------------------------- ball
    def seg_at(self, t):
        for s in self.segs:
            if s.t0 <= t < s.t1:
                return s
        if self.segs and t >= self.segs[-1].t1:
            return self.segs[-1]
        return self.segs[0] if self.segs else None

    def ball(self, t):
        s = self.seg_at(t)
        if s is None:
            return np.array([PW / 2, PH / 2]), 0.0
        u = 0.0 if s.t1 <= s.t0 else min(1.0, max(0.0, (t - s.t0) / (s.t1 - s.t0)))
        if s.kind == "free":
            ts, ps = s.path
            k = min(len(ts) - 1, int(u * (len(ts) - 1)))
            return ps[k], 0.0
        if s.kind in ("pass", "shot"):
            e = 1 - (1 - u) ** (1.6 if s.kind == "pass" else 1.25)
        elif s.kind == "space":
            e = u
        else:
            e = u
        p = s.p0 + (s.p1 - s.p0) * e
        z = s.h * 4 * e * (1 - e) if s.kind in ("pass", "shot") else 0.0
        if s.kind == "space":
            z = 2 + 90 * u ** 1.6
        if s.kind == "drop":
            z = 70 * (1 - u) ** 2
        return p, z

    # ---------------------------------------------------------------- players
    def place(self, t):
        """Put everyone straight onto their targets (used at scene start and after resets)."""
        for _ in range(40):
            self._move(t, 0.1, snap=True)
        self._placed = True

    def step(self, t_new):
        fired = []
        if not self._placed:
            self.place(self.t)
        while self._ev_i < len(self.events) and self.events[self._ev_i][0] <= t_new:
            ev = self.events[self._ev_i]; self._ev_i += 1
            fired.append(ev)
            self._apply(ev)
        dt_total = t_new - self.t
        n = max(1, int(math.ceil(abs(dt_total) / (1 / 60))))
        for k in range(n):
            self._move(self.t + dt_total * (k + 1) / n, dt_total / n)
        self.t = t_new
        return fired

    def _apply(self, ev):
        _, kind, data = ev
        if kind == "goal":
            self.score[data] += 1
        elif kind == "celebrate":
            self.celebrate = data
        elif kind == "reset":
            self.celebrate = None
            self.place(ev[0] + 0.001)
        elif kind == "swarm":
            self.swarm[data[0]] = data[1]

    def _targets(self, t):
        s = self.seg_at(t)
        (bx, by), _ = self.ball(t)
        team_ball = s.team if s else 0
        tg, sp = [np.zeros((6, 2)) for _ in (0, 1)], [np.full(6, 7.0) for _ in (0, 1)]
        presser = None
        if s and s.kind in ("drib", "hold", "pass", "free"):
            d = 1 - team_ball
            dist = [np.hypot(*(self.pos[d][i] - (bx, by))) for i in range(1, 6)]
            presser = 1 + int(np.argmin(dist))
        for tm in (0, 1):
            ad = adir(tm)
            for i in range(6):
                fx, fy = form_pos(tm, i)
                if not self.idle:
                    fx = min(PW - 6, max(6, fx + 0.5 * (bx - PW / 2)))
                    fy = min(PH - 4, max(4, fy + 0.25 * (by - PH / 2)))
                    fx += 1.4 * math.sin(t * 0.6 + i * 1.7 + tm * 3)
                    fy += 1.4 * math.cos(t * 0.5 + i * 2.3 + tm)
                target, speed = (fx, fy), 6.5
                if (tm, i) in self.frozen:
                    target, speed = tuple(self.pos[tm][i]), 0
                elif i == 0:
                    gx = 3.0 if tm == 0 else PW - 3.0
                    gy = PH / 2 + max(-3.0, min(3.0, (by - PH / 2) * 0.3))
                    target, speed = (gx, gy), 5
                    if s and s.kind == "shot" and s.team != tm and s.result == "save" and t > s.t0 + 0.12 * (s.t1 - s.t0):
                        target, speed = (s.p1[0] - ad * -0.3, s.p1[1]), 16
                elif self.celebrate is not None and self.celebrate[0] == tm:
                    cx, cy = self.celebrate[1]
                    target, speed = (cx - ad * (i % 3) * 1.6, cy + (i - 3) * 1.3 * (1 if cy < PH / 2 else -1)), 8.5
                elif s and tm == s.team and i == s.rcv and s.kind in ("pass", "drib", "hold", "free", "drop"):
                    dest = s.p1 if s.kind != "free" else s.path[1][-1]
                    mv = s.p1 - s.p0
                    back = mv / (np.linalg.norm(mv) + 1e-6) if s.kind == "drib" and np.linalg.norm(mv) > 0.1 else np.array([ad, 0.0])
                    if s.kind in ("drib", "hold"):
                        target = np.array([bx, by]) - back * 0.9
                        speed = 30
                    else:
                        target = dest - back * 0.9
                        rem = max(0.12, s.t1 - t)
                        speed = min(12, max(3.5, np.hypot(*(target - self.pos[tm][i])) / rem + 1))
                elif self.swarm[tm] and i > 0:
                    target = (bx + 1.6 * math.cos(i * 1.3 + t * 3), by + 1.6 * math.sin(i * 1.9 + t * 3))
                    speed = 8
                elif presser == i and tm != team_ball and not self.idle:
                    target, speed = (bx - adir(tm) * 1.8, by), 6
                tg[tm][i], sp[tm][i] = target, speed
        return tg, sp

    def _move(self, t, dt, snap=False):
        tg, sp = self._targets(t)
        for tm in (0, 1):
            for i in range(6):
                d = tg[tm][i] - self.pos[tm][i]
                dist = float(np.hypot(*d))
                if snap:
                    self.pos[tm][i] = tg[tm][i]; self.vel[tm][i] = 0; continue
                if sp[tm][i] >= 30:                       # ball carrier sticks to the ball
                    self.vel[tm][i] = d / max(dt, 1e-3) * 0.25
                    self.pos[tm][i] += d * min(1, dt * 14)
                    continue
                want = d / (dist + 1e-6) * min(sp[tm][i], dist * 2.2)
                self.vel[tm][i] += (want - self.vel[tm][i]) * min(1, dt * 7)
                self.pos[tm][i] += self.vel[tm][i] * dt
        if snap:
            return
        allp = [(tm, i) for tm in (0, 1) for i in range(6)]
        for a in range(len(allp)):
            for b in range(a + 1, len(allp)):
                pa, pb = self.pos[allp[a][0]][allp[a][1]], self.pos[allp[b][0]][allp[b][1]]
                d = pa - pb; dist = float(np.hypot(*d))
                if 1e-6 < dist < 1.7:
                    push = d / dist * (1.7 - dist) * 0.25
                    pa += push; pb -= push


class Play:
    """Lays down the ball timeline. Times are sim seconds."""

    def __init__(self, m, t, p, team, owner):
        self.m, self.t, self.p, self.team, self.own = m, t, np.array(p, float), team, owner
        self.charges = []                         # (t_start, t_kick, power 0..1) for the power bar

    def _seg(self, dt, p1, kind, rcv=None, team=None, h=0.0, result=None, path=None):
        team = self.team if team is None else team
        rcv = self.own if rcv is None else rcv
        s = Seg(self.t, self.t + dt, self.p, p1, kind, team, rcv, h, result, path)
        self.m.segs.append(s)
        self.t += dt; self.p = np.array(p1, float); self.team, self.own = team, rcv
        return s

    def ev(self, kind, data=None, t=None):
        self.m.events.append((self.t if t is None else t, kind, data))
        self.m.events.sort(key=lambda e: e[0])

    @staticmethod
    def clamp(p):
        return np.array([min(PW - 3, max(3, p[0])), min(PH - 3, max(3, p[1]))])

    def hold(self, dt):
        return self._seg(dt, self.p, "hold")

    def drib(self, dt, dx, dy=0.0):
        return self._seg(dt, self.clamp(self.p + (dx * adir(self.team), dy)), "drib")

    def drib_to(self, dt, p):
        return self._seg(dt, self.clamp(p), "drib")

    def est(self, team, i, fwd=6.0):
        fx, fy = form_pos(team, i)
        fx += 0.5 * (self.p[0] - PW / 2) + fwd * adir(team)
        fy += 0.25 * (self.p[1] - PH / 2)
        return self.clamp((fx, fy))

    def pass_(self, i, dt=1.0, dest=None, h=0.0, power=0.35):
        dest = self.est(self.team, i) if dest is None else self.clamp(dest)
        self.charges.append((self.t - 0.25, self.t, power))
        self.ev("kick", power)
        return self._seg(dt, dest, "pass", rcv=i, h=h)

    def lose(self, i, dt=0.9, dest=None):
        tm = 1 - self.team
        dest = self.est(tm, i, 0) if dest is None else self.clamp(dest)
        self.ev("kick", 0.3)
        return self._seg(dt, dest, "pass", rcv=i, team=tm)

    def free(self, dt, v):
        """Ball kicked with velocity v (m/s) that rolls, slows and bounces off the pitch edges."""
        p, v = self.p.copy(), np.array(v, float)
        ts, ps, bounces = [], [], []
        n = int(dt * 120)
        for k in range(n + 1):
            ts.append(k / 120); ps.append(p.copy())
            p = p + v / 120
            v *= (1 - 0.55 / 120)
            for ax, hi in ((0, PW), (1, PH)):
                if p[ax] < 0.8 or p[ax] > hi - 0.8:
                    v[ax] *= -0.8; p[ax] = min(hi - 0.8, max(0.8, p[ax]))
                    bounces.append(self.t + k / 120)
        self.ev("kick", 0.6)
        for b in bounces:
            self.ev("bounce", None, b)
        return self._seg(dt, ps[-1], "free", path=(ts, ps))

    def shoot(self, dt, gy, result="goal", h=1.6, power=1.0, keeper_side=None):
        ad = adir(self.team)
        gx = PW + 1.4 if ad > 0 else -1.4
        self.charges.append((self.t - 0.75, self.t, power))
        self.ev("kick", power); self.ev("shot")
        if result == "goal":
            self._seg(dt, (gx, gy), "shot", h=h, result="goal")
            self.ev("goal", self.team)
        elif result == "save":
            self._seg(dt, (PW - 2.6 if ad > 0 else 2.6, gy), "shot", h=h, result="save")
            self.ev("save", 1 - self.team)
            d = 1 - self.team
            self._seg(0.9, self.clamp((PW - 14 if ad > 0 else 14, gy + (9 if gy < 34 else -9))), "pass", rcv=2, team=d)
        elif result == "post":
            self._seg(dt, (PW - 0.2 if ad > 0 else 0.2, PH / 2 - 3.66), "shot", h=h, result="post")
            self.ev("post")
            d = 1 - self.team
            self._seg(1.0, self.clamp((PW - 16 if ad > 0 else 16, 14)), "pass", rcv=1, team=d)
        return self

    def net(self, dt):
        return self._seg(dt, self.p, "net")

    def celebrate(self, dur, corner=None):
        ad = adir(self.team)
        corner = corner or ((PW - 3, 4) if ad > 0 else (3, PH - 4))
        self.ev("celebrate", (self.team, corner))
        return self.net(dur)

    def kickoff(self, team, dt=0.8):
        self.team, self.own = team, 3
        self.p = np.array([PW / 2, PH / 2])
        self.ev("reset")
        self.ev("whistle")
        return self._seg(dt, self.p, "hold", rcv=3, team=team)

    # ------------------------------------------------------------ higher level
    def auto(self, until, seed=0, zone=(30, 75)):
        rng = random.Random(seed)
        while until - self.t > 2.2:
            r = rng.random()
            others = [i for i in range(1, 6) if i != self.own]
            if r < 0.6:
                i = rng.choice(others)
                d = self.est(self.team, i, rng.uniform(-4, 8))
                d[0] = min(zone[1], max(zone[0], d[0]))
                dt = 0.7 + np.hypot(*(d - self.p)) / 22
                self.pass_(i, dt, d)
            else:
                self.drib(rng.uniform(0.7, 1.3), rng.uniform(3, 7), rng.uniform(-4, 4))
        self.drib(max(0.05, until - self.t), 2, 0)
        return self

    def attack(self, t_goal, gy=32, result="goal", shot_dt=0.85, h=1.6, spot=None):
        ad = adir(self.team)
        spot = np.array(spot if spot is not None else ((PW - 20) if ad > 0 else 20, self.p[1] * 0.5 + 17))
        R = max(0.5, t_goal - shot_dt - self.t)
        k = max(1, int(R / 1.7))
        start = self.p.copy()
        for j in range(k):
            dest = start + (spot - start) * (j + 1) / k
            if j < k - 1:
                dest = dest + (0, self.m.rng.uniform(-9, 9))
            dest = self.clamp(dest)
            step = R / k
            if j == k - 1 or self.m.rng.random() < 0.75:
                cand = [i for i in range(1, 6) if i != self.own]
                i = min(cand, key=lambda c: abs(self.est(self.team, c)[1] - dest[1]) + 0.3 * abs(self.est(self.team, c)[0] - dest[0]))
                self.pass_(i, step * 0.65, dest)
                self.drib(step * 0.35, 2.5, 0)
            else:
                self.drib_to(step, dest)
        self.shoot(shot_dt, gy, result, h=h)
        return self


# ======================================================================== drawing
def _font(size):
    return ImageFont.truetype(FONT_BOLD, size)


@lru_cache(maxsize=None)
def player_sprite(color, num, level, ring=False):
    k = 4
    r = 15 if level >= 2 else 14
    size = (r + 10) * 2
    im = Image.new("RGBA", (size * k, size * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = size * k / 2
    if ring:
        d.ellipse([c - (r + 8) * k, c - (r + 8) * k, c + (r + 8) * k, c + (r + 8) * k], outline=(255, 225, 40, 255), width=3 * k)
    if level >= 2:
        d.ellipse([c - r * k, c - r * k, c + r * k, c + r * k], fill=color + (255,), outline=(255, 255, 255, 255), width=int(2.5 * k))
        hl = tuple(min(255, v + 60) for v in color)
        d.ellipse([c - r * 0.55 * k, c - r * 0.75 * k, c + r * 0.15 * k, c - r * 0.1 * k], fill=hl + (110,))
        f = _font(int(15 * k))
        d.text((c, c + 1 * k), str(num), font=f, fill=(255, 255, 255, 255), anchor="mm")
    else:
        d.ellipse([c - r * k, c - r * k, c + r * k, c + r * k], fill=color + (255,), outline=(20, 20, 20, 255), width=2 * k)
    return im.resize((size, size), Image.LANCZOS)


@lru_cache(maxsize=None)
def shadow_sprite(r=16):
    k = 4
    im = Image.new("RGBA", ((r + 8) * 2 * k, (r + 8) * 2 * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = (r + 8) * k
    d.ellipse([c - r * k, c - r * 0.7 * k, c + r * k, c + r * 0.7 * k], fill=(0, 0, 0, 110))
    im = im.filter(ImageFilter.GaussianBlur(3 * k))
    return im.resize(((r + 8) * 2, (r + 8) * 2), Image.LANCZOS)


@lru_cache(maxsize=None)
def ball_sprite(r, level):
    k = 4
    size = (r + 3) * 2
    im = Image.new("RGBA", (size * k, size * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = size * k / 2
    d.ellipse([c - r * k, c - r * k, c + r * k, c + r * k], fill=(250, 250, 250, 255), outline=(25, 25, 25, 255), width=int(1.6 * k))
    if level >= 2 and r >= 6:
        q = r * 0.38 * k
        d.regular_polygon((c, c, q), 5, fill=(30, 30, 30, 255))
    return im.resize((size, size), Image.LANCZOS)


def _crowd(d, rng, box, k, dens=1.0):
    x0, y0, x1, y1 = box
    cols = [(230, 60, 60), (60, 110, 230), (240, 240, 240), (250, 200, 50), (40, 40, 50), (90, 200, 120), (200, 90, 200)]
    step = 9 * k
    y = y0 + step / 2
    while y < y1:
        x = x0 + step / 2 + rng.uniform(-2, 2) * k
        while x < x1:
            if rng.random() < 0.85 * dens:
                c = rng.choice(cols)
                sh = rng.uniform(0.55, 1.0)
                c = tuple(int(v * sh) for v in c)
                rr = rng.uniform(2.6, 3.6) * k
                jy = rng.uniform(-1.5, 1.5) * k
                d.ellipse([x - rr, y + jy - rr, x + rr, y + jy + rr], fill=c)
            x += step
        y += step


@lru_cache(maxsize=None)
def background(level, stripes=False, crowd=False, lights=False, night=False, variant=0):
    """level 0: flat green rectangle, 1: basic lines, 2: pro."""
    k = 2
    im = Image.new("RGB", (W * k, H * k), (21, 23, 28))
    d = ImageDraw.Draw(im)
    X = lambda x: (OX + x * S) * k
    Y = lambda y: (OY + y * S) * k
    rng = random.Random(7 + variant * 101)
    if crowd:
        d.rectangle([0, 0, W * k, H * k], fill=(32, 34, 42))
        m = 2.2 * S * k
        _crowd(d, rng, (0, 0, W * k, Y(0) - m), k)
        _crowd(d, rng, (0, Y(PH) + m, W * k, H * k), k)
        _crowd(d, rng, (0, Y(0) - m, X(0) - m, Y(PH) + m), k)
        _crowd(d, rng, (X(PW) + m, Y(0) - m, W * k, Y(PH) + m), k)
    apron = (1.8 if level >= 2 else 0) * S * k
    green = (58, 160, 72) if level == 0 else (52, 150, 66)
    d.rectangle([X(0) - apron, Y(0) - apron, X(PW) + apron, Y(PH) + apron], fill=green)
    if stripes:
        n = 14
        for j in range(n):
            if j % 2 == 0:
                d.rectangle([X(PW * j / n), Y(0) - apron, X(PW * (j + 1) / n), Y(PH) + apron], fill=(62, 168, 76))
    if crowd:
        # advertising boards
        fb = ImageFont.truetype(FONT_BOLD, int(13 * k))
        bh = 18 * k
        for y0 in (Y(0) - apron - bh, Y(PH) + apron):
            d.rectangle([X(0) - apron, y0, X(PW) + apron, y0 + bh], fill=(18, 22, 60))
            x = X(0) - apron + 20 * k
            words = ["PIXEL STRIKERS", "MADE WITH AI", "PLAY  CREATE  SCORE"]
            j = 0
            while x < X(PW) + apron - 150 * k:
                d.text((x, y0 + bh / 2), words[j % 3], font=fb, fill=(255, 214, 60) if j % 2 else (255, 255, 255), anchor="lm")
                x += 230 * k; j += 1
    if level >= 1:
        lw = int(2.2 * k)
        wc = (240, 245, 240)
        d.rectangle([X(0), Y(0), X(PW), Y(PH)], outline=wc, width=lw)
        d.line([X(PW / 2), Y(0), X(PW / 2), Y(PH)], fill=wc, width=lw)
        r = 9.15 * S * k
        d.ellipse([X(PW / 2) - r, Y(PH / 2) - r, X(PW / 2) + r, Y(PH / 2) + r], outline=wc, width=lw)
        d.ellipse([X(PW / 2) - 3 * k, Y(PH / 2) - 3 * k, X(PW / 2) + 3 * k, Y(PH / 2) + 3 * k], fill=wc)
        for side in (0, 1):
            x0 = 0 if side == 0 else PW
            s = 1 if side == 0 else -1
            d.rectangle(sorted([X(x0), X(x0 + s * 16.5)]) and [min(X(x0), X(x0 + s * 16.5)), Y(PH / 2 - 20.16), max(X(x0), X(x0 + s * 16.5)), Y(PH / 2 + 20.16)], outline=wc, width=lw)
            d.rectangle([min(X(x0), X(x0 + s * 5.5)), Y(PH / 2 - 9.16), max(X(x0), X(x0 + s * 5.5)), Y(PH / 2 + 9.16)], outline=wc, width=lw)
            d.ellipse([X(x0 + s * 11) - 3 * k, Y(PH / 2) - 3 * k, X(x0 + s * 11) + 3 * k, Y(PH / 2) + 3 * k], fill=wc)
            gx0, gx1 = sorted([X(x0), X(x0 - s * 2.4)])
            if level >= 2:
                d.rectangle([gx0, Y(PH / 2 - 3.66), gx1, Y(PH / 2 + 3.66)], fill=(200, 205, 210))
                for yy in np.arange(PH / 2 - 3.66, PH / 2 + 3.66, 0.6):
                    d.line([gx0, Y(yy), gx1, Y(yy)], fill=(150, 155, 160), width=k)
                for xx in np.linspace(gx0, gx1, 5):
                    d.line([xx, Y(PH / 2 - 3.66), xx, Y(PH / 2 + 3.66)], fill=(150, 155, 160), width=k)
            d.rectangle([gx0, Y(PH / 2 - 3.66), gx1, Y(PH / 2 + 3.66)], outline=(255, 255, 255), width=int(3 * k))
    im = im.resize((W, H), Image.LANCZOS)
    if lights or night:
        a = np.asarray(im).astype(np.float32)
        yy, xx = np.mgrid[0:H, 0:W]
        cx, cy = W / 2, H / 2
        rr = np.sqrt(((xx - cx) / W) ** 2 + ((yy - cy) / H) ** 2)
        if night:
            a *= 0.30
            glow = np.zeros((H, W), np.float32)
            for (lx, ly) in ((0, 0), (W, 0), (0, H), (W, H)):
                dd = np.sqrt(((xx - lx) / W) ** 2 + ((yy - ly) / H) ** 2)
                glow += np.exp(-dd * 3.2) * 1.3
            glow += np.exp(-rr * 4.0) * 0.55
            a *= (1 + glow[..., None] * 1.1)
            a[..., 2] = a[..., 2] * 1.15 + 8
        else:
            a *= (1.12 - 0.45 * rr[..., None] ** 1.5)
            glow = np.exp(-(((xx - W * 0.85) / W) ** 2 + ((yy - 0) / H) ** 2) * 6)
            a += glow[..., None] * np.array([60, 55, 30])
        im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    return im


def render_match(m, t, level=2, stripes=True, crowd=True, lights=True, night=False, shadows=True,
                 user=None, rain=0.0, players=True, ball=True, frame=0):
    variant = (frame // 9) % 3 if crowd else 0
    img = background(level, stripes, crowd, lights, night, variant).copy()
    if level == 0 or not players:
        if ball and level > 0:
            pass
        return img
    p, z = m.ball(t)
    if shadows:
        sh = shadow_sprite()
        for tm in (0, 1):
            for i in range(6):
                x, y = px(*m.pos[tm][i])
                img.paste(sh, (int(x - sh.width / 2 + 5), int(y - sh.height / 2 + 7)), sh)
    order = sorted([(tm, i) for tm in (0, 1) for i in range(6)], key=lambda q: m.pos[q[0]][q[1]][1])
    nums = [1, 4, 5, 8, 9, 11]
    for tm, i in order:
        col = (GK_HOME if tm == 0 else GK_AWAY) if i == 0 else (HOME if tm == 0 else AWAY)
        if night:
            col = tuple(int(c * 0.85) for c in col)
        spr = player_sprite(col, nums[i], level, ring=(user == (tm, i)))
        x, y = px(*m.pos[tm][i])
        img.paste(spr, (int(x - spr.width / 2), int(y - spr.height / 2)), spr)
    if ball:
        x, y = px(*p)
        r = int(round(7 + min(z, 30) * 0.35))
        if shadows or z > 0.3:
            bs = shadow_sprite(9)
            img.paste(bs, (int(x - bs.width / 2 + 3 + z * 1.5), int(y - bs.height / 2 + 4)), bs)
        bsp = ball_sprite(r, level)
        img.paste(bsp, (int(x - bsp.width / 2), int(y - z * S * 0.55 - bsp.height / 2)), bsp)
    if user is not None:
        x, y = px(*m.pos[user[0]][user[1]])
        d = ImageDraw.Draw(img)
        d.polygon([(x - 9, y - 40), (x + 9, y - 40), (x, y - 29)], fill=(255, 225, 40))
    if rain > 0:
        d = ImageDraw.Draw(img, "RGBA")
        rng = random.Random(frame)
        for _ in range(int(380 * rain)):
            x0, y0 = rng.uniform(0, W), rng.uniform(0, H)
            d.line([x0, y0, x0 - 8, y0 + 30], fill=(200, 215, 255, 90), width=2)
    return img
