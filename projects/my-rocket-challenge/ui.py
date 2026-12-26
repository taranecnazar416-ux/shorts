"""Look of the rocket car challenge video: night race broadcast. Slanted letters, LED clock, start lights, race flags, speedometer, neon."""
import math, os, random, re
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

W, H = 1920, 1080
HERE = os.path.dirname(os.path.abspath(__file__)); _f = lambda n: os.path.join(HERE, "fonts", n + ".ttf")
FONTS = {"k": _f("KanitBlackItalic"), "x": _f("KanitXBoldItalic"), "n": _f("BarlowCondItalic"), "u": _f("BarlowCond"), "r": _f("RacingSans"), "b": "/usr/share/fonts/opentype/inter/Inter-Bold.otf", "reg": "/usr/share/fonts/opentype/inter/Inter-Regular.otf",
         "mono": "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Medium.ttf", "monob": "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Bold.ttf"}
WHITE, INK, NIGHT = (255, 255, 255), (9, 10, 22), (16, 17, 34)
MINT, PINK, YEL, SUN, VIO, LIME, ORG, RED, GREEN = (28, 242, 192), (255, 46, 99), (255, 210, 31), (255, 138, 36), (138, 60, 255), (126, 224, 40), (217, 119, 87), (255, 38, 46), (40, 226, 96)
RC = {0: (MINT, PINK), 1: ((255, 72, 150), LIME), 2: ((255, 176, 30), VIO), 3: (MINT, PINK)}      # colours of every round: main, second
ROUND = {1: "10 MINUTES", 2: "30 MINUTES", 3: "1 HOUR"}
SK = 0.2                                                # slant of every panel (same angle as the letters)
_fc = {}


def font(size, kind="k"):
    k = (int(size), kind)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(FONTS[kind], int(size))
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


def glowlay(img, fn, r=10, k=1.0, base=True):
    """Draws light: fn(draw) on black, blurred and added to the picture (at half size, so it is quick)."""
    g = Image.new("RGB", (W // 2, H // 2)); fn(ImageDraw.Draw(g)); b = g.filter(ImageFilter.GaussianBlur(r)); b = ImageChops.add(b, g.filter(ImageFilter.GaussianBlur(r * 3)))
    if base: b = ImageChops.add(b, g)
    if k != 1: b = b.point(lambda v: int(min(255, v * k)))
    return ImageChops.add(img, b.resize((W, H), Image.BILINEAR))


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


# ------------------------------------------------------------------ slanted panels
_sl = {}


def slab(w, h, fill=NIGHT, edge=None, ew=4, alpha=255, bar=None, bw=16, stripes=None):
    """Slanted panel. bar = coloured edge on the left; stripes = thin diagonal lines on the right. Drawn at 2x."""
    key = (int(w), int(h), fill, edge, ew, alpha, bar, bw, stripes)
    if key not in _sl:
        k = 2; s = int(h * SK) * k; Wd, Hd = int(w) * k + s, int(h) * k; im = Image.new("RGBA", (Wd, Hd), (0, 0, 0, 0)); d = ImageDraw.Draw(im); P = lambda a, b: [(a + s, 0), (b + s, 0), (b, Hd), (a, Hd)]; d.polygon(P(0, Wd - s - 1), fill=fill[:3] + (alpha,))
        if stripes:
            m = Image.new("L", im.size, 0); ImageDraw.Draw(m).polygon(P(0, Wd - s - 1), fill=255); ov = Image.new("RGBA", im.size, (0, 0, 0, 0)); e = ImageDraw.Draw(ov); n = 5
            for i in range(n):
                a = Wd - s - (i + 1) * 44 * k // 2; e.polygon(P(a, a + (16 - i * 3) * k // 2), fill=stripes[:3] + (230 - i * 40,))
            im.paste(ov, (0, 0), ImageChops.multiply(m, ov.getchannel("A")))
        if edge: d.line(P(ew * k // 2, Wd - s - ew * k // 2) + [P(ew * k // 2, 0)[0]], fill=edge, width=ew * k, joint="curve")
        if bar: d.polygon(P(0, bw * k), fill=bar)
        _sl[key] = im.resize((Wd // k, Hd // k), Image.LANCZOS)
    return _sl[key]


_tx = {}


def ktext(text, size, col=WHITE, kind="k", edge=INK, ew=0, depth=0, dcol=None, grad=None, shine=False, sh=0.0, sp=0):
    """Letters as an RGBA picture: optional colour gradient, dark edge, depth to the lower right and soft shadow."""
    key = (text, int(size), col, kind, edge, ew, depth, dcol, grad, shine, sh, sp)
    if key not in _tx:
        k = 2; f = font(size * k, kind); xs, x = [], 0
        for i, c in enumerate(text):
            xs.append(x); x += f.getlength(text[i:i + 2]) - (f.getlength(text[i + 1]) if i + 1 < len(text) else 0) + sp * k
        p = int(size * .34 + ew + depth + (18 if sh else 0)) * k; w = int(x) + 2 * p; h = int(size * 1.12) * k + 2 * p; base = p + int(size * .98) * k; mk = Image.new("L", (w, h), 0); d = ImageDraw.Draw(mk)
        for c, a in zip(text, xs): d.text((p + a, base), c, font=f, fill=255, anchor="ls")
        fat = mk
        if ew:
            fat = Image.new("L", (w, h), 0); d = ImageDraw.Draw(fat)
            for c, a in zip(text, xs): d.text((p + a, base), c, font=f, fill=255, anchor="ls", stroke_width=int(ew * k), stroke_fill=255)
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        if sh: im.paste((0, 0, 0, 255), (0, 0), ImageChops.offset(fat, 0, 6 * k).filter(ImageFilter.GaussianBlur(9 * k)).point(lambda v: int(min(255, v * sh))))
        dc = dcol or shade(col, .35)
        for i in range(depth * k, 0, -2): im.paste(dc + (255,), (0, 0), ImageChops.offset(fat, int(i * .7), i))
        if ew: im.paste(edge + (255,), (0, 0), fat)
        if grad:
            a = np.linspace(0, 1, h)[:, None, None]; t0 = (base - size * .74 * k) / h; t1 = base / h; u = np.clip((a - t0) / (t1 - t0), 0, 1); g = np.array(col)[None, None] * (1 - u) + np.array(grad)[None, None] * u; im.paste(Image.fromarray(np.broadcast_to(g, (h, w, 3)).astype(np.uint8)), (0, 0), mk)
        else: im.paste(col + (255,), (0, 0), mk)
        if shine:
            y = base - int(size * .36 * k); q = Image.new("L", (w, h), 0); ImageDraw.Draw(q).polygon([(0, 0), (w, 0), (w, y - int(size * .1 * k)), (0, y + int(size * .1 * k))], fill=70); im.paste((255, 255, 255, 255), (0, 0), ImageChops.multiply(q, mk))
        _tx[key] = im.resize((w // k, h // k), Image.LANCZOS)
    return _tx[key]


def tw(text, size, kind="k"):
    return font(size, kind).getlength(text)


def big(img, t, t0, text, cx, cy, size=170, col=WHITE, grad=None, dur=None, edge=INK, ew=7, depth=12, dcol=None, rot=4, side=-1, out=1, lines=True):
    """Giant title: rushes in from the side with speed blur, brakes, drives on slowly and races away."""
    if t < t0 or (dur and t > t0 + dur):
        return
    im = ktext(text, size, col, ew=ew, edge=edge, depth=depth, dcol=dcol, grad=grad, shine=True, sh=.55); u = (t - t0) / .3; a = ease_out(u); dx = side * (1 - a) * 1500 - side * 14 * min(1.5, t - t0); k = 1 + .0 * a; bl = (1 - a) * 9
    if dur and t > t0 + dur - .2:
        v = (t - t0 - dur + .2) / .2; dx += -side * out * ease_in(v) * 2100; bl = max(bl, v * 8)
    if bl > .3:
        n = max(2, int(im.width / (1 + bl))); im = im.resize((n, im.height), Image.BILINEAR).resize((im.width, im.height), Image.BILINEAR)
    if lines and u < 2.2:
        r = random.Random(int(t0 * 100)); q = max(0, 1 - u / 2.2)
        def fn(d):
            for i in range(16):
                y = cy + r.uniform(-.62, .62) * size; L_ = r.uniform(200, 900) * (0.4 + q); x = cx + dx - side * -im.width * r.uniform(-.1, .55); d.polygon([(x, y), (x + side * L_, y - 2 - rot * L_ * .0), (x + side * L_, y + 2), (x, y + r.uniform(3, 8))], fill=(col if i % 3 else WHITE) + (int(190 * q),))
        overlay(img, fn)
    paste_c(img, im, cx + dx, cy, k, 1, rot)


def tag(img, t, t0, text, cx, cy, col=MINT, size=46, dur=None, tcol=INK, kind="k", rot=0, sub=None, icon=None, fill=None, anchor="c", once=None, snd="tag"):
    """Slanted label that opens like a door from the left."""
    if t < t0 or (dur and t > t0 + dur):
        return
    if once: once(t0, snd)
    f = fill or col; w = tw(text, size, kind) + size * 1.1 + (size * 1.25 if icon else 0); h = size * 1.42; key = ("tag", text, size, col, tcol, kind, fill, icon and id(icon))
    if key not in _tx:
        b = slab(w, h, f, bar=(WHITE if f == col else col), bw=int(size * .2)).copy(); x = size * .62 + h * SK * .5
        if icon: ic = icon.resize((int(size * 1.12),) * 2, Image.LANCZOS); b.alpha_composite(ic, (int(x), int(h / 2 - ic.height / 2))); x += size * 1.3
        T_ = ktext(text, size, tcol, kind); p = (T_.width - tw(text, size, kind)) / 2; b.alpha_composite(T_, (int(x - p), int(h / 2 - T_.height / 2 - size * .03))); _tx[key] = shadowed(b, 9, .5, 7)
    im = _tx[key]; u = ease_out((t - t0) / .24); v = ease_in((t - t0 - dur + .16) / .16) if dur else 0; X = cx + (w / 2 if anchor == "l" else -w / 2 if anchor == "r" else 0) - (1 - u) * 90 + v * 120
    if u < 1 or v > 0:
        m = Image.new("L", im.size, 0); s = im.height * SK; a, b_ = v * (im.width + s), u * (im.width + s); ImageDraw.Draw(m).polygon([(a, 0), (b_, 0), (b_ - s, im.height), (a - s, im.height)], fill=255); im = im.copy(); im.putalpha(ImageChops.multiply(im.getchannel("A"), m))
    paste_c(img, im, X, cy, 1, 1, rot)


# ------------------------------------------------------------------ LED numbers (seven bars per digit)
SEG = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd", "6": "afgedc", "7": "abc", "8": "abcdefg", "9": "abcdfg", " ": "", "-": "g"}
_ld = {}


def led(text, h=90, col=MINT, off=True):
    key = (text, int(h), col, off)
    if key not in _ld:
        k = 3; Hh = int(h) * k; w = int(Hh * .56); th = Hh * .115; g = Hh * .018; sl = .12; cw = int(Hh * .7); widths = [int(Hh * .3) if c in ":." else cw for c in text]; pad = int(Hh * .22); im = Image.new("RGBA", (sum(widths) + 2 * pad, Hh + 2 * pad), (0, 0, 0, 0)); lit = Image.new("L", im.size, 0); dk = Image.new("L", im.size, 0); x = pad
        def bar(d, x0, y0, x1, y1):
            if y0 == y1: p = [(x0 + g, y0), (x0 + g + th / 2, y0 - th / 2), (x1 - g - th / 2, y0 - th / 2), (x1 - g, y0), (x1 - g - th / 2, y0 + th / 2), (x0 + g + th / 2, y0 + th / 2)]
            else: p = [(x0, y0 + g), (x0 + th / 2, y0 + g + th / 2), (x0 + th / 2, y1 - g - th / 2), (x0, y1 - g), (x0 - th / 2, y1 - g - th / 2), (x0 - th / 2, y0 + g + th / 2)]
            d.polygon([(a + (pad + Hh - b) * sl, b) for a, b in p], fill=255)
        for c, cwid in zip(text, widths):
            y0, y1, y2 = pad + th / 2, pad + Hh / 2, pad + Hh - th / 2; xa, xb = x + th / 2, x + w - th / 2
            if c == "?":
                d = ImageDraw.Draw(lit); bar(d, xa, y0, xb, y0); bar(d, xb, y0, xb, y1); xm = (xa + xb) / 2; bar(d, xm, y1, xb, y1); bar(d, xm, y1, xm, y1 + (y2 - y1) * .5); q = th * .66; X = xm + (pad + Hh - y2) * sl; d.ellipse([X - q, y2 - q, X + q, y2 + q], fill=255)
            elif c in ":.":
                for y in ((pad + Hh * .32, pad + Hh * .7) if c == ":" else (y2,)):
                    q = th * .62; X = x + cwid * .32 + (pad + Hh - y) * sl; ImageDraw.Draw(lit).ellipse([X - q, y - q, X + q, y + q], fill=255)
            else:
                S_ = {"a": (xa, y0, xb, y0), "g": (xa, y1, xb, y1), "d": (xa, y2, xb, y2), "f": (xa, y0, xa, y1), "e": (xa, y1, xa, y2), "b": (xb, y0, xb, y1), "c": (xb, y1, xb, y2)}
                for s, v in S_.items(): bar(ImageDraw.Draw(lit if s in SEG.get(c, "") else dk), *v)
            x += cwid
        if off: im.paste(shade(col, .16) + (255,), (0, 0), dk)
        gl = lit.filter(ImageFilter.GaussianBlur(Hh * .07)); G = Image.new("RGBA", im.size, col + (0,)); G.putalpha(gl.point(lambda v: int(v * .75))); im = Image.alpha_composite(G, im); im.paste(mix(col, WHITE, .35) + (255,), (0, 0), lit); _ld[key] = im.resize((im.width // k, im.height // k), Image.LANCZOS)
    return _ld[key]


def mmss(s):
    s = max(0, int(s + .999)); return f"{s // 60:02d}:{s % 60:02d}"


def hud(img, rnd, secs, x=54, y=42, k=1.0, warn=False, t=0.0):
    """Clock of the round: slanted black box, round number and LED time left."""
    c = RC[rnd][0]; col = RED if warn and int(t * 4) % 2 == 0 else c; w, h = int(430 * k), int(104 * k); im = slab(w, h, INK, bar=c, bw=int(14 * k), alpha=236).copy(); T_ = ktext("ROUND", 24 * k, WHITE, "x"); N = ktext(str(rnd), 58 * k, c, "k"); im.alpha_composite(T_, (int(52 * k - T_.width * .0 - 8 * k), int(18 * k - T_.height * .24))); im.alpha_composite(N, (int(84 * k - N.width / 2), int(70 * k - N.height / 2))); L_ = led(mmss(secs), 58 * k, col); im.alpha_composite(L_, (int(142 * k), int(h / 2 - L_.height / 2))); q = shadowed(im, 10, .5, 6); img.paste(q, (int(x - 20), int(y - 20)), q)


def bigclock(img, secs, cx, cy, h=230, col=MINT, t=0.0, frame=True):
    """Huge LED board."""
    L_ = led(mmss(secs), h, col)
    if frame:
        w = int(L_.width * .98); b = slab(w, h * 1.5, INK, edge=(52, 56, 92), ew=5, alpha=245); paste_c(img, shadowed(b, 18, .6, 14), cx, cy)
    paste_c(img, L_, cx, cy)


# ------------------------------------------------------------------ start lights, flags, speedometer
def lights(img, n, cx=W / 2, cy=300, r=62, green=False, sy=0):
    """Five round lamps on a black bar; n = how many are red."""
    w = r * 2.9 * 5; b = slab(w, r * 2.9, INK, edge=(56, 60, 96), ew=5); paste_c(img, shadowed(b, 18, .6, 14), cx, cy + sy); xs = [cx + (i - 2) * r * 2.75 for i in range(5)]
    d = ImageDraw.Draw(img)
    for i, x in enumerate(xs):
        on = green or i < n; c = GREEN if green else RED; d.ellipse([x - r, cy + sy - r, x + r, cy + sy + r], fill=c if on else (38, 14, 22), outline=(76, 80, 116), width=5)
        if on: d.ellipse([x - r * .55, cy + sy - r * .62, x + r * .2, cy + sy - r * .05], fill=mix(c, WHITE, .55))
    if n or green:
        def fn(d):
            for i, x in enumerate(xs):
                if green or i < n: q = r * .95; d.ellipse([(x - q) / 2, (cy + sy - q) / 2, (x + q) / 2, (cy + sy + q) / 2], fill=shade(GREEN if green else RED, .62))
        img = glowlay(img, fn, 16, 1.0, base=False)
    return img


def flagtex(w, h, t, cols=(WHITE, INK), cell=None, amp=.06, seed=0):
    """Waving flag. cols: two colours = chequered; one = plain."""
    y, x = np.mgrid[0:h, 0:w].astype(np.float32); ph = x / w * 7.5 - t * 7 + seed; q = np.sin(ph) * amp * h * (.25 + x / w); X = x + np.cos(ph * .9) * w * .01; Y = y + q; c = cell or h / 6
    if len(cols) == 2: m = ((np.floor(X / c) + np.floor(Y / c)) % 2)[..., None]; im = np.array(cols[0])[None, None] * m + np.array(cols[1])[None, None] * (1 - m)
    else: im = np.broadcast_to(np.array(cols[0], np.float32)[None, None], (h, w, 3))
    lt = (.8 + .28 * np.cos(ph + .9))[..., None]; return Image.fromarray(np.clip(im * lt, 0, 255).astype(np.uint8))


def waveflag(col, w=250, h=170, t=0.0, cols=None):
    """A flag on a stick (RGBA)."""
    p = 26; im = Image.new("RGBA", (w + 60, h + 2 * p + 90), (0, 0, 0, 0)); d = ImageDraw.Draw(im); tex = flagtex(w, h + 2 * p, t, cols or (col,), h / 4); m = Image.new("L", tex.size, 0); top, bot = [], []
    for i in range(0, w + 1, 6):
        q = math.sin(i / w * 7.5 - t * 7) * .06 * (h + 2 * p) * (.25 + i / w); top.append((i, p - q)); bot.append((i, p + h - q))
    ImageDraw.Draw(m).polygon(top + bot[::-1], fill=255); im.paste(tex, (22, 0), m); d.rounded_rectangle([10, 6, 24, h + 2 * p + 86], 6, fill=(214, 218, 232)); return im


def flagcard(img, t, t0, text, col=YEL, dur=2.4, x=W / 2, y=196, sub=None, size=62, once=None, snd="flag"):
    """Race control message: a waving flag and a slanted message (yellow = bug, green = fixed)."""
    if not t0 <= t < t0 + dur:
        return
    if once: once(t0, snd)
    u = ease_back((t - t0) / .32); v = ease_in((t - t0 - dur + .18) / .18); w = tw(text, size) + 330; b = slab(w, 128, INK, bar=col, bw=18, alpha=240).copy(); T_ = ktext(text, size, col); b.alpha_composite(T_, (int(232 - (T_.width - tw(text, size)) / 2), int((46 if not sub else 30) + 16 - T_.height / 2 + size * .02) + (0 if sub else 0)))
    if sub: s = ktext(sub, 30, WHITE, "x"); b.alpha_composite(s, (int(226 - (s.width - tw(sub, 30, "x")) / 2), int(97 - s.height / 2)))
    X = x + (1 - u) * -1500 + v * 1900; paste_c(img, shadowed(b, 14, .55, 10), X, y); paste_c(img, waveflag(col, 170, 112, t), X - w / 2 + 118, y + 8, 1, 1, 8)


def gauge(img, cx, cy, r, val, t, top=10, col=MINT, num=None, broken=False, label="OUT OF 10"):
    """Speedometer. val = where the needle is (0..top, may go over)."""
    a0, a1 = 215, -35; A = lambda v: math.radians(a0 + (a1 - a0) * v / top); key = ("gauge", int(r), col)
    if key not in _tx:
        k = 2; R = int(r * k); im = Image.new("RGBA", (R * 2 + 80, R * 2 + 80), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c = R + 40
        for i, q in enumerate((1, .985, .955)): d.ellipse([c - R * q, c - R * q, c + R * q, c + R * q], fill=[(70, 74, 112), (24, 26, 48), INK][i])
        for i in range(101):
            v = i / 10; a = A(v); L_ = .15 if i % 10 == 0 else .1 if i % 5 == 0 else .055; q = RED if v > 8 else WHITE; d.line([(c + math.cos(a) * R * .92, c - math.sin(a) * R * .92), (c + math.cos(a) * R * (.92 - L_), c - math.sin(a) * R * (.92 - L_))], fill=q, width=int(R * (.02 if i % 10 == 0 else .008)))
        for i in range(11): a = A(i); f = font(R * .15, "k"); d.text((c + math.cos(a) * R * .65, c - math.sin(a) * R * .65), str(i), font=f, fill=RED if i > 8 else WHITE, anchor="mm")
        d.arc([c - R * .96, c - R * .96, c + R * .96, c + R * .96], -math.degrees(A(8)), -a1, fill=RED, width=int(R * .03)); _tx[key] = shadowed(im.resize((im.width // k, im.height // k), Image.LANCZOS), 18, .6, 12)
    im = _tx[key]; paste_c(img, im, cx, cy)
    if val > .02:
        def arc(d): d.arc([(cx - r * .8) / 2, (cy - r * .8) / 2, (cx + r * .8) / 2, (cy + r * .8) / 2], -a0, -math.degrees(A(min(val, top + .4))), fill=col, width=max(3, int(r * .035)))
        img = glowlay(img, arc, 7, 1.0)
    a = A(val); d = ImageDraw.Draw(img); px, py = -math.sin(a), -math.cos(a); tip = (cx + math.cos(a) * r * .84, cy - math.sin(a) * r * .84); ba = (cx - math.cos(a) * r * .16, cy + math.sin(a) * r * .16); q = r * .032; d.polygon([(tip[0] + px * 2, tip[1] + py * 2), (ba[0] + px * q, ba[1] + py * q), (ba[0] - px * q, ba[1] - py * q), (tip[0] - px * 2, tip[1] - py * 2)], fill=RED); d.ellipse([cx - r * .085, cy - r * .085, cx + r * .085, cy + r * .085], fill=(210, 214, 230)); d.ellipse([cx - r * .05, cy - r * .05, cx + r * .05, cy + r * .05], fill=INK)
    if num is not None: L_ = led(num, r * .26, col, off=True); paste_c(img, L_, cx, cy + r * .5); T_ = ktext(label, r * .085, (170, 176, 210), "x"); paste_c(img, T_, cx, cy + r * .75)
    if broken:
        r_ = random.Random(4); p0 = (cx + r * .55, cy - r * .1)
        for i in range(13):
            a = r_.uniform(0, 6.28); p = [p0]; L_ = 0
            while L_ < r * 1.3:
                s = r_.uniform(.1, .28) * r; a += r_.uniform(-.4, .4); q = (p[-1][0] + math.cos(a) * s, p[-1][1] + math.sin(a) * s); L_ += s
                if (q[0] - cx) ** 2 + (q[1] - cy) ** 2 > (r * .96) ** 2: break
                p.append(q)
            if len(p) > 1: d.line(p, fill=(236, 244, 255), width=3)
    return img


# ------------------------------------------------------------------ Claude: icon, message box, code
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


def prompt_box(text, n, t, w=1300, h=300, sent=None, col=ORG, hint=None):
    """Dark glass message box with a glowing orange line; n letters are typed. sent = seconds since it was sent."""
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.rounded_rectangle([0, 0, w - 1, h - 1], 34, fill=(17, 18, 36, 244), outline=(74, 78, 118), width=3); a = (t * 420) % (w + 500) - 250
    for i in range(3): d.line([(max(34, a - 230), 1 + i), (max(34, min(w - 34, a + 230)), 1 + i)], fill=col, width=2)
    im.alpha_composite(claude_icon(78, 0 if sent is None else sent * 300), (38, 30)); d.text((134, 70), "Claude", font=font(42, "b"), fill=WHITE, anchor="lm"); d.text((w - 42, 70), hint or ("one prompt" if sent is None else "thinking" + "." * (1 + int(t * 4) % 3)), font=font(30, "reg"), fill=(150, 156, 190), anchor="rm")
    f = font(50, "b"); lines = [""]
    for wd in text.split(" "):
        if f.getlength((lines[-1] + " " + wd).strip()) > w - 230: lines.append(wd)
        else: lines[-1] = (lines[-1] + " " + wd).strip()
    left = n
    for i, l in enumerate(lines):
        s = l[:max(0, left)]; last = 0 <= left <= len(l); y = 158 + i * 66; d.text((48, y), s, font=f, fill=WHITE, anchor="lm")
        if last and n < len(text) + 1 and sent is None and (n < len(text) or int(t * 3) % 2): x = 50 + f.getlength(s); d.rectangle([x, y - 28, x + 5, y + 28], fill=col)
        left -= len(l) + 1
    on = n >= len(text); bx, by = w - 86, h - 74; d.ellipse([bx - 42, by - 42, bx + 42, by + 42], fill=col if on else (50, 52, 82)); d.line([(bx, by + 19), (bx, by - 17)], fill=WHITE, width=9); d.line([(bx - 16, by - 3), (bx, by - 19), (bx + 16, by - 3)], fill=WHITE, width=9, joint="curve"); return im


KW = {"const", "let", "var", "function", "return", "if", "else", "for", "of", "in", "while", "new", "import", "export", "from", "class", "break", "continue", "do", "switch", "case", "default", "await", "async", "true", "false", "null", "uniform", "vec3", "vec4", "vec2", "float", "void", "varying", "discard", "def", "lambda", "not", "and", "or", "is", "None", "True", "False", "as", "elif", "with", "try", "except", "pass", "global", "yield"}
TOK = re.compile(r"(//.*?$|#\s.*?$)|('(?:[^'\\]|\\.)*'|\"(?:[^\"\\]|\\.)*\")|(\b\d+\.?\d*\b|\B\.\d+\b|0x[0-9a-fA-F]+)|([A-Za-z_$][\w$]*)|(\s+)|(.)", re.M)
COLS = {"kw": (255, 92, 140), "str": (255, 214, 92), "num": (255, 158, 84), "fn": (64, 232, 204), "id": (232, 236, 250), "op": (138, 146, 186), "com": (104, 112, 150)}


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
                    if len(s) > k and cw > 0 and len(s) < cols: self._add(cur, no if first else None); cur, cw, first = [], 0, False; continue
                    cur.append((s[:k], COLS[c])); cw += k; s = s[k:]
                    if cw >= cols: self._add(cur, no if first else None); cur, cw, first = [], 0, False
            self._add(cur, no if first else None)
            if len(self.rows) > rows: break
        self.cum = np.cumsum([0] + self.len)

    def _add(self, cur, no):
        self.rows.append((list(cur), no)); self.len.append(max(1, sum(len(s) for s, _ in cur)))


_rw = {}


def code_win(code, n, t, w=1240, h=760, title="game.js", size=25, accent=MINT, foot=None, icon=True):
    """Editor in the race look: no frame, a neon line at the side and at the top, n letters typed."""
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.rectangle([0, 0, w - 1, h - 1], fill=(12, 13, 28, 246)); d.rectangle([0, 0, w - 1, 66], fill=(24, 26, 50, 255)); d.rectangle([0, 0, 9, h - 1], fill=accent); T_ = ktext(title, 34, WHITE, "x"); s = slab(tw(title, 34, "x") + 60, 50, (12, 13, 28)); im.alpha_composite(s, (28, 16)); im.alpha_composite(T_, (int(62 - (T_.width - tw(title, 34, "x")) / 2), int(40 - T_.height / 2)))
    if icon:
        s = "Claude is typing" + "." * (1 + int(t * 5) % 3); f = font(27, "b"); x = w - 36 - f.getlength("Claude is typing..."); d.text((x, 34), s, font=f, fill=ORG, anchor="lm"); im.alpha_composite(claude_icon(42, t * 280), (int(x) - 54, 12))
    lh = int(size * 1.46); top = 84; vis = (h - top - (66 if foot else 12)) // lh; k = int(np.searchsorted(code.cum, n, "right")) - 1; k = min(max(0, k), len(code.rows) - 1); a = max(0, k - vis + 2); f = font(size, "mono"); cw = f.getlength("M"); x0 = 98
    for i in range(a, min(len(code.rows), a + vis)):
        if i > k: break
        y = top + (i - a) * lh; toks, no = code.rows[i]; left = n - code.cum[i] if i == k else 10 ** 9
        if no: d.text((x0 - 26, y), str(no), font=f, fill=(84, 90, 128), anchor="ra")
        if i == k:
            d.rectangle([10, y - 4, w - 1, y + lh - 5], fill=(30, 33, 62)); x = x0
            for s, c in toks:
                if left <= 0: break
                s = s[:int(left)]; left -= len(s); d.text((x, y), s, font=f, fill=c); x += len(s) * cw
            d.rectangle([x + 1, y, x + 13, y + lh - 9], fill=accent)
        else:
            key = (id(code), i, size)
            if key not in _rw:
                q = Image.new("RGBA", (int(cw * 100), lh + 4), (0, 0, 0, 0)); e = ImageDraw.Draw(q); x = 0
                for s, c in toks: e.text((x, 0), s, font=f, fill=c); x += len(s) * cw
                _rw[key] = q
            im.alpha_composite(_rw[key].crop((0, 0, min(_rw[key].width, w - x0 - 8), lh + 4)), (x0, y))
    if foot: d.rectangle([10, h - 58, w - 1, h - 1], fill=(24, 26, 50, 255)); T_ = ktext(foot, 30, accent, "x"); im.alpha_composite(T_, (int(34 - (T_.width - tw(foot, 30, "x")) / 2), int(h - 29 - T_.height / 2)))
    return im


# ------------------------------------------------------------------ small effects
def sparks(img, t, t0, cx, cy, col=YEL, n=40, seed=0, v=1500, dur=.7, a0=0, spread=6.283):
    """Short glowing lines fly away from a point."""
    if not t0 <= t < t0 + dur:
        return img
    u = t - t0; r = random.Random(seed)
    def fn(d):
        for i in range(n):
            a = a0 + r.uniform(-.5, .5) * spread; q = r.uniform(.3, 1) * v; x = cx + math.cos(a) * q * u; y = cy + math.sin(a) * q * u + 1300 * u * u; b = max(0, 1 - u / dur); vx, vy = math.cos(a) * q, math.sin(a) * q + 2600 * u; L_ = .022 * b + .004; d.line([(x / 2, y / 2), ((x - vx * L_) / 2, (y - vy * L_) / 2)], fill=shade(mix(col, WHITE, r.random() * .6), b), width=r.choice((2, 2, 3)))
    return glowlay(img, fn, 4, 1.0)


def speedlines(img, t, k=1.0, col=WHITE, cx=W / 2, cy=H / 2, n=54, inner=.52):
    """Lines rush to the edges."""
    r = random.Random(int(t * 24))
    def fn(d):
        for i in range(n):
            a = r.uniform(0, 6.283); q = r.uniform(inner, 1.0) * 1000; L_ = r.uniform(140, 520); w = r.uniform(.002, .007); d.polygon([(cx + math.cos(a) * q * 1.2, cy + math.sin(a) * q * .72), (cx + math.cos(a - w) * (q + L_) * 1.4, cy + math.sin(a - w) * (q + L_)), (cx + math.cos(a + w) * (q + L_) * 1.4, cy + math.sin(a + w) * (q + L_))], fill=col + (int(150 * k * r.random()),))
    overlay(img, fn)


def reticle(img, x, y, r, t, col=RED, u=1.0):
    """Target around a bug: four corners that close in, and a slowly turning broken circle."""
    d = ImageDraw.Draw(img); q = r * (1 + (1 - ease_out(u)) * 1.6); L_ = q * .42
    for w, c in ((14, INK), (8, col)):
        for sx in (-1, 1):
            for sy in (-1, 1): d.line([(x + sx * q, y + sy * (q - L_)), (x + sx * q, y + sy * q), (x + sx * (q - L_), y + sy * q)], fill=c, width=w, joint="curve")
        for i in range(8): a = t * 70 + i * 45; d.arc([x - q * .74, y - q * .74, x + q * .74, y + q * .74], a, a + 22, fill=c, width=w - 2)


# ------------------------------------------------------------------ Discord invitation (own drawing + QR code)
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
        w, h = 1330, 360; im = slab(w, h, BLURPLE, bar=MINT, bw=22, stripes=None).copy(); im.alpha_composite(discord_logo(150), (118, h // 2 - 80)); a = ktext("JOIN MY DISCORD", 84, WHITE); b = ktext(INVITE, 56, (222, 255, 246), "x"); im.alpha_composite(a, (int(292 - (a.width - tw("JOIN MY DISCORD", 84)) / 2), int(140 - a.height / 2))); im.alpha_composite(b, (int(284 - (b.width - tw(INVITE, 56, "x")) / 2), int(234 - b.height / 2))); q = qr(290); im.alpha_composite(q, (w - q.width - 24, (h - q.height) // 2)); c["im"] = shadowed(im, 18, .6, 14)
    return c["im"]
