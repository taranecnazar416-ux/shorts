"""Puts the thumbnail together: blurred city, light burst, the 3D picture, glow around the hero, impact flash, bloom.
   python comp.py <name> <out.jpg> [width of the result]"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
B = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "build"); name, out = sys.argv[1:3]; OW = int(sys.argv[3]) if len(sys.argv) > 3 else 1280
op = lambda s, m: Image.open(os.path.join(B, name + s + ".png")).convert(m)
fg = op("", "RGBA"); W, H = fg.size; K = W / 1280; arr = lambda im: np.asarray(im).astype(np.float32) / 255
blur = lambda a, r: np.stack([arr(Image.fromarray((np.clip(a[..., i], 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r * K))) for i in range(a.shape[2])], -1) if a.ndim == 3 else arr(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r * K)))
mask = arr(op("_mask", "RGB")); R_, G_, B_ = (mask[..., i] for i in range(3)); text = np.minimum(R_, G_); hero = R_ * (1 - G_); ball = G_ * (1 - R_); small = B_
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); xx /= W; yy /= H; AS = W / H
hexc = lambda h: np.array([h >> 16 & 255, h >> 8 & 255, h & 255], np.float32) / 255
rng = np.random.default_rng(4)
FIRE = [(.850, .530, 1.16, .60, .055, .13, 3, .02), (.822, .560, 1.14, .73, .048, .12, 9, .03)]


def rays(cx, cy, n, seed, soft=.35):
    a = np.arctan2((yy - cy), (xx - cx) * AS); r = np.random.default_rng(seed); s = np.zeros_like(a)
    for k, amp in ((n, 1), (n * 2 + 1, .5), (n * 3 + 2, .35)): s += amp * np.cos(a * k + r.uniform(0, 6.28))
    return np.clip(s / 1.2 * .5 + soft, 0, 1)


ys, xs = np.nonzero(ball > .5); BX, BY, BR = xs.mean() / W, ys.mean() / H, (xs.max() - xs.min()) / 2 / W
hys, hxs = np.nonzero(hero > .5); i = np.argmin(hxs); IX, IY = (hxs[i] + 10 * K) / W, hys[i] / H - .02               # nose of the car = the place where it hits the ball
d = lambda cx, cy: np.sqrt(((xx - cx) * AS) ** 2 + (yy - cy) ** 2)
# background
city = blur(arr(op("_city", "RGB")), 5); D = d(IX, IY); burst = np.exp(-(D / .62) ** 2)[..., None]; ray = rays(IX, IY, 11, 3)[..., None]
grad = hexc(0xff3d9a) * np.exp(-(D / .75) ** 2)[..., None] + hexc(0xffa03c) * np.exp(-(D / .38) ** 2)[..., None]
bg = city * (.62 + .5 * burst) + grad * (.16 + .46 * ray)
a = arr(fg); al = a[..., 3:]; col = a[..., :3]
im = bg * (1 - al) + col * al
# floor gets some of the burst as well
floor = np.clip(al[..., 0] - hero - ball - small - text, 0, 1); im += (grad * .32 * ray * floor[..., None])
# glow around things: hero mint, ball white, small cars get a dark shadow so that they stand out
ero = lambda m: arr(Image.fromarray((np.clip(m, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(3 if K < 1.2 else 5)))
def around(m, r): g = blur(np.clip(m * 1.0, 0, 1), r); return np.clip(g * 2.0, 0, 1) * (1 - ero(m))


def noise2(sx, sy, seed, ox=0.0, oy=0.0):                 # smooth noise from a small random picture
    r = np.random.default_rng(seed); n = r.random((64, 64)).astype(np.float32); u, w = (sx + ox) % 64, (sy + oy) % 64; i, j = np.floor(u).astype(int), np.floor(w).astype(int); a, b = u - i, w - j; a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b); i2, j2 = (i + 1) % 64, (j + 1) % 64
    return (n[j, i] * (1 - a) + n[j, i2] * a) * (1 - b) + (n[j2, i] * (1 - a) + n[j2, i2] * a) * b


def fire(x0, y0, x1, y1, w0, w1, seed, bend=0.0):         # a long flame from (x0, y0) to (x1, y1), with licking edges
    ax, ay = (x1 - x0) * AS, y1 - y0; L = np.hypot(ax, ay); ux, uy = ax / L, ay / L; px, py = (xx - x0) * AS, yy - y0; u = (px * ux + py * uy) / L; vv = -px * uy + py * ux - bend * u * u
    n = sum(noise2(u * L * f * 9, vv * f * 22, seed + i) / 2 ** i for i, f in enumerate((1, 2.1, 4.3))) / 1.75; wd = (w0 + (w1 - w0) * u) * (1 - np.clip(u, 0, 1) ** 2.2); e = 1 - np.abs(vv + (n - .5) * .06 * np.clip(u * 2, 0, 1)) / np.maximum(wd * (.55 + .9 * n), 1e-4)
    e = np.clip(e, 0, 1) * np.clip(u * 30, 0, 1) * (u < 1); h = e * (1.25 - .75 * np.clip(u, 0, 1)); return np.stack([np.clip(h * 3.4, 0, 1), np.clip(h * 2.4 - .35, 0, 1), np.clip(h * 2.6 - 1.25, 0, 1)], -1), np.clip(h * 4, 0, 1)
q = int(15 * K) | 1; small = arr(Image.fromarray((np.clip(small, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(q)).filter(ImageFilter.MinFilter(q)))   # confetti in front of the cars must not get the shadow
im *= 1 - .45 * (around(small, 14) * (1 - text))[..., None]
rest = 1 - np.clip(hero + text, 0, 1)
im += (around(hero, 20) * rest)[..., None] * hexc(0x24ffd0) * .55 + (around(hero, 3.2) * rest)[..., None] * hexc(0xd8fff4) * .75
rb = 1 - np.clip(ball + text + hero, 0, 1); im += (around(ball, 16) * rb)[..., None] * hexc(0xffffff) * .40 + (around(ball, 3) * rb)[..., None] * .7
# fire out of the exhausts
if FIRE:
    for q in FIRE:
        c, k = fire(*q); k = (k * (1 - hero) * (1 - text))[..., None]; im = im * (1 - k) + c * k * 1.15
# impact flash
fl = np.exp(-(D / .020) ** 2) * 1.5 + np.exp(-(D / .060) ** 2) * .40 + rays(IX, IY, 7, 8, .05) ** 2 * np.exp(-(D / .17) ** 2) * .9; im += (fl * (1 - text))[..., None] * hexc(0xfff2c0)
# bloom
br = np.clip(im - .86, 0, 1) * 2.0; im += blur(br, 10) * .30 + blur(br, 34) * .26
# finish: contrast, colour, darker corners
im = np.clip(im, 0, 1.2); im = np.where(im > .8, .8 + (1 - np.exp(-(im - .8) / .2)) * .2, im); g = im.mean(-1, keepdims=True); im = g + (im - g) * 1.16; im = np.clip(im, 0, 1); im = im + (im - .5) * .10
v = 1 - .42 * np.clip(np.sqrt(((xx - .5) / .62) ** 2 + ((yy - .48) / .66) ** 2) - .62, 0, 1); v = np.where(text > .5, 1, v); im = np.clip(im * v[..., None], 0, 1)
o = Image.fromarray((im * 255).astype(np.uint8)).resize((OW, OW * 9 // 16), Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.6 * OW / 1280, 30, 3))
# small badge in the corner
sys.path.insert(0, os.path.join(B, "..")); import ui
k = OW / 1280 * 2; f = ImageFont.truetype(ui.FONTS["k"], int(44 * k)); tw = f.getlength("MADE BY AI"); bw, bh = int(tw + 122 * k), int(74 * k); bd = Image.new("RGBA", (bw + int(24 * k), bh + int(24 * k)), (0, 0, 0, 0)); q = ImageDraw.Draw(bd); o0 = int(12 * k)
q.rounded_rectangle([o0 - 7 * k, o0 - 7 * k, o0 + bw + 7 * k, o0 + bh + 7 * k], 24 * k, fill=(10, 8, 32)); q.rounded_rectangle([o0, o0, o0 + bw, o0 + bh], 18 * k, fill=(255, 255, 255)); ic = ui.claude_icon(int(58 * k)); bd.alpha_composite(ic, (o0 + int(16 * k), o0 + int(8 * k))); q.text((o0 + 88 * k, o0 + bh / 2), "MADE BY AI", font=f, fill=(10, 8, 32), anchor="lm")
bd = bd.rotate(3.5, Image.BICUBIC, expand=True); bd = bd.resize((bd.width // 2, bd.height // 2), Image.LANCZOS); o = o.convert("RGBA"); o.alpha_composite(bd, (int(14 * OW / 1280), int(12 * OW / 1280))); o = o.convert("RGB"); o.save(out, quality=94); print(o.size, "ball", round(BX, 2), round(BY, 2), "hit", round(IX, 2), round(IY, 2))
