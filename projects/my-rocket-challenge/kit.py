"""Scenes and props of the video: night road, broadcast background, slanted film windows, boost meter, buttons, keys, versus card, podium."""
import math, random
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter
from ui import *
from fx import sprite, slant_mask, smoke, streak

HAZ = (255, 196, 20)
_k = {}


def bloom(img, k=.55, th=130, r=9):
    """Soft glow around everything that is bright."""
    s = img.resize((W // 4, H // 4), Image.BILINEAR); b = s.point(lambda v: 0 if v < th else int((v - th) * 255 / (255 - th))); g = ImageChops.add(b.filter(ImageFilter.GaussianBlur(r / 2)), b.filter(ImageFilter.GaussianBlur(r * 1.7))).point(lambda v: int(v * k)); return ImageChops.add(img, g.resize((W, H), Image.BICUBIC))


def edges(img, col, k=.6):
    """Coloured light from the edges of the picture (caution!)."""
    if k <= .01:
        return img
    if "edge" not in _k:
        y, x = np.mgrid[0:H // 4, 0:W // 4].astype(np.float32); q = np.maximum(np.abs(x / (W / 8) - 1) ** 3.2, np.abs(y / (H / 8) - 1) ** 2.6); _k["edge"] = Image.fromarray(np.clip((q - .28) / .72 * 255, 0, 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)
    return ImageChops.add(img, Image.composite(Image.new("RGB", (W, H), shade(col, min(1, k))), Image.new("RGB", (W, H)), _k["edge"]))


# ------------------------------------------------------------------ backgrounds
def road(dist, c1=MINT, c2=PINK, k=1.0, hz=430):
    """Night road into the city; dist = metres driven. k = how strong the lights are."""
    if "sky" not in _k:
        g = np.zeros((H, W, 3), np.float32); y = np.arange(H)[:, None] / hz; a, b, c = np.array((6, 7, 24.)), np.array((34, 16, 78.)), np.array((150, 38, 108.)); g[:] = (a + (b - a) * np.clip(y, 0, 1) ** 1.3)[:, None, :] if False else 0
        for i in range(3): g[..., i] = a[i] + (b[i] - a[i]) * np.clip(y, 0, 1) ** 1.2 + (c[i] - b[i]) * np.clip(y, 0, 1) ** 7 * .8
        im = Image.fromarray(np.clip(g, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im); r = random.Random(4)
        for lay, (cl, h0, h1) in enumerate((((44, 26, 92), 90, 250), ((22, 16, 58), 60, 190), ((12, 11, 36), 30, 130))):
            x = -20
            while x < W:
                w = r.randint(46, 120); q = r.uniform(h0, h1) * (.55 + .75 * abs(x + w / 2 - W / 2) / (W / 2)); d.rectangle([x, hz - q, x + w, hz], fill=cl)
                for wx in range(int(x) + 7, int(x + w) - 6, 11):
                    for wy in range(int(hz - q) + 8, hz - 6, 14):
                        if r.random() < .20 + .08 * lay: d.rectangle([wx, wy, wx + 4, wy + 6], fill=r.choice(((255, 206, 120), (90, 240, 220), (255, 96, 150), (180, 160, 255))))
                if r.random() < .3 and lay: d.rectangle([x + 4, hz - q - 4, x + w - 4, hz - q], fill=r.choice((MINT, PINK, YEL)))
                x += w + r.randint(-6, 16)
        d.rectangle([0, hz, W, H], fill=(9, 9, 24)); _k["sky"] = im
    out = _k["sky"].copy(); d = ImageDraw.Draw(out); A = H - hz + 60; Y = lambda z: hz + A / z; X = lambda x, z: W / 2 + x * 1180 / z; d.polygon([(X(-1, 60), hz + 4), (X(1, 60), hz + 4), (X(1, 1), Y(1)), (X(-1, 1), Y(1))], fill=(20, 20, 42))
    for i in range(40):                                  # darker and lighter stripes make the speed visible
        z0 = max(.9, i * 2.4 - dist % 4.8 + .5); z1 = max(.9, z0 + 1.2)
        if z0 < 60 and i % 2 == 0: d.polygon([(X(-1, z0), Y(z0)), (X(1, z0), Y(z0)), (X(1, z1), Y(z1)), (X(-1, z1), Y(z1))], fill=(25, 25, 52))
    def fn(e):
        P = lambda pts: [(a / 2, b / 2) for a, b in pts]
        for s, c in ((-1, c1), (1, c2)):
            e.polygon(P([(X(s, 60), Y(60)), (X(s * 1.0, .95), Y(.95)), (X(s * 1.045, .95), Y(.95)), (X(s * 1.045, 60), Y(60))]), fill=shade(c, .95 * k))
            for i in range(16):
                z = i * 4 - dist % 4 + .9
                if .92 < z < 60: h = 520 / z; x = X(s * 1.22, z); w = 13 / z + 1; e.polygon(P([(x - w, Y(z)), (x + w, Y(z)), (x + w + h * .16, Y(z) - h), (x - w + h * .16, Y(z) - h)]), fill=shade(c, k * min(1, 6 / z)))
        for x in (-.333, .333):
            for i in range(22):
                z0 = i * 3 - dist % 3 + .6; z1 = z0 + 1.3; z0, z1 = max(.94, z0), max(.94, z1)
                if z1 > z0 and z0 < 50: e.polygon(P([(X(x - .012, z0), Y(z0)), (X(x + .012, z0), Y(z0)), (X(x + .012, z1), Y(z1)), (X(x - .012, z1), Y(z1))]), fill=shade(WHITE, min(.9, 4 / z0) * k))
        for i in range(5):                               # neon gates
            z = i * 14 - dist % 14 + 1
            if .75 < z < 50:
                w = 1.42 * 1180 / z; h = 900 / z; q = max(1, int(16 / z)); y = Y(z); c = c1 if (i + int(dist // 14)) % 2 else c2; e.line(P([(W / 2 - w, y), (W / 2 - w + h * .16, y - h), (W / 2 + w + h * .16, y - h), (W / 2 + w, y)]), fill=shade(c, k * min(1, 9 / z) * .9), width=q, joint="curve")
    return glowlay(out, fn, 7, 1.0)


def studio(t, c1=MINT, c2=PINK, word="NITRO", seed=0):
    """Broadcast background: dark panels, moving slanted light, giant running word."""
    key = ("st", c1, c2, word)
    if key not in _k:
        y, x = np.mgrid[0:H, 0:W].astype(np.float32); u = np.clip((x / W * .6 + y / H * .7), 0, 1)[..., None]; g = np.array((10., 11, 26)) * (1 - u) + np.array((24., 18, 54)) * u; r1 = np.exp(-(((x - W * .12) / 700) ** 2 + ((y - H * .1) / 420) ** 2))[..., None]; r2 = np.exp(-(((x - W * .92) / 760) ** 2 + ((y - H * .95) / 460) ** 2))[..., None]; g += np.array(c1) * .17 * r1 + np.array(c2) * .20 * r2; base = Image.fromarray(np.clip(g, 0, 255).astype(np.uint8)); f = font(330, "k"); s = (word + "   ") * 2; wd = int(f.getlength(word + "   ")); T_ = Image.new("L", (wd * 2, 420), 0); ImageDraw.Draw(T_).text((0, 330), s, font=f, fill=0, anchor="ls", stroke_width=3, stroke_fill=255); _k[key] = (base, T_, wd)
    base, T_, wd = _k[key]; out = base.copy()
    for i, (y, v, a) in enumerate(((60, 60, 26), (400, -84, 34), (740, 50, 26))):
        q = Image.new("L", (W, 420), 0); x = -int((t * v + seed * 90) % wd) if v > 0 else -int(wd - (t * -v + seed * 90) % wd)
        for j in range(1 + (W + wd) // (wd * 2) + 1): q.paste(T_, (x + j * wd * 2, 0))
        out.paste(c1 if i != 1 else c2, (0, y), q.point(lambda v_: int(v_ * a / 255)))
    def fn(d):
        for i in range(7):
            x = ((i * 397 + t * (70 + 34 * (i % 3))) % (W + 900)) - 450; w = (26, 90, 8, 150, 14, 60, 6)[i]; c = (c1, c2, WHITE)[i % 3]; d.polygon([(x + H * SK, 0), (x + w + H * SK, 0), (x + w, H), (x, H)], fill=c + ((14, 10, 60, 8, 42, 12, 70)[i],))
    overlay(out, fn); return out


_wm = {}


def window(img, pic, cx, cy, w, h, col=MINT, ew=6, rot=0, ay=0.0, ax=0.0, scale=1.0, alpha=1.0, fit=None, tagc=None):
    """Film picture in a slanted window with a neon edge. fit = (zoom, x, y): which part of the film is shown."""
    if scale < .02 or alpha < .02:
        return
    w, h = int(w), int(h); s = int(h * SK); key = (w, h, col, ew)
    if key not in _wm:
        k = 2; m = Image.new("L", ((w + s) * k, h * k), 0); P = [(s * k, 0), ((w + s) * k - 1, 0), (w * k, h * k - 1), (0, h * k - 1)]; ImageDraw.Draw(m).polygon(P, fill=255); e = Image.new("RGBA", m.size, (0, 0, 0, 0)); d = ImageDraw.Draw(e); q = ew * k; d.line(P + [P[0], P[1]], fill=col + (255,), width=q * 2, joint="curve"); d.line([(s * k + q * 2.4, q * 2), ((w + s) * k - q * 2.4, q * 2)], fill=(255, 255, 255, 120), width=k); e.putalpha(ImageChops.multiply(e.getchannel("A"), m)); _wm[key] = (m.resize((w + s, h), Image.LANCZOS), e.resize((w + s, h), Image.LANCZOS))
    m, e = _wm[key]; z, fx, fy = fit or (1.0, .5, .5); W0, H0 = pic.size; r = (w + s) / h; bw = min(W0, H0 * r) / z; bh = bw / r; x0 = min(W0 - bw, max(0, fx * W0 - bw / 2)); y0 = min(H0 - bh, max(0, fy * H0 - bh / 2)); q = pic.resize((w + s, h), Image.BILINEAR, box=(x0, y0, x0 + bw, y0 + bh)).convert("RGBA"); q.putalpha(m); q.alpha_composite(e)
    if ax or ay: q = tilt(q, ax, ay)
    paste_c(img, shadowed(q, 16, .6, 14), cx, cy, scale, alpha, rot)


def spoiler(img, t, k=1.0, text="TOO GOOD TO SHOW", tape=True, r=2.6):
    """Hidden picture: strong blur, big pixels of light, warning tapes."""
    q = blur(img, 14, r, .10); q = Image.blend(img, q, k) if k < 1 else q
    if tape and k > .5:
        for y, v, rot, c in ((250, 120, -5, HAZ), (760, -150, 4, HAZ)):
            key = ("tape", text)
            if key not in _k:
                f = font(46, "k"); s = "   ///   ".join([text] * 5) + "   ///   "; wd = int(f.getlength(s)); p = Image.new("RGBA", (wd * 2, 82), HAZ + (255,)); d = ImageDraw.Draw(p)
                for i in (0, 1): d.text((i * wd, 58), s, font=f, fill=INK, anchor="ls")
                for e in (0, 74):
                    for x in range(-20, wd * 2, 34): d.polygon([(x + 8, e), (x + 25, e), (x + 17, e + 8), (x, e + 8)], fill=INK)
                _k[key] = (p, wd)
            p, wd = _k[key]; o = int((t * v) % wd); s = p.crop((o, 0, o + min(W + 300, p.width - o), 82)); a = min(1, (k - .5) * 4); paste_c(q, shadowed(s, 12, .55, 9), W / 2, y, 1, a, rot)
    return q


# ------------------------------------------------------------------ icons and buttons
def icon(name, s=90, col=WHITE):
    key = ("ic", name, int(s), col)
    if key not in _k:
        k = 4; S = int(s) * k; im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im); R = lambda a, b, c, e, r, f=col: d.rounded_rectangle([a * S, b * S, c * S, e * S], r * S, fill=f); P = lambda p, f=col: d.polygon([(x * S, y * S) for x, y in p], fill=f)
        if name == "like":
            R(.05, .44, .23, .93, .05); R(.29, .46, .70, .93, .08); P([(.29, .52), (.45, .34), (.49, .12), (.55, .06), (.64, .10), (.67, .24), (.61, .46), (.40, .62)])
            for i, (y, x) in enumerate(((.42, .94), (.55, .96), (.68, .92), (.80, .86))): R(.44, y, x, y + .115, .057)
        elif name == "bell":
            d.pieslice([.2 * S, .12 * S, .8 * S, .76 * S], 180, 360, fill=col); d.rectangle([.2 * S, .43 * S, .8 * S, .68 * S], fill=col); P([(.2, .66), (.8, .66), (.92, .80), (.08, .80)]); d.pieslice([.38 * S, .74 * S, .62 * S, .96 * S], 0, 180, fill=col); d.ellipse([.44 * S, .04 * S, .56 * S, .17 * S], fill=col)
        elif name == "magnet":
            d.arc([.12 * S, .10 * S, .88 * S, .86 * S], 180, 360, fill=RED, width=int(.24 * S)); d.rectangle([.12 * S, .47 * S, .36 * S, .74 * S], fill=RED); d.rectangle([.64 * S, .47 * S, .88 * S, .74 * S], fill=RED); d.rectangle([.12 * S, .72 * S, .36 * S, .92 * S], fill=(236, 240, 252)); d.rectangle([.64 * S, .72 * S, .88 * S, .92 * S], fill=(236, 240, 252))
        elif name == "check": d.line([(.14 * S, .54 * S), (.40 * S, .80 * S), (.88 * S, .22 * S)], fill=col, width=int(.17 * S), joint="curve"); [d.ellipse([(x - .085) * S, (y - .085) * S, (x + .085) * S, (y + .085) * S], fill=col) for x, y in ((.14, .54), (.88, .22))]
        elif name == "cross": [d.line([(a * S, .17 * S), ((1 - a) * S, .83 * S)], fill=col, width=int(.17 * S)) for a in (.17, .83)]; [d.ellipse([(x - .085) * S, (y - .085) * S, (x + .085) * S, (y + .085) * S], fill=col) for x in (.17, .83) for y in (.17, .83)]
        elif name == "mouse": d.rounded_rectangle([.22 * S, .06 * S, .78 * S, .94 * S], .28 * S, fill=col); d.line([(.5 * S, .08 * S), (.5 * S, .42 * S)], fill=INK, width=int(.045 * S)); d.line([(.22 * S, .43 * S), (.78 * S, .43 * S)], fill=INK, width=int(.045 * S)); d.rounded_rectangle([.455 * S, .16 * S, .545 * S, .34 * S], .045 * S, fill=INK)
        elif name == "file": P([(.18, .05), (.62, .05), (.84, .28), (.84, .95), (.18, .95)]); P([(.62, .05), (.84, .28), (.62, .28)], (150, 158, 196))
        elif name == "pause": R(.18, .12, .42, .88, .05); R(.58, .12, .82, .88, .05)
        elif name == "cursor": P([(.18, .04), (.18, .80), (.36, .64), (.49, .94), (.62, .88), (.49, .59), (.74, .57)], INK); P([(.23, .15), (.23, .69), (.375, .56), (.51, .86), (.555, .84), (.42, .53), (.62, .515)])
        _k[key] = im.resize((int(s), int(s)), Image.LANCZOS)
    return _k[key]


def button(text, ic, col, on=False, size=74, off=None, tcol=WHITE):
    """Big slanted button with an icon."""
    key = ("bt", text, ic, col, on, size)
    if key not in _k:
        w = tw(text, size) + size * 3.1; h = size * 2.0; b = slab(w, h, off or shade(col, .82 if on else 1), edge=WHITE if on else shade(col, .5), ew=6).copy(); g = Image.new("L", b.size, 0); ImageDraw.Draw(g).rectangle([0, 0, b.width, int(h * .48)], fill=34); b.paste((255, 255, 255), (0, 0), ImageChops.multiply(g, b.getchannel("A"))); i = icon(ic, int(size * 1.25), tcol); b.alpha_composite(i, (int(size * .78), int(h / 2 - i.height / 2))); T_ = ktext(text, size, tcol); b.alpha_composite(T_, (int(size * 2.35 - (T_.width - tw(text, size)) / 2), int(h / 2 - T_.height / 2 - size * .03))); _k[key] = shadowed(b, 14, .55, 12)
    return _k[key]


def press(img, t, t0, a, off, on, cx, cy, once=None, snd="click", col=MINT, cur=True, k=1.0, dur=None):
    """The button flies in at a, the pointer clicks it at t0."""
    if t < a or (dur and t > a + dur):
        return img
    if once: once(a, "tag"); once(t0, snd)
    u = ease_back((t - a) / .3); v = t - t0; s = k * (1 - .12 * max(0, 1 - abs(v) / .09)) * (1 + (.09 * max(0, 1 - abs(v - .16) / .1) if v > 0 else 0)); o = ease_in((t - a - dur + .2) / .2) if dur else 0; x = cx + (1 - u) * -1100 + o * 1700; paste_c(img, on if v >= 0 else off, x, cy, s)
    if v >= 0: img = sparks(img, t, t0, cx, cy, col, 46, int(cx), 1500)
    if cur and -0.6 < t - t0 < .5: e = ease((t - t0 + .55) / .5); q = ease_in((t - t0 - .25) / .25); paste_c(img, icon("cursor", 120), lerp(cx + 760, cx + 150, e) + q * 300, lerp(cy + 560, cy + 66, e) + q * 700, 1 - .1 * max(0, 1 - abs(v) / .08))
    return img


def meter(img, cx, cy, r, val, t, col=YEL, label="BOOST"):
    """Round boost meter: the ring fills, the number is in the middle."""
    key = ("mt", int(r))
    if key not in _k:
        k = 2; R = int(r * k); im = Image.new("RGBA", (R * 2 + 60, R * 2 + 60), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c = R + 30; d.ellipse([c - R, c - R, c + R, c + R], fill=(12, 13, 30, 235), outline=(70, 74, 116), width=6); d.arc([c - R * .9, c - R * .9, c + R * .9, c + R * .9], 130, 410, fill=(40, 42, 76), width=int(R * .17))
        for i in range(29): a = math.radians(130 + i * 10); d.line([(c + math.cos(a) * R * .70, c + math.sin(a) * R * .70), (c + math.cos(a) * R * .66, c + math.sin(a) * R * .66)], fill=(110, 116, 160), width=4)
        _k[key] = shadowed(im.resize((im.width // k, im.height // k), Image.LANCZOS), 16, .55, 10)
    paste_c(img, _k[key], cx, cy); q = max(0, min(1, val / 100)); hot = val >= 99.5
    if q > .005:
        c = mix(col, WHITE, .35 * (.5 + .5 * math.sin(t * 20))) if hot else col; R = r * .9; img = glowlay(img, lambda d: d.arc([(cx - R) / 2, (cy - R) / 2, (cx + R) / 2, (cy + R) / 2], 130, 130 + 280 * q, fill=c, width=max(3, int(r * .085))), 9 if hot else 6, 1.0)
    T_ = ktext(str(int(val + .5)), r * .62, WHITE if not hot else col); paste_c(img, T_, cx - r * .02, cy - r * .02); L_ = ktext(label, r * .17, (180, 186, 220), "x"); paste_c(img, L_, cx, cy + r * .42); return img


def keycap(ch, down=0.0, s=230, col=MINT):
    """Keyboard key with light under it."""
    key = ("kc", ch, round(down, 1), s, col)
    if key not in _k:
        k = 2; S = s * k; im = Image.new("RGBA", (S + 80 * k, S + 90 * k), (0, 0, 0, 0)); d = ImageDraw.Draw(im); o = 40 * k; y = int(24 * k * down); g = Image.new("RGBA", im.size, col + (0,)); m = Image.new("L", im.size, 0); ImageDraw.Draw(m).rounded_rectangle([o - 8 * k, o + 24 * k, o + S + 8 * k, o + S + 34 * k], 40 * k, fill=230); g.putalpha(m.filter(ImageFilter.GaussianBlur(14 * k))); im.alpha_composite(g); d.rounded_rectangle([o, o + 26 * k, o + S, o + S + 26 * k], 38 * k, fill=(26, 28, 56)); d.rounded_rectangle([o, o + y, o + S, o + S + y], 38 * k, fill=(58, 62, 108)); d.rounded_rectangle([o + 14 * k, o + y + 10 * k, o + S - 14 * k, o + S + y - 22 * k], 30 * k, fill=(238, 241, 252)); f = font(s * .62 * k, "k"); d.text((o + S / 2, o + y + S * .46), ch, font=f, fill=INK, anchor="mm"); _k[key] = im.resize((im.width // k, im.height // k), Image.LANCZOS)
    return _k[key]


def redbutton(down=0.0, s=520):
    """The big red button on a warning plate."""
    key = ("rb", round(down, 1), s)
    if key not in _k:
        k = 2; w, h = int(s * 1.7) * k, int(s * 1.12) * k; im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im); m = Image.new("L", (w, h), 0); ImageDraw.Draw(m).rounded_rectangle([20 * k, h * .30, w - 20 * k, h - 26 * k], 40 * k, fill=255); st = Image.new("RGBA", (w, h), HAZ + (255,)); e = ImageDraw.Draw(st)
        for x in range(-h, w + h, 96 * k): e.polygon([(x, h), (x + 48 * k, h), (x + 48 * k + h * .7, 0), (x + h * .7, 0)], fill=INK + (255,))
        im.paste(st, (0, 0), m); d.rounded_rectangle([62 * k, h * .30 + 40 * k, w - 62 * k, h - 66 * k], 26 * k, fill=(34, 36, 66)); cx = w / 2; by = h * .60; rx, ry = s * .47 * k, s * .22 * k; d.ellipse([cx - rx * 1.16, by - ry * 1.1 + 16 * k, cx + rx * 1.16, by + ry * 1.24 + 16 * k], fill=(16, 17, 36)); d.ellipse([cx - rx * 1.12, by - ry * 1.12, cx + rx * 1.12, by + ry * 1.12], fill=(150, 156, 190)); top = by - s * (.30 - .17 * down) * k
        d.ellipse([cx - rx, by - ry, cx + rx, by + ry], fill=(120, 6, 16)); d.rectangle([cx - rx, top, cx + rx, by], fill=(170, 10, 24)); g = np.linspace(0, 1, int(2 * rx))[None, :, None]; sh = Image.fromarray(np.broadcast_to(np.array((255, 60, 70)) * (1 - np.abs(g - .32) * 1.1).clip(.34, 1), (int(by - top) + 1, int(2 * rx), 3)).astype(np.uint8)); mm = Image.new("L", (w, h), 0); q = ImageDraw.Draw(mm); q.rectangle([cx - rx, top, cx + rx, by], fill=255); q.ellipse([cx - rx, by - ry, cx + rx, by + ry], fill=255); lay = Image.new("RGB", (w, h), (120, 8, 18)); lay.paste(sh, (int(cx - rx), int(top))); ex = sh.resize((sh.width, int(ry) + 4)); lay.paste(ex, (int(cx - rx), int(by))); im.paste(lay, (0, 0), mm)
        d.ellipse([cx - rx, top - ry, cx + rx, top + ry], fill=(255, 44, 58)); d.ellipse([cx - rx * .86, top - ry * .84, cx + rx * .86, top + ry * .80], fill=(255, 70, 80)); d.ellipse([cx - rx * .62, top - ry * .72, cx + rx * .10, top - ry * .16], fill=(255, 170, 170)); _k[key] = im.resize((w // k, h // k), Image.LANCZOS)
    return _k[key]


# ------------------------------------------------------------------ cards
def namecard(img, t, t0, name, stats, col, x=110, y=640, once=None, n=1):
    """Car card: big name and three bars that run to their value."""
    if t < t0:
        return
    if once: once(t0, "tag")
    big(img, t, t0, name, x + tw(name, 132) / 2 + 20, y, 132, WHITE, col, None, ew=6, depth=9, rot=0, lines=False)
    for i, (lb, v) in enumerate(zip(("SPEED", "POWER", "SNACK"), stats)):
        a = t0 + .16 + i * .08; u = ease_out((t - a) / .4)
        if t < a: continue
        yy = y + 112 + i * 58; b = slab(520, 40, INK, alpha=225); img.paste(b, (int(x + 190), int(yy - 20)), b); w = max(8, 508 * v / 100 * u); f = slab(w, 28, col if i < 2 else YEL); img.paste(f, (int(x + 197), int(yy - 14)), f); T_ = ktext(lb, 38, WHITE, "x", ew=2, sh=.5); img.paste(T_, (int(x + 176 - T_.width * .5 - tw(lb, 38, "x") / 2), int(yy - T_.height / 2)), T_)


def versus(img, t, t0, a, b, na, nb, ca=MINT, cb=PINK, once=None, dur=None, sub=None):
    """Two halves crash into each other, two cars, VS in the middle."""
    if t < t0 or (dur and t > t0 + dur):
        return img
    u = ease_out((t - t0) / .22); o = ease_in((t - t0 - dur + .2) / .2) if dur else 0; k = .16 * H; mid = W / 2; dx = (1 - u) * W * .62 + o * W * .7
    for s, c in ((-1, ca), (1, cb)):
        key = ("vs", c, s)
        if key not in _k:
            y, x = np.mgrid[0:H, 0:W].astype(np.float32); q = np.clip(1 - np.abs(x - (W * .25 if s < 0 else W * .75)) / 900, 0, 1)[..., None]; g = np.array(shade(c, .20)) * (1 - q) + np.array(shade(c, .62)) * q; im = Image.fromarray(np.clip(g, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im, "RGBA")
            for i in range(-4, 16): xx = i * 170; d.polygon([(xx + H * SK, 0), (xx + 60 + H * SK, 0), (xx + 60, H), (xx, H)], fill=(255, 255, 255, 9))
            _k[key] = im
        m = Image.new("L", (W, H), 0); x = mid + s * dx; ImageDraw.Draw(m).polygon([(x + k / 2, 0), (x - k / 2, H), (-W if s < 0 else 2 * W, H), (-W if s < 0 else 2 * W, 0)], fill=255); img.paste(_k[key], (0, 0), m)
    v = ease_out((t - t0 - .08) / .34); w = t - t0; paste_c(img, sprite(a, 860), W * .25 - (1 - v) * 1200 + 10 * math.sin(w * 2) - o * 1400, 560, 1); paste_c(img, sprite(b, 860), W * .75 + (1 - v) * 1200 - 10 * math.sin(w * 2) + o * 1400, 560, 1)
    if u >= .99 and not o:
        img = glowlay(img, lambda d: [d.line([((mid + k / 2 + q) / 2, 0), ((mid - k / 2 + q) / 2, H / 2)], fill=c, width=z) for q, c, z in ((-9, ca, 6), (9, cb, 6), (0, WHITE, 4))], 9)
    for nm, x, c, s in ((na, W * .24, ca, -1), (nb, W * .76, cb, 1)): big(img, t, t0 + .14, nm, x, 238, 120, WHITE, c, dur and dur - .14, side=s, rot=0, lines=False)
    q = (t - t0 - .24) / .22
    if q > 0 and not o: paste_c(img, ktext("VS", 230, YEL, "k", ew=10, depth=14, grad=ORG, shine=True, sh=.5), mid, 560, 1 + 1.6 * (1 - ease_out(q)), min(1, q * 2))
    if once: once(t0, "whoosh"); once(t0 + .22, "slam")
    return shake(img, t, t0 + .22, .3, 16)


def board500(img, t, t0, val, once=None, cy=470):
    """The deal: 500 likes = part 2."""
    if t < t0:
        return img
    u = ease_back((t - t0) / .34); y = cy + (1 - u) * -900; b = slab(1240, 400, INK, edge=(60, 64, 104), ew=6, alpha=244, bar=YEL, bw=26); paste_c(img, shadowed(b, 20, .6, 16), W / 2, y); L_ = led(f"{int(val):03d}", 210, YEL if val < 500 else GREEN); paste_c(img, L_, W / 2 - 250, y - 10); i = icon("like", 170, YEL if val < 500 else GREEN); paste_c(img, i, W / 2 + 190, y - 26, 1, 1, -8); T_ = ktext("LIKES", 104, WHITE); paste_c(img, T_, W / 2 + 420, y - 14); q = max(0, min(1, val / 500)); f = slab(1010, 26, (36, 38, 70)); paste_c(img, f, W / 2 + 6, y + 146)
    if q > .01: f = slab(max(10, 1004 * q), 18, YEL if q < 1 else GREEN); img.paste(f, (int(W / 2 + 9 - 505), int(y + 137)), f)
    return img
