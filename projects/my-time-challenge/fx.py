"""Transitions made of blocks and clocks, and the movement of every cut."""
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from ui import *

_c = {}


def tiles(nx, ny):
    return [(i, j, W * i // nx, H * j // ny, W * (i + 1) // nx, H * (j + 1) // ny) for j in range(ny) for i in range(nx)]


def bevel(d, x0, y0, x1, y1, a=1.0, w=5):
    d.rectangle([x0, y0, x1 - 1, y0 + w - 1], fill=(255, 255, 255, int(120 * a))); d.rectangle([x0, y0, x0 + w - 1, y1 - 1], fill=(255, 255, 255, int(70 * a))); d.rectangle([x0, y1 - w, x1 - 1, y1 - 1], fill=(0, 0, 0, int(140 * a))); d.rectangle([x1 - w, y0, x1 - 1, y1 - 1], fill=(0, 0, 0, int(110 * a)))


def t_clock(A, B_, u, col=GOLD):
    """A clock hand runs around the picture once and wipes the new scene in."""
    e = u * u * (3 - 2 * u)
    if "ang" not in _c:
        y, x = np.mgrid[0:H // 2, 0:W // 2]; _c["ang"] = (np.degrees(np.arctan2(x - W / 4, -(y - H / 4))) % 360).astype(np.float32)
    m = Image.fromarray(np.clip((e * 372 - 6 - _c["ang"]) * 40, 0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR); out = A.copy(); out.paste(zoom(B_, 1.12 - 0.12 * e), (0, 0), m); k = min(1, u / 0.12, (1 - u) / 0.12); a = math.radians(e * 372 - 6 - 90)
    def fn(d):
        R = 400
        for i in range(60):
            q = math.radians(i * 6 - 90); big = i % 5 == 0; on = i * 6 <= e * 372 - 6; r0 = R - (54 if big else 26); p = 11 if big else 5; c = (col if on else WHITE) + (int(235 * k),)
            for r in range(r0, R, 14):
                X, Y = W / 2 + math.cos(q) * r, H / 2 + math.sin(q) * r; d.rectangle([X - p, Y - p, X + p, Y + p], fill=c)
        for r in range(0, 1300, 20):
            X, Y = W / 2 + math.cos(a) * r, H / 2 + math.sin(a) * r; p = 15 if r < R else 9; d.rectangle([X - p - 5, Y - p - 5, X + p + 5, Y + p + 5], fill=INK + (int(255 * k),))
        for r in range(0, 1300, 20):
            X, Y = W / 2 + math.cos(a) * r, H / 2 + math.sin(a) * r; p = 15 if r < R else 9; d.rectangle([X - p, Y - p, X + p, Y + p], fill=col + (int(255 * k),))
        d.rectangle([W / 2 - 34, H / 2 - 34, W / 2 + 34, H / 2 + 34], fill=INK + (int(255 * k),)); d.rectangle([W / 2 - 24, H / 2 - 24, W / 2 + 24, H / 2 + 24], fill=WHITE + (int(255 * k),))
    overlay(out, fn); return out


def t_flaps(A, B_, u):
    """Departure board: the picture turns over in little flaps, from left to right."""
    out = Image.new("RGB", (W, H), (10, 10, 18)); d = ImageDraw.Draw(out)
    for i, j, x0, y0, x1, y1 in tiles(12, 8):
        v = (u * 1.62 - (i / 12 * 0.52 + ((j * 5 + i * 3) % 7) / 7 * 0.1)) / 0.5; w, h = x1 - x0, y1 - y0; m = h // 2
        if v <= 0:
            out.paste(A.crop((x0, y0, x1, y1)), (x0, y0)); continue
        if v >= 1:
            out.paste(B_.crop((x0, y0, x1, y1)), (x0, y0)); continue
        out.paste(B_.crop((x0, y0, x1, y0 + m)), (x0, y0)); out.paste(A.crop((x0, y0 + m, x1, y1)), (x0, y0 + m)); c = math.cos(v * math.pi); q = max(1, int(m * abs(c))); s = 0.45 + 0.55 * abs(c)
        if v < 0.5:
            p = A.crop((x0, y0, x1, y0 + m)).resize((w, q)).point(lambda z: int(z * s)); out.paste(p, (x0, y0 + m - q))
        else:
            p = B_.crop((x0, y0 + m, x1, y1)).resize((w, q)).point(lambda z: int(z * s)); out.paste(p, (x0, y0 + m))
        d.rectangle([x0, y0 + m - 2, x1, y0 + m + 2], fill=(10, 10, 18)); d.rectangle([x0, y0, x1 - 1, y1 - 1], outline=(10, 10, 18), width=3)
    return out


def t_blocks(A, B_, u):
    """The new picture falls from the sky, block by block, row by row."""
    out = dim(A, 0.45 * ease(u / 0.5)); ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov); nx, ny = 16, 9; r = random.Random(5); order = [r.random() for _ in range(nx * ny)]
    for i, j, x0, y0, x1, y1 in tiles(nx, ny):
        v = (u * 1.5 - ((ny - 1 - j) / ny * 0.62 + order[j * nx + i] * 0.2)) / 0.42
        if v <= 0:
            continue
        b = bounce(v); y = int(y0 - (1 - b) * (y0 + 260)); out.paste(B_.crop((x0, y0, x1, y1)), (x0, y))
        if v < 1.5:
            bevel(d, x0, y, x1, y + y1 - y0, min(1, 3 - 2 * v))
    out.paste(ov, (0, 0), ov); return out


def cracks():
    if "crk" not in _c:
        r = random.Random(11); g = np.full((27, 48), 9.0)
        for k in range(15):
            x, y, a = 24.0, 13.5, k / 15 * 6.283 + r.uniform(-.2, .2); s = 0.0
            while 0 <= x < 48 and 0 <= y < 27:
                g[int(y), int(x)] = min(g[int(y), int(x)], s / 26); a += r.uniform(-.55, .55); x += math.cos(a); y += math.sin(a); s += 1
                if r.random() < 0.1 and s > 4:
                    X, Y, b, z = x, y, a + r.choice((-1.1, 1.1)), s
                    for _ in range(r.randint(3, 9)):
                        if 0 <= X < 48 and 0 <= Y < 27: g[int(Y), int(X)] = min(g[int(Y), int(X)], z / 26)
                        X += math.cos(b); Y += math.sin(b); z += 1
        _c["crk"] = g
    return _c["crk"]


def crack_mask(k):
    return Image.fromarray(((cracks() < k) * 255).astype(np.uint8)).resize((W, H), Image.NEAREST)


def t_crack(A, B_, u):
    """The screen is mined: cracks grow in steps, then it breaks into blocks that fall away."""
    if u < 0.46:
        k = math.floor(u / 0.46 * 5 + 1) / 5; q = zoom(A, 1 + 0.03 * k, W / 2 + 9 * math.sin(u * 190), H / 2 + 7 * math.cos(u * 170)); m = crack_mask(k); q.paste((235, 240, 255), (5, 7), m); q.paste((14, 12, 24), (0, 0), m); return q
    v = (u - 0.46) / 0.54; out = zoom(B_, 1.2 - 0.2 * ease(v)); r = random.Random(8); src = A.copy(); src.paste((14, 12, 24), (0, 0), crack_mask(1.1))
    if v < 0.16:
        out = dim(out, 0.8 * (1 - v / 0.16), WHITE)
    for i, j, x0, y0, x1, y1 in tiles(12, 7):
        cx, cy = (x0 + x1) / 2 - W / 2, (y0 + y1) / 2 - H / 2; l = math.hypot(cx, cy) + 60; sp = r.uniform(500, 1300) * (1.3 - min(1, l / 1100)); X = x0 + cx / l * sp * v; Y = y0 + cy / l * sp * v - 420 * v * r.uniform(.4, 1.3) + 2300 * v * v; s = 1 - 0.5 * v
        if Y > H or s <= 0.05:
            continue
        p = src.crop((x0, y0, x1, y1)).resize((int((x1 - x0) * s), int((y1 - y0) * s)), Image.BILINEAR).convert("RGBA").rotate(r.uniform(-200, 200) * v, expand=True, resample=Image.BILINEAR); out.paste(p, (int(X + (x1 - x0) * (1 - s) / 2), int(Y + (y1 - y0) * (1 - s) / 2)), p)
    return out


WALLS = {1: ("mossy", "bricks", "marble"), 2: ("planks", "brick", "roofred"), 3: ("gold", "crystal", "marble"), 0: ("roof", "marble", "lantern")}


def wall_row(j, rnd):
    if (j, rnd) not in _c:
        s = 120; names = WALLS[rnd]; im = Image.new("RGB", (s * 9, s)); d = ImageDraw.Draw(im); r = random.Random(j * 3 + rnd)
        for i in range(9):
            t = texture(names[0] if (i + j) % 2 and r.random() < 0.8 else r.choice(names[1:])); im.paste(Image.fromarray(t.astype(np.uint8)).resize((s, s), Image.NEAREST), (i * s, 0)); d.rectangle([i * s, 0, i * s + s - 1, s - 1], outline=(24, 20, 34), width=4); d.line([i * s + 5, 6, i * s + s - 6, 6], fill=(255, 255, 255), width=3)
        _c[j, rnd] = im
    return _c[j, rnd]


def t_wall(A, B_, u, rnd=0):
    """Rows of blocks slam together from both sides and open again."""
    out = (A if u < 0.5 else B_).copy(); d = ImageDraw.Draw(out)
    for j in range(9):
        o = ((j * 4) % 9) / 9 * 0.13; q = ease_out((u - o) / 0.3) if u < 0.5 else 1 - ease((u - 0.55 - o) / 0.32); w = int((W / 2) * q)
        if w <= 2:
            continue
        p = wall_row(j, rnd); out.paste(p.crop((1080 - 960, 0, 1080, 120)), (w - 960, j * 120)); out.paste(p.transpose(Image.FLIP_LEFT_RIGHT).crop((0, 0, 960, 120)), (W - w, j * 120)); d.rectangle([w - 6, j * 120, w, j * 120 + 119], fill=INK); d.rectangle([W - w, j * 120, W - w + 6, j * 120 + 119], fill=INK)
    return shake(out, u, 0.3, 0.2, 16)


def t_portal(A, B_, u):
    """A swirling square gate opens in the middle."""
    e = ease(u); base = pixelate(A, 1 + 46 * min(1, u * 2.2) ** 2); out = dim(base, 0.5 * min(1, u * 2), (70, 20, 160)); rr = 1300 * e ** 1.3; n = 34
    d = ImageDraw.Draw(out); m = Image.new("L", (W, H), 0); g = ImageDraw.Draw(m); s = 60; r = random.Random(3)
    for j in range(18):
        for i in range(32):
            x, y = i * s + s / 2 - W / 2, j * s + s / 2 - H / 2; q = max(abs(x) * 0.62, abs(y)) + 34 * math.sin(math.atan2(y, x) * 5 + u * 16) + r.uniform(-26, 26); X, Y = i * s, j * s
            if q < rr * 0.62 - 60:
                g.rectangle([X, Y, X + s, Y + s], fill=255)
            elif q < rr * 0.62 + 70:
                c = ((190, 110, 255), (120, 40, 240), (70, 220, 255), (240, 180, 255))[int(q / 26 + u * 20) % 4]; d.rectangle([X, Y, X + s, Y + s], fill=c)
    out.paste(zoom(B_, 1.5 - 0.5 * e), (0, 0), m); return out


def t_rewind(A, B_, u):
    """Tape rewinds: torn lines, colour split, << sign."""
    src = A if u < 0.5 else B_; k = 1 - abs(u - 0.5) * 2; r = random.Random(int(u * 60)); q = glitch(mblur(src, 26 * k), 1.6 * k, int(u * 900)); a = np.asarray(q).copy()
    for _ in range(int(12 * k) + 1):
        y = r.randint(0, H - 60); h = r.randint(6, 40); a[y:y + h] = np.clip(a[y:y + h].astype(int) + r.randint(40, 170), 0, 255)
    a[::4] = a[::4] * 0.72; q = Image.fromarray(a.astype(np.uint8)); im = vox("<<", 30, WHITE); paste_c(q, im, W / 2 + r.randint(-14, 14), H / 2, 1, min(1, k * 1.7)); return q


def t_zoom(A, B_, u):
    img, v = (A, (u * 2) ** 2) if u < 0.5 else (B_, (1 - (u - 0.5) * 2) ** 2); z = 1 + 1.9 * v; f = [zoom(img, z * (1 + 0.07 * j * v)) for j in range(3)]; q = Image.blend(Image.blend(f[0], f[1], 0.5), f[2], 0.33); return dim(q, 0.6 * max(0, 1 - abs(u - 0.5) / 0.16), WHITE)


def trans_frame(A, B_, u, kind):
    if kind == "cont":
        return B_ if u > 0.02 else A
    k, _, a = kind.partition(":")
    return {"clock": lambda: t_clock(A, B_, u, RC[int(a or 3)][0]), "flaps": lambda: t_flaps(A, B_, u), "blocks": lambda: t_blocks(A, B_, u), "crack": lambda: t_crack(A, B_, u), "wall": lambda: t_wall(A, B_, u, int(a or 0)), "portal": lambda: t_portal(A, B_, u), "rewind": lambda: t_rewind(A, B_, u), "zoom": lambda: t_zoom(A, B_, u)}[k]()


# ------------------------------------------------------------------ quick movement at every cut inside a part
def cut_move(A, B_, u, kind):
    e = 1 - (1 - u) ** 3
    if kind == "punch":
        return zoom(B_, 1 + 0.24 * (1 - e))
    if kind == "zoomin":
        a, v = (A, u * 2) if u < 0.4 else (B_, 1 - (u - 0.4) / 0.6); q = zoom(a, 1 + 1.4 * v ** 2); return Image.blend(q, zoom(q, 1 + 0.16 * v), 0.5)
    if kind in ("whip_l", "whip_r"):
        s = -1 if kind == "whip_l" else 1; x = int(W * e); w = Image.new("RGB", (W, H)); w.paste(A, (s * x, 0)); w.paste(B_, (s * x - s * W, 0)); return mblur(w, 34 * (1 - u) ** 1.5)
    if kind in ("up", "down"):
        s = -1 if kind == "up" else 1; y = int(H * e); w = Image.new("RGB", (W, H)); w.paste(A, (0, s * y)); w.paste(B_, (0, s * y - s * H)); return mblur(w, 30 * (1 - u) ** 1.5, 1)
    if kind == "spin":
        a, b = (A, u * 2) if u < 0.42 else (B_, (1 - u) / 0.58); v = b ** 1.6; q = zoom(a.rotate((-26 if a is A else 26) * v, resample=Image.BILINEAR), 1.03 + 1.25 * min(1, v * 1.6)); return mblur(q, 10 * v)
    if kind == "slice":
        out = A.copy(); n = 6; h = H // n
        for i in range(n):
            v = 1 - (1 - min(1, max(0, (u - i * 0.06) / 0.7))) ** 3; x = int((1 - v) * W) * (1 if i % 2 else -1); out.paste(B_.crop((0, i * h, W, i * h + h)), (x, i * h))
        return out
    if kind == "cols":                       # columns of blocks fall one after another
        out = A.copy(); n = 8; w = W // n; d = ImageDraw.Draw(out)
        for i in range(n):
            v = bounce((u * 1.35 - i * 0.055) / 0.9); y = int((v - 1) * H)
            if v > 0.02:
                out.paste(B_.crop((i * w, 0, i * w + w, H)), (i * w, y)); d.rectangle([i * w, y + H - 14, i * w + w - 1, y + H - 1], fill=INK) if y < -2 else None
        return out
    if kind == "tile":                       # little squares turn over from the middle outwards
        out = A.copy(); d = ImageDraw.Draw(out)
        for i, j, x0, y0, x1, y1 in tiles(16, 9):
            v = min(1, max(0, u * 2.1 - math.hypot(i - 7.5, j - 4) / 9 * 1.0)); s = v
            if s >= 1:
                out.paste(B_.crop((x0, y0, x1, y1)), (x0, y0))
            elif s > 0.04:
                w, h = int((x1 - x0) * s), int((y1 - y0) * s); cx, cy = (x0 + x1) // 2, (y0 + y1) // 2; out.paste(B_.crop((cx - w // 2, cy - h // 2, cx - w // 2 + w, cy - h // 2 + h)), (cx - w // 2, cy - h // 2)); d.rectangle([cx - w // 2, cy - h // 2, cx - w // 2 + w, cy - h // 2 + h], outline=WHITE, width=3)
        return out
    if kind == "pixel":
        return pixelate(A, 1 + 90 * (u * 2) ** 2) if u < 0.5 else pixelate(B_, 1 + 90 * ((1 - u) * 2) ** 2)
    if kind == "flap":                       # one big flap of a flip clock
        m = H // 2; out = Image.new("RGB", (W, H)); out.paste(B_.crop((0, 0, W, m)), (0, 0)); out.paste(A.crop((0, m, W, H)), (0, m)); c = math.cos(u * math.pi); q = max(1, int(m * abs(c))); s = 0.4 + 0.6 * abs(c); d = ImageDraw.Draw(out)
        if u < 0.5:
            out.paste(A.crop((0, 0, W, m)).resize((W, q)).point(lambda z: int(z * s)), (0, m - q))
        else:
            out.paste(B_.crop((0, m, W, H)).resize((W, q)).point(lambda z: int(z * s)), (0, m))
        d.rectangle([0, m - 6, W, m + 6], fill=(10, 10, 18)); return out
    return B_
