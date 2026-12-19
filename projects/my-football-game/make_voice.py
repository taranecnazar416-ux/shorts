#!/usr/bin/env python3
"""Read script.md and render one voiceover file per PART with the free Kokoro voice.

Usage: .venv/bin/python projects/my-football-game/make_voice.py [voice] [speed] [parts...]
  e.g.  ... make_voice.py am_fenrir 1.05          -> all parts
        ... make_voice.py am_puck 1.05 1           -> only part01
Writes voice/partNN.wav (or voice/samples/<voice>_partNN.wav when parts are given).
"""
import json, os, re, sys
import numpy as np, soundfile as sf
from kokoro_onnx import Kokoro

HERE = os.path.dirname(os.path.abspath(__file__))
KDIR = os.path.join(HERE, "..", "..", ".cache", "kokoro")
voice = sys.argv[1] if len(sys.argv) > 1 else "am_fenrir"
speed = float(sys.argv[2]) if len(sys.argv) > 2 else 1.05
only = {int(p) for p in sys.argv[3:]}

parts, cur = {}, None
for line in open(os.path.join(HERE, "script.md"), encoding="utf-8"):
    line = line.strip()
    m = re.match(r"## PART (\d+)", line)
    if m: cur = int(m.group(1)); parts[cur] = []; continue
    if cur is None or not line or line.startswith(("[", "#")) or line.strip(". ") == "": continue
    parts[cur].append(line)

k = Kokoro(os.path.join(KDIR, "kokoro-v1.0.onnx"), os.path.join(KDIR, "voices-v1.0.bin"))
out_dir = os.path.join(HERE, "voice", "samples") if only else os.path.join(HERE, "voice")
os.makedirs(out_dir, exist_ok=True)
total = 0.0
timings = {}
for n, lines in parts.items():
    if only and n not in only: continue
    sr, chunks, t, tl = 24000, [np.zeros(int(24000 * 0.15), np.float32)], 0.15, []
    for text in lines:
        a, sr = k.create(text, voice=voice, speed=speed, lang="en-us")
        a = np.asarray(a, np.float32)
        nz = np.where(np.abs(a) > 0.01)[0]
        if len(nz): a = a[max(0, nz[0] - 600): nz[-1] + 1200]
        gap = 0.45 if text.endswith(("...", "?", "!")) else 0.3
        chunks += [a, np.zeros(int(sr * gap), np.float32)]
        tl.append([round(t, 3), round(t + len(a) / sr, 3), text]); t += len(a) / sr + gap
    audio = np.concatenate(chunks)
    audio *= 0.9 / max(1e-6, np.abs(audio).max())
    name = f"{voice}_part{n:02d}.wav" if only else f"part{n:02d}.wav"
    sf.write(os.path.join(out_dir, name), audio, sr)
    total += len(audio) / sr
    timings[n] = tl
    print(f"{name}: {len(audio)/sr:5.1f} s")
print(f"total {total/60:.1f} min")
if not only:
    json.dump(timings, open(os.path.join(out_dir, "timings.json"), "w"), indent=1)
