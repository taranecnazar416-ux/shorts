"""Transitions of the rocket car challenge: car wipe, chequered flag, ball smash, tyre marks, gear shift, goal explosion, giant duck, neon tunnel, garage door."""
import math, os, random
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter
from ui import *

SPR = os.path.join(HERE, "build", "sprites")
_sp = {}


def sprite(name, w=None):
    """Picture with transparent background, rendered from the real models of the games."""
    k = (name, w)
    if k not in _sp:
        im = Image.open(os.path.join(SPR, name + ".png")).convert("RGBA"); im = im.crop(im.getbbox())
        if w: im = im.resize((int(w), int(im.height * w / im.width)), Image.LANCZOS)
        _sp[k] = im
    return _sp[k]


def streak(im, amt):
    """Horizontal speed blur of an RGBA picture."""
    if amt < 1.2:
        return im
    a = np.asarray(im).astype(np.float32); a[..., :3] *= a[..., 3:] / 255; n = max(2, int(im.width / amt)); q = Image.fromarray(a.astype(np.uint8)).resize((n, im.height), Image.BOX).resize(im.size, Image.BICUBIC); b = np.asarray(q).astype(np.float32); al = np.maximum(b[..., 3:], 1); b[..., :3] = np.clip(b[..., :3] * 255 / al, 0, 255); return Image.fromarray(b.astype(np.uint8))


def slant_mask(x, k=.36, soft=0):
    """White to the left of a slanted line that crosses the middle of the picture at x."""
    m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).polygon([(-W, 0), (x + k * H / 2, 0), (x - k * H / 2, H), (-W, H)], fill=255); return m.filter(ImageFilter.GaussianBlur(soft)) if soft else m


def smoke(img, cx, cy, u, seed=0, n=16, r0=60, r1=230, col=(238, 238, 246), a=150, sx=1.0):
    """Soft tyre smoke."""
    q = Image.new("L", (W // 4, H // 4), 0); d = ImageDraw.Draw(q); r = random.Random(seed)
    for i in range(n):
        x = cx + r.uniform(-1, 1) * 300 * sx * (1 + u); y = cy + r.uniform(-1, .5) * 130 * (1 + u) - 120 * u; s = lerp(r0, r1, u * r.uniform(.5, 1)); d.ellipse([(x - s) / 4, (y - s) / 4, (x + s) / 4, (y + s) / 4], fill=int(a * (1 - u) * r.uniform(.5, 1)))
    m = q.filter(ImageFilter.GaussianBlur(9)).resize((W, H), Image.BILINEAR); img.paste(col, (0, 0), m)


def t_car(A, B_, u, rnd=2):
    """A car races past the lens and pulls the next picture behind it."""
    name = {1: "car1", 2: "car2", 3: "car3", 4: "truck2"}.get(rnd, "car2"); c = RC[min(3, rnd)][0]; x = lerp(-1150, W + 1250, u * .92 + .08 * ease(u)); cx = x - 620; A = zoom(A, 1 + .05 * u); out = A.convert("RGB").copy(); out.paste(zoom(B_, 1.08 - .08 * ease_out(u)), (0, 0), slant_mask(cx)); r = random.Random(3)
    def fn(d):
        for i in range(22):
            y = r.uniform(0, H); L_ = r.uniform(300, 1300); q = cx + (H / 2 - y) * .36; d.polygon([(q / 2, y / 2), ((q - L_) / 2, y / 2 - 1), ((q - L_) / 2, y / 2 + 1), (q / 2, y / 2 + r.uniform(1, 4))], fill=shade(c if i % 3 else WHITE, r.uniform(.4, 1)))
        d.line([((cx + .18 * H) / 2, 0), ((cx - .18 * H) / 2, H / 2)], fill=c, width=7)
    out = glowlay(out, fn, 7, 1.0); smoke(out, cx - 60, 860, min(.8, u), 5, 14, 80, 260, a=190, sx=1.3); im = streak(sprite(name, 1500), 14); paste_c(out, im, x, 640 + 10 * math.sin(u * 40), 1, 1, 2); return out


def t_flag(A, B_, u):
    """A chequered flag is pulled over the screen."""
    e = ease(u); y = np.arange(H); lead = lerp(-260, W + 1500, e); tail = lead - 1500; f = flagtex(W, H, u * 2.2, amp=.05, cell=H / 5); m = Image.new("L", (W, H), 0); wv = lambda x: [(x + 60 * math.sin(k * 1.1 + u * 12) - (k - 5) * 34, k * H / 10) for k in range(11)]; b = Image.new("L", (W, H), 0); ImageDraw.Draw(b).polygon([(-W, 0)] + wv(tail) + [(-W, H)], fill=255); ImageDraw.Draw(m).polygon(wv(tail) + wv(lead)[::-1], fill=255); out = A.copy(); out.paste(B_, (0, 0), b); sh = Image.new("L", (W, H), 0); ImageDraw.Draw(sh).line(wv(lead + 14), fill=170, width=60); ImageDraw.Draw(sh).line(wv(tail - 14), fill=170, width=60); out.paste((0, 0, 0), (0, 0), sh.filter(ImageFilter.GaussianBlur(26))); out.paste(f, (0, 0), m); return out


HEXR = 150


def hexes():
    out = []; w = HEXR * 1.732; r = 0
    while r * HEXR * 1.5 < H + 2 * HEXR:
        for c in range(int(W / w) + 3): out.append((c * w + (w / 2 if r % 2 else 0) - w / 2, r * HEXR * 1.5 - HEXR * .5))
        r += 1
    return out


def t_ball(A, B_, u):
    """The ball flies into the camera and breaks the picture into hexagons."""
    if u < .46:
        v = u / .46; s = .06 + 1.5 * ease_in(v) + .25 * v; out = zoom(A, 1 + .12 * ease_in(v)).convert("RGB").copy(); im = sprite("ball"); k = H * 1.25 * s / im.height; paste_c(out, im, W / 2 + 420 * (1 - v) ** 2, H / 2 - 330 * math.sin(v * 3.14) * (1 - v), k, 1, v * 190); return flash(out, v, .9, .2, k=.7) if v > .9 else out
    v = (u - .46) / .54; out = B_.convert("RGB").copy(); hx = hexes(); P = Image.new("L", (W, H), 0); ed = []; d = ImageDraw.Draw(P); base = zoom(A, 1.12)
    for x, y in hx:
        q = math.hypot(x - W / 2, y - H / 2) / 1100; a = 1 - min(1, max(0, (v * 1.75 - q * .8) / .6))
        if a > .02: p = [(x + math.cos(math.radians(60 * j + 30 + (1 - a) * 80)) * HEXR * a * .985, y + math.sin(math.radians(60 * j + 30 + (1 - a) * 80)) * HEXR * a * .985) for j in range(6)]; d.polygon(p, fill=255); ed.append((p, a))
    out.paste(dim(base, .2), (0, 0), P); out = glowlay(out, lambda e: [e.line([(px / 2, py / 2) for px, py in p + p[:1]], fill=shade(MINT if i % 2 else PINK, min(1, 2.4 * a * (1 - a) + .3)), width=2) for i, (p, a) in enumerate(ed)], 5, 1.0); return flash(out, v, 0, .16, k=.8)


def t_skid(A, B_, u):
    """Tyre marks are drawn across the picture, then it tears along them."""
    if u < .4:
        out = A.convert("RGB").copy(); v = ease(u / .4); L_ = lerp(-200, W + 300, v); d = ImageDraw.Draw(out); r = random.Random(2)
        for o in (-70, 70):
            for k in range(0, int(max(0, L_ + 200) / 26)):
                x = -200 + k * 26; y = H * .72 - x * .24 + o + 14 * math.sin(k * .22)
                for q in range(4): d.line([(x, y + q * 13 - 20), (x + 24, y + q * 13 - 26)], fill=(14, 14, 20), width=9 if (k + q) % 4 else 6)
        smoke(out, L_ - 60, H * .72 - L_ * .24, .25, 4, 14, 70, 200, a=235); return out
    v = ease_in((u - .4) / .6) * .9 + .1 * (u - .4) / .6; out = zoom(B_, 1.1 - .1 * ease_out((u - .4) / .6)).convert("RGB").copy(); y0, y1 = H * .72, H * .72 - W * .24; d0 = 900 * v
    for s in (-1, 1):
        m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).polygon([(0, y0), (W, y1), (W, -10 if s < 0 else H + 10), (0, -10 if s < 0 else H + 10)], fill=255); im = A.convert("RGBA"); im.putalpha(m); ed = ImageDraw.Draw(im); ed.line([(0, y0), (W, y1)], fill=(14, 14, 20, 255), width=26); q = im.rotate(-s * v * 9, resample=Image.BILINEAR); out.paste(q, (int(s * d0 * .2), int(s * d0)), q)
    smoke(out, W * .3, H * .6, .3 + .6 * v, 1, 20, 120, 420, a=220, sx=2.6); smoke(out, W * .75, H * .42, .3 + .6 * v, 2, 20, 120, 420, a=220, sx=2.4); return out


def t_gear(A, B_, u, n=6):
    """Gear shift: slanted slats jump up and down."""
    out = Image.new("RGB", (W, H), INK); w = W / n; k = .3 * H
    for i in range(-1, n + 2):
        v = min(1, max(0, (u * 1.5 - (i + 1) * .07) / .9)); e = ease_back(v, 1.1) if v < 1 else 1; s = 1 if i % 2 else -1; m = Image.new("L", (W, H), 0); x = i * w; ImageDraw.Draw(m).polygon([(x + k / 2, 0), (x + w + k / 2 - 5 * (0 < v < 1), 0), (x + w - k / 2 - 5 * (0 < v < 1), H), (x - k / 2, H)], fill=255); bl = 14 * math.sin(math.pi * v) if v < 1 else 0; dy = int(s * e * H)
        for im, y in ((A, dy), (B_, dy - s * H)):
            if abs(y) < H: q = ImageChops.offset(mblur(im, bl, 1), 0, y); mm = Image.new("L", (W, H), 0); mm.paste(255, (0, max(0, y), W, min(H, H + y))); out.paste(q, (0, 0), ImageChops.multiply(m, mm))
    return out


def t_goal(A, B_, u, rnd=2):
    """Goal explosion: a ring of light and shards opens the next picture."""
    c, c2 = RC[rnd]; R = 1300 * ease_out(u) if u > .1 else 0; out = shake(zoom(A, 1 + .25 * ease_in(min(1, u * 3))), u, 0, .3, 26).convert("RGB").copy(); m = Image.new("L", (W, H), 0); r = random.Random(5); pts = [(W / 2 + math.cos(a / 40 * 6.283) * R * r.uniform(.84, 1.1), H / 2 + math.sin(a / 40 * 6.283) * R * r.uniform(.84, 1.1)) for a in range(40)]
    if R: ImageDraw.Draw(m).polygon(pts, fill=255); out.paste(zoom(B_, 1.25 - .25 * ease_out(u)), (0, 0), m)
    def fn(d):
        if R:
            for w, q in ((16, c), (5, WHITE)): d.line([(x / 2, y / 2) for x, y in pts + pts[:1]], fill=shade(q, max(0, 1 - u * .8)), width=w)
        for i in range(70): a = r.uniform(0, 6.283); q = R * r.uniform(.5, 1.5) + 40; L_ = 130 * (1 - u); x, y = W / 2 + math.cos(a) * q, H / 2 + math.sin(a) * q; d.line([(x / 2, y / 2), ((x - math.cos(a) * L_) / 2, (y - math.sin(a) * L_) / 2)], fill=shade((c, c2, WHITE)[i % 3], 1 - u), width=4)
    out = glowlay(out, fn, 8, 1.0); return flash(out, u, .06, .3, k=.95)


def t_duck(A, B_, u):
    """A giant rubber duck slides over the screen."""
    x = lerp(-1250, W + 1300, u); cx = x - 200; out = A.convert("RGB").copy(); m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).polygon([(-W, 0)] + [(cx + 90 * math.sin(k * .9 + u * 9), k * H / 12) for k in range(13)] + [(-W, H)], fill=255); out.paste(zoom(B_, 1.06 - .06 * u), (0, 0), m); r = random.Random(7); d = ImageDraw.Draw(out)
    for i in range(34):
        s = r.uniform(16, 74); bx = cx - r.uniform(-60, 620); by = r.uniform(0, H) - 220 * u; d.ellipse([bx - s, by - s, bx + s, by + s], outline=(226, 244, 255), width=5); d.arc([bx - s * .7, by - s * .7, bx + s * .7, by + s * .7], 190, 260, fill=WHITE, width=6)
    im = sprite("duck", 1500); paste_c(out, im, x, H / 2 + 30 + 40 * math.sin(u * 16), 1, 1, 13 * math.sin(u * 13)); return out


def t_tunnel(A, B_, u):
    """Neon rings rush past and the next picture comes out of the middle."""
    e = ease(u); base = mblur(zoom(A, 1 + 1.6 * ease_in(min(1, u * 1.6))), 6 * u); out = base if u < .5 else mblur(zoom(B_, 1 + .9 * (1 - ease_out((u - .5) / .5))), 5 * (1 - u)); k = math.sin(math.pi * u); out = dim(out, .55 * k)
    def fn(d):
        for i in range(12):
            z = ((i / 12 + u * 1.9) % 1); s = .05 + 1.5 * z ** 3; w, h = W * s, H * s; q = .18 * h; c = shade((MINT, PINK, WHITE)[i % 3], k * min(1, z * 3)); p = [(W / 2 + a * w + b * -q, H / 2 + b * h) for a, b in ((-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5), (-.5, -.5))]; d.line([(x / 2, y / 2) for x, y in p], fill=c, width=max(2, int(12 * s)))
    return flash(glowlay(out, fn, 8, 1.0), u, .46, .14, k=.6)


_door = {}


def t_door(A, B_, u):
    """Two garage doors with warning stripes slam shut and open again."""
    if "d" not in _door:
        im = Image.new("RGB", (W + 700, H), (26, 28, 48)); d = ImageDraw.Draw(im)
        for y in range(0, H, 90): d.rectangle([0, y, W + 700, y + 6], fill=(14, 15, 30)); d.rectangle([0, y + 7, W + 700, y + 12], fill=(50, 54, 86))
        _door["d"] = im
    v = u / .42 if u < .42 else 1 if u < .56 else 1 - (u - .56) / .44; e = ease_in(v) if u < .42 else ease(v); out = (A if u < .5 else B_).convert("RGB").copy(); half = lerp(-330, W / 2, e)
    for s in (-1, 1):
        m = Image.new("L", (W, H), 0); k = .15 * H; x = half if s < 0 else W - half; ImageDraw.Draw(m).polygon([(-W if s < 0 else 2 * W, 0), (x + k, 0), (x - k, H), (-W if s < 0 else 2 * W, H)], fill=255); im = _door["d"].crop((300, 0, 300 + W, H)).copy(); d = ImageDraw.Draw(im); n = 9; sw = 120
        for i in range(-1, n * 2 + 1):
            y = i * H / n / 1.0; p = lambda yy, o: (x + k - yy / H * 2 * k + o, yy); c = YEL if i % 2 else INK; d.polygon([p(y, 0), p(y + H / n, 0), p(y + H / n + 60, s * sw), p(y + 60, s * sw)], fill=c)
        out.paste(im, (0, 0), m)
    return shake(out, u, .42, .16, 22)


def t_shift(A, B_, u):
    """Hard brake: the picture slides away with light trails."""
    e = ease(u); bl = 22 * math.sin(math.pi * u); out = Image.new("RGB", (W, H)); x = int(W * e); a, b = mblur(rgb(A, 24 * math.sin(math.pi * u)), bl), mblur(rgb(B_, 24 * math.sin(math.pi * u)), bl); out.paste(a, (-x, 0)); out.paste(b, (W - x, 0)); return out


def trans_frame(A, B_, u, kind):
    A, B_ = A.convert("RGB"), B_.convert("RGB"); k, _, r = kind.partition(":"); u = min(1, max(0, u))
    f = dict(car=t_car, goal=t_goal, flag=t_flag, ball=t_ball, skid=t_skid, gear=t_gear, duck=t_duck, tunnel=t_tunnel, door=t_door, shift=t_shift)[k]; return f(A, B_, u, int(r)) if r else f(A, B_, u)


# ------------------------------------------------------------------ short cuts inside a part (8 frames)
def cut_move(A, B_, u, kind):
    A, B_ = A.convert("RGB"), B_.convert("RGB"); s = math.sin(math.pi * u); e = ease(u)
    if kind in ("whip_l", "whip_r"):
        g = -1 if kind == "whip_l" else 1; x = int(W * e); out = Image.new("RGB", (W, H)); out.paste(mblur(A, 24 * s), (g * x, 0)); out.paste(mblur(B_, 24 * s), (g * (x - W), 0)); return out
    if kind in ("up", "down"):
        g = -1 if kind == "up" else 1; y = int(H * e); out = Image.new("RGB", (W, H)); out.paste(mblur(A, 24 * s, 1), (0, g * y)); out.paste(mblur(B_, 24 * s, 1), (0, g * (y - H))); return out
    if kind == "slash":                                 # slanted wipe with a neon edge
        x = lerp(-300, W + 300, e); out = A.copy(); out.paste(zoom(B_, 1.12 - .12 * e), (0, 0), slant_mask(x)); return glowlay(out, lambda d: [d.line([((x + o + .18 * H) / 2, 0), ((x + o - .18 * H) / 2, H / 2)], fill=c, width=w) for o, c, w in ((0, MINT, 9), (34, WHITE, 2), (-46, PINK, 4))], 7)
    if kind == "slats":
        out = A.copy(); n = 7
        for i in range(n):
            v = min(1, max(0, u * 1.9 - i * .13)); x0 = i * W / n; m = Image.new("L", (W, H), 0); w = (W / n + 40) * ease(v); k = .18 * H; ImageDraw.Draw(m).polygon([(x0 - 20 + k, 0), (x0 - 20 + w + k, 0), (x0 - 20 + w - k, H), (x0 - 20 - k, H)], fill=255); out.paste(B_, (0, 0), m) if w > 3 else None
        return out if u < .93 else B_
    if kind == "punch":                                 # hard zoom with colour split
        return rgb(zoom(A, 1 + 1.1 * u * 2), 30 * u * 2) if u < .5 else rgb(zoom(B_, 1 + .5 * (1 - ease_out(u * 2 - 1))), 40 * (1 - u))
    if kind == "drift":                                 # the picture slides round a corner
        im, v = (A, u * 2) if u < .5 else (B_, 2 - u * 2); q = zoom(im, 1.0).resize((int(W * 1.25), int(H * 1.25)), Image.BILINEAR).rotate((-1 if u < .5 else 1) * 16 * ease_in(v), resample=Image.BILINEAR); d = (-1 if u < .5 else 1) * 420 * ease_in(v); q = q.crop((int(W * .125 - d * .4), int(H * .125), int(W * .125 - d * .4) + W, int(H * .125) + H)); return mblur(q, 14 * v)
    if kind == "photo":                                 # photo finish: white flash, frozen frame falls away
        out = B_.copy(); v = ease_in(u); q = A.resize((int(W * (1 - .25 * u)), int(H * (1 - .25 * u))), Image.BILINEAR).convert("RGBA"); f = Image.new("RGBA", (q.width + 36, q.height + 36), WHITE + (255,)); f.paste(q, (18, 18)); paste_c(out, f, W / 2 - 200 * v, H / 2 + 1250 * v, 1, 1, 24 * v); return flash(out, u, 0, .4, k=.75)
    if kind == "strip":                                 # three stripes at different speed
        out = Image.new("RGB", (W, H))
        for i in range(3):
            g = 1 if i % 2 else -1; v = ease(min(1, max(0, u * 1.35 - i * .12))); x = int(W * v); y0, y1 = i * H // 3, (i + 1) * H // 3; a, b = mblur(A, 14 * s).crop((0, y0, W, y1)), mblur(B_, 14 * s).crop((0, y0, W, y1)); out.paste(a, (g * x, y0)); out.paste(b, (g * (x - W), y0))
        return out
    if kind == "neon":                                  # bright pulse
        k = 1 - abs(u - .5) * 2; im = zoom(A if u < .5 else B_, 1 + .12 * k); return Image.blend(im, ImageChops.add(im, im.filter(ImageFilter.GaussianBlur(26))), min(1, k * 1.2))
    return A if u < .5 else B_
