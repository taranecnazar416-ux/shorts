"""Scripted 11-a-side match. A Play lays ball segments on a timeline, Match.step() moves the 22 players around it."""
import math, random
import numpy as np

PW, PH = 105.0, 68.0

HOME, AWAY = (38, 108, 235), (226, 52, 64)
GK_HOME, GK_AWAY = (30, 196, 120), (245, 176, 34)
# 4-3-3: goalkeeper, four defenders, three midfielders, three forwards (the ball owner at kick-off is 9)
FORM = [(4, 34), (20, 12), (17, 26), (17, 42), (20, 56), (36, 34), (42, 20), (42, 48), (60, 13), (62, 34), (60, 55)]
N = len(FORM)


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
        self.pos = [np.array([form_pos(tm, i) for i in range(N)], float) for tm in (0, 1)]
        self.vel = [np.zeros((N, 2)) for _ in (0, 1)]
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
        tg, sp = [np.zeros((N, 2)) for _ in (0, 1)], [np.full(N, 7.0) for _ in (0, 1)]
        presser = None
        if s and s.kind in ("drib", "hold", "pass", "free"):
            d = 1 - team_ball
            dist = [np.hypot(*(self.pos[d][i] - (bx, by))) for i in range(1, N)]
            presser = 1 + int(np.argmin(dist))
        for tm in (0, 1):
            ad = adir(tm)
            for i in range(N):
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
                    target, speed = (cx - ad * (i % 4) * 1.5, cy + (i - 5) * 0.9 * (1 if cy < PH / 2 else -1)), 8.5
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
            for i in range(N):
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
        allp = [(tm, i) for tm in (0, 1) for i in range(N)]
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
            self._seg(0.9, self.clamp((PW - 14 if ad > 0 else 14, gy + (9 if gy < 34 else -9))), "pass", rcv=3, team=d)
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
        self.team, self.own = team, 9
        self.p = np.array([PW / 2, PH / 2])
        self.ev("reset")
        self.ev("whistle")
        return self._seg(dt, self.p, "hold", rcv=9, team=team)

    # ------------------------------------------------------------ higher level
    def auto(self, until, seed=0, zone=(30, 75)):
        rng = random.Random(seed)
        while until - self.t > 2.2:
            r = rng.random()
            others = [i for i in range(1, N) if i != self.own]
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
                cand = [i for i in range(1, N) if i != self.own]
                i = min(cand, key=lambda c: abs(self.est(self.team, c)[1] - dest[1]) + 0.3 * abs(self.est(self.team, c)[0] - dest[0]))
                self.pass_(i, step * 0.65, dest)
                self.drib(step * 0.35, 2.5, 0)
            else:
                self.drib_to(step, dest)
        self.shoot(shot_dt, gy, result, h=h)
        return self


