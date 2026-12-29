#!/usr/bin/env python3
"""Puts the thumbnail together: comp.py <folder with a.png b.png c.png let.png> <out.jpg> [width]. Left: 10 minute game, middle: 30 minute game (both real pictures), right: the 1 hour world, dragon and robot from Blender."""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import gaussian_filter, grey_dilation
HERE = os.path.dirname(os.path.abspath(__file__)); F, OUT = sys.argv[1], sys.argv[2]; W = int(sys.argv[3]) if len(sys.argv) > 3 else 1920; H = W * 9 // 16; K = W / 1920; Q = os.path.join(HERE, "..", "build", "quick")
arr = lambda im: np.asarray(im).astype(np.float32) / 255; blur = lambda a, s: np.stack([gaussian_filter(a[..., k], s * K) for k in range(a.shape[2])], -1) if a.ndim == 3 else gaussian_filter(a, s * K); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); X, Y = xx / W, yy / H; ss = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))
rgba = lambda n: arr(Image.open(os.path.join(F, n)).convert("RGBA").resize((W, H), Image.LANCZOS))


def sat(a, k, c=1.0, g=1.0): m = a @ np.array([.299, .587, .114], np.float32); a = np.clip(m[..., None] + (a - m[..., None]) * k, 0, None); return np.clip((a ** g - .5) * c + .5, 0, 1)


def still(n, cx, w, dy=0.0, zoom=1.0):
    """Part of a tall still, centred at cx (0..1 of the frame)."""
    im = Image.open(os.path.join(Q, n)).convert("RGB"); h = int(H * zoom); im = im.resize((round(im.width * h / im.height), h), Image.LANCZOS); o = np.zeros((H, W, 3), np.float32); c = Image.new("RGB", (W, H)); c.paste(im, (round(cx * W - im.width / 2), round(dy * H - (h - H) / 2))); return arr(c)


# ---- three slanted windows
SL = .030; A1, A2 = .238, .497; edge = lambda x: x + SL * (1 - 2 * Y)                                         # where the borders are at each height
p1, p2, p3 = still("t10_5.jpg", .119, 0, .015, 1.04), still("t30b_5.jpg", .372, 0, .02, 1.06), rgba("a.png")[..., :3]
p1 = sat(p1, 1.28, 1.08, 1.02); p2 = sat(p2, 1.22, 1.05, .92); p3 = sat(np.clip(p3 * 1.14, 0, 1), 1.42, 1.22, .80)
mi = rgba("m.png"); mi = np.clip((mi[..., 0] * mi[..., 3] - .30) / .70, 0, 1) * .58; hz = np.array([1.0, .60, .74]) * ss(.12, .62, Y)[..., None] + np.array([.60, .40, .98]) * (1 - ss(.12, .62, Y))[..., None]; p3 = p3 * (1 - mi[..., None]) + hz * mi[..., None]          # haze: far things get lighter and violet, so the castle stands out
e1, e2 = edge(A1), edge(A2); m2, m3 = np.clip((X - e1) * W / 2 + .5, 0, 1)[..., None], np.clip((X - e2) * W / 2 + .5, 0, 1)[..., None]
vg = lambda a, b: (.72 + .28 * ss(0, .055, X - a) * ss(0, .055, b - X))[..., None]; p1 = p1 * vg(-1, e1); p2 = p2 * vg(e1, e2)
sx, sy = .70, .30; rays = np.interp(np.arctan2(Y - sy, (X - sx) * 16 / 9), np.linspace(-np.pi, np.pi, 541), gaussian_filter(np.random.default_rng(4).random(541) ** 2.2, 2.2, mode="wrap")) * np.exp(-np.hypot((X - sx) * 16 / 9, Y - sy) * 1.5); p3 = 1 - (1 - p3) * (1 - np.clip(rays[..., None] * np.array([1.0, .62, .75]) * .55, 0, 1)); p3 = np.clip(p3, 0, 1) ** (1 + .85 * (1 - ss(.0, .52, Y)))[..., None]; p3 *= (1 - .45 * ss(.70, 1.0, Y))[..., None]          # deeper sky at the top, so the white dragon shines
im = p1 * (1 - m2) + p2 * m2; im = im * (1 - m3) + p3 * m3
for e, col, gl in ((e1, (1, 1, 1), .25), (e2, (1, .93, .55), .8)):
    d = np.abs(X - e) * W / K; im *= (1 - .55 * np.exp(-(d / 34) ** 2))[..., None]; im = 1 - (1 - im) * (1 - np.clip(np.exp(-(d / 46) ** 2)[..., None] * np.array(col) * gl * .7, 0, 1)); k = np.clip(12.5 - d, 0, 1)[..., None]; im = im * (1 - k) + np.array([.05, .03, .12]) * k; k = np.clip(7.5 - d, 0, 1)[..., None]; im = im * (1 - k) + np.array(col) * k


def put(im, L, shadow=(-10, 20, 16, .55), line=5, linecol=(1, 1, 1), glow=None):
    """A cut-out in front of everything: soft shadow, clean outline, its own colours."""
    a = L[..., 3]; dx, dy, b, k = shadow; s = blur(np.roll(a, (round(dy * K), round(dx * K)), (0, 1)), b) * k; im = im * (1 - s)[..., None]
    if glow: g = np.clip(blur(a, 30) * 1.25, 0, 1)[..., None] * np.array(glow); im = 1 - (1 - im) * (1 - np.clip(g, 0, 1))
    if line: r = max(1, round(line * K)); yy_, xx_ = np.mgrid[-r:r + 1, -r:r + 1]; o = np.clip(blur(grey_dilation(a, footprint=np.hypot(xx_, yy_) <= r + .3), .8), 0, 1)[..., None]; im = im * (1 - o) + np.array(linecol) * o
    return im * (1 - a[..., None]) + L[..., :3] * a[..., None]


b = rgba("b.png"); hot = b[..., 2] - b[..., 0]; b[..., :3] = sat(b[..., :3], 1.42, 1.10, .92); c = rgba("c.png"); c[..., :3] = sat(c[..., :3], 1.5, 1.10, .95)
im = put(im, b, line=5, glow=(.25, .55, .75)); im = put(im, c, shadow=(-8, 18, 18, .6), line=5, glow=(.7, .35, .15))
# ---- light that spills over: fire, crystals, lamps
br = im.max(2, keepdims=True); hi = im * np.maximum(np.maximum(m3 * .55, b[..., 3:] * .75), c[..., 3:] * .6) * ss(.80, 1.0, br) * np.clip((im.max(2, keepdims=True) - im.min(2, keepdims=True)) * 2.4, .06, 1); im = 1 - (1 - im) * (1 - np.clip(blur(hi, 9) * .55 + blur(hi, 34) * .60, 0, 1))
# ---- sparks: little glowing squares
r = np.random.default_rng(11); sp = Image.new("RGB", (W * 2, H * 2)); d = ImageDraw.Draw(sp)
for i in range(150):
    x, y = r.random() * .53 + .47, r.random() * .8; s = (2 + 7 * r.random() ** 3) * K * 2; c_ = [(255, 210, 110), (255, 170, 220), (150, 240, 255)][int(r.random() * 3)]; f = .35 + .65 * r.random(); a = r.random() * 6.28; P = [(x * W * 2 + s * np.cos(a + q * np.pi / 2), y * H * 2 + s * np.sin(a + q * np.pi / 2)) for q in range(4)]; d.polygon(P, fill=tuple(int(v * f) for v in c_))
sp = arr(sp.resize((W, H), Image.LANCZOS)) * m3 * (1 - b[..., 3:]) * (1 - c[..., 3:]); im = 1 - (1 - im) * (1 - np.clip(sp + blur(sp, 7) * 1.4, 0, 1))
# ---- labels
let = rgba("let.png"); let[..., :3] = sat(let[..., :3], 1.12, 1.05); a = let[..., 3]; s = np.clip(blur(np.roll(a, round(16 * K), 0), 18) * .8, 0, 1); im = im * (1 - s)[..., None]; im = im * (1 - a[..., None]) + let[..., :3] * a[..., None]
im = np.clip((im - .5) * 1.05 + .505, 0, 1); im = np.clip(im + (im - blur(im, 1.6)) * .35, 0, 1); im *= (1 - .22 * ss(.62, 1.18, np.hypot((X - .52) * 1.25, (Y - .47) * 1.35)))[..., None]
o = Image.fromarray((im * 255 + .5).astype(np.uint8)); (o.resize((1280, 720), Image.LANCZOS) if OUT.endswith(".jpg") and W > 1280 else o).save(OUT, quality=93, subsampling=0); print(o.size)
