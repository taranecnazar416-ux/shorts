"""Look of the time challenge video: pixel-block letters, flip clock, code window, stone buttons, pixel icons, block cubes."""
import math, os, random, re
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

W, H = 1920, 1080
HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = {"t": os.path.join(HERE, "fonts", "Bungee.ttf"), "m": os.path.join(HERE, "fonts", "RubikMonoOne.ttf"), "cap": "/usr/share/fonts/opentype/inter/InterDisplay-ExtraBold.otf", "x": "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf",
         "b": "/usr/share/fonts/opentype/inter/Inter-Bold.otf", "reg": "/usr/share/fonts/opentype/inter/Inter-Regular.otf", "mono": "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Medium.ttf", "monob": "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Bold.ttf"}
WHITE, INK = (255, 255, 255), (20, 16, 34)
RED, GOLD, CYAN, LIME, ORG, PURP = (244, 62, 52), (255, 206, 46), (70, 210, 255), (123, 224, 0), (217, 119, 87), (150, 84, 255)
CREAM = (250, 249, 245)
# colour of every round: (bright, dark, background top, background bottom)
RC = {1: ((123, 224, 0), (28, 112, 30), (18, 66, 92), (24, 120, 74)), 2: ((255, 146, 22), (146, 48, 10), (84, 26, 66), (196, 82, 34)), 3: ((255, 206, 46), (92, 30, 200), (24, 14, 74), (118, 40, 168)), 0: ((70, 210, 255), (20, 70, 160), (14, 18, 52), (34, 46, 128))}
ROUND = {1: "10 MINUTES", 2: "30 MINUTES", 3: "1 HOUR"}

_fc = {}


def font(size, kind="t"):
    k = (int(size), kind)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(FONTS[kind], int(size))
    return _fc[k]


# ------------------------------------------------------------------ basics
def ease(u):
    u = min(1, max(0, u)); return u * u * (3 - 2 * u)


def ease_out(u):
    u = min(1, max(0, u)); return 1 - (1 - u) ** 3


def ease_back(u, c=1.9):
    u = min(1, max(0, u)); return 1 + (c + 1) * (u - 1) ** 3 + c * (u - 1) ** 2


def lerp(a, b, u):
    return a + (b - a) * u


def bounce(u):
    """0 -> 1, falls like a block and bounces twice."""
    u = min(1, max(0, u))
    if u < 0.5: return (u / 0.5) ** 2
    if u < 0.8: return 1 - 0.16 * math.sin((u - 0.5) / 0.3 * math.pi)
    return 1 - 0.045 * math.sin((u - 0.8) / 0.2 * math.pi)


def shade(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c[:3])


def mix(a, b, u):
    return tuple(int(x + (y - x) * u) for x, y in zip(a, b))


def paste_c(img, im, cx, cy, scale=1.0, alpha=1.0, rot=0, sy=None):
    if scale <= 0.01 or alpha <= 0.01:
        return
    if scale != 1.0 or sy is not None:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale * (1 if sy is None else sy)))), Image.BILINEAR)
    if rot:
        im = im.rotate(rot, expand=True, resample=Image.BILINEAR)
    if alpha < 1:
        im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * alpha)))
    img.paste(im, (int(cx - im.width / 2), int(cy - im.height / 2)), im)


def overlay(img, fn):
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0)); fn(ImageDraw.Draw(ov)); img.paste(ov, (0, 0), ov)


def dim(img, k, col=(0, 0, 0)):
    return Image.blend(img, Image.new("RGB", img.size, col), k) if k > 0.004 else img


def flash(img, t, t0, dur=0.22, color=(255, 255, 255), k=0.85):
    return dim(img, (1 - (t - t0) / dur) * k, color) if t0 <= t < t0 + dur else img


def zoom(img, z, cx=W / 2, cy=H / 2):
    if z <= 1.001:
        return img
    w, h = W / z, H / z; x0 = min(W - w, max(0, cx - w / 2)); y0 = min(H - h, max(0, cy - h / 2))
    return img.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + w, y0 + h))


def shake(img, t, t0, dur=0.45, amp=14):
    if not (t0 <= t < t0 + dur):
        return img
    a = amp * (1 - (t - t0) / dur); r = random.Random(int(t * 1000)); return zoom(img, 1 + amp * 0.0026, W / 2 + r.uniform(-a, a), H / 2 + r.uniform(-a, a))


def mblur(img, amt, axis=0):
    k = 1 + amt
    if k < 1.05:
        return img
    if axis == 0:
        return img.resize((max(8, int(W / k)), H), Image.BILINEAR).resize((W, H), Image.BILINEAR)
    return img.resize((W, max(8, int(H / k))), Image.BILINEAR).resize((W, H), Image.BILINEAR)


def roll(img, dx, dy=0):
    return Image.fromarray(np.roll(np.asarray(img), (int(dy), int(dx)), axis=(0, 1)))


def blur(img, f=8, r=2.0, dark=0.3):
    sm = img.resize((W // f, H // f), Image.BILINEAR).filter(ImageFilter.GaussianBlur(r)).resize((W, H), Image.BICUBIC)
    return dim(sm, dark) if dark else sm


def pixelate(img, k):
    if k <= 1:
        return img
    return img.resize((max(1, int(W / k)), max(1, int(H / k))), Image.BOX).resize((W, H), Image.NEAREST)


def glitch(img, amt, seed):
    if amt <= 0:
        return img
    r = random.Random(seed); R, G, B = img.split(); off = int(22 * amt)
    R = R.transform(img.size, Image.AFFINE, (1, 0, -off, 0, 1, 0)); B = B.transform(img.size, Image.AFFINE, (1, 0, off, 0, 1, 0)); out = Image.merge("RGB", (R, G, B))
    for _ in range(int(10 * amt)):
        y = r.randint(0, H - 80); h = r.randint(10, 70); out.paste(out.crop((0, y, W, y + h)), (r.randint(-110, 110), y))
    return out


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
    c = np.linalg.solve(np.array(A, float), np.array([q for p in src for q in p], float)); return im.transform((max(2, int((x1 - x0) * s)), max(2, int((y1 - y0) * s))), Image.PERSPECTIVE, c, Image.BILINEAR)


# ------------------------------------------------------------------ letters made of blocks
GLY = dict(A="01110100011000111111100011000110001", B="11110100011000111110100011000111110", C="01111100001000010000100001000001111", D="11110100011000110001100011000111110", E="11111100001000011110100001000011111", F="11111100001000011110100001000010000", G="01111100001000010111100011000101111", H="10001100011000111111100011000110001", I="11111001000010000100001000010011111", J="00111000100001000010000101001001100", K="10001100101010011000101001001010001", L="10000100001000010000100001000011111", M="10001110111010110101100011000110001", N="10001110011010110011100011000110001", O="01110100011000110001100011000101110", P="11110100011000111110100001000010000", Q="01110100011000110001101011001001101", R="11110100011000111110101001001010001", S="01111100001000001110000010000111110", T="11111001000010000100001000010000100", U="10001100011000110001100011000101110", V="10001100011000110001100010101000100", W="10001100011000110101101011101110001", X="10001100010101000100010101000110001", Y="10001100010101000100001000010000100", Z="11111000010001000100010001000011111")
GLY.update({"0": "01110100011000110001100011000101110", "1": "00100011000010000100001000010001110", "2": "01110100010000100110010001000011111", "3": "11110000010000101110000010000111110", "4": "00010001100101010010111110001000010", "5": "11111100001111000001000011000101110", "6": "01110100001000011110100011000101110", "7": "11111000010001000100001000010000100", "8": "01110100011000101110100011000101110", "9": "01110100011000101111000010000101110", "!": "00100001000010000100001000000000100", "/": "00001000010001000100010001000010000", "?": "01110100010000100110001000000000100", ".": "00000000000000000000000000000000100", ",": "00000000000000000000000000010001000", "-": "00000000000000001110000000000000000", "+": "00000001000010011111001000010000000", ":": "00000001000010000000001000010000000", "%": "11001110010001000100010001001110011", "'": "00100001000010000000000000000000000", "#": "01010010101111101010111110101001010", "&": "01100100101010001000101011001001101", "=": "00000000001111100000111110000000000", ">": "10000010000010000010001000100010000", "<": "00001000100010001000001000001000001"})
_vx = {}


def vgrid(text):
    cols = []
    for ch in text.upper():
        if ch == " ":
            cols += [[0] * 7] * 3; continue
        g = GLY.get(ch, GLY["?"]); m = [[int(g[r * 5 + c]) for r in range(7)] for c in range(5)]
        if ch in "!.':,1I":
            m = [c for c in m if any(c)] if ch != "1" else m[1:4]
        cols += m + [[0] * 7]
    return np.array(cols[:-1]).T.astype(bool)


def vox(text, px=14, col=WHITE, dark=None, depth=None, line=INK, seed=1):
    """Pixel letters built from little blocks: lit top edge, dark side below, thick outline."""
    k = (text, px, col, dark, depth, line)
    if k not in _vx:
        g = vgrid(text); r = random.Random(seed); dark = dark or shade(col, 0.45); dep = int(px * 0.95) if depth is None else depth; o = max(3, int(px * 0.42)); h, w = g.shape; im = Image.new("RGBA", (w * px + 2 * o, h * px + dep + 2 * o), (0, 0, 0, 0)); d = ImageDraw.Draw(im); C = [(x, y) for y in range(h) for x in range(w) if g[y, x]]
        for x, y in C:
            d.rectangle([x * px, y * px, x * px + px + 2 * o - 1, y * px + px + dep + 2 * o - 1], fill=line)
        for x, y in C:
            d.rectangle([x * px + o, y * px + o, x * px + px + o - 1, y * px + px + dep + o - 1], fill=dark)
        for x, y in C:
            c = shade(col, r.uniform(0.94, 1.03)); X, Y = x * px + o, y * px + o; d.rectangle([X, Y, X + px - 1, Y + px - 1], fill=c); e = max(1, px // 7)
            if y == 0 or not g[y - 1, x]:
                d.rectangle([X, Y, X + px - 1, Y + e], fill=mix(c, WHITE, 0.55))
            if px >= 10:
                d.line([X + px - 1, Y, X + px - 1, Y + px - 1], fill=shade(c, 0.8)); d.line([X, Y + px - 1, X + px - 1, Y + px - 1], fill=shade(c, 0.74))
        _vx[k] = im
    return _vx[k]


def slam(img, t, t0, text, cx, cy, px=16, col=WHITE, dur=None, dark=None, rot=0, mode="drop"):
    """Block title that drops in (or pops), bounces and leaves."""
    if t < t0 or (dur is not None and t >= t0 + dur):
        return
    u = t - t0; out = 0 if dur is None else max(0, (u - (dur - 0.16)) / 0.16); im = vox(text, px, col, dark)
    if mode == "drop":
        v = bounce(u / 0.42); y = cy - (1 - v) * 460; sq = 1 - 0.22 * max(0, 1 - abs(u - 0.23) / 0.07); paste_c(img, im, cx, y + out * 90, 1 - 0.35 * out, min(1, u / 0.05) * (1 - out), rot, sy=sq)
    else:
        paste_c(img, im, cx, cy, (2.1 - 1.1 * ease_out(u / 0.16)) * (1 - 0.4 * out), min(1, u / 0.05) * (1 - out), rot)


# ------------------------------------------------------------------ stone buttons and panels with pixel corners
_pb = {}


def pbox(w, h, fill, edge=INK, c=8, alpha=255):
    k = (int(w), int(h), fill, edge, c, alpha)
    if k not in _pb:
        w, h = int(w), int(h); im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im); F = fill[:3] + (alpha,)
        d.rectangle([c, 0, w - c - 1, h - 1], fill=edge + (255,)); d.rectangle([0, c, w - 1, h - c - 1], fill=edge + (255,)); d.rectangle([c, c, w - c - 1, h - c - 1], fill=F)
        d.rectangle([c, c, w - c - 1, c + c // 2], fill=mix(fill[:3], WHITE, 0.4) + (alpha,)); d.rectangle([c, c, c + c // 2, h - c - 1], fill=mix(fill[:3], WHITE, 0.22) + (alpha,)); d.rectangle([c, h - c - 1 - c // 2 - 2, w - c - 1, h - c - 1], fill=shade(fill, 0.66) + (alpha,)); d.rectangle([w - c - 1 - c // 2, c + c // 2, w - c - 1, h - c - 1], fill=shade(fill, 0.8) + (alpha,)); _pb[k] = im
    return _pb[k]


_lb = {}


def label_img(text, size=46, col=WHITE, tcol=INK, icon=None, kind="t", pad=None):
    k = (text, size, col, tcol, None if icon is None else id(icon), kind)
    if k not in _lb:
        f = font(size, kind); pad = pad or int(size * 0.62); iw = 0 if icon is None else icon.width + int(size * 0.35); w = int(f.getlength(text)) + 2 * pad + iw; h = int(size * 1.72); im = pbox(w, h, col, c=max(5, size // 7)).copy()
        if icon is not None:
            im.alpha_composite(icon, (pad, (h - icon.height) // 2))
        ImageDraw.Draw(im).text((pad + iw, h / 2 + size * 0.03), text, font=f, fill=tcol, anchor="lm"); _lb[k] = im
    return _lb[k]


def label(img, t, t0, text, cx, cy, col=WHITE, size=46, dur=None, tcol=INK, icon=None, rot=0, side=None, once=None, snd="ui_pop"):
    """Stone button that pops in. side: None = pop, 'l'/'r' = slides in from that side."""
    if t < t0 or (dur is not None and t >= t0 + dur):
        return
    if once:
        once(t0, snd)
    u = t - t0; out = 0 if dur is None else max(0, (u - (dur - 0.14)) / 0.14); im = label_img(text, size, col, tcol, icon)
    if side:
        s = -1 if side == "l" else 1; paste_c(img, im, cx + s * 900 * (1 - ease_out(u / 0.3)) + s * 900 * out, cy, 1, 1, rot)
    else:
        paste_c(img, im, cx, cy, ease_back(u / 0.26) * (1 - out), 1, rot + 5 * math.sin(u * 22) * max(0, 1 - u / 0.4))


def stamp(img, t, t0, text, cx, cy, col=RED, size=70, rot=-7, tcol=WHITE, dur=None):
    if t < t0 or (dur is not None and t >= t0 + dur):
        return
    u = t - t0; paste_c(img, label_img(text, size, col, tcol), cx, cy, 2.3 - 1.3 * ease_out(u / 0.15), min(1, u / 0.06), rot)


# ------------------------------------------------------------------ flip clock
_cd = {}


def flap(ch, h):
    k = (ch, h)
    if k not in _cd:
        w = int(h * (0.74 if ch != ":" else 0.34)); im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        if ch == ":":
            for y in (0.32, 0.62):
                s = h * 0.13; d.rectangle([w / 2 - s / 2, h * y, w / 2 + s / 2, h * y + s], fill=WHITE)
        else:
            r = int(h * 0.09); d.rounded_rectangle([1, 1, w - 2, h - 2], r, fill=(18, 18, 28), outline=(58, 58, 78), width=max(1, h // 60)); d.rounded_rectangle([3, 3, w - 4, h // 2], r, fill=(44, 44, 60)); d.rectangle([3, h // 4, w - 4, h // 2], fill=(44, 44, 60)); d.text((w / 2, h * 0.52), ch, font=font(h * 0.74, "m"), fill=WHITE, anchor="mm")
            m = Image.new("L", (w, h), 0); ImageDraw.Draw(m).rectangle([0, h // 2, w, h], fill=46); im.paste((0, 0, 0, 255), (0, 0), ImageChops.multiply(m, im.getchannel("A"))); d.rectangle([0, h // 2 - max(1, h // 70), w, h // 2 + max(1, h // 70)], fill=(6, 6, 12)); s = h * 0.09; d.rectangle([0, h / 2 - s / 2, s * 0.6, h / 2 + s / 2], fill=(110, 110, 134)); d.rectangle([w - s * 0.6, h / 2 - s / 2, w, h / 2 + s / 2], fill=(110, 110, 134))
        _cd[k] = im
    return _cd[k]


def flip_digit(a, b, u, h):
    """Card falls from a to b (u 0..1)."""
    A, B_ = flap(a, h), flap(b, h)
    if a == b or u >= 1:
        return B_
    im = Image.new("RGBA", A.size, (0, 0, 0, 0)); m = h // 2; im.paste(B_.crop((0, 0, A.width, m)), (0, 0)); im.paste(A.crop((0, m, A.width, h)), (0, m))
    if u < 0.5:
        q = max(1, int(m * math.cos(u * math.pi))); p = A.crop((0, 0, A.width, m)).resize((A.width, q), Image.BILINEAR); im.paste(p, (0, m - q), p)
    else:
        q = max(1, int(m * -math.cos(u * math.pi))); p = B_.crop((0, m, A.width, h)).resize((A.width, q), Image.BILINEAR); im.paste(p, (0, m), p)
    return im


def mmss(s):
    s = max(0, int(s)); return f"{s // 60:02d}:{s % 60:02d}"


def clock(secs, h=150, accent=LIME, rate=1.0, frame=True, up=False):
    """Flip clock. secs = time shown (float), rate = how many seconds pass per second of video, up = counts up."""
    s = max(0.0, secs); cur = int(s) if up else int(math.ceil(s - 1e-6)); prev = max(0, cur - 1 if up else cur + 1); fr = (s - cur) if up else (cur - s); u = min(1, fr / max(1e-3, min(1, 0.24 * abs(rate)))) if abs(rate) < 6 else 0.34 + 0.5 * ((secs * 7.13) % 1)
    if cur == 0 and not up and s <= 0:
        u = 1
    h = max(8, int(h)); a, b = mmss(prev), mmss(cur); cards = [flip_digit(x, y, u, h) for x, y in zip(a, b)]; g = int(h * 0.05); w = sum(c.width for c in cards) + g * 4; p = int(h * 0.15) if frame else 0; im = Image.new("RGBA", (w + 2 * p, h + 2 * p), (0, 0, 0, 0))
    if frame:
        im.alpha_composite(pbox(im.width, im.height, accent, c=max(5, h // 18)))
        ImageDraw.Draw(im).rectangle([p * 0.62, p * 0.62, im.width - p * 0.62, im.height - p * 0.62], fill=(8, 8, 16, 255))
    x = p
    for c in cards:
        im.alpha_composite(c, (x, p)); x += c.width + g
    return im


def hud(img, rnd, secs, rate=1.0, x=44, y=34, h=74, k=1.0):
    """Corner clock with the name of the round."""
    c, d, *_ = RC[rnd]; n = label_img(f"ROUND {rnd}", int(h * 0.42), c, INK); q = clock(secs, h, c, rate); im = Image.new("RGBA", (max(n.width, q.width), n.height + q.height - 4), (0, 0, 0, 0)); im.alpha_composite(n, (0, 0)); im.alpha_composite(q, (0, n.height - 4))
    if k >= 0.999:
        img.paste(im, (x, y), im)
    else:
        paste_c(img, im, x + im.width / 2 - (1 - k) * 500, y + im.height / 2)


def chip(img, rnd, x=44, y=36):
    """Which version are we looking at."""
    im = label_img(ROUND[rnd] + " VERSION", 32, RC[rnd][0], INK); img.paste(im, (x, y), im)


# ------------------------------------------------------------------ pixel pictures
PAL = {".": None, "k": INK, "w": WHITE, "r": (232, 52, 48), "R": (160, 24, 34), "y": (255, 206, 46), "Y": (214, 150, 20), "g": (96, 200, 60), "G": (40, 130, 44), "b": (64, 150, 255), "B": (30, 80, 190), "s": (190, 198, 214), "S": (120, 130, 152), "o": (255, 140, 40), "p": (247, 154, 160), "P": (226, 112, 122), "v": (150, 84, 255), "V": (96, 40, 190), "n": (150, 98, 54), "N": (98, 60, 32), "c": (110, 240, 255), "d": (60, 60, 80)}
PIX = {
    "lock": ["..kkkk..", ".kssssk.", "kskkkksk", "ksk..ksk", "ksk..ksk", "kkkkkkkk", "kyyyyyyk", "kyykkyyk", "kyykkyyk", "kYykkyYk", "kYYYYYYk", "kkkkkkkk"],
    "bug": ["k..kk..k.", ".kk..kk..", "..kkkk...", ".krrrrk..", "krrkkrrk.", "krkrrkrk.", "kkrrrrkk.", "krrkkrrk.", "k.kkkk.k.", "k......k."],
    "shoe": [".........kkkk..", "........kwwwwk.", "....k..kbbbbwk.", "...kwkkbbbbbwk.", "..kbwbwbbbbbbk.", "kkkbbwbwbbbbbk.", "kwbbbbbbbbbbbbk", "kwwbbbbbbbbbbbk", "kwwwwwwwwwwwwwk", "ksssssssssssssk", ".kkkkkkkkkkkkk."],
    "glasses": ["kkkkkkkkkkkkkkkk", "kwkkkkkkkkwkkkkk", ".kwkkkk..kkwkkk.", ".kkwkkk..kkkwkk.", "..kkkk....kkkk.."],
    "thumb": [".....kk.....", "....kwwk....", "....kwwk....", "...kwwwk....", "..kwwwwkkkk.", "kkkwwwwwwwwk", "kbkwwwwwwwwk", "kbkwwwwwwwk.", "kbkwwwwwwwwk", "kbkwwwwwwwk.", "kbkswwwwwwk.", "kkkkkkkkkk.."],
    "bell": [".....kk.....", "....kyyk....", "...kyyyyk...", "..kywyyyyk..", "..kywyyyyk..", "..kyyyyyyk..", "..kyyyyyyk..", ".kyyyyyyyyk.", "kyyyyyyyyyYk", "kkkkkkkkkkkk", "....kYYk....", ".....kk....."],
    "check": [".......kk", "......kgk", ".....kggk", "kk..kggk.", "kgkkggk..", "kggggk...", ".kggk....", "..kk....."],
    "cross": ["kk....kk", "krk..krk", ".krkkrk.", "..krrk..", "..krrk..", ".krkkrk.", "krk..krk", "kk....kk"],
    "crown": ["k....k....k", "kk..kyk..kk", "kyk.kyk.kyk", "kyykyyykyyk", "kyyyyryyyyk", "kYYYYYYYYYk", "kkkkkkkkkkk"],
    "heart": [".kk.kk.", "krrkrrk", "krwrrrk", "krrrrrk", ".krrrk.", "..krk..", "...k..."],
    "file": ["kkkkkkkk...", "kwwwwwwkk..", "kwwwwwwksk.", "kwwwwwwkkkk", "kwwwwwwwwwk", "kwwwwwwwwwk", "kwwwwwwwwwk", "kwwwwwwwwwk", "kwwwwwwwwwk", "kwwwwwwwwwk", "kwwwwwwwwwk", "kkkkkkkkkkk"],
    "skull": [".kkkkkkk.", "kwwwwwwwk", "kwkkwkkwk", "kwkkwkkwk", "kwwwkwwwk", ".kwwwwwk.", ".kwkwkwk.", ".kkkkkkk."],
    "warn": [".....kk.....", "....kyyk....", "....kyyk....", "...kykkyk...", "...kykkyk...", "..kyykkyyk..", "..kyykkyyk..", ".kyyyyyyyyk.", ".kyyykkyyyk.", "kyyyykkyyyyk", "kyyyyyyyyyyk", "kkkkkkkkkkkk"],
    "gloop": ["..y.....y..", "..k.....k..", "kkkkkkkkkkk", "kvvvvvvvvvk", "kvkkvvvkkvk", "kvkkvvvkkvk", "kvvvvvvvvvk", "kvvkkkkkvvk", "kvvkwkwkvvk", "kVVVVVVVVVk", "kkkkkkkkkkk"],
    "pig": [".kk......kk.", "kPpk.kk.kpPk", "kPppkppkppPk", ".kppppppppk.", "kpwwppppwwpk", "kpwkppppkwpk", "kpppPPPPpppk", "krpPkPPkPprk", ".kppPPPPppk.", "..kppppppk..", "...kkkkkk..."],
    "hand": ["....kk.......", "...kwwk......", "...kwwk......", "...kwwkkk....", "...kwwkwwkkk.", "...kwwkwwkwwk", "kk.kwwwwwwwwk", "kwkkwwwwwwwwk", "kwwkwwwwwwwwk", ".kwwwwwwwwwwk", "..kwwwwwwwwk.", "...kwwwwwwwk.", "....kkkkkkk.."],
    "arrow": ["kkkkkkkkk....", "kwwwwwwwk....", ".kwwwwwwk....", "..kwwwwwk....", ".kwwwwwwk....", "kwwwwkwwk....", "kwwwk.kwk....", "kwwk...kk....", ".kk.........."],
    "orange": ["...kGk...", "..kkGkk..", ".kooookk.", "koowooook", "koowooook", "kooooooYk", "koooooYYk", ".kooYYYk.", "..kkkkk.."],
    "gem": ["..kkkkk..", ".kcwcccck", "kcwccccck", "kkkkkkkkk", ".kcccBck.", "..kccBk..", "...kck...", "....k...."],
    "tri": ["kk......", "kwkk....", "kwwwkk..", "kwwwwwkk", "kwwwwwkk", "kwwwkk..", "kwkk....", "kk......"],
}
_px = {}


def pix(name, px=10, sub=None):
    k = (name, px, str(sub))
    if k not in _px:
        rows = PIX[name]; w = max(len(r) for r in rows); im = Image.new("RGBA", (w, len(rows)), (0, 0, 0, 0))
        for y, r in enumerate(rows):
            for x, ch in enumerate(r):
                c = (sub or {}).get(ch, PAL[ch])
                if c:
                    im.putpixel((x, y), c + (255,))
        _px[k] = im.resize((w * px, len(rows) * px), Image.NEAREST)
    return _px[k]


# ------------------------------------------------------------------ cubes painted with the textures of the game
TINT = {"grass": (122, 196, 74), "leaves": (96, 178, 60), "needles": (60, 132, 84), "blossom": (255, 176, 214)}
_cb, _tx = {}, {}


def texture(name):
    if name not in _tx:
        a = np.asarray(Image.open(os.path.join(HERE, "cards", "tex", name + ".png")).convert("RGB")).astype(np.float32)
        if name in TINT:
            a = a * np.array(TINT[name]) / 200
        if name == "grass_side":
            m = (np.abs(a[..., 0] - a[..., 2]) < 14) & (a[..., 0] > 80); m[14:] = False; a = np.where(m[..., None], a * np.array(TINT["grass"]) / 190, a)
        _tx[name] = np.clip(a, 0, 255)
    return _tx[name]


def cube(name, s=90):
    """Isometric block, s = length of an edge in pixels."""
    k = (name, s)
    if k not in _cb:
        S = s * 2; cw, ch = int(S * 1.74), int(S * 2.02); yy, xx = np.mgrid[0:ch, 0:cw].astype(np.float32); xx -= cw / 2; yy -= S * 0.505; cx, sx = 0.866 * S, 0.5 * S; out = np.zeros((ch, cw, 4), np.float32); top, side = ("grass", "grass_side") if name == "grass" else (name + "_top" if name in ("log", "boom") else name,) + (name,)
        def face(u, v, tx, sh):
            m = (u >= 0) & (u < 1) & (v >= 0) & (v < 1); q = texture(tx); c = q[np.clip((v * 32).astype(int), 0, 31), np.clip((u * 32).astype(int), 0, 31)] * sh; e = np.minimum(np.minimum(u, 1 - u), np.minimum(v, 1 - v)); c = c * np.where(e < 0.045, 0.66, 1)[..., None]; out[m, :3] = c[m]; out[m, 3] = 255
        a, b = xx / cx, yy / sx; face((a + b + 1) / 2, (b - a + 1) / 2, top, 1.06)
        for sgn, sh in ((-1, 0.82), (1, 0.6)):
            u = (xx / cx + 1) if sgn < 0 else xx / cx; edge = (sx + sx * (xx / cx)) if sgn < 0 else (sx - sx * (xx / cx)); face(u, (yy - edge + 0) / S, side, sh)
        im = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA"); _cb[k] = im.resize((cw // 2, ch // 2), Image.LANCZOS)
    return _cb[k]


_st = {}
CUBES = {0: ["roof", "lantern", "marble", "crystal", "brick"], 1: ["mossy", "blossom", "marble", "lantern", "roofred"], 2: ["planks", "brick", "roofred", "gold", "boom"], 3: ["crystal", "gold", "marble", "lantern", "lava"]}


def stage(t, rnd=0, dark=0.0):
    """Animated background: colour of the round, big soft squares and floating blocks."""
    k = ("bg", rnd)
    if k not in _st:
        c0, c1 = RC[rnd][2], RC[rnd][3]; y, x = np.mgrid[0:135, 0:240]; u = np.clip(y / 135 * 0.8 + x / 240 * 0.2, 0, 1)[..., None]; a = np.array(c0) * (1 - u) + np.array(c1) * u; r = np.random.default_rng(3 + rnd); n = np.kron(r.uniform(-1, 1, (9, 16)), np.ones((15, 15))); a = a * (1 + 0.055 * n[..., None]); v = 1 - 0.5 * np.clip((np.hypot((x - 120) / 120, (y - 67) / 67) - 0.5), 0, 1); _st[k] = Image.fromarray(np.clip(a * v[..., None], 0, 255).astype(np.uint8)).resize((W, H), Image.NEAREST)
    img = _st[k].copy()
    for i in range(15):
        r = random.Random(i * 7 + rnd); s = r.choice((46, 64, 90)); sp = 30 + s * 0.75; x = r.random() * W; y = H + 200 - (r.random() * (H + 400) + t * sp) % (H + 400); q = cube(CUBES[rnd][i % 5], s); paste_c(img, q, x + 26 * math.sin(t * 0.7 + i), y, 1, 1 if s > 60 else 0.85)
    return dim(img, dark) if dark else img


# ------------------------------------------------------------------ Claude mark + prompt card + code window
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


def prompt_card(text, n, t, w=1240, h=330, sent=None):
    """Claude's message box while you type (n letters are there). sent = seconds since it was sent, or None."""
    im = Image.new("RGBA", (w, h + 60), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.rounded_rectangle([0, 0, w - 1, h - 1], 40, fill=CREAM, outline=(222, 218, 208), width=3); ic = claude_icon(84, 0 if sent is None else sent * 260); im.alpha_composite(ic, (40, 34)); d.text((144, 76), "Claude", font=font(44, "b"), fill=(38, 36, 32), anchor="lm")
    d.text((w - 44, 76), "one prompt" if sent is None else "thinking" + "." * (1 + int(t * 4) % 3), font=font(32, "reg"), fill=(150, 146, 138), anchor="rm"); d.line([36, 136, w - 36, 136], fill=(228, 224, 214), width=3); cur = "|" if n < len(text) and int(t * 3.4) % 2 == 0 else ""; f = font(50, "b"); lines, cx = [""], 0
    for wd in text.split(" "):
        if f.getlength((lines[-1] + " " + wd).strip()) > w - 230:
            lines.append(wd)
        else:
            lines[-1] = (lines[-1] + " " + wd).strip()
    left = n
    for i, l in enumerate(lines):
        s = l[:max(0, left)]; last = 0 <= left <= len(l); d.text((52, 196 + i * 66), s + (cur if last else ""), font=f, fill=(38, 36, 32), anchor="lm"); left -= len(l) + 1
    on = n >= len(text); bx = w - 92; by = h - 78; d.rounded_rectangle([bx - 42, by - 42, bx + 42, by + 42], 24, fill=ORG if on else (226, 214, 206)); d.line([(bx, by + 20), (bx, by - 18)], fill=WHITE, width=9); d.line([(bx - 17, by - 3), (bx, by - 20), (bx + 17, by - 3)], fill=WHITE, width=9, joint="curve")
    return im


KW = {"const", "let", "var", "function", "return", "if", "else", "for", "of", "in", "while", "new", "import", "export", "from", "class", "break", "continue", "do", "switch", "case", "default", "await", "async", "true", "false", "null", "uniform", "vec3", "vec4", "vec2", "float", "void", "varying", "discard"}
TOK = re.compile(r"(//.*?$)|('(?:[^'\\]|\\.)*'|\"(?:[^\"\\]|\\.)*\")|(\b\d+\.?\d*\b|\B\.\d+\b|0x[0-9a-fA-F]+)|([A-Za-z_$][\w$]*)|(\s+)|(.)", re.M)
COLS = {"kw": (255, 122, 178), "str": (166, 226, 120), "num": (255, 184, 92), "fn": (110, 206, 255), "id": (226, 230, 244), "op": (150, 160, 190), "com": (112, 122, 150)}


class Code:
    """Real source code of the games, wrapped and coloured like in an editor."""
    def __init__(self, path, start=0, cols=88, rows=400):
        src = open(os.path.join(HERE, path)).read().split("\n")[start:]; self.rows, self.len = [], []; no = start
        for ln in src:
            no += 1; cur, cw, first = [], 0, True
            for m in TOK.finditer(ln):
                s = m.group(0); c = "com" if m.group(1) else "str" if m.group(2) else "num" if m.group(3) else ("kw" if s in KW else "fn" if ln[m.end():m.end() + 1] == "(" else "id") if m.group(4) else "op"
                while s:
                    k = min(len(s), cols - cw)
                    if len(s) > k and cw > 0 and len(s) < cols:
                        self._add(cur, no if first else None); cur, cw, first = [], 0, False; continue
                    cur.append((s[:k], COLS[c])); cw += k; s = s[k:]
                    if cw >= cols:
                        self._add(cur, no if first else None); cur, cw, first = [], 0, False
            self._add(cur, no if first else None)
            if len(self.rows) > rows:
                break
        self.cum = np.cumsum([0] + self.len)

    def _add(self, cur, no):
        self.rows.append((list(cur), no)); self.len.append(max(1, sum(len(s) for s, _ in cur)))


_rw = {}


def code_window(code, n, t, w=1300, h=760, title="game.js", size=25, spin=True, foot=None, accent=LIME):
    """Dark editor with n letters already typed; scrolls by itself."""
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.rounded_rectangle([0, 0, w - 1, h - 1], 22, fill=(21, 22, 36), outline=(74, 78, 112), width=3); d.rounded_rectangle([3, 3, w - 4, 62], 20, fill=(34, 36, 56)); d.rectangle([3, 40, w - 4, 62], fill=(34, 36, 56))
    for i, c in enumerate(((255, 96, 88), (255, 190, 46), (40, 202, 66))):
        d.ellipse([24 + i * 34, 22, 44 + i * 34, 42], fill=c)
    d.rounded_rectangle([146, 12, 146 + 74 + font(27, "b").getlength(title), 62], 12, fill=(21, 22, 36)); d.text((172, 37), title, font=font(27, "b"), fill=WHITE, anchor="lm")
    if spin:
        s = "Claude is typing" + "." * (1 + int(t * 5) % 3); f = font(27, "b"); x = w - 40 - f.getlength("Claude is typing..."); d.text((x, 34), s, font=f, fill=ORG, anchor="lm"); im.alpha_composite(claude_icon(40, t * 260), (int(x) - 52, 13))
    lh = int(size * 1.46); top = 80; vis = (h - top - (64 if foot else 16)) // lh; k = int(np.searchsorted(code.cum, n, "right")) - 1; k = min(max(0, k), len(code.rows) - 1); a = max(0, k - vis + 2); f = font(size, "mono"); cw = f.getlength("M"); x0 = 92
    for i in range(a, min(len(code.rows), a + vis)):
        if i > k:
            break
        y = top + (i - a) * lh; toks, no = code.rows[i]; left = n - code.cum[i] if i == k else 10 ** 9
        if no:
            d.text((x0 - 26, y), str(no), font=f, fill=(92, 98, 130), anchor="ra")
        if i == k:
            d.rectangle([x0 - 12, y - 4, w - 8, y + lh - 5], fill=(36, 38, 60)); x = x0
            for s, c in toks:
                if left <= 0: break
                s = s[:int(left)]; left -= len(s); d.text((x, y), s, font=f, fill=c); x += len(s) * cw
            d.rectangle([x + 1, y, x + 13, y + lh - 9], fill=accent)
        else:
            key = (id(code), i, size)
            if key not in _rw:
                q = Image.new("RGBA", (int(cw * 100), lh + 4), (0, 0, 0, 0)); e = ImageDraw.Draw(q); x = 0
                for s, c in toks:
                    e.text((x, 0), s, font=f, fill=c); x += len(s) * cw
                _rw[key] = q
            im.alpha_composite(_rw[key].crop((0, 0, min(_rw[key].width, w - x0 - 8), lh + 4)), (x0, y))
    if foot:
        d.rectangle([3, h - 58, w - 4, h - 20], fill=(30, 32, 50)); d.rounded_rectangle([3, h - 40, w - 4, h - 4], 20, fill=(30, 32, 50)); d.text((30, h - 31), foot, font=font(27, "b"), fill=(190, 198, 226), anchor="lm")
    return im


def diary(img, t, items, x=60, y=860, col=LIME, up=True):
    """Claude's real diary: time chip + short note; new notes push the old ones up."""
    shown = [i for i in items if t >= i[0]]
    for j, (t0, tm, text) in enumerate(reversed(shown[-4:])):
        u = ease_back((t - t0) / 0.28); push = sum(ease((t - q[0]) / 0.2) for q in shown[-4:][len(shown[-4:]) - j:]) if j else 0; k = ("dia", tm, text, col)
        if k not in _lb:
            a = label_img(tm, 32, col, INK, kind="m"); f = font(34, "b"); w = int(f.getlength(text)) + 56; im = Image.new("RGBA", (a.width + w + 6, a.height), (0, 0, 0, 0)); im.alpha_composite(pbox(w, a.height, (24, 22, 40), c=5, alpha=235), (a.width + 6, 0)); im.alpha_composite(a, (0, 0)); ImageDraw.Draw(im).text((a.width + 34, a.height / 2 + 1), text, font=f, fill=WHITE, anchor="lm"); _lb[k] = im
        im = _lb[k]; paste_c(img, im, x + im.width / 2 - (1 - min(1, u)) * 900, y - push * 68, 1, 1 if j < 3 else 0.6)


# ------------------------------------------------------------------ movement helpers
def burst(img, t, t0, cx, cy, cols, n=26, seed=0, v=900, dur=0.8, size=22):
    """Little blocks fly away."""
    if not t0 <= t < t0 + dur:
        return
    u = t - t0; d = ImageDraw.Draw(img); r = random.Random(seed)
    for i in range(n):
        a = r.uniform(0, 6.283); q = r.uniform(0.35, 1) * v; x = cx + math.cos(a) * q * u; y = cy + math.sin(a) * q * u * 0.8 - 260 * u + 1500 * u * u; s = r.uniform(0.4, 1) * size * (1 - u / dur) + 2; c = cols[i % len(cols)]; d.rectangle([x - s, y - s, x + s, y + s], fill=shade(c, 0.55)); d.rectangle([x - s, y - s, x + s * 0.72, y + s * 0.72], fill=c)


def pointer(img, x, y, down=0.0, px=6):
    """White hand. (x, y) = finger tip."""
    im = pix("hand", px); s = 1 - 0.16 * down
    if s != 1:
        im = im.resize((int(im.width * s), int(im.height * s)), Image.NEAREST)
    img.paste(im, (int(x - 4.8 * px * s), int(y)), im)


def rays(img, cx, cy, t, col, alpha, n=14, spin=26):
    def fn(d):
        for k in range(n):
            a = math.radians(k * 360 / n + t * spin); b = a + math.radians(360 / n / 2.2); d.polygon([(cx, cy), (cx + math.cos(a) * 1700, cy + math.sin(a) * 1700), (cx + math.cos(b) * 1700, cy + math.sin(b) * 1700)], fill=col + (int(alpha),))
    overlay(img, fn)


def ring(img, x, y, r, col=RED, width=12, t=0.0):
    """Hand-drawn looking circle made of little squares around a bug."""
    d = ImageDraw.Draw(img); n = max(16, int(r * 6.283 / 30))
    for i in range(n):
        a = i / n * 6.283 + t * 0.9; q = width * 0.62 if i % 2 else width; X, Y = x + math.cos(a) * r, y + math.sin(a) * r * 0.86; d.rectangle([X - q - 3, Y - q - 3, X + q + 3, Y + q + 3], fill=INK); d.rectangle([X - q, Y - q, X + q, Y + q], fill=col)


# ------------------------------------------------------------------ Discord invitation (own drawing + QR code)
INVITE = "discord.gg/Hzr9Ed5wg"


def discord_logo(s=120, col=WHITE):
    k = 4; S = s * k; im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.rounded_rectangle([S * .06, S * .14, S * .94, S * .76], S * .2, fill=col); d.polygon([(S * .28, S * .7), (S * .28, S * .95), (S * .54, S * .72)], fill=col)
    for x in (.34, .66):
        d.ellipse([S * (x - .075), S * .35, S * (x + .075), S * .54], fill=(88, 101, 242))
    return im.resize((s, s), Image.LANCZOS)


def qr(size=300, c={}):
    if size not in c:
        import segno
        M = [list(r) for r in segno.make("https://" + INVITE, error="m").matrix]; n = len(M); q = size // (n + 4); im = Image.new("RGBA", ((n + 4) * q,) * 2, (255, 255, 255, 255)); d = ImageDraw.Draw(im)
        for y, r in enumerate(M):
            for x, v in enumerate(r):
                if v:
                    d.rectangle([(x + 2) * q, (y + 2) * q, (x + 3) * q - 1, (y + 3) * q - 1], fill=(20, 24, 60))
        c[size] = im
    return c[size]


def discord_card(c={}):
    if "im" not in c:
        w, h = 1320, 384; im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); im.alpha_composite(pbox(w, h, (88, 101, 242), c=14)); d = ImageDraw.Draw(im); im.alpha_composite(discord_logo(150), (48, h // 2 - 82)); im.alpha_composite(vox("JOIN MY", 10, WHITE), (226, 62)); im.alpha_composite(vox("DISCORD", 14, GOLD), (226, 152)); d.text((230, h - 68), INVITE, font=font(52, "b"), fill=WHITE, anchor="lm"); q = qr(316); im.alpha_composite(q, (w - q.width - 36, (h - q.height) // 2)); c["im"] = im
    return c["im"]
