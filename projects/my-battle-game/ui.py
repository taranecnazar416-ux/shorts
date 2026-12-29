"""2D overlay helpers: slanted TV-style titles, buttons, Claude prompt cards, transitions."""
import math, os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1920, 1080
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
FONTS = {
    "t": os.path.join(ROOT, "tools", "assets", "BowlbyOne-Regular.ttf"),
    "c": os.path.join(ROOT, "tools", "assets", "BowlbyOne-Regular.ttf"),
    "cap": "/usr/share/fonts/opentype/inter/InterDisplay-ExtraBold.otf",
    "b": "/usr/share/fonts/opentype/inter/Inter-Bold.otf",
    "reg": "/usr/share/fonts/opentype/inter/Inter-Regular.otf",
    "mono": "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Medium.ttf",
}
WHITE, INK = (255, 255, 255), (38, 24, 20)
LIME, SKY, GOLD, RED, PURP, ORG = (112, 214, 74), (64, 168, 245), (255, 201, 23), (232, 64, 56), (122, 77, 255), (217, 119, 87)
TAPE, CARD, CARD2 = (244, 226, 178), (201, 146, 90), (168, 114, 66)
CREAM = (250, 249, 245)

_fc, _tc = {}, {}


def font(size, kind="t"):
    size = size * 0.8 if kind in "tc" else size              # Bowlby is wider than most title fonts
    k = (int(size), kind)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(FONTS[kind], int(size))
    return _fc[k]


def text_img(text, size, fill=WHITE, stroke=None, sfill=INK, kind="t", depth=None):
    """Chunky title text: thick outline + a solid extrusion down-right (toy-block look)."""
    stroke = int(size * 0.07) if stroke is None else stroke
    depth = int(size * 0.07) if depth is None else depth
    k = (text, size, fill, stroke, sfill, kind, depth)
    if k not in _tc:
        f = font(size, kind)
        l, t, r, b = f.getbbox(text, stroke_width=stroke)
        pad = 6
        im = Image.new("RGBA", (r - l + 2 * pad + depth, b - t + 2 * pad + depth), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        for j in range(depth, 0, -1):
            d.text((pad - l + j, pad - t + j), text, font=f, fill=sfill, stroke_width=stroke, stroke_fill=sfill)
        d.text((pad - l, pad - t), text, font=f, fill=fill, stroke_width=stroke, stroke_fill=sfill)
        sh = 0.0                                    # slant everything like a TV sports graphic
        w2 = im.width + int(im.height * sh)
        _tc[k] = im.transform((w2, im.height), Image.AFFINE, (1, sh, -im.height * sh, 0, 1, 0), Image.BICUBIC)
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
    u = min(1, max(0, u)); c = 1.9
    return 1 + (c + 1) * (u - 1) ** 3 + c * (u - 1) ** 2


def ease(u):
    u = min(1, max(0, u))
    return u * u * (3 - 2 * u)


def pop(img, text, t, t0, cx, cy, size=90, fill=WHITE, dur=None, rot=0, kind="t"):
    """Bouncy pop-in with a little wobble; fades out at the end of dur."""
    if t < t0 or (dur is not None and t > t0 + dur):
        return
    a = 1.0 if dur is None or t < t0 + dur - 0.18 else (t0 + dur - t) / 0.18
    u = (t - t0)
    wob = math.sin(u * 18) * 4 * max(0, 1 - u / 0.5)
    paste_c(img, text_img(text, size, fill, kind=kind), cx, cy, ease_back(u / 0.28), a, rot + wob)


def overlay(img, fn):
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    fn(ImageDraw.Draw(ov))
    img.paste(ov, (0, 0), ov)


def panel(img, box, r=22, fill=(20, 18, 36, 225), outline=None, width=3):
    overlay(img, lambda d: d.rounded_rectangle(box, r, fill=fill, outline=outline, width=width if outline else 0))


def shade_col(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c[:3])


def button_img(text, col, size=54, icon=None, tcol=INK, kind="c", pad=48):
    """Slanted TV plate with a bright edge."""
    f = font(size, kind); iw = int(size * 1.25) if icon is not None else 0
    w, h = int(f.getlength(text)) + 2 * pad + iw, int(size * 1.6); sl = int(h * 0.22)
    k = 2; im = Image.new("RGBA", (w * k + sl * k, h * k), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    P = lambda x0, x1, y0, y1: [((x0 + sl * (1 - y0 / h)) * k, y0 * k), ((x1 + sl * (1 - y0 / h)) * k, y0 * k), ((x1 + sl * (1 - y1 / h)) * k, y1 * k), ((x0 + sl * (1 - y1 / h)) * k, y1 * k)]
    d.polygon(P(0, w, 0, h), fill=INK + (235,)); d.polygon(P(4, w - 4, 4, h - 4), fill=col + (255,)); d.polygon(P(4, w - 4, 4, h * 0.45), fill=shade_col(col, 1.1) + (255,)); d.polygon(P(4, 16, 4, h - 4), fill=INK + (255,))
    im = im.resize((w + sl, h), Image.LANCZOS); d = ImageDraw.Draw(im)
    if icon is not None:
        im.alpha_composite(icon.resize((int(size * 1.05), int(size * 1.05)), Image.LANCZOS), (pad - 4 + sl // 2, int(h / 2 - size * 0.52)))
    d.text((pad + iw + sl // 2 + 4, h / 2 + 1), text, font=f, fill=tcol, anchor="lm")
    return im


def tag(img, t, t0, text, cx, cy, col=WHITE, size=54, icon=None, dur=None, tcol=INK):
    if t < t0 or (dur is not None and t > t0 + dur):
        return
    ic = claude_icon(size * 1.2, (t - t0) * 60) if icon == "claude" else icon
    a = 1.0 if dur is None or t < t0 + dur - 0.18 else (t0 + dur - t) / 0.18
    paste_c(img, button_img(text, col, size, ic, tcol), cx, cy, ease_back((t - t0) / 0.3), a)


def stamp(img, t, t0, text, cx, cy, col=RED, size=68, rot=-5):
    """Slammed label: coloured block with white text, drops in big and settles."""
    if t < t0:
        return
    u = (t - t0) / 0.16
    im = button_img(text, col, size, tcol=WHITE, kind="t", pad=34)
    paste_c(img, im, cx, cy, 1.8 - 0.8 * min(1, u), min(1, u + 0.3), rot)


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
    k = 1 + amt
    if k < 1.05:
        return img
    if axis == 0:
        return img.resize((max(8, int(W / k)), H), Image.BILINEAR).resize((W, H), Image.BILINEAR)
    return img.resize((W, max(8, int(H / k))), Image.BILINEAR).resize((W, H), Image.BILINEAR)


def roll(img, dx, dy=0):
    return Image.fromarray(np.roll(np.asarray(img), (int(dy), int(dx)), axis=(0, 1)))


def cut_fx(img, u, dirn):
    s = (1 - min(1, u)) ** 2
    img = roll(mblur(img, 40 * s), dirn * 220 * s)
    img = zoom(img, 1 + 0.1 * s)
    if u < 0.2:
        img = Image.blend(img, Image.new("RGB", (W, H), (255, 255, 255)), 0.35 * (1 - u / 0.2))
    return img


def blur(img, f=8, r=2.0, dark=0.3):
    sm = img.resize((W // f, H // f), Image.BILINEAR).filter(ImageFilter.GaussianBlur(r)).resize((W, H), Image.BICUBIC)
    return Image.blend(sm, Image.new("RGB", (W, H), (0, 0, 0)), dark) if dark else sm


def pixelate(img, k):
    if k <= 1:
        return img
    return img.resize((max(1, W // k), max(1, H // k)), Image.BILINEAR).resize((W, H), Image.NEAREST)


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


def vignette_red(img, a):
    if a <= 0:
        return img
    m = Image.new("L", (W // 8, H // 8), 0)
    d = ImageDraw.Draw(m)
    for k in range(40):
        v = int(255 * (1 - k / 40) ** 2)
        d.rectangle([k, k * 0.56, W // 8 - k, H // 8 - k * 0.56], outline=v)
    m = m.resize((W, H), Image.BILINEAR).point(lambda v: int(v * a))
    img = img.copy()
    img.paste(Image.new("RGB", (W, H), (190, 0, 0)), (0, 0), m)
    return img


# ------------------------------------------------------------------ Claude mark + cards
_icons = {}


def claude_icon(size, rot=0.0, col=ORG):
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


def toast(img, t, t0, text, dur, once):
    """Prompt card in Claude's light theme: you type, Claude builds (spinning mark + bar), Done."""
    if t < t0 or t > t0 + dur:
        return
    u = t - t0
    ttype = min(len(text) / 34, dur * 0.45)
    tsend = t0 + ttype + 0.12
    tdone = t0 + dur - 0.85
    once(t0, "typing"); once(tsend, "send"); once(tdone, "success")
    n = int(min(len(text), u / ttype * len(text)))
    f = font(34, "mono")
    w = int(max(f.getlength(text) + 190, 880))
    h = 196
    im = Image.new("RGBA", (w + 10, h + 12), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([6, 10, w + 6, h + 10], 28, fill=(0, 0, 0, 90))
    d.rounded_rectangle([0, 0, w, h], 28, fill=CREAM + (250,), outline=(222, 218, 208, 255), width=3)
    d.ellipse([22, 20, 72, 70], fill=(232, 228, 218)); d.text((47, 45), "ME", font=font(20, "b"), fill=(90, 86, 78), anchor="mm")
    cur = "|" if (int(t * 3) % 2 == 0 and n < len(text)) else ""
    d.text((90, 46), text[:n] + cur, font=f, fill=(38, 36, 32), anchor="lm")
    d.line([22, 92, w - 22, 92], fill=(228, 224, 214), width=2)
    if t >= tsend:
        done = t >= tdone
        im.alpha_composite(claude_icon(54, 0 if done else (t - tsend) * 220), (20, 114))
        d.text((90, 142), "Claude", font=font(30, "b"), fill=ORG, anchor="lm")
        if done:
            d.text((214, 142), "Done \u2713  feature added", font=font(30, "reg"), fill=(40, 150, 70), anchor="lm")
        else:
            d.text((214, 142), "is building" + "." * (1 + int(t * 4) % 3), font=font(30, "reg"), fill=(120, 116, 108), anchor="lm")
            bw = (w - 470) * min(1, (t - tsend) / max(0.1, tdone - tsend))
            d.rounded_rectangle([430, 134, w - 30, 150], 8, fill=(232, 228, 218))
            d.rounded_rectangle([430, 134, 430 + bw, 150], 8, fill=ORG)
    else:
        d.text((90, 142), "Reply to Claude...", font=font(30, "reg"), fill=(160, 156, 148), anchor="lm")
        im.alpha_composite(claude_icon(54, 0), (20, 114))
    a = min(1, (t0 + dur - t) / 0.25)
    sc = ease_back(u / 0.3) * (0.92 + 0.08 * a)
    if a < 1:
        im.putalpha(im.getchannel("A").point(lambda v: int(v * a)))
    paste_c(img, im, W / 2, 36 + h / 2 * sc * 1.12, sc * 1.12)


def chat(img, t, msgs, once):
    """Claude chat window, light theme."""
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = 360, 110, 1560, 880
    d.rounded_rectangle([x0 + 10, y0 + 14, x1 + 10, y1 + 14], 30, fill=(0, 0, 0))
    d.rounded_rectangle([x0, y0, x1, y1], 30, fill=CREAM)
    d.rounded_rectangle([x0, y0, x1, y0 + 84], 30, fill=(240, 238, 230))
    d.rectangle([x0, y0 + 54, x1, y0 + 84], fill=(240, 238, 230))
    d.line([x0, y0 + 84, x1, y0 + 84], fill=(222, 218, 208), width=2)
    img.paste(claude_icon(46), (x0 + 26, y0 + 19), claude_icon(46))
    d.text((x0 + 86, y0 + 42), "Claude", font=font(32, "b"), fill=(38, 36, 32), anchor="lm")
    d.rounded_rectangle([x1 - 250, y0 + 22, x1 - 30, y0 + 62], 14, fill=(228, 224, 214))
    d.text((x1 - 140, y0 + 42), "AI model", font=font(24, "reg"), fill=(80, 76, 70), anchor="mm")
    if not any(t >= ts for ts, *_ in msgs):
        ic = claude_icon(150)
        img.paste(ic, (int((x0 + x1) / 2 - 75), y0 + 230), ic)
        d.text(((x0 + x1) / 2, y0 + 440), "What should we build today?", font=font(46, "reg"), fill=(38, 36, 32), anchor="mm")
    y = y0 + 124
    for (ts, who, text, kind) in msgs:
        if t < ts:
            continue
        if who == "you":
            if kind == "type":
                once(ts, "typing"); once(ts + len(text) / 22 + 0.1, "send")
            n = len(text) if kind == "show" else int(min(len(text), (t - ts) * 22))
            s = text[:n] + ("|" if n < len(text) and int(t * 3) % 2 == 0 else "")
            f = font(40, "reg")
            w = max(200, f.getlength(text) + 60)
            d.rounded_rectangle([x1 - 40 - w, y, x1 - 40, y + 76], 22, fill=(232, 228, 218))
            d.text((x1 - 40 - w + 30, y + 38), s, font=f, fill=(38, 36, 32), anchor="lm")
            y += 110
        else:
            if kind == "think":
                ic = claude_icon(48, (t - ts) * 240)
                img.paste(ic, (x0 + 36, y + 6), ic)
                d.text((x0 + 100, y + 30), "Thinking" + "." * (1 + int(t * 4) % 3), font=font(36, "reg"), fill=(140, 136, 128), anchor="lm")
            else:
                once(ts, "ui_pop")
                n = int(min(len(text), (t - ts) * 45))
                ic = claude_icon(48)
                img.paste(ic, (x0 + 36, y + 4), ic)
                d.text((x0 + 100, y + 28), text[:n], font=font(38, "reg"), fill=(38, 36, 32), anchor="lm")
            y += 90


def badge(img, ver):
    im = button_img(f"BUILD {ver}", (255, 255, 255), 30, claude_icon(36), INK, "c", 24)
    img.paste(im, (W - im.width - 36, 30), im)


# ------------------------------------------------------------------ items + HUD
BLOCK_COLS = {"grass": ((120, 205, 80), (140, 92, 58)), "dirt": ((150, 100, 64), (150, 100, 64)), "stone": ((150, 156, 164), (150, 156, 164)),
              "log": ((182, 140, 86), (110, 75, 44)), "planks": ((200, 146, 88), (200, 146, 88)), "crystal": ((130, 240, 255), (120, 90, 220)),
              "torch": None, "sand": ((232, 214, 155), (232, 214, 155)), "leaves": ((70, 160, 60), (60, 140, 50))}
_ic = {}


def thumbs_up(size=90, col=WHITE):
    S = size * 4
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([S * 0.08, S * 0.42, S * 0.28, S * 0.92], 20, fill=col)
    d.rounded_rectangle([S * 0.32, S * 0.4, S * 0.88, S * 0.92], 50, fill=col)
    d.polygon([(S * 0.34, S * 0.44), (S * 0.5, S * 0.08), (S * 0.62, S * 0.12), (S * 0.58, S * 0.44)], fill=col)
    return im.resize((size, size), Image.LANCZOS)


def bell_icon(size=80, col=WHITE):
    S = size * 4
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.pieslice([S * 0.2, S * 0.15, S * 0.8, S * 0.85], 180, 360, fill=col)
    d.rectangle([S * 0.2, S * 0.48, S * 0.8, S * 0.72], fill=col)
    d.rounded_rectangle([S * 0.1, S * 0.68, S * 0.9, S * 0.78], 10, fill=col)
    d.ellipse([S * 0.42, S * 0.76, S * 0.58, S * 0.92], fill=col)
    return im.resize((size, size), Image.LANCZOS)


def cursor(img, x, y, down=False):
    s = 0.88 if down else 1.0
    pts = [(0, 0), (0, 62), (16, 48), (28, 76), (40, 71), (28, 44), (48, 44)]
    ImageDraw.Draw(img).polygon([(x + px * s, y + py * s) for px, py in pts], fill=WHITE, outline=INK, width=4)


def rays(img, cx, cy, t, col, alpha, n=12, spin=40):
    def fn(d):
        for k in range(n):
            a = math.radians(k * 360 / n + t * spin)
            b = a + math.radians(360 / n / 2.5)
            d.polygon([(cx, cy), (cx + math.cos(a) * 1600, cy + math.sin(a) * 1600), (cx + math.cos(b) * 1600, cy + math.sin(b) * 1600)], fill=col + (int(alpha),))
    overlay(img, fn)


def bubble(img, x, y, text, col=WHITE, size=44, t=0.0, t0=0.0):
    if t < t0:
        return
    f = font(size, "t")
    w = int(f.getlength(text)) + 50
    h = size + 40
    im = Image.new("RGBA", (w + 10, h + 34), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w, h], 20, fill=col, outline=INK, width=5)
    d.polygon([(w / 2 - 16, h - 3), (w / 2 + 16, h - 3), (w / 2, h + 26)], fill=col, outline=INK)
    d.line([(w / 2 - 14, h - 3), (w / 2 + 14, h - 3)], fill=col, width=6)
    d.text((w / 2, h / 2 + 2), text, font=f, fill=INK, anchor="mm")
    paste_c(img, im, x, y - h / 2 - 20, ease_back((t - t0) / 0.25))
