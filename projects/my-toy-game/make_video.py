#!/usr/bin/env python3
"""I Made My Own Roblox With Claude: renders the 3D toy-world shots, draws the overlays, mixes the sound, joins everything.
Usage: make_video.py [--only=3,4] [--no3d] [--preview=<s>] [--still] [--mix] [--join] [--plan]"""
import glob, hashlib, json, math, os, random, subprocess, sys, time, wave
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from ui import *

FPS, LEAD, XF, TOTAL = 30, 0.45, 0.5, 330.0
BUILD = os.path.join(HERE, "build"); B3D = os.path.join(BUILD, "3d"); VOICE = os.path.join(HERE, "voice"); PARTS = os.path.join(BUILD, "parts")
TIMINGS = {int(k): v for k, v in json.load(open(os.path.join(VOICE, "timings.json"))).items()}
SEQ = list(range(1, 16))
TRANS = ["blocks", "zoom", "blocks", "iris", "door", "blocks", "whip_l", "blocks", "glitch", "iris", "whip_r", "blocks", "iris", "zoom"]
TRANS_SFX = {"glitch": ["glitch"], "whip_l": ["swoosh"], "whip_r": ["swoosh"], "zoom": ["swoosh_big"], "blocks": ["pops"], "iris": ["whoosh", "pop"], "door": ["swoosh_big", "sparkle"]}
TCOL = [(255, 79, 109), (255, 201, 40), (53, 200, 255), (63, 224, 122), (176, 107, 255), (255, 138, 61)]


def wav_dur(p):
    with wave.open(p) as w:
        return w.getnframes() / w.getframerate()


PAD = {1: 1.1, 2: 1.3, 3: 1.9, 4: 1.6, 5: 1.7, 6: 2.2, 7: 1.5, 8: 2.6, 9: 2.0, 10: 1.3, 11: 1.8, 12: 1.8, 13: 2.9, 14: 1.9, 15: 2.8}
_v = {n: LEAD + wav_dur(os.path.join(VOICE, f"part{n:02d}.wav")) for n in TIMINGS}
_k = (TOTAL + XF * (len(SEQ) - 1) - sum(_v.values())) / sum(PAD.values())                 # stretch the pauses so the video is exactly 5:30
DUR = {n: round((_v[n] + PAD[n] * _k) * FPS) / FPS for n in TIMINGS}


def L(n, i, frac=0.0):
    a, b, _ = TIMINGS[n][i]; return LEAD + a + (b - a) * frac


def W2(n, i, word, k=0):
    return [w for w in word_times(n, i) if w[2].lower() == word.lower()][k][0]


def W_(n, i, word, k=0):
    """Time when a word is spoken."""
    return [w for w in word_times(n, i) if w[2].lower().strip(".,!?") == word.lower().strip(".,!?")][k][0]


class R:
    """3D shot: world module, shot name, light, parameters."""
    def __init__(self, t0, t1, world, shot, look, p):
        self.t0, self.t1, self.p = t0, t1, p; self.cfg = dict(world=world, look=look, **({"crew": p.pop("crew")} if "crew" in p else {})); self.shot = shot


class V:
    """Piece of another shot: (part, shot index)."""
    def __init__(self, t0, t1, ref, ss=0.0, speed=1.0):
        self.t0, self.t1, self.ref, self.ss, self.speed = t0, t1, ref, ss, speed


class B:
    """2D background: fn(t) -> image."""
    def __init__(self, t0, t1, fn):
        self.t0, self.t1, self.fn = t0, t1, fn


SC, OV, SND = {}, {}, {}
fr = lambda t: int(round(t * FPS))
clip_path = lambda n, i: os.path.join(B3D, f"{n}_{i:02d}.mp4")


def export(n, stills=False):
    os.makedirs(B3D, exist_ok=True); out = []
    for i, q in enumerate(SC[n]):
        if isinstance(q, R):
            N = fr(q.t1) - fr(q.t0); base = dict(shot=q.shot, t0=round(fr(q.t0) / FPS, 4), **{k: ([round(x, 4) if isinstance(x, float) else x for x in v] if isinstance(v, list) else round(v, 4) if isinstance(v, float) else v) for k, v in q.p.items()})
            frames = [dict(base, t=round(f / FPS, 4), u=round(f / max(1, N - 1), 4)) for f in range(N)]; key = f"{n}_{i:02d}"; p = os.path.join(B3D, key + ".json")
            if stills:
                out.append(dict(cfg=q.cfg, frames=[dict(state=frames[min(N - 1, int(N * k))], out=os.path.join(BUILD, f"st_{key}_{j}.jpg")) for j, k in enumerate((0.12, 0.5, 0.9))])); continue
            s = json.dumps(dict(cfg=q.cfg, frames=frames, mp4=p.replace(".json", ".mp4"), scr=p.replace(".json", ".scr.json")), separators=(",", ":"))
            if not os.path.exists(p) or open(p).read() != s:
                open(p, "w").write(s)
            out.append((N, key, p, q.cfg["world"]))
    return out


def code_hash(world):
    return hashlib.md5(b"".join(open(os.path.join(HERE, "web", f), "rb").read() for f in ("core.js", f"w_{world}.js"))).hexdigest()


def render3d(ns, workers=4):
    todo = []
    for n in ns:
        for N, key, p, w in export(n):
            h = hashlib.md5(open(p, "rb").read()).hexdigest() + code_hash(w); hp = p.replace(".json", ".hash")
            if not (os.path.exists(hp) and open(hp).read() == h and os.path.exists(p.replace(".json", ".mp4"))):
                todo.append((N, key, p, h, hp))
    print(f"3D: {len(todo)} shots, {sum(x[0] for x in todo)} frames", flush=True); todo.sort(reverse=True)

    def job(x):
        q = subprocess.run(["node", os.path.join(HERE, "web", "render.js"), x[2]], capture_output=True, text=True)
        if q.returncode or "PAGE" in q.stderr:
            raise RuntimeError(x[1] + q.stderr[-1500:])
        open(x[4], "w").write(x[3]); print("  " + q.stdout.strip(), flush=True)
    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(job, todo))


class Clip:
    def __init__(self, path, ss=0.0, size=(W, H), speed=1.0):
        self.fs, self.size, self.last = size[0] * size[1] * 3, size, None
        vf = f"setpts=PTS/{speed},fps=30," if speed != 1 else ""
        self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{ss:.3f}", "-i", path, "-vf", f"{vf}scale={size[0]}:{size[1]}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE, bufsize=self.fs * 2)

    def next(self):
        b = self.p.stdout.read(self.fs)
        if len(b) == self.fs:
            self.last = Image.frombytes("RGB", self.size, b)
        return self.last.copy()


def word_times(n, i):
    a, b, text = TIMINGS[n][i]
    a += LEAD; b += LEAD
    words = text.split(); tot = sum(len(w) + 1 + (3 if w[-1] in ".,!?" else 0) for w in words); out, acc = [], 0
    for w in words:
        s = a + (b - a) * acc / tot; acc += len(w) + 1 + (3 if w[-1] in ".,!?" else 0); out.append((s, a + (b - a) * acc / tot, w))
    return out


_cw = {}


def cap_word(w, size, col):
    """One subtitle word: clean bold letters, thin dark edge, soft shadow. Drawn at 2x for smooth edges."""
    if (w, size, col) not in _cw:
        f = font(size * 2, "cap"); wd = int(f.getlength(w)); p = 48; im = Image.new("RGBA", (wd + 2 * p, size * 3 + 2 * p), (0, 0, 0, 0)); xy = (p, im.height / 2)
        sh = Image.new("L", im.size, 0); ImageDraw.Draw(sh).text((xy[0], xy[1] + 8), w, font=f, fill=255, anchor="lm", stroke_width=12, stroke_fill=255)
        im.paste((0, 0, 0, 255), (0, 0), sh.filter(ImageFilter.GaussianBlur(14)).point(lambda v: int(v * 0.6)))
        ImageDraw.Draw(im).text(xy, w, font=f, fill=col, anchor="lm", stroke_width=7, stroke_fill=(10, 12, 24)); _cw[w, size, col] = im.resize((im.width // 2, im.height // 2), Image.LANCZOS)
    return _cw[w, size, col]


def captions(img, n, t):
    """Clean subtitles: up to 4 words, no box, the spoken word lights up yellow and grows a little."""
    for i, (a, b, text) in enumerate(TIMINGS[n]):
        if not (LEAD + a - 0.05 <= t <= LEAD + b + 0.25):
            continue
        chunks, sent = [], []
        for w in word_times(n, i):                      # never mix two sentences; short even groups
            sent.append(w)
            if w[2][-1] in ".?!" or w[2][-1] == "," and len(sent) >= 2:
                k = -(-len(sent) // 4); q = [len(sent) * j // k for j in range(k + 1)]; chunks += [sent[q[j]:q[j + 1]] for j in range(k)]; sent = []
        if sent:
            chunks.append(sent)
        for c in chunks:
            if c[0][0] - 0.05 <= t < c[-1][1] or (c is chunks[-1] and t >= c[0][0]):
                z = 68; f = font(z * 2, "cap"); words = [w[2] if w[2].endswith("...") else w[2].rstrip(".,:") for w in c]; ws = [f.getlength(w) / 2 for w in words]; g = 22
                x = W / 2 - (sum(ws) + g * (len(ws) - 1)) / 2; y = 972 + 14 * (1 - ease((t - c[0][0] + 0.05) / 0.12))
                last = max([j for j, w in enumerate(c) if t >= w[0]] or [0]); order = []
                for j, (w, wd) in enumerate(zip(words, ws)):
                    order.append((j == last, w, x + wd / 2, c[j][0])); x += wd + g
                for on, w, cx, s0 in sorted(order, key=lambda o: o[0]):
                    k = 1 + 0.05 * ease((t - s0) / 0.09) if on else 1
                    paste_c(img, cap_word(w, z, (255, 214, 40) if on else WHITE), cx, y, k)
                return



# ------------------------------------------------------------------ toy-style graphics
def out_a(t, t1):
    return 1.0 if t1 is None or t1 > 90 else max(0, min(1, (t1 - t) / 0.12))


def big(img, t, t0, text, cx, cy, size=120, col=WHITE, t1=None):
    """Big toy letters that drop in one by one."""
    if t < t0 or (t1 is not None and t >= t1):
        return
    f = font(size, "t"); tot = f.getlength(text); x = cx - tot / 2; a = out_a(t, t1); mid = lambda c: sum(f.getbbox(c, anchor="ls")[1::2]) / 2
    for i, ch in enumerate(text):
        w = f.getlength(ch)
        if ch != " ":
            u = (t - t0 - i * 0.018) / 0.24
            if u > 0:
                paste_c(img, text_img(ch, size, col), x + w / 2 + size * 0.03, cy + mid(ch) - mid("H") - (1 - min(1, u)) ** 2 * 90 + math.sin(t * 3 + i * 0.7) * size * 0.012, max(0.05, ease_back(u)) * (0.7 + 0.3 * a), min(1, u * 3) * a, (1 - min(1, u)) * 18 * (1 if i % 2 else -1))
        x += w


_pill = {}


def pill(text, col, size, icon=None, check=False):
    key = (text, col, size, id(icon) if icon is not True else 1, check)
    if key not in _pill or len(_pill) > 400:
        k = 2; f = font(size * k, "t"); ic = int(size * 1.15) if (icon is not None or check) else 0; w, h = int(f.getlength(text) / k + size * 1.1 + ic * 1.12), int(size * 1.62); e = 9
        im = Image.new("RGBA", ((w + 2 * e) * k, (h + 2 * e + 10) * k), (0, 0, 0, 0)); d = ImageDraw.Draw(im); rr = h * 0.36
        d.rounded_rectangle([0, 10 * k, (w + 2 * e) * k - 1, (h + 2 * e + 10) * k - 1], (rr + e) * k, fill=INK + (255,)); d.rounded_rectangle([0, 0, (w + 2 * e) * k - 1, (h + 2 * e) * k - 1], (rr + e) * k, fill=WHITE + (255,))
        d.rounded_rectangle([e * k, e * k, (w + e) * k, (h + e) * k], rr * k, fill=shade_col(col, 0.86) + (255,)); d.rounded_rectangle([e * k, e * k, (w + e) * k, (h + e - 8) * k], rr * k, fill=tuple(col) + (255,))
        lum = 0.3 * col[0] + 0.59 * col[1] + 0.11 * col[2]; tc = INK if lum > 150 else WHITE; x = (e + size * 0.5) * k; cy = (e + h / 2 - 3) * k
        if check:
            s = size * 0.5 * k; d.ellipse([x, cy - s, x + 2 * s, cy + s], fill=(40, 190, 90), outline=WHITE, width=5 * k // 2); d.line([(x + s * 0.5, cy), (x + s * 0.88, cy + s * 0.4), (x + s * 1.5, cy - s * 0.42)], fill=WHITE, width=int(s * 0.26), joint="curve")
        elif icon is not None:
            c = claude_icon(size * 1.05 * k) if icon is True else icon.resize((int(size * k), int(size * k)), Image.LANCZOS); im.alpha_composite(c, (int(x), int(cy - c.height / 2)))
        d.text((x + ic * 1.12 * k, cy + size * 0.03 * k), text, font=f, fill=tc, anchor="lm"); _pill[key] = im.resize((im.width // k, im.height // k), Image.LANCZOS)
    return _pill[key]


def chip(img, t, t0, text, cx, cy, col=WHITE, size=80, check=False, icon=None, t1=None, static=False):
    if t < t0 or (t1 is not None and t >= t1):
        return
    u = (t - t0) / 0.28; paste_c(img, pill(text, tuple(col), size, icon, check), cx, cy, max(0.05, ease_back(u)), out_a(t, t1) if t1 else 1, math.sin((t - t0) * 16) * 4 * max(0, 1 - (t - t0) / 0.5))


def name_tag(img, t, t0, text, cx, cy, size):
    big(img, t, t0, text, cx, cy, size, WHITE); s = 34 * ease_back((t - t0 - 0.2) / 0.25) if t > t0 + 0.2 else 0; y = cy + size * 0.72 + math.sin(t * 7) * 9
    if s > 2:
        ImageDraw.Draw(img).polygon([(cx - s, y), (cx + s, y), (cx, y + s * 1.1)], fill=GOLD, outline=INK, width=7)


def num(img, t, t0, k, cx, cy, size=190):
    if t < t0:
        return
    S = int(size * 1.5); im = Image.new("RGBA", (S * 2, S * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c = TCOL[[0, 1, 2, 3, 4][k - 1]]
    d.rounded_rectangle([10, 26, S * 2 - 10, S * 2 - 4], 110, fill=INK); d.rounded_rectangle([10, 4, S * 2 - 10, S * 2 - 28], 110, fill=WHITE); d.rounded_rectangle([32, 26, S * 2 - 32, S * 2 - 50], 92, fill=c); d.text((S, S - 6), str(k), font=font(size * 2.1, "t"), fill=WHITE, anchor="mm", stroke_width=12, stroke_fill=INK)
    paste_c(img, im.resize((S, S), Image.LANCZOS), cx, cy, max(0.05, ease_back((t - t0) / 0.2)), 1, -6)


def game_title(img, t, k, text, col, t1):
    if t >= t1:
        return
    num(img, t, 0.35, k, 960, 230, 150); big(img, t, 0.6, text, 960, 480, 210 if len(text) < 9 else 170, WHITE, t1)


def ask(img, t, t0, text, t1, once, fast=False):
    """Prompt bar: the idea is typed and sent to Claude, then a spinning mark while it builds."""
    if t < t0 or t >= t1:
        return
    D = t1 - t0; ty = min(len(text) / (46 if fast else 32), D * 0.62); once(t0, "typing"); once(t0 + ty, "send"); n_ = int(min(len(text), (t - t0) / ty * len(text))); f = font(46, "b"); w = int(max(720, f.getlength(text) + 250)); h = 112
    im = Image.new("RGBA", (w + 20, h + 26), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.rounded_rectangle([0, 14, w + 20, h + 26], 62, fill=INK + (120,)); d.rounded_rectangle([0, 0, w + 20, h + 14], 62, fill=ORG); d.rounded_rectangle([7, 7, w + 13, h + 7], 56, fill=CREAM)
    sent = t > t0 + ty; ic = claude_icon(70, (t - t0) * 260 if sent else 0); im.alpha_composite(ic, (34, 28)); d.text((124, 64), text[:n_] + ("|" if not sent and int(t * 5) % 2 == 0 else ""), font=f, fill=(38, 36, 32), anchor="lm")
    x = w - 44; d.ellipse([x - 36, 28, x + 36, 100], fill=ORG if not sent else (40, 190, 90))
    if sent:
        d.line([(x - 16, 64), (x - 4, 77), (x + 18, 50)], fill=WHITE, width=9, joint="curve")
    else:
        d.polygon([(x - 15, 66), (x, 46), (x + 15, 66)], fill=WHITE); d.rectangle([x - 5, 62, x + 5, 84], fill=WHITE)
    paste_c(img, im, W / 2, 120, max(0.05, ease_back((t - t0) / 0.25)), out_a(t, t1))


def note(img, t, t0, text, cx, cy, col, tx, ty, t1):
    """Label with an arrow to a point."""
    if t < t0 or t >= t1:
        return
    u = ease((t - t0) / 0.25)
    if tx is not None:
        d = ImageDraw.Draw(img); x, y = cx + (tx - cx) * u, cy + 60 + (ty - cy - 60) * u; a = math.atan2(ty - cy - 60, tx - cx)
        for wd, c in ((24, INK), (12, WHITE)):
            d.line([(cx, cy + 40), (x, y)], fill=c, width=wd); d.polygon([(x + math.cos(a) * (34 + wd / 3), y + math.sin(a) * (34 + wd / 3)), (x + math.cos(a + 2.3) * (22 + wd / 2), y + math.sin(a + 2.3) * (22 + wd / 2)), (x + math.cos(a - 2.3) * (22 + wd / 2), y + math.sin(a - 2.3) * (22 + wd / 2))], fill=c)
    chip(img, t, t0, text, cx, cy, col, 84)


def item(img, t, t0, nm, rar, col, price):
    """Shop card."""
    im = Image.new("RGBA", (620, 400), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.rounded_rectangle([0, 14, 619, 399], 54, fill=INK); d.rounded_rectangle([0, 0, 619, 385], 54, fill=WHITE); d.rounded_rectangle([12, 12, 607, 373], 44, fill=(52, 42, 104)); d.rounded_rectangle([12, 12, 607, 110], 44, fill=col); d.rectangle([12, 70, 607, 110], fill=col)
    d.text((310, 62), rar, font=font(60, "t"), fill=INK if sum(col) > 420 else WHITE, anchor="mm"); z = 74
    while font(z, "t").getlength(nm) > 540:
        z -= 2
    d.text((310, 172), nm, font=font(z, "t"), fill=WHITE, anchor="mm"); on = t > t0 + 0.55; c = (63, 200, 106) if on else GOLD; d.rounded_rectangle([90, 238, 530, 342], 40, fill=INK); d.rounded_rectangle([90, 230, 530, 334], 40, fill=c)
    if on:
        d.text((310, 283), "EQUIPPED", font=font(62, "t"), fill=WHITE, anchor="mm")
    else:
        d.ellipse([190, 254, 246, 310], fill=(255, 235, 140), outline=INK, width=5); d.text((270, 283), str(price), font=font(66, "t"), fill=INK, anchor="lm")
    paste_c(img, im, 1480 + 700 * (1 - ease((t - t0) / 0.3)), 520, 1 + 0.05 * max(0, 1 - abs(t - t0 - 0.6) / 0.1))


def hud_box(img, cx, cy, w, h, col=(52, 42, 104)):
    k = 2; im = Image.new("RGBA", (w * k, (h + 10) * k), (0, 0, 0, 0)); d = ImageDraw.Draw(im); r_ = min(60, h * 0.36) * k; d.rounded_rectangle([0, 10 * k, w * k - 1, (h + 10) * k - 1], r_, fill=INK); d.rounded_rectangle([0, 0, w * k - 1, h * k - 1], r_, fill=WHITE); d.rounded_rectangle([8 * k, 8 * k, (w - 8) * k, (h - 8) * k], r_ * 0.86, fill=col); return im.resize((w, h + 10), Image.LANCZOS)


def attempt(img, t, t0, k):
    im = hud_box(img, 0, 0, 560, 130, (226, 60, 82)); d = ImageDraw.Draw(im); d.text((36, 66), "ATTEMPT", font=font(66, "t"), fill=WHITE, anchor="lm"); d.text((524, 66), str(k), font=font(100, "t"), fill=GOLD, anchor="rm", stroke_width=6, stroke_fill=INK); paste_c(img, im, 340, 120, 1 + 0.35 * max(0, 1 - (t - t0) / 0.18), 1, -2)


def money(img, t, t0, v):
    im = hud_box(img, 0, 0, 520, 124, (40, 160, 84)); d = ImageDraw.Draw(im); d.ellipse([24, 26, 96, 98], fill=GOLD, outline=INK, width=5); d.text((60, 63), "$", font=font(54, "t"), fill=INK, anchor="mm"); d.text((492, 64), f"{int(v):,}", font=font(78, "t"), fill=WHITE, anchor="rm"); paste_c(img, im, 1610, 110, max(0.05, ease_back((t - t0) / 0.3)))


def place_hud(img, t, t0, p, lap):
    im = hud_box(img, 0, 0, 330, 190, {1: (240, 170, 20), 2: (120, 130, 170), 3: (190, 110, 50)}.get(p, (52, 42, 104))); d = ImageDraw.Draw(im); d.text((150, 98), str(p), font=font(170, "t"), fill=WHITE, anchor="rm", stroke_width=8, stroke_fill=INK); d.text((160, 66), {1: "ST", 2: "ND", 3: "RD"}.get(p, "TH"), font=font(66, "t"), fill=WHITE, anchor="lm"); d.text((160, 130), "OF 8", font=font(48, "t"), fill=(225, 225, 245), anchor="lm"); paste_c(img, im, 220, 850, 1 + 0.35 * max(0, 1 - (t - t0) / 0.2), 1, -3)
    im = hud_box(img, 0, 0, 330, 110); ImageDraw.Draw(im).text((165, 56), f"LAP {lap}/3", font=font(66, "t"), fill=GOLD if lap == 3 else WHITE, anchor="mm"); paste_c(img, im, 1720, 100)


def timer(img, t, t0, text, col):
    im = hud_box(img, 0, 0, 760, 130); ImageDraw.Draw(im).text((380, 66), text, font=font(72, "t"), fill=col, anchor="mm"); paste_c(img, im, 960, 130, max(0.05, ease_back((t - t0) / 0.3)))


def height(img, t, t0, v, unit="KM"):
    im = hud_box(img, 0, 0, 640, 130); ImageDraw.Draw(im).text((320, 66), f"HEIGHT: {v:,} {unit}", font=font(60, "t"), fill=GOLD, anchor="mm"); paste_c(img, im, 1540, 330 if unit == "KM" else 120, max(0.05, ease_back((t - t0) / 0.25)))


def create_btn(img, t, t0):
    p = t0 + 0.75; k = 0.92 if p < t < p + 0.15 else 1 + 0.02 * math.sin(t * 8); chip(img, t, t0, "+ CREATE", 960, 430, LIME, 170); u = ease((t - t0 - 0.2) / 0.5); cursor(img, 1500 - 360 * u, 860 - 390 * u, p < t < p + 0.15)


def comment(img, t, t0, nm, text, cx, cy):
    if t < t0:
        return
    im = hud_box(img, 0, 0, 800, 128, CREAM); d = ImageDraw.Draw(im); d.ellipse([28, 26, 104, 102], fill=TCOL[len(nm) % 6]); d.text((66, 64), nm[0], font=font(50, "t"), fill=WHITE, anchor="mm"); d.text((126, 42), nm, font=font(28, "b"), fill=(130, 124, 150), anchor="lm"); d.text((126, 84), text, font=font(46, "b"), fill=INK, anchor="lm"); paste_c(img, im, cx + 700 * (1 - ease((t - t0) / 0.3)), cy)


def fixbox(img, t, t0, t2, once):
    im = hud_box(img, 0, 0, 1240, 560, CREAM); d = ImageDraw.Draw(im); s = "claude, please fix this"; k = int(min(len(s), (t - t0 - 0.2) * 22)) if t > t0 + 0.2 else 0; once(t0 + 0.2, "typing"); once(t0 + 1.35, "send"); d.rounded_rectangle([430, 40, 1190, 130], 34, fill=(232, 228, 218)); d.text((470, 85), s[:k], font=font(52, "b"), fill=INK, anchor="lm"); im.alpha_composite(claude_icon(84, (t - t0) * 200 if t < t2 else 0), (44, 160))
    if t > t0 + 1.4:
        d.text((156, 202), "One moment..." if t < t2 else "All fixed!", font=font(52, "b"), fill=ORG, anchor="lm")
    for i, a in enumerate(("Gary stays on the planet", "normal head size", "only ONE Gary")):
        if t > t2 + i * 0.35:
            y = 300 + i * 88; d.ellipse([160, y - 30, 220, y + 30], fill=(40, 190, 90)); d.line([(175, y), (187, y + 13), (206, y - 14)], fill=WHITE, width=9, joint="curve"); d.text((246, y), a, font=font(50, "b"), fill=INK, anchor="lm")
    paste_c(img, im, 960, 460, max(0.05, ease_back((t - t0) / 0.3)))


def goal(img, t, t0, tn, once, y=500):
    """500 likes = part 2: the bar fills up when the number is spoken."""
    if t < t0:
        return
    once(t0, "whip"); once(tn - 0.45, "riser"); once(tn + 0.15, "win"); u = ease((t - tn + 0.6) / 0.75); im = hud_box(img, 0, 0, 1300, 500); d = ImageDraw.Draw(im); im.alpha_composite(thumbs_up(150, WHITE), (80, 56)); d.text((620, 138), f"{int(500 * u)}", font=font(210, "t"), fill=GOLD, anchor="rm", stroke_width=9, stroke_fill=INK); d.text((660, 138), "LIKES", font=font(170, "t"), fill=WHITE, anchor="lm", stroke_width=9, stroke_fill=INK)
    d.rounded_rectangle([70, 262, 1230, 334], 36, fill=INK)
    for i in range(int(20 * u)):
        d.rounded_rectangle([80 + i * 57.2, 271, 80 + i * 57.2 + 51, 325], 14, fill=TCOL[i % 6])
    d.text((650, 412), "= PART 2!" if u >= 1 else "GOAL: 500 LIKES", font=font(120 if u >= 1 else 76, "t"), fill=LIME if u >= 1 else (190, 184, 230), anchor="mm", stroke_width=6, stroke_fill=INK); paste_c(img, im, W / 2, y, max(0.05, ease_back((t - t0) / 0.3)) * (1 + 0.08 * max(0, 1 - abs(t - tn - 0.2) / 0.2)))


_mos = []


def mosaic(t, D):
    """Wall of game tiles made of frames from the rendered shots, slowly pulling back."""
    if not _mos:
        ks = [(6, 2), (7, 6), (8, 2), (9, 2), (12, 4), (13, 5), (11, 3), (4, 3), (8, 5), (9, 4), (5, 2), (6, 10), (7, 8), (3, 5), (12, 7), (9, 5), (13, 8), (8, 6), (7, 2), (10, 3), (4, 5), (6, 0), (11, 6), (13, 3)]; tiles = []
        for n_, i_ in ks:
            c = Clip(clip_path(n_, i_), 0.6, (384, 216)); im = c.next(); c.p.kill(); m = Image.new("L", (384, 216), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, 383, 215], 34, fill=255); q = Image.new("RGB", (420, 252), (44, 34, 92)); q.paste(im, (18, 18), m); tiles.append(q)
        w = Image.new("RGB", (420 * 12, 252 * 12))
        for y in range(12):
            for x in range(12):
                w.paste(tiles[(x * 5 + y * 7) % len(tiles)], (x * 420, y * 252))
        _mos.append(w)
    w = _mos[0]; z = 1.0 + 1.55 * ease(t / D * 1.05); cw, ch = W * z, H * z; cx, cy = w.width / 2 + math.sin(t * 0.6) * 60, w.height / 2
    return w.resize((W, H), Image.BILINEAR, box=(max(0, cx - cw / 2), max(0, cy - ch / 2), min(w.width, cx + cw / 2), min(w.height, cy + ch / 2)))


_bw = {}


def bug_wall(t):
    ks = [((6, 7), 1.6), ((6, 10), 1.2), ((8, 5), 1.0), ((9, 6), 1.0)]; j = int(t / 0.62) % 4; f = int(t * 12)
    if j not in _bw:
        c = Clip(clip_path(*ks[j][0]), ks[j][1]); _bw[j] = c.next(); c.p.kill()
    return glitch(zoom(_bw[j], 1.05 + 0.12 * ((t / 0.62) % 1)), 0.5 + 0.5 * (f % 3 == 0), f)


def chat_bg(t):
    if "c" not in _bw:
        c = Clip(clip_path(13, 0), 1.5); _bw["c"] = blur(c.next(), 8, 2.5, 0.35); c.p.kill()
    return _bw["c"].copy()


exec(open(os.path.join(HERE, "parts.py")).read())


# ======================================================================== compositing
def comp(args):
    n, preview = args
    nf = fr(DUR[n]); sfx, seen = list(SND.get(n, [])), set()

    def once(t, kind):
        k = (round(t, 2), kind)
        if k not in seen:
            seen.add(k); sfx.append((t, kind))
    tag_ = f"{n}"
    ff = None
    pv = set(preview or ())
    if not preview:
        os.makedirs(PARTS, exist_ok=True)
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", os.path.join(PARTS, f"{tag_}.mp4")], stdin=subprocess.PIPE)
    shots = SC[n]; cur, src = None, None

    def open_(q):
        if isinstance(q, R):
            p = clip_path(n, shots.index(q)); return Clip(p), json.load(open(p.replace(".mp4", ".scr.json")))
        return (Clip(clip_path(*q.ref), q.ss, speed=q.speed), None) if isinstance(q, V) else (None, None)
    for f in range(nf):
        t = f / FPS
        s = next((q for q in shots if fr(q.t0) <= f < fr(q.t1)), shots[-1])
        if s is not cur:
            cur = s; src and src[0][0] and src[0][0].p.kill(); src = [open_(s)]
        ims = [c.next() if c else None for c, _ in src]; k = f - fr(s.t0)
        if not preview or f in pv:
            scr = [j[min(k, len(j) - 1)] if j else {} for _, j in src]
            if isinstance(s, B):
                img = s.fn(t)
            else:
                img = ims[0]
                if img.size != (W, H):
                    img = img.resize((W, H), Image.LANCZOS)
            r = OV[n](img, t, scr[0], once); img = r if r is not None else img
            if n in TIMINGS:
                captions(img, n, t)
            if ff:
                ff.stdin.write(img.convert("RGB").tobytes())
            if f in pv:
                img.convert("RGB").resize((960, 540), Image.LANCZOS).save(os.path.join(BUILD, f"prev_{tag_}_{f:04d}.jpg"), quality=88)
    if ff:
        ff.stdin.close(); ff.wait()
    json.dump(sfx, open(os.path.join(BUILD, f"sfx_{tag_}.json"), "w"))
    return n, sfx


def trans_frame(A, B_, u, kind):
    if kind.startswith("whip"):
        s = -1 if kind == "whip_l" else 1
        if u < 0.5:
            v = (u * 2) ** 2; img = mblur(A, 70 * v); off = v * W * 0.45
        else:
            v = (1 - (u - 0.5) * 2) ** 2; img = mblur(B_, 70 * v); off = -v * W * 0.45
        return roll(img, s * off)
    if kind == "zoom":
        img, v = (A, (u * 2) ** 2) if u < 0.5 else (B_, (1 - (u - 0.5) * 2) ** 2); z = 1 + 1.6 * v; fr_ = [zoom(img, z * (1 + 0.06 * j * v)) for j in range(3)]
        return Image.blend(Image.blend(fr_[0], fr_[1], 0.5), fr_[2], 0.33)
    if kind == "glitch":
        out = glitch(A if u < 0.5 else B_, 1 - abs(u - 0.5) * 2, int(u * 100)); return Image.blend(out, Image.new("RGB", (W, H), (255, 255, 255)), 0.5) if 0.42 < u < 0.58 else out
    out = A.copy(); d = ImageDraw.Draw(out)
    if kind == "blocks":           # toy blocks fill the screen, then fall away
        q = 120
        for y in range(9):
            for x in range(16):
                o = (x + (8 - y)) / 24 * 0.42; a = min(1, max(0, (u - o) / 0.2)); b = min(1, max(0, (u - o - 0.3) / 0.26)); bx = (x * q, y * q, x * q + q, y * q + q)
                if b > 0:
                    out.paste(B_.crop(bx), bx[:2])
                k = ease_back(a) if b <= 0 else 1 - b
                if k > 0.02:
                    h_ = q / 2 * min(1.03, k); cx, cy = x * q + q / 2, y * q + q / 2; c = TCOL[(x * 3 + y * 5) % 6]; d.rounded_rectangle([cx - h_, cy - h_, cx + h_, cy + h_], 18 * k, fill=shade_col(c, 0.78)); d.rounded_rectangle([cx - h_, cy - h_, cx + h_, cy + h_ - 9 * k], 18 * k, fill=c); s_ = h_ * 0.5; d.ellipse([cx - s_, cy - s_ - 4, cx + s_, cy + s_ - 4], fill=shade_col(c, 1.13), outline=shade_col(c, 0.86), width=3)
        return out
    m = Image.new("L", (W // 2, H // 2), 0); dm = ImageDraw.Draw(m)
    if kind == "iris":             # coloured rings open onto the next scene
        for j, c in enumerate((TCOL[4], TCOL[2], TCOL[1], WHITE)):
            R_ = 1250 * ease(max(0, u * 1.45 - j * 0.09)); d.ellipse([960 - R_, 540 - R_, 960 + R_, 540 + R_], fill=c) if R_ > 1 else None
        R_ = 625 * ease(max(0, u * 1.45 - 0.4)); dm.ellipse([480 - R_, 270 - R_, 480 + R_, 270 + R_], fill=255)
    else:                          # "door": a doorway grows until we are through
        k = ease(u) ** 1.6 * 9; w_, h_ = 150 * k, 215 * k; d.rounded_rectangle([960 - w_ - 34 * k, 560 - h_ - 34 * k, 960 + w_ + 34 * k, 560 + h_ + 400], 40 * k, fill=TCOL[0]); d.rounded_rectangle([960 - w_ - 12 * k, 560 - h_ - 12 * k, 960 + w_ + 12 * k, 560 + h_ + 400], 30 * k, fill=WHITE); dm.rounded_rectangle([480 - w_ / 2, 280 - h_ / 2, 480 + w_ / 2, 280 + h_ / 2 + 200], 14 * k, fill=255)
    out.paste(B_, (0, 0), m.resize((W, H), Image.BILINEAR)); return out


def assemble(wav, out):
    X = fr(XF); fs = W * H * 3
    enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-maxrate", "2150k", "-bufsize", "4300k", "-pix_fmt", "yuv420p",
                            "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", out], stdin=subprocess.PIPE)
    tail = None
    for k, n in enumerate(SEQ):
        dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", os.path.join(PARTS, f"{n}.mp4"), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE, bufsize=fs * 2)
        nf = fr(DUR[n]); new_tail, last = [], None
        for i in range(nf):
            buf = dec.stdout.read(fs); buf = buf if len(buf) == fs else last; last = buf
            if k > 0 and i < X:
                enc.stdin.write(trans_frame(Image.frombytes("RGB", (W, H), tail[min(i, len(tail) - 1)]), Image.frombytes("RGB", (W, H), buf), (i + 0.5) / X, TRANS[(k - 1) % len(TRANS)]).tobytes())
            elif k < len(SEQ) - 1 and i >= nf - X:
                new_tail.append(buf)
            else:
                enc.stdin.write(buf)
        dec.stdout.close(); dec.wait(); tail = new_tail
    enc.stdin.close(); enc.wait()


def main():
    opt = {a.split("=")[0]: (a.split("=") + [""])[1] for a in sys.argv[1:]}; ns = [int(x) for x in opt["--only"].split(",")] if "--only" in opt else SEQ; os.makedirs(BUILD, exist_ok=True)
    if "--plan" in opt:
        tot = 0; acc = 0
        for n in SEQ:
            c = sum(fr(q.t1) - fr(q.t0) for q in SC[n] if isinstance(q, R)); tot += c; print(n, f"{acc:.1f}  {DUR[n]:.2f}s", c, "3D frames", [round(q.t1 - q.t0, 2) for q in SC[n]]); acc += DUR[n] - XF
        print("total", tot, "frames; video", f"{acc + XF:.1f} s"); return
    if "--still" in opt:                 # three quick frames of every 3D shot
        jobs = [j for n in ns for j in export(n, True)]; jobs.sort(key=lambda j: json.dumps(j["cfg"])); g = [[] for _ in range(4)]
        for j in jobs:
            min(g, key=len).append(j)
        ps = []
        for i, x in enumerate(g):
            p = os.path.join(BUILD, f"still{i}.json"); json.dump(x, open(p, "w")); ps.append(subprocess.Popen(["node", os.path.join(HERE, "web", "still.js"), p]))
        [p.wait() for p in ps]; return
    if "--mix" not in opt:
        if "--no3d" not in opt:
            render3d(ns)
        pv = "--preview" in opt; t0 = time.time(); st = float(opt.get("--preview") or 1); jobs = [(n, [int(fr(DUR[n]) * (j + 0.5) / int(DUR[n] / st)) for j in range(int(DUR[n] / st))] if pv else None) for n in ns]; jobs.sort(key=lambda x: -DUR[x[0]])
        with ProcessPoolExecutor(4) as ex:
            for n, _ in ex.map(comp, jobs):
                print("  part", n, f"{time.time() - t0:.0f}s", flush=True)
        if pv or "--only" in opt and "--join" not in opt:
            return
    from audio import mix_audio
    starts, acc = {}, 0.0
    for n in SEQ:
        starts[n] = acc; acc += DUR[n] - XF
    sfx = {n: [tuple(x) for x in json.load(open(os.path.join(BUILD, f"sfx_{n}.json")))] for n in SEQ}; wav = os.path.join(BUILD, "mix.wav"); mix_audio(SEQ, starts, DUR, sfx, wav, LEAD, TRANS, TRANS_SFX)
    out = os.path.join(HERE, "..", "..", "videos", "my-roblox-game.mp4"); assemble(wav, out); print("done", out, f"{acc + XF:.1f} s")


if __name__ == "__main__":
    main()
