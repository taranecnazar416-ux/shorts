#!/usr/bin/env python3
"""Assemble "I Made My Own FC 27 With AI" (1920x1080, ~5 min).

Needs voice/partNN.wav + voice/timings.json (from make_voice.py).
Usage: .venv/bin/python projects/my-football-game/make_video.py [out.mp4] [--parts 1,2] [--preview]
"""
import json, math, os, random, subprocess, sys, wave
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))
from game import (Match, Play, render_match, background, px, PW, PH, W, H, adir, HOME, AWAY, FONT_BOLD)

FPS = 30
LEAD = 0.45
BUILD = os.path.join(HERE, "build")
VOICE = os.path.join(HERE, "voice")
TIMINGS = {int(k): v for k, v in json.load(open(os.path.join(VOICE, "timings.json"))).items()}
REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
YEL, RED, GRN, WHITE = (255, 214, 40), (235, 55, 60), (60, 220, 110), (255, 255, 255)


def wav_dur(p):
    with wave.open(p) as w:
        return w.getnframes() / w.getframerate()


PAD = {1: 0.6, 6: 1.6, 9: 1.0, 10: 2.2, 12: 3.0, 14: 2.5}
DUR = {n: LEAD + wav_dur(os.path.join(VOICE, f"part{n:02d}.wav")) + PAD.get(n, 1.0) for n in TIMINGS}


def L(n, i, frac=0.0):
    """Time (s, scene clock) of line i of part n; frac 0 = start, 1 = end."""
    a, b, _ = TIMINGS[n][i]
    return LEAD + a + (b - a) * frac


# ======================================================================== drawing helpers
_fc = {}


def font(size, kind="bold"):
    k = (size, kind)
    if k not in _fc:
        _fc[k] = ImageFont.truetype({"bold": FONT_BOLD, "reg": REG, "mono": MONO}[kind], size)
    return _fc[k]


_tc = {}


def text_img(text, size, fill=WHITE, stroke=0, sfill=(0, 0, 0), kind="bold"):
    k = (text, size, fill, stroke, sfill, kind)
    if k in _tc:
        return _tc[k]
    f = font(size, kind)
    l, t, r, b = f.getbbox(text, stroke_width=stroke)
    im = Image.new("RGBA", (r - l + 8, b - t + 8), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((4 - l, 4 - t), text, font=f, fill=fill, stroke_width=stroke, stroke_fill=sfill)
    _tc[k] = im
    return im


def paste_c(img, im, cx, cy, scale=1.0, alpha=1.0, rot=0):
    if scale <= 0.01 or alpha <= 0.01:
        return
    if scale != 1.0:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.BILINEAR)
    if rot:
        im = im.rotate(rot, expand=True, resample=Image.BILINEAR)
    if alpha < 1:
        a = im.getchannel("A").point(lambda v: int(v * alpha))
        im = im.copy(); im.putalpha(a)
    img.paste(im, (int(cx - im.width / 2), int(cy - im.height / 2)), im)


def ease_back(u):
    u = min(1, max(0, u)); c = 1.70158
    return 1 + (c + 1) * (u - 1) ** 3 + c * (u - 1) ** 2


def ease(u):
    u = min(1, max(0, u))
    return u * u * (3 - 2 * u)


def pop(img, text, t, t0, cx, cy, size=90, fill=WHITE, stroke=8, dur=None, rot=0):
    if t < t0 or (dur is not None and t > t0 + dur):
        return
    a = 1.0
    if dur is not None and t > t0 + dur - 0.25:
        a = (t0 + dur - t) / 0.25
    paste_c(img, text_img(text, size, fill, stroke), cx, cy, ease_back((t - t0) / 0.28), a, rot)


def rrect(d, box, r, fill, outline=None, width=0):
    d.rounded_rectangle(box, r, fill=fill, outline=outline, width=width)


def panel(img, box, r=22, fill=(15, 17, 24, 225), outline=None):
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(ov).rounded_rectangle(box, r, fill=fill, outline=outline, width=3 if outline else 0)
    img.paste(ov, (0, 0), ov)


def toast(img, t, t0, text, dur=3.2):
    """Prompt typed into the AI chat, shown at the top of gameplay."""
    if t < t0 or t > t0 + dur:
        return
    u = (t - t0)
    n = int(min(len(text), u * 32))
    a = min(1, u / 0.2, (t0 + dur - t) / 0.3)
    f = font(36, "mono")
    w = f.getlength("> " + text) + 140
    x0 = W / 2 - w / 2
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    d.rounded_rectangle([x0, 30, x0 + w, 110], 20, fill=(14, 16, 22, int(235 * a)), outline=(217, 119, 87, int(255 * a)), width=3)
    d.text((x0 + 30, 70), "YOU", font=font(22), fill=(217, 119, 87, int(255 * a)), anchor="lm")
    cur = "_" if (int(t * 3) % 2 == 0 and n < len(text)) else ""
    d.text((x0 + 90, 70), "> " + text[:n] + cur, font=f, fill=(240, 240, 240, int(255 * a)), anchor="lm")
    img.paste(ov, (0, 0), ov)


def stamp(img, t, t0, text, cx, cy, color=RED, size=70, rot=-8):
    if t < t0:
        return
    u = (t - t0) / 0.18
    sc = 1.8 - 0.8 * min(1, u)
    im = text_img(text, size, color, 7, (255, 255, 255))
    paste_c(img, im, cx, cy, sc, min(1, u + 0.3), rot)


def flash(img, t, t0, dur=0.25, color=(255, 255, 255)):
    if t0 <= t < t0 + dur:
        a = 1 - (t - t0) / dur
        return Image.blend(img, Image.new("RGB", img.size, color), a * 0.85)
    return img


def zoom(img, z, cx, cy):
    if z <= 1.001:
        return img
    w, h = W / z, H / z
    x0 = min(W - w, max(0, cx - w / 2)); y0 = min(H - h, max(0, cy - h / 2))
    return img.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + w, y0 + h))


def blur_dark(img, k=0.45):
    sm = img.resize((W // 6, H // 6), Image.BILINEAR).filter(ImageFilter.GaussianBlur(3))
    sm = sm.resize((W, H), Image.BILINEAR)
    return Image.blend(sm, Image.new("RGB", (W, H), (0, 0, 0)), k)


def captions(img, n, t):
    for a, b, text in TIMINGS[n]:
        a += LEAD; b += LEAD
        if a - 0.05 <= t <= b + 0.25:
            words = text.split()
            chunks, cur = [], []
            for w_ in words:
                cur.append(w_)
                if len(cur) >= 5 or w_.endswith((",", ".", "?", "!", ":")) and len(cur) >= 2:
                    chunks.append(cur); cur = []
            if cur:
                chunks.append(cur)
            tot = sum(len(" ".join(c)) for c in chunks)
            acc = 0
            for c in chunks:
                s = " ".join(c)
                c0 = a + (b - a) * acc / tot
                acc += len(s)
                c1 = a + (b - a) * acc / tot
                if c0 <= t < c1 or (c is chunks[-1] and t >= c0):
                    im = text_img(s.upper(), 58, WHITE, 7)
                    sc = 0.92 + 0.08 * ease((t - c0) / 0.1)
                    paste_c(img, im, W / 2, 985, sc)
                    return


# ======================================================================== scenes
class Scene:
    """Base: a Match, a graphics level and a per-frame overlay hook."""
    level = dict(level=2, stripes=True, crowd=True, lights=True, night=False, shadows=True)

    def __init__(self, n):
        self.n, self.D = n, DUR[n]
        self.sfx = []                 # (t, kind)
        self.m = None
        self.rate = lambda t: 1.0
        self.sim_t = 0.0
        self.setup()

    def setup(self):
        pass

    def at(self, t, kind):
        self.sfx.append((t, kind))

    def tick(self, t, dt, frame):
        if self.m is not None:
            self.sim_t += dt * self.rate(t)
            for ev in self.m.step(self.sim_t):
                self.sfx.append((t, ev[1] if ev[1] != "kick" else ("kick_hard" if (ev[2] or 0) > 0.8 else "kick")))
        img = self.draw(t, frame)
        captions(img, self.n, t)
        return img

    def game(self, t, frame, **kw):
        lv = dict(self.level); lv.update(kw)
        return render_match(self.m, self.sim_t, frame=frame, **lv)

    def draw(self, t, frame):
        return self.game(t, frame)


def power_bar(img, play, m, sim_t, who, frac_only=False):
    for (a, b, pw) in play.charges:
        if a <= sim_t <= b + 0.15:
            u = min(1, (sim_t - a) / max(0.05, b - a)) * pw
            s = m.seg_at(sim_t)
            x, y = px(*m.pos[who[0]][who[1]]) if who else px(*m.ball(sim_t)[0])
            d = ImageDraw.Draw(img)
            d.rounded_rectangle([x - 42, y + 26, x + 42, y + 40], 6, fill=(20, 20, 20), outline=WHITE, width=2)
            col = GRN if u < 0.45 else (YEL if u < 0.8 else RED)
            d.rounded_rectangle([x - 40, y + 28, x - 40 + 80 * u, y + 38], 5, fill=col)


# ---------------------------------------------------------------- 1 hook
class P1(Scene):
    def setup(self):
        m = self.m = Match(11)
        b = Play(m, 0, (40, 30), 0, 3)
        b.drib(1.0, 5, 2); b.pass_(4, 0.9); b.drib(0.8, 4, 3); b.pass_(3, 0.9, (63, 38)); b.drib(0.7, 3, -1)
        self.shot_t = b.t
        b.shoot(1.3, 31.2, "goal", h=3.2)
        self.goal_sim = b.t
        b.celebrate(6)
        # slow motion around the long shot
        self.slow0 = 4.0
        self.slow1 = self.slow0 + 1.8 / 0.33
        self.rate = lambda t: 0.33 if self.slow0 <= t < self.slow1 else 1.0

    def draw(self, t, frame):
        img = self.game(t, frame)
        slow = self.slow0 <= t < self.slow1
        p, z = self.m.ball(self.sim_t)
        bx, by = px(*p)
        zz = 1 + 0.55 * ease((t - self.slow0) / 1.0) * (1 if slow else 0)
        if not slow and t > self.slow0:
            zz = 1 + 0.55 * (1 - ease((t - self.slow1) / 0.6))
        img = zoom(img, zz, bx, by)
        if slow:
            a = np.asarray(img).astype(np.float32)
            g = a.mean(axis=2, keepdims=True)
            img = Image.fromarray(np.clip(g + (a - g) * 0.6, 0, 255).astype(np.uint8))
            d = ImageDraw.Draw(img)
            d.text((60, 60), "SLOW MO", font=font(40), fill=WHITE)
        gt = self.goal_real()
        if gt and t >= gt:
            img = flash(img, t, gt, 0.3)
            pop(img, "GOAL!", t, gt, W / 2, 420, 200, YEL, 12)
        pop(img, "THIS GAME DIDN'T EXIST 1 WEEK AGO", t, L(1, 0), W / 2, 170, 64, WHITE, 7, dur=L(1, 0, 1) - L(1, 0) + 0.2)
        pop(img, "0 CODING SKILLS", t, L(1, 1), W / 2, 170, 80, RED, 8, dur=L(1, 1, 1) - L(1, 1) + 0.2)
        pop(img, "MADE WITH AI", t, L(1, 2), W / 2, 170, 90, YEL, 8, dur=L(1, 2, 1) - L(1, 2) + 0.2)
        pop(img, "BETTER THAN FC 27?", t, L(1, 3, 0.4), W / 2, 170, 96, WHITE, 9)
        return img

    def goal_real(self):
        for (tt, k) in self.sfx:
            if k == "goal":
                return tt
        return None


# ---------------------------------------------------------------- 2 title + rules
class P2(Scene):
    def setup(self):
        m = self.m = Match(21)
        b = Play(m, 0, (45, 34), 0, 3)
        b.auto(self.D + 1, seed=5)

    def draw(self, t, frame):
        img = blur_dark(self.game(t, frame), 0.5)
        # logo
        u = ease_back((t - 0.2) / 0.45)
        y = 260 if t < L(2, 2) else 260 - 120 * ease((t - L(2, 2)) / 0.4)
        sc = u * (1 if t < L(2, 2) else 1 - 0.35 * ease((t - L(2, 2)) / 0.4))
        paste_c(img, text_img("PIXEL STRIKERS", 150, YEL, 12, (20, 20, 60)), W / 2, y, sc, rot=0)
        if t < L(2, 2):
            pop(img, "MY OWN FOOTBALL GAME  -  BUILT BY AI", t, L(2, 0, 0.5), W / 2, y + 120, 48, WHITE, 5)
            if t > L(2, 1, 0.2):
                items = ["NO GAME ENGINE", "NO TEMPLATES", "NO DEVELOPERS"]
                for j, s in enumerate(items):
                    tt = L(2, 1, 0.1 + 0.22 * j)
                    stamp(img, t, tt, s, W / 2 + (j - 1) * 520, 640, RED, 54, rot=-4)
                pop(img, "JUST ME + AI", t, L(2, 1, 0.85), W / 2, 800, 70, GRN, 7)
        rules = [("RULE #1", "I CAN'T WRITE ANY CODE"), ("RULE #2", "EVERY FEATURE = ONE MESSAGE"), ("RULE #3", "BEAT LEGENDARY OR DELETE IT")]
        for j, (a, b_) in enumerate(rules):
            t0 = L(2, 2 + j)
            if t >= t0:
                u = ease_back((t - t0) / 0.35)
                yy = 380 + j * 150
                x0 = 360 - 900 * (1 - u)
                panel(img, [x0, yy - 55, x0 + 1200, yy + 55], 26, (14, 16, 24, 235), (217, 119, 87, 255))
                d = ImageDraw.Draw(img)
                d.text((x0 + 40, yy), a, font=font(54), fill=YEL, anchor="lm")
                d.text((x0 + 300, yy), b_, font=font(54), fill=WHITE, anchor="lm")
        if t >= L(2, 5):
            img = flash(img, t, L(2, 5), 0.2)
            pop(img, "LET'S GO", t, L(2, 5), W / 2, 870, 120, YEL, 10)
        return img


# ---------------------------------------------------------------- chat window
def chat(img, t, msgs, title="Chat with Claude"):
    """msgs: list of (t_start, who, text, kind) kind: 'type' or 'think' or 'show'."""
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = 360, 110, 1560, 880
    rrect(d, [x0 + 8, y0 + 12, x1 + 8, y1 + 12], 28, (0, 0, 0))
    rrect(d, [x0, y0, x1, y1], 28, (31, 31, 30))
    rrect(d, [x0, y0, x1, y0 + 80], 28, (42, 42, 40))
    d.rectangle([x0, y0 + 50, x1, y0 + 80], fill=(42, 42, 40))
    d.ellipse([x0 + 30, y0 + 28, x0 + 54, y0 + 52], fill=(217, 119, 87))
    d.text((x0 + 70, y0 + 40), title, font=font(30, "reg"), fill=(235, 235, 230), anchor="lm")
    y = y0 + 120
    for (ts, who, text, kind) in msgs:
        if t < ts:
            continue
        if who == "you":
            n = len(text) if kind == "show" else int(min(len(text), (t - ts) * 22))
            s = text[:n] + ("|" if n < len(text) and int(t * 3) % 2 == 0 else "")
            f = font(40, "reg")
            w = max(200, f.getlength(text) + 60)
            rrect(d, [x1 - 40 - w, y, x1 - 40, y + 76], 22, (58, 57, 54))
            d.text((x1 - 40 - w + 30, y + 38), s, font=f, fill=WHITE, anchor="lm")
            y += 110
        else:
            if kind == "think":
                dots = "." * (1 + int(t * 4) % 3)
                d.text((x0 + 50, y + 30), "Thinking" + dots, font=font(36, "reg"), fill=(160, 160, 155), anchor="lm")
            else:
                n = int(min(len(text), (t - ts) * 45))
                d.ellipse([x0 + 40, y + 12, x0 + 72, y + 44], fill=(217, 119, 87))
                d.text((x0 + 90, y + 28), text[:n], font=font(38, "reg"), fill=(235, 235, 230), anchor="lm")
            y += 90
    return y


# ---------------------------------------------------------------- 3 first prompt
class P3(Scene):
    def setup(self):
        self.cut = L(3, 1, 0.62)

    def draw(self, t, frame):
        if t < self.cut:
            img = Image.new("RGB", (W, H), (18, 18, 20))
            send = L(3, 0, 0.55)
            chat(img, t, [(L(3, 0, 0.12), "you", "Make me a football game.", "type"),
                          (L(3, 1, 0.1), "ai", "", "think"), ] if t < L(3, 1, 0.45) else
                 [(0, "you", "Make me a football game.", "show"), (L(3, 1, 0.45), "ai", "Done! Here is your football game:", "text")])
            if L(3, 0, 0.12) <= t < L(3, 0, 0.12) + 0.1:
                pass
            return img
        img = background(0).copy()
        z = 1 + 0.04 * (t - self.cut)
        img = zoom(img, z, W / 2, H / 2)
        img = flash(img, t, self.cut, 0.2)
        for j, s in enumerate(["NO PLAYERS", "NO BALL", "NO GOALS"]):
            stamp(img, t, L(3, 2, 0.05 + 0.3 * j), s, 520 + j * 440, 420 + (j % 2) * 120, RED, 70, rot=-8 + j * 6)
        pop(img, "...IT'S A PITCH. TECHNICALLY.", t, L(3, 3, 0.3), W / 2, 760, 70, WHITE, 7)
        return img


# ---------------------------------------------------------------- 4 players and ball
class P4(Scene):
    level = dict(level=1, stripes=False, crowd=False, lights=False, night=False, shadows=False)

    def setup(self):
        m = self.m = Match(41)
        m.idle = True
        me = (0, 4)
        m.frozen = {(1, i) for i in range(6)} | {(0, i) for i in (0, 1, 2, 3, 5)}
        b = self.b = Play(m, 0, (55, 30), 0, 4)
        b.hold(L(4, 1, 0.1))
        b.free(L(4, 1, 1) + 0.4 - b.t, (14, -24))
        b.drib(max(0.3, L(4, 2) - b.t), 2, 0)
        # zig-zag dribble
        while b.t < L(4, 3):
            b.drib(0.45, 4, 5 if int(b.t * 2.2) % 2 else -5)
        # circles
        c = b.p.copy() + (0, 6)
        steps = 22
        T = L(4, 4) - b.t
        for k in range(steps):
            a = -math.pi / 2 + 2 * math.pi * 2 * (k + 1) / steps
            b.drib_to(T / steps, c + (6 * math.cos(a), 6 * math.sin(a)))
        b.drib(self.D - b.t + 1, 10, 0)
        self.me = me

    def draw(self, t, frame):
        img = self.game(t, frame, user=self.me)
        toast(img, t, 0.3, "add players and a ball that moves like a real ball", 3.4)
        if L(4, 1) <= t < L(4, 2):
            pop(img, "BOUNCE!", t, [ts for ts, k in self.sfx if k == "bounce"][0] if any(k == "bounce" for _, k in self.sfx) else 99, W / 2, 200, 70, YEL, 7, dur=1.4)
        if L(4, 3) <= t < L(4, 4):
            pop(img, "ME, FOR 20 MINUTES:", t, L(4, 3), W / 2, 160, 60, WHITE, 6)
        return img


# ---------------------------------------------------------------- 5 bug: ball to space
class P5(Scene):
    level = P4.level

    def setup(self):
        m = self.m = Match(51)
        m.idle = True
        m.frozen = {(1, i) for i in range(6)} | {(0, i) for i in (0, 1, 2, 3, 5)}
        b = Play(m, 0, (60, 34), 0, 4)
        b.drib(L(5, 0, 0.3), 4, 0)
        self.kick = b.t
        b.ev("kick", 1.0)
        b._seg(5.0, (75, 10), "space")
        self.space0 = self.kick + 1.1
        self.fix = L(5, 3, 0.45)
        self.b = b
        self.stars = [(random.Random(i).uniform(0, W), random.Random(i + 999).uniform(0, H), random.Random(i * 7).uniform(1, 3)) for i in range(260)]
        self.at(self.kick, "whoosh")
        self.at(self.fix, "pop")

    def tick(self, t, dt, frame):
        if t > self.fix - 1.5 and self.m.seg_at(self.sim_t).kind == "space":
            pass
        return super().tick(t, dt, frame)

    def draw(self, t, frame):
        if t < self.space0:
            img = self.game(t, frame, user=(0, 4))
            p, z = self.m.ball(self.sim_t)
            bx, by = px(*p)
            img = zoom(img, 1 + max(0, t - self.kick) * 0.25, bx, by - z * 8)
            return img
        if t < self.fix:
            u = t - self.space0
            img = Image.new("RGB", (W, H), (5, 6, 18))
            d = ImageDraw.Draw(img)
            for (x, y, r) in self.stars:
                yy = (y + u * 60 * r) % H
                d.ellipse([x - r, yy - r, x + r, yy + r], fill=(230, 230, 255))
            er = max(250, 900 - 90 * u)
            d.ellipse([W / 2 - er, H + 300 - er * 0.55 + u * 70, W / 2 + er, H + 300 + er * 1.45 + u * 70], fill=(40, 110, 220))
            d.ellipse([W / 2 - er * 0.4, H + 330 - er * 0.5 + u * 70, W / 2 + er * 0.2, H + 300 + u * 70], fill=(70, 170, 90))
            bx, by = W / 2 + 140 * math.sin(u * 0.8), 520 - 30 * u
            r = 30
            d.line([bx, by + r, bx - 10, by + r + 160], fill=(255, 160, 40), width=14)
            d.line([bx, by + r, bx + 8, by + r + 110], fill=(255, 230, 120), width=8)
            img.paste(_ball_big(int(u * 120) % 360), (int(bx - 34), int(by - 34)), _ball_big(int(u * 120) % 360))
            pop(img, "IT LEFT THE PLANET", t, L(5, 1, 0.45), W / 2, 200, 84, YEL, 8)
            if t >= L(5, 2):
                img = blur_dark(img, 0.3)
                chat(img, t, [(L(5, 2, 0.1), "you", "the ball is going to space, please fix it", "type"),
                              (L(5, 3, 0.05), "ai", "Fixed! The ball now stays on Earth.", "text")])
            return img
        # back on the pitch: the ball drops from the sky
        u = t - self.fix
        img = render_match(self.m, self.sim_t, level=1, stripes=False, crowd=False, lights=False, shadows=False, ball=False, frame=frame, user=(0, 4))
        z = max(0, 40 * (1 - u / 0.8) ** 2)
        x, y = px(62, 34)
        d = ImageDraw.Draw(img)
        d.ellipse([x - 9, y - 4, x + 9, y + 4], fill=(30, 80, 35))
        r = 7 + z * 0.4
        d.ellipse([x - r, y - z * 8 - r, x + r, y - z * 8 + r], fill=WHITE, outline=(20, 20, 20), width=2)
        stamp(img, t, self.fix + 0.8, "FIXED", W / 2, 300, GRN, 110, rot=-6)
        return img


_bb = {}


def _ball_big(rot):
    rot = rot // 10 * 10
    if rot not in _bb:
        im = Image.new("RGBA", (272, 272), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.ellipse([8, 8, 264, 264], fill=WHITE, outline=(20, 20, 20), width=10)
        for k in range(5):
            a = math.radians(rot + k * 72)
            d.regular_polygon((136 + 80 * math.cos(a), 136 + 80 * math.sin(a), 30), 5, fill=(25, 25, 25), rotation=rot)
        d.regular_polygon((136, 136, 40), 5, fill=(25, 25, 25), rotation=rot)
        _bb[rot] = im.resize((68, 68), Image.LANCZOS)
    return _bb[rot]


# ---------------------------------------------------------------- 6 passing + shooting
class P6(Scene):
    level = dict(level=1, stripes=False, crowd=False, lights=False, night=False, shadows=True)

    def setup(self):
        m = self.m = Match(61)
        m.frozen = {(1, i) for i in range(6)}
        m.idle = False
        b = self.b = Play(m, 0, (35, 30), 0, 3)
        b.drib(0.8, 3, 0)
        b.pass_(1, 0.9, power=0.25); b.drib(0.5, 2, 0)
        b.pass_(3, 0.9, power=0.3); b.drib(0.5, 3, 0)
        b.pass_(4, 1.0, power=0.35)
        b.drib(max(0.4, L(6, 2, 0.1) - b.t), 4, 2)
        b.pass_(5, 0.9, power=0.2)
        b.drib(0.3, 2, 0)
        b.pass_(4, 1.1, (80, 30), power=0.9, h=1.5)
        goal = L(6, 3, 0.8)
        b.drib(max(0.3, goal - 0.9 - b.t), 3, 1)
        b.shoot(0.9, 31.0, "goal", h=1.2)
        b.celebrate(self.D)
        self.goal = goal

    def draw(self, t, frame):
        img = self.game(t, frame)
        s = self.m.seg_at(self.sim_t)
        power_bar(img, self.b, self.m, self.sim_t, (s.team, s.rcv) if s.kind != "pass" else None)
        toast(img, t, 0.3, "add passing and shooting with a power bar", 3.2)
        pop(img, "TAP = SHORT PASS", t, L(6, 2), 560, 190, 56, GRN, 6, dur=L(6, 2, 0.5) - L(6, 2) + 0.4)
        pop(img, "HOLD = ROCKET", t, L(6, 2, 0.55), 1360, 190, 56, RED, 6, dur=1.6)
        if t >= self.goal:
            img = flash(img, t, self.goal, 0.3)
            pop(img, "GOAL!", t, self.goal, W / 2, 330, 210, YEL, 13)
            pop(img, "MY FIRST GOAL EVER", t, self.goal + 0.6, W / 2, 500, 60, WHITE, 6)
        pop(img, "CHAMPIONS LEAGUE CELEBRATION", t, L(6, 4, 0.4), W / 2, 760, 64, YEL, 7)
        return img


# ---------------------------------------------------------------- 7 AI opponents
class P7(Scene):
    level = P6.level

    def setup(self):
        m = self.m = Match(71)
        b = self.b = Play(m, 0, (35, 34), 0, 3)
        b.ev("swarm", (1, True), 0.0)
        b.auto(L(7, 2, 0.5), seed=3, zone=(25, 60))
        b.ev("swarm", (1, False), L(7, 2, 0.5))
        b.auto(L(7, 3), seed=4, zone=(40, 70))
        self.saves = []
        shots = [L(7, 3, 0.45), L(7, 4, 0.12), L(7, 4, 0.8)]
        for j, ts in enumerate(shots):
            b.attack(ts, gy=[31, 36.5, 33][j], result="save", spot=(78, [26, 40, 30][j]))
            self.saves.append(ts)
            if j < 2:
                b.lose(4, 0.8, (62, 34))
        b.drib(self.D - b.t + 1, 3, 0)

    def draw(self, t, frame):
        img = self.game(t, frame)
        d = ImageDraw.Draw(img, "RGBA")
        toast(img, t, 0.3, "add an enemy team that actually plays", 3.0)
        if t < L(7, 2, 0.5):
            pop(img, "AI DIFFICULTY: KIDS AT SCHOOL", t, L(7, 1, 0.2), W / 2, 190, 60, RED, 6)
        toast(img, t, L(7, 2, 0.15), "give them positions: defenders stay back", 2.8)
        if L(7, 2, 0.5) <= t < L(7, 3):
            a = int(160 * min(1, (t - L(7, 2, 0.5)) / 0.4))
            for nm, xx in (("DEF", 84), ("MID", 64), ("ATT", 44)):
                x, _ = px(xx, 0)
                for yy in range(80, 1000, 34):
                    d.line([x, yy, x, yy + 18], fill=(255, 255, 255, a), width=3)
                d.text((x, 92), nm, font=font(34), fill=(255, 220, 60, a), anchor="mm")
        saves = [ts for ts, k in self.sfx if k == "save"]
        for ts in saves:
            pop(img, "SAVED!", t, ts, W - 360, 300, 90, YEL, 8, dur=1.2)
        n = len(saves)
        if n:
            panel(img, [60, 40, 380, 120], 18)
            ImageDraw.Draw(img).text((220, 80), f"SAVES: {n}", font=font(48), fill=WHITE, anchor="mm")
        toast(img, t, L(7, 4, 0.5), "make the goalkeeper a little bit worse", 3.0)
        return img


# ---------------------------------------------------------------- 8 graphics upgrade
class P8(Scene):
    def setup(self):
        m = self.m = Match(81)
        b = Play(m, 0, (45, 34), 0, 3)
        b.auto(self.D + 1, seed=8)
        self.feat = [L(8, 1, f) for f in (0.38, 0.55, 0.72, 0.9)]

    def draw(self, t, frame):
        on = [t >= f for f in self.feat]
        if t < L(8, 1):
            img = self.game(t, frame, level=1, stripes=False, crowd=False, lights=False, shadows=False)
            pop(img, "1995 GRAPHICS", t, L(8, 0, 0.5), W / 2, 200, 80, WHITE, 8)
            return img
        if t < L(8, 2):
            img = self.game(t, frame, level=2 if on[0] else 1, stripes=on[0], shadows=on[1], crowd=on[2], lights=on[3])
            toast(img, t, L(8, 1), "add a real stadium", 2.2)
            for j, nm in enumerate(["GRASS STRIPES", "SHADOWS", "CROWD", "LIGHTS"]):
                if on[j]:
                    pop(img, "+ " + nm, t, self.feat[j], 330, 260 + j * 90, 52, GRN, 6)
            for j in range(4):
                if self.feat[j] <= t < self.feat[j] + 0.15:
                    img = flash(img, t, self.feat[j], 0.15)
            return img
        old = self.game(t, frame, level=1, stripes=False, crowd=False, lights=False, shadows=False)
        new = self.game(t, frame)
        sx = W if t < L(8, 2, 0.45) else W - W * ease((t - L(8, 2, 0.45)) / 0.9)
        if t >= L(8, 3):
            sx = 0
        img = old.copy()
        if sx < W:
            img.paste(new.crop((int(sx), 0, W, H)), (int(sx), 0))
            d = ImageDraw.Draw(img)
            d.rectangle([sx - 4, 0, sx + 4, H], fill=WHITE)
        if t < L(8, 3):
            pop(img, "BEFORE", t, L(8, 2, 0.1), 300, 160, 80, WHITE, 8)
            if sx < W - 300:
                pop(img, "AFTER", t, L(8, 2, 0.6), W - 300, 160, 80, YEL, 8)
        else:
            pop(img, "SAME GAME. A FEW MESSAGES LATER.", t, L(8, 3, 0.3), W / 2, 170, 64, WHITE, 7)
        return img


# ---------------------------------------------------------------- 9 night + rain + celebration
class P9(Scene):
    level = dict(level=2, stripes=True, crowd=True, lights=False, night=True, shadows=True)

    def setup(self):
        m = self.m = Match(91)
        b = Play(m, 0, (50, 30), 0, 3)
        b.auto(L(9, 1, 0.3), seed=9, zone=(40, 70))
        self.goal = L(9, 1, 0.78)
        b.attack(self.goal, gy=35.5)
        b.celebrate(self.D)
        self.rain0 = L(9, 1, 0.25)

    def draw(self, t, frame):
        lit = ease((t - 0.4) / 0.8)
        rain = 0 if t < self.rain0 else min(1, (t - self.rain0) / 0.6)
        img = self.game(t, frame, rain=rain)
        if lit < 1:
            img = Image.blend(Image.new("RGB", (W, H), (0, 0, 0)), img, 0.15 + 0.85 * lit)
        toast(img, t, 0.2, "add night matches with floodlights", 2.6)
        stamp(img, t, self.rain0, "+ RAIN", 300, 220, (120, 180, 255), 70)
        if t >= self.goal:
            img = flash(img, t, self.goal, 0.25)
            pop(img, "GOAL!", t, self.goal, W / 2, 330, 180, YEL, 12, dur=1.6)
            pop(img, "+ CELEBRATIONS", t, self.goal + 0.5, 1600, 220, 64, GRN, 7)
        pop(img, "IT FELT LIKE CHEATING", t, L(9, 2, 0.5), W / 2, 780, 70, WHITE, 7)
        return img


# ---------------------------------------------------------------- 10 player cards + pack
CARDS = [("ADEBAYO", "CB", 84, (78, 64, 86)), ("MORENO", "CM", 82, (80, 86, 79)), ("KOVAC", "LW", 79, (91, 75, 77))]
STAR = ("VOLTA", "ST", 91, (93, 94, 85))


def card(name, pos, rating, stats, special=False, w=300, h=430):
    k = 2
    im = Image.new("RGBA", (w * k, h * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    top, bot = ((40, 30, 90), (150, 60, 220)) if special else ((230, 190, 80), (160, 120, 40))
    mask = Image.new("L", (w * k, h * k), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, w * k, h * k], 30 * k, fill=255)
    grad = Image.new("RGB", (w * k, h * k))
    gd = ImageDraw.Draw(grad)
    for y in range(h * k):
        u = y / (h * k)
        gd.line([0, y, w * k, y], fill=tuple(int(a + (b - a) * u) for a, b in zip(top, bot)))
    im.paste(grad, (0, 0), mask)
    d.rounded_rectangle([6 * k, 6 * k, (w - 6) * k, (h - 6) * k], 26 * k, outline=(255, 255, 255, 180), width=3 * k)
    fc = (255, 255, 255) if special else (40, 30, 10)
    d.text((30 * k, 25 * k), str(rating), font=font(70 * k), fill=fc)
    d.text((34 * k, 105 * k), pos, font=font(32 * k), fill=fc)
    cx = w * k * 0.62
    d.ellipse([cx - 45 * k, 60 * k, cx + 45 * k, 150 * k], fill=(255, 255, 255, 70))
    d.rounded_rectangle([cx - 80 * k, 150 * k, cx + 80 * k, 240 * k], 40 * k, fill=(255, 255, 255, 70))
    d.text((w * k / 2, 280 * k), name, font=font(40 * k), fill=fc, anchor="mm")
    d.line([30 * k, 312 * k, (w - 30) * k, 312 * k], fill=fc, width=2 * k)
    for j, (lab, v) in enumerate(zip(("PAC", "SHO", "PAS"), stats)):
        x = (55 + j * 95) * k
        d.text((x, 350 * k), str(v), font=font(38 * k), fill=fc, anchor="mm")
        d.text((x, 390 * k), lab, font=font(22 * k), fill=fc, anchor="mm")
    return im.resize((w, h), Image.LANCZOS)


class P10(Scene):
    def setup(self):
        self.cards = [card(n, p, r, s) for n, p, r, s in CARDS]
        self.star = card(*STAR, special=True)
        self.open = L(10, 4, 0.05)
        self.at(self.open, "reveal")
        for j in range(3):
            self.at(L(10, 0, 0.5) + j * 0.25, "pop")

    def draw(self, t, frame):
        img = Image.new("RGB", (W, H), (14, 12, 30))
        d = ImageDraw.Draw(img)
        for r in range(900, 0, -60):
            c = int(14 + (900 - r) / 900 * 30)
            d.ellipse([W / 2 - r * 1.6, H / 2 - r, W / 2 + r * 1.6, H / 2 + r], fill=(c, c - 4, c + 30))
        if t < L(10, 2):
            for j, im in enumerate(self.cards):
                t0 = L(10, 0, 0.5) + j * 0.25
                u = ease_back((t - t0) / 0.4)
                if t < t0:
                    continue
                x = W / 2 + (j - 1) * 360
                paste_c(img, im, x, 520 + (1 - u) * 600, 1.0 + (0.08 if t > L(10, 1, 0.4 + 0.15 * j) and t < L(10, 1, 0.55 + 0.15 * j) else 0), rot=(1 - j) * 6)
            pop(img, "MY OWN PLAYER CARDS", t, L(10, 0, 0.5), W / 2, 130, 80, YEL, 8)
            return img
        if t < self.open:
            u = t - L(10, 2)
            shake = min(1, u / 4) * 14
            x = W / 2 + random.Random(frame).uniform(-shake, shake)
            y = 500 + random.Random(frame + 1).uniform(-shake, shake)
            pk = Image.new("RGBA", (340, 480), (0, 0, 0, 0))
            pd = ImageDraw.Draw(pk)
            pd.rounded_rectangle([0, 0, 340, 480], 30, fill=(30, 30, 60), outline=YEL, width=8)
            pd.text((170, 200), "PACK", font=font(80), fill=YEL, anchor="mm")
            pd.text((170, 290), "PIXEL STRIKERS", font=font(30), fill=WHITE, anchor="mm")
            glow = min(1, u / 4)
            for k in range(12):
                a = k * 30 + u * 40
                ex = x + math.cos(math.radians(a)) * 1400; ey = y + math.sin(math.radians(a)) * 1400
                ImageDraw.Draw(img, "RGBA").polygon([(x, y), (ex, ey), (x + math.cos(math.radians(a + 8)) * 1400, y + math.sin(math.radians(a + 8)) * 1400)], fill=(255, 220, 80, int(60 * glow)))
            paste_c(img, pk, x, y, 1 + 0.05 * math.sin(u * 20) * glow)
            pop(img, "COME ON...", t, L(10, 3, 0.3), W / 2, 880, 80, WHITE, 8)
            return img
        img = flash(img, t, self.open, 0.5)
        u = t - self.open
        for k in range(16):
            a = k * 22.5 + u * 25
            ImageDraw.Draw(img, "RGBA").polygon([(W / 2, 500), (W / 2 + math.cos(math.radians(a)) * 1500, 500 + math.sin(math.radians(a)) * 1500),
                                                  (W / 2 + math.cos(math.radians(a + 9)) * 1500, 500 + math.sin(math.radians(a + 9)) * 1500)], fill=(190, 120, 255, 70))
        paste_c(img, self.star, W / 2, 500, 1.35 * ease_back(u / 0.5))
        pop(img, "91 RATED!", t, self.open + 0.4, W / 2, 110, 90, YEL, 9)
        pop(img, "NEW CAPTAIN", t, L(10, 4, 0.6), W / 2, 900, 80, WHITE, 8)
        return img


# ---------------------------------------------------------------- 11 sound + commentary
class P11(Scene):
    def setup(self):
        m = self.m = Match(111)
        b = Play(m, 0, (40, 34), 0, 3)
        b.auto(L(11, 1, 0.1), seed=11, zone=(35, 70))
        self.goal = L(11, 1, 0.45)
        b.attack(self.goal, gy=32.5)
        b.celebrate(self.D)
        self.lines = [(0.4, "What a ball down the wing!"), (L(11, 1, 0.1), "He's through on goal..."), (self.goal, "GOAL! WHAT A FINISH!"), (L(11, 2, 0.2), "The crowd goes wild!")]
        self.at(self.goal, "horn")

    def draw(self, t, frame):
        img = self.game(t, frame)
        p, _ = self.m.ball(self.sim_t)
        hype = min(1, max(0.1, (p[0] - 30) / 70)) if t < self.goal else 1.0
        panel(img, [60, 250, 140, 830], 20)
        d = ImageDraw.Draw(img)
        h = 540 * hype * (0.93 + 0.07 * math.sin(t * 13))
        col = GRN if hype < 0.5 else (YEL if hype < 0.85 else RED)
        d.rounded_rectangle([76, 815 - h, 124, 815], 12, fill=col)
        d.text((100, 220), "CROWD", font=font(30), fill=WHITE, anchor="mm")
        line = [s for (ts, s) in self.lines if t >= ts]
        if line:
            panel(img, [460, 40, 1460, 130], 20, (10, 12, 30, 230), (255, 214, 40, 255))
            d.text((500, 85), "COMMENTARY:", font=font(30), fill=YEL, anchor="lm")
            d.text((760, 85), line[-1], font=font(40, "reg"), fill=WHITE, anchor="lm")
        if t >= self.goal:
            img = flash(img, t, self.goal, 0.25)
            pop(img, "GOAL!", t, self.goal, W / 2, 400, 180, YEL, 12, dur=1.8)
        return img


# ---------------------------------------------------------------- 12 full match
class P12(Scene):
    def setup(self):
        m = self.m = Match(121)
        b = Play(m, 0, (PW / 2, PH / 2), 1, 3)
        b.ev("whistle", None, 0.2)
        g1 = L(12, 2, 0.75)
        b.hold(0.6)
        b.attack(g1, gy=36, result="goal")
        b.celebrate(max(0.3, L(12, 3, 0.05) - b.t))
        b.kickoff(0, 0.3)
        g2 = L(12, 3, 0.66)
        b.attack(g2, gy=31.5, result="goal")
        b.celebrate(max(0.3, L(12, 4) - b.t))
        b.kickoff(1, 0.3)
        post = L(12, 4, 0.82)
        b.attack(post, result="post")
        b.auto(L(12, 6, 0.05), seed=12, zone=(35, 70))
        g3 = L(12, 6, 0.4)
        b.attack(g3, gy=33.0, result="goal", h=2.2)
        b.celebrate(self.D)
        self.g = [g1, g2, g3]
        self.half = L(12, 4)
        self.post = post
        self.ft = L(12, 6, 1) + 0.6
        self.at(self.ft, "whistle_end")

    def clock(self, t):
        keys = [(0, 0), (L(12, 2, 0.75), 11), (self.half - 0.01, 38), (self.half, 46), (L(12, 5), 76), (L(12, 5, 0.3), 89), (L(12, 6, 0.4), 90.6), (self.D, 91)]
        for (a, ma), (b, mb) in zip(keys, keys[1:]):
            if a <= t < b:
                return ma + (mb - ma) * (t - a) / (b - a)
        return 91

    def draw(self, t, frame):
        img = self.game(t, frame)
        d = ImageDraw.Draw(img)
        mins = self.clock(t)
        mm, ss = int(mins), int((mins % 1) * 60)
        sc = self.m.score
        panel(img, [40, 30, 560, 110], 16, (10, 12, 22, 235))
        d.rectangle([60, 48, 74, 92], fill=HOME)
        d.text((90, 70), "PXS", font=font(40), fill=WHITE, anchor="lm")
        d.text((250, 70), f"{sc[0]} - {sc[1]}", font=font(44), fill=YEL, anchor="mm")
        d.text((330, 70), "CPU", font=font(40), fill=WHITE, anchor="lm")
        d.rectangle([425, 48, 439, 92], fill=AWAY)
        d.text((500, 70), f"{mm:02d}:{ss:02d}", font=font(30), fill=WHITE, anchor="mm")
        panel(img, [W - 360, 30, W - 40, 110], 16, (120, 20, 30, 235))
        d.text((W - 200, 70), "LEGENDARY", font=font(40), fill=WHITE, anchor="mm")
        if t < 1.8:
            pop(img, "FINAL TEST", t, 0.2, W / 2, 400, 150, YEL, 12, dur=1.6)
        for j, g in enumerate(self.g):
            if t >= g:
                img = flash(img, t, g, 0.25, (255, 255, 255) if j else (255, 60, 60))
                pop(img, "THEY SCORE..." if j == 0 else "GOAL!", t, g, W / 2, 400, 120 if j == 0 else 190, RED if j == 0 else YEL, 12, dur=1.6)
        pop(img, "2ND HALF", t, self.half, W / 2, 300, 110, WHITE, 10, dur=1.3)
        pop(img, "POST!", t, self.post, W / 2, 400, 150, WHITE, 12, dur=1.2)
        if L(12, 5) <= t < self.g[2]:
            pop(img, "LAST CHANCE", t, L(12, 5, 0.3), W / 2, 220, 90, RED, 9)
        if t >= self.ft:
            img = blur_dark(img, 0.35)
            pop(img, "FULL TIME", t, self.ft, W / 2, 360, 110, WHITE, 10)
            pop(img, "PXS 2 - 1 CPU", t, self.ft + 0.3, W / 2, 520, 150, YEL, 12)
            pop(img, "LEGENDARY BEATEN", t, self.ft + 0.7, W / 2, 680, 80, GRN, 8)
        return img


# ---------------------------------------------------------------- 13 verdict
class P13(Scene):
    def setup(self):
        m = self.m = Match(131)
        b = Play(m, 0, (45, 34), 0, 3)
        b.auto(self.D + 1, seed=13)

    def draw(self, t, frame):
        game = self.game(t, frame)
        if t < L(13, 2):
            img = blur_dark(game, 0.55)
            d = ImageDraw.Draw(img)
            pop(img, "BETTER THAN FC 27?", t, 0.2, W / 2, 140, 90, WHITE, 8)
            if t >= L(13, 0, 0.4):
                stamp(img, t, L(13, 0, 0.4), "NO", W / 2, 300, RED, 120, rot=-6)
            for j, (a, b_, col) in enumerate([("THEM", "100s OF DEVELOPERS + YEARS", RED), ("ME", "0 CODING SKILLS + 1 AI", GRN)]):
                t0 = L(13, 0, 0.7) if j == 0 else L(13, 1, 0.1)
                if t >= t0:
                    u = ease_back((t - t0) / 0.35)
                    x = 480 + j * 960
                    panel(img, [x - 420, 440, x + 420, 760], 28, (14, 16, 24, 235), col + (255,))
                    paste_c(img, text_img(a, 90, col, 0), x, 530, u)
                    paste_c(img, text_img(b_, 44, WHITE, 0), x, 660, u)
            return img
        if t < L(13, 3):
            img = Image.new("RGB", (W, H), (12, 12, 16))
            left = background(0).resize((900, 506), Image.BILINEAR)
            right = game.resize((900, 506), Image.BILINEAR)
            img.paste(left, (40, 300)); img.paste(right, (980, 300))
            pop(img, "DAY 1", t, L(13, 2), 490, 230, 80, WHITE, 8)
            pop(img, "FINAL", t, L(13, 2, 0.45), 1430, 230, 80, YEL, 8)
            return img
        img = game
        pop(img, "VERSION 1.0", t, L(13, 4), W / 2, 200, 110, YEL, 10)
        return img


# ---------------------------------------------------------------- 14 outro
class P14(Scene):
    def setup(self):
        m = self.m = Match(141)
        b = Play(m, 0, (45, 34), 0, 3)
        b.auto(self.D + 1, seed=14)
        self.click = L(14, 2, 0.35)
        self.at(self.click, "pop")

    def draw(self, t, frame):
        img = blur_dark(self.game(t, frame), 0.55)
        pop(img, "PART 2?", t, 0.2, W / 2, 190, 160, YEL, 12)
        for j, s in enumerate(["ONLINE MULTIPLAYER", "CAREER MODE", "WORLD CUP"]):
            pop(img, s, t, L(14, 0, 0.45 + 0.17 * j), W / 2, 380 + j * 95, 62, WHITE, 6)
        pop(img, "COMMENT WHAT I SHOULD ADD", t, L(14, 1, 0.2), W / 2, 700, 60, GRN, 6)
        if t >= L(14, 2):
            u = ease_back((t - L(14, 2)) / 0.4)
            done = t >= self.click
            bw, bh = 520, 120
            box = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
            bd = ImageDraw.Draw(box)
            bd.rounded_rectangle([0, 0, bw, bh], 60, fill=(90, 90, 90) if done else (230, 30, 40))
            bd.text((bw / 2, bh / 2), "SUBSCRIBED" if done else "SUBSCRIBE", font=font(56), fill=WHITE, anchor="mm")
            paste_c(img, box, W / 2, 850, u * (0.9 if self.click <= t < self.click + 0.12 else 1))
            cx = W / 2 + 120 + 300 * (1 - ease((t - L(14, 2)) / (self.click - L(14, 2))))
            cy = 870 + 200 * (1 - ease((t - L(14, 2)) / (self.click - L(14, 2))))
            d = ImageDraw.Draw(img)
            d.polygon([(cx, cy), (cx, cy + 60), (cx + 16, cy + 46), (cx + 30, cy + 74), (cx + 40, cy + 69), (cx + 27, cy + 42), (cx + 46, cy + 42)], fill=WHITE, outline=(0, 0, 0))
        end = self.D - 1.0
        if t > end:
            img = Image.blend(img, Image.new("RGB", (W, H), (0, 0, 0)), min(1, (t - end) / 1.0))
        return img


SCENES = {1: P1, 2: P2, 3: P3, 4: P4, 5: P5, 6: P6, 7: P7, 8: P8, 9: P9, 10: P10, 11: P11, 12: P12, 13: P13, 14: P14}
CROWD_LEVEL = {1: 0.6, 2: 0.3, 8: 0.0, 9: 0.6, 11: 0.8, 12: 0.7, 13: 0.4, 14: 0.3}


# ======================================================================== render one part
def render_part(args):
    n, preview = args
    os.makedirs(BUILD, exist_ok=True)
    sc = SCENES[n](n)
    nf = int(round(sc.D * FPS))
    out = os.path.join(BUILD, f"part{n:02d}.mp4")
    if preview:
        frames = sorted(set([int(nf * f) for f in (0.08, 0.3, 0.5, 0.7, 0.92)]))
    else:
        frames = None
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                               "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for f in range(nf):
        t = f / FPS
        img = sc.tick(t, 1 / FPS if f else 0, f)
        if f < 4 and n > 1:
            img = Image.blend(Image.new("RGB", (W, H), (255, 255, 255)), img, 0.4 + 0.15 * f)
        if preview:
            if f in frames:
                img.resize((960, 540)).save(os.path.join(BUILD, f"prev_{n:02d}_{f:04d}.jpg"), quality=85)
        else:
            ff.stdin.write(img.convert("RGB").tobytes())
    if not preview:
        ff.stdin.close(); ff.wait()
    return n, sc.D, sc.sfx


# ======================================================================== audio
SR = 44100


def load_voice(n):
    import soundfile as sf
    a, sr = sf.read(os.path.join(VOICE, f"part{n:02d}.wav"), dtype="float32")
    if a.ndim > 1:
        a = a.mean(axis=1)
    x = np.arange(int(len(a) * SR / sr)) * sr / SR
    return np.interp(x, np.arange(len(a)), a).astype(np.float32)


def sfx_bank():
    rng = np.random.default_rng(3)
    t = lambda d: np.arange(int(d * SR)) / SR
    b = {}
    tt = t(0.12); b["kick"] = (np.sin(2 * np.pi * (90 + 200 * np.exp(-tt * 60)) * tt) * np.exp(-tt * 35) * 0.5 + rng.uniform(-1, 1, len(tt)) * np.exp(-tt * 120) * 0.25)
    b["kick_hard"] = b["kick"] * 1.7
    tt = t(0.08); b["bounce"] = np.sin(2 * np.pi * 140 * tt) * np.exp(-tt * 50) * 0.4
    tt = t(0.8); b["whistle"] = np.sin(2 * np.pi * (2900 + 120 * np.sin(2 * np.pi * 35 * tt)) * tt) * np.minimum(1, tt * 30) * np.minimum(1, (0.8 - tt) * 20) * 0.22
    tt = t(1.9); b["whistle_end"] = np.concatenate([b["whistle"][:int(0.35 * SR)], np.zeros(int(0.1 * SR)), b["whistle"][:int(0.35 * SR)], np.zeros(int(0.1 * SR)), b["whistle"]])
    n = rng.standard_normal(int(3.0 * SR))
    X = np.fft.rfft(n); f = np.fft.rfftfreq(len(n), 1 / SR); X[(f < 300) | (f > 2500)] = 0
    roar = np.fft.irfft(X, len(n)); roar /= np.abs(roar).max()
    tt = t(3.0); b["goal"] = roar * np.minimum(1, tt * 3) * np.exp(-np.maximum(0, tt - 1.0) * 1.5) * 0.55
    tt = t(1.6)
    horn = sum(np.sign(np.sin(2 * np.pi * fr * tt)) for fr in (233, 293, 349)) / 3
    b["horn"] = horn * np.minimum(1, tt * 20) * np.minimum(1, (1.6 - tt) * 5) * 0.18
    tt = t(0.6); nn = rng.standard_normal(len(tt))
    b["whoosh"] = np.convolve(nn, np.ones(30) / 30, "same") * np.sin(np.pi * tt / 0.6) * 0.5
    tt = t(0.12); b["pop"] = np.sin(2 * np.pi * (600 + 900 * tt) * tt) * np.exp(-tt * 30) * 0.35
    tt = t(1.2); b["reveal"] = (np.sin(2 * np.pi * 523 * tt) + np.sin(2 * np.pi * 659 * tt) + np.sin(2 * np.pi * 784 * tt)) / 3 * np.exp(-tt * 2) * 0.4 + b["whoosh"][:1].sum() * 0
    b["shot"] = b["save"] = b["post"] = b["celebrate"] = b["reset"] = b["swarm"] = None
    tt = t(0.1); b["post"] = np.sin(2 * np.pi * 1800 * tt) * np.exp(-tt * 25) * 0.35
    tt = t(0.2); b["save"] = rng.uniform(-1, 1, len(tt)) * np.exp(-tt * 30) * 0.35
    return b, roar


def mix_audio(durs, sfx, out_wav):
    import soundfile as sf
    from phonk import make_phonk
    total = sum(durs.values())
    N = int(total * SR) + SR
    voice = np.zeros(N, np.float32); fx = np.zeros(N, np.float32); crowd = np.zeros(N, np.float32)
    bank, roar = sfx_bank()
    off = 0.0
    rng = np.random.default_rng(9)
    amb = rng.standard_normal(int(4 * SR))
    X = np.fft.rfft(amb); f = np.fft.rfftfreq(len(amb), 1 / SR); X[(f < 200) | (f > 1800)] = 0
    amb = np.fft.irfft(X, len(amb)); amb /= np.abs(amb).max()
    for n in sorted(durs):
        v = load_voice(n)
        i = int((off + LEAD) * SR)
        voice[i:i + len(v)] += v[:N - i]
        lvl = CROWD_LEVEL.get(n, 0.0) * 0.08
        if lvl:
            a, b = int(off * SR), int((off + durs[n]) * SR)
            reps = np.tile(amb, (b - a) // len(amb) + 1)[:b - a]
            crowd[a:b] += reps * lvl
        for (t, kind) in sfx.get(n, []):
            s = bank.get(kind)
            if s is None:
                continue
            i = int((off + t) * SR)
            j = min(N, i + len(s))
            fx[i:j] += s[:j - i]
        if n > 1:
            s = bank["whoosh"]; i = int(max(0, off - 0.15) * SR); fx[i:i + len(s)] += s * 0.7
        off += durs[n]
    # music: several original phonk loops back to back
    music = []
    seed = 4
    while sum(len(m) for m in music) < N:
        a, _ = make_phonk(seed, bars=8, bpm=118)
        music.append(a.mean(axis=1)); seed += 1
    music = np.concatenate(music)[:N]
    env = np.convolve((np.abs(voice) > 0.02).astype(np.float32), np.ones(int(0.25 * SR)) / int(0.25 * SR), "same")
    env = np.clip(env * 3, 0, 1)
    music *= (0.16 - 0.10 * env)
    mix = voice * 1.0 + fx * 0.9 + crowd + music
    fade = int(1.5 * SR)
    mix[int(total * SR) - fade:int(total * SR)] *= np.linspace(1, 0, fade)
    mix = np.tanh(mix * 1.1) * 0.95
    sf.write(out_wav, mix[:int(total * SR)], SR)


# ======================================================================== main
def main():
    out = os.path.join(HERE, "..", "..", "videos", "my-football-game.mp4")
    parts = sorted(SCENES)
    preview = "--preview" in sys.argv
    for a in sys.argv[1:]:
        if a.endswith(".mp4"):
            out = a
        if a.startswith("--parts="):
            parts = [int(x) for x in a.split("=")[1].split(",")]
    with Pool(4) as pool:
        res = pool.map(render_part, [(n, preview) for n in parts], chunksize=1)
    if preview:
        print("preview frames in", BUILD); return
    durs = {n: d for n, d, _ in res}
    sfx = {n: s for n, _, s in res}
    if len(parts) != len(SCENES):
        print("rendered", parts); return
    wav = os.path.join(BUILD, "mix.wav")
    mix_audio(durs, sfx, wav)
    lst = os.path.join(BUILD, "list.txt")
    open(lst, "w").write("".join(f"file 'part{n:02d}.mp4'\n" for n in parts))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-i", wav,
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], check=True)
    print("done", out, f"{sum(durs.values()) / 60:.2f} min")


if __name__ == "__main__":
    main()
