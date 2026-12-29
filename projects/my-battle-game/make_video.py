#!/usr/bin/env python3
"""I Made My Own Fortnite With Claude (LAST ONE DRY, an original cardboard battle royale): renders the 3D shots, draws the overlays, mixes the sound, joins everything.
Usage: make_video.py [--only=3,4] [--no3d] [--preview=<s>] [--still] [--mix] [--join] [--plan]"""
import glob, hashlib, json, math, os, random, subprocess, sys, time, wave
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from ui import *

FPS, LEAD, XF, TOTAL = 30, 0.45, 0.6, 345.0
BUILD = os.path.join(HERE, "build"); B3D = os.path.join(BUILD, "3d"); VOICE = os.path.join(HERE, "voice"); PARTS = os.path.join(BUILD, "parts")
TIMINGS = {int(k): v for k, v in json.load(open(os.path.join(VOICE, "timings.json"))).items()}
SEQ = list(range(1, 16))
TRANS = ["flaps", "tape", "stamp", "splash", "tear", "flaps", "zoom", "splash", "glitch", "tape", "tear", "stamp", "splash", "flaps"]
TRANS_SFX = {"glitch": ["glitch"], "zoom": ["swoosh_big"], "flaps": ["flap", "thump2"], "tape": ["rip", "rip2"], "stamp": ["whoosh", "stamp"], "splash": ["bigsplash"], "tear": ["paper"]}
CUTS = ["punch", "whip_l", "slice", "whip_r", "spin", "drop", "whip_l", "tape1", "punch", "whip_r", "wet"]        # how each cut inside a part moves
CUT_SFX = {"whip_l": "cut_whip", "whip_r": "cut_whip", "slice": "cut_slice", "spin": "cut_whip", "drop": "cut_drop", "tape1": "cut_rip", "wet": "cut_wet"}
TCOL = [(255, 91, 74), (255, 201, 23), (64, 168, 245), (112, 214, 74), (122, 77, 255), (255, 138, 61)]


def wav_dur(p):
    with wave.open(p) as w:
        return w.getnframes() / w.getframerate()


PAD = {1: 0.9, 2: 1.2, 3: 1.2, 4: 1.2, 5: 1.6, 6: 1.3, 7: 1.8, 8: 1.7, 9: 1.7, 10: 1.6, 11: 1.4, 12: 1.6, 13: 2.6, 14: 1.6, 15: 2.8}
_v = {n: LEAD + wav_dur(os.path.join(VOICE, f"part{n:02d}.wav")) for n in TIMINGS}
_k = (TOTAL + XF * (len(SEQ) - 1) - sum(_v.values())) / sum(PAD.values())                 # stretch the pauses so the video is exactly 5:45
DUR = {n: round((_v[n] + PAD[n] * _k) * FPS) / FPS for n in TIMINGS}


def L(n, i, frac=0.0):
    a, b, _ = TIMINGS[n][i]; return LEAD + a + (b - a) * frac


def W2(n, i, word, k=0):
    return [w for w in word_times(n, i) if w[2].lower() == word.lower()][k][0]


def W_(n, i, word, k=0):
    """Time when a word is spoken."""
    return [w for w in word_times(n, i) if w[2].lower().strip(".,!?") == word.lower().strip(".,!?")][k][0]


def slowmo(t, z):
    """Slow motion between z[0] and z[1] at speed z[2]; time runs on normally afterwards."""
    return t if not z or t < z[0] else z[0] + (min(t, z[1]) - z[0]) * z[2] + max(0, t - z[1])


class R:
    """3D shot: world module, shot name, light, parameters."""
    def __init__(self, t0, t1, world, shot, look, p):
        self.slow, self.fx, self.fz = p.pop("slow", None), p.pop("fx", None), p.pop("fz", None); self.t0, self.t1, self.p = t0, t1, p; self.cfg = dict(world=world, look=look, **({"crew": p.pop("crew")} if "crew" in p else {})); self.shot = shot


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
            frames = [dict(base, t=round(slowmo(f / FPS, q.slow), 4), u=round(f / max(1, N - 1), 4)) for f in range(N)]; key = f"{n}_{i:02d}"; p = os.path.join(B3D, key + ".json")
            if stills:
                out.append(dict(cfg=q.cfg, frames=[dict(state=frames[min(N - 1, int(N * k))], out=os.path.join(BUILD, f"st_{key}_{j}.jpg")) for j, k in enumerate((0.12, 0.5, 0.9))])); continue
            s = json.dumps(dict(cfg=q.cfg, frames=frames, mp4=p.replace(".json", ".mp4"), scr=p.replace(".json", ".scr.json")), separators=(",", ":"))
            if not os.path.exists(p) or open(p).read() != s:
                open(p, "w").write(s)
            out.append((N, key, p, q.cfg["world"]))
    return out


def code_hash(world):
    return hashlib.md5(b"".join(open(os.path.join(HERE, "web", f), "rb").read() for f in ("core.js", "kit.js", f"w_{world}.js") + (("land.js",) if world in ("isle", "thumb") else ()))).hexdigest()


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
        k = 2; f = font(size * k, "t"); ic = int(size * 1.15) if (icon is not None or check) else 0; w, h = int(f.getlength(text) / k + size * 1.0 + ic * 1.12), int(size * 1.5); e = 8
        im = Image.new("RGBA", ((w + 2 * e) * k, (h + 2 * e + 12) * k), (0, 0, 0, 0)); d = ImageDraw.Draw(im); rr = h * 0.2
        d.rounded_rectangle([0, 12 * k, (w + 2 * e) * k - 1, (h + 2 * e + 12) * k - 1], (rr + e) * k, fill=INK + (150,)); d.rounded_rectangle([0, 0, (w + 2 * e) * k - 1, (h + 2 * e) * k - 1], (rr + e) * k, fill=WHITE + (255,)); d.rounded_rectangle([e * k, e * k, (w + e) * k, (h + e) * k], rr * k, fill=tuple(col) + (255,))
        lum = 0.3 * col[0] + 0.59 * col[1] + 0.11 * col[2]; tc = INK if lum > 150 else WHITE; x = (e + size * 0.5) * k; cy = (e + h / 2) * k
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


def hud_box(img, cx, cy, w, h, col=(58, 40, 34)):
    k = 2; im = Image.new("RGBA", (w * k, (h + 10) * k), (0, 0, 0, 0)); d = ImageDraw.Draw(im); r_ = min(34, h * 0.24) * k; d.rounded_rectangle([0, 10 * k, w * k - 1, (h + 10) * k - 1], r_, fill=INK + (150,)); d.rounded_rectangle([0, 0, w * k - 1, h * k - 1], r_, fill=WHITE); d.rounded_rectangle([8 * k, 8 * k, (w - 8) * k, (h - 8) * k], r_ * 0.8, fill=col); return im.resize((w, h + 10), Image.LANCZOS)


def comment(img, t, t0, nm, text, cx, cy):
    if t < t0:
        return
    im = hud_box(img, 0, 0, 800, 128, CREAM); d = ImageDraw.Draw(im); d.ellipse([28, 26, 104, 102], fill=TCOL[ord(nm[0]) % 6]); d.text((66, 64), nm[0], font=font(50, "t"), fill=WHITE, anchor="mm"); d.text((126, 42), nm, font=font(28, "b"), fill=(130, 124, 150), anchor="lm"); d.text((126, 84), text, font=font(46, "b"), fill=INK, anchor="lm"); paste_c(img, im, cx + 700 * (1 - ease((t - t0) / 0.3)), cy)


def goal(img, t, t0, tn, once, y=500):
    """500 likes = part 2: the bar fills up when the number is spoken."""
    if t < t0:
        return
    once(t0, "whip"); once(tn - 0.45, "riser"); once(tn + 0.15, "win"); u = ease((t - tn + 0.6) / 0.75); im = hud_box(img, 0, 0, 1300, 500); d = ImageDraw.Draw(im); im.alpha_composite(thumbs_up(150, WHITE), (80, 56)); d.text((620, 138), f"{int(500 * u)}", font=font(210, "t"), fill=GOLD, anchor="rm", stroke_width=9, stroke_fill=INK); d.text((660, 138), "LIKES", font=font(170, "t"), fill=WHITE, anchor="lm", stroke_width=9, stroke_fill=INK)
    d.rounded_rectangle([70, 262, 1230, 334], 36, fill=INK)
    for i in range(int(20 * u)):
        d.rounded_rectangle([80 + i * 57.2, 271, 80 + i * 57.2 + 51, 325], 14, fill=TCOL[i % 6])
    d.text((650, 412), "= PART 2!" if u >= 1 else "GOAL: 500 LIKES", font=font(120 if u >= 1 else 76, "t"), fill=LIME if u >= 1 else (190, 184, 230), anchor="mm", stroke_width=6, stroke_fill=INK); paste_c(img, im, W / 2, y, max(0.05, ease_back((t - t0) / 0.3)) * (1 + 0.08 * max(0, 1 - abs(t - tn - 0.2) / 0.2)))


from fx import *
exec(open(os.path.join(HERE, "parts.py")).read())
_i = 0
for _n in SEQ:                       # every cut inside a part gets a movement, unless the shot chose its own
    for _q in SC[_n][1:]:
        if getattr(_q, "fx", None) is None:
            _q.fx = CUTS[_i % len(CUTS)]; _i += 1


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
    shots = SC[n]; cur, src, prev_img, last_raw = None, None, None, None

    def open_(q):
        if isinstance(q, R):
            p = clip_path(n, shots.index(q)); return Clip(p), json.load(open(p.replace(".mp4", ".scr.json")))
        return (Clip(clip_path(q.ref[0], [getattr(x, "shot", None) for x in SC[q.ref[0]]].index(q.ref[1]) + (q.ref[2] if len(q.ref) > 2 else 0)), q.ss, speed=q.speed), None) if isinstance(q, V) else (None, None)
    for f in range(nf):
        t = f / FPS
        s = next((q for q in shots if fr(q.t0) <= f < fr(q.t1)), shots[-1])
        if s is not cur:
            prev_img = src and last_raw; cur = s; src and src[0][0] and src[0][0].p.kill(); src = [open_(s)]
        fz = getattr(s, "fz", None); hold = bool(fz and fz[0] <= t < fz[1] and src[0][0].last); ims = [(c.last.copy() if hold else c.next()) if c else None for c, _ in src]; k = f - fr(s.t0); last_raw = ims[0] if ims[0] is not None else last_raw
        if not preview or f in pv:
            scr = [j[min(k, len(j) - 1)] if j else {} for _, j in src]
            img = s.fn(t) if isinstance(s, B) else ims[0]; raw = img
            if k < 9 and getattr(s, "fx", None) and prev_img is not None:
                img = cut_move(prev_img, img, (k + 0.5) / 9, s.fx)
            if k == 0 and getattr(s, "fx", None) in CUT_SFX:
                once(t, CUT_SFX[s.fx])
            r = OV[n](img, t, scr[0], once); img = r if r is not None else img
            if n in TIMINGS:
                captions(img, n, t)
            if ff:
                ff.stdin.write(img.convert("RGB").tobytes())
            if f in pv:
                img.convert("RGB").resize((960, 540), Image.LANCZOS).save(os.path.join(BUILD, f"prev_{n:02d}_{f:04d}.jpg"), quality=88)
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
    if kind == "tear":
        return tear(A, B_, ease(u))
    if kind == "splash":
        return splash(A, B_, u)
    if kind == "flaps":
        return flaps(A if u < 0.5 else B_, 1 - abs(u - 0.5) * 2, u)
    if kind == "tape":
        return tapes(A, B_, u)
    return stamp_t(A, B_, u)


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
    out = os.path.join(HERE, "..", "..", "videos", "my-battle-game.mp4"); assemble(wav, out); print("done", out, f"{acc + XF:.1f} s")


if __name__ == "__main__":
    main()
