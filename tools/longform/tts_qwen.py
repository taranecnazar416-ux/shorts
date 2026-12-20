#!/usr/bin/env python3
"""Narrate a longform script with Qwen3-TTS (Apache-2.0), cloning one reference voice so
every line sounds the same. The reference clip is made once with the VoiceDesign model.

Usage: python tts_qwen.py script.txt BASE_MODEL_DIR ref.wav "ref transcript" outdir [shard nshards threads]
Writes outdir/NNN.wav (22.05 kHz mono 16-bit) and, when all exist, outdir/durations.json."""
import json, os, sys, time, wave
import numpy as np, torch

script, model_dir, ref_wav, ref_text, out = sys.argv[1:6]
shard, nsh, thr = (int(a) for a in (sys.argv[6:9] if len(sys.argv) > 8 else (0, 1, 4)))
torch.set_num_threads(thr)
torch.manual_seed(1234)
from qwen_tts import Qwen3TTSModel
import soundfile as sf

lines = [l.split("|", 1)[1].strip() for l in open(script, encoding="utf-8") if "|" in l and not l.startswith("#")]
os.makedirs(out, exist_ok=True)
m = Qwen3TTSModel.from_pretrained(model_dir, device_map="cpu", dtype=torch.float32)
a, sr = sf.read(ref_wav, dtype="float32")
prompt = m.create_voice_clone_prompt(ref_audio=(a, sr), ref_text=ref_text)
for i, text in enumerate(lines):
    if i % nsh != shard: continue
    f = os.path.join(out, f"{i:03d}.wav")
    if os.path.exists(f): continue
    t = time.time()
    wavs, osr = m.generate_voice_clone(text=text.replace("«", "").replace("»", ""), language="Russian", voice_clone_prompt=prompt)
    y = np.asarray(wavs[0], np.float64)
    nz = np.where(np.abs(y) > 0.01)[0]
    if len(nz): y = y[max(0, nz[0] - int(0.03 * osr)): nz[-1] + int(0.15 * osr)]
    n = int(len(y) * 22050 / osr)
    y = np.interp(np.linspace(0, len(y) - 1, n), np.arange(len(y)), y)
    tmp = f + ".tmp"
    with wave.open(tmp, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(22050)
        w.writeframes((np.clip(y, -1, 1) * 32767).astype(np.int16).tobytes())
    os.replace(tmp, f)
    print(i, round(n / 22050, 1), "s in", round(time.time() - t, 1), "s", flush=True)
if all(os.path.exists(os.path.join(out, f"{i:03d}.wav")) for i in range(len(lines))):
    d = []
    for i in range(len(lines)):
        with wave.open(os.path.join(out, f"{i:03d}.wav")) as w: d.append(w.getnframes() / w.getframerate())
    json.dump(d, open(os.path.join(out, "durations.json"), "w"))
    print("total", round(sum(d) / 60, 2), "min")
