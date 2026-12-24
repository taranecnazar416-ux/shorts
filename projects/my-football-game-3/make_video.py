#!/usr/bin/env python3
"""I Made My Own FC 27 With AI... PART 3 — renders the 3D shots, draws the overlays, mixes the sound, joins everything.
Usage: make_video.py [--only=3,4] [--export] [--no3d] [--preview] [--mix]"""
import hashlib, json, math, os, random, subprocess, sys, time, wave
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from ui import *
from shots3 import *
from phone import *

FPS, LEAD, XF = 30, 0.45, 0.5
BUILD = os.path.join(HERE, "build"); B3D = os.path.join(BUILD, "3d"); VOICE = os.path.join(HERE, "voice"); PARTS = os.path.join(BUILD, "parts")
OLD = os.path.join(HERE, "..", "my-football-game", "build", "3d"); OLD2 = os.path.join(HERE, "..", "my-football-game-2", "build", "3d")
TIMINGS = {int(k): v for k, v in json.load(open(os.path.join(VOICE, "timings.json"))).items()}
CYAN, NAVY = (64, 205, 255), (10, 20, 70)
SEQ = list(range(1, 16))
TRANS = ["ball", "apps", "zoom", "glitch", "slash", "door", "ball", "slash", "glitch", "apps", "zoom", "turn", "off", "ball"]
TRANS_SFX = {"ball": ["swoosh_big", "kick"], "apps": ["swoosh", "ui_pop"], "turn": ["swoosh"], "off": ["glitch"], "door": ["swoosh", "stamp"], "glitch": ["glitch", "boom"], "whip_l": ["swoosh"], "whip_r": ["swoosh"], "whip_u": ["swoosh"], "zoom": ["swoosh_big", "boom"], "slash": ["swoosh", "whip"]}


def wav_dur(p):
    with wave.open(p) as w:
        return w.getnframes() / w.getframerate()


PAD = {1: 0.9, 8: 1.0, 9: 0.9, 10: 1.6, 12: 1.6, 13: 0.15, 14: 0.9, 15: 3.0}
DUR = {n: LEAD + wav_dur(os.path.join(VOICE, f"part{n:02d}.wav")) + PAD.get(n, 0.7) for n in TIMINGS}
DUR = {n: round(d * FPS) / FPS for n, d in DUR.items()}


def L(n, i, frac=0.0):
    a, b, _ = TIMINGS[n][i]
    return LEAD + a + (b - a) * frac


def W_(n, i, word, k=0):
    """Time when a word is spoken."""
    hits = [w for w in word_times(n, i) if w[2].lower().strip(".,!?") == word.lower()]
    return hits[k][0]


# ------------------------------------------------------------------ shots on the timeline
class R:
    """3D shot rendered by the game engine."""
    def __init__(self, t0, t1, style, cast, fn, size=None, step=1, t_in=0.0, cut=None, **cfg):
        self.cut = cut
        self.t0, self.t1, self.style, self.cast, self.fn, self.size, self.t_in, self.cfg = t0, t1, style, cast, fn, size, t_in, cfg


class V:
    """Existing clip (old game or another shot of this video)."""
    def __init__(self, t0, t1, path, ss=0.0, speed=1.0, hold=False, cut=None):
        self.cut = cut
        self.t0, self.t1, self.path, self.ss, self.speed = t0, t1, path, ss, speed


class B:
    """2D background: fn(t) -> image."""
    def __init__(self, t0, t1, fn, cut=None):
        self.cut = cut
        self.t0, self.t1, self.fn = t0, t1, fn


class D2:
    """Two layers combined by fn(a, b, t)."""
    def __init__(self, a, b, fn):
        self.t0, self.t1, self.a, self.b, self.fn = a.t0, a.t1, a, b, fn


SC, OV = {}, {}
fr = lambda t: int(round(t * FPS))


def layers(n):
    out = []
    for i, s in enumerate(SC[n]):
        for j, q in enumerate((s.a, s.b) if isinstance(s, D2) else (s,)):
            if isinstance(q, R):
                q.key = f"{n}_{i:02d}{'ab'[j] if isinstance(s, D2) else ''}"; out.append(q)
    return out


def export(n):
    os.makedirs(B3D, exist_ok=True)
    for q in layers(n):
        frames = []
        warm = q.fn
        for f in range(fr(q.t0), fr(q.t1)):
            frames.append(warm(q.t_in + (f - fr(q.t0)) / FPS))
        cfg = dict(style=q.style, cast=q.cast, **q.cfg)
        if q.size:
            cfg["size"] = q.size
        s = json.dumps(dict(cfg=cfg, frames=frames, mp4=os.path.join(B3D, q.key + ".mp4"), scr=os.path.join(B3D, q.key + ".scr.json")), separators=(",", ":"))
        p = os.path.join(B3D, q.key + ".json")
        if not os.path.exists(p) or open(p).read() != s:
            open(p, "w").write(s)


def code_hash():
    return hashlib.md5(b"".join(open(os.path.join(HERE, "web", f), "rb").read() for f in ("scene.js", "stadium.js", "player.js", "pose.js"))).hexdigest()


def render3d(ns, workers=4):
    ch = code_hash(); todo = []
    for n in ns:
        for q in layers(n):
            j = os.path.join(B3D, q.key + ".json"); h = hashlib.md5(open(j, "rb").read()).hexdigest() + ch
            hp = os.path.join(B3D, q.key + ".hash")
            if not (os.path.exists(hp) and open(hp).read() == h and os.path.exists(os.path.join(B3D, q.key + ".mp4"))):
                todo.append((fr(q.t1) - fr(q.t0), q.key, j, h, hp))
    print(f"3D: {len(todo)} shots, {sum(x[0] for x in todo)} frames", flush=True)
    todo.sort(reverse=True)

    def job(x):
        r = subprocess.run(["node", os.path.join(HERE, "web", "render.js"), x[2]], capture_output=True, text=True)
        if r.returncode or "PAGE" in r.stderr:
            raise RuntimeError(x[1] + r.stderr[-1500:])
        open(x[4], "w").write(x[3]); print("  " + r.stdout.strip(), flush=True)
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


# ------------------------------------------------------------------ captions + shared graphics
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


def title(img, t, t0, text, cy=250, size=120, col=WHITE, dur=1.6, sub=None, cx=W / 2):
    """Slammed slanted title with a sweeping bar under it."""
    if not t0 <= t < t0 + dur:
        return
    u = t - t0; out = max(0, (u - (dur - 0.2)) / 0.2)
    k = 1 + 0.9 * (1 - min(1, u / 0.13)) ** 2
    paste_c(img, text_img(text, size, col), cx - out * 160, cy, k, min(1, u / 0.08) * (1 - out))
    w = font(size, "t").getlength(text) * 0.98 * ease((u - 0.08) / 0.25) * (1 - out)
    if w > 8:
        d = ImageDraw.Draw(img); y = cy + size * 0.66; x0 = cx - font(size, "t").getlength(text) * 0.49
        d.polygon([(x0 + 4, y), (x0 + 4 + w, y), (x0 + w, y + 14), (x0, y + 14)], fill=CYAN if col != CYAN else GOLD)
        if sub and u > 0.2:
            paste_c(img, text_img(sub, int(size * 0.36), GOLD), cx, y + size * 0.42, 1, ease((u - 0.2) / 0.15) * (1 - out))


def scorebug(img, h="TEN", a="SEV", s=(0, 0), tm="12:04", ch=(35, 150, 225), ca=(216, 32, 44), x=50, y=40, flash_=0.0):
    ov = Image.new("RGBA", (560, 80), (0, 0, 0, 0)); d = ImageDraw.Draw(ov); f = font(34, "t")
    P = lambda x0, x1: [(x0 + 14, 0), (x1 + 14, 0), (x1, 64), (x0, 64)]
    d.polygon(P(0, 110), fill=(8, 14, 40, 235)); d.text((62, 33), tm, font=font(28, "t"), fill=WHITE, anchor="mm")
    d.polygon(P(112, 232), fill=ch + (255,)); d.text((180, 33), h, font=f, fill=WHITE, anchor="mm")
    d.polygon(P(234, 344), fill=(255, 255, 255, 255) if flash_ <= 0 else GOLD + (255,)); d.text((296, 33), f"{s[0]}-{s[1]}", font=f, fill=INK, anchor="mm")
    d.polygon(P(346, 466), fill=ca + (255,)); d.text((414, 33), a, font=f, fill=WHITE, anchor="mm")
    img.paste(ov, (x, y), ov)


def pads(img, t, press=()):
    """Little controller buttons in the corner, lit when pressed. press = [(t0, t1, letter)]."""
    ov = Image.new("RGBA", (250, 190), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    for x, y, c, ch in ((125, 40, (90, 220, 110), "Y"), (190, 95, (255, 90, 90), "B"), (125, 150, (90, 170, 255), "A"), (60, 95, (255, 200, 60), "X")):
        on = any(a <= t < b and l == ch for a, b, l in press); r = 32 if on else 28
        d.ellipse([x - r, y - r, x + r, y + r], fill=c + (255,) if on else (8, 14, 40, 190), outline=c + (255,), width=4); d.text((x, y + 1), ch, font=font(28, "t"), fill=INK if on else WHITE, anchor="mm")
    img.paste(ov, (W - 280, H - 250), ov)


def lt(img, t, t0, name, role, dur=1.6, y=790, x=70, col=(31, 95, 232), num=None):
    """Lower third with a player name."""
    if not t0 <= t < t0 + dur:
        return
    u = ease((t - t0) / 0.25) * (1 - ease((t - t0 - dur + 0.2) / 0.2)); w = int(max(font(54, "t").getlength(name), font(28, "t").getlength(role)) + 150)
    ov = Image.new("RGBA", (w + 30, 130), (0, 0, 0, 0)); d = ImageDraw.Draw(ov); d.polygon([(26, 0), (w + 26, 0), (w, 118), (0, 118)], fill=(8, 14, 40, 225)); d.polygon([(26, 0), (112, 0), (86, 118), (0, 118)], fill=col + (255,))
    d.text((56, 60), str(num or 9), font=font(48, "t"), fill=WHITE, anchor="mm"); d.text((124, 42), name, font=font(54, "t"), fill=WHITE, anchor="lm"); d.text((118, 92), role, font=font(28, "t"), fill=CYAN, anchor="lm")
    ov = ov.crop((0, 0, max(1, int((w + 30) * u)), 130)); img.paste(ov, (x, y), ov)


def grad(c0, c1, ang=0.35):
    y, x = np.mgrid[0:H // 8, 0:W // 8]; u = np.clip(y / (H / 8) * (1 - ang) + x / (W / 8) * ang, 0, 1)[..., None]
    return Image.fromarray((np.array(c0) * (1 - u) + np.array(c1) * u).astype(np.uint8)).resize((W, H), Image.BICUBIC)


_bg = {}


def stage(t, c0=(8, 14, 60), c1=(60, 14, 96), key=0):
    """Animated menu background: gradient with drifting slanted light bars."""
    if (c0, c1) not in _bg:
        _bg[(c0, c1)] = grad(c0, c1)
    img = _bg[(c0, c1)].copy(); ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    for k in range(9):
        x = (k * 290 + t * (50 + 14 * (k % 3)) + 70 * k * k) % (W + 900) - 500; w = 60 + 50 * (k % 4); d.polygon([(x + 240, 0), (x + 240 + w, 0), (x + w - 240, H), (x - 240, H)], fill=(255, 255, 255, 7 + 5 * (k % 3)))
    for k in range(46):
        r = random.Random(k); x, y = r.random() * W, (r.random() * H - t * (18 + 40 * r.random())) % H; q = 3 + r.random() * 6; d.rectangle([x, y, x + q, y + q], fill=CYAN + (70,) if k % 3 else GOLD + (90,))
    img.paste(ov, (0, 0), ov)
    return img


def ico(kind, s=200):
    """Flat icons: globe, star, cup, ball, phone, lock, check, build, board."""
    k = 2; S = s * k; im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c = S / 2; w = int(S * 0.055)
    if kind == "globe":
        d.ellipse([w, w, S - w, S - w], outline=WHITE, width=w); d.ellipse([S * .3, w, S * .7, S - w], outline=WHITE, width=w); d.line([w, c, S - w, c], fill=WHITE, width=w); [d.line([S * .14, S * y, S * .86, S * y], fill=WHITE, width=w) for y in (.28, .72)]
    if kind == "star":
        d.polygon([(c + (c * .95 if i % 2 == 0 else c * .42) * math.sin(i * math.pi / 5), c - (c * .95 if i % 2 == 0 else c * .42) * math.cos(i * math.pi / 5)) for i in range(10)], fill=WHITE)
    if kind == "cup":
        d.pieslice([S * .2, -S * .35, S * .8, S * .68], 0, 180, fill=GOLD); d.arc([S * .02, S * .16, S * .36, S * .5], 60, 280, fill=GOLD, width=w); d.arc([S * .64, S * .16, S * .98, S * .5], 260, 120, fill=GOLD, width=w); d.rectangle([S * .45, S * .6, S * .55, S * .82], fill=GOLD); d.rounded_rectangle([S * .28, S * .8, S * .72, S * .94], w, fill=GOLD)
    if kind == "lock":
        d.arc([S * .28, S * .05, S * .72, S * .62], 180, 360, fill=WHITE, width=int(w * 1.6)); d.rounded_rectangle([S * .18, S * .42, S * .82, S * .95], w * 2, fill=GOLD); d.ellipse([c - w * 1.4, S * .6, c + w * 1.4, S * .6 + w * 2.8], fill=INK)
    if kind == "check":
        d.line([(S * .1, S * .55), (S * .4, S * .85), (S * .92, S * .18)], fill=LIME, width=int(S * .16), joint="curve")
    if kind == "build":
        d.polygon([(S * .05, S * .8), (S * .2, S * .35), (S * .8, S * .35), (S * .95, S * .8)], outline=WHITE, width=w); d.ellipse([S * .22, S * .52, S * .78, S * .76], outline=LIME, width=w); d.line([S * .5, S * .02, S * .5, S * .35], fill=WHITE, width=w); d.polygon([(S * .5, S * .02), (S * .78, S * .1), (S * .5, S * .2)], fill=RED)
    if kind == "board":
        d.rounded_rectangle([w, S * .12, S - w, S * .88], w * 2, outline=WHITE, width=w); d.line([(S * .2, S * .7), (S * .4, S * .4), (S * .58, S * .6), (S * .8, S * .28)], fill=LIME, width=w); [d.ellipse([S * x - w * 1.3, S * y - w * 1.3, S * x + w * 1.3, S * y + w * 1.3], fill=RED) for x, y in ((.2, .7), (.58, .6), (.8, .28))]
    if kind == "street":
        d.rectangle([S * .06, S * .2, S * .94, S * .9], outline=WHITE, width=w); [d.line([S * (.06 + .11 * i), S * .2, S * (.06 + .11 * i), S * .9], fill=(255, 255, 255, 120), width=w // 3) for i in range(8)]; [d.line([S * .06, S * (.2 + .1 * i), S * .94, S * (.2 + .1 * i)], fill=(255, 255, 255, 120), width=w // 3) for i in range(7)]; d.ellipse([S * .34, S * .55, S * .66, S * .87], fill=GOLD)
    return im.resize((s, s), Image.LANCZOS)


CARDS = [("ONLINE", "globe", (22, 104, 232)), ("CAREER", "star", (30, 160, 96)), ("WORLD CUP", "cup", (150, 30, 170))]


def promise_card(j, state, w=440, h=560, glow=0.0):
    """state: 0 = locked, 1 = done."""
    name, ic, col = CARDS[j]; im = Image.new("RGBA", (w + 40, h + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([14, 20, w + 26, h + 32], 34, fill=(0, 0, 0, 110)); c = col if state else shade_col(col, 0.42)
    d.rounded_rectangle([8, 8, w + 20, h + 20], 34, fill=c + (255,), outline=(LIME if state else WHITE) + (255,), width=7)
    d.rounded_rectangle([20, 20, w + 8, h * 0.42], 26, fill=shade_col(c, 1.18) + (255,)); i = ico(ic, 210)
    if not state:
        i.putalpha(i.getchannel("A").point(lambda v: int(v * 0.35)))
    im.alpha_composite(i, (int((w + 28) / 2 - 105), 96)); size = 62 if len(name) < 8 else 52
    d.text(((w + 28) / 2, h - 150), name, font=font(size, "t"), fill=WHITE, anchor="mm"); d.text(((w + 28) / 2, h - 88), "PROMISE " + str(j + 1), font=font(30, "t"), fill=CYAN, anchor="mm")
    if not state:
        im.alpha_composite(ico("lock", 150), (int((w + 28) / 2 - 75), 130))
    return im


def board(img, t, done, new=None, tn=0.7, cy=520):
    """The three promise cards; card `new` gets unlocked at tn."""
    for j in range(3):
        st_ = j in done or (j == new and t >= tn); im = promise_card(j, st_); k = ease_back((t - 0.1 - j * 0.08) / 0.3) if new is not None else 1
        if j == new and tn <= t:
            k *= 1 + 0.16 * max(0, 1 - (t - tn) / 0.3)
        paste_c(img, im, W / 2 + (j - 1) * 520, cy, k)
        if st_ and (j != new or t > tn + 0.05):
            paste_c(img, ico("check", 200), W / 2 + (j - 1) * 520 + 150, cy + 210, ease_back((t - tn - 0.05) / 0.25) if j == new else 1)


def rating_card(r, name="VOLTA", col=(120, 78, 40), club="ROVERS", photo=None, w=420, h=580):
    im = Image.new("RGBA", (w + 20, h + 20), (0, 0, 0, 0)); d = ImageDraw.Draw(im); pts = [(10, 40), (w * .5, 10), (w + 10, 40), (w + 10, h * .86), (w * .5 + 5, h + 10), (10, h * .86)]
    d.polygon(pts, fill=col); d.line(pts + [pts[0]], fill=GOLD, width=8, joint="curve"); d.polygon([(26, 52), (w * .5, 24), (w - 6, 52), (w - 6, h * .5), (26, h * .62)], fill=shade_col(col, 1.25))
    if photo is not None:
        im.alpha_composite(photo, (w - photo.width - 2, int(h * .60 - photo.height)))
    d.text((92, 122), str(r), font=font(108, "t"), fill=WHITE, anchor="mm", stroke_width=4, stroke_fill=INK); d.text((92, 196), "ST", font=font(40, "t"), fill=GOLD, anchor="mm"); d.rectangle([40, h * .605, w - 20, h * .61 + 4], fill=GOLD)
    d.text((w / 2 + 10, h * .67), name, font=font(56, "t"), fill=WHITE, anchor="mm"); d.text((w / 2 + 10, h * .745), club, font=font(28, "t"), fill=GOLD, anchor="mm")
    for i, (a, b) in enumerate((("PAC", 6), ("SHO", 2), ("DRI", 4))):
        d.text((90 + i * 130, h * .83), f"{min(99, r + b)}", font=font(38, "t"), fill=WHITE, anchor="mm"); d.text((90 + i * 130, h * .885), a, font=font(20, "t"), fill=GOLD, anchor="mm")
    return im


FLAGS = {"FRANCE": ("v", (0, 38, 150), WHITE, (230, 30, 50)), "ITALY": ("v", (0, 140, 70), WHITE, (205, 33, 42)), "IRELAND": ("v", (22, 155, 98), WHITE, (255, 136, 62)), "BELGIUM": ("v", (15, 15, 15), (250, 224, 66), (237, 41, 57)), "ROMANIA": ("v", (0, 43, 127), (252, 209, 22), (206, 17, 38)), "NIGERIA": ("v", (0, 135, 81), WHITE, (0, 135, 81)), "MALI": ("v", (20, 181, 58), (252, 209, 22), (206, 17, 38)), "PERU": ("v", (217, 16, 35), WHITE, (217, 16, 35)), "GUINEA": ("v", (206, 17, 38), (252, 209, 22), (0, 148, 96)), "IVORY COAST": ("v", (247, 127, 0), WHITE, (0, 158, 96)),
         "GERMANY": ("h", (15, 15, 15), (221, 0, 0), (255, 206, 0)), "NETHERLANDS": ("h", (174, 28, 40), WHITE, (33, 70, 139)), "AUSTRIA": ("h", (237, 41, 57), WHITE, (237, 41, 57)), "HUNGARY": ("h", (206, 41, 57), WHITE, (71, 112, 80)), "BULGARIA": ("h", WHITE, (0, 150, 110), (214, 38, 18)), "ESTONIA": ("h", (0, 114, 206), (15, 15, 15), WHITE), "LITHUANIA": ("h", (253, 185, 19), (0, 106, 68), (193, 39, 45)), "COLOMBIA": ("h", (252, 209, 22), (0, 56, 147), (206, 17, 38)), "POLAND": ("h", WHITE, (220, 20, 60)), "UKRAINE": ("h", (0, 87, 183), (255, 215, 0)), "GABON": ("h", (0, 158, 96), (252, 209, 22), (58, 117, 196)), "ARMENIA": ("h", (217, 0, 18), (0, 51, 160), (242, 168, 0)), "YEMEN": ("h", (206, 17, 38), WHITE, (15, 15, 15)), "INDONESIA": ("h", (206, 17, 38), WHITE),
         "SWEDEN": ("x", (0, 106, 167), (254, 204, 2)), "DENMARK": ("x", (198, 12, 48), WHITE), "FINLAND": ("x", WHITE, (0, 47, 108)), "JAPAN": ("o", WHITE, (188, 0, 45)), "ENGLAND": ("+", WHITE, (206, 17, 36)), "SPAIN": ("h", (198, 11, 30), (255, 196, 0), (255, 196, 0), (198, 11, 30)), "BANGLADESH": ("o", (0, 106, 78), (244, 42, 65)), "PIXELIA": ("p", (31, 95, 232), (53, 200, 255), WHITE)}


def flag(name, w=150, h=100):
    k, *c = FLAGS[name]; im = Image.new("RGBA", (w, h)); d = ImageDraw.Draw(im); d.rectangle([0, 0, w, h], fill=c[0]); n = len(c)
    if k == "v":
        [d.rectangle([w * i / n, 0, w * (i + 1) / n, h], fill=x) for i, x in enumerate(c)]
    if k == "h":
        [d.rectangle([0, h * i / n, w, h * (i + 1) / n], fill=x) for i, x in enumerate(c)]
    if k == "x":
        d.rectangle([w * .3, 0, w * .43, h], fill=c[1]); d.rectangle([0, h * .4, w, h * .6], fill=c[1])
    if k == "+":
        d.rectangle([w * .43, 0, w * .57, h], fill=c[1]); d.rectangle([0, h * .4, w, h * .6], fill=c[1])
    if k == "o":
        r = h * .3; d.ellipse([w / 2 - r, h / 2 - r, w / 2 + r, h / 2 + r], fill=c[1])
    if k == "p":
        q = h / 5; [d.rectangle([i * q, j * q, i * q + q, j * q + q], fill=c[1]) for i in range(9) for j in range(5) if (i * 7 + j * 3) % 5 < j * .9]; d.rectangle([w * .38, h * .3, w * .48, h * .45], fill=c[2]); d.rectangle([w * .54, h * .3, w * .64, h * .45], fill=c[2]); d.rectangle([w * .38, h * .6, w * .64, h * .72], fill=c[2])
    d.rectangle([0, 0, w - 1, h - 1], outline=(255, 255, 255, 255), width=4)
    return im


def pen_board(img, hs, as_, t=0, pop_=None):
    """Penalty dots: lists of 1 / 0 / None."""
    ov = Image.new("RGBA", (760, 170), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    for r, (nm, col, res) in enumerate((("PIXELIA", (31, 95, 232), hs), ("BELGIUM", (216, 32, 44), as_))):
        y = r * 80; d.polygon([(20, y), (300, y), (284, y + 70), (4, y + 70)], fill=col + (255,)); d.text((152, y + 36), nm, font=font(38, "t"), fill=WHITE, anchor="mm"); d.polygon([(304, y), (744, y), (728, y + 70), (288, y + 70)], fill=(8, 14, 40, 225))
        for i in range(5):
            x = 350 + i * 82; v = res[i] if i < len(res) else None; R_ = 24
            d.ellipse([x - R_, y + 35 - R_, x + R_, y + 35 + R_], fill=(70, 80, 120, 255) if v is None else ((60, 210, 90, 255) if v else (235, 50, 60, 255)), outline=WHITE, width=3)
            if v == 0:
                d.line([x - 11, y + 24, x + 11, y + 46], fill=WHITE, width=6); d.line([x + 11, y + 24, x - 11, y + 46], fill=WHITE, width=6)
    img.paste(ov, (W // 2 - 372, 40), ov)


def vhs(img, t):
    """Old-game look."""
    img = ImageEnhance.Color(img).enhance(0.62); a = np.asarray(img).astype(np.int16); a[::4] = a[::4] * 82 // 100; img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 0 + W, 56], fill=(0, 0, 0)); d.rectangle([0, H - 56, W, H], fill=(0, 0, 0)); return img


SB = lambda n, i: os.path.join(B3D, f"{n}_{i:02d}.mp4")
O = lambda k: os.path.join(OLD, k + ".mp4")
exec(open(os.path.join(HERE, "parts.py")).read())


# ======================================================================== compositing
CF = 8
CUTS = ["whip_l", "zoomin", "punch", "slice", "spin", "whip_r", "up", "split"]


def comp(args):
    n, preview = args
    nf = fr(DUR[n]); sfx, seen = [], set()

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
    layers(n); shots = SC[n]; cur, src, shown, before = None, None, None, None

    def open_(q):
        if isinstance(q, R):
            return Clip(os.path.join(B3D, q.key + ".mp4"), size=tuple(q.size or (W, H))), json.load(open(os.path.join(B3D, q.key + ".scr.json")))
        if isinstance(q, V):
            return Clip(q.path, q.ss, speed=q.speed), None
        return None, None
    for f in range(nf):
        t = f / FPS
        s = next((q for q in shots if fr(q.t0) <= f < fr(q.t1)), shots[-1])
        if s is not cur:
            cur = s; src = [open_(q) for q in ((s.a, s.b) if isinstance(s, D2) else (s,))]
        ims = [c.next() if c else None for c, _ in src]; k = f - fr(s.t0)
        if not preview or f in pv:
            scr = [j[min(k, len(j) - 1)] if j else {} for _, j in src]
            if isinstance(s, B):
                img = s.fn(t)
            elif isinstance(s, D2):
                img = s.fn(ims[0], ims[1], t)
            else:
                img = ims[0]
            r = OV[n](img, t, scr[0], once); img = r if r is not None else img
            if img.size != (W, H):
                img = img.resize((W, H), Image.LANCZOS)
            j = shots.index(s); kind = getattr(s, "cut", None) or ("none" if j == 0 else CUTS[(j + (n if isinstance(n, int) else 0) * 2) % len(CUTS)])
            if j and k == 0 and kind != "none":
                before = shown; once(t, "whip" if kind == "punch" else "swoosh")
            if j and k < CF and kind != "none" and before is not None and not preview:
                img = cut_move(before, img.convert("RGB"), (k + 1) / (CF + 1), kind)
            if not preview:
                shown = img.convert("RGB").copy()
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
    r = trans3(A, B_, u, kind)
    if r is not None:
        return r
    if kind.startswith("whip"):
        ax = {"whip_l": (-1, 0), "whip_r": (1, 0), "whip_u": (0, -1)}[kind]; axis = 0 if ax[0] else 1; span = W if axis == 0 else H
        if u < 0.5:
            v = (u * 2) ** 2; img = mblur(A, 70 * v, axis); off = v * span * 0.45
        else:
            v = (1 - (u - 0.5) * 2) ** 2; img = mblur(B_, 70 * v, axis); off = -v * span * 0.45
        return roll(img, ax[0] * off, ax[1] * off)
    if kind == "zoom":
        img, v = (A, (u * 2) ** 2) if u < 0.5 else (B_, (1 - (u - 0.5) * 2) ** 2); z = 1 + 1.6 * v; fr_ = [zoom(img, z * (1 + 0.06 * j * v)) for j in range(3)]
        return Image.blend(Image.blend(fr_[0], fr_[1], 0.5), fr_[2], 0.33)
    if kind == "glitch":
        out = glitch(A if u < 0.5 else B_, 1 - abs(u - 0.5) * 2, int(u * 100))
        return Image.blend(out, Image.new("RGB", (W, H), (255, 255, 255)), 0.5) if 0.42 < u < 0.58 else out
    # "slash": TV wipe, three slanted colour bars sweep across and reveal the next scene
    e = u * u * (3 - 2 * u); out = A.copy(); sk = 260
    edge = lambda off: -sk - 520 + (W + 2 * sk + 1040) * e - off
    P = lambda x0, x1: [(x0 + sk / 2, 0), (x1 + sk / 2, 0), (x1 - sk / 2, H), (x0 - sk / 2, H)]
    m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).polygon(P(-2000, edge(360)), fill=255); out.paste(B_, (0, 0), m); d = ImageDraw.Draw(out)
    d.polygon(P(edge(360), edge(190)), fill=(31, 95, 232)); d.polygon(P(edge(190), edge(70)), fill=CYAN); d.polygon(P(edge(70), edge(0)), fill=WHITE)
    return out


def assemble(wav, out):
    X = fr(XF); fs = W * H * 3
    enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-maxrate", "2700k", "-bufsize", "5400k", "-pix_fmt", "yuv420p",
                            "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", "-shortest", out], stdin=subprocess.PIPE)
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
    opt = {a.split("=")[0]: (a.split("=") + [""])[1] for a in sys.argv[1:]}
    ns = [int(x) if x.isdigit() else x for x in opt["--only"].split(",")] if "--only" in opt else SEQ
    os.makedirs(BUILD, exist_ok=True)
    if "--plan" in opt:
        tot = 0
        for n in SEQ:
            c = sum(fr(q.t1) - fr(q.t0) for q in layers(n)); tot += c; print(n, f"{DUR[n]:.2f}s", c, "3D frames")
        print("total", tot, "frames; video", f"{sum(DUR[n] for n in SEQ) - XF * (len(SEQ) - 1):.1f} s"); return
    if "--mix" not in opt:
        with ProcessPoolExecutor(4) as ex:
            list(ex.map(export, ns))
        if "--export" in opt:
            return
        if "--no3d" not in opt:
            render3d(ns)
        pv = "--preview" in opt; t0 = time.time()
        jobs = [(n, [int(fr(DUR[n]) * (j + 0.5) / int(DUR[n] / float(opt["--preview"] or 1))) for j in range(int(DUR[n] / float(opt["--preview"] or 1)))] if pv else None) for n in ns]
        jobs.sort(key=lambda x: -DUR[x[0]])
        with ProcessPoolExecutor(4) as ex:
            for n, _ in ex.map(comp, jobs):
                print("  part", n, f"{time.time() - t0:.0f}s", flush=True)
        if pv or "--only" in opt and "--join" not in opt:
            return
    from audio import mix_audio
    starts, acc = {}, 0.0
    for n in SEQ:
        starts[n] = acc; acc += DUR[n] - XF
    sfx = {n: [tuple(x) for x in json.load(open(os.path.join(BUILD, f"sfx_{n}.json")))] for n in SEQ}
    wav = os.path.join(BUILD, "mix.wav"); mix_audio(SEQ, starts, DUR, sfx, wav, LEAD, TRANS, TRANS_SFX)
    out = os.path.join(HERE, "..", "..", "videos", "my-football-game-part3.mp4"); assemble(wav, out); print("done", out, f"{acc + XF:.1f} s")


if __name__ == "__main__":
    main()
