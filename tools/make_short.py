#!/usr/bin/env python3
"""Render a 35-45 s vertical 2D cartoon story Short from a story JSON.

Usage: .venv/bin/python tools/make_short.py stories/2026-12-14.json videos/2026-12-14.mp4

Story JSON:
{
  "title": "...", "hook": "BIG RED TEXT FOR FIRST 2.5 S", "voice": "am_onyx",
  "sentences": [
    {"text": "...", "scene": "kitchen", "night": true,
     "cast": [{"who": "kid", "x": 0.35, "expr": "scared", "action": "phone", "face": 1},
              {"who": "grandma", "x": 0.7, "expr": "neutral"}],
     "talk": "grandma",          # optional: whose mouth moves with the voice
     "cam": "push",              # push | pull | pan_left | pan_right | rise | orbit   (camera always moves)
     "focus": 0,                 # optional: index in cast the camera pushes toward
     "shake": false, "flicker": false}
  ]
}
scenes : kitchen living hallway bedroom yard forest street basement
who    : kid girl grandma grandpa mom dad man woman ghost shadow
expr   : neutral happy scared shocked sad angry suspicious
action : idle phone point hands_up wave walk hold_head knock cover_mouth
"""
import json, math, os, random, subprocess, sys, tempfile
import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 30
FONT = os.path.join(HERE, "assets", "InterDisplay-Black.otf")
KOKORO_DIR = os.environ.get("KOKORO_DIR", os.path.join(HERE, "..", ".cache", "kokoro"))
MIN_S, MAX_S = 35.5, 44.5
CW, CH = 1500, 2667          # scene canvas (camera looks at part of it)
FLOOR = int(CH * 0.80)       # where feet stand
SS = 2                       # supersampling for smooth edges


# ================================================================ voice
def synth(sentences, voice):
    from kokoro_onnx import Kokoro
    k = Kokoro(os.path.join(KOKORO_DIR, "kokoro-v1.0.onnx"), os.path.join(KOKORO_DIR, "voices-v1.0.bin"))

    def run(speed, gap):
        sr = 24000
        chunks, times, t = [np.zeros(int(sr * 0.3), np.float32)], [], 0.3
        for s in sentences:
            a, sr = k.create(s["text"], voice=voice, speed=speed, lang="en-us")
            a = np.asarray(a, np.float32)
            nz = np.where(np.abs(a) > 0.01)[0]
            if len(nz): a = a[max(0, nz[0] - 600): nz[-1] + 1200]
            times.append((t, t + len(a) / sr)); chunks.append(a)
            pause = gap * (1.6 if s["text"].rstrip().endswith(("...", "?", "!")) else 1.0)
            chunks.append(np.zeros(int(sr * pause), np.float32))
            t += len(a) / sr + pause
        chunks.append(np.zeros(int(sr * 0.8), np.float32))
        return np.concatenate(chunks), sr, times

    speed, gap = 0.95, 0.30
    for _ in range(6):
        audio, sr, times = run(speed, gap)
        dur = len(audio) / sr
        if dur < MIN_S: speed, gap = speed * (dur / MIN_S) ** 0.8, gap * 1.25
        elif dur > MAX_S: speed, gap = speed * (dur / MAX_S) ** 0.9, gap * 0.8
        else: break
        speed = min(max(speed, 0.75), 1.25)
    return audio, sr, times


def caption_chunks(sentences, times):
    out = []
    for s, (t0, t1) in zip(sentences, times):
        groups, cur = [], []
        for w in s["text"].split():
            cur.append(w)
            if len(cur) == 3 or (w.endswith((".", ",", "?", "!", ":")) and len(cur) >= 2):
                groups.append(cur); cur = []
        if cur: groups.append(cur)
        weights = [sum(len(w) + 2 for w in g) for g in groups]
        acc = t0
        for g, wt in zip(groups, weights):
            d = (t1 - t0) * wt / sum(weights)
            out.append((acc, acc + d, " ".join(g).upper())); acc += d
    return out


# ================================================================ helpers
def lerp(a, b, f): return a + (b - a) * f
def ease(u): return u * u * (3 - 2 * u)
def mix(c1, c2, f): return tuple(int(lerp(a, b, f)) for a, b in zip(c1, c2))


def radial_glow(size, color, strength=1.0):
    w, h = size
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.sqrt(((x - w / 2) / (w / 2)) ** 2 + ((y - h / 2) / (h / 2)) ** 2)
    a = np.clip(1 - r, 0, 1) ** 1.8 * strength
    return a[..., None] * np.array(color, np.float32)[None, None, :]


# ================================================================ scenes (drawn once per sentence)
PAL_DAY = dict(wall=(236, 204, 160), wall2=(214, 178, 134), floor=(170, 112, 70), floor2=(150, 96, 58),
               sky=(130, 195, 245), trim=(250, 240, 225))


def draw_window(d, x0, y0, x1, y1, night, s):
    d.rectangle([x0 - 18 * s, y0 - 18 * s, x1 + 18 * s, y1 + 18 * s], fill=(250, 244, 230))
    if night:
        for i in range(0, y1 - y0, 6 * s):
            d.rectangle([x0, y0 + i, x1, y0 + i + 6 * s], fill=mix((25, 40, 95), (60, 80, 150), i / (y1 - y0)))
        mx, my = x0 + (x1 - x0) * 0.68, y0 + (y1 - y0) * 0.3
        d.ellipse([mx - 50 * s, my - 50 * s, mx + 50 * s, my + 50 * s], fill=(255, 250, 215))
        for k in range(12):
            sx, sy = x0 + (k * 97 * s) % (x1 - x0), y0 + (k * 53 * s) % (y1 - y0)
            d.ellipse([sx - 3 * s, sy - 3 * s, sx + 3 * s, sy + 3 * s], fill=(255, 255, 230))
    else:
        d.rectangle([x0, y0, x1, y1], fill=(150, 205, 250))
        d.ellipse([x0 + 30 * s, y1 - 140 * s, x0 + 260 * s, y1 + 40 * s], fill=(110, 180, 90))
    d.line([(x0 + x1) / 2, y0, (x0 + x1) / 2, y1], fill=(250, 244, 230), width=14 * s)
    d.line([x0, (y0 + y1) / 2, x1, (y0 + y1) / 2], fill=(250, 244, 230), width=14 * s)


def build_scene(name, night, seed):
    s = SS
    w, h = CW * s, CH * s
    img = Image.new("RGB", (w, h)); d = ImageDraw.Draw(img)
    r = random.Random(seed)
    lights = []  # (x, y, radius, color) in 1x coords
    fl = FLOOR * s
    if name in ("kitchen", "living", "hallway", "bedroom", "basement"):
        wall = {"kitchen": (240, 214, 160), "living": (196, 214, 226), "hallway": (226, 196, 170),
                "bedroom": (206, 196, 236), "basement": (170, 176, 160)}[name]
        d.rectangle([0, 0, w, fl], fill=wall)
        for x in range(0, w, 90 * s):  # wallpaper stripes
            d.rectangle([x, 0, x + 40 * s, fl], fill=mix(wall, (255, 255, 255), 0.12))
        d.rectangle([0, fl - 40 * s, w, fl], fill=(250, 240, 225))  # skirting
        fcol = (160, 108, 66) if name != "basement" else (120, 120, 118)
        d.rectangle([0, fl, w, h], fill=fcol)
        for y in range(fl, h, 70 * s):
            d.line([0, y, w, y], fill=mix(fcol, (0, 0, 0), 0.15), width=4 * s)
        if name == "kitchen":
            draw_window(d, 520 * s, 620 * s, 980 * s, 1120 * s, night, s)
            d.rectangle([0, 1500 * s, w, 1560 * s], fill=(235, 235, 235))       # counter top
            d.rectangle([0, 1560 * s, w, fl - 40 * s], fill=(110, 160, 150))     # cabinets
            for x in range(40 * s, w, 300 * s):
                d.rounded_rectangle([x, 1600 * s, x + 260 * s, fl - 80 * s], 12 * s, outline=(80, 130, 120), width=6 * s)
                d.ellipse([x + 220 * s, 1700 * s, x + 240 * s, 1720 * s], fill=(230, 210, 140))
            d.rectangle([60 * s, 300 * s, 460 * s, 560 * s], fill=(110, 160, 150))  # upper cabinet
            # wall phone
            px, py = 1180 * s, 900 * s
            d.rounded_rectangle([px, py, px + 150 * s, py + 230 * s], 20 * s, fill=(200, 50, 45))
            d.rounded_rectangle([px - 20 * s, py - 30 * s, px + 170 * s, py + 30 * s], 25 * s, fill=(170, 35, 35))
            for i in range(3):
                for j in range(3):
                    d.ellipse([px + (30 + i * 35) * s, py + (70 + j * 45) * s, px + (50 + i * 35) * s, py + (90 + j * 45) * s], fill=(250, 230, 200))
            d.line([px + 75 * s, py + 230 * s, px + 60 * s, py + 420 * s, px + 110 * s, py + 520 * s], fill=(170, 35, 35), width=8 * s)
            lights.append((750, 260, 900, (255, 220, 150)))
            d.line([750 * s, 0, 750 * s, 200 * s], fill=(60, 50, 40), width=6 * s)
            d.polygon([(650 * s, 280 * s), (850 * s, 280 * s), (790 * s, 200 * s), (710 * s, 200 * s)], fill=(250, 200, 90))
        elif name == "living":
            draw_window(d, 160 * s, 600 * s, 600 * s, 1150 * s, night, s)
            d.rounded_rectangle([700 * s, 1500 * s, 1450 * s, 1900 * s], 60 * s, fill=(200, 80, 70))   # sofa
            d.rounded_rectangle([680 * s, 1700 * s, 1470 * s, fl + 20 * s], 40 * s, fill=(180, 65, 58))
            d.rectangle([980 * s, 700 * s, 1300 * s, 950 * s], fill=(120, 90, 60))   # picture
            d.rectangle([1000 * s, 720 * s, 1280 * s, 930 * s], fill=(160, 200, 140))
            d.rectangle([150 * s, 1650 * s, 220 * s, fl - 40 * s], fill=(90, 70, 50))   # lamp
            d.polygon([(80 * s, 1650 * s), (290 * s, 1650 * s), (240 * s, 1480 * s), (130 * s, 1480 * s)], fill=(250, 220, 120))
            lights.append((185, 1560, 700, (255, 215, 140)))
        elif name in ("hallway", "basement"):
            cx = w // 2
            dc = (120, 70, 40) if name == "hallway" else (90, 90, 95)
            d.rectangle([cx - 290 * s, 780 * s, cx + 290 * s, fl - 30 * s], fill=(250, 240, 225))
            d.rectangle([cx - 250 * s, 820 * s, cx + 250 * s, fl - 30 * s], fill=dc)
            for yy in (900, 1300, 1700):
                d.rounded_rectangle([cx - 200 * s, yy * s, cx + 200 * s, (yy + 300) * s], 10 * s, outline=mix(dc, (0, 0, 0), 0.3), width=8 * s)
            d.ellipse([cx + 160 * s, 1460 * s, cx + 210 * s, 1510 * s], fill=(240, 200, 90))
            d.rectangle([cx - 250 * s, fl - 45 * s, cx + 250 * s, fl - 30 * s], fill=(255, 220, 140))
            lights.append((750, 400, 800, (255, 225, 160)))
            d.ellipse([700 * s, 350 * s, 800 * s, 450 * s], fill=(255, 245, 200))
            if name == "basement":
                for k in range(5):
                    d.rectangle([(100 + k * 60) * s, (1400 - k * 120) * s, (400 + k * 60) * s, (1440 - k * 120) * s], fill=(110, 90, 70))
        elif name == "bedroom":
            draw_window(d, 900 * s, 600 * s, 1350 * s, 1100 * s, night, s)
            d.rounded_rectangle([80 * s, 1550 * s, 820 * s, fl + 40 * s], 30 * s, fill=(110, 140, 220))  # bed
            d.rounded_rectangle([80 * s, 1400 * s, 160 * s, fl + 40 * s], 20 * s, fill=(120, 80, 50))
            d.rounded_rectangle([150 * s, 1480 * s, 380 * s, 1590 * s], 40 * s, fill=(250, 250, 250))
            lights.append((1000, 1500, 600, (255, 210, 140)))
            d.rectangle([960 * s, 1600 * s, 1040 * s, fl - 40 * s], fill=(120, 80, 50))
            d.ellipse([930 * s, 1460 * s, 1070 * s, 1600 * s], fill=(255, 230, 150))
    else:  # outdoors
        top, bot = ((40, 60, 140), (110, 120, 200)) if night else ((110, 185, 245), (190, 225, 250))
        for y in range(0, fl, 8 * s):
            d.rectangle([0, y, w, y + 8 * s], fill=mix(top, bot, y / fl))
        if night:
            d.ellipse([1050 * s, 250 * s, 1250 * s, 450 * s], fill=(255, 250, 215))
            lights.append((1150, 350, 700, (180, 190, 255)))
            for k in range(30):
                sx, sy = r.randint(0, w), r.randint(0, fl // 2)
                d.ellipse([sx - 3 * s, sy - 3 * s, sx + 3 * s, sy + 3 * s], fill=(255, 255, 230))
        else:
            d.ellipse([1100 * s, 200 * s, 1300 * s, 400 * s], fill=(255, 240, 150))
        hill = (60, 130, 70) if not night else (40, 80, 70)
        d.ellipse([-400 * s, fl - 500 * s, 900 * s, fl + 400 * s], fill=mix(hill, (255, 255, 255), 0.15))
        d.ellipse([500 * s, fl - 400 * s, 2000 * s, fl + 400 * s], fill=hill)
        gcol = (90, 160, 80) if not night else (50, 100, 75)
        d.rectangle([0, fl, w, h], fill=gcol)
        if name == "forest":
            for k in range(11):
                x = r.randint(-100, CW + 100) * s; th = r.randint(900, 1500) * s
                d.rectangle([x - 30 * s, fl - th // 3, x + 30 * s, fl], fill=(100, 70, 45))
                tc = (40, 110, 60) if not night else (30, 70, 60)
                for j in range(3):
                    d.polygon([(x, fl - th + j * 220 * s), (x - (260 - j * 40) * s, fl - th // 3 - j * 60 * s + 200 * s),
                               (x + (260 - j * 40) * s, fl - th // 3 - j * 60 * s + 200 * s)], fill=mix(tc, (0, 0, 0), j * 0.08))
        elif name == "street":
            d.rectangle([0, fl + 150 * s, w, fl + 450 * s], fill=(80, 80, 88))
            for x in range(0, w, 260 * s):
                d.rectangle([x, fl + 290 * s, x + 140 * s, fl + 310 * s], fill=(250, 220, 90))
            d.rectangle([1200 * s, fl - 900 * s, 1230 * s, fl], fill=(60, 60, 70))
            d.ellipse([1160 * s, fl - 960 * s, 1270 * s, fl - 880 * s], fill=(255, 230, 150))
            lights.append((1215, FLOOR - 920, 600, (255, 220, 140)))
        else:  # yard with farmhouse
            hx = 200 * s
            d.rectangle([hx, fl - 900 * s, hx + 800 * s, fl], fill=(230, 230, 220))
            d.polygon([(hx - 80 * s, fl - 880 * s), (hx + 400 * s, fl - 1300 * s), (hx + 880 * s, fl - 880 * s)], fill=(170, 60, 50))
            for wx in (hx + 90 * s, hx + 520 * s):
                d.rectangle([wx, fl - 700 * s, wx + 190 * s, fl - 470 * s], fill=(255, 220, 120) if night else (150, 205, 250))
                lights.append(((wx // s) + 95, FLOOR - 585, 350, (255, 210, 120)))
            d.rectangle([hx + 330 * s, fl - 400 * s, hx + 470 * s, fl], fill=(150, 90, 50))
            for x in range(0, w, 70 * s):
                d.rectangle([x, fl - 140 * s, x + 30 * s, fl + 20 * s], fill=(245, 245, 240))
            d.rectangle([0, fl - 110 * s, w, fl - 90 * s], fill=(245, 245, 240))
    img = img.resize((CW, CH), Image.LANCZOS)
    a = np.asarray(img, np.float32)
    if night:
        a = a * np.array([0.78, 0.82, 1.0]) * 0.92
    for (lx, ly, rad, col) in lights:
        x0, y0 = int(lx - rad), int(ly - rad)
        gl = radial_glow((2 * rad, 2 * rad), col, 0.55 if night else 0.3)
        xa, ya, xb, yb = max(0, x0), max(0, y0), min(CW, x0 + 2 * rad), min(CH, y0 + 2 * rad)
        a[ya:yb, xa:xb] += gl[ya - y0:yb - y0, xa - x0:xb - x0]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


# ================================================================ characters
LOOKS = {
    "kid":     dict(skin=(250, 205, 165), hair=(110, 65, 35), shirt=(230, 70, 60), pants=(60, 90, 160), h=0.80, style="messy"),
    "girl":    dict(skin=(245, 200, 160), hair=(60, 35, 25), shirt=(250, 180, 60), pants=(80, 70, 150), h=0.78, style="pony"),
    "grandma": dict(skin=(245, 205, 175), hair=(225, 225, 230), shirt=(160, 110, 180), pants=(110, 80, 120), h=0.88, style="bun", glasses=True, dress=True),
    "grandpa": dict(skin=(240, 200, 170), hair=(215, 215, 220), shirt=(110, 140, 110), pants=(90, 80, 70), h=0.95, style="bald", glasses=True),
    "mom":     dict(skin=(235, 185, 145), hair=(160, 90, 40), shirt=(70, 170, 160), pants=(50, 60, 90), h=0.95, style="long"),
    "dad":     dict(skin=(225, 175, 135), hair=(50, 40, 35), shirt=(70, 110, 190), pants=(70, 70, 80), h=1.0, style="short", beard=True),
    "man":     dict(skin=(150, 100, 70), hair=(25, 20, 20), shirt=(240, 200, 70), pants=(50, 50, 60), h=1.0, style="short"),
    "woman":   dict(skin=(200, 150, 110), hair=(30, 25, 25), shirt=(220, 90, 140), pants=(60, 50, 70), h=0.95, style="long"),
    "ghost":   dict(h=0.95, ghost=True),
    "shadow":  dict(h=1.08, shadow=True),
}
EXPR = {  # brow tilt, eye scale, pupil scale, mouth
    "neutral": (0, 1.0, 1.0, "flat"), "happy": (-0.1, 0.9, 1.0, "smile"), "scared": (0.6, 1.35, 0.6, "o"),
    "shocked": (0.5, 1.5, 0.5, "big_o"), "sad": (0.7, 1.0, 1.0, "frown"), "angry": (-0.7, 0.9, 1.0, "frown"),
    "suspicious": (-0.35, 0.75, 1.0, "flat"),
}


def draw_character(who, expr, action, t, talk, face, seed):
    """Return RGBA image (1x) and anchor (feet centre) offset."""
    L = LOOKS.get(who, LOOKS["man"])
    s = SS
    U = 1000 * L["h"] / 1000 * 1.0  # scale unit
    pw, ph = int(700 * s), int(1250 * s)
    im = Image.new("RGBA", (pw, ph), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    cx, feet = pw // 2, ph - 20 * s
    k = U * s

    def P(x, y): return (cx + x * k * face, feet - (1000 - y) * k)
    bob = math.sin(t * 2.2 + seed) * 6
    breathe = math.sin(t * 2.2 + seed) * 0.012
    brow, esc, psc, mouth = EXPR.get(expr, EXPR["neutral"])
    if L.get("shadow"):
        d.ellipse([*P(-170, 160), *P(170, 480)], fill=(15, 12, 20, 245))
        d.polygon([P(-230, 1000), P(-180, 400), P(180, 400), P(230, 1000)], fill=(15, 12, 20, 245))
        for ex in (-55, 55):
            x, y = P(ex, 300 + bob * 0.2)
            d.ellipse([x - 18 * k, y - 12 * k, x + 18 * k, y + 12 * k], fill=(255, 60, 40, 255))
        out = im.resize((pw // s, ph // s), Image.LANCZOS)
        return out.filter(ImageFilter.GaussianBlur(1.2))
    if L.get("ghost"):
        fl = math.sin(t * 1.8 + seed) * 25
        pts = [P(-160, 380 + fl)] + [P(x, 950 + fl + 35 * math.sin(x / 40 + t * 4)) for x in range(-200, 201, 40)] + [P(160, 380 + fl)]
        d.polygon(pts, fill=(235, 240, 255, 200))
        d.ellipse([*P(-170, 120 + fl), *P(170, 460 + fl)], fill=(235, 240, 255, 215))
        for ex in (-60, 60):
            x, y = P(ex, 280 + fl)
            d.ellipse([x - 26 * k, y - 34 * k, x + 26 * k, y + 34 * k], fill=(20, 20, 40, 255))
        x, y = P(0, 370 + fl)
        d.ellipse([x - 30 * k, y - 40 * k, x + 30 * k, y + 40 * k], fill=(20, 20, 40, 255))
        out = im.resize((pw // s, ph // s), Image.LANCZOS)
        return out
    skin, shirt, pants, hair = L["skin"], L["shirt"], L["pants"], L["hair"]
    outline = (40, 30, 30, 255)
    # legs (walk cycle)
    step = math.sin(t * 7) * 30 if action == "walk" else 0
    for side, st in ((-1, step), (1, -step)):
        x0, y0 = P(side * 70 - 40, 640); x1, y1 = P(side * 70 + st + 40, 960)
        d.rounded_rectangle([min(x0, x1), y0, max(x0, x1), y1], 30 * s, fill=pants, outline=outline, width=5 * s)
        sx, sy = P(side * 70 + st + (30 if face > 0 else -30), 975)
        d.ellipse([sx - 70 * k, sy - 35 * k, sx + 70 * k, sy + 30 * k], fill=(50, 40, 40), outline=outline, width=5 * s)
    # body
    by = 360 + bob
    if L.get("dress"):
        d.polygon([P(-150, by + 20), P(150, by + 20), P(220, 780), P(-220, 780)], fill=shirt, outline=outline)
    x0, y0 = P(-150, by); x1, y1 = P(150, 700)
    d.rounded_rectangle([min(x0, x1), y0, max(x0, x1), y1], 70 * s, fill=shirt, outline=outline, width=6 * s)
    # arms
    sh_y = by + 60
    sway = math.sin(t * 2.2 + seed + 1) * 8
    poses = {  # (elbow, hand) for back arm (-1) and front arm (+1) in local coords relative to shoulder
        "idle":     {-1: ((-40, 150 + sway), (-30, 300)), 1: ((40, 150 - sway), (30, 300))},
        "walk":     {-1: ((-40 - step, 150), (-30 - step * 1.6, 290)), 1: ((40 + step, 150), (30 + step * 1.6, 290))},
        "phone":    {-1: ((-40, 150), (-30, 300)), 1: ((120, 60), (10, -170))},
        "point":    {-1: ((-40, 150), (-30, 300)), 1: ((170, -10), (330, -40 + sway))},
        "hands_up": {-1: ((-150, -60), (-170, -230 + sway)), 1: ((150, -60), (170, -230 - sway))},
        "wave":     {-1: ((-40, 150), (-30, 300)), 1: ((160, -40), (190 + 60 * math.sin(t * 10), -220))},
        "hold_head": {-1: ((-200, 10), (-60, -190)), 1: ((200, 10), (60, -190))},
        "knock":    {-1: ((-40, 150), (-30, 300)), 1: ((170, 40), (300 + 40 * max(0, math.sin(t * 14)), -30))},
        "cover_mouth": {-1: ((-40, 150), (-30, 300)), 1: ((150, 40), (20, -110))},
    }
    pose = poses.get(action, poses["idle"])
    hands = []
    for side in (-1, 1):
        sx, sy = side * 140, sh_y
        (ex, ey), (hx, hy) = pose[side]
        e = P(sx + ex, sy + ey); hnd = P(sx + hx, sy + hy); sh = P(sx, sy)
        d.line([sh, e, hnd], fill=outline, width=int(72 * k), joint="curve")
        d.line([sh, e, hnd], fill=shirt, width=int(60 * k), joint="curve")
        hands.append((side, hnd))
    # head
    hy = 230 + bob
    nx, ny = P(0, hy + 150)
    d.rectangle([nx - 40 * k, ny - 40 * k, nx + 40 * k, ny + 30 * k], fill=skin)
    hc = P(0, hy)
    R = 165 * k
    if L["style"] in ("long",):
        d.rounded_rectangle([hc[0] - R * 1.15, hc[1] - R * 1.05, hc[0] + R * 1.15, hc[1] + R * 1.5], int(R), fill=hair, outline=outline, width=5 * s)
    d.ellipse([hc[0] - R, hc[1] - R * 1.05, hc[0] + R, hc[1] + R * 1.05], fill=skin, outline=outline, width=6 * s)
    # ears
    for side in (-1, 1):
        ex = hc[0] + side * R * 0.98
        d.ellipse([ex - 25 * k, hc[1] - 10 * k, ex + 25 * k, hc[1] + 45 * k], fill=skin, outline=outline, width=4 * s)
    # hair
    st = L["style"]
    if st == "messy":
        d.pieslice([hc[0] - R * 1.05, hc[1] - R * 1.12, hc[0] + R * 1.05, hc[1] + R * 0.6], 180, 360, fill=hair)
        for i in range(-3, 4):
            x = hc[0] + i * R * 0.28
            d.polygon([(x - 30 * k, hc[1] - R * 0.7), (x + 10 * k * face, hc[1] - R * 1.3), (x + 40 * k, hc[1] - R * 0.7)], fill=hair)
    elif st in ("short", "long", "pony"):
        d.pieslice([hc[0] - R * 1.04, hc[1] - R * 1.1, hc[0] + R * 1.04, hc[1] + R * 0.5], 180, 360, fill=hair)
        if st == "pony":
            px = hc[0] - face * R * 1.0
            d.ellipse([px - 60 * k, hc[1] - R * 0.4, px + 60 * k, hc[1] + R * 0.9], fill=hair, outline=outline, width=4 * s)
    elif st == "bun":
        d.pieslice([hc[0] - R * 1.06, hc[1] - R * 1.1, hc[0] + R * 1.06, hc[1] + R * 0.4], 180, 360, fill=hair)
        d.ellipse([hc[0] - 70 * k, hc[1] - R * 1.55, hc[0] + 70 * k, hc[1] - R * 0.85], fill=hair, outline=outline, width=4 * s)
    elif st == "bald":
        for side in (-1, 1):
            d.pieslice([hc[0] + side * R * 0.55 - 70 * k, hc[1] - 80 * k, hc[0] + side * R * 0.55 + 70 * k, hc[1] + 60 * k], 0, 360, fill=hair)
    if L.get("beard"):
        d.chord([hc[0] - R * 0.85, hc[1] - R * 0.2, hc[0] + R * 0.85, hc[1] + R * 1.08], 0, 180, fill=hair)
    # eyes (blink)
    blink = (math.fmod(t + seed * 0.37, 3.3) < 0.13)
    look = 12 * face
    ey = hc[1] - 5 * k
    for side in (-1, 1):
        ex = hc[0] + side * 62 * k + look * 0.6 * k
        ew, eh = 38 * k * esc, 44 * k * esc
        if blink:
            d.line([ex - ew, ey, ex + ew, ey], fill=outline, width=6 * s)
        else:
            d.ellipse([ex - ew, ey - eh, ex + ew, ey + eh], fill=(255, 255, 255), outline=outline, width=4 * s)
            pr = 17 * k * psc
            d.ellipse([ex + look * k - pr, ey - pr, ex + look * k + pr, ey + pr], fill=(30, 25, 25))
            d.ellipse([ex + look * k - pr * 0.3, ey - pr * 0.8, ex + look * k + pr * 0.25, ey - pr * 0.3], fill=(255, 255, 255))
        # brow: inner end rises with positive tilt
        bi, bo = ey - eh - 18 * k - brow * 30 * k * 1, ey - eh - 18 * k + brow * 12 * k
        inner_x, outer_x = ex - side * 35 * k, ex + side * 40 * k
        d.line([inner_x, bi, outer_x, bo], fill=L["hair"] if st != "bald" else (120, 110, 100), width=int(14 * k))
    if L.get("glasses"):
        for side in (-1, 1):
            ex = hc[0] + side * 62 * k + look * 0.6 * k
            d.ellipse([ex - 55 * k, ey - 52 * k, ex + 55 * k, ey + 52 * k], outline=(60, 50, 50), width=int(8 * k))
        d.line([hc[0] - 10 * k + look * 0.6 * k, ey, hc[0] + 10 * k + look * 0.6 * k, ey], fill=(60, 50, 50), width=int(8 * k))
    # nose
    nx, ny = hc[0] + 18 * k * face, hc[1] + 45 * k
    d.ellipse([nx - 18 * k, ny - 14 * k, nx + 18 * k, ny + 14 * k], fill=mix(skin, (200, 100, 80), 0.25))
    # cheeks
    for side in (-1, 1):
        cxk = hc[0] + side * 105 * k
        d.ellipse([cxk - 28 * k, hc[1] + 50 * k, cxk + 28 * k, hc[1] + 80 * k], fill=mix(skin, (255, 120, 120), 0.35))
    # mouth
    mx, my = hc[0] + 8 * k * face, hc[1] + 105 * k
    if talk > 0.05:
        oh = 10 * k + talk * 45 * k
        d.ellipse([mx - 32 * k, my - oh / 2, mx + 32 * k, my + oh / 2], fill=(120, 30, 40), outline=outline, width=4 * s)
    elif mouth == "smile":
        d.chord([mx - 50 * k, my - 35 * k, mx + 50 * k, my + 30 * k], 0, 180, fill=(140, 40, 50), outline=outline, width=4 * s)
    elif mouth == "o":
        d.ellipse([mx - 22 * k, my - 22 * k, mx + 22 * k, my + 28 * k], fill=(120, 30, 40), outline=outline, width=4 * s)
    elif mouth == "big_o":
        d.ellipse([mx - 34 * k, my - 30 * k, mx + 34 * k, my + 50 * k], fill=(120, 30, 40), outline=outline, width=4 * s)
    elif mouth == "frown":
        d.arc([mx - 40 * k, my, mx + 40 * k, my + 50 * k], 200, 340, fill=outline, width=int(9 * k))
    else:
        d.line([mx - 30 * k, my + 5 * k, mx + 30 * k, my + 5 * k], fill=outline, width=int(9 * k))
    # hands + props
    for side, (hx2, hy2) in hands:
        d.ellipse([hx2 - 34 * k, hy2 - 34 * k, hx2 + 34 * k, hy2 + 34 * k], fill=skin, outline=outline, width=5 * s)
        if action == "phone" and side == 1:
            d.rounded_rectangle([hx2 - 30 * k, hy2 - 90 * k, hx2 + 15 * k, hy2 + 60 * k], 12 * s, fill=(200, 50, 45), outline=outline, width=4 * s)
    if expr in ("scared", "shocked") and int(t * 3) % 2 == 0:  # sweat drop
        sx2, sy2 = hc[0] + face * R * 0.85, hc[1] - R * 0.5
        d.ellipse([sx2 - 14 * k, sy2, sx2 + 14 * k, sy2 + 36 * k], fill=(150, 210, 255), outline=outline, width=3 * s)
    out = im.resize((pw // s, ph // s), Image.LANCZOS)
    # shake when scared
    return out


# ================================================================ camera
def camera(sent, u, t, cast_px):
    move = sent.get("cam", "push")
    focus = sent.get("focus")
    fx, fy = CW / 2, FLOOR - 650
    if focus is not None and 0 <= focus < len(cast_px):
        fx = cast_px[focus]; fy = FLOOR - 620
    e = ease(u)
    if move == "push":   vw = lerp(1250, 900, e); cx = lerp(CW / 2, fx, e); cy = lerp(CH * 0.52, fy, e)
    elif move == "pull": vw = lerp(880, 1300, e); cx = lerp(fx, CW / 2, e); cy = lerp(fy, CH * 0.52, e)
    elif move == "pan_left":  vw = 1050; cx = lerp(CW * 0.62, CW * 0.38, e); cy = CH * 0.53
    elif move == "pan_right": vw = 1050; cx = lerp(CW * 0.38, CW * 0.62, e); cy = CH * 0.53
    elif move == "rise": vw = lerp(1150, 1000, e); cx = CW / 2; cy = lerp(CH * 0.62, CH * 0.45, e)
    else:  # orbit-ish drift
        vw = 1100 + 60 * math.sin(u * math.pi); cx = CW / 2 + 160 * math.sin(u * math.pi * 1.5); cy = CH * 0.52
    # always-on handheld sway
    cx += 14 * math.sin(t * 0.9) + 6 * math.sin(t * 2.3)
    cy += 10 * math.sin(t * 1.1 + 1) + 5 * math.sin(t * 2.7)
    rot = 0.6 * math.sin(t * 0.7)
    if sent.get("shake"):
        cx += 18 * math.sin(t * 41); cy += 14 * math.sin(t * 37)
    vh = vw * 16 / 9
    cx = min(max(cx, vw / 2), CW - vw / 2); cy = min(max(cy, vh / 2), CH - vh / 2)
    return cx, cy, vw, vh, rot


# ================================================================ text
def draw_text(img, text, y, size, color=(255, 255, 255), stroke=12, box_w=W - 140):
    d = ImageDraw.Draw(img); f = ImageFont.truetype(FONT, size)
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= box_w: cur = t
        else: lines.append(cur); cur = w
    if cur: lines.append(cur)
    lh = int(size * 1.12); y0 = y - lh * len(lines) // 2
    for i, ln in enumerate(lines):
        tw = d.textlength(ln, font=f)
        d.text(((W - tw) / 2, y0 + i * lh), ln, font=f, fill=color, stroke_width=stroke, stroke_fill=(0, 0, 0))


# ================================================================ main
def main(story_path, out_path):
    story = json.load(open(story_path))
    sents = story["sentences"]
    audio, sr, times = synth(sents, story.get("voice", "am_onyx"))
    dur = len(audio) / sr
    caps = caption_chunks(sents, times)
    print(f"voice {dur:.1f}s, {len(caps)} caption chunks", flush=True)
    hop = sr // FPS
    loud = np.array([np.sqrt(np.mean(audio[i * hop:(i + 1) * hop] ** 2)) for i in range(int(len(audio) / hop) + 2)])
    loud = np.clip(loud / (np.percentile(loud, 95) + 1e-6), 0, 1)

    tmp = tempfile.mkdtemp(); vo = os.path.join(tmp, "vo.wav"); sf.write(vo, audio, sr)
    scenes = {}
    nframes = int(math.ceil(dur * FPS))
    silent = os.path.join(tmp, "v.mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "21",
                           "-maxrate", "5M", "-bufsize", "10M", "-pix_fmt", "yuv420p", silent], stdin=subprocess.PIPE)
    for fi in range(nframes):
        t = fi / FPS
        si = max([i for i, (a, b) in enumerate(times) if a <= t + 0.05] or [0])
        sent = sents[si]
        s0 = times[si][0] if si > 0 else 0
        s1 = times[si + 1][0] if si + 1 < len(times) else dur
        u = min(max((t - s0) / max(s1 - s0, 0.1), 0), 1)
        key = (sent.get("scene", "living"), bool(sent.get("night", True)))
        if key not in scenes: scenes[key] = build_scene(key[0], key[1], len(scenes))
        frame = scenes[key].copy()
        cast = sent.get("cast", [])
        cast_px = []
        for ci, c in enumerate(cast):
            x = c.get("x", 0.5) * CW
            if c.get("action") == "walk": x += lerp(-120, 120, u) * c.get("face", 1)
            cast_px.append(x)
            talk = loud[min(fi, len(loud) - 1)] if sent.get("talk") == c["who"] and times[si][0] <= t <= times[si][1] else 0
            jitter = 3 * math.sin(t * 40) if c.get("expr") in ("scared", "shocked") else 0
            sp = draw_character(c["who"], c.get("expr", "neutral"), c.get("action", "idle"), t, talk, c.get("face", 1), ci * 3 + si)
            sc = c.get("scale", 1.0)
            if sc != 1.0: sp = sp.resize((int(sp.width * sc), int(sp.height * sc)), Image.LANCZOS)
            # soft floor shadow
            sh = Image.new("RGBA", (sp.width, 80), (0, 0, 0, 0))
            ImageDraw.Draw(sh).ellipse([sp.width * 0.25, 10, sp.width * 0.75, 70], fill=(0, 0, 0, 90))
            sh = sh.filter(ImageFilter.GaussianBlur(10))
            fx = int(x - sp.width / 2 + jitter)
            frame.paste(sh, (fx, FLOOR - 40), sh)
            frame.paste(sp, (fx, FLOOR - sp.height + 10), sp)
        cx, cy, vw, vh, rot = camera(sent, u, t, cast_px)
        view = frame.crop((int(cx - vw / 2), int(cy - vh / 2), int(cx + vw / 2), int(cy + vh / 2)))
        view = view.rotate(rot, resample=Image.BILINEAR, expand=False).resize((W + 40, H + 70), Image.BILINEAR)
        view = view.crop((20, 35, 20 + W, 35 + H))
        a = np.asarray(view, np.float32)
        if sent.get("flicker") and random.Random(fi // 2).random() > 0.8: a *= 0.55
        fade = min(1, (t - times[si][0]) / 0.18 + 0.4) if si > 0 and t >= times[si][0] else 1
        a *= fade
        img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
        if t < 2.6 and story.get("hook"):
            draw_text(img, story["hook"].upper(), 330, 100, color=(255, 70, 55), stroke=12)
        for c0, c1, txt in caps:
            if c0 <= t < c1:
                draw_text(img, txt, 1560, 100, color=(255, 230, 70) if any(ch in txt for ch in "!?") else (255, 255, 255))
                break
        ff.stdin.write(img.tobytes())
        if fi % 150 == 0: print(f"frame {fi}/{nframes}", flush=True)
    ff.stdin.close(); ff.wait()

    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", vo,
                    "-f", "lavfi", "-t", f"{dur}", "-i", "sine=frequency=55:sample_rate=48000",
                    "-f", "lavfi", "-t", f"{dur}", "-i", "anoisesrc=color=brown:amplitude=0.5:sample_rate=48000",
                    "-filter_complex",
                    "[2:a]volume=0.05,tremolo=f=0.2:d=0.6[s];[3:a]lowpass=f=300,volume=0.08[n];"
                    "[1:a]aresample=48000,volume=1.6[v];[v][s][n]amix=inputs=3:duration=first:normalize=0,alimiter=limit=0.95[a]",
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
                    "-movflags", "+faststart", out_path], check=True)
    print(f"done {out_path} {dur:.1f}s")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
