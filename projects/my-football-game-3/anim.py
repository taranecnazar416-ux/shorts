"""Turns matches and choreographed moments into frame states for web/scene.js.
Actor = [slot, x, y, dir, speed, phase, action, u, weight, clip?, height?]"""
import math
import numpy as np
from game import Match, Play, PW, PH, N

PI = math.pi


def lerp(a, b, u):
    return a + (b - a) * u


def cl(v, a=0.0, b=1.0):
    return min(b, max(a, v))


def ss(u):
    u = cl(u)
    return u * u * (3 - 2 * u)


def stride(v):                      # metres covered in one full left-right cycle
    return lerp(1.35, 3.7, cl((v - 1.2) / 6))


def ang(a, b):
    return (b - a + PI) % (2 * PI) - PI


def cam(p, l, fov=40, roll=0):
    return {"p": [round(float(v), 4) for v in p], "l": [round(float(v), 4) for v in l], "fov": round(float(fov), 3), "roll": round(float(roll), 3)}


def cam_mix(a, b, u):
    return cam([lerp(x, y, u) for x, y in zip(a["p"], b["p"])], [lerp(x, y, u) for x, y in zip(a["l"], b["l"])], lerp(a["fov"], b["fov"], u), lerp(a["roll"], b["roll"], u))


def orbit(cx, cy, r, h, a, lh=1.2, fov=35, roll=0):
    return cam([cx + r * math.cos(a), h, cy + r * math.sin(a)], [cx, lh, cy], fov, roll)


def shaky(c, t, amp=0.012, f=1.0):
    """Hand-held feel."""
    c = dict(c); d = math.dist(c["p"], c["l"])
    c["l"] = [c["l"][0] + d * amp * math.sin(t * 1.7 * f + 1), c["l"][1] + d * amp * 0.7 * math.sin(t * 2.3 * f), c["l"][2] + d * amp * math.sin(t * 1.3 * f + 2)]
    return c


def runner(i, a, b, v, t, act=None, u=0, w=1, ph0=0.0, stop=True):
    """Runs from a to b at speed v; stands (looking on) once there."""
    d = math.dist(a, b); s = v * t; th = math.atan2(b[1] - a[1], b[0] - a[0])
    k = cl(s / d) if stop else s / d
    left = d - s
    vv = v if not stop else (0 if left <= 0 else min(v, max(0.6, left * 3)))
    if t < 0:
        vv, k, s = 0, 0, 0
    return [i, lerp(a[0], b[0], k), lerp(a[1], b[1], k), th, vv, ph0 + (min(s, d) if stop else s) / stride(v), act, u, w]


class Sim:
    """Plays a Match and returns ready frame states with kicks, dives, celebrations and head-up running."""

    def __init__(self, m, play, home=0):
        self.m, self.play = m, play
        self.kicks = [(t, p or 0.4) for (t, k, p) in m.events if k == "kick"]
        self.shots = [s for s in m.segs if s.kind == "shot"]
        self.goals = [s.t1 for s in self.shots if s.result == "goal"]
        n = 2 * N
        self.phase, self.dir, self.spd = np.random.default_rng(3).random(n), np.array([0.0] * N + [PI] * N), np.zeros(n)
        self.prev, self.roll, self.pb, self.rd = None, 0.0, None, 0.0
        self.t = None
        self.cel0 = None

    def owner(self, t):
        s = self.m.seg_at(t)
        return None if s is None or s.kind in ("net",) else (s.team * N + s.rcv if s.kind in ("drib", "hold") else None)

    def step(self, t, real_dt=1 / 30):
        """Advance to sim time t and return (actors, ball)."""
        m = self.m
        dt = 0 if self.t is None else t - self.t
        self.t = t
        m.step(t)
        pos = np.concatenate([m.pos[0], m.pos[1]])
        if self.prev is None:
            self.prev = pos.copy()
        jump = np.hypot(*(pos - self.prev).T) > 4                     # reset after a goal: no fake sprint
        vel = (pos - self.prev) / dt if dt > 1e-4 else np.zeros_like(pos)
        vel[jump] = 0
        self.prev = pos.copy()
        (bx, by), bz = m.ball(t)
        out, seg = [], m.seg_at(t)
        kicker = None
        for (tk, pw) in self.kicks:
            big = pw >= 0.8
            pre, dur = (0.30, 0.56) if big else (0.22, 0.44)
            if tk - pre <= t < tk - pre + dur:
                kicker = (self.owner(tk - 0.01), (t - tk + pre) / dur, "kick" if big else "pass")
        for k in range(2 * N):
            tm, i = divmod(k, N)
            v = math.hypot(*vel[k])
            self.spd[k] += (min(v, 9.5) - self.spd[k]) * (min(1, dt * 9) if dt > 0 else 1)
            sp = self.spd[k]
            want = math.atan2(vel[k][1], vel[k][0]) if v > 0.9 else math.atan2(by - pos[k][1], bx - pos[k][0])
            act, u, w = None, 0, 1
            if i == 0:                                               # keeper always faces the ball
                want = math.atan2(by - pos[k][1], bx - pos[k][0])
                near = abs(bx - pos[k][0]) < 34
                if near and sp < 3:
                    act, u, w = "bounce", t, cl((34 - abs(bx - pos[k][0])) / 6)
                for s in self.shots:
                    if s.team != tm and s.t0 + 0.02 < t < s.t1 + 1.3:
                        side = (s.p1[1] - pos[k][1]) * (1 if tm == 1 else -1) > 0
                        act, u, w = ("dive" if side else "dive~"), cl((t - s.t0 - 0.02) / max(0.62, (s.t1 - s.t0) * 1.5)), 1
                        want = 0 if tm == 0 else PI
            if m.celebrate is not None:
                ct, corner = m.celebrate
                if self.cel0 is None:
                    self.cel0 = t
                far = math.dist(pos[k], corner)
                if ct == tm and i > 0 and far < 7:
                    act, u, w = "jump", t, 1
                elif ct != tm and i % 3 == 0 and i > 0:
                    act, u, w = "despair", cl((t - self.cel0) / 1.2), 1
            else:
                self.cel0 = None
            if kicker and kicker[0] == k:
                act, u = kicker[2], kicker[1]; w = cl(min(u, 1 - u) / 0.14)
                s1 = next((s for s in m.segs if s.t0 > t - 0.4 and s.kind in ("pass", "shot")), None)
                if s1 is not None:
                    want = math.atan2(s1.p1[1] - pos[k][1], s1.p1[0] - pos[k][0])
            self.dir[k] += ang(self.dir[k], want) * (min(1, dt * 9) if dt > 0 else 1)
            self.phase[k] += sp * dt / stride(max(sp, 1.2))
            out.append([k, round(float(pos[k][0]), 3), round(float(pos[k][1]), 3), round(float(self.dir[k]), 3), round(float(sp), 2), round(float(self.phase[k]) % 1, 4), act, round(u, 3), round(w, 3)])
        if self.pb is not None:
            d = math.dist((bx, by), self.pb)
            if d < 6:
                self.roll += d / 0.13 * 0.6
            if d > 0.01:
                self.rd = math.atan2(by - self.pb[1], bx - self.pb[0])
        self.pb = (bx, by)
        z = max(0, float(bz) * 0.55)
        x = float(bx)
        s = seg
        if s is not None and s.kind == "net":                       # ball drops in the net
            x, z = min(x, PW + 1.5), 0
        return out, [round(x, 3), round(float(by), 3), round(z, 3), round(self.roll, 2), round(self.rd, 3)]


class TvCam:
    """Main broadcast camera: follows the ball with a lazy pan, tighter near the box."""

    def __init__(self, fov=13.5, h=21, back=25):
        self.l, self.f, self.h, self.b = None, fov, h, back

    def __call__(self, ball, dt=1 / 30, zoom=1.0):
        x, y = cl(ball[0] + 2.5, 20, PW - 9), cl(ball[1], 16, PH - 18)
        t = np.array([x, y, self.f / zoom])
        self.l = t if self.l is None else self.l + (t - self.l) * (1 - math.exp(-dt * 3.6))
        x, y, f = self.l
        return cam([x * 0.86 + PW * 0.07, self.h, PH + self.b], [x, 0.5, y + 0.5], f)
