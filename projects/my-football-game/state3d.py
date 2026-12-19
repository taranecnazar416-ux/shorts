"""Turns the Match simulation into per-frame 3D states (players, ball, camera) for web/scene.js."""
import math
import numpy as np
from game import PW, PH


class Tracker:
    """Keeps animation state between frames: run phase, facing, kicks, ball roll."""

    def __init__(self, m):
        self.m = m
        self.prev = None
        self.phase = np.zeros(12)
        self.dir = np.array([0.0] * 6 + [math.pi] * 6)
        self.kick_t = np.full(12, -9.0)
        self.roll = 0.0
        self.prev_ball = None

    def on_event(self, kind, sim_t):
        if kind == "kick":
            s = self.m.seg_at(sim_t + 1e-3)
            (bx, by), _ = self.m.ball(sim_t)
            tm = s.team if s else 0
            # the kicker is the closest player of the kicking team just before the kick
            best, bd = None, 1e9
            for team in (0, 1):
                for i in range(6):
                    d = math.hypot(*(self.m.pos[team][i] - (bx, by)))
                    if d < bd:
                        best, bd = team * 6 + i, d
            if best is not None and bd < 4:
                self.kick_t[best] = sim_t

    def state(self, sim_t, dt, t, cam, user=None, rain=0.0, hype=0.0):
        m = self.m
        pos = np.concatenate([m.pos[0], m.pos[1]])
        if self.prev is None:
            self.prev = pos.copy()
        vel = (pos - self.prev) / max(dt, 1e-3) if dt > 0 else np.zeros_like(pos)
        self.prev = pos.copy()
        (bx, by), bz = m.ball(sim_t)
        out = []
        for k in range(12):
            team, i = divmod(k, 6)
            vx, vy = vel[k]
            spd = math.hypot(vx, vy)
            if spd > 0.6:
                want = math.atan2(vy, vx)
            else:
                want = math.atan2(by - pos[k][1], bx - pos[k][0])
            d = (want - self.dir[k] + math.pi) % (2 * math.pi) - math.pi
            self.dir[k] += d * min(1, dt * 10) if dt > 0 else d
            self.phase[k] += spd * dt * 1.9
            kp = (sim_t - self.kick_t[k]) / 0.35
            kick = kp if 0 <= kp <= 1 else 0
            cel = 1 if (m.celebrate is not None and m.celebrate[0] == team and i > 0
                        and math.hypot(*(pos[k] - m.celebrate[1])) < 9) else 0
            dive = 0
            s = m.seg_at(sim_t)
            if i == 0 and s is not None and s.kind == "shot" and s.result == "save" and s.team != team and sim_t > s.t0 + 0.2 * (s.t1 - s.t0):
                dive = 1 if (s.p1[1] - pos[k][1]) * (1 if team == 0 else -1) > 0 else -1
            out.append([round(float(pos[k][0]), 3), round(float(pos[k][1]), 3), round(float(self.dir[k]), 3),
                        round(spd, 2), round(float(self.phase[k]), 3), round(kick, 3), cel, dive])
        if self.prev_ball is not None:
            self.roll += math.hypot(bx - self.prev_ball[0], by - self.prev_ball[1]) / 0.3
        self.prev_ball = (bx, by)
        u = -1 if user is None else user[0] * 6 + user[1]
        return {"t": round(t, 3), "cam": cam, "p": out, "b": [round(float(bx), 3), round(float(by), 3), round(float(bz) * 0.55, 3), round(self.roll, 3)],
                "u": u, "rain": rain, "hype": hype}


class Camera:
    """Broadcast-style camera that follows the ball smoothly. Modes: tv, close, low, orbit, high."""

    def __init__(self, mode="tv"):
        self.mode = mode
        self.look = None
        self.zoom = 1.0

    def __call__(self, ball, t, dt, mode=None, zoom=1.0, target=None):
        mode = mode or self.mode
        bx, by = ball if target is None else target
        tx = min(PW - 18, max(18, bx))
        ty = min(PH - 14, max(14, by))
        if self.look is None:
            self.look = np.array([tx, ty], float)
        k = 1 - math.exp(-dt * (3.0 if mode in ("tv", "high") else 5.0)) if dt > 0 else 1
        self.look += (np.array([tx, ty]) - self.look) * k
        self.zoom += (zoom - self.zoom) * (1 - math.exp(-dt * 4)) if dt > 0 else (zoom - self.zoom)
        lx, ly = self.look
        if mode == "tv":
            fov = 25 / self.zoom
            return {"p": [lx * 0.85 + PW * 0.075, 24, PH + 30], "l": [lx, 0, ly - 1], "fov": fov}
        if mode == "high":
            return {"p": [PW / 2, 95, PH + 70], "l": [PW / 2, 0, PH / 2 + 2], "fov": 34 / self.zoom}
        if mode == "close":
            return {"p": [lx - 4, 11, ly + 22], "l": [lx + 2, 0.8, ly], "fov": 34 / self.zoom}
        if mode == "low":
            return {"p": [bx - 13, 2.6, by + 7], "l": [bx + 6, 1.2, by - 1], "fov": 42 / self.zoom}
        if mode == "goal":
            gx = PW + 9 if (target or ball)[0] > PW / 2 else -9
            return {"p": [gx, 4.5, PH / 2 + 5], "l": [float(ball[0]), 0.8, float(ball[1])], "fov": 38 / self.zoom}
        if mode == "orbit":
            a = t * 0.18
            r = 95
            return {"p": [PW / 2 + r * math.cos(a), 42, PH / 2 + r * math.sin(a)], "l": [PW / 2, 0, PH / 2], "fov": 38}
        raise ValueError(mode)
