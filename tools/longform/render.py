#!/usr/bin/env python3
"""Render a longform narrated cartoon video from script.txt + per-shot voice wavs.

Usage:
  python render.py script.txt voicedir out.mp4            # full render
  python render.py script.txt voicedir sheet.png --sheet  # contact sheet of all shot plates
"""
import json, math, os, random, subprocess, sys, wave
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from art import *
from scenes import SCENES

W, H, FPS = 1920, 1080, 25
GAP = 0.45


def parse(path):
    shots = []
    for line in open(path, encoding="utf-8"):
        if "|" not in line or line.startswith("#"): continue
        head, text = line.split("|", 1)
        parts = head.split()
        o = {"scene": parts[0]}
        for p in parts[1:]:
            k, v = p.split("=", 1)
            o[k] = v
        o["say"] = text.strip()
        shots.append(o)
    return shots


def plate(o, blink=False):
    D = Dr()
    fy = SCENES[o["scene"]](D, o)
    if fy is not None and o.get("nochar") != "1":
        x = float(o.get("x", 0.5)) * CW
        s = float(o.get("s", 1.0))
        person(D, x, fy, s, o.get("expr", "neutral"), o.get("pose", "idle"), blink=blink,
               flip=o.get("flip") == "1")
        if o.get("scene") == "window" and o.get("night") == "1":
            pass
    return D.final()


CAMS = ["push", "pull", "left", "right", "push", "up"]


def cam_rect(o, u, idx):
    cam = o.get("cam") or CAMS[idx % len(CAMS)]
    e = u * u * (3 - 2 * u)
    base_w, base_h = W, H
    if cam == "push":
        z = 1 + 0.07 * e; cx, cy = CW / 2, CH / 2
    elif cam == "pull":
        z = 1.07 - 0.07 * e; cx, cy = CW / 2, CH / 2
    elif cam == "left":
        z = 1.0; cx, cy = CW / 2 + (CW - W) / 2 * (1 - 2 * e) * 0.9, CH / 2
    elif cam == "right":
        z = 1.0; cx, cy = CW / 2 - (CW - W) / 2 * (1 - 2 * e) * 0.9, CH / 2
    elif cam == "up":
        z = 1.0; cx, cy = CW / 2, CH / 2 + (CH - H) / 2 * (1 - 2 * e) * 0.9
    else:
        z = 1.0; cx, cy = CW / 2, CH / 2
    w, h = base_w / z, base_h / z
    return (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)


# ------------------------------------------------------------------ animated overlays (screen space)
def overlays(fr, o, t, rnd_seed):
    d = ImageDraw.Draw(fr, "RGBA")
    sc = o["scene"]
    if o.get("gulls") == "1" or (sc == "coast" and o.get("fish") == "1"):
        for i in range(6):
            x = (200 + i * 330 + t * (60 + i * 9)) % (W + 200) - 100
            y = 160 + 60 * math.sin(i * 1.7) + 12 * math.sin(t * 2 + i)
            fl = 10 * math.sin(t * 9 + i)
            d.line([(x - 22, y - fl), (x, y), (x + 22, y - fl)], fill=(60, 70, 80), width=4)
    if o.get("dust") == "1" or (sc == "field" and o.get("salt") == "1") or (sc == "seabed" and o.get("salt") == "1"):
        r = random.Random(rnd_seed)
        for i in range(70):
            x0, y0, sp = r.uniform(0, W), r.uniform(0, H), r.uniform(150, 420)
            x = (x0 + t * sp) % W; y = (y0 + 20 * math.sin(t + i)) % H
            d.ellipse([x - 3, y - 2, x + 3, y + 2], fill=(250, 246, 236, 170))
    if o.get("flies") == "1":
        r = random.Random(rnd_seed)
        for i in range(40):
            bx, by = r.uniform(200, W - 200), r.uniform(500, H - 100)
            x = bx + 40 * math.sin(t * 7 + i); y = by + 30 * math.cos(t * 5 + i * 2)
            d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=(30, 30, 30, 230))
    if o.get("rain") == "1":
        r = random.Random(rnd_seed)
        for i in range(160):
            x0, y0 = r.uniform(0, W), r.uniform(0, H)
            y = (y0 + t * 1400) % H; x = (x0 - t * 200) % W
            d.line([(x, y), (x - 6, y + 30)], fill=(200, 220, 240, 180), width=3)
    if o.get("heat") == "1":
        pass


def render_shot(args):
    i, o, dur, outp = args
    if os.path.exists(outp) and os.path.getsize(outp) > 1000:
        return outp
    p_open = plate(o, False)
    p_closed = plate(o, True) if (o.get("nochar") != "1" and o["scene"] not in ("icon", "tv", "calendar", "globe", "map")) else p_open
    badge = badge_img(o["lab"].replace("_", " "), o.get("labc", "green")) if o.get("lab") else None
    n = int(round(dur * FPS))
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-threads", "2", outp]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    rnd = random.Random(i)
    blinks = set()
    t = rnd.uniform(0.8, 2.5)
    while t < dur:
        for k in range(3): blinks.add(int(t * FPS) + k)
        t += rnd.uniform(2.2, 4.5)
    for fi in range(n):
        u = fi / max(1, n - 1)
        src = p_closed if fi in blinks else p_open
        fr = src.resize((W, H), Image.BILINEAR, box=cam_rect(o, u, i))
        overlays(fr, o, fi / FPS, i)
        if badge:
            a = min(1.0, fi / 6)
            fr.paste(badge, (60, H - 150 + int((1 - a) * 40)), badge)
        pr.stdin.write(fr.tobytes())
    pr.stdin.close(); pr.wait()
    return outp


def music(total, sr=22050):
    """Soft ambient pad: slow minor chords, filtered, with gentle swells."""
    t = np.arange(int(total * sr)) / sr
    chords = [(57, 60, 64), (53, 57, 60), (48, 52, 55), (55, 59, 62)]  # Am F C G
    bar = 8.0
    out = np.zeros_like(t)
    for ci in range(int(total / bar) + 1):
        notes = chords[ci % 4]
        t0 = ci * bar
        a, b = int(t0 * sr), min(len(t), int((t0 + bar + 2) * sr))
        if a >= len(t): break
        tt = t[a:b] - t0
        env = np.clip(tt / 2.5, 0, 1) * np.clip((bar + 2 - tt) / 2.5, 0, 1)
        for n in notes + (notes[0] - 12,):
            fq = 440 * 2 ** ((n - 69) / 12)
            out[a:b] += env * (np.sin(2 * np.pi * fq * tt) + 0.3 * np.sin(2 * np.pi * fq * 2.003 * tt)) * 0.12
        # soft arpeggio pluck
        for k in range(8):
            ts = k * 1.0
            fq = 440 * 2 ** ((notes[k % 3] + 12 - 69) / 12)
            s0 = int((t0 + ts) * sr)
            if s0 >= len(t): break
            L = min(int(1.2 * sr), len(t) - s0)
            tk = np.arange(L) / sr
            out[s0:s0 + L] += 0.05 * np.sin(2 * np.pi * fq * tk) * np.exp(-tk * 3.5)
    # lowpass-ish smoothing
    k = np.ones(8) / 8
    out = np.convolve(out, k, mode="same")
    return out / (np.abs(out).max() + 1e-9)


def main():
    script, vdir, out = sys.argv[1:4]
    shots = parse(script)
    if "--sheet" in sys.argv:
        only = [int(a) for a in sys.argv[5:]] if len(sys.argv) > 5 else range(len(shots))
        ims = [plate(shots[i]).resize((480, 270)) for i in only]
        cols = 6
        rows = (len(ims) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * 480, rows * 270), (0, 0, 0))
        for k, im in enumerate(ims):
            sheet.paste(im, ((k % cols) * 480, (k // cols) * 270))
            ImageDraw.Draw(sheet).text(((k % cols) * 480 + 6, (k // cols) * 270 + 4), str(list(only)[k]), fill=(255, 0, 0))
        sheet.save(out)
        return
    durs = json.load(open(os.path.join(vdir, "durations.json")))
    assert len(durs) == len(shots), (len(durs), len(shots))
    seg_dir = os.path.join(vdir, "segs"); os.makedirs(seg_dir, exist_ok=True)
    shot_d = []
    for i, d in enumerate(durs):
        g = GAP + (0.35 if i + 1 < len(shots) and shots[i + 1].get("lab") else 0)
        if i == 0: g += 0.4
        if i == len(durs) - 1: g += 2.0
        shot_d.append(0.25 + d + g)
    # frame-exact durations
    frames = [int(round(x * FPS)) for x in shot_d]
    shot_d = [n / FPS for n in frames]
    jobs = [(i, shots[i], shot_d[i], os.path.join(seg_dir, f"{i:03d}.mp4")) for i in range(len(shots))]
    with Pool(int(os.environ.get("JOBS", 3))) as pool:
        for k, p in enumerate(pool.imap_unordered(render_shot, jobs)):
            print("seg", k + 1, "/", len(jobs), flush=True)
    with open(os.path.join(seg_dir, "list.txt"), "w") as fl:
        for j in jobs: fl.write(f"file '{os.path.abspath(j[3])}'\n")
    # audio
    sr = 22050
    total = sum(shot_d)
    voice = np.zeros(int(total * sr) + sr)
    t = 0.0
    for i, d in enumerate(shot_d):
        with wave.open(os.path.join(vdir, f"{i:03d}.wav")) as w:
            a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float64) / 32768
        s0 = int((t + 0.25 + (0.4 if i == 0 else 0)) * sr)
        voice[s0:s0 + len(a)] += a[:len(voice) - s0]
        t += d
    m = music(len(voice) / sr, sr)
    # duck music under the voice
    env = np.convolve(np.abs(voice), np.ones(sr // 4) / (sr // 4), mode="same")
    duck = 1 - 0.55 * np.clip(env / 0.05, 0, 1)
    mixd = voice * 0.9 + m * 0.11 * duck
    fade = np.ones_like(mixd); n = int(2.0 * sr); fade[-n:] = np.linspace(1, 0, n)
    mixd *= fade
    wav = os.path.join(vdir, "mix.wav")
    with wave.open(wav, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((np.clip(mixd, -1, 1) * 32767).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", os.path.join(seg_dir, "list.txt"), "-i", wav,
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                    "-af", "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000", "-c:a", "aac", "-b:a", "160k", "-ac", "2",
                    "-shortest", out], check=True)
    print("done", out, round(total / 60, 2), "min")


if __name__ == "__main__":
    main()
