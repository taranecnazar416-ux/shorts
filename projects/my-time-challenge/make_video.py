#!/usr/bin/env python3
"""I Gave Claude 10 Minutes, 30 Minutes and 1 Hour to make a block game — puts clips, graphics, subtitles and sound together.
Usage: make_video.py [--only=3,4] [--preview[=per second]] [--join] [--mix]"""
import json, math, os, random, subprocess, sys, time, wave
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from ui import *
from fx import *

FPS, LEAD, XF = 30, 0.45, 0.5
BUILD = os.path.join(HERE, "build"); CLIPS = os.path.join(BUILD, "clips"); CARDS = os.path.join(BUILD, "cards"); VOICE = os.path.join(HERE, "voice"); PARTS = os.path.join(BUILD, "parts")
OUT = os.path.join(HERE, "..", "..", "videos", "my-time-challenge.mp4")
TIMINGS = {int(k): v for k, v in json.load(open(os.path.join(VOICE, "timings.json"))).items()}
SEQ = list(range(1, 15))
#        1>2      2>3        3>4       4>5       5>6      6>7        7>8       8>9     9>10     10>11   11>12     12>13     13>14
TRANS = ["crack", "clock:1", "wall:1", "blocks", "flaps", "portal", "rewind", "zoom", "flaps", "cont", "portal", "blocks", "clock:3"]
TRANS_SFX = {"clock": ["clockwipe"], "flaps": ["flaps"], "blocks": ["blocks_fall"], "crack": ["crack", "shatter"], "wall": ["wall"], "portal": ["portal"], "rewind": ["rewind"], "zoom": ["swoosh_big", "boom"], "cont": []}


def wav_dur(p):
    with wave.open(p) as w:
        return w.getnframes() / w.getframerate()


PAD = {1: 0.75, 5: 1.35, 7: 1.0, 8: 0.9, 9: 0.6, 10: 0.36, 11: 0.8, 12: 1.6, 13: 0.9, 14: 3.4}
DUR = {n: LEAD + wav_dur(os.path.join(VOICE, f"part{n:02d}.wav")) + PAD.get(n, 0.6) for n in TIMINGS}
DUR = {n: round(d * FPS) / FPS for n, d in DUR.items()}
fr = lambda t: int(round(t * FPS))


def word_times(n, i):
    a, b, text = TIMINGS[n][i]; a += LEAD; b += LEAD; words = text.split(); tot = sum(len(w) + 1 + (3 if w[-1] in ".,!?" else 0) for w in words); out, acc = [], 0
    for w in words:
        s = a + (b - a) * acc / tot; acc += len(w) + 1 + (3 if w[-1] in ".,!?" else 0); out.append((s, a + (b - a) * acc / tot, w))
    return out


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


class Alpha:
    """3D block letters with a transparent background; at(t) must be asked with growing t."""
    S = (1280, 720)

    def __init__(self, name):
        self.path = os.path.join(CARDS, name + ".mkv"); self.i, self.p, self.last = -1, None, None

    def at(self, t):
        k = max(0, int(t * FPS)); fs = self.S[0] * self.S[1] * 4
        if self.p is None or k < self.i:
            self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-threads", "2", "-i", self.path, "-f", "rawvideo", "-pix_fmt", "rgba", "-"], stdout=subprocess.PIPE, bufsize=fs); self.i = -1
        while self.i < k:
            b = self.p.stdout.read(fs)
            if len(b) < fs:
                self.i = 10 ** 6; break
            self.i += 1; self.last = b
        im = Image.frombytes("RGBA", self.S, self.last); return im


_al = {}


def word3d(img, name, t, t0, cx=W / 2, cy=H / 2, k=1.0, dur=None, gold=False, edge=0):
    """Block letters fall from the sky and stay; they shrink away at the end of dur."""
    if t < t0 or (dur and t >= t0 + dur):
        return
    if name not in _al:
        _al[name] = Alpha(name)
    im = _al[name].at(t - t0)
    if gold:
        r, g, b, a = im.split(); im = Image.merge("RGBA", (r, ImageChops.lighter(g, r.point(lambda v: int(v * 0.82))), b, a))
    if edge:                                            # dark outline, for bright backgrounds
        bg = Image.new("RGBA", im.size, INK[:3] + (0,)); bg.putalpha(im.getchannel("A").point(lambda v: 255 if v > 90 else 0).filter(ImageFilter.MaxFilter(edge))); bg.alpha_composite(im); im = bg
    out = 0 if not dur else max(0, (t - t0 - dur + 0.16) / 0.16); paste_c(img, im, cx, cy, k * (1 - out))


# ------------------------------------------------------------------ subtitles
_cw = {}
CAP_Y = 884


def cap_word(w, size, col):
    """One subtitle word: clean bold letters, thin dark edge, soft shadow. Drawn at 2x for smooth edges."""
    if (w, size, col) not in _cw:
        f = font(size * 2, "cap"); wd = int(f.getlength(w)); p = 48; im = Image.new("RGBA", (wd + 2 * p, size * 3 + 2 * p), (0, 0, 0, 0)); xy = (p, im.height / 2); sh = Image.new("L", im.size, 0); ImageDraw.Draw(sh).text((xy[0], xy[1] + 8), w, font=f, fill=255, anchor="lm", stroke_width=12, stroke_fill=255)
        im.paste((0, 0, 0, 255), (0, 0), sh.filter(ImageFilter.GaussianBlur(14)).point(lambda v: int(v * 0.62))); ImageDraw.Draw(im).text(xy, w, font=f, fill=col, anchor="lm", stroke_width=7, stroke_fill=(10, 12, 24)); _cw[w, size, col] = im.resize((im.width // 2, im.height // 2), Image.LANCZOS)
    return _cw[w, size, col]


def captions(img, n, t):
    """Up to 4 words, no box, the spoken word lights up yellow and grows a little."""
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
                z = 68; f = font(z * 2, "cap"); words = [w[2] if w[2].endswith("...") else w[2].rstrip(".,:") for w in c]; ws = [f.getlength(w) / 2 for w in words]; g = 22; x = W / 2 - (sum(ws) + g * (len(ws) - 1)) / 2; y = CAP_Y + 14 * (1 - ease((t - c[0][0] + 0.05) / 0.12)); last = max([j for j, w in enumerate(c) if t >= w[0]] or [0]); order = []
                for j, (w, wd) in enumerate(zip(words, ws)):
                    order.append((j == last, w, x + wd / 2, c[j][0])); x += wd + g
                for on, w, cx, s0 in sorted(order, key=lambda o: o[0]):
                    paste_c(img, cap_word(w, z, (255, 214, 40) if on else WHITE), cx, y, 1 + 0.05 * ease((t - s0) / 0.09) if on else 1)
                return


exec(open(os.path.join(HERE, "parts.py")).read())        # scenes and graphics of the 14 parts (fills SC and OV)

# ======================================================================== compositing
CF = 8
CUTS = ["whip_l", "cols", "zoomin", "tile", "punch", "flap", "whip_r", "slice", "pixel", "up", "spin", "down"]
CUT_SFX = {"whip_l": "cut_whip", "whip_r": "cut_whip", "up": "cut_whip", "down": "cut_whip", "cols": "cut_blocks", "tile": "cut_tile", "flap": "cut_flap", "zoomin": "swoosh", "spin": "swoosh", "slice": "cut_slice", "pixel": "cut_pixel", "punch": "cut_punch"}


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
    vb = int(size * 8 / (total / FPS) * 0.993 - 204000); log = os.path.join(BUILD, "pass"); base = ["ffmpeg", "-y", "-loglevel", "error", "-i", master, "-i", wav]; v = ["-map", "0:v", "-c:v", "libx264", "-preset", "slow", "-b:v", str(vb), "-maxrate", "9000k", "-bufsize", "18000k", "-pix_fmt", "yuv420p", "-passlogfile", log]
    subprocess.run(base + v + ["-pass", "1", "-an", "-f", "null", "-"], check=True); print("  pass 1 ready", flush=True)
    subprocess.run(base + v + ["-pass", "2", "-map", "1:a", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", "-shortest", out], check=True)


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
