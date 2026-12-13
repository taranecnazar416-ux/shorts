#!/usr/bin/env python3
"""Make a 35-45 s vertical horror/mystery Short from a story JSON.

Usage: python make_short.py stories/2026-12-14.json videos/2026-12-14.mp4

Story JSON:
{
  "title": "The phone that wasn't connected",      # YouTube title (also used as hook text)
  "hook": "NEVER ANSWER AFTER MIDNIGHT",           # big text on screen for the first ~2.5 s
  "voice": "am_onyx",                              # optional Kokoro voice
  "sentences": [                                   # spoken one by one; scene = background
    {"text": "My grandmother had one rule...", "scene": "house"},
    ...
  ]
}
Scenes: house, phone, door, window, forest, road, eyes, hallway, moon, stairs, basement, mirror
"""
import json, math, os, subprocess, sys, tempfile, random
import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 30
FONT = os.path.join(HERE, "assets", "InterDisplay-Black.otf")
KOKORO_DIR = os.environ.get("KOKORO_DIR", os.path.join(HERE, "..", ".cache", "kokoro"))
MIN_S, MAX_S = 35.5, 44.5


# ---------------------------------------------------------------- voice
def synth(sentences, voice):
    from kokoro_onnx import Kokoro
    k = Kokoro(os.path.join(KOKORO_DIR, "kokoro-v1.0.onnx"), os.path.join(KOKORO_DIR, "voices-v1.0.bin"))

    def run(speed, gap):
        chunks, times, t = [], [], 0.35
        sr = 24000
        chunks.append(np.zeros(int(sr * 0.35), np.float32))
        for s in sentences:
            a, sr = k.create(s["text"], voice=voice, speed=speed, lang="en-us")
            a = np.asarray(a, np.float32)
            # trim leading/trailing silence for tight caption sync
            nz = np.where(np.abs(a) > 0.01)[0]
            if len(nz): a = a[max(0, nz[0] - 600): nz[-1] + 1200]
            times.append((t, t + len(a) / sr))
            chunks.append(a)
            pause = gap * (1.6 if s["text"].rstrip().endswith(("...", ".\"", "?", "!")) else 1.0)
            chunks.append(np.zeros(int(sr * pause), np.float32))
            t += len(a) / sr + pause
        chunks.append(np.zeros(int(sr * 0.8), np.float32))
        audio = np.concatenate(chunks)
        return audio, sr, times

    speed, gap = 0.92, 0.32
    for _ in range(6):
        audio, sr, times = run(speed, gap)
        dur = len(audio) / sr
        if dur < MIN_S: speed, gap = speed * (dur / MIN_S) ** 0.8, gap * 1.25
        elif dur > MAX_S: speed, gap = speed * (dur / MAX_S) ** 0.9, gap * 0.8
        else: break
        speed = min(max(speed, 0.75), 1.25)
    return audio, sr, times


# ---------------------------------------------------------------- captions
def caption_chunks(sentences, times):
    out = []
    for s, (t0, t1) in zip(sentences, times):
        words = s["text"].split()
        groups, cur = [], []
        for w in words:
            cur.append(w)
            if len(cur) == 3 or w.endswith((".", ",", "?", "!", ":", "...")) and len(cur) >= 2:
                groups.append(cur); cur = []
        if cur: groups.append(cur)
        weights = [sum(len(w) + 2 for w in g) for g in groups]
        tot, acc = sum(weights), t0
        for g, wt in zip(groups, weights):
            d = (t1 - t0) * wt / tot
            out.append((acc, acc + d, " ".join(g).upper()))
            acc += d
    return out


# ---------------------------------------------------------------- scenes
rng = np.random.default_rng(7)


def fog_layer(seed, w=W // 4, h=H // 4):
    r = np.random.default_rng(seed)
    acc = np.zeros((h, w), np.float32)
    for octave, amp in ((8, 1.0), (16, 0.5), (32, 0.25)):
        small = r.random((octave * h // w + 2, octave + 2)).astype(np.float32)
        im = Image.fromarray((small * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
        acc += np.asarray(im, np.float32) / 255 * amp
    acc /= 1.75
    return acc


FOG = [fog_layer(s) for s in range(3)]


def sky(d, top, bottom):
    for y in range(0, H, 4):
        f = y / H
        c = tuple(int(top[i] * (1 - f) + bottom[i] * f) for i in range(3))
        d.rectangle([0, y, W, y + 4], fill=c)


def scene_image(name, seed):
    r = random.Random(seed)
    img = Image.new("RGB", (W, H)); d = ImageDraw.Draw(img)
    glow = Image.new("RGB", (W, H)); g = ImageDraw.Draw(glow)
    blk = (6, 6, 10)
    if name in ("house", "window", "moon", "road", "forest"):
        sky(d, (8, 12, 28), (30, 34, 52))
        mx, my = r.randint(250, 830), r.randint(260, 480)
        g.ellipse([mx - 150, my - 150, mx + 150, my + 150], fill=(90, 95, 120))
        d.ellipse([mx - 95, my - 95, mx + 95, my + 95], fill=(225, 228, 210))
        # ground + trees
        d.rectangle([0, 1450, W, H], fill=blk)
        for i in range(14):
            x = r.randint(-80, W + 80); hgt = r.randint(500, 900); wd = r.randint(120, 220)
            d.polygon([(x, 1460 - hgt), (x - wd, 1470), (x + wd, 1470)], fill=(10, 12, 18))
        if name in ("house", "window"):
            cx = W // 2
            d.rectangle([cx - 300, 980, cx + 300, 1480], fill=blk)
            d.polygon([(cx - 360, 990), (cx, 700), (cx + 360, 990)], fill=blk)
            d.rectangle([cx + 150, 760, cx + 210, 900], fill=blk)
            for wx, wy, lit in ((cx - 200, 1080, True), (cx + 90, 1080, name == "window"), (cx - 55, 1300, False)):
                col = (255, 190, 90) if lit else (25, 25, 35)
                d.rectangle([wx, wy, wx + 110, wy + 140], fill=col)
                if lit: g.rectangle([wx - 60, wy - 60, wx + 170, wy + 200], fill=(150, 90, 30))
                d.line([wx + 55, wy, wx + 55, wy + 140], fill=blk, width=8)
                d.line([wx, wy + 70, wx + 110, wy + 70], fill=blk, width=8)
            if name == "window":  # silhouette in the window
                d.ellipse([cx + 118, 1100, cx + 172, 1158], fill=blk)
                d.rectangle([cx + 112, 1150, cx + 178, 1220], fill=blk)
        if name == "road":
            d.polygon([(W // 2 - 40, 1450), (W // 2 + 40, 1450), (W + 200, H), (-200, H)], fill=(20, 20, 26))
            for k in range(6):
                y0 = 1480 + k * k * 18; d.rectangle([W // 2 - 6 - k * 3, y0, W // 2 + 6 + k * 3, y0 + 20 + k * 8], fill=(120, 110, 70))
    elif name in ("door", "hallway", "stairs", "basement", "mirror", "phone"):
        base = {"basement": (14, 18, 14), "mirror": (16, 14, 22)}.get(name, (22, 16, 14))
        sky(d, tuple(c // 2 for c in base), base)
        d.rectangle([0, 1500, W, H], fill=(10, 8, 8))
        if name in ("door", "hallway"):
            cx = W // 2
            if name == "hallway":
                d.polygon([(0, 0), (cx - 150, 600), (cx - 150, 1250), (0, H)], fill=(12, 10, 10))
                d.polygon([(W, 0), (cx + 150, 600), (cx + 150, 1250), (W, H)], fill=(12, 10, 10))
                dx0, dy0, dx1, dy1 = cx - 110, 700, cx + 110, 1250
            else:
                dx0, dy0, dx1, dy1 = cx - 250, 520, cx + 250, 1500
            d.rectangle([dx0 - 30, dy0 - 30, dx1 + 30, dy1], fill=(40, 28, 22))
            d.rectangle([dx0, dy0, dx1, dy1], fill=(28, 18, 14))
            d.ellipse([dx1 - 70, (dy0 + dy1) // 2 - 18, dx1 - 34, (dy0 + dy1) // 2 + 18], fill=(150, 120, 60))
            d.rectangle([dx0, dy1 - 10, dx1, dy1 + 6], fill=(255, 200, 120))
            g.rectangle([dx0 - 80, dy1 - 60, dx1 + 80, dy1 + 120], fill=(150, 90, 40))
        if name == "stairs":
            for k in range(10):
                y = 1500 - k * 110; x0 = 120 + k * 50
                d.rectangle([x0, y - 110, W - 120 - k * 50, y], fill=(30 + k * 2, 22, 18))
                d.line([x0, y - 110, W - 120 - k * 50, y - 110], fill=(70, 50, 40), width=6)
            d.rectangle([W // 2 - 90, 200, W // 2 + 90, 420], fill=(4, 4, 6))
        if name == "basement":
            d.ellipse([W // 2 - 30, 300, W // 2 + 30, 360], fill=(255, 230, 160))
            g.polygon([(W // 2 - 20, 330), (W // 2 + 20, 330), (W // 2 + 420, 1600), (W // 2 - 420, 1600)], fill=(90, 80, 50))
            d.line([W // 2, 0, W // 2, 300], fill=(10, 10, 10), width=6)
        if name == "mirror":
            d.ellipse([W // 2 - 300, 400, W // 2 + 300, 1300], fill=(70, 60, 40))
            d.ellipse([W // 2 - 270, 430, W // 2 + 270, 1270], fill=(30, 34, 44))
            d.ellipse([W // 2 - 90, 640, W // 2 + 90, 840], fill=(8, 8, 12))
            d.rectangle([W // 2 - 150, 830, W // 2 + 150, 1270], fill=(8, 8, 12))
            for ex in (-35, 35):
                d.ellipse([W // 2 + ex - 10, 720, W // 2 + ex + 10, 736], fill=(240, 240, 255))
        if name == "phone":
            cx = W // 2
            d.rectangle([cx - 240, 900, cx + 240, 1250], fill=(28, 26, 26))  # wall-phone body
            d.rounded_rectangle([cx - 270, 760, cx + 270, 900], 60, fill=(18, 16, 16))  # handset
            for i in range(3):
                for j in range(4):
                    d.ellipse([cx - 120 + i * 90, 960 + j * 70, cx - 70 + i * 90, 1010 + j * 70], fill=(150, 140, 120))
            d.line([cx + 240, 1100, cx + 300, 1400, cx + 200, 1600], fill=(18, 16, 16), width=14)
            g.rectangle([cx - 400, 600, cx + 400, 1400], fill=(70, 40, 30))
    elif name == "eyes":
        sky(d, (2, 2, 4), (8, 6, 10))
        for (ex, ey) in ((W // 2 - 110, 820), (W // 2 + 110, 820)):
            d.ellipse([ex - 60, ey - 26, ex + 60, ey + 26], fill=(235, 220, 160))
            d.ellipse([ex - 14, ey - 24, ex + 14, ey + 24], fill=(10, 4, 4))
            g.ellipse([ex - 160, ey - 120, ex + 160, ey + 120], fill=(110, 60, 20))
    else:
        sky(d, (10, 10, 18), (24, 20, 30))
    glow = glow.filter(ImageFilter.GaussianBlur(90))
    img = Image.fromarray(np.clip(np.asarray(img, np.float32) + np.asarray(glow, np.float32) * 0.9, 0, 255).astype(np.uint8))
    return img


def vignette():
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((x - W / 2) / (W * 0.62)) ** 2 + ((y - H / 2) / (H * 0.6)) ** 2)
    return np.clip(1.15 - r ** 2.2, 0.08, 1)[..., None]


# ---------------------------------------------------------------- text
def draw_text(img, text, y, size, fill=(255, 255, 255), stroke=12, box_w=W - 140, accent=None):
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(FONT, size)
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= box_w: cur = t
        else: lines.append(cur); cur = w
    if cur: lines.append(cur)
    lh = int(size * 1.12)
    y0 = y - lh * len(lines) // 2
    for i, ln in enumerate(lines):
        tw = d.textlength(ln, font=f)
        d.text(((W - tw) / 2, y0 + i * lh), ln, font=f, fill=accent or fill, stroke_width=stroke, stroke_fill=(0, 0, 0))


# ---------------------------------------------------------------- render
def main(story_path, out_path):
    story = json.load(open(story_path))
    sents = story["sentences"]
    audio, sr, times = synth(sents, story.get("voice", "am_onyx"))
    dur = len(audio) / sr
    caps = caption_chunks(sents, times)
    print(f"voice {dur:.1f}s, {len(caps)} caption chunks", flush=True)

    tmp = tempfile.mkdtemp()
    vo = os.path.join(tmp, "vo.wav"); sf.write(vo, audio, sr)

    scenes = [scene_image(s.get("scene", "house"), i) for i, s in enumerate(sents)]
    vig = vignette()
    nframes = int(math.ceil(dur * FPS))
    silent = os.path.join(tmp, "v.mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "23", "-maxrate", "4M", "-bufsize", "8M",
                           "-pix_fmt", "yuv420p", silent], stdin=subprocess.PIPE)
    grain_bank = [rng.normal(0, 4, (H // 2, W // 2, 1)).astype(np.float32) for _ in range(8)]
    for fi in range(nframes):
        t = fi / FPS
        si = max([i for i, (a, b) in enumerate(times) if a <= t + 0.05] or [0])
        s0, s1 = times[si][0], (times[si + 1][0] if si + 1 < len(times) else dur)
        u = min(max((t - s0) / max(s1 - s0, 0.1), 0), 1)
        # slow push-in per scene, alternate direction
        z = 1.0 + 0.10 * u if si % 2 == 0 else 1.10 - 0.10 * u
        base = scenes[si]
        cw, ch = int(W / z), int(H / z)
        ox = (W - cw) // 2 + int(25 * math.sin(si * 1.7) * u)
        oy = (H - ch) // 2
        frame = base.crop((ox, oy, ox + cw, oy + ch)).resize((W, H), Image.BILINEAR)
        a = np.asarray(frame, np.float32)
        # drifting fog
        fog = FOG[si % 3]
        sh = int(t * 6) % fog.shape[1]
        fg = np.roll(fog, sh, axis=1)
        fg = np.asarray(Image.fromarray((fg * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR), np.float32)[..., None] / 255
        a = a * (0.85 + 0.15 * fg) + fg * 28
        # flicker + crossfade from black at scene start
        flick = 1 - 0.06 * (random.Random(fi // 3).random() > 0.85)
        fade = min(1, (t - s0) / 0.25) if t >= s0 else 1
        a = a * 1.15 * vig * flick * (0.35 + 0.65 * fade)
        g = grain_bank[(fi // 2) % 8]
        a += np.repeat(np.repeat(g, 2, 0), 2, 1)
        img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
        # captions
        if t < 2.6 and story.get("hook"):
            draw_text(img, story["hook"].upper(), 420, 96, accent=(255, 60, 50), stroke=10)
        for c0, c1, txt in caps:
            if c0 <= t < c1:
                pop = min(1, (t - c0) / 0.08)
                draw_text(img, txt, 1480, int(104 * (0.9 + 0.1 * pop)), accent=(255, 235, 80) if any(ch in txt for ch in "!?") else None)
                break
        ff.stdin.write(img.tobytes())
    ff.stdin.close(); ff.wait()

    # ambient drone + mix
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", vo,
                    "-f", "lavfi", "-t", f"{dur}", "-i", "sine=frequency=55:sample_rate=48000",
                    "-f", "lavfi", "-t", f"{dur}", "-i", "anoisesrc=color=brown:amplitude=0.5:sample_rate=48000",
                    "-filter_complex",
                    "[2:a]volume=0.05,tremolo=f=0.2:d=0.6[s];[3:a]lowpass=f=300,volume=0.10[n];"
                    "[1:a]aresample=48000,volume=1.6[v];[v][s][n]amix=inputs=3:duration=first:normalize=0,alimiter=limit=0.95[a]",
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
                    "-movflags", "+faststart", out_path], check=True)
    print(f"done {out_path} {dur:.1f}s")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
