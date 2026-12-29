#!/usr/bin/env python3
"""YouTube thumbnail (1280x720): boss looming behind the hero, one big title.
Usage: node web/thumb.js build/thumb && ../../.venv/bin/python make_thumbnail.py"""
import math, os, random, sys
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from ui import text_img, claude_icon, font, INK, WHITE, GOLD, LIME, CREAM
T = os.path.join(HERE, "build", "thumb"); W, H = 1920, 1080


def cutout(name):
    """Alpha from the same render on black and on white."""
    b = np.asarray(Image.open(f"{T}/{name}_b.png").convert("RGB"), float); w = np.asarray(Image.open(f"{T}/{name}_w.png").convert("RGB"), float)
    a = np.clip(1 - (w - b).mean(2) / 255, 0, 1)
    im = Image.fromarray(np.dstack([np.clip(b / np.maximum(a, .02)[..., None], 0, 255), a * 255]).astype(np.uint8), "RGBA")
    return im.crop(im.getchannel("A").point(lambda v: 255 * (v > 8)).getbbox())


def fit(im, h, rot=0, flip=False):
    im = im.resize((int(im.width * h / im.height), int(h)), Image.LANCZOS)
    if flip: im = im.transpose(Image.FLIP_LEFT_RIGHT)
    return im.rotate(rot, Image.BICUBIC, expand=True) if rot else im


def add_glow(img, xy, r, col, k=1.0):
    g = Image.new("RGB", (W, H)); x, y = xy
    ImageDraw.Draw(g).ellipse([x - r / 2, y - r / 2, x + r / 2, y + r / 2], fill=tuple(int(c * k) for c in col))
    return ImageChops.screen(img, g.filter(ImageFilter.GaussianBlur(r / 2.5)))


def place(img, im, x, y, glow=None, gr=30, outline=0, shadow=True):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); lay.paste(im, (int(x), int(y)), im); a = lay.getchannel("A")
    if shadow:
        img = Image.composite(Image.new("RGB", (W, H), (10, 4, 20)), img, ImageChops.offset(a, 14, 18).filter(ImageFilter.GaussianBlur(22)).point(lambda v: int(v * .65)))
    if glow:
        m = a.filter(ImageFilter.MaxFilter(15)).filter(ImageFilter.GaussianBlur(gr))
        img = ImageChops.screen(img, Image.composite(Image.new("RGB", (W, H), glow), Image.new("RGB", (W, H)), m))
    if outline:
        m = a.filter(ImageFilter.GaussianBlur(outline)).point(lambda v: min(255, max(0, (v - 12) * 9)))
        img = Image.composite(Image.new("RGB", (W, H), WHITE), img, m)
    img.paste(lay, (0, 0), lay)
    return img


bg = Image.open(f"{T}/bg.jpg").convert("RGB").filter(ImageFilter.GaussianBlur(5))
# grade: stormy purple top, burning orange horizon
g = np.linspace(0, 1, H)[:, None, None]
a = np.asarray(bg, float) / 255
tint = np.array([.36, .22, .75]) * (1 - g) + np.array([1.25, .62, .30]) * g
bg = Image.fromarray((np.clip(a.mean(2, keepdims=True) * .55 + a * .45, 0, 1) * tint * 255).clip(0, 255).astype(np.uint8))
bg = add_glow(bg, (1370, 560), 900, (255, 120, 30), .9)
rays = Image.new("L", (W, H)); d = ImageDraw.Draw(rays)
for k in range(16):
    t = k * math.pi / 8 + .1
    d.polygon([(1370, 440), (1370 + 2600 * math.cos(t), 440 + 2600 * math.sin(t)), (1370 + 2600 * math.cos(t + .17), 440 + 2600 * math.sin(t + .17))], fill=46)
bg = Image.composite(Image.new("RGB", (W, H), (255, 200, 120)), bg, rays.filter(ImageFilter.GaussianBlur(6)))

titan = fit(cutout("titan"), 1080)
rgb = ImageEnhance.Contrast(titan.convert("RGB")).enhance(1.15); rgb.putalpha(titan.getchannel("A")); titan = rgb
img = place(bg, titan, 1390 - titan.width / 2, -10, glow=(255, 96, 16), gr=34)

# embers
R = random.Random(5)
for _ in range(70):
    x, y, s = R.randrange(W), R.randrange(H), R.choice((5, 7, 9, 14))
    if s > 8: img = add_glow(img, (x, y), s * 3, (255, 110, 20), .8)
    ImageDraw.Draw(img).rectangle([x, y, x + s, y + s], fill=(255, R.randrange(140, 230), 60))

hero = fit(cutout("bit"), 1010)
hero = ImageEnhance.Color(hero).enhance(1.2)
img = place(img, hero, 60, 14, glow=(40, 190, 255), gr=26, outline=6)

# title
sh = Image.new("L", (W, H)); d = ImageDraw.Draw(sh)
for y in range(H): d.line([0, y, W, y], fill=int(max(0, (y - 640) / 440) ** 1.1 * 190))
img = Image.composite(Image.new("RGB", (W, H), (14, 6, 28)), img, sh)
def title(s, size, col, cx, cy, rot):
    global img
    im = text_img(s, size, col, stroke=int(size * .075), depth=int(size * .07))
    if col == GOLD:   # light-yellow to orange gradient plus a shine on the upper half of the letters
        px = np.asarray(im).astype(float); fill = np.abs(px[..., :3] - np.array(GOLD[:3])).sum(2) < 60
        ys = np.where(fill.any(1))[0]; v = np.clip((np.arange(px.shape[0]) - ys[0]) / (ys[-1] - ys[0]), 0, 1)[:, None]
        grad = np.array([255, 238, 90]) * (1 - v) + np.array([255, 150, 20]) * v
        px[..., :3] = np.where(fill[..., None], grad[:, None, :], px[..., :3]); im = Image.fromarray(px.astype(np.uint8), "RGBA")
    im = im.rotate(rot, Image.BICUBIC, expand=True)
    img = place(img, im, cx - im.width / 2, cy - im.height / 2)
title("MINECRAFT", 330, GOLD, 960, 905, 2)
title("MY OWN", 170, WHITE, 1010, 690, 2)
f = font(84, "t"); w = int(f.getlength("BY AI")) + 170
chip = Image.new("RGBA", (w + 12, 136), (0, 0, 0, 0)); d = ImageDraw.Draw(chip)
d.rounded_rectangle([0, 10, w, 135], 30, fill=INK); d.rounded_rectangle([0, 0, w, 122], 30, fill=CREAM, outline=INK, width=7)
chip.alpha_composite(claude_icon(92, 8), (24, 15)); d.text((132, 62), "BY AI", font=f, fill=INK, anchor="lm")
chip = chip.rotate(-4, Image.BICUBIC, expand=True)
img = place(img, chip, 1370, 600)
out = os.path.join(HERE, "..", "..", "videos", "my-block-game-thumbnail.jpg")
img.resize((1280, 720), Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.2, 60, 2)).save(out, quality=94)
print(out)
