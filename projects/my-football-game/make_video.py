#!/usr/bin/env python3
"""Assemble "I Made My Own FC 27 With AI" (1920x1080, ~5 min) with the 3D game.

Pipeline:  export (sim -> 3D states)  ->  web/render.js (three.js frames)  ->  composite (overlays)
           ->  ffmpeg xfade transitions + mixed audio.
Needs voice/partNN.wav + voice/timings.json (make_voice.py).
Usage: .venv/bin/python projects/my-football-game/make_video.py [--only=1,G1] [--preview]
"""
import hashlib, json, math, os, random, subprocess, sys, wave
from multiprocessing import Pool
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))
from game import Match, Play, PW, PH, W, H, adir, HOME, AWAY, FONT_BOLD
from state3d import Tracker, Camera

FPS, LEAD, XF = 30, 0.45, 0.4
BUILD = os.path.join(HERE, "build")
B3D = os.path.join(BUILD, "3d")
VOICE = os.path.join(HERE, "voice")
TIMINGS = {int(k): v for k, v in json.load(open(os.path.join(VOICE, "timings.json"))).items()}
REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
YEL, RED, GRN, WHITE, ORG = (255, 214, 40), (235, 55, 60), (60, 220, 110), (255, 255, 255), (217, 119, 87)

SEQ = [1, 2, 3, 4, 5, "G1", 6, 7, 8, "G2", 9, 10, 11, "G3", 12, 13, 14]
# one custom transition per part boundary (see trans_frame)
TRANS = ["glitch", "whip_l", "zoom", "flash", "whip_u", "spin", "whip_r", "zoom", "glitch",
         "whip_l", "flash", "spin", "zoom", "whip_u", "glitch", "whip_r"]
TRANS_SFX = {"glitch": ["glitch", "boom"], "whip_l": ["swoosh"], "whip_r": ["swoosh"], "whip_u": ["swoosh"],
             "zoom": ["swoosh_big", "boom"], "spin": ["swoosh_big"], "flash": ["reveal_hit", "swoosh"]}


def wav_dur(p):
    with wave.open(p) as w:
        return w.getnframes() / w.getframerate()


PAD = {1: 0.7, 6: 1.6, 9: 1.0, 10: 2.2, 12: 5.2, 14: 2.6}
DUR = {n: LEAD + wav_dur(os.path.join(VOICE, f"part{n:02d}.wav")) + PAD.get(n, 0.9) for n in TIMINGS}
DUR.update({"G1": 3.6, "G2": 4.0, "G3": 4.4, "TH": 1 / FPS})


def L(n, i, frac=0.0):
    a, b, _ = TIMINGS[n][i]
    return LEAD + a + (b - a) * frac


# ======================================================================== drawing helpers
_fc, _tc = {}, {}


def font(size, kind="bold"):
    k = (size, kind)
    if k not in _fc:
        _fc[k] = ImageFont.truetype({"bold": FONT_BOLD, "reg": REG, "mono": MONO}[kind], size)
    return _fc[k]


def text_img(text, size, fill=WHITE, stroke=0, sfill=(0, 0, 0), kind="bold"):
    k = (text, size, fill, stroke, sfill, kind)
    if k not in _tc:
        f = font(size, kind)
        l, t, r, b = f.getbbox(text, stroke_width=stroke)
        im = Image.new("RGBA", (r - l + 8, b - t + 8), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((4 - l, 4 - t), text, font=f, fill=fill, stroke_width=stroke, stroke_fill=sfill)
        _tc[k] = im
    return _tc[k]


def paste_c(img, im, cx, cy, scale=1.0, alpha=1.0, rot=0):
    if scale <= 0.01 or alpha <= 0.01:
        return
    if scale != 1.0:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.BILINEAR)
    if rot:
        im = im.rotate(rot, expand=True, resample=Image.BILINEAR)
    if alpha < 1:
        im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * alpha)))
    img.paste(im, (int(cx - im.width / 2), int(cy - im.height / 2)), im)


def ease_back(u):
    u = min(1, max(0, u)); c = 1.70158
    return 1 + (c + 1) * (u - 1) ** 3 + c * (u - 1) ** 2


def ease(u):
    u = min(1, max(0, u))
    return u * u * (3 - 2 * u)


def pop(img, text, t, t0, cx, cy, size=90, fill=WHITE, stroke=8, dur=None, rot=0):
    if t < t0 or (dur is not None and t > t0 + dur):
        return
    a = 1.0 if dur is None or t < t0 + dur - 0.2 else (t0 + dur - t) / 0.2
    paste_c(img, text_img(text, size, fill, stroke), cx, cy, ease_back((t - t0) / 0.25), a, rot)


def overlay(img, fn):
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    fn(ImageDraw.Draw(ov))
    img.paste(ov, (0, 0), ov)


def panel(img, box, r=22, fill=(15, 17, 24, 225), outline=None, width=3):
    overlay(img, lambda d: d.rounded_rectangle(box, r, fill=fill, outline=outline, width=width if outline else 0))


def stamp(img, t, t0, text, cx, cy, color=RED, size=70, rot=-8):
    if t < t0:
        return
    u = (t - t0) / 0.16
    paste_c(img, text_img(text, size, color, 7, WHITE), cx, cy, 1.8 - 0.8 * min(1, u), min(1, u + 0.3), rot)


def flash(img, t, t0, dur=0.22, color=(255, 255, 255)):
    if t0 <= t < t0 + dur:
        return Image.blend(img, Image.new("RGB", img.size, color), (1 - (t - t0) / dur) * 0.8)
    return img


def zoom(img, z, cx=W / 2, cy=H / 2):
    if z <= 1.001:
        return img
    w, h = W / z, H / z
    x0 = min(W - w, max(0, cx - w / 2)); y0 = min(H - h, max(0, cy - h / 2))
    return img.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + w, y0 + h))


def shake(img, t, t0, dur=0.45, amp=14):
    if not (t0 <= t < t0 + dur):
        return img
    a = amp * (1 - (t - t0) / dur)
    r = random.Random(int(t * 1000))
    return zoom(img, 1.035, W / 2 + r.uniform(-a, a), H / 2 + r.uniform(-a, a))


def mblur(img, amt, axis=0):
    """Directional motion blur by squashing then stretching along one axis."""
    k = 1 + amt
    if k < 1.05:
        return img
    if axis == 0:
        return img.resize((max(8, int(W / k)), H), Image.BILINEAR).resize((W, H), Image.BILINEAR)
    return img.resize((W, max(8, int(H / k))), Image.BILINEAR).resize((W, H), Image.BILINEAR)


def roll(img, dx, dy=0):
    a = np.asarray(img)
    return Image.fromarray(np.roll(a, (int(dy), int(dx)), axis=(0, 1)))


def cut_fx(img, u, dirn):
    """Whip-in after a camera cut: fast settle from a motion-blurred, shifted, zoomed frame."""
    s = (1 - min(1, u)) ** 2
    img = roll(mblur(img, 40 * s), dirn * 220 * s)
    img = zoom(img, 1 + 0.1 * s)
    if u < 0.2:
        img = Image.blend(img, Image.new("RGB", (W, H), (255, 255, 255)), 0.35 * (1 - u / 0.2))
    return img


def blur(img, f=8, r=2.0, dark=0.3):
    sm = img.resize((W // f, H // f), Image.BILINEAR).filter(ImageFilter.GaussianBlur(r)).resize((W, H), Image.BICUBIC)
    return Image.blend(sm, Image.new("RGB", (W, H), (0, 0, 0)), dark) if dark else sm


def glitch(img, amt, seed):
    if amt <= 0:
        return img
    r = random.Random(seed)
    R, G, B = img.split()
    off = int(18 * amt)
    R = R.transform(img.size, Image.AFFINE, (1, 0, -off, 0, 1, 0)); B = B.transform(img.size, Image.AFFINE, (1, 0, off, 0, 1, 0))
    out = Image.merge("RGB", (R, G, B))
    for _ in range(int(8 * amt)):
        y = r.randint(0, H - 60); h = r.randint(10, 60); dx = r.randint(-80, 80)
        out.paste(out.crop((0, y, W, y + h)), (dx, y))
    return out


def pill(img, t, t0, text, cx, cy, dot=ORG, size=54):
    if t < t0:
        return
    f = font(size)
    w = int(f.getlength(text)) + 130
    h = size + 50
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], 22, fill=(255, 255, 255, 255))
    if dot == ORG:
        ic = claude_icon(h - 34, (t - t0) * 60)
        im.alpha_composite(ic, (22, 17))
    else:
        d.ellipse([28, h / 2 - 18, 64, h / 2 + 18], fill=dot)
    d.text((86, h / 2), text, font=f, fill=(20, 20, 20), anchor="lm")
    paste_c(img, im, cx, cy, ease_back((t - t0) / 0.3))


def word_times(n, i):
    a, b, text = TIMINGS[n][i]
    a += LEAD; b += LEAD
    words = text.split()
    tot = sum(len(w) + 1 for w in words)
    out, acc = [], 0
    for w in words:
        s = a + (b - a) * acc / tot
        acc += len(w) + 1
        out.append((s, a + (b - a) * acc / tot, w))
    return out


def captions(img, n, t):
    """Subtitles in chunks of up to 4 words; the word being spoken is yellow."""
    for i, (a, b, text) in enumerate(TIMINGS[n]):
        if not (LEAD + a - 0.05 <= t <= LEAD + b + 0.3):
            continue
        wt = word_times(n, i)
        chunks, cur = [], []
        for w in wt:
            cur.append(w)
            if len(cur) >= 4 or w[2].endswith((",", ".", "?", "!", ":")) and len(cur) >= 2:
                chunks.append(cur); cur = []
        if cur:
            chunks.append(cur)
        for c in chunks:
            if c[0][0] - 0.05 <= t < c[-1][1] or (c is chunks[-1] and t >= c[0][0]):
                f = font(62)
                words = [w[2].upper() for w in c]
                widths = [f.getlength(w + " ") for w in words]
                x = W / 2 - sum(widths) / 2
                d = ImageDraw.Draw(img)
                sc = ease_back((t - c[0][0]) / 0.18)
                y = 990 + (1 - sc) * 20
                for (s, e, _), w, wd in zip(c, words, widths):
                    col = YEL if s <= t < e + 0.05 else WHITE
                    d.text((x, y), w, font=f, fill=col, stroke_width=8, stroke_fill=(0, 0, 0), anchor="lm")
                    x += wd
                return


def big_words(img, n, t):
    """Hook style: one huge yellow word at a time in the middle of the screen."""
    for i in range(len(TIMINGS[n])):
        for (s, e, w) in word_times(n, i):
            if s <= t < e + 0.06:
                im = text_img(w.upper().strip(".,"), 210, YEL, 14)
                u = (t - s) / 0.12
                sc = 1.35 - 0.35 * min(1, u)
                paste_c(img, im, W / 2, H / 2 + 10, sc * min(1, 1500 / im.width), rot=(i % 2 * 2 - 1) * 2)
                return


_icons = {}
_CUR = [None]


def claude_icon(size, rot=0.0, col=ORG):
    """Orange starburst mark (drawn here: 12 tapered rays of slightly different length)."""
    key = (int(size), int(rot) % 360, col)
    if key not in _icons:
        k = 4
        S = int(size) * k
        im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        c = S / 2
        lens = [1.0, 0.82, 0.95, 0.78, 0.98, 0.85, 0.93, 0.8, 1.0, 0.84, 0.9, 0.79]
        for j in range(12):
            a = math.radians(rot + j * 30 + (j % 3 - 1) * 3)
            r1 = c * 0.96 * lens[j]
            w0, w1 = S * 0.075, S * 0.03
            px, py = -math.sin(a), math.cos(a)
            ex, ey = c + math.cos(a) * r1, c + math.sin(a) * r1
            sx, sy = c + math.cos(a) * S * 0.08, c + math.sin(a) * S * 0.08
            d.polygon([(sx + px * w0, sy + py * w0), (ex + px * w1, ey + py * w1), (ex - px * w1, ey - py * w1), (sx - px * w0, sy - py * w0)], fill=col)
            d.ellipse([ex - w1, ey - w1, ex + w1, ey + w1], fill=col)
        d.ellipse([c - S * 0.12, c - S * 0.12, c + S * 0.12, c + S * 0.12], fill=col)
        _icons[key] = im.resize((int(size), int(size)), Image.LANCZOS)
    return _icons[key]


def sfx_once(t, kind):
    sc = _CUR[0]
    if sc is not None:
        sc.once(t, kind)


def toast(img, t, t0, text, dur=3.2):
    """Prompt card: you type to Claude, Claude thinks (spinning mark), then Done."""
    if t < t0 or t > t0 + dur:
        return
    u = t - t0
    ttype = min(len(text) / 34, dur * 0.45)
    tsend = t0 + ttype + 0.12
    tdone = t0 + dur - 0.85
    sfx_once(t0, "typing"); sfx_once(tsend, "send"); sfx_once(tdone, "success")
    n = int(min(len(text), u / ttype * len(text)))
    f = font(34, "mono")
    w = int(max(f.getlength("> " + text) + 200, 860))
    h = 190
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], 26, fill=(28, 27, 26, 240), outline=ORG + (255,), width=3)
    d.ellipse([22, 22, 70, 70], fill=(70, 68, 64)); d.text((46, 46), "ME", font=font(20), fill=WHITE, anchor="mm")
    cur = "|" if (int(t * 3) % 2 == 0 and n < len(text)) else ""
    d.text((88, 46), text[:n] + cur, font=f, fill=(245, 243, 238), anchor="lm")
    d.line([22, 92, w - 22, 92], fill=(60, 58, 55), width=2)
    if t >= tsend:
        done = t >= tdone
        ic = claude_icon(54, 0 if done else (t - tsend) * 220)
        im.alpha_composite(ic, (20, 112))
        if done:
            d.text((90, 140), "Claude", font=font(30), fill=ORG, anchor="lm")
            d.text((210, 140), "Done \u2713  feature added", font=font(30, "reg"), fill=(120, 220, 140), anchor="lm")
        else:
            d.text((90, 140), "Claude", font=font(30), fill=ORG, anchor="lm")
            d.text((210, 140), "is building" + "." * (1 + int(t * 4) % 3), font=font(30, "reg"), fill=(185, 182, 175), anchor="lm")
            bw = (w - 470) * min(1, (t - tsend) / max(0.1, tdone - tsend))
            d.rounded_rectangle([430, 132, w - 30, 148], 8, fill=(55, 53, 50))
            d.rounded_rectangle([430, 132, 430 + bw, 148], 8, fill=ORG)
    else:
        d.text((90, 140), "Message Claude...", font=font(30, "reg"), fill=(120, 118, 112), anchor="lm")
        im.alpha_composite(claude_icon(54, 0), (20, 112))
    a = min(1, (t0 + dur - t) / 0.25)
    sc = ease_back(u / 0.3) * (0.92 + 0.08 * a)
    if a < 1:
        im.putalpha(im.getchannel("A").point(lambda v: int(v * a)))
    paste_c(img, im, W / 2, 36 + h / 2 * sc * 1.15, sc * 1.15)


def badge(img, ver):
    overlay(img, lambda d: (d.rounded_rectangle([W - 330, 30, W - 40, 88], 29, fill=(10, 12, 20, 210), outline=YEL + (255,), width=2),
                            d.text((W - 170, 59), f"BUILD {ver}", font=font(30), fill=YEL, anchor="mm")))
    ic = claude_icon(40)
    img.paste(ic, (W - 318, 39), ic)


def chat(img, t, msgs, title="Claude"):
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = 360, 110, 1560, 880
    d.rounded_rectangle([x0 + 8, y0 + 12, x1 + 8, y1 + 12], 28, fill=(0, 0, 0))
    d.rounded_rectangle([x0, y0, x1, y1], 28, fill=(31, 31, 30))
    d.rounded_rectangle([x0, y0, x1, y0 + 80], 28, fill=(42, 42, 40))
    d.rectangle([x0, y0 + 50, x1, y0 + 80], fill=(42, 42, 40))
    img.paste(claude_icon(44), (x0 + 24, y0 + 18), claude_icon(44))
    d.text((x0 + 80, y0 + 40), title, font=font(32), fill=(235, 235, 230), anchor="lm")
    d.rounded_rectangle([x1 - 250, y0 + 20, x1 - 30, y0 + 60], 14, fill=(58, 57, 54))
    d.text((x1 - 140, y0 + 40), "AI model \u25be", font=font(24, "reg"), fill=(220, 218, 212), anchor="mm")
    if not any(t >= ts for ts, *_ in msgs):
        ic = claude_icon(150)
        img.paste(ic, (int((x0 + x1) / 2 - 75), y0 + 230), ic)
        d.text(((x0 + x1) / 2, y0 + 440), "How can I help you today?", font=font(46, "reg"), fill=(235, 235, 230), anchor="mm")
    y = y0 + 120
    for (ts, who, text, kind) in msgs:
        if t < ts:
            continue
        if who == "you":
            if kind == "type":
                sfx_once(ts, "typing"); sfx_once(ts + len(text) / 22 + 0.1, "send")
            n = len(text) if kind == "show" else int(min(len(text), (t - ts) * 22))
            s = text[:n] + ("|" if n < len(text) and int(t * 3) % 2 == 0 else "")
            f = font(40, "reg")
            w = max(200, f.getlength(text) + 60)
            d.rounded_rectangle([x1 - 40 - w, y, x1 - 40, y + 76], 22, fill=(58, 57, 54))
            d.text((x1 - 40 - w + 30, y + 38), s, font=f, fill=WHITE, anchor="lm")
            y += 110
        else:
            if kind == "think":
                ic = claude_icon(48, (t - ts) * 240)
                img.paste(ic, (x0 + 36, y + 6), ic)
                d.text((x0 + 100, y + 30), "Thinking" + "." * (1 + int(t * 4) % 3), font=font(36, "reg"), fill=(160, 160, 155), anchor="lm")
            else:
                sfx_once(ts, "ui_pop")
                n = int(min(len(text), (t - ts) * 45))
                ic = claude_icon(48)
                img.paste(ic, (x0 + 36, y + 4), ic)
                d.text((x0 + 100, y + 28), text[:n], font=font(38, "reg"), fill=(235, 235, 230), anchor="lm")
            y += 90


# ---------------------------------------------------------------- cards
CARDS = [("ADEBAYO", "CB", 84, (78, 64, 86)), ("MORENO", "CM", 82, (80, 86, 79)), ("KOVAC", "LW", 79, (91, 75, 77))]
STAR = ("VOLTA", "ST", 91, (93, 94, 85))


def card(name, pos, rating, stats, special=False, w=300, h=430):
    k = 2
    im = Image.new("RGBA", (w * k, h * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    top, bot = ((40, 30, 90), (150, 60, 220)) if special else ((230, 190, 80), (160, 120, 40))
    mask = Image.new("L", (w * k, h * k), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, w * k, h * k], 30 * k, fill=255)
    grad = Image.new("RGB", (w * k, h * k))
    gd = ImageDraw.Draw(grad)
    for y in range(h * k):
        u = y / (h * k)
        gd.line([0, y, w * k, y], fill=tuple(int(a + (b - a) * u) for a, b in zip(top, bot)))
    im.paste(grad, (0, 0), mask)
    d.rounded_rectangle([6 * k, 6 * k, (w - 6) * k, (h - 6) * k], 26 * k, outline=(255, 255, 255, 180), width=3 * k)
    fc = (255, 255, 255) if special else (40, 30, 10)
    d.text((30 * k, 25 * k), str(rating), font=font(70 * k), fill=fc)
    d.text((34 * k, 105 * k), pos, font=font(32 * k), fill=fc)
    cx = w * k * 0.62
    d.ellipse([cx - 45 * k, 60 * k, cx + 45 * k, 150 * k], fill=(255, 255, 255, 70))
    d.rounded_rectangle([cx - 80 * k, 150 * k, cx + 80 * k, 240 * k], 40 * k, fill=(255, 255, 255, 70))
    d.text((w * k / 2, 280 * k), name, font=font(40 * k), fill=fc, anchor="mm")
    d.line([30 * k, 312 * k, (w - 30) * k, 312 * k], fill=fc, width=2 * k)
    for j, (lab, v) in enumerate(zip(("PAC", "SHO", "PAS"), stats)):
        x = (55 + j * 95) * k
        d.text((x, 350 * k), str(v), font=font(38 * k), fill=fc, anchor="mm")
        d.text((x, 390 * k), lab, font=font(22 * k), fill=fc, anchor="mm")
    return im.resize((w, h), Image.LANCZOS)


def pack_img(glow=0.0):
    pk = Image.new("RGBA", (340, 480), (0, 0, 0, 0))
    pd = ImageDraw.Draw(pk)
    pd.rounded_rectangle([0, 0, 339, 479], 30, fill=(30, 30, 60), outline=YEL, width=8)
    pd.text((170, 200), "PACK", font=font(80), fill=YEL, anchor="mm")
    pd.text((170, 290), "PIXEL STRIKERS", font=font(30), fill=WHITE, anchor="mm")
    return pk


def rays(img, cx, cy, t, col, alpha, n=12, spin=40):
    def fn(d):
        for k in range(n):
            a = math.radians(k * 360 / n + t * spin)
            b = a + math.radians(360 / n / 2.5)
            d.polygon([(cx, cy), (cx + math.cos(a) * 1600, cy + math.sin(a) * 1600), (cx + math.cos(b) * 1600, cy + math.sin(b) * 1600)], fill=col + (int(alpha),))
    overlay(img, fn)


_bb = {}


def ball_big(rot):
    rot = rot // 10 * 10
    if rot not in _bb:
        im = Image.new("RGBA", (272, 272), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.ellipse([8, 8, 264, 264], fill=WHITE, outline=(20, 20, 20), width=10)
        for k in range(5):
            a = math.radians(rot + k * 72)
            d.regular_polygon((136 + 80 * math.cos(a), 136 + 80 * math.sin(a), 30), 5, fill=(25, 25, 25), rotation=rot)
        d.regular_polygon((136, 136, 40), 5, fill=(25, 25, 25), rotation=rot)
        _bb[rot] = im.resize((68, 68), Image.LANCZOS)
    return _bb[rot]


STARS = [(random.Random(i).uniform(0, W), random.Random(i + 999).uniform(0, H), random.Random(i * 7).uniform(1, 3)) for i in range(260)]


def space_img(u):
    img = Image.new("RGB", (W, H), (5, 6, 18))
    d = ImageDraw.Draw(img)
    for (x, y, r) in STARS:
        yy = (y + u * 60 * r) % H
        d.ellipse([x - r, yy - r, x + r, yy + r], fill=(230, 230, 255))
    er = max(250, 900 - 90 * u)
    d.ellipse([W / 2 - er, H + 300 - er * 0.55 + u * 70, W / 2 + er, H + 300 + er * 1.45 + u * 70], fill=(40, 110, 220))
    d.ellipse([W / 2 - er * 0.4, H + 330 - er * 0.5 + u * 70, W / 2 + er * 0.2, H + 300 + u * 70], fill=(70, 170, 90))
    bx, by = W / 2 + 140 * math.sin(u * 0.8), 520 - 30 * u
    d.line([bx, by + 30, bx - 10, by + 190], fill=(255, 160, 40), width=14)
    d.line([bx, by + 30, bx + 8, by + 140], fill=(255, 230, 120), width=8)
    b = ball_big(int(u * 120) % 360)
    img.paste(b, (int(bx - 34), int(by - 34)), b)
    return img


# ======================================================================== 3D layers
class Reader:
    def __init__(self, key):
        self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", os.path.join(B3D, key + ".mp4"), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                                  stdout=subprocess.PIPE, bufsize=W * H * 3 * 2)
        self.scr = json.load(open(os.path.join(B3D, key + ".scr.json")))
        self.i = 0

    def next(self):
        buf = self.p.stdout.read(W * H * 3)
        img = Image.frombytes("RGB", (W, H), buf)
        s = self.scr[self.i]; self.i += 1
        return img, s


_thumbs = {}


def thumb(key):
    if key not in _thumbs:
        out = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(B3D, f"TH_{key}.mp4"), "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
        _thumbs[key] = Image.frombytes("RGB", (W, H), out)
    return _thumbs[key]


BLANK = Image.new("RGB", (W, H), (0, 0, 0))


class Scene:
    hud_on = False
    ver = None

    def __init__(self, n, mode):
        self.n, self.mode = n, mode
        self.D = DUR[n]
        self.sfx, self.layers, self.readers, self.cams = [], {}, {}, {}
        self.m, self.tr, self.play = None, None, None
        self.rate = lambda t: 1.0
        self.sim_t, self.dt, self.base, self.scr = 0.0, 0.0, None, None
        self.last_pass = self.last_shot = -9
        self._once, self._fk, self._main, self.cut_t, self.cut_dir = set(), [], None, -9, 1
        self.setup()
        if self.m is not None:
            self.tr = Tracker(self.m)

    def setup(self):
        pass

    def at(self, t, kind):
        self.sfx.append((t, kind))

    def once(self, t, kind):
        k = (round(t, 2), kind)
        if k not in self._once:
            self._once.add(k)
            self.sfx.append((t, kind))

    # -------------------------------------------------- per-frame
    def tick(self, t, dt, frame):
        self.dt, self.t = dt, t
        if self.m is not None:
            sdt = dt * self.rate(t)
            self.sim_t += sdt
            for ev in self.m.step(self.sim_t):
                self.tr.on_event(ev[1], ev[0])
                kind = ev[1]
                if kind == "kick":
                    s = self.m.seg_at(ev[0] + 1e-3)
                    hard = (ev[2] or 0) > 0.8
                    kind = "kick_hard" if hard else "kick"
                    if s and s.team == 0:
                        if hard:
                            self.last_shot = t
                        else:
                            self.last_pass = t
                self.sfx.append((t, kind))
            self.base = self.tr.state(self.sim_t, sdt, t, None)
        _CUR[0] = self
        self._fk = []
        img = self.draw(t, frame)
        if self._fk:
            if self._main is not None and self._fk[0] != self._main and frame > 0:
                self.cut_t, self.cut_dir = t, -self.cut_dir
                self.once(t - 0.12, "whip")
            self._main = self._fk[0]
        if self.mode == "comp":
            if t - self.cut_t < 0.3:
                img = cut_fx(img, (t - self.cut_t) / 0.3, self.cut_dir)
            if self.hud_on:
                self.hud(img, t)
            if self.ver:
                badge(img, self.ver)
            if isinstance(self.n, int) and self.n != 1:
                captions(img, self.n, t)
        return img

    def ctrl(self):
        s = self.m.seg_at(self.sim_t)
        if s and s.team == 0 and s.kind in ("drib", "hold", "pass", "free"):
            return (0, s.rcv)
        (bx, by), _ = self.m.ball(self.sim_t)
        i = min(range(1, 6), key=lambda k: math.hypot(*(self.m.pos[0][k] - (bx, by))))
        return (0, i)

    def game(self, style="pro", cam="tv", zoom=1.0, user="auto", rain=0.0, hype=0.0, key=None, target=None, src=None):
        key = key or f"{style}_{cam if isinstance(cam, str) else 'custom'}"
        key = f"{self.n}_{key}"
        self._fk.append(key)
        if src is None:
            base = self.base or {"t": self.t}
            ball = self.m.ball(self.sim_t)[0] if self.m else (PW / 2, PH / 2)
        else:
            base, ball = src
        if isinstance(cam, dict):
            c = cam
        else:
            co = self.cams.setdefault(key, Camera(cam))
            c = co(ball, self.t, self.dt, zoom=zoom, target=target)
        if self.mode == "export":
            st = dict(base); st.update(cam=c, t=round(self.t, 3), rain=rain, hype=hype)
            if user == "auto" and self.m is not None and src is None:
                u = self.ctrl(); st["u"] = u[0] * 6 + u[1]
            elif isinstance(user, tuple):
                st["u"] = user[0] * 6 + user[1]
            else:
                st["u"] = -1
            self.layers.setdefault(key, {"style": style, "frames": []})["frames"].append(st)
            self.scr = None
            return BLANK.copy()
        if key not in self.readers:
            self.readers[key] = Reader(key)
        img, self.scr = self.readers[key].next()
        return img

    # -------------------------------------------------- HUD: keys, radar, power bar
    def hud(self, img, t):
        if self.m is None or self.base is None:
            return
        u = self.ctrl()
        k = u[0] * 6 + u[1]
        x, y, dr, spd = self.base["p"][k][:4]
        vx, vy = math.cos(dr) * spd, math.sin(dr) * spd
        lit = set()
        if spd > 1.2:
            if vx > 1: lit.add("D")
            if vx < -1: lit.add("A")
            if vy > 1: lit.add("S")
            if vy < -1: lit.add("W")
        if spd > 7.2: lit.add("SHIFT")
        if t - self.last_pass < 0.3: lit.add("E")
        if t - self.last_shot < 0.25: lit.add("SPACE")
        if self.play:
            for (a, b, pw) in self.play.charges:
                if pw >= 0.8 and a <= self.sim_t <= b:
                    lit.add("SPACE")
        x0, y0 = W - 470, 858

        def key_(d, label, bx, by, w=74, h=64, sub=None):
            on = label in lit
            d.rounded_rectangle([bx, by, bx + w, by + h], 12, fill=(255, 214, 40, 245) if on else (15, 17, 24, 200),
                                outline=(255, 255, 255, 230), width=3)
            d.text((bx + w / 2, by + h / 2 - (8 if sub else 0)), label, font=font(26 if len(label) > 1 else 32), fill=(15, 15, 15) if on else WHITE, anchor="mm")
            if sub:
                d.text((bx + w / 2, by + h - 14), sub, font=font(16), fill=(40, 40, 40) if on else (200, 200, 200), anchor="mm")

        def fn(d):
            key_(d, "W", x0 + 84, y0)
            key_(d, "A", x0, y0 + 72); key_(d, "S", x0 + 84, y0 + 72); key_(d, "D", x0 + 168, y0 + 72)
            key_(d, "E", x0 + 268, y0, 74, 64, "PASS")
            key_(d, "SHIFT", x0 + 352, y0, 104, 64, "SPRINT")
            key_(d, "SPACE", x0 + 268, y0 + 72, 188, 64, "SHOOT")
            # radar
            rx, ry, rw, rh = 40, 862, 270, 175
            d.rounded_rectangle([rx - 8, ry - 8, rx + rw + 8, ry + rh + 8], 12, fill=(10, 14, 12, 200))
            d.rectangle([rx, ry, rx + rw, ry + rh], outline=(255, 255, 255, 160), width=2)
            d.line([rx + rw / 2, ry, rx + rw / 2, ry + rh], fill=(255, 255, 255, 120), width=2)
            d.ellipse([rx + rw / 2 - 22, ry + rh / 2 - 22, rx + rw / 2 + 22, ry + rh / 2 + 22], outline=(255, 255, 255, 120), width=2)
            for q, p in enumerate(self.base["p"]):
                col = (60, 130, 255) if q < 6 else (240, 60, 70)
                px_, py_ = rx + p[0] / PW * rw, ry + p[1] / PH * rh
                r = 7 if q == k else 5
                d.ellipse([px_ - r, py_ - r, px_ + r, py_ + r], fill=col, outline=(255, 225, 40) if q == k else None, width=2)
            bx, by = self.base["b"][:2]
            d.ellipse([rx + bx / PW * rw - 4, ry + by / PH * rh - 4, rx + bx / PW * rw + 4, ry + by / PH * rh + 4], fill=WHITE)
        overlay(img, fn)
        # power bar above the player who is about to kick
        if self.play and self.scr:
            for (a, b, pw) in self.play.charges:
                if a <= self.sim_t <= b + 0.12:
                    s = self.m.seg_at(self.sim_t)
                    if s is None:
                        continue
                    q = s.team * 6 + s.rcv
                    hx, hy = self.scr["p"][q][:2]
                    v = min(1, (self.sim_t - a) / max(0.05, b - a)) * pw
                    col = GRN if v < 0.45 else (YEL if v < 0.8 else RED)
                    overlay(img, lambda d: (d.rounded_rectangle([hx - 55, hy - 52, hx + 55, hy - 34], 8, fill=(20, 20, 20, 230), outline=(255, 255, 255, 255), width=2),
                                            d.rounded_rectangle([hx - 52, hy - 49, hx - 52 + 104 * v, hy - 37], 6, fill=col + (255,))))

    def draw(self, t, frame):
        return self.game()


def auto_match(seed, until, start=(45, 34)):
    m = Match(seed)
    b = Play(m, 0, start, 0, 3)
    b.auto(until, seed=seed)
    return m, b


# ======================================================================== scenes
class P1(Scene):
    """Hook: huge words over blurred shots of the final game."""

    def setup(self):
        m = self.m = Match(11)
        b = self.play = Play(m, 0, (40, 34), 0, 3)
        b.auto(4, seed=1); b.attack(8.5, gy=31); b.celebrate(2.5); b.kickoff(1); b.auto(self.D + 1, seed=2)
        for i in range(4):
            self.at(L(1, i), "boom")
        self.at(L(1, 3, 0.2), "riser"); self.at(L(1, 3), "braam"); self.at(L(1, 3) - 0.05, "M:L0")
        self.cards = card(*STAR, special=True)

    def draw(self, t, frame):
        if t < L(1, 1):
            img = blur(self.game("pro", "orbit"), 10, 2.5, 0.45)
            img = zoom(img, 1 + 0.03 * t)
        elif t < L(1, 2):
            img = blur(self.game("pro", "low"), 10, 2.5, 0.35)
        elif t < L(1, 3):
            u = (t - L(1, 2)) / (L(1, 2, 1) - L(1, 2))
            if u < 0.25:
                img = blur(self.game("night", "close", rain=1.0), 10, 2.5, 0.3)
                lab = "3D GRAPHICS"
            elif u < 0.45:
                img = Image.new("RGB", (W, H), (30, 14, 60))
                paste_c(img, self.cards, W / 2, H / 2, 1.6)
                img = blur(img, 10, 2.5, 0.2)
                lab = "PLAYER CARDS"
            elif u < 0.65:
                img = Image.new("RGB", (W, H), (20, 16, 40))
                rays(img, W / 2, H / 2, t, (255, 220, 80), 90)
                paste_c(img, pack_img(), W / 2, H / 2, 1.3)
                img = blur(img, 10, 2.5, 0.2)
                lab = "PACK OPENINGS"
            else:
                img = blur(self.game("pro", "tv"), 10, 2.5, 0.3)
                lab = "LEGENDARY AI"
            img = zoom(img, 1.08 - 0.08 * ((u * 4) % 1))
            b0 = max(f for f in (0, 0.25, 0.45, 0.65) if u >= f)
            pill(img, t, L(1, 2, b0), lab, W / 2, 200, dot=YEL, size=50)
        else:
            img = blur(self.game("pro", "tv"), 10, 2.5, 0.4)
            img = zoom(img, 1 + 0.05 * (t - L(1, 3)))
        for i in range(4):
            img = flash(img, t, L(1, i), 0.12)
        if L(1, 1, 0.5) <= t < L(1, 2):
            pill(img, t, L(1, 1, 0.5), "FC 27?", 470, 190, YEL)
            pill(img, t, L(1, 1, 0.78), "CLAUDE AI", 1450, 190, ORG)
        if t >= L(1, 3, 0.3):
            u = ease_back((t - L(1, 3, 0.3)) / 0.35)
            box = Image.new("RGBA", (760, 330), (0, 0, 0, 0))
            d = ImageDraw.Draw(box)
            d.rounded_rectangle([0, 0, 759, 329], 26, fill=(24, 24, 30), outline=RED, width=5)
            d.text((380, 80), "DELETE GAME?", font=font(70), fill=WHITE, anchor="mm")
            d.text((380, 150), "This can't be undone.", font=font(32, "reg"), fill=(190, 190, 190), anchor="mm")
            d.rounded_rectangle([90, 210, 340, 290], 18, fill=RED); d.text((215, 250), "YES", font=font(44), fill=WHITE, anchor="mm")
            d.rounded_rectangle([420, 210, 670, 290], 18, fill=(70, 70, 80)); d.text((545, 250), "NO", font=font(44), fill=WHITE, anchor="mm")
            paste_c(img, box, W / 2, 300, u)
        big_words(img, 1, t)
        overlay(img, lambda d: (d.rounded_rectangle([40, 40, 470, 96], 28, fill=(0, 0, 0, 170)),
                                d.text((255, 68), "BLURRED UNTIL THE END", font=font(30), fill=WHITE, anchor="mm")))
        if t > self.D - 0.45:
            img = glitch(img, (t - (self.D - 0.45)) / 0.45, frame)
        return img


class P2(Scene):
    def setup(self):
        self.m, self.play = auto_match(21, self.D + 1)
        self.at(L(2, 0, 0.35), "pop"); self.at(L(2, 5), "boom"); self.at(L(2, 5) - 0.05, "M:L2"); self.at(L(2, 5) - 1.6, "riser")
        for j in range(3):
            self.at(L(2, 1, 0.1 + 0.22 * j), "stamp"); self.at(L(2, 2 + j), "whoosh")

    def draw(self, t, frame):
        g = self.game("pro", "orbit")
        if t < L(2, 2):
            img = blur(g, 5, 1.5, 0.35)
            overlay(img, lambda d: d.rectangle([0, 0, 760, H], fill=(8, 10, 18, 200)))
            paste_c(img, text_img("PIXEL STRIKERS", 86, YEL, 8, (20, 20, 60)), 380, 170, ease_back(t / 0.4))
            items = ["PLAY MATCH", "PACKS", "CAREER", "SETTINGS"]
            sel = 0 if t < L(2, 1) else int(t * 1.5) % 4
            for j, s in enumerate(items):
                u = ease_back((t - 0.2 - j * 0.1) / 0.35)
                y = 330 + j * 120
                on = j == sel
                overlay(img, lambda d, y=y, on=on, s=s, u=u: (
                    d.rounded_rectangle([80 - 400 * (1 - u), y - 45, 680 - 400 * (1 - u), y + 45], 16, fill=(255, 214, 40, 240) if on else (25, 28, 40, 220), outline=(255, 255, 255, 200), width=2),
                    d.text((120 - 400 * (1 - u), y), s, font=font(48), fill=(15, 15, 15) if on else WHITE, anchor="lm")))
            pill(img, t, L(2, 0, 0.3), "CLAUDE AI", 1300, 200, ORG)
            pill(img, t, L(2, 0, 0.6), "BUILDS THE GAME", 1300, 330, YEL, 44)
            if t > L(2, 1, 0.05):
                for j, s in enumerate(["NO GAME ENGINE", "NO TEMPLATES", "NO DEVELOPERS"]):
                    stamp(img, t, L(2, 1, 0.1 + 0.22 * j), s, 1320, 500 + j * 110, RED, 56, rot=-5 + j * 4)
                pop(img, "JUST ME + AI", t, L(2, 1, 0.82), 1320, 860, 70, GRN, 7)
            return img
        img = blur(g, 8, 2, 0.55)
        paste_c(img, text_img("THE RULES", 110, YEL, 9), W / 2, 170, ease_back((t - L(2, 2)) / 0.3))
        rules = [("#1", "I CAN'T WRITE ANY CODE"), ("#2", "EVERY FEATURE = ONE MESSAGE"), ("#3", "BEAT LEGENDARY OR DELETE IT")]
        for j, (a, b_) in enumerate(rules):
            t0 = L(2, 2 + j)
            if t >= t0:
                u = ease_back((t - t0) / 0.35)
                yy = 380 + j * 160
                x0 = 360 - 1200 * (1 - u)
                panel(img, [x0, yy - 62, x0 + 1200, yy + 62], 26, (14, 16, 24, 235), RED + (255,) if j == 2 else ORG + (255,))
                d = ImageDraw.Draw(img)
                d.text((x0 + 40, yy), a, font=font(70), fill=YEL, anchor="lm")
                d.text((x0 + 170, yy), b_, font=font(58), fill=WHITE, anchor="lm")
        if t >= L(2, 5):
            img = zoom(img, 1 + 0.15 * ease((t - L(2, 5)) / 0.6))
            img = flash(img, t, L(2, 5), 0.2)
            pop(img, "LET'S GO", t, L(2, 5), W / 2, 860, 150, YEL, 12)
        return img


class P3(Scene):
    ver = "v0.1"

    def setup(self):
        self.cut = L(3, 1, 0.62)
        self.at(self.cut, "boom"); self.at(self.cut, "M:CUT"); self.at(L(3, 2), "scratch"); self.at(L(3, 3), "M:L0")
        for j in range(3):
            self.at(L(3, 2, 0.05 + 0.3 * j), "stamp")

    def draw(self, t, frame):
        if t < self.cut:
            img = Image.new("RGB", (W, H), (18, 18, 20))
            msgs = ([(L(3, 0, 0.12), "you", "Make me a football game.", "type"), (L(3, 1, 0.1), "ai", "", "think")] if t < L(3, 1, 0.45)
                    else [(0, "you", "Make me a football game.", "show"), (L(3, 1, 0.45), "ai", "Done! Here is your football game:", "text")])
            chat(img, t, msgs)
            return zoom(img, 1 + 0.3 * ease(t / self.cut), 960, 330)
        img = self.game("empty", "high", zoom=1 + 0.04 * (t - self.cut))
        img = flash(img, t, self.cut, 0.25)
        for j, s in enumerate(["NO PLAYERS", "NO BALL", "NO GOALS"]):
            stamp(img, t, L(3, 2, 0.05 + 0.3 * j), s, 520 + j * 440, 420 + (j % 2) * 120, RED, 76, rot=-8 + j * 6)
        pop(img, "...IT'S A PITCH. TECHNICALLY.", t, L(3, 3, 0.3), W / 2, 760, 70, WHITE, 7)
        pop(img, "STEP 1", t, self.cut + 0.2, 160, 150, 60, YEL, 6)
        return img


class P4(Scene):
    ver, hud_on = "v0.2", True

    def setup(self):
        m = self.m = Match(41)
        m.idle = True
        m.frozen = {(1, i) for i in range(6)} | {(0, i) for i in (0, 1, 2, 3, 5)}
        b = self.play = Play(m, 0, (55, 30), 0, 4)
        b.hold(L(4, 1, 0.1))
        b.free(L(4, 1, 1) + 0.4 - b.t, (14, -24))
        b.drib(max(0.3, L(4, 2) - b.t), 2, 0)
        while b.t < L(4, 3):
            b.drib(0.45, 4, 5 if int(b.t * 2.2) % 2 else -5)
        c = b.p.copy() + (0, 6)
        T = L(4, 4) - b.t
        for k in range(22):
            a = -math.pi / 2 + 4 * math.pi * (k + 1) / 22
            b.drib_to(T / 22, c + (6 * math.cos(a), 6 * math.sin(a)))
        b.drib(self.D - b.t + 1, 10, 0)

    def draw(self, t, frame):
        if L(4, 3) <= t < L(4, 4, 0.5):
            img = self.game("basic", "close", user=(0, 4))
        else:
            img = self.game("basic", "tv", zoom=1.25, user=(0, 4))
        toast(img, t, 0.3, "add players and a ball that moves like a real ball", 3.4)
        b = [ts for ts, k in self.sfx if k == "bounce"]
        if b:
            pop(img, "BOUNCE!", t, b[0], W / 2, 220, 80, YEL, 8, dur=1.3)
        pop(img, "ME, FOR 20 MINUTES:", t, L(4, 3), W / 2, 210, 64, WHITE, 7, dur=L(4, 4) - L(4, 3))
        return img


class P5(Scene):
    ver, hud_on = "v0.3", False

    def setup(self):
        m = self.m = Match(51)
        m.idle = True
        m.frozen = {(1, i) for i in range(6)} | {(0, i) for i in (0, 1, 2, 3, 5)}
        b = self.play = Play(m, 0, (60, 34), 0, 4)
        b.drib(L(5, 0, 0.3), 4, 0)
        self.kick = b.t
        b.ev("kick", 1.0)
        self.fix = L(5, 3, 0.45)
        b._seg(self.fix - b.t, (75, 10), "space")
        b.p = np.array((62.0, 34.0))
        b._seg(1.0, (62, 34), "drop")
        b.hold(self.D)
        self.space0 = self.kick + 1.2
        self.at(self.kick, "rocket"); self.at(self.space0, "glitch"); self.at(self.fix, "whoosh"); self.at(self.fix + 0.9, "stamp")
        self.at(self.space0, "M:L0"); self.at(self.space0 + 0.1, "scratch"); self.at(self.fix, "M:L2"); self.at(self.fix + 0.9, "success")

    def draw(self, t, frame):
        if t < self.space0:
            if t < self.kick:
                img = self.game("basic", "tv", zoom=1.3, user=(0, 4))
            else:
                img = self.game("basic", "low", user=(0, 4), target=(62, 34))
                img = glitch(img, (t - self.kick) / (self.space0 - self.kick) * 0.9, frame)
            return img
        if t < self.fix:
            img = space_img(t - self.space0)
            pop(img, "IT LEFT THE PLANET", t, L(5, 1, 0.45), W / 2, 200, 88, YEL, 8)
            if t >= L(5, 2):
                img = blur(img, 4, 1, 0.3)
                chat(img, t, [(L(5, 2, 0.1), "you", "the ball is going to space, please fix it", "type"),
                              (L(5, 3, 0.05), "ai", "Fixed! The ball now stays on Earth.", "text")])
            return glitch(img, max(0, 1 - (t - self.space0) / 0.4), frame)
        img = self.game("basic", "tv", zoom=1.3, user=(0, 4))
        img = flash(img, t, self.fix, 0.2)
        stamp(img, t, self.fix + 0.9, "FIXED", W / 2, 300, GRN, 120, rot=-6)
        return img


class P6(Scene):
    ver, hud_on = "v0.4", True

    def setup(self):
        m = self.m = Match(61)
        m.frozen = {(1, i) for i in range(6)}
        b = self.play = Play(m, 0, (35, 30), 0, 3)
        b.drib(0.8, 3, 0)
        b.pass_(1, 0.9, power=0.25); b.drib(0.5, 2, 0)
        b.pass_(3, 0.9, power=0.3); b.drib(0.5, 3, 0)
        b.pass_(4, 1.0, power=0.35)
        b.drib(max(0.4, L(6, 2, 0.1) - b.t), 4, 2)
        b.pass_(5, 0.9, power=0.2)
        b.drib(0.3, 2, 0)
        b.pass_(4, 1.1, (80, 30), power=0.9, h=1.5)
        self.goal = L(6, 3, 0.8)
        b.drib(max(0.3, self.goal - 0.9 - b.t), 3, 1)
        b.shoot(0.9, 31.0, "goal", h=1.2)
        b.celebrate(self.D)
        self.at(self.goal - 1.6, "riser")

    def draw(self, t, frame):
        if t < self.goal - 1.1:
            img = self.game("basic", "tv", zoom=1.2)
        elif t < self.goal + 0.4:
            img = self.game("basic", "goal", target=(PW, 34))
        else:
            img = self.game("basic", "close")
        toast(img, t, 0.3, "add passing and shooting with a power bar", 3.2)
        pop(img, "TAP = SHORT PASS", t, L(6, 2), 560, 200, 60, GRN, 6, dur=L(6, 2, 0.5) - L(6, 2) + 0.4)
        pop(img, "HOLD = ROCKET", t, L(6, 2, 0.55), 1360, 200, 60, RED, 6, dur=1.6)
        if t >= self.goal:
            img = shake(flash(img, t, self.goal, 0.3), t, self.goal)
            pop(img, "GOAL!", t, self.goal, W / 2, 330, 220, YEL, 14)
            pop(img, "MY FIRST GOAL EVER", t, self.goal + 0.6, W / 2, 510, 64, WHITE, 7)
        pop(img, "CHAMPIONS LEAGUE CELEBRATION", t, L(6, 4, 0.4), W / 2, 760, 66, YEL, 7)
        return img


class P7(Scene):
    ver, hud_on = "v0.5", True

    def setup(self):
        m = self.m = Match(71)
        b = self.play = Play(m, 0, (35, 34), 0, 3)
        b.ev("swarm", (1, True), 0.0)
        b.auto(L(7, 2, 0.5), seed=3, zone=(25, 60))
        b.ev("swarm", (1, False), L(7, 2, 0.5))
        b.auto(L(7, 3), seed=4, zone=(40, 70))
        shots = [L(7, 3, 0.45), L(7, 4, 0.12), L(7, 4, 0.8)]
        for j, ts in enumerate(shots):
            b.attack(ts, gy=[31, 36.5, 33][j], result="save", spot=(78, [26, 40, 30][j]))
            if j < 2:
                b.lose(4, 0.8, (62, 34))
        b.drib(self.D - b.t + 1, 3, 0)
        self.saves = [e[0] for e in m.events if e[1] == "save"]

    def draw(self, t, frame):
        near = [s for s in self.saves if s - 1.0 <= t < s + 0.7]
        img = self.game("basic", "goal", target=(PW, 34)) if near else self.game("basic", "tv", zoom=1.15)
        toast(img, t, 0.3, "add an enemy team that actually plays", 3.0)
        if t < L(7, 2, 0.5):
            pop(img, "AI DIFFICULTY: KIDS AT SCHOOL", t, L(7, 1, 0.2), W / 2, 200, 62, RED, 6)
        toast(img, t, L(7, 2, 0.15), "give them positions: defenders stay back", 2.8)
        if L(7, 2, 0.5) <= t < L(7, 3) and self.scr:
            names = {7: "DEF", 8: "DEF", 9: "MID", 10: "ATT", 11: "ATT"}
            for q, nm in names.items():
                hx, hy, vis = self.scr["p"][q][:3]
                if vis:
                    overlay(img, lambda d, hx=hx, hy=hy, nm=nm: (d.rounded_rectangle([hx - 38, hy - 58, hx + 38, hy - 22], 8, fill=(226, 52, 64, 230)),
                                                                 d.text((hx, hy - 40), nm, font=font(24), fill=WHITE, anchor="mm")))
        saves = [ts for ts, k in self.sfx if k == "save"]
        for ts in saves:
            pop(img, "SAVED!", t, ts, W - 380, 300, 100, YEL, 9, dur=1.2)
        if saves:
            panel(img, [W / 2 - 160, 130, W / 2 + 160, 200], 18)
            ImageDraw.Draw(img).text((W / 2, 165), f"SAVES: {len(saves)}", font=font(46), fill=WHITE, anchor="mm")
        toast(img, t, L(7, 4, 0.5), "make the goalkeeper a little bit worse", 3.0)
        return img


class P8(Scene):
    def setup(self):
        self.m, self.play = auto_match(81, self.D + 1)
        self.cuts = [L(8, 1, f) for f in (0.35, 0.55, 0.72, 0.88)]
        self.paint = L(8, 2, 0.62)
        for c in self.cuts:
            self.at(c, "boom")
        self.at(self.cuts[0] - 0.05, "M:L2"); self.at(L(8, 2) - 0.05, "M:L0"); self.at(self.paint - 0.05, "M:L2")
        self.at(self.paint, "whoosh"); self.at(L(8, 3, 0.45), "whoosh")

    def draw(self, t, frame):
        if t < L(8, 1, 0.35):
            img = self.game("basic", "tv", zoom=1.1)
            pop(img, "1995 GRAPHICS", t, L(8, 0, 0.5), W / 2, 210, 90, WHITE, 8)
            toast(img, t, L(8, 1), "make it next-level 3D", 2.0)
            return img
        if t < L(8, 2):
            j = sum(1 for c in self.cuts if t >= c) - 1
            cam = ["low", "close", "orbit", "goal"][j]
            img = self.game("pro", cam, target=(PW, 34) if cam == "goal" else None)
            img = flash(img, t, self.cuts[j], 0.18)
            for q, nm in enumerate(["+ 3D STADIUM", "+ SHADOWS", "+ CROWD", "+ LIGHTS"][:j + 1]):
                pop(img, nm, t, self.cuts[q], 330, 230 + q * 95, 56, GRN, 6)
            return img
        if t < L(8, 3):
            g = self.game("graybox", "orbit")
            if t < self.paint:
                img = g
                pop(img, "GRAYBOX MODEL", t, L(8, 2, 0.1), W / 2, 170, 90, WHITE, 9)
            else:
                p = self.game("pro", "orbit", key="pro_orbit2")
                x = int(W * ease((t - self.paint) / 0.8))
                img = g.copy(); img.paste(p.crop((0, 0, x, H)), (0, 0))
                overlay(img, lambda d: d.rectangle([x - 4, 0, x + 4, H], fill=(255, 255, 255, 255)))
                pop(img, "PAINTED", t, self.paint + 0.3, W / 2, 170, 100, YEL, 9)
            return img
        old = self.game("basic", "tv")
        new = self.game("pro", "tv")
        sx = W if t < L(8, 3, 0.45) else W - W * ease((t - L(8, 3, 0.45)) / 0.8)
        if t >= L(8, 4):
            return_img = new
            pop(return_img, "SAME GAME. A FEW MESSAGES LATER.", t, L(8, 4, 0.2), W / 2, 180, 66, WHITE, 7)
            return return_img
        img = old.copy()
        if sx < W:
            img.paste(new.crop((int(sx), 0, W, H)), (int(sx), 0))
            overlay(img, lambda d: d.rectangle([sx - 4, 0, sx + 4, H], fill=(255, 255, 255, 255)))
        pop(img, "BEFORE", t, L(8, 3, 0.1), 300, 170, 90, WHITE, 8)
        if sx < W - 300:
            pop(img, "AFTER", t, L(8, 3, 0.6), W - 300, 170, 90, YEL, 8)
        return img


class P9(Scene):
    ver, hud_on = "v0.8", True

    def setup(self):
        m = self.m = Match(91)
        b = self.play = Play(m, 0, (50, 30), 0, 3)
        b.auto(L(9, 1, 0.3), seed=9, zone=(40, 70))
        self.goal = L(9, 1, 0.78)
        b.attack(self.goal, gy=35.5)
        b.celebrate(self.D)
        self.rain0 = L(9, 1, 0.12)
        self.at(0.5, "power_on"); self.at(self.goal - 1.5, "riser")

    def draw(self, t, frame):
        rain = 0 if t < self.rain0 else min(1, (t - self.rain0) / 0.6)
        img = self.game("night", "close" if t > self.goal + 0.3 else "tv", zoom=1.1, rain=rain)
        lit = ease((t - 0.5) / 0.5)
        if lit < 1:
            img = Image.blend(Image.new("RGB", (W, H), (0, 0, 0)), img, 0.12 + 0.88 * lit)
        toast(img, t, 0.15, "add night matches with floodlights", 2.6)
        stamp(img, t, self.rain0, "+ RAIN", 300, 230, (120, 180, 255), 76)
        if t >= self.goal:
            img = shake(flash(img, t, self.goal, 0.25), t, self.goal)
            pop(img, "GOAL!", t, self.goal, W / 2, 330, 190, YEL, 12, dur=1.6)
            pop(img, "+ CELEBRATIONS", t, self.goal + 0.5, 1560, 230, 64, GRN, 7)
        pop(img, "IT FELT LIKE CHEATING", t, L(9, 2, 0.5), W / 2, 780, 74, WHITE, 7)
        return img


class P10(Scene):
    def setup(self):
        self.m, self.play = auto_match(101, self.D + 1)
        self.cards = [card(n, p, r, s) for n, p, r, s in CARDS]
        self.star = card(*STAR, special=True)
        self.open = L(10, 4, 0.05)
        self.at(self.open, "reveal"); self.at(self.open, "drum_roll"); self.at(self.open, "boom")
        self.at(L(10, 2) - 0.05, "M:L1"); self.at(L(10, 3), "M:CUT"); self.at(self.open - 0.05, "M:L2")
        for j in range(3):
            self.at(L(10, 0, 0.5) + j * 0.25, "card")

    def draw(self, t, frame):
        img = blur(self.game("night", "orbit"), 8, 2, 0.45)
        overlay(img, lambda d: d.rectangle([0, 0, W, H], fill=(60, 20, 110, 90)))
        if t < L(10, 2):
            for j, im in enumerate(self.cards):
                t0 = L(10, 0, 0.5) + j * 0.25
                if t < t0:
                    continue
                u = ease_back((t - t0) / 0.4)
                hi = L(10, 1, 0.35 + 0.18 * j) <= t < L(10, 1, 0.53 + 0.18 * j)
                paste_c(img, im, W / 2 + (j - 1) * 380, 540 + (1 - u) * 600, 1.15 + (0.12 if hi else 0), rot=(1 - j) * 6)
            toast(img, t, 0.15, "add player cards with ratings", L(10, 0, 0.45) - 0.15)
            pop(img, "MY OWN PLAYER CARDS", t, L(10, 0, 0.5), W / 2, 130, 84, YEL, 8)
            return img
        if t < self.open:
            u = t - L(10, 2)
            g = min(1, u / 4)
            sh = g * 16
            r = random.Random(frame)
            x, y = W / 2 + r.uniform(-sh, sh), 500 + r.uniform(-sh, sh)
            rays(img, x, y, t, (255, 220, 80), 70 * g)
            paste_c(img, pack_img(), x, y, 1.1 + 0.06 * math.sin(u * 20) * g)
            pop(img, "COME ON...", t, L(10, 3, 0.3), W / 2, 900, 84, WHITE, 8)
            return img
        img = flash(img, t, self.open, 0.5)
        rays(img, W / 2, 500, t, (190, 120, 255), 80, 16, 25)
        paste_c(img, self.star, W / 2, 500, 1.4 * ease_back((t - self.open) / 0.5))
        pop(img, "91 RATED!", t, self.open + 0.4, W / 2, 110, 96, YEL, 9)
        pop(img, "NEW CAPTAIN", t, L(10, 4, 0.6), W / 2, 900, 84, WHITE, 8)
        return img


class P11(Scene):
    ver, hud_on = "v0.9", True

    def setup(self):
        m = self.m = Match(111)
        b = self.play = Play(m, 0, (40, 34), 0, 3)
        b.auto(L(11, 1, 0.1), seed=11, zone=(35, 70))
        self.goal = L(11, 1, 0.45)
        b.attack(self.goal, gy=32.5)
        b.celebrate(self.D)
        self.lines = [(2.5, "What a ball down the wing!"), (L(11, 1, 0.1), "He's through on goal..."), (self.goal, "GOAL! WHAT A FINISH!"), (L(11, 2, 0.2), "The crowd goes wild!")]
        self.at(self.goal, "horn")

    def draw(self, t, frame):
        p, _ = self.m.ball(self.sim_t)
        hype = min(1, max(0.1, (p[0] - 30) / 70)) if t < self.goal else 1.0
        img = self.game("pro", "close" if t > self.goal + 0.2 else "tv", zoom=1.1, hype=hype)
        panel(img, [W - 130, 250, W - 50, 800], 20)
        d = ImageDraw.Draw(img)
        h = 520 * hype * (0.93 + 0.07 * math.sin(t * 13))
        d.rounded_rectangle([W - 114, 785 - h, W - 66, 785], 12, fill=GRN if hype < 0.5 else (YEL if hype < 0.85 else RED))
        d.text((W - 90, 225), "CROWD", font=font(28), fill=WHITE, anchor="mm")
        toast(img, t, 0.1, "add a crowd, a goal horn and commentary", 2.35)
        line = [s for (ts, s) in self.lines if t >= ts]
        if line:
            panel(img, [460, 120, 1460, 200], 20, (10, 12, 30, 230), YEL + (255,))
            d.text((500, 160), "COMMENTARY:", font=font(30), fill=YEL, anchor="lm")
            d.text((760, 160), line[-1], font=font(40, "reg"), fill=WHITE, anchor="lm")
        if t >= self.goal:
            img = shake(flash(img, t, self.goal, 0.25), t, self.goal)
            pop(img, "GOAL!", t, self.goal, W / 2, 420, 190, YEL, 12, dur=1.8)
        return img


def walk_state(t, t_end):
    """Two lines of players walking out of the tunnel toward the pitch."""
    ycap = PH + 15 - 1.7 * t
    ps = []
    for tm in (0, 1):
        for i in range(6):
            k = 5 - i
            y = ycap - k * 1.8 - 1.0 + tm * 0.5
            x = 51.4 if tm == 0 else 53.6
            if tm == 0 and i == 5:
                y = ycap; x = 52.3
            ps.append([x, y, -math.pi / 2, 1.7, y * 1.25, 0, 0, 0])
    cam = {"p": [52.9, 2.1, ycap + 4.8], "l": [52.4, 1.5, ycap - 8], "fov": 56}
    return {"t": round(t, 3), "p": ps, "b": [PW / 2, PH / 2, 0, 0], "u": -1}, cam


class P12(Scene):
    ver, hud_on = "v1.0", True

    def build(self, m):
        b = Play(m, 0, (PW / 2, PH / 2), 1, 3)
        self.wend = L(12, 1, 0.2)
        b.hold(self.wend + 0.6)
        b.ev("whistle", None, self.wend + 0.3)
        g1 = L(12, 3, 0.75)
        b.attack(g1, gy=36, result="goal")
        b.celebrate(max(0.3, L(12, 4, 0.05) - b.t))
        b.kickoff(0, 0.3)
        g2 = L(12, 4, 0.66)
        b.attack(g2, gy=31.5, result="goal")
        b.celebrate(max(0.3, L(12, 5) - b.t))
        b.kickoff(1, 0.3)
        post = L(12, 5, 0.82)
        b.attack(post, result="post")
        b.auto(L(12, 7, 0.05), seed=12, zone=(35, 70))
        g3 = L(12, 7, 0.4)
        b.attack(g3, gy=33.0, result="goal", h=2.2)
        b.celebrate(self.D)
        return b, [g1, g2, post, g3]

    def setup(self):
        self.m = Match(121)
        self.play, self.keys = self.build(self.m)
        self.m2 = Match(121)
        self.build(self.m2)
        self.tr2 = Tracker(self.m2)
        self.m2t = 0.0
        g3 = self.keys[3]
        self.r0, self.r1 = g3 + 1.5, g3 + 1.5 + 3.4
        self.ft = self.r1
        self.half = L(12, 5)
        self.at(self.ft, "whistle_end"); self.at(self.r0, "whoosh")
        self.at(0.6, "chant"); self.at(self.wend - 0.05, "M:L2")
        self.at(L(12, 6) - 0.05, "M:CUT"); self.at(L(12, 6), "heartbeat"); self.at(self.keys[3] - 0.05, "M:L2")
        self.at(self.keys[3] + 0.1, "horn"); self.at(self.ft + 0.6, "applause"); self.at(self.ft + 0.3, "level_up")
        for k in self.keys:
            self.at(k - 1.6, "riser")
        self.at(0.2, "crowd_swell")

    def clock(self, t):
        keys = [(0, 0), (self.wend, 0), (self.keys[0], 11), (self.half - 0.01, 38), (self.half, 46), (L(12, 6), 76), (L(12, 6, 0.3), 89), (self.keys[3], 90.6), (self.D, 91)]
        for (a, ma), (b, mb) in zip(keys, keys[1:]):
            if a <= t < b:
                return ma + (mb - ma) * (t - a) / max(1e-6, b - a)
        return 91

    def hud(self, img, t):
        if t >= self.wend and t < self.r0:
            super().hud(img, t)

    def draw(self, t, frame):
        if t < self.wend:
            st, cam = walk_state(t, self.wend)
            img = self.game("pro", cam, key="walk", src=(st, (PW / 2, PH / 2)))
            toast(img, t, 0.25, "add a real walkout from the tunnel", 2.9)
            pop(img, "THE WALKOUT", t, 3.25, W / 2, 200, 100, YEL, 9)
            if t > self.wend - 0.3:
                img = flash(img, t, self.wend - 0.3, 0.3)
            return img
        if self.r0 <= t < self.r1:
            target = self.keys[3] - 1.4 + (t - self.r0) * 0.5
            self.m2.step(target)
            st = self.tr2.state(target, target - self.m2t if self.m2t else 0, t, None)
            self.m2t = target
            img = self.game("pro", "low", key="replay", src=(st, self.m2.ball(target)[0]))
            img = flash(img, t, self.r0, 0.25)
            overlay(img, lambda d: (d.rounded_rectangle([60, 60, 330, 130], 18, fill=(200, 30, 40, 235)), d.text((195, 95), "REPLAY", font=font(46), fill=WHITE, anchor="mm")))
            pop(img, "SLOW MO", t, self.r0 + 0.2, W - 260, 95, 50, WHITE, 6)
            return img
        near = [k for k in self.keys if k - 1.0 <= t < k + 1.2]
        if near:
            img = self.game("pro", "goal", target=(PW if near[0] != self.keys[0] and near[0] != self.keys[2] else 0, 34))
        else:
            img = self.game("pro", "tv", zoom=1.12, hype=0.6)
        d = ImageDraw.Draw(img)
        mins = self.clock(t)
        sc = self.m.score
        panel(img, [40, 30, 560, 110], 16, (10, 12, 22, 235))
        d.rectangle([60, 48, 74, 92], fill=HOME)
        d.text((90, 70), "PXS", font=font(40), fill=WHITE, anchor="lm")
        d.text((250, 70), f"{sc[0]} - {sc[1]}", font=font(44), fill=YEL, anchor="mm")
        d.text((330, 70), "CPU", font=font(40), fill=WHITE, anchor="lm")
        d.rectangle([425, 48, 439, 92], fill=AWAY)
        d.text((500, 70), f"{int(mins):02d}:{int((mins % 1) * 60):02d}", font=font(30), fill=WHITE, anchor="mm")
        panel(img, [W - 640, 30, W - 320, 88], 16, (140, 20, 30, 235))
        d.text((W - 480, 59), "LEGENDARY", font=font(36), fill=WHITE, anchor="mm")
        pop(img, "FINAL TEST", t, self.wend + 0.1, W / 2, 400, 150, YEL, 12, dur=1.6)
        for j, g in enumerate([self.keys[0], self.keys[1], self.keys[3]]):
            if t >= g:
                img = shake(flash(img, t, g, 0.25, (255, 60, 60) if j == 0 else (255, 255, 255)), t, g)
                pop(img, "THEY SCORE..." if j == 0 else "GOAL!", t, g, W / 2, 400, 130 if j == 0 else 200, RED if j == 0 else YEL, 12, dur=1.5)
        pop(img, "2ND HALF", t, self.half, W / 2, 300, 110, WHITE, 10, dur=1.3)
        if t >= self.keys[2]:
            img = shake(img, t, self.keys[2], 0.3, 10)
        pop(img, "POST!", t, self.keys[2], W / 2, 400, 160, WHITE, 12, dur=1.2)
        if L(12, 6) <= t < self.keys[3]:
            pop(img, "LAST CHANCE", t, L(12, 6, 0.3), W / 2, 230, 96, RED, 9)
        if t >= self.ft:
            img = blur(img, 6, 2, 0.4)
            pop(img, "FULL TIME", t, self.ft, W / 2, 360, 120, WHITE, 10)
            pop(img, "PXS 2 - 1 CPU", t, self.ft + 0.3, W / 2, 520, 160, YEL, 12)
            pop(img, "LEGENDARY BEATEN", t, self.ft + 0.7, W / 2, 690, 86, GRN, 8)
        return img


class P13(Scene):
    def setup(self):
        self.m, self.play = auto_match(131, self.D + 1)
        self.at(L(13, 0, 0.4), "stamp"); self.at(L(13, 2), "whoosh"); self.at(L(13, 2) - 0.05, "M:L1"); self.at(L(13, 4) - 0.05, "M:L2"); self.at(L(13, 4), "boom")

    def draw(self, t, frame):
        if t < L(13, 2):
            img = blur(self.game("pro", "tv"), 8, 2, 0.55)
            pop(img, "BETTER THAN FC 27?", t, 0.2, W / 2, 140, 96, WHITE, 8)
            stamp(img, t, L(13, 0, 0.4), "NO", W / 2, 300, RED, 130, rot=-6)
            for j, (a, b_, col) in enumerate([("THEM", "100s OF DEVELOPERS + YEARS", RED), ("ME", "0 CODING SKILLS + 1 AI", GRN)]):
                t0 = L(13, 0, 0.7) if j == 0 else L(13, 1, 0.1)
                if t >= t0:
                    u = ease_back((t - t0) / 0.35)
                    x = 480 + j * 960
                    panel(img, [x - 420, 440, x + 420, 760], 28, (14, 16, 24, 235), col + (255,))
                    paste_c(img, text_img(a, 96, col, 0), x, 530, u)
                    paste_c(img, text_img(b_, 44, WHITE, 0), x, 660, u)
            return img
        if t < L(13, 3):
            left = self.game("empty", "high")
            right = self.game("pro", "tv")
            img = Image.new("RGB", (W, H), (12, 12, 16))
            img.paste(left.resize((900, 506), Image.BILINEAR), (40, 300)); img.paste(right.resize((900, 506), Image.BILINEAR), (980, 300))
            pop(img, "DAY 1", t, L(13, 2), 490, 230, 86, WHITE, 8)
            pop(img, "FINAL", t, L(13, 2, 0.45), 1430, 230, 86, YEL, 8)
            return img
        img = self.game("pro", "orbit")
        pop(img, "VERSION 1.0", t, L(13, 4), W / 2, 200, 120, YEL, 10)
        return img


class P14(Scene):
    def setup(self):
        self.m, self.play = auto_match(141, self.D + 1)
        self.click = L(14, 2, 0.35)
        self.at(self.click, "pop")

    def draw(self, t, frame):
        img = blur(self.game("pro", "orbit"), 8, 2, 0.55)
        pop(img, "PART 2?", t, 0.2, W / 2, 190, 170, YEL, 12)
        for j, s in enumerate(["ONLINE MULTIPLAYER", "CAREER MODE", "WORLD CUP"]):
            pop(img, s, t, L(14, 0, 0.45 + 0.17 * j), W / 2, 390 + j * 95, 64, WHITE, 6)
        pop(img, "COMMENT WHAT I SHOULD ADD", t, L(14, 1, 0.2), W / 2, 700, 62, GRN, 6)
        if t >= L(14, 2):
            u = ease_back((t - L(14, 2)) / 0.4)
            done = t >= self.click
            box = Image.new("RGBA", (520, 120), (0, 0, 0, 0))
            bd = ImageDraw.Draw(box)
            bd.rounded_rectangle([0, 0, 519, 119], 60, fill=(90, 90, 90) if done else (230, 30, 40))
            bd.text((260, 60), "SUBSCRIBED" if done else "SUBSCRIBE", font=font(56), fill=WHITE, anchor="mm")
            paste_c(img, box, W / 2, 850, u * (0.9 if self.click <= t < self.click + 0.12 else 1))
            k = ease((t - L(14, 2)) / (self.click - L(14, 2)))
            cx, cy = W / 2 + 120 + 300 * (1 - k), 870 + 200 * (1 - k)
            ImageDraw.Draw(img).polygon([(cx, cy), (cx, cy + 60), (cx + 16, cy + 46), (cx + 30, cy + 74), (cx + 40, cy + 69), (cx + 27, cy + 42), (cx + 46, cy + 42)], fill=WHITE, outline=(0, 0, 0))
        if t > self.D - 1.0:
            img = Image.blend(img, Image.new("RGB", (W, H), (0, 0, 0)), min(1, (t - self.D + 1.0)))
        return img


# ---------------------------------------------------------------- STEP grids + thumbnails
STEPS = [("PITCH", "empty"), ("PLAYERS", "basic"), ("BALL TO SPACE", "SPACE"), ("PASS + SHOOT", "basic_close"), ("AI OPPONENTS", "basic_high"),
         ("GRAYBOX", "graybox"), ("3D STADIUM", "pro_low"), ("NIGHT + RAIN", "night"), ("CARDS + PACKS", "CARD"), ("FINAL TEST", None)]


class TH(Scene):
    """One still per build step, rendered once and reused by the STEP grids."""
    SHOTS = [("empty", "empty", "high"), ("basic", "basic", "tv"), ("basic_close", "basic", "close"), ("basic_high", "basic", "high"),
             ("graybox", "graybox", "orbit"), ("pro_low", "pro", "low"), ("night", "night", "close")]

    def setup(self):
        self.m, self.play = auto_match(5, 12)

    def tick(self, t, dt, frame):
        self.m.step(5.0); self.sim_t = 5.0; self.t = 0; self.dt = 0
        self.base = self.tr.state(5.0, 0, 0, None)
        for key, style, cam in self.SHOTS:
            self.game(style, cam, key=key, rain=1.0 if style == "night" else 0)
        return BLANK


def step_img(j):
    lab, src = STEPS[j]
    if src is None:
        im = Image.new("RGB", (W, H), (30, 30, 36))
        ImageDraw.Draw(im).text((W / 2, H / 2), "?", font=font(500), fill=YEL, anchor="mm")
    elif src == "SPACE":
        im = space_img(1.0)
    elif src == "CARD":
        im = Image.new("RGB", (W, H), (60, 24, 110))
        paste_c(im, card(*STAR, special=True), W / 2, H / 2, 2.0)
    else:
        im = thumb(src)
    return im.resize((330, 186), Image.BILINEAR).convert("RGBA")


class G(Scene):
    def __init__(self, n, mode):
        self.upto = {"G1": (1, 4), "G2": (4, 7), "G3": (7, 10)}[n]
        super().__init__(n, mode)

    def setup(self):
        a, b = self.upto
        for j in range(a, b):
            self.at(0.5 + (j - a) * 0.45, "pop")
        self.at(0.15, "whoosh")

    def draw(self, t, frame):
        img = Image.new("RGB", (W, H), (22, 23, 27))
        if self.mode != "comp":
            return img
        a, b = self.upto
        d = ImageDraw.Draw(img)
        d.text((W / 2, 140), "THE BUILD SO FAR", font=font(70), fill=WHITE, anchor="mm")
        for j in range(10):
            col, row = j % 5, j // 5
            x, y = 85 + col * 360, 330 + row * 330
            if j < a:
                paste_c(img, self.thumbs(j), x + 165, y + 93)
            elif j < b:
                t0 = 0.5 + (j - a) * 0.45
                if t >= t0:
                    paste_c(img, self.thumbs(j), x + 165, y + 93, ease_back((t - t0) / 0.3))
                    if t < t0 + 0.6:
                        ov = Image.new("RGBA", (346, 202), (0, 0, 0, 0))
                        ImageDraw.Draw(ov).rounded_rectangle([0, 0, 345, 201], 10, outline=YEL + (255,), width=6)
                        img.paste(ov, (x - 8, y - 8), ov)
            else:
                d.rounded_rectangle([x, y, x + 330, y + 186], 10, outline=(60, 60, 70), width=3)
            if j < b or j >= b:
                d.text((x + 165, y + 222), f"STEP {j + 1}", font=font(30), fill=YEL if a <= j < b else (200, 200, 200), anchor="mm")
                d.text((x + 165, y + 258), STEPS[j][0] if j < b else "???", font=font(22), fill=(170, 170, 170), anchor="mm")
        if t > self.D - 0.7:
            j = b - 1
            col, row = j % 5, j // 5
            img = zoom(img, 1 + 3.5 * ease((t - self.D + 0.7) / 0.7) ** 2, 85 + col * 360 + 165, 330 + row * 330 + 93)
        return img

    _cache = {}

    def thumbs(self, j):
        if j not in G._cache:
            G._cache[j] = step_img(j)
        return G._cache[j]


SCENES = {1: P1, 2: P2, 3: P3, 4: P4, 5: P5, 6: P6, 7: P7, 8: P8, 9: P9, 10: P10, 11: P11, 12: P12, 13: P13, 14: P14, "G1": G, "G2": G, "G3": G, "TH": TH}


# ======================================================================== passes
def run_scene(args):
    n, mode, preview = args
    sc = SCENES[n](n, mode)
    nf = max(1, int(round(sc.D * FPS)))
    tag = n if isinstance(n, str) else f"{n:02d}"
    ff = None
    pv = set(int(nf * f) for f in (0.1, 0.3, 0.5, 0.7, 0.9)) if preview else set()
    if mode == "comp" and not preview:
        os.makedirs(os.path.join(BUILD, "parts"), exist_ok=True)
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                               "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", os.path.join(BUILD, "parts", f"{tag}.mp4")], stdin=subprocess.PIPE)
    for f in range(nf):
        t = f / FPS
        img = sc.tick(t, 1 / FPS if f else 0, f)
        if mode == "comp":
            if f < 9 and n not in (1, "TH"):           # zoom-blur punch at every scene start
                k = 1 - f / 9
                img = zoom(img, 1 + 0.12 * k * k)
            if ff:
                ff.stdin.write(img.convert("RGB").tobytes())
            if f in pv:
                img.resize((960, 540)).save(os.path.join(BUILD, f"prev_{tag}_{f:04d}.jpg"), quality=85)
    if ff:
        ff.stdin.close(); ff.wait()
    if mode == "export":
        os.makedirs(B3D, exist_ok=True)
        for key, layer in sc.layers.items():
            s = json.dumps(layer, separators=(",", ":"))
            p = os.path.join(B3D, key + ".json")
            if not os.path.exists(p) or open(p).read() != s:
                open(p, "w").write(s)
        return n, list(sc.layers)
    return n, sc.D, sc.sfx


def render_layer(key):
    j = os.path.join(B3D, key + ".json")
    h = hashlib.md5(open(j, "rb").read()).hexdigest()
    hp = os.path.join(B3D, key + ".hash")
    if os.path.exists(hp) and open(hp).read() == h and os.path.exists(os.path.join(B3D, key + ".mp4")):
        return key, "cached"
    r = subprocess.run(["node", os.path.join(HERE, "web", "render.js"), j, os.path.join(B3D, key + ".mp4"), os.path.join(B3D, key + ".scr.json")],
                       capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(key + r.stderr)
    open(hp, "w").write(h)
    return key, r.stdout.strip()


# ======================================================================== audio
SR = 44100


SFXDIR = os.path.join(HERE, "sfx")
# event kind -> list of (sample name, gain); several entries = layered; "|" = pick one of
SFX_MAP = {
    "kick": [("kick_light", 0.5), ("ball_hit", 0.25)], "kick_hard": [("impact_hard", 0.8), ("kick_light", 0.6), ("boom_b", 0.35)],
    "bounce": [("ball_hit", 0.45)],
    "whistle": [("whistle", 0.45)], "whistle_end": [("whistle", 0.5)],
    "goal": [("cheer_long", 1.0), ("boom_hit", 0.55), ("applause_big", 0.45)],
    "whoosh": [("swoosh_a|swoosh_d", 0.6)], "swoosh": [("swoosh_b|swoosh_d", 0.7)], "swoosh_big": [("swoosh_e", 0.75), ("rev_whoosh", 0.4)],
    "whip": [("whip_a|whip_b", 0.55)],
    "pop": [("pop_big|pop_in", 0.55)], "ui_pop": [("msg_in", 0.4)], "card": [("card_slide", 0.6), ("pop_big", 0.3)],
    "reveal": [("cine_drum", 0.8), ("choir", 0.6), ("shimmer", 0.6), ("confetti", 0.4)], "reveal_hit": [("reveal_hit", 0.55)],
    "post": [("cine_metal", 0.6), ("ooh", 0.8)], "save": [("impact_med", 0.7), ("groan", 0.55)],
    "boom": [("boom_a|cine_slam|boom_hit", 0.65)], "stamp": [("impact_hard|boom_c", 0.75)],
    "riser": [("riser_b|riser_c", 0.45)], "glitch": [("glitch_b|glitch_c", 0.5)],
    "power_on": [("boom_sub", 0.8), ("power_up", 0.4)], "crowd_swell": [("chant", 0.45)],
    "typing": [("typing_a", 0.35)], "send": [("key_return", 0.5), ("msg_out", 0.4)], "success": [("success", 0.3)],
    "scratch": [("fail", 0.7)], "heartbeat": [("heartbeat", 0.8)], "drum_roll": [("war_drum", 0.5)],
    "level_up": [("fanfare", 0.4)], "choir": [("choir_aah", 0.5)], "error": [("fail", 0.4)],
    "chant": [("chant", 0.55)], "rocket": [("riser_b", 0.5), ("swoosh_e", 0.6)],
    "applause": [("applause", 0.5)], "sub_drop": [("sub_drop", 0.6)], "braam": [("cine_drum", 0.6), ("sub_drop", 0.5)],
}
ALIGN_PEAK = {"riser", "drum_roll"}         # these end on the event time instead of starting on it
_samples = {}


def sample(name):
    """Load sfx/<name>.wav as stereo float32 at SR (None if missing)."""
    if name not in _samples:
        import soundfile as sf
        p = os.path.join(SFXDIR, name + ".wav")
        if not os.path.exists(p):
            _samples[name] = None
        else:
            a, sr = sf.read(p, dtype="float32", always_2d=True)
            if a.shape[1] == 1:
                a = np.repeat(a, 2, axis=1)
            a = a[:, :2]
            if sr != SR:
                x = np.arange(int(len(a) * SR / sr)) * sr / SR
                a = np.stack([np.interp(x, np.arange(len(a)), a[:, c]) for c in range(2)], 1).astype(np.float32)
            nz = np.where(np.abs(a).max(1) > 0.003)[0]
            if len(nz):
                a = a[max(0, nz[0] - 50):nz[-1] + 1]
            a /= max(1e-6, np.abs(a).max())
            _samples[name] = a
    return _samples[name]


def peak_time(a):
    e = np.convolve(np.abs(a).mean(1), np.ones(2048) / 2048, "same")
    return int(np.argmax(e))


def load_voice(n):
    import soundfile as sf
    a, sr = sf.read(os.path.join(VOICE, f"part{n:02d}.wav"), dtype="float32")
    if a.ndim > 1:
        a = a.mean(axis=1)
    x = np.arange(int(len(a) * SR / sr)) * sr / SR
    return np.interp(x, np.arange(len(a)), a).astype(np.float32)


def bandnoise(n, lo, hi, seed):
    x = np.random.default_rng(seed).standard_normal(n)
    X = np.fft.rfft(x); f = np.fft.rfftfreq(n, 1 / SR); X[(f < lo) | (f > hi)] = 0
    y = np.fft.irfft(X, n)
    return y / (np.abs(y).max() + 1e-9)


def synth_bank():
    """Soft fallbacks for any sample that is missing."""
    T = lambda d: np.arange(int(d * SR)) / SR
    b = {}
    t = T(0.12); b["kick"] = np.sin(2 * np.pi * (90 + 200 * np.exp(-t * 60)) * t) * np.exp(-t * 35) * 0.5
    t = T(0.8); b["whistle"] = np.sin(2 * np.pi * (2900 + 120 * np.sin(2 * np.pi * 35 * t)) * t) * np.minimum(1, t * 30) * np.minimum(1, (0.8 - t) * 20) * 0.15
    t = T(0.55); b["whoosh"] = bandnoise(len(t), 400, 5000, 2) * np.sin(np.pi * t / 0.55) ** 2 * 0.35
    t = T(0.12); b["pop"] = np.sin(2 * np.pi * (600 + 900 * t) * t) * np.exp(-t * 30) * 0.3
    t = T(1.1); b["boom"] = np.sin(2 * np.pi * (38 + 60 * np.exp(-t * 6)) * t) * np.exp(-t * 3.5) * 0.8
    t = T(1.6); b["riser"] = bandnoise(len(t), 500, 7000, 6) * (t / 1.6) ** 2 * 0.3
    t = T(1.5)
    hrn = sum(np.sin(2 * np.pi * fr * t + 0.8 * np.sin(2 * np.pi * fr * 2 * t)) for fr in (311, 392, 466)) / 3
    b["horn"] = hrn * np.minimum(1, t * 25) * np.minimum(1, (1.5 - t) * 6) * 0.35
    t = T(3.0); b["goal"] = bandnoise(len(t), 300, 2500, 1) * np.minimum(1, t * 3) * np.exp(-np.maximum(0, t - 1.0) * 1.5) * 0.5
    return {k: np.repeat(v[:, None], 2, 1).astype(np.float32) for k, v in b.items()}


# music sections: stem gains (kick, clap, hats, bass, mel, pad)
MLEV = {"L0": (0, 0, 0.5, 0, 0.7, 1.0), "L1": (0.9, 0, 0.8, 0.9, 0.9, 0.8), "L2": (1, 1, 1, 1, 1, 0.8), "CUT": (0, 0, 0, 0, 0, 0.25),
        "HOOK": (0.8, 0, 0.6, 1.0, 0.8, 1.0)}
MUSIC_DEFAULT = {1: "HOOK", 2: "L0", 3: "L0", 4: "L1", 5: "L2", 6: "L2", 7: "L2", 8: "L1", 9: "L2", 10: "L0", 11: "L2", 12: "L1", 13: "L0", 14: "L2",
                 "G1": "L2", "G2": "L2", "G3": "L2"}
CROWD = {1: 0.4, 2: 0.3, 4: 0.15, 6: 0.25, 7: 0.25, 8: 0.35, 9: 0.6, 10: 0.2, 11: 0.9, 12: 0.8, 13: 0.4, 14: 0.3}


def mix_audio(starts, durs, sfx, out_wav):
    import soundfile as sf
    from scipy.ndimage import maximum_filter1d, uniform_filter1d
    from music import make_stems
    total = starts[SEQ[-1]] + durs[SEQ[-1]]
    N = int(total * SR) + SR
    voice = np.zeros(N, np.float32)
    fx = np.zeros((N, 2), np.float32)
    crowd = np.zeros((N, 2), np.float32)
    syn = synth_bank()
    rng = random.Random(5)

    def put(buf, a, i, g, rate=1.0):
        if a is None or i >= N:
            return
        if rate != 1.0:
            x = np.arange(0, len(a) - 1, rate)
            a = np.stack([np.interp(x, np.arange(len(a)), a[:, c]) for c in range(2)], 1)
        if i < 0:
            a = a[-i:]; i = 0
        j = min(N, i + len(a))
        buf[i:j] += a[:j - i] * g

    def play(kind, t, g=1.0):
        entries = SFX_MAP.get(kind)
        if not entries:
            put(fx, syn.get(kind), int(t * SR), g)
            return
        for name, eg in entries:
            nm = rng.choice(name.split("|"))
            a = sample(nm)
            if a is None:
                a = syn.get(kind) if kind in syn else syn.get({"swoosh": "whoosh", "swoosh_big": "whoosh", "whip": "whoosh", "kick_hard": "kick", "stamp": "boom"}.get(kind, ""), None)
                if a is None:
                    continue
            i = int(t * SR)
            if kind in ALIGN_PEAK:
                i -= peak_time(a) - (int(1.6 * SR) if kind == "riser" else 0)
            rate = 1.0
            if kind in ("kick", "bounce", "pop", "stamp", "whip", "send"):
                rate = 2 ** (rng.uniform(-1.5, 1.5) / 12)
            put(fx, a, i, g * eg * (rng.uniform(0.8, 1.0) if kind == "kick" else 1.0), rate)

    # ---- voice, crowd bed, sfx, music cues
    cues = []
    # stadium bed: crowd murmur + a soft roar wash (pink-ish band noise), crossfaded into a loop
    mur = sample("murmur")
    wash = np.stack([bandnoise(12 * SR, 250, 1600, 9 + c) for c in range(2)], 1).astype(np.float32)
    if mur is not None:
        L_ = min(len(mur), len(wash))
        amb = mur[:L_] * 0.7 + wash[:L_] * 0.5
    else:
        amb = wash * 0.6
    xf = SR
    amb[:xf] = amb[:xf] * np.linspace(0, 1, xf)[:, None] + amb[-xf:] * np.linspace(1, 0, xf)[:, None]
    amb = amb[:-xf]
    for k, n in enumerate(SEQ):
        off = starts[n]
        if isinstance(n, int):
            v = load_voice(n)
            i = int((off + LEAD) * SR)
            voice[i:i + len(v)] += v[:N - i]
        lvl = CROWD.get(n, 0.0)
        if lvl:
            a, b = int(off * SR), int((off + durs[n]) * SR)
            bed = amb
            seg = np.tile(bed, ((b - a) // len(bed) + 2, 1))
            o = rng.randrange(len(bed))
            seg = seg[o:o + b - a]
            ramp = np.minimum(1, np.minimum(np.arange(b - a), np.arange(b - a)[::-1]) / (0.3 * SR))[:, None]
            crowd[a:b] += seg * lvl * 0.16 * ramp
        cues.append((off, MUSIC_DEFAULT.get(n, "L1")))
        for (t, kind) in sfx.get(n, []):
            if kind.startswith("M:"):
                cues.append((off + t, kind[2:]))
                continue
            if t < -0.5:
                continue
            play(kind, off + t)
        if k > 0:
            for kind in TRANS_SFX[TRANS[(k - 1) % len(TRANS)]]:
                play(kind, off - (0.25 if "swoosh" in kind else -0.15 if kind in ("boom", "reveal_hit") else 0.0), 0.9)
    # ---- music: stems scaled by the section envelope
    stems = make_stems(total + 1)
    names = ("kick", "clap", "hats", "bass", "mel", "pad")
    cues.sort()
    music = np.zeros((N, 2), np.float32)
    sm = int(0.12 * SR)
    for si, nm in enumerate(names):
        g = np.zeros(N, np.float32)
        for (t0, lev), nxt in zip(cues, cues[1:] + [(total + 1, None)]):
            a, b = int(t0 * SR), min(N, int(nxt[0] * SR))
            g[a:b] = MLEV[lev][si]
        g = uniform_filter1d(g, sm).astype(np.float32)
        st = stems[nm][:N]
        music[:len(st)] += st * g[:len(st), None] * {"kick": 0.9, "clap": 0.5, "hats": 0.33, "bass": 0.75, "mel": 0.5, "pad": 0.45}[nm]
    music /= max(1e-6, np.percentile(np.abs(music), 99.9))
    # duck under the voice (smooth, -10 dB)
    env = uniform_filter1d((np.abs(voice) > 0.02).astype(np.float32), int(0.3 * SR))
    duck = 1 - 0.68 * np.clip(env * 3, 0, 1)
    music *= (0.3 * duck)[:, None]
    crowd *= (1 - 0.4 * np.clip(env * 3, 0, 1))[:, None]
    fxd = fx * (1 - 0.25 * np.clip(env * 3, 0, 1))[:, None]
    mix = voice[:, None] * 0.95 + fxd * 0.8 + crowd + music
    fade = int(1.5 * SR); e = int(total * SR)
    mix[e - fade:e] *= np.linspace(1, 0, fade)[:, None]
    mix = mix[:e]
    # soft-knee peak limiter (no hard tanh distortion)
    pk = np.abs(mix).max(1)
    gr = uniform_filter1d(maximum_filter1d(np.maximum(1, pk / 0.9), int(0.01 * SR)), int(0.01 * SR))
    mix = mix / np.maximum(1, gr)[:, None]
    sf.write(out_wav, np.clip(mix, -1, 1), SR)


# ======================================================================== main
def main():
    only = None
    preview = "--preview" in sys.argv
    for a in sys.argv[1:]:
        if a.startswith("--only="):
            only = [int(x) if x.isdigit() else x for x in a.split("=")[1].split(",")]
    seq = only or SEQ
    if "--mix" in sys.argv:                   # re-mix + re-assemble from the rendered parts
        res = [(n, d, s) for n, d, s in json.load(open(os.path.join(BUILD, "res.json")))]
        res = [(int(n) if n.isdigit() else n, d, s) for n, d, s in [(str(a), b, c) for a, b, c in res]]
        return finish(res)
    todo = ["TH"] + [n for n in seq]
    with Pool(4) as pool:
        exp = pool.map(run_scene, [(n, "export", False) for n in todo], chunksize=1)
    keys = [k for _, ks in exp for k in ks]
    print("3D layers:", len(keys), flush=True)
    keys.sort(key=lambda k: -os.path.getsize(os.path.join(B3D, k + ".json")))
    with ThreadPoolExecutor(3) as ex:
        for k, msg in ex.map(render_layer, keys):
            print(" ", msg, flush=True)
    with Pool(4) as pool:
        res = pool.map(run_scene, [(n, "comp", preview) for n in seq], chunksize=1)
    if preview or only:
        print("done (partial)"); return
    json.dump(res, open(os.path.join(BUILD, "res.json"), "w"))
    finish(res)


def finish(res):
    durs = {n: d for n, d, _ in res}
    sfx = {n: s for n, _, s in res}
    clipd = {n: int(round(durs[n] * FPS)) / FPS for n in SEQ}
    starts, acc = {}, 0.0
    for k, n in enumerate(SEQ):
        starts[n] = acc - (0 if k == 0 else 0)
        acc += clipd[n] - XF
    wav = os.path.join(BUILD, "mix.wav")
    mix_audio(starts, clipd, sfx, wav)
    out = os.path.join(HERE, "..", "..", "videos", "my-football-game.mp4")
    assemble(clipd, wav, out)
    print("done", out, f"{(acc + XF) / 60:.2f} min")


def trans_frame(A, B, u, kind):
    """One frame of a custom transition. A, B are PIL frames; u runs 0 -> 1."""
    if kind.startswith("whip"):
        ax = {"whip_l": (-1, 0), "whip_r": (1, 0), "whip_u": (0, -1)}[kind]
        axis = 0 if ax[0] else 1
        span = W if axis == 0 else H
        if u < 0.5:
            v = (u * 2) ** 2
            img = mblur(A, 70 * v, axis)
            off = v * span * 0.45
        else:
            v = (1 - (u - 0.5) * 2) ** 2
            img = mblur(B, 70 * v, axis)
            off = -v * span * 0.45
        return roll(img, ax[0] * off, ax[1] * off)
    if kind == "zoom":
        if u < 0.5:
            v = (u * 2) ** 2
            img = A
            z = 1 + 1.6 * v
        else:
            v = (1 - (u - 0.5) * 2) ** 2
            img = B
            z = 1 + 1.6 * v
        frames = [zoom(img, z * (1 + 0.06 * j * v)) for j in range(3)]
        out = Image.blend(Image.blend(frames[0], frames[1], 0.5), frames[2], 0.33)
        return out
    if kind == "spin":
        if u < 0.5:
            v = (u * 2) ** 2; img, ang = A, 45 * v
        else:
            v = (1 - (u - 0.5) * 2) ** 2; img, ang = B, -45 * v
        sm = img.resize((W // 4, H // 4), Image.BILINEAR)
        bg = sm.filter(ImageFilter.GaussianBlur(8))
        rot = sm.rotate(ang, Image.BILINEAR, expand=False).filter(ImageFilter.GaussianBlur(5 * v))
        mask = Image.new("L", sm.size, 255).rotate(ang, Image.BILINEAR, expand=False)
        bg.paste(rot, (0, 0), mask)
        return zoom(bg.resize((W, H), Image.BILINEAR), 1 + 0.6 * v)
    if kind == "glitch":
        img = A if u < 0.5 else B
        amt = 1 - abs(u - 0.5) * 2
        out = glitch(img, amt, int(u * 100))
        if 0.42 < u < 0.58:
            out = Image.blend(out, Image.new("RGB", (W, H), (255, 255, 255)), 0.5)
        return out
    if kind == "flash":
        a = ease(min(1, max(0, (u - 0.3) / 0.4)))
        img = Image.blend(A, B, a)
        g = math.sin(math.pi * u)
        leak = Image.new("RGB", (W, H), (255, 190, 120))
        img = Image.blend(img, leak, 0.7 * g ** 1.5)
        return zoom(img, 1 + 0.06 * g)
    return Image.blend(A, B, u)


def assemble(clipd, wav, out):
    """Concatenate the parts with custom transitions, decoding/encoding through pipes."""
    tag = lambda n: n if isinstance(n, str) else f"{n:02d}"
    X = int(round(XF * FPS))
    enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-i", wav, "-map", "0:v", "-map", "1:a",
                            "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-maxrate", "2500k", "-bufsize", "5000k", "-pix_fmt", "yuv420p",
                            "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", out],
                           stdin=subprocess.PIPE)
    tail = None
    fs = W * H * 3
    for k, n in enumerate(SEQ):
        dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", os.path.join(BUILD, "parts", f"{tag(n)}.mp4"), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                               stdout=subprocess.PIPE, bufsize=fs * 2)
        nf = int(round(clipd[n] * FPS))
        new_tail = []
        last = None
        for i in range(nf):
            buf = dec.stdout.read(fs)
            if len(buf) < fs:
                buf = last
            last = buf
            if k > 0 and i < X:
                A = Image.frombytes("RGB", (W, H), tail[min(i, len(tail) - 1)])
                B = Image.frombytes("RGB", (W, H), buf)
                enc.stdin.write(trans_frame(A, B, (i + 0.5) / X, TRANS[(k - 1) % len(TRANS)]).tobytes())
            elif k < len(SEQ) - 1 and i >= nf - X:
                new_tail.append(buf)
            else:
                enc.stdin.write(buf)
        dec.stdout.close(); dec.wait()
        tail = new_tail
        print("  assembled", n, flush=True)
    enc.stdin.close(); enc.wait()


if __name__ == "__main__":
    main()
