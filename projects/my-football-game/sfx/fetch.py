#!/usr/bin/env python3
"""Download the CC0 sounds in sounds.txt (two CC0 sets on Hugging Face) and convert them to 44.1 kHz WAV."""
import os, subprocess, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
KIT = "https://huggingface.co/datasets/wyzowl/sfx-kit/resolve/main/sounds/"
BASE = "https://huggingface.co/datasets/flreey/sfxmint-cc0-sound-effects/resolve/main/sample/"
for line in open(os.path.join(HERE, "sounds.txt")):
    line = line.split("#")[0].strip()
    if not line: continue
    name, sid = [s.strip() for s in line.split("=")]
    out = os.path.join(HERE, name + ".wav")
    if os.path.exists(out): continue
    if sid.startswith("kit:"):
        url, ext = KIT + sid[4:] + ".wav", ".src.wav"
    else:
        url, ext = BASE + sid + ".mp3", ".mp3"
    data = urllib.request.urlopen(url).read()
    mp3 = out[:-4] + ext
    open(mp3, "wb").write(data)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", mp3, "-ar", "44100", out], check=True)
    os.remove(mp3)
    print(f"{name:12s} {sid}", flush=True)
