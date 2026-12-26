#!/usr/bin/env python3
"""Read script.md and render one voiceover file per PART with the free Kokoro voice.

The voice is a blend of two Kokoro styles (sounds less robotic than one), each line gets its own
speed (excited lines faster, dramatic "..." lines slower), and the result goes through a
broadcast-style chain: high-pass, warmth, presence, de-ess, compression, short room reverb.

Usage: .venv/bin/python projects/my-football-game/make_voice.py [voiceA+voiceB] [speed] [parts...]
  e.g.  ... make_voice.py am_fenrir+am_michael 1.0     -> all parts
        ... make_voice.py am_puck 1.05 1               -> only part01, into voice/samples/
"""
import fcntl, json, os, re, sys
import numpy as np, soundfile as sf
from scipy import signal
from kokoro_onnx import Kokoro

HERE = os.path.dirname(os.path.abspath(__file__))
KDIR = os.path.join(HERE, "..", "..", ".cache", "kokoro")
voice = sys.argv[1] if len(sys.argv) > 1 else "am_fenrir+am_michael"
speed = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0
only = {int(p) for p in sys.argv[3:]}
SR = 24000

parts, cur = {}, None
for line in open(os.path.join(HERE, "script.md"), encoding="utf-8"):
    line = line.strip()
    m = re.match(r"## PART (\d+)", line)
    if m: cur = int(m.group(1)); parts[cur] = []; continue
    b = re.match(r"\(beat ([\d.]+)\)", line)              # extra silence so the action can play
    if b and cur: parts[cur].append(float(b.group(1))); continue
    if cur is None or not line or line.startswith(("[", "#")) or line.strip(". ") == "": continue
    parts[cur].append(line)

k = Kokoro(os.path.join(KDIR, "kokoro-v1.0.onnx"), os.path.join(KDIR, "voices-v1.0.bin"))
names = voice.split("+")
style = k.get_voice_style(names[0]) if len(names) == 1 else 0.62 * k.get_voice_style(names[0]) + 0.38 * k.get_voice_style(names[1])


def line_speed(text):
    s = speed
    if text.endswith("!"): s *= 1.07
    if "..." in text: s *= 0.95
    if text.endswith("?"): s *= 1.02
    if len(text) < 25: s *= 0.97          # short punchy lines land harder a bit slower
    return s


def biquad(kind, f, q=0.7, gain_db=0.0):
    A, w = 10 ** (gain_db / 40), 2 * np.pi * f / SR
    al, cw = np.sin(w) / (2 * q), np.cos(w)
    if kind == "hp":
        b = [(1 + cw) / 2, -(1 + cw), (1 + cw) / 2]; a = [1 + al, -2 * cw, 1 - al]
    elif kind == "peak":
        b = [1 + al * A, -2 * cw, 1 - al * A]; a = [1 + al / A, -2 * cw, 1 - al / A]
    elif kind == "lowshelf":
        sq = 2 * np.sqrt(A) * al
        b = [A * ((A + 1) - (A - 1) * cw + sq), 2 * A * ((A - 1) - (A + 1) * cw), A * ((A + 1) - (A - 1) * cw - sq)]
        a = [(A + 1) + (A - 1) * cw + sq, -2 * ((A - 1) + (A + 1) * cw), (A + 1) + (A - 1) * cw - sq]
    return np.array(b) / a[0], np.array(a) / a[0]


def env_follow(x, att, rel):
    ga, gr = np.exp(-1 / (att * SR)), np.exp(-1 / (rel * SR))
    e = np.abs(x)
    # fast vectorised approximation: smooth with release filter, then peak-hold via attack filter
    y = signal.lfilter([1 - gr], [1, -gr], e)
    return np.maximum(y, signal.lfilter([1 - ga], [1, -ga], e))


def process(x):
    for kind, f, q, g in [("hp", 85, 0.7, 0), ("lowshelf", 180, 0.7, 2.0), ("peak", 350, 1.0, -1.5), ("peak", 3200, 0.9, 2.5), ("peak", 6500, 1.2, 1.0)]:
        b, a = biquad(kind, f, q, g); x = signal.lfilter(b, a, x)
    # de-esser: duck the 5-9 kHz band when it gets loud
    bs, as_ = signal.butter(2, [5000 / (SR / 2), 9000 / (SR / 2)], "band")
    ss = signal.lfilter(bs, as_, x)
    se = env_follow(ss, 0.002, 0.05)
    thr = np.percentile(se[se > 1e-4], 90) if np.any(se > 1e-4) else 1
    x = x - ss * np.clip(1 - thr / (se + 1e-9), 0, 0.6)
    # compressor 3:1
    e = env_follow(x, 0.005, 0.12)
    thr = 0.18
    gain = np.where(e > thr, (thr + (e - thr) / 3) / (e + 1e-9), 1.0)
    x = x * gain
    # small room: a few early reflections + short diffuse tail, very dry
    rng = np.random.default_rng(5)
    ir = np.zeros(int(0.35 * SR)); ir[0] = 1
    for d, g in [(0.011, 0.22), (0.017, 0.17), (0.023, 0.13), (0.031, 0.1), (0.043, 0.07)]:
        ir[int(d * SR)] += g
    tail = rng.standard_normal(len(ir)) * np.exp(-np.arange(len(ir)) / (0.07 * SR)) * 0.025
    tail[:int(0.02 * SR)] = 0
    ir += signal.lfilter(*signal.butter(1, 4000 / (SR / 2)), tail)
    x = signal.fftconvolve(x, ir)[:len(x)]
    return x


merge = os.environ.get("MERGE")                       # MERGE=1 with part numbers: replace just those parts of the real voiceover
out_dir = os.path.join(HERE, "voice", "samples") if only and not merge else os.path.join(HERE, "voice")
os.makedirs(out_dir, exist_ok=True)
total, timings = 0.0, {}
for n, lines in parts.items():
    if only and n not in only: continue
    chunks, t, tl = [np.zeros(int(SR * 0.15), np.float32)], 0.15, []
    for text in lines:
        if isinstance(text, float): chunks.append(np.zeros(int(SR * text), np.float32)); t += text; continue
        a, sr = k.create(text, voice=style, speed=line_speed(text), lang="en-us")
        a = np.asarray(a, np.float32)
        nz = np.where(np.abs(a) > 0.01)[0]
        if len(nz): a = a[max(0, nz[0] - 600): nz[-1] + 1200]
        a[:240] *= np.linspace(0, 1, 240); a[-480:] *= np.linspace(1, 0, 480)
        gap = 0.42 if text.endswith(("...", "?", "!")) else 0.28
        chunks += [a, np.zeros(int(SR * gap), np.float32)]
        tl.append([round(t, 3), round(t + len(a) / SR, 3), text]); t += len(a) / SR + gap
    audio = process(np.concatenate(chunks).astype(np.float64))
    audio = (audio * 0.9 / max(1e-6, np.abs(audio).max())).astype(np.float32)
    name = f"{voice}_part{n:02d}.wav" if only and not merge else f"part{n:02d}.wav"
    sf.write(os.path.join(out_dir, name), audio, SR)
    total += len(audio) / SR
    timings[n] = tl
    print(f"{name}: {len(audio)/SR:5.1f} s", flush=True)
    if merge:                                         # save after every part; the lock lets two of these run at the same time
        with open(os.path.join(out_dir, "timings.lock"), "w") as lk:
            fcntl.flock(lk, fcntl.LOCK_EX); tp = os.path.join(out_dir, "timings.json"); old = {int(k): v for k, v in json.load(open(tp)).items()}; old[n] = tl; json.dump(dict(sorted(old.items())), open(tp, "w"), indent=1)
print(f"total {total/60:.1f} min")
if not only and not merge:
    json.dump(timings, open(os.path.join(out_dir, "timings.json"), "w"), indent=1)
