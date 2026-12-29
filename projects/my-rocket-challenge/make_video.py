#!/usr/bin/env python3
"""I Gave Claude 10 Minutes, 30 Minutes and 1 Hour To Make Rocket League — puts clips, graphics, subtitles and sound together.
Usage: make_video.py [--only=3,4] [--preview[=per second]] [--join] [--mix]"""
import json, math, os, random, subprocess, sys, time, wave
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from ui import *
from fx import *

FPS, LEAD, XF = 30, 0.45, 0.6
BUILD = os.path.join(HERE, "build"); CLIPS = os.path.join(BUILD, "clips"); CARDS = os.path.join(BUILD, "cards"); VOICE = os.path.join(HERE, "voice"); PARTS = os.path.join(BUILD, "parts")
OUT = os.path.join(HERE, "..", "..", "videos", "my-rocket-challenge.mp4")
TIMINGS = {int(k): v for k, v in json.load(open(os.path.join(VOICE, "timings.json"))).items()}
SEQ = list(range(1, 16))
#        1>2       2>3     3>4     4>5      5>6     6>7      7>8       8>9      9>10    10>11   11>12    12>13   13>14   14>15
TRANS = ["tunnel", "skid", "gear", "car:1", "ball", "car:2", "goal:2", "shift", "skid", "door", "car:3", "duck", "flag", "tunnel"]
TRANS_SFX = {"tunnel": ["tunnel"], "skid": ["skid"], "gear": ["gears"], "car": ["pass"], "ball": ["ballwhoosh", "shatter"], "goal": ["goalboom"], "shift": ["whoosh_dn"], "door": ["door"], "duck": ["duckpass"], "flag": ["flagpass"]}


def wav_dur(p):
    with wave.open(p) as w:
        return w.getnframes() / w.getframerate()


PAD = {1: 0.8, 5: 1.1, 7: 1.1, 8: 1.0, 9: 0.6, 10: 0.7, 11: 0.8, 12: 0.7, 13: 0.9, 14: 1.0, 15: 2.6}
DUR = {n: LEAD + wav_dur(os.path.join(VOICE, f"part{n:02d}.wav")) + PAD.get(n, 0.6) for n in TIMINGS}
DUR = {n: round(d * FPS) / FPS for n, d in DUR.items()}
fr = lambda t: int(round(t * FPS))


WORDS = {int(k): v for k, v in json.load(open(os.path.join(VOICE, "words.json"))).items()}      # exact word times (tools/align.py)


def word_times(n, i):
    return [(a + LEAD, b + LEAD, w) for a, b, w in WORDS[n][i]]


def L(n, i, frac=0.0):
    a, b, _ = TIMINGS[n][i]; return LEAD + a + (b - a) * frac


def W_(n, i, word, k=0):
    """Time when a word is spoken."""
    return [w for w in word_times(n, i) if w[2].lower().strip(".,!?") == word.lower()][k][0]


# ------------------------------------------------------------------ shots on the timeline
class V:
    """A recorded clip. fx(img, t) runs before the graphics."""
    def __init__(self, t0, t1, name, ss=0.0, speed=1.0, cut=None, fx=None):
        self.t0, self.t1, self.ss, self.speed, self.cut, self.fx = t0, t1, ss, speed, cut, fx; self.path = os.path.join(CARDS if name.startswith("k_") else CLIPS, name + ".mp4"); self.name = name


class B:
    """Drawn background: fn(t) -> image."""
    def __init__(self, t0, t1, fn, cut=None):
        self.t0, self.t1, self.fn, self.cut = t0, t1, fn, cut


class M:
    """Several clips at once: fn([images], t) -> image."""
    def __init__(self, t0, t1, clips, fn, cut=None):
        self.t0, self.t1, self.clips, self.fn, self.cut = t0, t1, clips, fn, cut


SC, OV = {}, {}


class Clip:
    def __init__(self, path, ss=0.0, speed=1.0, size=(W, H)):
        self.fs, self.size, self.last = size[0] * size[1] * 3, size, None; vf = f"setpts=PTS/{speed},fps=30," if speed != 1 else ""
        self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-threads", "2", "-ss", f"{ss:.3f}", "-i", path, "-vf", f"{vf}scale={size[0]}:{size[1]}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE, bufsize=self.fs * 2)

    def next(self):
        b = self.p.stdout.read(self.fs)
        if len(b) == self.fs:
            self.last = Image.frombytes("RGB", self.size, b)
        if self.last is None:
            self.last = Image.new("RGB", self.size, (255, 0, 255))
        return self.last.copy()

    def close(self):
        self.p.stdout.close(); self.p.kill(); self.p.wait()


# ------------------------------------------------------------------ subtitles
_cw = {}
CAP_Y = 902


def cap_word(w, size, mode, col=MINT):
    """One subtitle word. mode 0 = white slanted letters with a thin dark edge, 1 = dark letters on a slanted colour chip."""
    key = (w, size, mode, col)
    if key not in _cw:
        k = 2; f = font(size * k, "x"); wd = int(f.getlength(w)); p = 40 * k; h = int(size * 1.9) * k; im = Image.new("RGBA", (wd + 2 * p, h), (0, 0, 0, 0)); x, base = p, h // 2 + int(size * .355 * k); sh = Image.new("L", im.size, 0); d = ImageDraw.Draw(sh)
        if mode:
            y0, y1 = h // 2 - int(size * .60 * k), h // 2 + int(size * .60 * k); s = (y1 - y0) * SK / 2; q = 13 * k; P = [(x - q + s, y0), (x + wd + q + s, y0), (x + wd + q - s, y1), (x - q - s, y1)]; d.polygon([(a, b + 4 * k) for a, b in P], fill=255); im.paste((0, 0, 0, 255), (0, 0), sh.filter(ImageFilter.GaussianBlur(7 * k)).point(lambda v: int(v * .6))); e = ImageDraw.Draw(im); e.polygon(P, fill=col + (255,)); e.polygon([P[0], (P[0][0] + 7 * k, y0), (P[3][0] + 7 * k, y1), P[3]], fill=(255, 255, 255, 255)); e.text((x, base), w, font=f, fill=INK, anchor="ls")
        else: d.text((x, base + 4 * k), w, font=f, fill=255, anchor="ls", stroke_width=5 * k, stroke_fill=255); im.paste((0, 0, 0, 255), (0, 0), sh.filter(ImageFilter.GaussianBlur(6 * k)).point(lambda v: int(v * .72))); ImageDraw.Draw(im).text((x, base), w, font=f, fill=WHITE, anchor="ls", stroke_width=int(3.2 * k), stroke_fill=INK)
        _cw[key] = im.resize((im.width // k, im.height // k), Image.LANCZOS)
    return _cw[key]


CAPCOL = {1: YEL, 2: MINT, 3: YEL, 4: (255, 120, 180), 5: (255, 120, 180), 6: (255, 176, 30), 7: (255, 176, 30), 13: MINT, 14: YEL}


def captions(img, n, t):
    """Up to four slanted words; the spoken word sits on a colour chip that jumps from word to word."""
    for i, (a, b, text) in enumerate(TIMINGS[n]):
        if (n, i) in NOCAP or not (LEAD + a - 0.05 <= t <= LEAD + b + 0.25):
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
                z = 66; f = font(z * 2, "x"); words = [w[2] if w[2].endswith("...") else w[2].rstrip(".,:") for w in c]; ws = [f.getlength(w) / 2 for w in words]; g = 25; x = W / 2 - (sum(ws) + g * (len(ws) - 1)) / 2; u = ease_out((t - c[0][0] + 0.05) / 0.14); last = max([j for j, w in enumerate(c) if t >= w[0]] or [0]); dx = -60 * (1 - u); order = []
                for j, (w, wd) in enumerate(zip(words, ws)):
                    order.append((j == last, w, x + wd / 2, c[j][0])); x += wd + g
                for on, w, cx, s0 in sorted(order, key=lambda o: o[0]):
                    v = ease_out((t - s0) / .1); paste_c(img, cap_word(w, z, on, CAPCOL.get(n, MINT)), cx + dx, CAP_Y - (5 * v if on else 0), 1 + (.09 * (1 - v) + .03 if on else 0), .4 + .6 * u)
                return


exec(open(os.path.join(HERE, "parts.py")).read())        # scenes and graphics of the 14 parts (fills SC and OV)

# ======================================================================== compositing
CF = 8
CUTS = ["slash", "whip_l", "punch", "slats", "drift", "up", "neon", "whip_r", "strip", "down", "photo"]
CUT_SFX = {"whip_l": "cut_whip", "whip_r": "cut_whip", "up": "cut_whip", "down": "cut_whip", "slash": "cut_slash", "slats": "cut_slats", "punch": "cut_punch", "drift": "cut_drift", "photo": "cut_photo", "strip": "cut_whip", "neon": "cut_neon"}


def comp(args):
    n, pv = args; nf = fr(DUR[n]); sfx, seen = [], set(); pv = set(pv or ())

    def once(t, kind):
        k = (round(t, 2), kind)
        if k not in seen:
            seen.add(k); sfx.append((t, kind))
    ff = None
    if not pv:
        os.makedirs(PARTS, exist_ok=True); tmp = os.path.join(PARTS, f"{n}.tmp.mp4")
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "15", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
    shots = SC[n]; cur, src, shown, before = None, [], None, None; op = lambda q: Clip(q.path, q.ss, q.speed)
    for f in range(nf):
        t = f / FPS; s = next((q for q in shots if fr(q.t0) <= f < fr(q.t1)), shots[-1])
        if s is not cur:
            [c.close() for c in src]; cur = s; src = [op(s)] if isinstance(s, V) else [op(q) for q in s.clips] if isinstance(s, M) else []
        ims = [c.next() for c in src]; k = f - fr(s.t0)
        if pv and f not in pv:
            continue
        img = s.fn(t) if isinstance(s, B) else s.fn(ims, t) if isinstance(s, M) else (s.fx(ims[0], t) if s.fx else ims[0]); r = OV[n](img, t, once); img = r if r is not None else img; j = shots.index(s); kind = s.cut or ("none" if j == 0 else CUTS[(j + n * 3) % len(CUTS)])
        if j and k == 0 and kind != "none":
            before = shown; once(t, CUT_SFX.get(kind, "swoosh"))
        if j and k < CF and kind != "none" and before is not None and not pv:
            img = cut_move(before, img.convert("RGB"), (k + 1) / (CF + 1), kind)
        if not pv:
            shown = img.convert("RGB").copy()
        captions(img, n, t)
        if ff:
            ff.stdin.write(img.convert("RGB").tobytes())
        if f in pv:
            img.convert("RGB").resize((960, 540), Image.LANCZOS).save(os.path.join(BUILD, f"prev_{n}_{f:04d}.jpg"), quality=88)
    [c.close() for c in src]
    if ff:
        ff.stdin.close(); ff.wait(); os.replace(tmp, os.path.join(PARTS, f"{n}.mp4")); json.dump(sfx, open(os.path.join(BUILD, f"sfx_{n}.json"), "w"))
    return n, sfx


def assemble(wav, out, size=99.5e6):
    """Joins the parts into a high quality master, then two passes so the file is exactly as big as it may be."""
    X = fr(XF); fs = W * H * 3; dec = lambda n: subprocess.Popen(["ffmpeg", "-v", "error", "-i", os.path.join(PARTS, f"{n}.mp4"), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE, bufsize=fs * 2); master = os.path.join(BUILD, "master.mp4"); total = 0
    enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "12", "-pix_fmt", "yuv420p", master], stdin=subprocess.PIPE); tail = None
    for k, n in enumerate(SEQ):
        d = dec(n); nf = fr(DUR[n]); new, last = [], None
        for i in range(nf):
            buf = d.stdout.read(fs); buf = buf if len(buf) == fs else last; last = buf
            if k > 0 and i < X:
                enc.stdin.write(trans_frame(Image.frombytes("RGB", (W, H), tail[min(i, len(tail) - 1)]), Image.frombytes("RGB", (W, H), buf), (i + 0.5) / X, TRANS[k - 1]).tobytes()); total += 1
            elif k < len(SEQ) - 1 and i >= nf - X:
                new.append(buf)
            else:
                enc.stdin.write(buf); total += 1
        d.stdout.close(); d.wait(); tail = new
    enc.stdin.close(); enc.wait(); print("  master ready", flush=True)
    vb = int(size * 8 / (total / FPS) * 0.993 - 204000); log = os.path.join(BUILD, "pass"); base = ["ffmpeg", "-y", "-loglevel", "error", "-i", master, "-i", wav]; v = ["-map", "0:v", "-c:v", "libx264", "-preset", "fast", "-b:v", str(vb), "-maxrate", "9000k", "-bufsize", "18000k", "-pix_fmt", "yuv420p", "-passlogfile", log]
    subprocess.run(base + v + ["-pass", "1", "-an", "-f", "null", "-"], check=True); print("  pass 1 ready", flush=True)
    subprocess.run(base + v + ["-pass", "2", "-map", "1:a", "-af", "loudnorm=I=-13.9:TP=-2.5:LRA=11,alimiter=limit=0.70:attack=2:release=60:level=disabled", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", "-shortest", out], check=True)


def check(ns):
    """Every clip must be long enough for its shot, and shots must not leave holes."""
    ln = {}
    for n in ns:
        last = 0
        for s in SC[n]:
            if abs(s.t0 - last) > 0.02: print(f"  !! part {n}: hole {last:.2f} -> {s.t0:.2f}")
            last = s.t1
            for q in ([s] if isinstance(s, V) else s.clips if isinstance(s, M) else []):
                if not os.path.exists(q.path): print(f"  !! part {n}: missing {q.name}"); continue
                if q.path not in ln: ln[q.path] = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", q.path], capture_output=True, text=True).stdout)
                e = q.ss + (s.t1 - s.t0) * q.speed
                if e > ln[q.path] + 0.05: print(f"  !! part {n}: {q.name} needs {e:.2f} s, has {ln[q.path]:.2f} (shot {s.t0:.2f}-{s.t1:.2f})")
        if last < DUR[n] - 0.02: print(f"  !! part {n}: last shot ends {last:.2f}, part {DUR[n]:.2f}")


def main():
    opt = {a.split("=")[0]: (a.split("=") + [""])[1] for a in sys.argv[1:]}; ns = [int(x) for x in opt["--only"].split(",")] if "--only" in opt else SEQ; os.makedirs(BUILD, exist_ok=True); check(ns)
    if "--check" in opt:
        print(" ".join(f"{n}:{DUR[n]:.1f}" for n in SEQ), f"total {sum(DUR.values()) - XF * (len(SEQ) - 1):.1f} s"); return
    if "--mix" not in opt:
        pv = "--preview" in opt; per = float(opt.get("--preview") or 1); t0 = time.time()
        jobs = [(n, [int(fr(DUR[n]) * (j + 0.5) / max(1, int(DUR[n] * per))) for j in range(max(1, int(DUR[n] * per)))] if pv else None) for n in ns]; jobs.sort(key=lambda x: -DUR[x[0]])
        with ProcessPoolExecutor(int(opt.get("--jobs") or 4)) as ex:
            for n, _ in ex.map(comp, jobs):
                print("  part", n, f"{time.time() - t0:.0f}s", flush=True)
        if pv or "--only" in opt and "--join" not in opt:
            return
    from audio import mix_audio
    starts, acc = {}, 0.0
    for n in SEQ:
        starts[n] = acc; acc += DUR[n] - XF
    sfx = {n: [tuple(x) for x in json.load(open(os.path.join(BUILD, f"sfx_{n}.json")))] for n in SEQ}; wav = os.path.join(BUILD, "mix.wav"); mix_audio(SEQ, starts, DUR, sfx, wav, LEAD, TRANS, TRANS_SFX, AMB, MUS, SONG, os.path.join(BUILD, "stem") if "--stems" in opt else None); json.dump(starts, open(os.path.join(BUILD, "starts.json"), "w"))
    if "--sound" in opt:
        return
    assemble(wav, OUT); print("done", OUT, f"{acc + XF:.1f} s")


if __name__ == "__main__":
    main()
