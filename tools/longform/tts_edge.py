#!/usr/bin/env python3
"""Narrate a longform script with a Microsoft Edge neural voice (edge-tts, online).

Usage: python tts_edge.py script.txt outdir [voice] [proxy]
Writes outdir/NNN.wav (22.05 kHz mono 16-bit), skipping lines already done, and
outdir/durations.json once every line exists. Needs ffmpeg."""
import asyncio, json, os, re, subprocess, sys, wave
import edge_tts

script, out = sys.argv[1:3]
voice = sys.argv[3] if len(sys.argv) > 3 else "ru-RU-DmitryNeural"
proxy = sys.argv[4] if len(sys.argv) > 4 else None
lines = [l.split("|", 1)[1].strip() for l in open(script, encoding="utf-8") if "|" in l and not l.startswith("#")]
os.makedirs(out, exist_ok=True)


async def one(i, text):
    f = os.path.join(out, f"{i:03d}.wav")
    if os.path.exists(f): return True
    mp3 = f + ".mp3"
    text = text.replace("«", "").replace("»", "")
    try:
        await edge_tts.Communicate(text, voice, proxy=proxy).save(mp3)
    except Exception:
        # the service sometimes drops a whole paragraph; fall back to one request per sentence
        parts = [p for p in re.split(r"(?<=[.!?…])\s+", text) if p]
        try:
            with open(mp3, "wb") as fo:
                for p in parts:
                    async for c in edge_tts.Communicate(p, voice, proxy=proxy).stream():
                        if c["type"] == "audio": fo.write(c["data"])
        except Exception as e:
            print(i, "FAILED", type(e).__name__, flush=True); return False
    # trim leading/trailing silence, resample to 22.05 kHz mono
    af = "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,apad=pad_dur=0.12,areverse"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", mp3, "-af", af, "-ar", "22050", "-ac", "1",
                    "-sample_fmt", "s16", f + ".tmp.wav"], check=True)
    os.replace(f + ".tmp.wav", f); os.remove(mp3)
    with wave.open(f) as w: print(i, round(w.getnframes() / w.getframerate(), 1), "s", flush=True)
    return True


async def main():
    for i, t in enumerate(lines): await one(i, t)

asyncio.run(main())
if all(os.path.exists(os.path.join(out, f"{i:03d}.wav")) for i in range(len(lines))):
    d = []
    for i in range(len(lines)):
        with wave.open(os.path.join(out, f"{i:03d}.wav")) as w: d.append(w.getnframes() / w.getframerate())
    json.dump(d, open(os.path.join(out, "durations.json"), "w"))
    print("total", round(sum(d) / 60, 2), "min")
