#!/usr/bin/env python3
"""Paints what is on the giant phone: pitch, touch controls, score, and the cracks of the broken glass -> build/t3/screen.png + cracks.npz"""
import math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from ui import font
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "build", "t3"); K = 2; W, H = 2048 * K, 946 * K
rng = np.random.default_rng(4); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); st = (np.floor(xx / W * 14) % 2)[..., None]; c = np.array([22, 176, 62]) * st + np.array([64, 214, 84]) * (1 - st); r = np.hypot((xx - W / 2) / W, (yy - H / 2) / H); c = c * (1.12 - .55 * r)[..., None]; img = Image.fromarray(np.clip(c, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(img); w = 13 * K; L = (244, 255, 246); m = 40 * K
d.rectangle([m, m, W - m, H - m], outline=L, width=w); d.line([(W / 2, m), (W / 2, H - m)], fill=L, width=w); R = 205 * K; d.ellipse([W / 2 - R, H / 2 - R, W / 2 + R, H / 2 + R], outline=L, width=w); d.ellipse([W / 2 - 16 * K, H / 2 - 16 * K, W / 2 + 16 * K, H / 2 + 16 * K], fill=L)
for s in (0, 1):
    for a, b in ((330, 500), (130, 230)): x0 = m if s == 0 else W - m - a * K; d.rectangle([x0, H / 2 - b * K / 1.35, x0 + a * K, H / 2 + b * K / 1.35], outline=L, width=w)


def disc(x, y, r, fill, line, text=None, size=0, w=12):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); e = ImageDraw.Draw(lay); x, y, r = x * K, y * K, r * K; e.ellipse([x - r - 9 * K, y - r - 3 * K, x + r + 9 * K, y + r + 15 * K], fill=(0, 20, 30, 120)); e.ellipse([x - r, y - r, x + r, y + r], fill=fill, outline=line, width=w * K)
    if text: e.text((x, y), text, font=font(size * K, "t"), fill=(255, 255, 255, 255), anchor="mm", stroke_width=5 * K, stroke_fill=(0, 20, 50, 200))
    img.paste(lay, (0, 0), lay)


disc(292, 648, 205, (10, 40, 90, 150), (255, 255, 255, 245), w=16); disc(292 + 58, 648 - 48, 98, (255, 255, 255, 255), (90, 210, 255, 255), w=12)
for a in range(4): t = a * math.pi / 2; X, Y = 292 + 160 * math.cos(t), 648 + 160 * math.sin(t); q = [(X + 24 * math.cos(t + f), Y + 24 * math.sin(t + f)) for f in (0, 2.3, -2.3)]; ImageDraw.Draw(img).polygon([(u * K, v * K) for u, v in q], fill=(255, 255, 255))
disc(1760, 660, 196, (255, 40, 30, 255), (255, 255, 255, 255), "SHOOT", 102, 15); disc(1860, 330, 100, (255, 186, 20, 255), (255, 255, 255, 255), "SKILL", 60, 11)
# ---- cracks: rays + rings round the two holes where the players come out (coordinates 0..1 on the screen)
holes = [(.285, .50), (.715, .50)]; lines, cells = [], []
for hx_, hy in holes:
    n = 17; a = np.sort(np.linspace(0, 2 * np.pi, n, endpoint=False) + rng.uniform(-.13, .13, n)); rr = np.array([.075, .112, .162, .222, .30]); P = np.zeros((n, len(rr), 2))
    for i in range(n):
        for j, q in enumerate(rr): f = q * rng.uniform(.80, 1.22); t = a[i] + rng.normal(0, .045) * j; P[i, j] = hx_ + f * math.cos(t), hy + f * math.sin(t) * W / H
    for i in range(n): lines.append((P[i], 3.2 - .3 * 0)); [lines.append((np.array([P[i, j], P[(i + 1) % n, j]]), 2.2 - .35 * j)) for j in range(4) if rng.random() < (.98, .85, .6, .35)[j]]
    cells += [np.array([P[i, j], P[(i + 1) % n, j], P[(i + 1) % n, j + 1], P[i, j + 1]]) for i in range(n) for j in range(2)]
    cells += [np.array([[hx_, hy], P[i, 0], P[(i + 1) % n, 0]]) for i in range(n)]
cr = Image.new("L", (W, H), 0); e = ImageDraw.Draw(cr)
for p, t in lines: e.line([(x * W, y * H) for x, y in p], fill=255, width=max(2, int(t * 2.1 * K)), joint="curve")
keep = Image.new("L", (W, H), 255); kd = ImageDraw.Draw(keep)                                   # the controls stay readable: weaker cracks over them
for x, y, q in ((292, 648, 200), (1770, 640, 190), (1860, 330, 100)): kd.ellipse([(x - q) * K, (y - q) * K, (x + q) * K, (y + q) * K], fill=70)
img.save(os.path.join(OUT, "screen_clean.png")); cr = ImageChops.multiply(cr, keep); f = lambda im: np.asarray(im).astype(np.float32)[..., None] / 255.; gl = f(cr.filter(ImageFilter.GaussianBlur(9 * K))); sh = f(ImageChops.offset(cr.filter(ImageFilter.MaxFilter(5)), 3 * K, 4 * K).filter(ImageFilter.GaussianBlur(1.5 * K))); wh = f(cr.filter(ImageFilter.GaussianBlur(1)))
a = np.asarray(img).astype(np.float32); a = a * (1 - .75 * sh) + 160 * gl * np.array([.7, 1.1, 1.2]); a = a * (1 - wh) + 255 * wh
for hx_, hy in holes: q = np.hypot((xx / W - hx_), (yy / H - hy) * H / W); a += (np.exp(-(q / .085) ** 2) * 330)[..., None] * np.array([.75, 1, 1.1])
Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(os.path.join(OUT, "screen.png")); np.savez(os.path.join(OUT, "cracks.npz"), **{f"c{i}": c for i, c in enumerate(cells)})
