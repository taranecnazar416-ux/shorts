#!/usr/bin/env python3
"""comp.py <render.png> <out> [width]: puts the 3D render into the stadium and adds smoke, fire, sparks, glow and colour."""
import json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.signal import fftconvolve
HERE = os.path.dirname(os.path.abspath(__file__)); T3 = os.path.join(HERE, "..", "build", "t3"); R3 = Image.open(sys.argv[1]).convert("RGBA"); OUTP = sys.argv[2]; W = int(sys.argv[3]) if len(sys.argv) > 3 else 1920; H = W * 9 // 16; Q = W / 1920; LAY = json.load(open(os.path.join(T3, "layout.json"))); rng = np.random.default_rng(21)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); ss = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1)); G = lambda im, s: np.stack([gaussian_filter(im[..., k], s * Q) for k in range(3)], -1) if im.ndim == 3 else gaussian_filter(im, s * Q)
lin = lambda a: np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4); srgb = lambda a: np.where(a <= .0031308, a * 12.92, 1.055 * np.maximum(a, 1e-9) ** (1 / 2.4) - .055); C = lambda h: lin(np.array([h >> 16 & 255, h >> 8 & 255, h & 255]) / 255.)
bx, by, br = LAY["ball"][0] * W, LAY["ball"][1] * H, LAY["ball_r"] * W; side = ss(-.10 * W, .10 * W, xx - W / 2 + 26 * Q * np.sin(yy / (70 * Q)))                                   # 0 = Ten's half (blue), 1 = Seven's half (red)


def noise(cell, seed, w=None, h=None):
    w, h = w or W, h or H; c = max(cell * Q, 1.01); g = np.random.default_rng(seed).random((int(h / c) + 4, int(w / c) + 4)).astype(np.float32); return np.asarray(Image.fromarray(g).resize((int(g.shape[1] * c), int(g.shape[0] * c)), Image.BICUBIC))[:h, :w]


def fbm(cell, seed, o=6, k=.55): a = [noise(cell / 2 ** i, seed + i) * k ** i for i in range(o)]; return sum(a) / sum(k ** i for i in range(o))


def samp(f, x, y): return map_coordinates(f, [y, x], order=1, mode="reflect")


# ---- stadium, out of focus: bright lights become round discs
def stadium():
    p = lin(np.asarray(Image.open(os.path.join(T3, "plate.png")).convert("RGB").resize((W, H), Image.LANCZOS)).astype(np.float32) / 255); L = p.max(2, keepdims=True); p = p * (1 + 9 * ss(.55, .95, L) * ss(.36, .40, yy / H)[..., None]) * (.45 + .55 * ss(.36, .40, yy / H))[..., None]; r = 9.5 * Q; n = int(r) + 1; a, b = np.mgrid[-n:n + 1, -n:n + 1]; k = np.clip(r + .5 - np.hypot(a, b), 0, 1); k *= 1 + .5 * ss(r * .6, r, np.hypot(a, b)); k /= k.sum(); return np.stack([fftconvolve(np.pad(p[..., c], n, mode="edge"), k, "same")[n:-n, n:-n] for c in range(3)], -1)


bg = np.maximum(stadium(), 0); tint = (1 - side)[..., None] * np.array([.55, .95, 1.75]) + side[..., None] * np.array([1.85, .62, .50]); bg = bg * tint * 1.7 + (1 - side)[..., None] * C(0x0a2f8c) * .22 + side[..., None] * C(0x8c1208) * .24
lamps = np.zeros((H, W), np.float32)                                                # two banks of floodlights in the upper corners
for cx_, s_ in ((.052, 1), (.948, -1)):
    for i in range(4):
        for j in range(3): X, Y = (cx_ + s_ * (i - 1.5) * .0185) * W, (.115 + j * .036 + (i - 1.5) * .006) * H; lamps = np.maximum(lamps, np.clip((11.5 * Q - np.hypot(xx - X, yy - Y)) / (2.2 * Q) + .5, 0, 1))
glare = lamps * 3.2 + G(lamps, 16) * 1.5 + G(lamps, 60) * 1.5; bg += glare[..., None] * ((1 - side)[..., None] * C(0xd6ecff) + side[..., None] * C(0xffe6cc))
# ---- rays from the middle + from the roof lights
an = np.arctan2(yy - by, xx - bx); d = np.hypot(xx - bx, yy - by) / W; ray = np.interp(an, np.linspace(-np.pi, np.pi, 721), gaussian_filter(rng.random(721) ** 3, 1.6, mode="wrap") * 2.2); rays = ray * np.exp(-d * 3.0) * ss(.02, .10, d); hot = np.exp(-(d / .16) ** 2)
sidecol = lambda a, b: (1 - side)[..., None] * C(a) + side[..., None] * C(b)
bg += rays[..., None] * sidecol(0x3aa0ff, 0xff7a2a) * 1.5 + hot[..., None] * sidecol(0x9fd8ff, 0xffd08a) * .9
# ---- smoke: clouds lit from the ball, blue / red
wx, wy = fbm(420, 3, 4) - .5, fbm(420, 13, 4) - .5; sm = samp(fbm(330, 31, 7, .58), xx + wx * 520 * Q, yy + wy * 520 * Q + 60 * Q); sm = ss(.44, .74, sm + .22 * ss(.35 * H, .95 * H, yy) - .10 * hot); bg = bg * (1 - .62 * sm)[..., None] + (sm * (.35 + .9 * np.exp(-d * 3.2)))[..., None] * sidecol(0x1f7dff, 0xff3d14) * .85


def ramp(f, cols): t = np.clip(f, 0, 1.05); P = np.array([c[0] for c in cols]); A = np.array([np.append(C(c[1]) * c[2], c[3]) for c in cols]); return np.stack([np.interp(t, P, A[:, k]) for k in range(4)], -1)


BLUE = [(0, 0x0018c8, .20, 0), (.12, 0x0426e0, .34, .30), (.35, 0x0a5cff, .72, .80), (.62, 0x25a8ff, 1.15, .95), (.85, 0x9fe9ff, 1.7, 1), (1.05, 0xffffff, 2.2, 1)]; FIRE = [(0, 0xc80800, .20, 0), (.12, 0xe01400, .34, .30), (.35, 0xff4600, .76, .80), (.62, 0xff9a10, 1.2, .95), (.85, 0xffe07a, 1.7, 1), (1.05, 0xffffff, 2.2, 1)]


def over(dst, rgba, k=1.0): a = rgba[..., 3:] * k; return dst * (1 - a * .55) + rgba[..., :3] * a


# big blue and orange fire behind the players, softened
def fire(name):
    """Heat of one simulation placed in the picture, soft at the borders of its box."""
    f = np.load(os.path.join(T3, f"fire_{name}.npz")); T, b = f["T"], f["box"] * Q; X, Y = (xx - b[0]) / (b[2] - b[0]), (yy - b[1]) / (b[3] - b[1]); h = map_coordinates(T, [Y * T.shape[0] - .5, X * T.shape[1] - .5], order=3, mode="constant").astype(np.float32); fx = 1 if name in ("left", "right") else 0
    return np.clip(h, 0, 1.2) * (ss(0, .10, X) if name != "left" else 1) * (ss(1, .90, X) if name != "right" else 1) * ss(0, .12, Y) * (ss(1, .93, Y) if not fx else 1)


F = {k: fire(k) for k in ("left", "right", "ball", "fist0", "fist1")}; hot0, hot1 = np.maximum.reduce([F["left"] * .80, F["fist0"], F["ball"] * (1 - side)]), np.maximum.reduce([F["right"] * .80, F["fist1"], F["ball"] * side])
FL = ramp(hot0, BLUE), ramp(hot1, FIRE); bg = bg * .62
for f in FL: bg = over(bg, f, .95); bg += G(f[..., :3] * f[..., 3:], 9) * .22 + G(f[..., :3] * f[..., 3:], 40) * .30


# ---- sparks
def sparks(n, seed, size, blur, r0=.05, r1=.75, bright=3.0):
    g = np.random.default_rng(seed); K = 2; im = Image.new("L", (W * K, H * K), 0); d_ = ImageDraw.Draw(im); 
    for _ in range(n):
        a = g.uniform(0, 2 * np.pi); q = (r0 + (r1 - r0) * g.random() ** .8) * W; x, y = bx + q * math.cos(a) * 1.15, by + q * math.sin(a) * .8 - g.uniform(0, .12) * H; l = size * g.uniform(.6, 3.2) * Q; w_ = max(1, size * g.uniform(.25, .7) * Q); e = a + g.normal(0, .35); d_.line([(x * K, y * K), ((x + l * math.cos(e)) * K, (y + l * math.sin(e)) * K)], fill=int(g.uniform(110, 255)), width=int(w_ * K))
    return G(np.asarray(im.resize((W, H), Image.LANCZOS)).astype(np.float32) / 255, blur) * bright


spk = sparks(330, 5, 7, .8); bg += (spk + 1.2 * G(spk, 7))[..., None] * sidecol(0x8fd4ff, 0xffa23c)
# ---- the 3D render on top, with a coloured glow behind it
r3 = np.asarray(R3.resize((W, H), Image.LANCZOS)).astype(np.float32) / 255; a = r3[..., 3:]; fg = lin(r3[..., :3]); halo = G(a[..., 0], 26) * (1 - a[..., 0]); bg = bg * (1 - .30 * G(a[..., 0], 60))[..., None] + halo[..., None] * sidecol(0x2f9dff, 0xff5a1c) * .55
img = bg * (1 - a) + fg * a
for f, h, w_ in zip(FL, (F["fist0"], F["fist1"]), (.70, .36)): k = (ss(0, .3, h) * (1.15 - G(a[..., 0], 15)).clip(0, 1) ** 1.3)[..., None] * a; img = img + f[..., :3] * f[..., 3:] * k * w_                                    # the fists really are inside the fire


# sparks in front
f1 = sparks(60, 8, 11, 1.4, .10, .62, 3.4); f2 = sparks(16, 9, 26, 9, .30, .72, 5.0); faces = sum(np.exp(-(np.hypot(xx - x * W, (yy - y * H) * .85) / (.125 * W)) ** 4) for x, y in LAY["heads"]) + ss(.31, .34, xx / W) * ss(.70, .67, xx / W) * ss(.58, .62, yy / H) + ss(.37, .40, xx / W) * ss(.63, .60, xx / W) * ss(.17, .14, yy / H);          # nothing flies over faces or title
img += (((f1 + 1.4 * G(f1, 9)) + f2) * np.clip(1 - faces, 0, 1))[..., None] * sidecol(0x9adfff, 0xffae4a)
# ---- lens: bloom, vignette, contrast, colour
hi = np.maximum(img - .92, 0); hi = np.minimum(hi, 4); bloom = G(hi, 6) * .30 + G(hi, 22) * .24 + G(hi, 70) * .16; img = img + bloom
vg = 1 - .42 * ss(.42, .80, np.hypot((xx / W - .5), (yy / H - .5) * .82)); img = img * vg[..., None]
img = np.where(img > .72, .72 + (1 - np.exp(-(img - .72) / .42)) * .28 * 1.02, img); o = np.clip(srgb(np.clip(img, 0, 1)), 0, 1); o = np.clip(o + .10 * (o - .5) * (1 - np.abs(2 * o - 1)), 0, 1); l = (o @ np.array([.299, .587, .114]))[..., None]; o = np.clip(l + (o - l) * 1.13, 0, 1)
im = Image.fromarray((o * 255 + .5).astype(np.uint8)); im = im.filter(ImageFilter.UnsharpMask(1.6 * Q, 60, 2)); im.save(OUTP, **({"quality": 94, "subsampling": 0} if OUTP.endswith("jpg") else {}))
