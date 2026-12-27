"""Look of the "worst game" video: a sunny sticker book. Paper, tape, stickers with white edges, chunky letters. No neon, no dark screens."""
import math, os, random, re
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

W, H = 1920, 1080
HERE = os.path.dirname(os.path.abspath(__file__)); _f = lambda n: os.path.join(HERE, "fonts", n + ".ttf")
FONTS = {"t": _f("Titan"), "f": _f("Fredoka"), "g": _f("Gochi"), "s": "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf", "mono": "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Medium.ttf", "monob": "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Bold.ttf"}
WHITE, INK, CREAM, PAPER = (255, 255, 255), (78, 46, 34), (255, 243, 217), (255, 252, 243)
RED, YEL, GREEN, SKY, PINK, ORG, VIO, GRAY = (232, 62, 54), (255, 200, 44), (92, 186, 74), (92, 190, 238), (255, 140, 160), (217, 119, 87), (150, 112, 214), (170, 158, 146)
_fc = {}


def font(size, kind="t"):
    k = (int(size), kind)
    if k not in _fc: _fc[k] = ImageFont.truetype(FONTS[kind], int(size))
    return _fc[k]


# ------------------------------------------------------------------ basics
def ease(u):
    u = min(1, max(0, u)); return u * u * (3 - 2 * u)


def ease_out(u):
    u = min(1, max(0, u)); return 1 - (1 - u) ** 3


def ease_in(u):
    u = min(1, max(0, u)); return u ** 3


def ease_back(u, c=1.7):
    u = min(1, max(0, u)); return 1 + (c + 1) * (u - 1) ** 3 + c * (u - 1) ** 2


def lerp(a, b, u):
    return a + (b - a) * u


def shade(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c[:3])


def mix(a, b, u):
    return tuple(int(x + (y - x) * u) for x, y in zip(a, b))


def paste_c(img, im, cx, cy, scale=1.0, alpha=1.0, rot=0, sx=None):
    if scale <= 0.01 or alpha <= 0.01:
        return
    if scale != 1.0 or sx is not None:
        im = im.resize((max(1, int(im.width * scale * (1 if sx is None else sx))), max(1, int(im.height * scale))), Image.BILINEAR)
    if rot:
        im = im.rotate(rot, expand=True, resample=Image.BICUBIC)
    if alpha < 1:
        im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * alpha)))
    img.paste(im, (int(round(cx - im.width / 2)), int(round(cy - im.height / 2))), im)


def overlay(img, fn):
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0)); fn(ImageDraw.Draw(ov)); img.paste(ov, (0, 0), ov)


def dim(img, k, col=(0, 0, 0)):
    return Image.blend(img, Image.new("RGB", img.size, col), min(1, k)) if k > 0.004 else img


def flash(img, t, t0, dur=0.2, color=(255, 255, 255), k=0.8):
    return dim(img, (1 - (t - t0) / dur) * k, color) if t0 <= t < t0 + dur else img


def zoom(img, z, cx=W / 2, cy=H / 2):
    if z <= 1.001:
        return img
    w, h = W / z, H / z; x0 = min(W - w, max(0, cx - w / 2)); y0 = min(H - h, max(0, cy - h / 2)); return img.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + w, y0 + h))


def shake(img, t, t0, dur=0.45, amp=14):
    if not (t0 <= t < t0 + dur):
        return img
    a = amp * (1 - (t - t0) / dur); r = random.Random(int(t * 1000)); return zoom(img, 1 + amp * 0.0026, W / 2 + r.uniform(-a, a), H / 2 + r.uniform(-a, a))


def punch(img, t, t0, k=0.08, dur=0.3, cx=W / 2, cy=H / 2):
    """Quick zoom in that falls back."""
    return zoom(img, 1 + k * (1 - ease_out((t - t0) / dur)), cx, cy) if t0 <= t < t0 + dur else img


def mblur(img, amt, axis=0):
    k = 1 + amt
    if k < 1.05:
        return img
    if axis == 0:
        return img.resize((max(8, int(W / k)), H), Image.BILINEAR).resize((W, H), Image.BILINEAR)
    return img.resize((W, max(8, int(H / k))), Image.BILINEAR).resize((W, H), Image.BILINEAR)


def blur(img, f=8, r=2.0, dark=0.3):
    sm = img.resize((W // f, H // f), Image.BILINEAR).filter(ImageFilter.GaussianBlur(r)).resize((W, H), Image.BICUBIC); return dim(sm, dark) if dark else sm


def rgb(img, off):
    """Colour split."""
    off = int(off)
    if not off:
        return img
    R, G, B = img.split(); return Image.merge("RGB", (ImageChops.offset(R, -off, 0), G, ImageChops.offset(B, off, 0)))


def shadowed(im, r=14, a=0.55, off=10):
    q = Image.new("RGBA", (im.width + 4 * r, im.height + 4 * r), (0, 0, 0, 0)); m = Image.new("L", q.size, 0); m.paste(im.getchannel("A"), (2 * r, 2 * r + off)); q.putalpha(m.filter(ImageFilter.GaussianBlur(r)).point(lambda v: int(v * a))); q.alpha_composite(im, (2 * r, 2 * r)); return q


def tilt(im, ax=0.0, ay=0.0, d=2.4):
    """Leans a card in 3D (ax = around the horizontal line, ay = around the vertical line, radians)."""
    if abs(ax) < 0.004 and abs(ay) < 0.004:
        return im
    w, h = im.size; pts = []
    for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        X, Y = x * w / h, y; Z = 0; X, Z = X * math.cos(ay) + Z * math.sin(ay), -X * math.sin(ay) + Z * math.cos(ay); Y, Z = Y * math.cos(ax) - Z * math.sin(ax), Y * math.sin(ax) + Z * math.cos(ax); k = d / (d + Z * 0.5); pts.append((X * k, Y * k))
    x0, x1, y0, y1 = min(p[0] for p in pts), max(p[0] for p in pts), min(p[1] for p in pts), max(p[1] for p in pts); s = h / 2; dst = [((p[0] - x0) * s, (p[1] - y0) * s) for p in pts]; src = [(0, 0), (w, 0), (w, h), (0, h)]; A = []
    for (X, Y), (u, v) in zip(dst, src):
        A.append([X, Y, 1, 0, 0, 0, -u * X, -u * Y]); A.append([0, 0, 0, X, Y, 1, -v * X, -v * Y])
    c = np.linalg.solve(np.array(A, float), np.array([q for p in src for q in p], float)); return im.transform((max(2, int((x1 - x0) * s)), max(2, int((y1 - y0) * s))), Image.PERSPECTIVE, c, Image.BICUBIC)



_icons = {}
def claude_icon(size, rot=0.0, col=ORG):
    key = (int(size), int(rot) % 360, col)
    if key not in _icons:
        k = 4; S = int(size) * k; im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c = S / 2; lens = [1.0, 0.82, 0.95, 0.78, 0.98, 0.85, 0.93, 0.8, 1.0, 0.84, 0.9, 0.79]
        for j in range(12):
            a = math.radians(rot + j * 30 + (j % 3 - 1) * 3); r1 = c * 0.96 * lens[j]; w0, w1 = S * 0.075, S * 0.03; px, py = -math.sin(a), math.cos(a); ex, ey = c + math.cos(a) * r1, c + math.sin(a) * r1; sx, sy = c + math.cos(a) * S * 0.08, c + math.sin(a) * S * 0.08
            d.polygon([(sx + px * w0, sy + py * w0), (ex + px * w1, ey + py * w1), (ex - px * w1, ey - py * w1), (sx - px * w0, sy - py * w0)], fill=col); d.ellipse([ex - w1, ey - w1, ex + w1, ey + w1], fill=col)
        d.ellipse([c - S * 0.12, c - S * 0.12, c + S * 0.12, c + S * 0.12], fill=col); _icons[key] = im.resize((int(size), int(size)), Image.LANCZOS)
    return _icons[key]


# ------------------------------------------------------------------ letters and stickers
_st = {}


def tw(s, size, kind="t"): return font(size, kind).getlength(s)


def ktext(s, size, fill=WHITE, edge=INK, ew=None, kind="t", drop=None, white=0):
    """Chunky letters: colour, dark edge, a hard drop and (white>0) a sticker border around everything."""
    key = ("k", s, int(size), fill, edge, ew, kind, drop, white)
    if key not in _st:
        k = 2; e = int((size * .085 if ew is None else ew) * k); dr = int((size * .06 if drop is None else drop) * k); wh = int(white * k); f = font(size * k, kind); lines = s.split("\n"); lh = int(size * 1.02 * k); w = int(max(f.getlength(l) for l in lines)); p = e + wh + dr + 6; im = Image.new("RGBA", (w + 2 * p, lh * len(lines) + int(size * .25 * k) + 2 * p), (0, 0, 0, 0)); d = ImageDraw.Draw(im); pos = [(im.width / 2, p + size * .60 * k + i * lh) for i in range(len(lines))]
        for (x, y), l in zip(pos, lines):
            if wh: d.text((x, y + dr / 2), l, font=f, fill=WHITE, anchor="mm", stroke_width=e + wh, stroke_fill=WHITE)
        for (x, y), l in zip(pos, lines):
            if dr: d.text((x, y + dr), l, font=f, fill=edge, anchor="mm", stroke_width=e, stroke_fill=edge)
            d.text((x, y), l, font=f, fill=edge, anchor="mm", stroke_width=e, stroke_fill=edge)
        for (x, y), l in zip(pos, lines): d.text((x, y), l, font=f, fill=fill, anchor="mm")
        im = im.resize((im.width // k, im.height // k), Image.LANCZOS); _st[key] = shadowed(im, 8, .35, 6) if wh else im
    return _st[key]


def plain(s, size, fill=INK, kind="f"):
    key = ("p", s, int(size), fill, kind)
    if key not in _st:
        k = 2; f = font(size * k, kind); w = int(f.getlength(s)) + 12 * k; im = Image.new("RGBA", (w, int(size * 1.5 * k)), (0, 0, 0, 0)); ImageDraw.Draw(im).text((6 * k, im.height / 2), s, font=f, fill=fill, anchor="lm"); _st[key] = im.resize((im.width // k, im.height // k), Image.LANCZOS)
    return _st[key]


def sticker(im, w=10, sh=.35):
    """White sticker border around a cut-out picture, with a soft shadow."""
    p = w + 4; q = Image.new("RGBA", (im.width + 2 * p, im.height + 2 * p), (0, 0, 0, 0)); a = Image.new("L", q.size, 0); a.paste(im.getchannel("A"), (p, p)); b = a.resize((q.width // 2, q.height // 2)); b = b.filter(ImageFilter.MaxFilter(w | 1)).filter(ImageFilter.GaussianBlur(1.6)).point(lambda v: 255 if v > 150 else int(max(0, v - 60) * 2.8)); b = b.resize(q.size, Image.BILINEAR); q.paste(WHITE + (255,), (0, 0), b); q.alpha_composite(im, (p, p)); return shadowed(q, 9, sh, 8) if sh else q


def spr(name, h=400, stick=True, flip=False):
    """Cut-out of a real model of the game."""
    key = ("s", name, h, stick, flip)
    if key not in _st:
        im = Image.open(os.path.join(HERE, "build", "sprites", name + ".png")).convert("RGBA"); im = im.resize((max(1, int(im.width * h / im.height)), h), Image.LANCZOS); im = im.transpose(Image.FLIP_LEFT_RIGHT) if flip else im; _st[key] = sticker(im, max(6, h // 38)) if stick else im
    return _st[key]


def star_pts(cx, cy, r, q=.46, rot=0): return [(cx + math.sin(rot + i * math.pi / 5) * r * (1 if i % 2 == 0 else q), cy - math.cos(rot + i * math.pi / 5) * r * (1 if i % 2 == 0 else q)) for i in range(10)]


def star_im(size, fill=1.0, edge=INK, col=YEL):
    key = ("star", int(size), round(fill, 2), edge, col)
    if key not in _st:
        k = 3; S = int(size * 1.2) * k; im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im); P = star_pts(S / 2, S / 2 + S * .03, size * .5 * k, .54); d.line(P + P[:2], fill=edge, width=int(size * .13 * k), joint="curve"); [d.ellipse([x - size * .065 * k, y - size * .065 * k, x + size * .065 * k, y + size * .065 * k], fill=edge) for x, y in P]; d.polygon(P, fill=(238, 226, 205)); m = Image.new("L", (S, S), 0); ImageDraw.Draw(m).polygon(P, fill=255); x0 = S / 2 - size * .48 * k; ImageDraw.Draw(m).rectangle([x0 + size * .96 * k * fill, 0, S, S], fill=0); im.paste(col + (255,), (0, 0), m); _st[key] = im.resize((S // k, S // k), Image.LANCZOS)
    return _st[key]


def stars_row(v, size=80, gap=1.12):
    im = Image.new("RGBA", (int(size * gap * 5 + size * .2), int(size * 1.25)), (0, 0, 0, 0))
    for i in range(5): im.alpha_composite(star_im(size, min(1, max(0, v - i))), (int(i * size * gap), 0))
    return im


def heart_im(size, col=RED):
    key = ("heart", int(size), col)
    if key not in _st:
        k = 3; S = int(size * 1.2) * k; im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im); P = [(S / 2 + 16 * math.sin(a) ** 3 * size * k / 34, S / 2 - (13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)) * size * k / 34) for a in np.linspace(0, 6.283, 60)]; d.line(P, fill=INK, width=int(size * .11 * k), joint="curve"); d.polygon(P, fill=col); d.ellipse([S * .27, S * .25, S * .39, S * .36], fill=(255, 190, 180)); _st[key] = im.resize((S // k, S // k), Image.LANCZOS)
    return _st[key]


# ------------------------------------------------------------------ paper, tape, backgrounds
def paper(w, h, col=PAPER, r=26, edge=None, holes=False, lines=False, ew=7):
    key = ("pap", w, h, col, r, edge, holes, lines)
    if key not in _st:
        k = 2; im = Image.new("RGBA", (w * k, h * k), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.rounded_rectangle([0, 0, w * k - 1, h * k - 1], r * k, fill=col + (255,), outline=edge, width=ew * k if edge else 0)
        if lines:
            for y in range(120, h - 20, 62): d.line([(30 * k, y * k), ((w - 30) * k, y * k)], fill=mix(col, SKY, .35), width=3 * k)
        if holes:
            for x in range(50, w - 30, 70): d.ellipse([(x - 13) * k, 16 * k, (x + 13) * k, 42 * k], fill=(0, 0, 0, 0))
        im = im.resize((w, h), Image.LANCZOS); _st[key] = im
    return _st[key].copy()


def tape(w=190, h=54, col=(255, 214, 92), a=215):
    key = ("tape", w, h, col, a)
    if key not in _st:
        k = 2; im = Image.new("RGBA", (w * k, h * k), (0, 0, 0, 0)); n = 7; z = h * k / n; L_ = [(0 if i % 2 else 9 * k, i * z) for i in range(n + 1)]; R_ = [(w * k - (0 if i % 2 else 9 * k), i * z) for i in range(n, -1, -1)]; d = ImageDraw.Draw(im); d.polygon(L_ + R_, fill=col + (a,)); d.rectangle([16 * k, 7 * k, (w - 16) * k, 14 * k], fill=(255, 255, 255, 70)); _st[key] = im.resize((w, h), Image.LANCZOS)
    return _st[key]


def taped(im, tapes=((.5, 0, 0),), col=(255, 214, 92), w=190):
    """Paper card held by tape: (x 0..1, y 0..1, angle)."""
    p = 44; q = Image.new("RGBA", (im.width + 2 * p, im.height + 2 * p), (0, 0, 0, 0)); q.alpha_composite(im, (p, p)); q = shadowed(q, 14, .3, 12)
    for x, y, r in tapes: paste_c(q, tape(w, 54, col), q.width / 2 + (x - .5) * im.width, q.height / 2 + (y - .5) * im.height, 1, 1, r)
    return q


def board(t, col=CREAM, kind="dots", col2=None):
    """Sunny drawn background that moves a little."""
    c2 = col2 or mix(col, WHITE, .38)
    if kind == "rays":
        key = ("rays", col, c2)
        if key not in _st:
            S = 1160; im = Image.new("RGB", (S, S), col); d = ImageDraw.Draw(im)
            for i in range(12): a = i * math.pi / 6; d.polygon([(S / 2, S / 2), (S / 2 + math.cos(a) * S, S / 2 + math.sin(a) * S), (S / 2 + math.cos(a + .262) * S, S / 2 + math.sin(a + .262) * S)], fill=c2)
            _st[key] = im
        q = _st[key].rotate(t * 7 % 30, resample=Image.BILINEAR); return q.crop((100, 310, 1060, 850)).resize((W, H), Image.BILINEAR)
    key = ("bg", kind, col, c2); P = 160
    if key not in _st:
        k = 2; im = Image.new("RGB", ((W + P) * k // 2, (H + P) * k // 2), col); d = ImageDraw.Draw(im); w, h = im.size
        if kind == "dots":
            for j in range(-1, h // 80 + 2):
                for i in range(-1, w // 80 + 2):
                    for ox in (0, 40): x, y, r = i * 80 + ox, j * 80 + ox, 13; d.ellipse([x - r, y - r, x + r, y + r], fill=c2)
        elif kind == "check":
            for j in range(-1, h // 80 + 2):
                for i in range(-1, w // 80 + 2): d.rectangle([i * 80, j * 80, i * 80 + 39, j * 80 + 39], fill=c2); d.rectangle([i * 80 + 40, j * 80 + 40, i * 80 + 79, j * 80 + 79], fill=c2)
        elif kind == "stripes":
            for i in range(-h // 80 - 2, w // 80 + 2): d.polygon([(i * 80, 0), (i * 80 + 40, 0), (i * 80 + 40 + h, h), (i * 80 + h, h)], fill=c2)
        _st[key] = im.resize((W + P, H + P), Image.BILINEAR)
    o = int(t * 26) % P; return _st[key].crop((P - o, o if kind != "stripes" else 0, P - o + W, (o if kind != "stripes" else 0) + H))


def frame_clip(img, w, col=PAPER, b=16, rot=0):
    """A clip as a printed photo."""
    q = img.resize((w, w * img.height // img.width), Image.BILINEAR); c = Image.new("RGBA", (q.width + 2 * b, q.height + 2 * b), col + (255,)); c.paste(q, (b, b)); return shadowed(c, 14, .35, 12)


def pop(t, t0, d=.32, c=2.0): return 0 if t < t0 else ease_back((t - t0) / d, c)


def wob(t, k=0, a=2.0): return math.sin(t * 2.3 + k * 1.7) * a


# ------------------------------------------------------------------ Claude: message box and code editor on paper
def prompt_box(text, n, t, w=1300, h=330, sent=None):
    im = paper(w, h, PAPER, 40, ORG); d = ImageDraw.Draw(im); im.alpha_composite(claude_icon(84, 0 if sent is None else sent * 300), (40, 30)); d.text((142, 74), "Claude", font=font(50, "t"), fill=INK, anchor="lm"); d.text((w - 46, 74), "one message" if sent is None else "thinking" + "." * (1 + int(t * 4) % 3), font=font(36, "g"), fill=GRAY, anchor="rm"); f = font(54, "f"); lines = [""]
    for wd in text.split(" "):
        if f.getlength((lines[-1] + " " + wd).strip()) > w - 230: lines.append(wd)
        else: lines[-1] = (lines[-1] + " " + wd).strip()
    left = n
    for i, l in enumerate(lines):
        s = l[:max(0, left)]; last = 0 <= left <= len(l); y = 176 + i * 68; d.text((52, y), s, font=f, fill=INK, anchor="lm")
        if last and sent is None and (n < len(text) or int(t * 3) % 2): x = 56 + f.getlength(s); d.rounded_rectangle([x, y - 28, x + 7, y + 28], 3, fill=ORG)
        left -= len(l) + 1
    on = n >= len(text); bx, by = w - 92, h - 82; d.ellipse([bx - 46, by - 46, bx + 46, by + 46], fill=ORG if on else (228, 216, 200)); d.line([(bx, by + 20), (bx, by - 18)], fill=WHITE, width=10); d.line([(bx - 17, by - 3), (bx, by - 20), (bx + 17, by - 3)], fill=WHITE, width=10, joint="curve"); return shadowed(im, 16, .3, 14)


TOK = re.compile(r"(//.*)|('[^']*')|(\d+\.?\d*)|([A-Za-z_]\w*)|(\s+)|(.)"); KW = {"const", "let", "if", "for", "of", "return", "new", "else", "function", "true", "false"}
COLS = {"com": (150, 160, 130), "str": (62, 150, 70), "num": (214, 96, 30), "kw": (196, 52, 92), "fn": (44, 116, 190), "id": INK, "op": (132, 110, 96)}


def code_paper(lines, t, w=1180, title="controls.js", size=40, hi=None, typing=True, cur=None):
    """Editor on graph paper. lines = strings, hi = {line: colour}, cur = (line, column) of the cursor."""
    lh = int(size * 1.62); h = 118 + lh * len(lines) + 34; im = paper(w, h, PAPER, 28, INK, ew=6); d = ImageDraw.Draw(im); d.rounded_rectangle([6, 6, w - 7, 84], 22, fill=YEL); d.rectangle([6, 50, w - 7, 84], fill=YEL); d.rectangle([6, 84, w - 7, 89], fill=INK); d.text((40, 45), title, font=font(38, "t"), fill=INK, anchor="lm"); f = font(size, "mono"); cw = f.getlength("M")
    if typing: s = "Claude is typing" + "." * (1 + int(t * 5) % 3); x = w - 40 - tw("Claude is typing...", 36, "g"); d.text((x, 45), s, font=font(36, "g"), fill=INK, anchor="lm"); im.alpha_composite(claude_icon(52, t * 280), (int(x) - 64, 19))
    for i, l in enumerate(lines):
        y = 112 + i * lh
        if hi and i in hi: d.rounded_rectangle([20, y - 6, w - 20, y + lh - 10], 12, fill=hi[i])
        d.text((74, y + lh / 2 - 8), str(i + 12), font=font(size * .8, "mono"), fill=(206, 190, 172), anchor="rm"); x = 104
        for m in TOK.finditer(l):
            s = m.group(0); c = "com" if m.group(1) else "str" if m.group(2) else "num" if m.group(3) else ("kw" if s in KW else "fn" if l[m.end():m.end() + 1] == "(" else "id") if m.group(4) else "op"; d.text((x, y + lh / 2 - 8), s, font=f, fill=COLS[c], anchor="lm"); x += cw * len(s)
        if cur and cur[0] == i and int(t * 3) % 2 == 0: x = 104 + cw * cur[1]; d.rectangle([x - 2, y - 2, x + 4, y + lh - 14], fill=ORG)
    return shadowed(im, 16, .3, 14)


# ------------------------------------------------------------------ toy buttons, badges
def toy(label, size=70, col=RED, down=0.0, icon=None, tcol=WHITE, padx=58):
    """Fat toy button that can be pressed (down 0..1)."""
    d8 = round(down * 6) / 6; key = ("toy", label, size, col, d8, icon and icon.size, tcol)
    if key not in _st:
        k = 2; iw = icon.width + 22 if icon else 0; w = int(tw(label, size)) + iw + 2 * padx; h = int(size * 1.95); dep = 20; im = Image.new("RGBA", ((w + 16) * k, (h + dep + 16) * k), (0, 0, 0, 0)); d = ImageDraw.Draw(im); y = dep * d8 * .85; r = h * .42
        d.rounded_rectangle([0, y * k, (w + 16) * k - 1, (h + dep + 16) * k - 1], (r + 8) * k, fill=INK); d.rounded_rectangle([8 * k, (y + 8 + 20) * k, (w + 8) * k, (h + dep + 8) * k], r * k, fill=shade(col, .68)); d.rounded_rectangle([8 * k, (y + 8) * k, (w + 8) * k, (y + 8 + h) * k], r * k, fill=col); d.rounded_rectangle([34 * k, (y + 18) * k, (w - 18) * k, (y + 18 + h * .16) * k], 12 * k, fill=mix(col, WHITE, .38)); d.text(((8 + padx + iw) * k, (y + 8 + h * .53) * k), label, font=font(size * k), fill=tcol, anchor="lm", stroke_width=int(size * .05 * k), stroke_fill=shade(col, .55)); im = im.resize((im.width // k, im.height // k), Image.LANCZOS)
        if icon: im.alpha_composite(icon, (8 + padx - 8, int(y + 8 + h * .5 - icon.height / 2)))
        _st[key] = shadowed(im, 12, .3, 10)
    return _st[key]


def thumb(size=100, col=WHITE):
    k = 3; S = size * k; im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im); e = INK + (255,)
    for g, c in ((S * .045, e), (0, col)):
        d.rounded_rectangle([S * .08 - g, S * .46 - g, S * .27 + g, S * .90 + g], S * .05, fill=c); d.rounded_rectangle([S * .33 - g, S * .42 - g, S * .90 + g, S * .90 + g], S * .12, fill=c); d.polygon([(S * .36 - g, S * .5), (S * .52 - g, S * .10 - g), (S * .66 + g, S * .12 - g), (S * .66 + g, S * .5)], fill=c); d.ellipse([S * .50 - g, S * .06 - g, S * .67 + g, S * .24 + g], fill=c)
    for y in (.54, .66, .78): d.line([(S * .70, S * y), (S * .88, S * y)], fill=e, width=int(S * .025))
    return im.resize((size, size), Image.LANCZOS)


def cursor(size=90):
    key = ("cur", size)
    if key not in _st:
        k = 3; S = size * k; im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im); P = [(x * S, y * S) for x, y in ((.15, .06), (.15, .78), (.33, .63), (.46, .92), (.60, .86), (.47, .57), (.72, .55))]; d.line(P + P[:2], fill=INK, width=int(S * .09), joint="curve"); d.polygon(P, fill=WHITE); _st[key] = shadowed(im.resize((size, size), Image.LANCZOS), 6, .35, 5)
    return _st[key]


RATE = [.1, .7, 1.4, 2.1, 2.8, 3.4, 3.9, 4.4, 4.9]                     # stars after every fix
FIX = {1: ("CONTROLS", RED), 2: ("CAMERA", SKY), 3: ("WORLD", GREEN), 4: ("HERO", ORG), 5: ("ENEMIES", VIO), 6: ("JUICE", (255, 150, 40)), 7: ("LIGHT", YEL), 8: ("A BOSS", RED)}


def badge(v, bump=0.0):
    """Store label in the corner: star and rating."""
    key = ("badge", round(v, 1))
    if key not in _st:
        im = paper(236, 92, PAPER, 40, INK, ew=6); im.alpha_composite(star_im(58), (22, 11)); ImageDraw.Draw(im).text((156, 47), f"{v:.1f}", font=font(52), fill=INK, anchor="mm"); _st[key] = shadowed(im, 8, .3, 6)
    return _st[key]


def fix_card(n, t):
    """'FIX 1 of 8' as stickers, t = seconds since it starts."""
    nm, col = FIX[n]; im = board(t + n, mix(col, WHITE, .28), "rays" if n % 2 else "check", mix(col, WHITE, .46)); u = pop(t, .05, .34); c = Image.new("RGBA", (1500, 560), (0, 0, 0, 0)); c.alpha_composite(paper(1500, 560, PAPER, 46, INK, ew=9)); c = taped(c, ((.08, .02, 38), (.92, .02, -38)), w=230); paste_c(im, c, W / 2, H / 2 - 40, .5 + .5 * u, 1, -2)
    paste_c(im, ktext(f"FIX {n} OF 8", 92, INK, WHITE, 0, drop=0), W / 2, 340, pop(t, .12)); z = pop(t, .28, .3, 2.6); paste_c(im, ktext(nm, 220 if len(nm) < 8 else 188, col, INK, 12, drop=12), W / 2, 530, z, 1, -2 + 10 * max(0, 1 - z)); v0, v1 = RATE[n - 1], RATE[n]
    for i in range(8):
        x = W / 2 + (i - 3.5) * 118; on = i < n - 1 or i == n - 1 and t > .75; q = star_im(74, 1.0 if on else 0); paste_c(im, q, x, 720, pop(t, .3 + i * .035) * (1 + (.6 * max(0, 1 - (t - .75) / .25) if i == n - 1 and t > .75 else 0)))
    return im


def like_board(n, t=0):
    """500 likes board, n = shown number."""
    im = paper(880, 420, PAPER, 44, INK, ew=9); d = ImageDraw.Draw(im); im.alpha_composite(sticker(thumb(210, SKY), 8, 0), (44, 74)); T = ktext(str(n), 176, RED, INK, 10, drop=8); im.alpha_composite(T, (int(590 - T.width / 2), -14 + 14)); T = ktext("LIKES", 80, INK, WHITE, 0, drop=0); im.alpha_composite(T, (int(590 - T.width / 2), 218)); d.rounded_rectangle([60, 326, 820, 378], 26, fill=(236, 222, 198), outline=INK, width=6); d.rounded_rectangle([66, 332, 66 + 748 * max(.06, n / 500), 372], 20, fill=GREEN); return taped(im, ((.1, 0, 32), (.9, 0, -32)), w=200)


INVITE = "discord.gg/Hzr9Ed5wg"; BLURPLE = (88, 101, 242)


def discord_logo(s=120, col=WHITE, hole=BLURPLE):
    k = 4; S = s * k; im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.rounded_rectangle([S * .06, S * .14, S * .94, S * .76], S * .2, fill=col); d.polygon([(S * .28, S * .7), (S * .28, S * .95), (S * .54, S * .72)], fill=col)
    for x in (.34, .66): d.ellipse([S * (x - .075), S * .35, S * (x + .075), S * .54], fill=hole)
    return im.resize((s, s), Image.LANCZOS)


def qr(size=300, c={}):
    if size not in c:
        import segno
        M = [list(r) for r in segno.make("https://" + INVITE, error="m").matrix]; n = len(M); q = size // (n + 4); im = Image.new("RGBA", ((n + 4) * q,) * 2, (255, 255, 255, 255)); d = ImageDraw.Draw(im)
        for y, r in enumerate(M):
            for x, v in enumerate(r):
                if v: d.rectangle([(x + 2) * q, (y + 2) * q, (x + 3) * q - 1, (y + 3) * q - 1], fill=(20, 24, 60))
        c[size] = im
    return c[size]


def discord_card(c={}):
    if "im" not in c:
        w, h = 1360, 390; im = paper(w, h, BLURPLE, 50, WHITE, ew=14); im.alpha_composite(discord_logo(170), (62, h // 2 - 88)); T = ktext("JOIN MY DISCORD", 78, WHITE, (52, 60, 160), 6); im.alpha_composite(T, (int(640 - T.width / 2), 62)); T = plain(INVITE, 58, (255, 236, 150), "f"); im.alpha_composite(T, (int(640 - T.width / 2), 206)); q = qr(310); im.alpha_composite(q, (w - q.width - 40, (h - q.height) // 2)); c["im"] = taped(im, ((.06, .02, 40), (.94, .02, -40)), w=200)
    return c["im"]


# ------------------------------------------------------------------ small effects
def bits(img, t, t0, cx, cy, n=26, seed=0, v=900, dur=.9, cols=(RED, YEL, GREEN, SKY, PINK), kind="paper", g=1500, spread=6.283, a0=0):
    """Paper confetti or stars fly from a point."""
    if not t0 <= t < t0 + dur: return
    u = t - t0; r = random.Random(seed); ov = img if img.mode == "RGB" else img; d = ImageDraw.Draw(ov); z = min(1, (dur - u) / .25)
    for i in range(n):
        a = a0 + r.uniform(-.5, .5) * spread; q = r.uniform(.35, 1) * v; k = 1 - math.exp(-3 * u); x = cx + math.cos(a) * q * k / 2; y = cy + math.sin(a) * q * k / 2 + g * u * u * .5; s = r.uniform(9, 19) * z; th = r.uniform(0, 6) + u * r.uniform(-9, 9); c = r.choice(cols)
        if kind == "star": d.polygon(star_pts(x, y, s * 1.5, .5, th), fill=c, outline=INK)
        else: fl = abs(math.cos(th * 1.3)) * .8 + .2; P = [(math.cos(th) * p * s - math.sin(th) * o * s * fl, math.sin(th) * p * s + math.cos(th) * o * s * fl) for p, o in ((-1, -.6), (1, -.6), (1, .6), (-1, .6))]; d.polygon([(x + p, y + o) for p, o in P], fill=c)


def rain(img, t, t0, seed=1, n=70, dur=4.0):
    """Confetti falls over the whole picture."""
    if not t0 <= t < t0 + dur: return
    u = t - t0; r = random.Random(seed); d = ImageDraw.Draw(img)
    for i in range(n):
        x = r.uniform(0, W) + math.sin(u * 3 + i) * 26; y = -40 - r.uniform(0, 700) + u * r.uniform(420, 760); s = r.uniform(9, 18); th = u * r.uniform(-7, 7) + i; f = abs(math.cos(th * 1.4)) * .8 + .2; c = r.choice((RED, YEL, GREEN, SKY, PINK)); d.polygon([(x + math.cos(th) * p * s - math.sin(th) * o * s * f, y + math.sin(th) * p * s + math.cos(th) * o * s * f) for p, o in ((-1, -.6), (1, -.6), (1, .6), (-1, .6))], fill=c)


def circle_mark(img, cx, cy, rx, ry, u, col=RED, w=11):
    """Hand-drawn pen circle, u = how much is drawn."""
    if u <= 0: return
    n = int(70 * min(1, u)); P = [(cx + math.cos(-2.2 + i / 62 * 6.283) * rx * (1 + .03 * math.sin(i * .4) + i * .0012), cy + math.sin(-2.2 + i / 62 * 6.283) * ry * (1 + .03 * math.cos(i * .3) + i * .0012)) for i in range(max(2, n))]; d = ImageDraw.Draw(img)
    for c, k in ((WHITE, w + 9), (col, w)): d.line(P, fill=c, width=k, joint="curve"); [d.ellipse([x - k / 2, y - k / 2, x + k / 2, y + k / 2], fill=c) for x, y in (P[0], P[-1])]


def arrow(img, x0, y0, x1, y1, u=1.0, col=RED, w=16, bend=.2):
    if u <= 0: return
    u = min(1, u); mx, my = (x0 + x1) / 2 - (y1 - y0) * bend, (y0 + y1) / 2 + (x1 - x0) * bend; q = lambda s: ((1 - s) ** 2 * x0 + 2 * s * (1 - s) * mx + s * s * x1, (1 - s) ** 2 * y0 + 2 * s * (1 - s) * my + s * s * y1); P = [q(u * i / 24) for i in range(25)]; a = math.atan2(P[-1][1] - P[-4][1], P[-1][0] - P[-4][0]); L_ = w * 3.2; h = [(P[-1][0] + math.cos(a) * L_ * .5, P[-1][1] + math.sin(a) * L_ * .5)] + [(P[-1][0] - math.cos(a + s) * L_, P[-1][1] - math.sin(a + s) * L_) for s in (.55, -.55)]; d = ImageDraw.Draw(img)
    for c, k in ((WHITE, 10), (col, 0)): d.line(P, fill=c, width=w + k, joint="curve"); d.polygon(h, fill=c); d.line(h + h[:2], fill=c, width=max(1, k + 4), joint="curve")
