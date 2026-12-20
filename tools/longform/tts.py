#!/usr/bin/env python3
"""Synthesize each shot of a longform script with a Piper voice.
Usage: python tts.py script.txt voice.onnx outdir [length_scale]
Writes outdir/NNN.wav (22.05 kHz mono) and outdir/durations.json."""
import json, os, sys, wave
import numpy as np
from piper import PiperVoice
from piper.config import SynthesisConfig

script, model, out = sys.argv[1:4]
ls = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0
os.makedirs(out, exist_ok=True)
voice = PiperVoice.load(model)
cfg = SynthesisConfig(length_scale=ls, noise_scale=0.6, noise_w_scale=0.8)
lines = [l.split("|", 1)[1].strip() for l in open(script, encoding="utf-8")
         if "|" in l and not l.startswith("#")]
durs = []
for i, text in enumerate(lines):
    f = os.path.join(out, f"{i:03d}.wav")
    if not os.path.exists(f):
        with wave.open(f, "wb") as w:
            voice.synthesize_wav(text.replace("«", "").replace("»", ""), w, syn_config=cfg)
    with wave.open(f) as w:
        durs.append(w.getnframes() / w.getframerate())
    print(i, round(durs[-1], 2), flush=True)
json.dump(durs, open(os.path.join(out, "durations.json"), "w"))
print("total", round(sum(durs) / 60, 2), "min")
