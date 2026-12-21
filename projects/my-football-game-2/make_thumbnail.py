#!/usr/bin/env python3
"""Part 2 thumbnail (1280x720): old player vs new player. Run thumb3d.py first."""
import os, sys
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from ui import text_img, claude_icon, font, INK, WHITE, GOLD, RED
T = os.path.join(HERE, "build", "thumb"); W, H = 1920, 1080


def place(img, im, cx, cy, rot=0, sh=24):
    im = im.rotate(rot, Image.BICUBIC, expand=True); l = Image.new("RGBA", (W, H), (0, 0, 0, 0)); l.paste(im, (int(cx - im.width / 2), int(cy - im.height / 2)), im)
    img = Image.composite(Image.new("RGB", (W, H), (4, 6, 18)), img, ImageChops.offset(l.getchannel("A"), 10, 16).filter(ImageFilter.GaussianBlur(sh)).point(lambda v: int(v * .75)))
    img.paste(l, (0, 0), l); return img


def shine(im, top=(255, 244, 120), bot=(255, 158, 20)):
    px = np.asarray(im).astype(float); f = np.abs(px[..., :3] - np.array(GOLD)).sum(2) < 60; ys = np.where(f.any(1))[0]
    v = np.clip((np.arange(px.shape[0]) - ys[0]) / (ys[-1] - ys[0]), 0, 1)[:, None]; g = np.array(top) * (1 - v) + np.array(bot) * v
    px[..., :3] = np.where(f[..., None], g[:, None, :], px[..., :3]); return Image.fromarray(px.astype(np.uint8), "RGBA")


def tag(s, size, bg, fg, icon=False):
    f = font(size, "t"); w = int(f.getlength(s)); h = int(size * 1.5); ic = int(size * 1.25) if icon else 0
    im = Image.new("RGBA", (w + size + ic, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.rounded_rectangle([0, 0, im.width - 1, h - 1], size // 3, fill=bg + (255,), outline=INK + (255,), width=max(5, size // 14))
    if icon: c = claude_icon(int(size * 1.05)); im.paste(c, (int(size * .4), (h - c.height) // 2), c)
    d.text((size // 2 + ic, h / 2), s, font=f, fill=fg, anchor="lm"); return im


new = Image.open(f"{T}/n2.jpg").convert("RGB")
new = ImageEnhance.Contrast(ImageEnhance.Color(ImageEnhance.Brightness(new).enhance(1.12)).enhance(1.12)).enhance(1.06)
z = 1.12; new = new.resize((int(W * z), int(H * z)), Image.LANCZOS); new = new.crop((90, 100, 90 + W, 100 + H))
old = Image.open(f"{T}/o0.3.jpg").convert("RGB"); w = 800; x0, y0 = 720, 15
old = old.crop((x0, y0, x0 + 470, y0 + int(470 * H / w))).resize((w, H), Image.LANCZOS).filter(ImageFilter.UnsharpMask(3, 60, 2))
old = ImageEnhance.Brightness(ImageEnhance.Color(old).enhance(.55)).enhance(.92)
img = new.copy(); m = Image.new("L", (W, H)); a, b = 800, 640
ImageDraw.Draw(m).polygon([(0, 0), (a, 0), (b, H), (0, H)], fill=255); o = Image.new("RGB", (W, H)); o.paste(old, (0, 0)); img = Image.composite(o, img, m)
gl = Image.new("L", (W, H)); ImageDraw.Draw(gl).line([(a, -20), (b, H + 20)], fill=255, width=60)
img = Image.composite(Image.new("RGB", (W, H), (255, 200, 60)), img, gl.filter(ImageFilter.GaussianBlur(30)).point(lambda v: int(v * .9)))
ImageDraw.Draw(img).line([(a, -20), (b, H + 20)], fill=WHITE, width=20)
sh = Image.new("L", (W, H)); d = ImageDraw.Draw(sh)
for y in range(H): d.line([0, y, W, y], fill=int(max(0, (y - 640) / 440) * 170))
img = Image.composite(Image.new("RGB", (W, H), (6, 10, 34)), img, sh)
img = place(img, tag("PART 1", 72, WHITE, INK), 180, 90, 3)
img = place(img, shine(text_img("FC 27", 370, GOLD, stroke=26, depth=24)), 660, 885, 3)
img = place(img, tag("PART 2", 150, RED, WHITE), 1560, 925, 3)
img = place(img, tag("BY AI", 84, WHITE, INK, True), 1710, 105, -3)
img.resize((1280, 720), Image.LANCZOS).save(os.path.join(HERE, "..", "..", "videos", "my-football-game-part2-thumbnail.jpg"), quality=93)
