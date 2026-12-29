#!/usr/bin/env python3
"""Assemble "I Made My Own Minecraft With AI" (1920x1080) with the original 3D block game BLOCKLANDS.

Pipeline:  export (scene states -> 3D layers JSON)  ->  web/render.js (three.js frames)  ->  composite (overlays)
           ->  custom transitions + mixed audio.
Needs voice/partNN.wav + voice/timings.json (make_voice.py).
Usage: .venv/bin/python projects/my-block-game/make_video.py [--only=1,G1] [--preview] [--mix]
"""
import copy, hashlib, json, math, os, random, subprocess, sys, wave
from multiprocessing import Pool
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from world import (main_world, cave_world, arena_world, HOUSE, AIR, GRASS, DIRT, STONE, LOG, LEAVES, PLANKS, CRYSTAL, TORCH, COBBLE)
from ui import *

FPS, LEAD, XF = 30, 0.45, 0.4
BUILD = os.path.join(HERE, "build")
B3D = os.path.join(BUILD, "3d")
VOICE = os.path.join(HERE, "voice")
TIMINGS = {int(k): v for k, v in json.load(open(os.path.join(VOICE, "timings.json"))).items()}

SEQ = [1, 2, 3, 4, 5, "G1", 6, 7, 8, "G2", 9, 10, "G3", 11, 12, 13]
TRANS = ["pixel", "blocks", "whip_l", "zoom", "blocks", "pixel", "whip_r", "spin", "blocks", "zoom", "whip_u", "pixel", "glitch", "blocks", "whip_l"]
TRANS_SFX = {"glitch": ["glitch", "boom"], "whip_l": ["swoosh"], "whip_r": ["swoosh"], "whip_u": ["swoosh"],
             "zoom": ["swoosh_big", "boom"], "spin": ["swoosh_big"], "blocks": ["blocks", "swoosh"], "pixel": ["pixel", "swoosh"]}


def wav_dur(p):
    with wave.open(p) as w:
        return w.getnframes() / w.getframerate()


PAD = {1: 0.7, 2: 0.8, 5: 1.0, 6: 1.2, 9: 1.4, 11: 5.4, 13: 2.6}
DUR = {n: LEAD + wav_dur(os.path.join(VOICE, f"part{n:02d}.wav")) + PAD.get(n, 0.9) for n in TIMINGS}
DUR.update({"G1": 3.2, "G2": 4.2, "G3": 3.8, "TH": 1 / FPS})


def L(n, i, frac=0.0):
    a, b, _ = TIMINGS[n][i]
    return LEAD + a + (b - a) * frac


# ======================================================================== worlds
W_MAIN, W_CAVE, W_ARENA = main_world(), cave_world(), arena_world()
WPATH = {"main": W_MAIN.save(), "cave": W_CAVE.save(), "arena": W_ARENA.save()}
WORLD = {"main": W_MAIN, "cave": W_CAVE, "arena": W_ARENA}
HX, HZ = HOUSE
HG = W_MAIN.ground(HX + 2, HZ + 2)          # floor height of the house plot


def house_blocks():
    """The ugly box: 5x5 planks, 4 high, door on the +z side, two windows, flat roof, torches."""
    out = []
    for y in range(HG, HG + 4):
        for x in range(HX, HX + 5):
            for z in range(HZ, HZ + 5):
                edge = x in (HX, HX + 4) or z in (HZ, HZ + 4)
                if not edge:
                    continue
                if x == HX + 2 and z == HZ + 4 and y < HG + 2:
                    continue                                   # door
                if z == HZ + 2 and x in (HX, HX + 4) and y == HG + 1:
                    continue                                   # windows
                out.append((x, y, z, LOG if (x in (HX, HX + 4) and z in (HZ, HZ + 4)) else PLANKS))
    for x in range(HX - 1, HX + 6):
        for z in range(HZ - 1, HZ + 6):
            out.append((x, HG + 4, z, PLANKS))
    return out


HOUSE_EDITS = [[x, y, z, t] for x, y, z, t in house_blocks()]
TORCHES = [[HX + 1, HG, HZ + 5, TORCH], [HX + 3, HG, HZ + 5, TORCH]]


# ======================================================================== motion helpers
def lerp(a, b, u):
    return a + (b - a) * u


def lerp_ang(a, b, u):
    d = (b - a + math.pi) % (2 * math.pi) - math.pi
    return a + d * u


def cam(p, l, fov=50, roll=0):
    c = {"p": [round(v, 3) for v in p], "l": [round(v, 3) for v in l], "fov": fov}
    if roll:
        c["roll"] = roll
    return c


def follow(x, y, z, ang, dist=6.5, h=2.8, lh=1.4, fov=50, side=0.0):
    """Camera behind/around a point; ang = direction the camera looks along (yaw)."""
    cx = x - math.sin(ang) * dist + math.cos(ang) * side
    cz = z - math.cos(ang) * dist - math.sin(ang) * side
    return cam((cx, y + h, cz), (x, y + lh, z), fov)


def orbit(cx, cy, cz, r, h, a, fov=45, lh=0.0):
    return cam((cx + math.sin(a) * r, cy + h, cz + math.cos(a) * r), (cx, cy + lh, cz), fov)


def cam_mix(a, b, u):
    u = ease(u)
    return cam([lerp(p, q, u) for p, q in zip(a["p"], b["p"])], [lerp(p, q, u) for p, q in zip(a["l"], b["l"])], lerp(a["fov"], b["fov"], u))


class Actor:
    """Walks through keyframes [(t, x, z)]; y from the world floor; yaw from the direction of travel."""

    def __init__(self, w, keys, face=0.0, floor=None, ystart=None):
        self.w, self.keys, self.face = w, keys, face
        self.floor = floor or (lambda x, z: w.ground(x, z))
        self.dist, self.yaws = [0.0], [face]
        for (t0, x0, z0), (t1, x1, z1) in zip(keys, keys[1:]):
            dd = math.hypot(x1 - x0, z1 - z0)
            self.dist.append(self.dist[-1] + dd)
            self.yaws.append(math.atan2(x1 - x0, z1 - z0) if dd > 0.05 else self.yaws[-1])

    def seg(self, t):
        k = self.keys
        if t <= k[0][0]:
            return 0, 0.0
        for i in range(len(k) - 1):
            if t < k[i + 1][0]:
                return i, (t - k[i][0]) / max(1e-6, k[i + 1][0] - k[i][0])
        return len(k) - 2, 1.0

    def xz(self, t):
        if len(self.keys) == 1:
            return self.keys[0][1], self.keys[0][2]
        i, u = self.seg(t)
        (_, x0, z0), (_, x1, z1) = self.keys[i], self.keys[i + 1]
        return lerp(x0, x1, u), lerp(z0, z1, u)

    def moving(self, t):
        if len(self.keys) == 1:
            return False
        i, u = self.seg(t)
        (_, x0, z0), (_, x1, z1) = self.keys[i], self.keys[i + 1]
        return 0 < u < 1 and math.hypot(x1 - x0, z1 - z0) > 0.05

    def walk(self, t):
        if len(self.keys) == 1 or not self.moving(t):
            return 0.0
        i, u = self.seg(t)
        return (self.dist[i] + (self.dist[i + 1] - self.dist[i]) * u) * 2.1

    def yaw(self, t):
        if len(self.keys) == 1:
            return self.face
        i, u = self.seg(t)
        y1 = self.yaws[i + 1]
        if u >= 1 and i == len(self.keys) - 2:
            return y1
        tt = t - self.keys[i][0]
        return lerp_ang(self.yaws[i], y1, min(1, tt / 0.25))

    def y(self, t):
        x, z = self.xz(t)
        x2, z2 = self.xz(t + 0.1)
        return max(self.floor(x, z), self.floor(x2, z2))

    def state(self, t, swing=0.0, tool=0, hurt=0.0, anim=0, dy=0.0, yaw=None, y=None):
        x, z = self.xz(t)
        yy = (self.y(t) if y is None else y) + dy
        an = anim
        if an == 0 and (dy > 0.05 or (self.moving(t) and self.y(t + 0.1) > self.y(t - 0.12))):
            an = 3
        return [round(x, 3), round(yy, 3), round(z, 3), round(self.yaw(t) if yaw is None else yaw, 3), round(self.walk(t), 3),
                round(swing, 3), tool, round(hurt, 3), an]


def hop_arc(t, t0, dur, h):
    if t0 <= t <= t0 + dur:
        u = (t - t0) / dur
        return 4 * h * u * (1 - u)
    return 0.0


def swing_at(t, times, dur=0.42):
    for ts in times:
        if ts - dur * 0.55 <= t < ts + dur * 0.45:
            return (t - (ts - dur * 0.55)) / dur
    return 0.0


TOOLS = {"none": 0, "pick": 1, "sword": 2, "cpick": 3, "block": 4, "torch": 5}


# ======================================================================== 3D layers
class Reader:
    def __init__(self, key):
        self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", os.path.join(B3D, key + ".mp4"), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                                  stdout=subprocess.PIPE, bufsize=W * H * 3 * 2)
        self.scr = json.load(open(os.path.join(B3D, key + ".scr.json")))
        self.i = 0

    def next(self):
        buf = self.p.stdout.read(W * H * 3)
        img = Image.frombytes("RGB", (W, H), buf)
        s = self.scr[min(self.i, len(self.scr) - 1)]; self.i += 1
        return img, s


_thumbs = {}


def thumb(key):
    if key not in _thumbs:
        out = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(B3D, f"TH_{key}.mp4"), "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
        _thumbs[key] = Image.frombytes("RGB", (W, H), out)
    return _thumbs[key]


BLANK = Image.new("RGB", (W, H), (0, 0, 0))
_CUR = [None]


class Scene:
    ver = None
    caps = True

    def __init__(self, n, mode):
        self.n, self.mode = n, mode
        self.D = DUR[n]
        self.sfx, self.layers, self.readers = [], {}, {}
        self.tl, self.fxe = [], []
        self._once, self._fk, self._main, self.cut_t, self.cut_dir = set(), [], None, -9, 1
        self.scr = None
        self.t = 0.0
        self.setup()

    def setup(self):
        pass

    def at(self, t, kind):
        self.sfx.append((t, kind))

    def once(self, t, kind):
        k = (round(t, 2), kind)
        if k not in self._once:
            self._once.add(k)
            self.sfx.append((t, kind))

    # ---------------------------------------------- world edits + particles on a timeline
    def edit(self, t, edits):
        self.tl.append((t, [list(e) for e in edits]))

    def mine(self, w, t, x, y, z, swings=2):
        n0 = len(w.edits)
        bt = w.mine(x, y, z)
        self.edit(t, w.edits[n0:])
        self.fxe.append((t, "b", x + 0.5, y + 0.5, z + 0.5, bt))
        for k in range(swings):
            self.at(t - 0.42 * (swings - k), "dig")
        self.at(t, "break")
        return bt

    def place(self, w, t, x, y, z, bt, sound=True):
        n0 = len(w.edits)
        w.set(x, y, z, bt)
        self.edit(t, w.edits[n0:])
        if sound:
            self.at(t, "place")

    def burst(self, t, kind, x, y, z, a=0):
        self.fxe.append((t, kind, x, y, z, a))

    def ed(self, t):
        out = []
        for te, e in self.tl:
            if te <= t:
                out += e
        return out

    def fx(self, t):
        return [[k, round(x, 2), round(y, 2), round(z, 2), round(t - t0, 3), a] for (t0, k, x, y, z, a) in self.fxe if 0 <= t - t0 < 2.6]

    # ---------------------------------------------- per-frame
    def tick(self, t, dt, frame):
        self.t = t
        _CUR[0] = self
        self._fk = []
        img = self.draw(t, frame)
        if self._fk:
            if self._main is not None and self._fk[0] != self._main and frame > 0:
                self.cut_t, self.cut_dir = t, -self.cut_dir
                self.once(t - 0.12, "whip")
            self._main = self._fk[0]
        if self.mode == "comp":
            if t - self.cut_t < 0.3:
                img = cut_fx(img, (t - self.cut_t) / 0.3, self.cut_dir)
            HUD_ON[0] = False
            self.hud(img, t)
            if self.ver:
                badge(img, self.ver)
            if self.caps and isinstance(self.n, int) and self.n != 1:
                captions(img, self.n, t)
        return img

    def hud(self, img, t):
        pass

    def game(self, look, c, key=None, world="main", p=None, m=None, day=1.0, ed=None, fx=None, titan=False, bloom=False, **extra):
        key = f"{self.n}_{key or look}"
        self._fk.append(key)
        if self.mode == "export":
            st = {"t": round(self.t, 3), "cam": c, "day": round(day, 3)}
            if p is not None:
                st["p"] = p
            if m:
                st["m"] = m
            if ed:
                st["ed"] = ed
            if fx:
                st["fx"] = fx
            st.update(extra)
            style = {"look": look, "world": WPATH[world]} if look != "void" else {"look": "void"}
            if titan:
                style["titan"] = True
            if bloom:
                style["bloom"] = True
            self.layers.setdefault(key, {"style": style, "frames": []})["frames"].append(st)
            self.scr = None
            return BLANK.copy()
        if key not in self.readers:
            self.readers[key] = Reader(key)
        img, self.scr = self.readers[key].next()
        return img

    def draw(self, t, frame):
        return BLANK.copy()


def sfx_once(t, kind):
    sc = _CUR[0]
    if sc is not None:
        sc.once(t, kind)


# ======================================================================== captions
def word_times(n, i):
    a, b, text = TIMINGS[n][i]
    a += LEAD; b += LEAD
    words = text.split()
    tot = sum(len(w) + 1 for w in words)
    out, acc = [], 0
    for w in words:
        s = a + (b - a) * acc / tot
        acc += len(w) + 1
        out.append((s, a + (b - a) * acc / tot, w))
    return out


def captions(img, n, t):
    """Chunks of up to 4 words in the rounded display font; the spoken word turns lime and lifts."""
    for i, (a, b, text) in enumerate(TIMINGS[n]):
        if not (LEAD + a - 0.05 <= t <= LEAD + b + 0.3):
            continue
        wt = word_times(n, i)
        chunks, cur = [], []
        for w in wt:
            cur.append(w)
            if len(cur) >= 4 or w[2].endswith((",", ".", "?", "!", ":")) and len(cur) >= 2:
                chunks.append(cur); cur = []
        if cur:
            chunks.append(cur)
        for c in chunks:
            if c[0][0] - 0.05 <= t < c[-1][1] or (c is chunks[-1] and t >= c[0][0]):
                f = font(66, "c")
                words = [w[2].upper() for w in c]
                widths = [f.getlength(w + " ") for w in words]
                x = W / 2 - sum(widths) / 2
                d = ImageDraw.Draw(img)
                sc = ease_back((t - c[0][0]) / 0.18)
                y = (882 if HUD_ON[0] else 985) + (1 - sc) * 24
                for (s, e, _), w, wd in zip(c, words, widths):
                    on = s <= t < e + 0.05
                    col = LIME if on else WHITE
                    yy = y - (8 if on else 0)
                    d.text((x + 4, yy + 6), w, font=f, fill=INK, stroke_width=8, stroke_fill=INK, anchor="lm")
                    d.text((x, yy), w, font=f, fill=col, stroke_width=8, stroke_fill=INK, anchor="lm")
                    x += wd
                return


def big_words(img, n, t, cy=H / 2 + 10, size=210, line=None):
    for i in range(len(TIMINGS[n])):
        if line is not None and i != line:
            continue
        for j, (s, e, w) in enumerate(word_times(n, i)):
            if s <= t < e + 0.06:
                im = text_img(w.upper().strip(".,"), size, LIME if j % 3 == 2 else WHITE)
                u = (t - s) / 0.12
                sc = 1.35 - 0.35 * min(1, u)
                paste_c(img, im, W / 2, cy, sc * min(1, 1500 / im.width), rot=(i % 2 * 2 - 1) * 2)
                return


# ======================================================================== scenes
P_START = (HX + 2.5, HZ + 9.5)


def walker_main(keys, face=math.pi):
    return Actor(W_MAIN, keys, face)


class P1(Scene):
    """Hook: the world builds itself, sharp shots of what's inside, prompts fly in, the big question."""
    caps = False

    def setup(self):
        for i in range(4):
            self.at(L(1, i), "boom")
        self.at(0.3, "rumble")
        wt = word_times(1, 1)
        self.shots = [wt[0][0]] + [s_ for s_, e_, w in wt if w.strip(",.").lower() in ("mountains", "caves", "monsters", "boss")]
        for k in self.shots[1:]:
            self.at(k - 0.03, "whip")
        self.prompts = ["add mountains", "now add caves", "make some monsters", "add a giant boss"]
        self.pt = [L(1, 2, 0.12 + 0.17 * j) for j in range(4)]
        for k in self.pt:
            self.at(k, "ui_pop")
        self.at(L(1, 2, 0.8), "stamp")
        self.at(L(1, 3, 0.2), "riser"); self.at(L(1, 3), "braam"); self.at(L(1, 3) - 0.05, "M:L0")
        self.at(L(1, 3, 0.15), "pop")
        self.gl = [Actor(W_MAIN, [(0, 62.5 + k * 1.6, 74.5 - k), (8, 56.5 + k * 1.4, 67.5)]) for k in range(3)]

    def draw(self, t, frame):
        if t < L(1, 1):
            # line 1: the world literally builds itself
            r1 = L(1, 1) - 0.3
            rise = min(1.0, max(0.0, (t - 0.3) / (r1 - 0.3))) * 1.25
            img = self.game("pro", orbit(56, 12, 56, 74, 36, 0.4 + t * 0.07, 46), key="hrise", rise=round(rise, 3), rc=[56, 56, 80])
            tag(img, t, 0.25, "YESTERDAY", 300, 140, GOLD, 50)
            big_words(img, 1, t, cy=860, size=130, line=0)
        elif t < L(1, 2):
            sh = self.shots
            k = max(i for i, s_ in enumerate(sh) if t >= s_ - 0.03)
            u = t - sh[k]
            if k == 0:
                img = self.game("pro", orbit(56, 14, 56, 58, 30, 1.6 + t * 0.06, 46), key="world", ed=HOUSE_EDITS); lab, col = "TODAY", LIME
            elif k == 1:
                img = self.game("pro", cam((24 + u * 2, 21, 34), (6, 27, 2), 48), key="mtn", ed=HOUSE_EDITS); lab, col = "MOUNTAINS", WHITE
            elif k == 2:
                img = self.game("cave", cam((26, 13.5, 31), (40, 9, 34), 60), world="cave", key="cave"); lab, col = "CAVES", SKY
            elif k == 3:
                m = [[1, *g.state(t)[:3], g.yaw(t) + math.pi, (t * 1.7 + j * 0.3) % 1, 0, 1] for j, g in enumerate(self.gl)]
                img = self.game("pro", cam((63, HG + 3.0, 76), (57.5, HG + 0.8, 67), 52), key="night", m=m, day=0.08, ed=HOUSE_EDITS + TORCHES, bloom=True)
                lab, col = "MONSTERS", PURP
            else:
                img = self.game("dusk", cam((36, 16, 52), (36, 18, 30), 55), world="arena", key="boss", m=[[2, 36, 12, 30, 0, t * 0.3, 0, 0, 0, 0, 1]], titan=True)
                lab, col = "A GIANT BOSS", RED
            img = zoom(img, 1.1 - 0.1 * min(1, u / 0.5))
            img = flash(img, t, sh[k], 0.1)
            pop(img, lab, t, sh[k], W / 2, 900, 120, col)
        elif t < L(1, 3):
            # line 3: the prompts that built it
            img = self.game("pro", orbit(56, 14, 56, 60, 28, 2.4 + t * 0.05, 46), key="orbit", ed=HOUSE_EDITS)
            img = blur(img, 8, 2.2, 0.45)
            for j, (txt, t0) in enumerate(zip(self.prompts, self.pt)):
                if t < t0:
                    continue
                u = ease_back((t - t0) / 0.3)
                f = font(40, "mono")
                w = int(f.getlength(txt) + 170)
                im = Image.new("RGBA", (w + 8, 104), (0, 0, 0, 0))
                d = ImageDraw.Draw(im)
                d.rounded_rectangle([6, 10, w + 6, 102], 26, fill=(0, 0, 0, 90))
                d.rounded_rectangle([0, 0, w, 92], 26, fill=CREAM + (255,), outline=(222, 218, 208, 255), width=3)
                im.alpha_composite(claude_icon(54, (t - t0) * 90), (22, 19))
                d.text((96, 46), txt, font=f, fill=(38, 36, 32), anchor="lm")
                x = W / 2 + (-330 if j % 2 == 0 else 330)
                paste_c(img, im, x, 200 + j * 150, u, rot=(-3 if j % 2 == 0 else 3))
            stamp(img, t, L(1, 2, 0.8), "JUST BY TALKING", W / 2, 860, LIME, 80, rot=-4)
        else:
            img = self.game("dusk", cam((36, 14, 46), (36, 18, 30), 50), world="arena", key="boss2", m=[[2, 36, 12, 30, 0, 0, 0, 0, 0, 0, 1]], titan=True)
            img = blur(img, 10, 2.5, 0.4)
            img = zoom(img, 1 + 0.05 * (t - L(1, 3)))
            u = ease_back((t - L(1, 3, 0.05)) / 0.35) if t >= L(1, 3, 0.05) else 0
            if u > 0:
                q = text_img("BETTER THAN", 110, WHITE); q2 = text_img("MINECRAFT?", 170, GOLD)
                paste_c(img, q, W / 2, 330, u, rot=-2)
                paste_c(img, q2, W / 2, 500, u, rot=2)
            if t >= L(1, 3, 0.4):
                for j, (lab, col) in enumerate((("YES", LIME), ("NO", RED))):
                    t0 = L(1, 3, 0.4) + j * 0.12
                    if t >= t0:
                        paste_c(img, button_img(lab, col, 70, tcol=WHITE), W / 2 + (j * 2 - 1) * 220, 720, ease_back((t - t0) / 0.3))
                cursor(img, W / 2 + 120 * math.sin(t * 2.2), 760 + 25 * math.cos(t * 3))
            pop(img, "WATCH TILL THE END", t, L(1, 3, 0.62), W / 2, 930, 64, WHITE)
        for i in range(4):
            img = flash(img, t, L(1, i), 0.12)
        return img


class P2(Scene):
    """Like + subscribe ask, then the title card and the challenge."""

    def setup(self):
        self.like = L(2, 0, 0.45); self.sub = L(2, 0, 0.62); self.bell = L(2, 0, 0.78)
        for k in (self.like, self.sub, self.bell):
            self.at(k, "click"); self.at(k + 0.02, "pop")
        self.at(L(2, 1) - 0.05, "boom"); self.at(L(2, 1), "M:L1")
        self.at(L(2, 2, 0.12), "stamp")
        for j in range(2):
            self.at(L(2, 2, 0.55 + 0.2 * j), "pop")
        self.at(L(2, 3), "boom"); self.at(L(2, 3) - 0.05, "M:L2")

    def draw(self, t, frame):
        g = self.game("pro", orbit(56, 14, 56, 58, 26, 1.2 + t * 0.04, 46), key="orbit", ed=HOUSE_EDITS)
        if t < L(2, 1):
            img = blur(g, 6, 1.8, 0.45)
            pop(img, "BEFORE WE START...", t, 0.25, W / 2, 230, 92, WHITE)
            liked, subbed, rung = t >= self.like, t >= self.sub, t >= self.bell
            lk = button_img("LIKED" if liked else "LIKE", SKY if liked else WHITE, 64, thumbs_up(64, WHITE if liked else INK), WHITE if liked else INK)
            sb = button_img("SUBSCRIBED" if subbed else "SUBSCRIBE", (120, 120, 130) if subbed else RED, 64, None, WHITE)
            bl = button_img("", GOLD if rung else WHITE, 64, bell_icon(64, INK), INK, pad=40)
            xs = [W / 2 - 520, W / 2 + 60, W / 2 + 520]
            for j, (b_, x) in enumerate(zip((lk, sb, bl), xs)):
                t0 = 0.6 + j * 0.15
                if t >= t0:
                    hit = [self.like, self.sub, self.bell][j]
                    k = 0.9 if hit <= t < hit + 0.1 else 1.0
                    paste_c(img, b_, x, 520, ease_back((t - t0) / 0.3) * k, rot=(math.sin((t - hit) * 30) * 6 * max(0, 1 - (t - hit) / 0.4)) if t >= hit else 0)
            # cursor travels to each button and clicks
            pts = [(W / 2, 900), (xs[0] + 40, 540), (xs[1] + 40, 540), (xs[2] + 20, 540), (xs[2] + 200, 760)]
            tms = [0.8, self.like, self.sub, self.bell, self.bell + 0.8]
            cx, cy = pts[-1]
            for (a, b_), (p0, p1) in zip(zip(tms, tms[1:]), zip(pts, pts[1:])):
                if t < b_:
                    u = ease((t - a) / max(0.01, b_ - a)) if t >= a else 0
                    cx, cy = lerp(p0[0], p1[0], u), lerp(p0[1], p1[1], u)
                    break
            cursor(img, cx, cy, any(0 <= t - k < 0.1 for k in tms[1:4]))
            pop(img, "IT REALLY HELPS!", t, L(2, 0, 0.82), W / 2, 760, 70, LIME)
            return img
        img = blur(g, 5, 1.5, 0.3)
        overlay(img, lambda d: d.rectangle([0, 0, W, H], fill=(10, 8, 30, 90)))
        paste_c(img, logo_img(), W / 2, 250, 1.0 * ease_back((t - L(2, 1)) / 0.45), rot=math.sin(t * 1.5) * 1.5)
        items = ["PLAY", "WORLDS", "CRAFTING", "SETTINGS"]
        if t < L(2, 2):
            for j, s_ in enumerate(items):
                t0 = L(2, 1) + 0.3 + j * 0.1
                if t >= t0:
                    paste_c(img, button_img(s_, LIME if j == 0 else WHITE, 50), W / 2, 520 + j * 120, ease_back((t - t0) / 0.3))
            tag(img, t, L(2, 1, 0.35), "BORN IN A CHAT", 400, 540, WHITE, 46, icon="claude")
            tag(img, t, L(2, 1, 0.6), "100% MY GAME", 1520, 540, GOLD, 46)
        else:
            pop(img, "MY ONE RULE:", t, L(2, 2, 0.02), W / 2, 470, 90, GOLD)
            stamp(img, t, L(2, 2, 0.12), "I DON'T TOUCH THE CODE", W / 2, 620, RED, 70, rot=-3)
            for j, s_ in enumerate(["I DESCRIBE IT", "CLAUDE BUILDS IT"]):
                tag(img, t, L(2, 2, 0.55 + 0.2 * j), s_, W / 2 + (j * 2 - 1) * 400, 800, LIME if j else WHITE, 54, icon="claude" if j else None)
        if t >= L(2, 3):
            img = blur(zoom(img, 1 + 0.15 * ease((t - L(2, 3)) / 0.6)), 8, 2.5, 0.45)
            img = flash(img, t, L(2, 3), 0.2)
            pop(img, "LET'S BUILD!", t, L(2, 3), W / 2, 520, 220, GOLD)
        return img


class P3(Scene):
    ver = "v0.1"

    def setup(self):
        self.cut = [s_ for s_, e_, w in word_times(3, 1) if w.startswith("one")][0] - 0.05
        self.at(self.cut, "boom"); self.at(self.cut, "M:CUT"); self.at(L(3, 3), "M:L0")
        for j in range(3):
            self.at(L(3, 2, 0.05 + 0.3 * j), "stamp")
        self.at(L(3, 3, 0.1), "scratch")

    def draw(self, t, frame):
        if t < self.cut:
            img = Image.new("RGB", (W, H), (226, 222, 212))
            msgs = ([(L(3, 0, 0.12), "you", "Make me a block game.", "type"), (L(3, 1, 0.1), "ai", "", "think")] if t < L(3, 1, 0.45)
                    else [(0, "you", "Make me a block game.", "show"), (L(3, 1, 0.45), "ai", "Done! Here is your block game:", "text")])
            chat(img, t, msgs, sfx_once)
            return zoom(img, 1 + 0.3 * ease(t / self.cut), 960, 330)
        u = t - self.cut
        d = 3.8 + 1.5 * min(1, u / 6)
        img = self.game("void", cam((math.sin(0.5) * d, 1.2 + 0.2 * d / 4, math.cos(0.5) * d), (0, 0, 0), 40), key="cube", spin=u * 0.5)
        img = flash(img, t, self.cut, 0.25)
        for j, s in enumerate(["1 BLOCK", "0 WORLD", "100% VOID"] if t < L(3, 3) else []):
            stamp(img, t, L(3, 2, 0.05 + 0.3 * j), s, 430 + j * 530, 300 + (j % 2) * 520, RED if j < 2 else PURP, 72, rot=-8 + j * 6)
        if t >= L(3, 3):
            pop(img, "10/10 CUBE", t, L(3, 3, 0.05), W / 2, 230, 110, GOLD)
            pop(img, "...BUT WE NEED MORE.", t, L(3, 3, 0.6), W / 2, 820, 72, WHITE)
        pop(img, "STEP 1", t, self.cut + 0.2, 170, 150, 64, GOLD)
        return img


# ---- P4: the world
MOUNT_PATH = [(56.5, 72.5), (57.5, 60.5), (59.5, 48.5), (60.5, 36.5), (60.5, 24.5), (61.5, 14.5)]


class P4(Scene):
    ver = "v0.2"

    def setup(self):
        self.r0, self.r1 = 0.5, L(4, 1, 0.1)
        self.at(self.r0, "rumble"); self.at(self.r1 - 0.2, "boom")
        self.walk0 = L(4, 2)
        ks = [(self.walk0, 56.5, 72.5), (self.walk0 + 2.0, 56.5, 66.5), (L(4, 3), 57.5, 60.5)]
        T = L(4, 4) - L(4, 3)
        dl = [math.dist(a, b) for a, b in zip(MOUNT_PATH[1:], MOUNT_PATH[2:])]
        acc = L(4, 3)
        for (x, z), dd in zip(MOUNT_PATH[2:], dl):
            acc += T * dd / sum(dl)
            ks.append((acc, x, z))
        ks.append((acc + 3, 61.5, 13.5))
        self.b = Actor(W_MAIN, [(0, 56.5, 72.5)] + ks, face=math.pi)
        self.jumps = [self.walk0 + 2.3, L(4, 2, 0.85)]
        for j in self.jumps:
            self.at(j, "jump")
        self.at(L(4, 3, 0.05), "M:L2")

    def hud(self, img, t):
        if t >= self.walk0:
            hearts(img, 10); hotbar(img, -1, ["grass", "dirt", "stone", "log", "sand", None, None, None, None])

    def draw(self, t, frame):
        b = self.b
        if t < self.walk0:
            a = 0.3 + t * 0.06
            rise = min(1.0, max(0.0, (t - self.r0) / (self.r1 - self.r0))) * 1.25
            img = self.game("flat", orbit(56, 12, 56, 78, 40, a, 46), key="rise", rise=round(rise, 3), rc=[56, 56, 80])
            toast(img, t, 0.2, "make a real world: hills, trees and water", 3.4, sfx_once)
            if t >= L(4, 1):
                seed = 4821 + int((t - L(4, 1)) * 9) * 137 % 9000
                tag(img, t, L(4, 1, 0.1), f"WORLD #{seed}", W / 2, 230, WHITE, 56)
                pop(img, "NEW WORLD EVERY TIME!", t, L(4, 1, 0.45), W / 2, 830, 80, LIME)
            return img
        x, z = b.xz(t)
        dy = sum(hop_arc(t, j, 0.55, 1.4) for j in self.jumps)
        st = b.state(t, dy=dy)
        if t < L(4, 3):
            c = follow(x, st[1] - dy * 0.5, z, b.yaw(t) + 0.5, 6.0, 2.4, 1.3, 50)
        else:
            c = follow(x, st[1] - dy * 0.5, z, b.yaw(t) - 0.35, 7.5, 3.4, 1.0, 52)
        img = self.game("flat", c, key="walk", p=st)
        pop(img, "WALK. JUMP. EXPLORE.", t, L(4, 2, 0.1), W / 2, 230, 80, WHITE, dur=L(4, 3) - L(4, 2, 0.1))
        pop(img, "ME, FOR 2 HOURS:", t, L(4, 3, 0.05), W / 2, 230, 80, GOLD, dur=L(4, 4) - L(4, 3, 0.05))
        pop(img, "NOT BAD AT ALL!", t, L(4, 4, 0.3), W / 2, 230, 86, LIME)
        return img


# ---- P5: mining and building
class P5(Scene):
    ver = "v0.3"

    def setup(self):
        w = self.w = copy.deepcopy(W_MAIN)
        px, pz = HX - 2.5, HZ + 7.5
        self.b = Actor(w, [(0, px, pz)], face=-math.pi / 2)
        g = w.ground(px, pz)
        self.swings = []
        for k, (x, z) in enumerate([(HX - 4, HZ + 7), (HX - 4, HZ + 8), (HX - 5, HZ + 7)]):
            tt = 0.9 + k * 0.85
            yy = w.ground(x + 0.5, z + 0.5) - 1
            self.mine(w, tt, x, yy, z)
            self.swings += [tt - 0.42, tt]
        self.places = []
        for k, (x, y, z) in enumerate([(HX - 4, g, HZ + 6), (HX - 4, g + 1, HZ + 6), (HX - 4, g, HZ + 9)]):
            tt = L(5, 1, 0.3 + 0.22 * k)
            self.place(w, tt, x, y, z, PLANKS)
            self.places.append(tt)
        hb = house_blocks()
        t0, t1 = L(5, 2, 0.02), L(5, 2, 0.7)
        for k, (x, y, z, bt) in enumerate(hb):
            self.place(w, t0 + (t1 - t0) * k / len(hb), x, y, z, bt, sound=k % 4 == 0)
        self.at(L(5, 2, 0.75), "stamp"); self.at(L(5, 3), "level_up")

    def hud(self, img, t):
        hearts(img, 10)
        sel = 5 if t < L(5, 1, 0.25) else 3
        hotbar(img, sel)

    def draw(self, t, frame):
        b = self.b
        if t < L(5, 2):
            sw = swing_at(t, self.swings + self.places, 0.42)
            tool = TOOLS["pick"] if t < L(5, 1, 0.25) else TOOLS["block"]
            st = b.state(t, swing=sw, tool=tool)
            img = self.game("flat", follow(st[0], st[1], st[2], -math.pi / 2 - 0.55, 5.2, 2.2, 1.0, 52), key="mine", p=st, ed=self.ed(t), fx=self.fx(t))
            if t >= L(5, 1):
                k = int((t - L(5, 1)) * 2) % 2
                paste_c(img, mouse_icon(k == 0, k == 1, 120), 200, 560, ease_back((t - L(5, 1)) / 0.3))
                tag(img, t, L(5, 1, 0.05), "LEFT CLICK = MINE", 560, 220, GOLD, 50)
                tag(img, t, L(5, 1, 0.45), "RIGHT CLICK = BUILD", 1360, 220, LIME, 50)
            else:
                toast(img, t, 0.15, "let me break and place blocks", 2.6, sfx_once)
            return img
        if t < L(5, 3):
            a = 0.4 + (t - L(5, 2)) * 0.25
            img = self.game("flat", orbit(HX + 2.5, HG, HZ + 2.5, 13, 7, a, 50, 2), key="house", ed=self.ed(t), fx=self.fx(t))
            pop(img, "MY FIRST HOUSE", t, L(5, 2, 0.05), W / 2, 200, 96, WHITE)
            stamp(img, t, L(5, 2, 0.75), "IT'S A BOX", W / 2 + 320, 760, RED, 80, -8)
            return img
        st = b.state(t, anim=1)
        st[0], st[1], st[2], st[3] = HX + 2.5, HG, HZ + 6.2, 0.0
        img = self.game("flat", cam((HX + 2.5 + 2.5, HG + 2.2, HZ + 12.5), (HX + 2.5, HG + 2.0, HZ + 4), 50), key="proud", p=st, ed=self.ed(t))
        pop(img, "BUT IT'S MY BOX!", t, L(5, 3, 0.1), W / 2, 200, 100, LIME)
        return img


class TH(Scene):
    """One still per build step, reused by the progress grids."""
    caps = False

    def draw(self, t, frame):
        ed = HOUSE_EDITS
        self.game("void", cam((2.2, 1.6, 2.8), (0, 0, 0), 40), key="cube", spin=0.6)
        self.game("flat", orbit(56, 12, 56, 70, 36, 0.5, 46), key="world")
        self.game("flat", orbit(HX + 2.5, HG, HZ + 2.5, 13, 7, 0.6, 50, 2), key="house", ed=ed)
        self.game("flat", cam((60, HG + 3.2, 72), (57, HG + 0.6, 64), 52), key="night", ed=ed + TORCHES, day=0.1,
                  m=[[1, 56.5, HG, 68.0, 3.1, 0.4, 0, 1], [1, 59.5, HG, 67.0, 3.5, 0.1, 0, 1]], p=[HX + 2.5, HG, HZ + 5.6, 0, 0, 0, 2, 0, 0])
        self.game("gray", orbit(56, 14, 56, 40, 20, 0.9, 46), key="gray", ed=ed)
        self.game("pro", orbit(56, 14, 56, 40, 20, 0.9, 46), key="pro", ed=ed)
        self.game("cave", cam((26, 13.5, 31), (40, 9, 34), 60), world="cave", key="cave")
        self.game("pro", cam((60, HG + 3.2, 72), (57, HG + 0.6, 64), 52), key="pronight", ed=ed + TORCHES, day=0.1, bloom=True,
                  m=[[1, 56.5, HG, 68.0, 3.1, 0.4, 0, 1]], p=[HX + 2.5, HG, HZ + 5.6, 0, 0, 0, 2, 0, 0])
        return BLANK


STEPS = [("ONE CUBE", "cube"), ("THE WORLD", "world"), ("MINE + BUILD", "house"), ("NIGHT + MONSTERS", "night"), ("GRAYBOX", "gray"),
         ("NEW GRAPHICS", "pro"), ("CAVES", "cave"), ("CRAFTING", "CRAFT"), ("SOUND", "pronight"), ("BOSS FIGHT", None)]


def step_img(j):
    lab, src = STEPS[j]
    if src is None:
        im = Image.new("RGB", (W, H), (40, 30, 60))
        ImageDraw.Draw(im).text((W / 2, H / 2), "?", font=font(560, "t"), fill=GOLD, anchor="mm")
    elif src == "CRAFT":
        im = Image.new("RGB", (W, H), (70, 46, 30))
        paste_c(im, item_icon("cpick", 800), W / 2, H / 2)
    else:
        im = thumb(src)
    return im.resize((330, 186), Image.BILINEAR).convert("RGBA")


class G(Scene):
    """Build progress board between chapters."""
    caps = False

    def __init__(self, n, mode):
        self.upto = {"G1": (0, 3), "G2": (3, 7), "G3": (7, 9)}[n]
        super().__init__(n, mode)

    def setup(self):
        a, b = self.upto
        for j in range(a, b):
            self.at(0.5 + (j - a) * 0.42, "place")
        self.at(0.15, "whoosh")

    _cache = {}

    def thumbs(self, j):
        if j not in G._cache:
            G._cache[j] = step_img(j)
        return G._cache[j]

    def draw(self, t, frame):
        img = Image.new("RGB", (W, H), (34, 28, 58))
        if self.mode != "comp":
            return img
        d = ImageDraw.Draw(img)
        for k in range(0, W, 120):              # soft checker of blocks in the background
            for y in range(0, H, 120):
                if (k // 120 + y // 120) % 2 == 0:
                    d.rectangle([k, y, k + 120, y + 120], fill=(38, 32, 64))
        a, b = self.upto
        paste_c(img, text_img("BUILD PROGRESS", 92, WHITE), W / 2, 120)
        prog = (a + min(b - a, max(0, (t - 0.5) / 0.42 + 1))) / 10
        overlay(img, lambda d: (d.rounded_rectangle([360, 205, 1560, 245], 16, fill=INK + (255,)),
                                d.rounded_rectangle([366, 211, 366 + 1188 * prog, 239], 12, fill=LIME + (255,))))
        d.text((1600, 225), f"{int(prog * 100)}%", font=font(40, "c"), fill=LIME, anchor="lm")
        for j in range(10):
            col, row = j % 5, j // 5
            x, y = 85 + col * 360, 330 + row * 340
            done = j < b
            if done:
                t0 = 0.5 + (j - a) * 0.42 if j >= a else -1
                if t >= t0:
                    sc = ease_back((t - t0) / 0.3) if t0 >= 0 else 1
                    paste_c(img, self.thumbs(j), x + 165, y + 93, sc)
                    if 0 <= t - t0 < 0.6:
                        ov = Image.new("RGBA", (350, 206), (0, 0, 0, 0))
                        ImageDraw.Draw(ov).rounded_rectangle([0, 0, 349, 205], 12, outline=GOLD + (255,), width=7)
                        img.paste(ov, (x - 10, y - 10), ov)
                    if t >= t0 + 0.2 or t0 < 0:
                        ImageDraw.Draw(img).ellipse([x + 290, y - 18, x + 344, y + 36], fill=LIME, outline=INK, width=4)
                        ImageDraw.Draw(img).text((x + 317, y + 9), "\u2713", font=font(36, "b"), fill=INK, anchor="mm")
            else:
                d.rounded_rectangle([x, y, x + 330, y + 186], 14, fill=(46, 40, 76), outline=(80, 72, 120), width=4)
                d.text((x + 165, y + 93), "?", font=font(90, "t"), fill=(90, 82, 130), anchor="mm")
            d.text((x + 165, y + 228), f"STEP {j + 1}", font=font(34, "c"), fill=GOLD if a <= j < b else (200, 196, 220), anchor="mm")
            d.text((x + 165, y + 266), STEPS[j][0] if done else "???", font=font(28, "c"), fill=(180, 176, 210), anchor="mm")
        if t > self.D - 0.7:
            j = b - 1
            col, row = j % 5, j // 5
            img = zoom(img, 1 + 3.5 * ease((t - self.D + 0.7) / 0.7) ** 2, 85 + col * 360 + 165, 330 + row * 340 + 93)
        return img


# ---- P6: night + Gloops
class Gloop:
    def __init__(self, keys, off, die=None, w=W_MAIN):
        self.a = Actor(w, keys)
        self.off, self.die = off, die

    def state(self, t, target=None, hurt=0.0):
        if self.die is not None and t >= self.die:
            return None
        x, z = self.a.xz(t)
        y = self.a.floor(x, z)
        yaw = self.a.yaw(t) if target is None else math.atan2(target[0] - x, target[1] - z)
        hop = (t * 1.9 + self.off) % 1
        hurt = 1.0 if self.die is not None and self.die - 0.25 <= t < self.die else hurt
        return [1, round(x, 3), y, round(z, 3), round(yaw, 3), round(hop, 3), hurt, 1]


class P6(Scene):
    ver = "v0.4"

    def setup(self):
        self.ed0 = HOUSE_EDITS + TORCHES
        self.night = L(6, 0, 0.95)
        self.meet = L(6, 1)
        px, pz = HX + 2.5, HZ + 6.5
        self.px, self.pz = px, pz
        self.att = L(6, 2)
        self.dead = L(6, 2, 0.8)
        self.sword = L(6, 3)
        starts = [(px - 7, pz + 6), (px + 8, pz + 5), (px - 9, pz - 1), (px + 9, pz - 2), (px + 1, pz + 10)]
        stops = [(px - 1.2, pz + 0.9), (px + 1.3, pz + 0.8), (px - 1.4, pz - 0.6), (px + 1.4, pz - 0.5), (px + 0.1, pz + 1.4)]
        self.g_att = [Gloop([(self.att - 1.2 + k * 0.25, *s), (self.att + 0.8 + k * 0.25, *e)], k * 0.21) for k, (s, e) in enumerate(zip(starts, stops))]
        self.hits = [self.att + 1.0 + k * 0.42 for k in range(9)]
        for h in self.hits:
            self.at(h, "hurt")
        self.at(self.dead, "death"); self.at(self.dead, "M:CUT")
        # sword fight: four gloops, one swing each
        sw0 = L(6, 3, 0.35)
        self.swings = [sw0 + k * 0.62 for k in range(4)]
        self.g_sw = [Gloop([(self.sword, px + math.sin(a) * 4.0, pz + 1 + math.cos(a) * 4.0), (s - 0.25, px + math.sin(a) * 1.4, pz + math.cos(a) * 1.4)], k * 0.3, die=s + 0.05)
                     for k, (a, s) in enumerate(zip([-1.2, 1.1, -0.3, 0.5], self.swings))]
        for k, s in enumerate(self.swings):
            g = self.g_sw[k].a.xz(s)
            self.burst(s + 0.05, "p", g[0], HG + 0.6, g[1], k)
            self.at(s - 0.1, "sword"); self.at(s + 0.05, "poof")
        self.at(self.sword - 0.05, "M:L2"); self.at(self.meet, "gloop"); self.at(self.meet + 0.7, "gloop")
        for k in range(5):
            self.at(self.att - 0.8 + k * 0.4, "gloop")
        self.at(L(6, 0, 0.3), "night_fall")

    def hp(self, t):
        if t < self.att + 0.9:
            return 10
        if t < self.dead:
            return max(0, 10 - sum(1 for h in self.hits if t >= h) - (1 if t > self.hits[-1] else 0))
        return 10

    def hud(self, img, t):
        if self.dead <= t < self.sword:
            return
        hearts(img, self.hp(t), t=t, blink=self.hp(t) <= 2)
        hotbar(img, 6 if t >= self.sword else 3)

    def draw(self, t, frame):
        px, pz = self.px, self.pz
        if t < self.meet:
            day = 1.0 - 0.95 * ease((t - L(6, 0, 0.25)) / (self.night - L(6, 0, 0.25)))
            a = 0.2 + t * 0.12
            img = self.game("flat", orbit(HX + 2.5, HG, HZ + 2.5, 22, 10, a, 50, 3), key="sunset", day=day, ed=self.ed0,
                            p=[px, HG, pz, 0.3, 0, 0, 0, 0, 0])
            toast(img, t, 0.2, "add day and night, and monsters at night", 3.2, sfx_once)
            if t > L(6, 0, 0.6):
                pop(img, "NIGHT TIME...", t, L(6, 0, 0.6), W / 2, 760, 90, PURP)
            return img
        if t < self.att - 1.0:
            u = t - self.meet
            g = Gloop([(0, px + 3.5 - u * 0.4, pz + 4.0)], 0.0)
            gs = g.state(t)
            gs[4] = -0.6
            img = self.game("flat", cam((px + 1.0, HG + 1.3, pz + 7.0), (px + 3.0, HG + 0.7, pz + 4.0), 40), key="meet", day=0.05, ed=self.ed0, m=[gs])
            tag(img, t, self.meet + 0.2, "MEET THE GLOOPS", W / 2, 180, PURP, 60, tcol=WHITE)
            bubble(img, 1250, 420, "BLOOP!", WHITE, 46, t, self.meet + 0.8)
            return img
        if t < self.dead:
            m = [g.state(t, target=(px, pz)) for g in self.g_att]
            hurt = 1.0 if any(0 <= t - h < 0.15 for h in self.hits) else 0.0
            a = -0.55 + (t - self.att) * 0.16
            img = self.game("flat", orbit(px, HG, pz, 8.5, 4.5, a, 52, 1.0), key="attack", day=0.05, ed=self.ed0, m=[s for s in m if s],
                            p=[px, HG, pz, a + math.pi, 0, swing_at(t, [self.hits[1], self.hits[4]]), 0, hurt, 0])
            img = vignette_red(img, 0.55 * hurt + 0.25 * (1 - self.hp(t) / 10))
            stamp(img, t, L(6, 2, 0.45), "5 OF THEM", 1400, 260, PURP, 70, 6)
            return img
        if t < self.sword:
            img = self.game("flat", cam((px + 0.5, HG + 7, pz + 5), (px, HG, pz), 50), key="dead", day=0.05, ed=self.ed0,
                            m=[s for s in (g.state(t, target=(px, pz)) for g in self.g_att) if s],
                            p=[px, HG, pz, 0.4, 0, 0, 0, 1.0, 2])
            img = Image.blend(img, Image.new("RGB", (W, H), (150, 0, 0)), 0.55)
            pop(img, "YOU DIED", t, self.dead + 0.1, W / 2, 420, 170, WHITE)
            pop(img, "IN MY OWN HOUSE", t, self.dead + 0.6, W / 2, 600, 64, (255, 200, 200))
            if t > self.dead + 0.9:
                paste_c(img, button_img("RESPAWN", WHITE, 50), W / 2, 780, ease_back((t - self.dead - 0.9) / 0.3))
            return img
        m = [g.state(t, target=(px, pz)) for g in self.g_sw]
        live = [g for g in self.g_sw if g.die is None or t < g.die]
        yaw = math.atan2(live[0].a.xz(t)[0] - px, live[0].a.xz(t)[1] - pz) if live else 0.0
        img = self.game("flat", cam((px + 2.5, HG + 2.8, pz + 7.5), (px, HG + 0.8, pz + 0.5), 54), key="sword", day=0.05, ed=self.ed0, m=[s for s in m if s],
                        fx=self.fx(t), p=[px, HG, pz, yaw, 0, swing_at(t, self.swings, 0.4), 2, 0, 0])
        toast(img, t, self.sword + 0.05, "give me a sword", 1.9, sfx_once)
        for k, s in enumerate(self.swings):
            pop(img, "POOF!", t, s + 0.05, 600 + (k % 2) * 700, 380 + (k // 2) * 120, 74, PURP, dur=0.8, rot=(k % 2 * 2 - 1) * 8)
        pop(img, "NOW IT'S A FAIR FIGHT", t, self.swings[-1] + 0.4, W / 2, 230, 80, LIME)
        return img


# ---- P7: new graphics
class P7(Scene):
    ver = "v0.5"

    def setup(self):
        self.ed0 = HOUSE_EDITS + TORCHES
        self.cuts = [L(7, 1, f) for f in (0.12, 0.38, 0.6, 0.8)]
        self.paint = L(7, 2, 0.6)
        for c in self.cuts:
            self.at(c, "boom")
        self.at(self.cuts[0] - 0.05, "M:L2"); self.at(L(7, 2) - 0.05, "M:L0"); self.at(self.paint - 0.05, "M:L2")
        self.at(self.paint, "whoosh"); self.at(L(7, 3, 0.45), "whoosh")
        self.b = walker_main([(0, HX + 2.5, HZ + 12.5), (5, HX + 7.5, HZ + 7.5), (8, HX + 9.5, HZ + 1.5)])
        self.tb = Actor(W_MAIN, [(0, 50.5, 58.5), (6, 53.5, 55.5)])

    def draw(self, t, frame):
        b = self.b
        if t < self.cuts[0]:
            st = b.state(t, tool=1)
            img = self.game("flat", follow(st[0], st[1], st[2], b.yaw(t) + 0.6, 6.5, 2.6, 1.2, 50), key="old", p=st, ed=self.ed0)
            stamp(img, t, L(7, 0, 0.55), "2009 GRAPHICS", W / 2, 230, (130, 130, 140), 80)
            toast(img, t, L(7, 1) - 0.1, "make the graphics next-level", 1.9, sfx_once)
            return img
        if t < L(7, 2):
            j = sum(1 for c in self.cuts if t >= c) - 1
            if j == 0:
                st = self.tb.state(t, tool=1)
                img = self.game("pro", follow(st[0], st[1], st[2], self.tb.yaw(t) + 2.6, 4.2, 1.6, 1.2, 50), key="shadow", p=st, ed=self.ed0)
            elif j == 1:
                img = self.game("pro", cam((40, 17, 70), (70, 34, 30), 60), key="clouds", ed=self.ed0)
            elif j == 2:
                u = t - self.cuts[2]
                img = self.game("pro", cam((72 + u * 0.8, 12.2, 72), (86, 9.5, 86), 50), key="water", ed=self.ed0)
            else:
                u = t - self.cuts[3]
                img = self.game("pro", cam((56, 32 - u, 105), (56, 20, 20), 50), key="fog", ed=self.ed0, fog=[25, 110])
            img = flash(img, t, self.cuts[j], 0.18)
            for q, nm in enumerate(["+ SOFT SHADOWS", "+ CLOUDS", "+ SHINY WATER", "+ FOG"][:j + 1]):
                tag(img, t, self.cuts[q], nm, 300, 220 + q * 110, LIME, 46)
            return img
        oc = orbit(HX + 2.5, HG, HZ + 2.5, 26, 12, 0.5 + (t - L(7, 2)) * 0.06, 48, 2)
        if t < L(7, 3):
            g = self.game("gray", oc, key="gray", ed=self.ed0)
            if t < self.paint:
                img = g
                pop(img, "GRAYBOX MODEL", t, L(7, 2, 0.1), W / 2, 170, 96, WHITE)
            else:
                p = self.game("pro", oc, key="painted", ed=self.ed0)
                x = int(W * ease((t - self.paint) / 0.8))
                img = g.copy(); img.paste(p.crop((0, 0, x, H)), (0, 0))
                overlay(img, lambda d: d.rectangle([x - 5, 0, x + 5, H], fill=(255, 255, 255, 255)))
                pop(img, "PAINTED!", t, self.paint + 0.3, W / 2, 170, 110, GOLD)
            return img
        bc = orbit(56, 14, 60, 30, 13, 2.2 + (t - L(7, 3)) * 0.05, 48)
        old = self.game("flat", bc, key="before", ed=self.ed0)
        new = self.game("pro", bc, key="after", ed=self.ed0)
        if t >= L(7, 4):
            pop(new, "SAME GAME. A FEW MESSAGES LATER.", t, L(7, 4, 0.15), W / 2, 180, 72, WHITE)
            return new
        sx = W if t < L(7, 3, 0.45) else W - W * ease((t - L(7, 3, 0.45)) / 0.8)
        img = old.copy()
        if sx < W:
            img.paste(new.crop((int(sx), 0, W, H)), (int(sx), 0))
            overlay(img, lambda d: d.rectangle([sx - 5, 0, sx + 5, H], fill=(255, 255, 255, 255)))
        tag(img, t, L(7, 3, 0.1), "BEFORE", 260, 170, WHITE, 60)
        if sx < W - 300:
            tag(img, t, L(7, 3, 0.6), "AFTER", W - 260, 170, GOLD, 60)
        return img


# ---- P8: caves
def cave_z(x):
    return 32 + 6 * math.sin(x / 9.0)


def cave_y(x):
    return 12 + 2 * math.sin(x / 7.0 + 1)


CF = lambda x, z: W_CAVE.floor(x, z, cave_y(x))


class P8(Scene):
    ver = "v0.7"

    def setup(self):
        w = self.w = copy.deepcopy(W_CAVE)
        keys = [(0.2 + k * 0.5, 6 + k * 1.2, cave_z(6 + k * 1.2)) for k in range(18)]
        self.b = Actor(w, keys, face=math.pi / 2, floor=lambda x, z: w.floor(x, z, cave_y(x)))
        self.shots = [L(8, 1, f) for f in (0.0, 0.3, 0.62)]
        for s in self.shots:
            self.at(s, "boom")
        # a crystal near the walking line to mine in the crystal shot
        best = None
        for x in range(17, 24):
            for z in range(20, 48):
                for y in range(7, 20):
                    fl = w.floor(x + 0.5, cave_z(x), cave_y(x))
                    if not (fl - 1 <= y <= fl + 1 and abs(z - cave_z(x)) <= 10):
                        continue
                    if w.v[x, y, z] == CRYSTAL and any(w.v[x + dx, y, z + dz] == AIR for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                        dd = abs(z - cave_z(x)) + abs(y - cave_y(x))
                        if best is None or dd < best[0]:
                            best = (dd, x, y, z)
        _, cx, cy, cz = best
        self.cr = (cx, cy, cz)
        # stand on the closest air cell next to the crystal
        self.stand = min(((cx + dx + 0.5, cz + dz + 0.5) for dx in (-2, -1, 1, 2) for dz in (-2, -1, 1, 2) if w.v[cx + dx, w.floor(cx + dx + 0.5, cz + dz + 0.5, cy), cz + dz] == AIR),
                         key=lambda p: abs(w.floor(p[0], p[1], cy) - cy) + 0.3 * math.dist(p, (cx, cz)))
        self.mt = self.shots[1] + 1.0
        self.mine(w, self.mt, cx, cy, cz)
        self.at(self.mt + 0.05, "sparkle")
        self.at(0.1, "M:L0"); self.at(self.shots[0] - 0.05, "M:L2")

    def draw(self, t, frame):
        b = self.b
        if t < self.shots[1]:
            st = b.state(t, tool=1)
            ccx = st[0] - 4.5
            img = self.game("cave", cam((ccx, CF(ccx, cave_z(ccx)) + 2.2, cave_z(ccx)), (st[0], st[1] + 1.2, st[2]), 58), world="cave", key="tunnel", p=st, bloom=True)
            toast(img, t, 0.2, "add caves with glowing crystals and lava", 2.7, sfx_once)
            if t >= self.shots[0]:
                tag(img, t, self.shots[0], "+ DARK TUNNELS", 330, 260, (120, 110, 170), 48, tcol=WHITE)
            return img
        if t < self.shots[2]:
            sx, sz = self.stand
            cx, cy, cz = self.cr
            yy = self.w.floor(sx, sz, cy)
            yaw = math.atan2(cx + 0.5 - sx, cz + 0.5 - sz)
            st = [sx, yy, sz, yaw, 0, swing_at(t, [self.mt - 0.42, self.mt]), 1, 0, 0]
            ccx = cx - 4.0
            c = cam((ccx, self.w.floor(ccx, cave_z(ccx), cave_y(ccx)) + 2.0, cave_z(ccx)), (cx + 0.5, cy + 0.3, cz + 0.5), 58)
            img = self.game("cave", c, world="cave", key="crystal", p=st, ed=self.ed(t), fx=self.fx(t), bloom=True)
            tag(img, t, self.shots[1], "+ GLOWING CRYSTALS", 360, 260, SKY, 48)
            pop(img, "+1 CRYSTAL", t, self.mt + 0.1, W / 2 + 300, 420, 70, SKY, dur=1.2)
            return img
        u = t - self.shots[2]
        img = self.game("cave", cam((32 + u * 0.4, 17.5, 28.5), (40, 9, 34), 60), world="cave", key="lava", bloom=True,
                        p=[33.5, W_CAVE.floor(33.5, 33.5, 12), 33.5, math.pi / 2, 0, 0, 1, 0, 0])
        tag(img, t, self.shots[2], "+ LAVA (DON'T TOUCH)", 400, 260, (255, 120, 40), 48, tcol=WHITE)
        pop(img, "IT FELT LIKE CHEATING", t, L(8, 2, 0.45), W / 2, 780, 86, WHITE)
        return img


# ---- P9: crafting
RECIPES = [(["log"], "planks", "x4"), (["planks", "planks", None, "planks", "planks"], "stick", ""), (["planks", "planks", "planks", None, "stick", None, None, "stick", None], "pick", "")]


def craft_panel(t, grid, out, glow=0.0, shake_=0.0, out_scale=1.0):
    S = 120
    w, h = 3 * S + 360, 3 * S + 140
    im = Image.new("RGBA", (w + 16, h + 16), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([8, 16, w + 8, h + 16], 30, fill=shade_col((120, 82, 52), 0.55))
    d.rounded_rectangle([0, 0, w, h], 30, fill=(200, 150, 100), outline=INK, width=6)
    d.text((40, 52), "CRAFTING", font=font(52, "t"), fill=WHITE, stroke_width=4, stroke_fill=INK, anchor="lm")
    for k in range(9):
        x, y = 40 + (k % 3) * S, 100 + (k // 3) * S
        d.rounded_rectangle([x, y, x + S - 12, y + S - 12], 14, fill=(120, 82, 52), outline=INK, width=4)
        if k < len(grid) and grid[k]:
            ic = item_icon(grid[k], 90)
            im.alpha_composite(ic, (x + 9, y + 9))
    ax = 40 + 3 * S + 20
    d.polygon([(ax, h / 2 + 20), (ax + 60, h / 2 + 20), (ax + 60, h / 2), (ax + 100, h / 2 + 40), (ax + 60, h / 2 + 80), (ax + 60, h / 2 + 60), (ax, h / 2 + 60)], fill=WHITE, outline=INK)
    ox, oy = ax + 130, h / 2 - 45
    col = (255, 230, 120) if glow > 0 else (120, 82, 52)
    d.rounded_rectangle([ox, oy, ox + 150, oy + 150], 18, fill=col, outline=INK, width=5)
    if out:
        ic = item_icon(out[0], int(120 * out_scale))
        r = random.Random(int(t * 60))
        im.alpha_composite(ic, (int(ox + 75 - ic.width / 2 + r.uniform(-shake_, shake_)), int(oy + 75 - ic.height / 2 + r.uniform(-shake_, shake_))))
        if out[1]:
            d.text((ox + 140, oy + 140), out[1], font=font(40, "t"), fill=WHITE, stroke_width=4, stroke_fill=INK, anchor="rb")
    return im


class P9(Scene):
    ver = "v0.8"

    def setup(self):
        self.r_t = [L(9, 1, 0.12), L(9, 1, 0.45), L(9, 1, 0.75)]
        for r in self.r_t:
            self.at(r, "place"); self.at(r + 0.6, "craft")
        self.leg = L(9, 2, 0.2)
        self.open = L(9, 4, 0.02)
        self.at(L(9, 3) - 0.05, "M:CUT"); self.at(L(9, 3), "drum_roll")
        self.at(self.open, "reveal"); self.at(self.open, "boom"); self.at(self.open - 0.05, "M:L2")
        for k in range(5):
            self.at(self.leg + k * 0.25, "place")
        self.show3d = L(9, 4, 0.75)
        self.b = walker_main([(0, HX + 2.5, HZ + 8.5)], face=0.3)

    def bg(self, t):
        g = self.game("pro", orbit(HX + 2.5, HG, HZ + 2.5, 24, 9, 0.9 + t * 0.03, 50, 2), key="bg", ed=HOUSE_EDITS + TORCHES)
        return blur(g, 8, 2, 0.4)

    def draw(self, t, frame):
        if t >= self.show3d:
            st = self.b.state(t, tool=3, anim=1)
            img = self.game("pro", cam((HX + 4.5, HG + 1.6, HZ + 12.5), (HX + 2.5, HG + 1.5, HZ + 8.5), 42), key="hold", p=st, ed=HOUSE_EDITS + TORCHES, bloom=True)
            pop(img, "MY NEW BEST FRIEND", t, self.show3d + 0.15, W / 2, 200, 90, SKY)
            return img
        img = self.bg(t)
        if t < self.open:
            if t < self.leg:
                j = sum(1 for r in self.r_t if t >= r) - 1
                if j < 0:
                    grid, out = [], None
                else:
                    grid, o, n = RECIPES[j]
                    out = (o, n) if t >= self.r_t[j] + 0.6 else None
                glow = 0
                sh = 0
            else:
                n = min(5, int((t - self.leg) / 0.25) + 1)
                pat = [None, "crystal", "crystal", None, "stick", "crystal", "stick", None, None]
                idx = [1, 2, 5, 4, 6][:n]
                grid = [pat[k] if k in idx else None for k in range(9)]
                out = ("cpick", "") if t >= L(9, 3) else None
                glow = 1 if t >= L(9, 3) else 0
                sh = 2 + 14 * min(1, (t - L(9, 3)) / 2.5) if t >= L(9, 3) else 0
                if t >= L(9, 3):
                    rays(img, W / 2 + 330, 560, t, (255, 220, 120), 30 + 40 * min(1, (t - L(9, 3)) / 2))
            pan = craft_panel(t, grid, out, glow, sh)
            paste_c(img, pan, W / 2, 560, ease_back(t / 0.35))
            pop(img, "MY OWN RECIPES", t, 0.3, W / 2, 140, 90, GOLD, dur=self.leg - 0.3)
            if self.leg <= t:
                tag(img, t, self.leg, "LEGENDARY RECIPE", W / 2, 150, PURP, 56, tcol=WHITE)
            pop(img, "COME ON...", t, L(9, 3, 0.4), W / 2, 960, 80, WHITE)
            return img
        img = flash(img, t, self.open, 0.5)
        rays(img, W / 2, 500, t, (120, 230, 255), 80, 16, 25)
        paste_c(img, item_icon("cpick", 420), W / 2, 500, ease_back((t - self.open) / 0.5), rot=math.sin(t * 2) * 6)
        pop(img, "CRYSTAL PICKAXE!", t, self.open + 0.3, W / 2, 130, 110, SKY)
        stamp(img, t, self.open + 0.7, "LEGENDARY", W / 2, 860, PURP, 70, -4)
        return img


# ---- P10: sound
class P10(Scene):
    ver = "v0.9"

    def setup(self):
        w = self.w = copy.deepcopy(W_MAIN)
        for e in HOUSE_EDITS + TORCHES:
            w.v[e[0], e[1], e[2]] = e[3]
        self.ed0 = HOUSE_EDITS + TORCHES
        px, pz = HX - 2.5, HZ + 5.5
        self.px, self.pz = px, pz
        self.b = Actor(w, [(0, px, pz)], face=-math.pi / 2)
        self.blocks = []
        g = w.ground(px, pz)
        for k, (x, z) in enumerate([(HX - 4, HZ + 5), (HX - 4, HZ + 6), (HX - 4, HZ + 4)]):
            tt = 0.9 + k * 0.85
            yy = w.ground(x + 0.5, z + 0.5) - 1
            bt = self.mine(w, tt, x, yy, z)
            self.blocks.append((tt, x + 0.5, yy + 0.5, z + 0.5, bt))
        self.night = L(10, 1, 0.45)
        self.grr = L(10, 1, 0.75)
        self.at(self.night, "night_fall"); self.at(self.grr, "gloop"); self.at(self.grr + 0.4, "gloop")
        self.at(L(10, 2), "M:L2")

    def draw(self, t, frame):
        if t < self.night:
            st = self.b.state(t, swing=swing_at(t, [b[0] - 0.42 for b in self.blocks] + [b[0] for b in self.blocks]), tool=1)
            img = self.game("pro", follow(st[0], st[1], st[2], -math.pi / 2 - 0.6, 4.6, 2.0, 1.0, 50), key="mine", p=st, ed=self.ed(t), fx=self.fx(t),
                            pts=[[b[1], b[2] + 0.5, b[3]] for b in self.blocks], day=1.0)
            if t < L(10, 1):
                pop(img, "*SILENCE*", t, 0.3, W / 2, 220, 80, (180, 180, 190))
            words = ["CRUNCH!", "CLACK!", "THUD!"]
            for k, (tt, x, y, z, bt) in enumerate(self.blocks):
                if self.scr and self.scr.get("q") and tt <= t < tt + 1.0:
                    qx, qy = self.scr["q"][k][:2]
                    u = (t - tt) / 1.0
                    overlay(img, lambda d, qx=qx, qy=qy, u=u: [d.ellipse([qx - r, qy - r * 0.6, qx + r, qy + r * 0.6], outline=(255, 255, 255, int(220 * (1 - u))), width=6)
                                                                 for r in (40 + 260 * u, 20 + 160 * u)])
                    pop(img, words[k], t, tt, qx + 40, qy - 120, 80, GOLD, dur=0.9, rot=(k - 1) * 8)
            tag(img, t, L(10, 1, 0.05), "EVERY BLOCK HAS ITS SOUND", W / 2, 200, LIME, 50)
            return img
        u = t - self.night
        day = max(0.06, 1 - u / 1.0)
        px, pz = self.px, self.pz
        gl = Gloop([(0, px + 4.5, pz + 3.5)], 0.0)
        gs = gl.state(t, target=(px, pz))
        img = self.game("pro", cam((px + 0.5, HG + 2.0, pz + 7.5), (px + 3.0, HG + 0.8, pz + 3.0), 48), key="night", day=day, ed=self.ed(t), m=[gs],
                        p=[px, HG, pz, 0.8, 0, 0, 2, 0, 0], bloom=True)
        for k in range(6):                         # floating music notes
            ph = (t * 0.4 + k / 6) % 1
            x = 300 + k * 260 + 40 * math.sin(t * 2 + k)
            y = 760 - ph * 500
            a = math.sin(math.pi * ph)
            paste_c(img, text_img("\u266a" if k % 2 else "\u266b", 90, SKY, kind="b"), x, y, 1, a)
        tag(img, t, self.night + 0.1, "NIGHT MUSIC", 380, 220, PURP, 50, tcol=WHITE)
        if self.scr and self.scr.get("m"):
            mx, my = self.scr["m"][0][:2]
            bubble(img, mx, my - 20, "GRRR!", WHITE, 52, t, self.grr)
        pop(img, "IT'S ALIVE!", t, L(10, 2, 0.2), W / 2, 820, 110, LIME)
        return img


# ---- P11: the boss
AC = 36.0          # arena centre
AY = 12


def titan_state(x, z, yaw=0.0, walk=0.0, smash=0.0, thr=0.0, hurt=0.0, dead=0.0, rise=1.0):
    return [2, round(x, 3), AY, round(z, 3), round(yaw, 3), round(walk, 3), round(smash, 3), round(thr, 3), round(hurt, 3), round(dead, 3), round(rise, 3)]


class P11(Scene):
    ver = "v1.0"

    def setup(self):
        w = self.w = copy.deepcopy(W_ARENA)
        self.rise0, self.rise1 = 0.6, 3.2
        self.at(self.rise0, "rumble"); self.at(self.rise0 + 0.4, "roar"); self.at(self.rise1, "smash")
        self.at(0.2, "M:L1"); self.at(L(11, 1) - 0.05, "M:L2")
        # line 2: first try, one smash
        self.smash1 = L(11, 2, 0.45)
        self.at(self.smash1 - 0.9, "roar"); self.at(self.smash1, "smash"); self.at(self.smash1 + 0.05, "hurt"); self.at(self.smash1 + 0.3, "death")
        self.burst(self.smash1, "d", AC, AY, AC + 3.2)
        # line 3: tower + jump hit
        self.tx, self.tz = AC + 3.5, AC + 4.5
        self.tower = [L(11, 3, 0.1 + 0.08 * k) for k in range(5)]
        for k, tt in enumerate(self.tower):
            self.place(w, tt, int(self.tx), AY + k, int(self.tz), COBBLE)
            self.at(tt - 0.1, "jump")
        self.jump1 = L(11, 3, 0.58)
        self.hit1 = L(11, 3, 0.8)
        self.at(self.jump1, "jump"); self.at(self.hit1, "hit"); self.at(self.hit1 + 0.05, "roar")
        self.burst(self.hit1, "s", AC + 0.5, AY + 8.2, AC - 5.2)
        # line 4: phase two, rocks
        self.phase2 = L(11, 4)
        self.throws = [L(11, 4, 0.25), L(11, 4, 0.65)]
        for th in self.throws:
            self.at(th, "throw"); self.at(th + 0.9, "smash")
        self.rock_hit = self.throws[1] + 0.9
        self.at(self.rock_hit + 0.02, "hurt")
        self.hit2 = L(11, 4, 0.92)
        self.at(self.hit2, "hit")
        self.at(self.phase2 - 0.05, "M:L2"); self.at(self.phase2, "roar")
        # line 5: last heart
        self.at(L(11, 5) - 0.05, "M:CUT"); self.at(L(11, 5), "heartbeat"); self.at(L(11, 5, 0.5), "heartbeat")
        # line 6: final jump
        self.jump2 = L(11, 6, 0.05)
        self.hit3 = L(11, 6, 0.42)
        self.down = self.hit3 + 0.2
        self.at(self.jump2, "jump"); self.at(self.hit3, "hit"); self.at(self.hit3, "boom"); self.at(self.hit3 + 0.1, "roar")
        self.at(self.down + 1.0, "smash"); self.burst(self.down + 1.0, "d", AC, AY, AC - 1)
        self.at(self.hit3 - 0.05, "M:L2"); self.at(self.down + 1.3, "victory")
        for k in range(4):
            self.burst(self.down + 1.4 + k * 0.5, "c", AC - 6 + k * 4, AY + 3, AC + 6 - k * 2)
        self.burst(self.hit3, "s", AC, AY + 8.2, AC - 4.4)
        self.ed_all = None

    # boss health and player hearts over time
    def boss_hp(self, t):
        hp = 1.0
        if t >= self.hit1: hp = 0.62
        if t >= self.hit2: hp = 0.18
        if t >= self.hit3: hp = 0.0
        return hp

    def hp(self, t):
        if self.smash1 <= t < L(11, 3):
            return 0
        if t >= self.throws[0] + 0.9: h = 7
        else: h = 10
        if t >= self.rock_hit: h = 3
        if t >= L(11, 5): h = 1
        if t >= self.down + 1.3: h = 1
        return h

    def hud(self, img, t):
        if t >= self.rise1 and not (self.smash1 + 0.3 <= t < L(11, 3)):
            bossbar(img, self.boss_hp(t), "STONE TITAN", t, max([h for h in (self.hit1, self.hit2, self.hit3) if h <= t], default=-9))
            hearts(img, self.hp(t), t=t, x0=40, y0=150, blink=self.hp(t) <= 1)
        if t >= self.rise1 and t < self.down + 1.2:
            hotbar(img, 6)

    def titan(self, t):
        tz = AC - 4
        if t < self.rise1:
            return titan_state(AC, tz, 0, rise=ease((t - self.rise0) / (self.rise1 - self.rise0)))
        if t < L(11, 2):
            return titan_state(AC, tz, 0)
        if t < L(11, 3):
            s = (t - (self.smash1 - 0.85)) / 1.25 if self.smash1 - 0.85 <= t < self.smash1 + 0.4 else 0
            return titan_state(AC, tz, 0, walk=(t - L(11, 2)) * 0.8 if t < self.smash1 - 0.9 else 0, smash=s)
        if t < self.phase2:
            hurt = 1.0 if 0 <= t - self.hit1 < 0.3 else 0
            return titan_state(AC, tz, 0.25, hurt=hurt)
        if t < L(11, 5):
            thr = 0
            for th in self.throws:
                if th - 0.6 <= t < th + 0.35:
                    thr = (t - (th - 0.6)) / 0.95
            hurt = 1.0 if 0 <= t - self.hit2 < 0.3 else 0
            return titan_state(AC, tz, -0.1, thr=thr, hurt=hurt)
        if t < self.hit3:
            return titan_state(AC, tz + (t - L(11, 5)) * 0.4, 0, walk=(t - L(11, 5)) * 0.9)
        zz = tz + (self.hit3 - L(11, 5)) * 0.4
        return titan_state(AC, zz, 0, hurt=1.0 if t - self.hit3 < 0.3 else 0, dead=min(1, max(0, (t - self.down) / 1.0)))

    def rocks(self, t):
        out = []
        for th in self.throws:
            if th <= t < th + 0.9:
                u = (t - th) / 0.9
                x0, y0, z0 = AC + 2.2, AY + 7.5, AC - 3.5
                x1, y1, z1 = (AC + 1.5, AY + 0.6, AC + 7.5) if th == self.throws[0] else (AC - 2.0, AY + 0.6, AC + 7.5)
                out.append([3, lerp(x0, x1, u), lerp(y0, y1, u) + 5 * u * (1 - u), lerp(z0, z1, u)])
        return out

    def player(self, t):
        """Player position by beat; returns state list + camera."""
        tz = AC - 4
        if t < L(11, 1):
            x, z = AC + 1, AC + 11
            return [x, AY, z, math.pi, 0, 0, 2, 0, 0]
        if t < L(11, 2):
            u = (t - L(11, 1)) / (L(11, 2) - L(11, 1))
            z = AC + 11 - 4 * ease(u)
            return [AC + 1 - ease(u), AY, z, math.pi, (11 - (z - AC)) * 2.1 if u < 1 else 0, 0, 2, 0, 0]
        if t < L(11, 3):
            if t < self.smash1:
                u = min(1, (t - L(11, 2)) / (self.smash1 - 0.6 - L(11, 2)))
                z = AC + 7 - 4.0 * u
                return [AC, AY, z, math.pi, (4 * u) * 2.1 if u < 1 else 0, swing_at(t, [self.smash1 - 0.5]), 2, 0, 0]
            u = min(1, (t - self.smash1) / 0.5)
            return [AC, AY + 3 * u * (1 - u) * 2, AC + 3 + 5 * u, math.pi, 0, 0, 2, 1.0, 2 if u >= 1 else 3]
        if t < self.phase2:
            k = sum(1 for tt in self.tower if t >= tt)
            if t < self.jump1:
                hop = max([hop_arc(t, tt - 0.1, 0.3, 1.2) for tt in self.tower] + [0])
                return [self.tx + 0.5, AY + k + hop, self.tz + 0.5, math.pi + 0.5, 0, swing_at(t, self.tower, 0.35) * 0, 4 if k < 5 else 2, 0, 3 if hop > 0 else 0]
            u = min(1, (t - self.jump1) / (self.hit1 + 0.35 - self.jump1))
            x = lerp(self.tx + 0.5, AC + 0.8, u); z = lerp(self.tz + 0.5, AC - 1.5, u)
            y = lerp(AY + 5, AY + 0.0, u) + 7.0 * u * (1 - u)
            if t > self.hit1 + 0.35:
                x, y, z = AC + 0.8 + (t - self.hit1 - 0.35) * 2, AY, AC - 1.5 + (t - self.hit1 - 0.35) * 3
                x = min(x, AC + 3); z = min(z, AC + 3)
            return [x, y, z, math.pi + 0.3, 0, swing_at(t, [self.hit1]), 2, 0, 3 if t < self.hit1 + 0.35 else 0]
        if t < L(11, 5):
            # dodge left, then hit back
            ks = [(self.phase2, AC + 3, AC + 3), (self.throws[0] + 0.5, AC - 1, AC + 5), (self.throws[1] - 0.2, AC - 1.5, AC + 6), (self.hit2 - 0.5, AC - 0.5, AC + 0.5), (L(11, 5), AC - 0.5, AC + 0.5)]
            a = Actor(self.w, ks)
            x, z = a.xz(t)
            hurt = 1.0 if 0 <= t - self.rock_hit < 0.2 else 0
            return [x, AY + hop_arc(t, self.hit2 - 0.55, 0.6, 3.5), z, math.pi if t > self.throws[1] else a.yaw(t), a.walk(t), swing_at(t, [self.hit2]), 2, hurt, 0]
        tz = AC - 4 + (min(t, self.hit3) - L(11, 5)) * 0.4
        if t < self.jump2:
            return [AC, AY, AC + 6, math.pi, 0, 0, 2, 0, 0]
        if t < self.hit3 + 0.4:
            u = min(1, (t - self.jump2) / (self.hit3 + 0.4 - self.jump2))
            z = lerp(AC + 6, tz + 3.2, u)
            return [AC, AY + 9.0 * u * (1.15 - u), z, math.pi, 0, swing_at(t, [self.hit3]), 2, 0, 3]
        if t < self.down + 1.2:
            return [AC, AY, tz + 3.2 + min(1, t - self.hit3 - 0.4) * 1.5, math.pi, 0, 0, 2, 0, 0]
        return [AC, AY, tz + 4.7, math.pi, 0, 0, 3, 0, 1]

    def camera(self, t, p):
        if t < self.rise1 + 0.6:
            return orbit(AC, AY, AC - 4, 17, 6, 0.3 + t * 0.06, 52, 5)
        if t < L(11, 2):
            return follow(p[0], p[1], p[2], math.pi + 0.35, 5.2, 2.6, 3.2, 58)
        if t < L(11, 3):
            if t < self.smash1 + 0.1:
                return cam((AC + 7, AY + 3, AC + 9), (AC, AY + 4, AC - 1), 52)
            return cam((AC + 5, AY + 2, AC + 12), (AC, AY + 1, AC + 6), 48)
        if t < self.phase2:
            if t < self.jump1:
                return cam((self.tx + 6, AY + 4 + 0.6 * sum(1 for tt in self.tower if t >= tt), self.tz + 6), (self.tx, AY + 3, self.tz), 50)
            return cam((AC + 9, AY + 6, AC + 8), (AC + 0.5, AY + 6, AC - 2), 55)
        if t < L(11, 5):
            return cam((AC + 7, AY + 5, AC + 12), (AC - 0.5, AY + 3, AC), 55)
        if t < self.jump2:
            u = t - L(11, 5)
            return cam((AC + 1.5, AY + 0.8, AC + 10 - u * 0.4), (AC, AY + 5, AC - 4), 50)
        if t < self.down + 1.4:
            return cam((AC + 9, AY + 4, AC + 9), (AC, AY + 5, AC - 1), 56)
        u = t - self.down - 1.4
        return orbit(AC, AY, AC + 2, 10, 3.5, 0.6 + u * 0.25, 50, 1.5)

    def draw(self, t, frame):
        p = self.player(t)
        m = [self.titan(t)] + self.rocks(t)
        c = self.camera(t, p)
        img = self.game("dusk", c, world="arena", key="boss", p=p, m=m, ed=self.ed(t), fx=self.fx(t), titan=True, day=0.48)
        if t < self.rise1 + 0.3:
            img = shake(img, t, self.rise0, self.rise1 - self.rise0, 10)
        for s in (self.rise1, self.smash1, self.throws[0] + 0.9, self.rock_hit, self.down + 1.0):
            img = shake(img, t, s, 0.45, 16)
        toast(img, t, 0.2, "add a boss: the Stone Titan", 2.6, sfx_once)
        pop(img, "STONE TITAN", t, self.rise1, W / 2, 330, 140, (255, 140, 40), dur=max(1.2, L(11, 1) - self.rise1))
        if L(11, 1) <= t < L(11, 2):
            stamp(img, t, L(11, 1, 0.45), "LOSE = GAME DELETED", W / 2, 300, RED, 64, -4)
        if self.smash1 + 0.3 <= t < L(11, 3):
            img = Image.blend(img, Image.new("RGB", (W, H), (150, 0, 0)), 0.5)
            pop(img, "ONE HIT.", t, self.smash1 + 0.35, W / 2, 420, 150, WHITE)
            stamp(img, t, L(11, 2, 0.85), "TRY #2", W / 2, 640, GOLD, 70)
        if L(11, 3) <= t < self.phase2:
            pop(img, "NEW PLAN: TOWER", t, L(11, 3, 0.05), W / 2, 280, 90, LIME, dur=self.jump1 - L(11, 3, 0.05))
            if t >= self.hit1:
                img = flash(img, t, self.hit1, 0.2)
                pop(img, "BONK!", t, self.hit1, W / 2 + 200, 380, 150, GOLD, dur=1.2, rot=-8)
        if self.phase2 <= t < L(11, 5):
            img = vignette_red(img, 0.25 + 0.15 * math.sin(t * 6))
            stamp(img, t, self.phase2 + 0.05, "PHASE 2", W / 2, 330, RED, 90, -5)
            if t >= self.hit2:
                img = flash(img, t, self.hit2, 0.2)
        if L(11, 5) <= t < self.jump2:
            img = vignette_red(img, 0.45 + 0.25 * abs(math.sin(t * 4)))
            pop(img, "LAST HEART", t, L(11, 5, 0.1), W / 2, 330, 110, RED)
        if t >= self.hit3:
            img = flash(img, t, self.hit3, 0.4)
            pop(img, "HE'S DOWN!", t, self.hit3 + 0.05, W / 2, 340, 150, GOLD, dur=self.down + 1.3 - self.hit3 - 0.05)
        if t >= self.down + 1.3:
            pop(img, "BOSS DEFEATED", t, self.down + 1.3, W / 2, 330, 140, LIME)
            pop(img, "I BEAT MY OWN GAME", t, self.down + 1.8, W / 2, 500, 70, WHITE)
        return img


# ---- P12: verdict
class P12(Scene):
    def setup(self):
        self.at(L(12, 0, 0.45), "stamp"); self.at(L(12, 2), "whoosh"); self.at(L(12, 2) - 0.05, "M:L1"); self.at(L(12, 4) - 0.05, "M:L2"); self.at(L(12, 4), "boom")

    def draw(self, t, frame):
        oc = orbit(56, 14, 56, 58, 26, 2.0 + t * 0.04, 46)
        if t < L(12, 2):
            img = blur(self.game("pro", oc, key="bg", ed=HOUSE_EDITS), 8, 2, 0.55)
            pop(img, "BETTER THAN MINECRAFT?", t, 0.2, W / 2, 140, 96, WHITE)
            stamp(img, t, L(12, 0, 0.45), "NO", W / 2, 310, RED, 130, rot=-6)
            for j, (a, b_, col) in enumerate([("THEM", "A HUGE TEAM + MANY YEARS", GOLD), ("ME", "0 CODING SKILLS + 1 AI", LIME)]):
                t0 = L(12, 0, 0.75) if j == 0 else L(12, 1, 0.1)
                if t >= t0:
                    u = ease_back((t - t0) / 0.35)
                    x = 480 + j * 960
                    panel(img, [x - 420, 450, x + 420, 770], 30, (24, 20, 44, 235), col + (255,), 5)
                    paste_c(img, text_img(a, 100, col), x, 545, u)
                    paste_c(img, text_img(b_, 44, WHITE, kind="c", depth=3), x, 680, u)
            return img
        if t < L(12, 3):
            left = self.game("void", cam((2.6, 1.4, 3.2), (0, 0, 0), 40), key="cube", spin=t * 0.5)
            right = self.game("pro", oc, key="final", ed=HOUSE_EDITS)
            img = Image.new("RGB", (W, H), (34, 28, 58))
            for x0, im_, lab, col, t0 in ((40, left, "DAY 1", WHITE, L(12, 2)), (980, right, "FINAL", GOLD, L(12, 2, 0.45))):
                ImageDraw.Draw(img).rounded_rectangle([x0 - 10, 290, x0 + 910, 816], 20, fill=INK)
                img.paste(im_.resize((900, 506), Image.BILINEAR), (x0, 300))
                pop(img, lab, t, t0, x0 + 450, 210, 90, col)
            return img
        img = self.game("pro", orbit(56, 14, 56, 46, 22, 2.6 + t * 0.06, 46), key="end", ed=HOUSE_EDITS + TORCHES)
        pop(img, "VERSION 1.0", t, L(12, 4), W / 2, 200, 130, GOLD)
        return img


class P13(Scene):
    def setup(self):
        self.click = L(13, 2, 0.35)
        self.at(self.click, "click"); self.at(self.click + 0.02, "pop")

    def draw(self, t, frame):
        img = blur(self.game("pro", orbit(56, 14, 56, 50, 24, 3.0 + t * 0.05, 46), key="bg", ed=HOUSE_EDITS), 8, 2, 0.55)
        pop(img, "PART 2?", t, 0.2, W / 2, 180, 180, GOLD)
        for j, s in enumerate(["MULTIPLAYER", "NEW WORLDS", "PETS"]):
            tag(img, t, L(13, 0, 0.45 + 0.17 * j), s, W / 2 + (j - 1) * 520, 430, [SKY, LIME, PURP][j], 56, tcol=INK if j < 2 else WHITE)
        pop(img, "COMMENT WHAT I SHOULD ADD", t, L(13, 1, 0.2), W / 2, 620, 70, WHITE)
        if t >= L(13, 2):
            done = t >= self.click
            b_ = button_img("SUBSCRIBED" if done else "SUBSCRIBE", (120, 120, 130) if done else RED, 66, None, WHITE)
            paste_c(img, b_, W / 2, 830, ease_back((t - L(13, 2)) / 0.4) * (0.9 if self.click <= t < self.click + 0.12 else 1))
            k = ease((t - L(13, 2)) / (self.click - L(13, 2)))
            cursor(img, W / 2 + 120 + 300 * (1 - k), 850 + 200 * (1 - k), self.click <= t < self.click + 0.12)
        if t > self.D - 1.0:
            img = Image.blend(img, Image.new("RGB", (W, H), (0, 0, 0)), min(1, (t - self.D + 1.0)))
        return img


SCENES = {1: P1, 2: P2, 3: P3, 4: P4, 5: P5, 6: P6, 7: P7, 8: P8, 9: P9, 10: P10, 11: P11, 12: P12, 13: P13, "G1": G, "G2": G, "G3": G, "TH": TH}


# ======================================================================== passes
def run_scene(args):
    n, mode, preview = args
    sc = SCENES[n](n, mode)
    nf = max(1, int(round(sc.D * FPS)))
    tag_ = n if isinstance(n, str) else f"{n:02d}"
    ff = None
    pv = set(int(nf * f) for f in (0.1, 0.3, 0.5, 0.7, 0.9)) if preview else set()
    if mode == "comp" and not preview:
        os.makedirs(os.path.join(BUILD, "parts"), exist_ok=True)
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                               "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", os.path.join(BUILD, "parts", f"{tag_}.mp4")], stdin=subprocess.PIPE)
    for f in range(nf):
        t = f / FPS
        img = sc.tick(t, 1 / FPS if f else 0, f)
        if mode == "comp":
            if f < 9 and n not in (1, "TH"):
                k = 1 - f / 9
                img = zoom(img, 1 + 0.12 * k * k)
            if ff:
                ff.stdin.write(img.convert("RGB").tobytes())
            if f in pv:
                img.resize((960, 540)).save(os.path.join(BUILD, f"prev_{tag_}_{f:04d}.jpg"), quality=85)
    if ff:
        ff.stdin.close(); ff.wait()
    if mode == "export":
        os.makedirs(B3D, exist_ok=True)
        for key, layer in sc.layers.items():
            s = json.dumps(layer, separators=(",", ":"))
            p = os.path.join(B3D, key + ".json")
            if not os.path.exists(p) or open(p).read() != s:
                open(p, "w").write(s)
        return n, list(sc.layers)
    return n, sc.D, sc.sfx


def render_layer(key):
    j = os.path.join(B3D, key + ".json")
    raw = open(j, "rb").read()
    layer = json.loads(raw)
    h = hashlib.md5(raw + open(os.path.join(HERE, "web", "scene.js"), "rb").read() +
                    (open(os.path.join(HERE, "web", layer["style"]["world"]), "rb").read() if "world" in layer["style"] else b"")).hexdigest()
    hp = os.path.join(B3D, key + ".hash")
    if os.path.exists(hp) and open(hp).read() == h and os.path.exists(os.path.join(B3D, key + ".mp4")):
        return key, "cached"
    r = subprocess.run(["node", os.path.join(HERE, "web", "render.js"), j, os.path.join(B3D, key + ".mp4"), os.path.join(B3D, key + ".scr.json")],
                       capture_output=True, text=True)
    if r.returncode or "PAGE" in r.stderr:
        raise RuntimeError(key + r.stderr[-2000:])
    open(hp, "w").write(h)
    return key, r.stdout.strip()


# ======================================================================== audio
from audio import mix_audio  # noqa: E402


def main():
    only = None
    preview = "--preview" in sys.argv
    for a in sys.argv[1:]:
        if a.startswith("--only="):
            only = [int(x) if x.isdigit() else x for x in a.split("=")[1].split(",")]
    seq = only or SEQ
    if "--mix" in sys.argv:
        res = json.load(open(os.path.join(BUILD, "res.json")))
        res = [(int(n) if str(n).isdigit() else n, d, s) for n, d, s in res]
        return finish(res)
    todo = ["TH"] + [n for n in seq if n not in ("TH",)]
    with Pool(4) as pool:
        exp = pool.map(run_scene, [(n, "export", False) for n in todo], chunksize=1)
    keys = [k for _, ks in exp for k in ks]
    if "--export" in sys.argv:
        print("exported", len(keys)); return
    print("3D layers:", len(keys), flush=True)
    keys.sort(key=lambda k: -os.path.getsize(os.path.join(B3D, k + ".json")))
    with ThreadPoolExecutor(3) as ex:
        for k, msg in ex.map(render_layer, keys):
            print(" ", msg, flush=True)
    with Pool(4) as pool:
        res = pool.map(run_scene, [(n, "comp", preview) for n in seq], chunksize=1)
    if preview or only:
        print("done (partial)"); return
    json.dump(res, open(os.path.join(BUILD, "res.json"), "w"))
    finish(res)


def finish(res):
    durs = {n: d for n, d, _ in res}
    sfx = {n: s for n, _, s in res}
    clipd = {n: int(round(durs[n] * FPS)) / FPS for n in SEQ}
    starts, acc = {}, 0.0
    for n in SEQ:
        starts[n] = acc
        acc += clipd[n] - XF
    wav = os.path.join(BUILD, "mix.wav")
    mix_audio(SEQ, starts, clipd, sfx, wav, LEAD, TRANS, TRANS_SFX)
    out = os.path.join(HERE, "..", "..", "videos", "my-block-game.mp4")
    assemble(clipd, wav, out)
    print("done", out, f"{(acc + XF) / 60:.2f} min")


def trans_frame(A, B, u, kind):
    if kind.startswith("whip"):
        ax = {"whip_l": (-1, 0), "whip_r": (1, 0), "whip_u": (0, -1)}[kind]
        axis = 0 if ax[0] else 1
        span = W if axis == 0 else H
        if u < 0.5:
            v = (u * 2) ** 2; img = mblur(A, 70 * v, axis); off = v * span * 0.45
        else:
            v = (1 - (u - 0.5) * 2) ** 2; img = mblur(B, 70 * v, axis); off = -v * span * 0.45
        return roll(img, ax[0] * off, ax[1] * off)
    if kind == "zoom":
        img, v = (A, (u * 2) ** 2) if u < 0.5 else (B, (1 - (u - 0.5) * 2) ** 2)
        z = 1 + 1.6 * v
        frames = [zoom(img, z * (1 + 0.06 * j * v)) for j in range(3)]
        return Image.blend(Image.blend(frames[0], frames[1], 0.5), frames[2], 0.33)
    if kind == "spin":
        if u < 0.5:
            v = (u * 2) ** 2; img, ang = A, 45 * v
        else:
            v = (1 - (u - 0.5) * 2) ** 2; img, ang = B, -45 * v
        sm = img.resize((W // 4, H // 4), Image.BILINEAR)
        bg = sm.filter(ImageFilter.GaussianBlur(8))
        rot = sm.rotate(ang, Image.BILINEAR, expand=False).filter(ImageFilter.GaussianBlur(5 * v))
        mask = Image.new("L", sm.size, 255).rotate(ang, Image.BILINEAR, expand=False)
        bg.paste(rot, (0, 0), mask)
        return zoom(bg.resize((W, H), Image.BILINEAR), 1 + 0.6 * v)
    if kind == "glitch":
        img = A if u < 0.5 else B
        out = glitch(img, 1 - abs(u - 0.5) * 2, int(u * 100))
        if 0.42 < u < 0.58:
            out = Image.blend(out, Image.new("RGB", (W, H), (255, 255, 255)), 0.5)
        return out
    if kind == "pixel":
        # pixelate into big blocks, swap, resolve back
        v = 1 - abs(u - 0.5) * 2
        k = int(1 + 95 * v ** 1.5)
        return pixelate(A if u < 0.5 else B, k)
    if kind == "blocks":
        # a diagonal wave of tiles flips from A to B, each tile pops in scale
        S = 120
        out = A.copy()
        cols, rows = W // S, H // S + 1
        for cx in range(cols):
            for cy in range(rows):
                d = (cx + cy) / (cols + rows)
                k = min(1, max(0, (u * 1.6 - d * 0.6) / 0.35))
                if k <= 0:
                    continue
                box = (cx * S, cy * S, cx * S + S, cy * S + S)
                tile = B.crop(box)
                if k < 1:
                    s = max(2, int(S * ease_back(k)))
                    tile = tile.resize((s, s), Image.BILINEAR)
                    out.paste(tile, (cx * S + (S - s) // 2, cy * S + (S - s) // 2))
                else:
                    out.paste(tile, box[:2])
        return out
    return Image.blend(A, B, u)


def assemble(clipd, wav, out):
    tag_ = lambda n: n if isinstance(n, str) else f"{n:02d}"
    X = int(round(XF * FPS))
    enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-i", wav, "-map", "0:v", "-map", "1:a",
                            "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-maxrate", "2500k", "-bufsize", "5000k", "-pix_fmt", "yuv420p",
                            "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", out],
                           stdin=subprocess.PIPE)
    tail = None
    fs = W * H * 3
    for k, n in enumerate(SEQ):
        dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", os.path.join(BUILD, "parts", f"{tag_(n)}.mp4"), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                               stdout=subprocess.PIPE, bufsize=fs * 2)
        nf = int(round(clipd[n] * FPS))
        new_tail, last = [], None
        for i in range(nf):
            buf = dec.stdout.read(fs)
            if len(buf) < fs:
                buf = last
            last = buf
            if k > 0 and i < X:
                A = Image.frombytes("RGB", (W, H), tail[min(i, len(tail) - 1)])
                B = Image.frombytes("RGB", (W, H), buf)
                enc.stdin.write(trans_frame(A, B, (i + 0.5) / X, TRANS[(k - 1) % len(TRANS)]).tobytes())
            elif k < len(SEQ) - 1 and i >= nf - X:
                new_tail.append(buf)
            else:
                enc.stdin.write(buf)
        dec.stdout.close(); dec.wait()
        tail = new_tail
        print("  assembled", n, flush=True)
    enc.stdin.close(); enc.wait()


if __name__ == "__main__":
    main()
