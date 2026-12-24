#!/usr/bin/env python3
"""Part 3 thumbnail (1280x720): the two legends jump out of the phone."""
import json, os, subprocess, sys
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter
from scipy.ndimage import binary_fill_holes, label
from shots3 import *
from phone import *
from ui import *
T = os.path.join(os.path.dirname(os.path.abspath(__file__)), "build", "thumb"); W, H = 1920, 1080
if "--no3d" not in sys.argv:
    J = []
    for who, act, h, dr, c0, f in ((0, "crossed", 1.12, .12, 1.0, 30), (1, "crossed", 1.45, -.12, 1.3, 30)):
        c = cam([52.5, h, 42.7], [52.5, h, 40], f)
        for x, a in (("a", [[who, 52.5, 40, PI / 2 + dr, 0, 0, act, .1, 1]]), ("b", [])): J.append(dict(state=st(1, c, a, ex=1.6, hype=0), out=f"{T}/c{who}{x}.png"))
    bg = strike(1.22, view="low", start=(86, 38), goal=(36.9, 1.9), curve=1.5, arc=1.2, fl=.9, lights=1); bg["a"] = bg["a"][1:]; bg["ex"] = 1.2
    json.dump([dict(cfg=dict(style="night", cast=LEG, size=[1400, 1400]), frames=J), dict(cfg=dict(style="night", cast=LEG, size=[1560, 720]), frames=[dict(state=bg, out=f"{T}/bg.png")])], open(f"{T}/j.json", "w"))
    subprocess.run(["node", "still.js", f"{T}/j.json"], cwd="web", check=True, stderr=subprocess.DEVNULL)


from photos import fill_holes


def cut(who):
    a, b = (np.asarray(Image.open(f"{T}/c{who}{x}.png").convert("RGB")).astype(int) for x in "ab"); m = np.abs(a - b).max(2) > 16
    m = np.asarray(Image.fromarray(m.astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(9))) > 0; m = binary_fill_holes(m); l, n = label(m); m = l == 1 + np.argmax(np.bincount(l.ravel())[1:])
    m = Image.fromarray(m.astype(np.uint8) * 255).filter(ImageFilter.MinFilter(11)).filter(ImageFilter.GaussianBlur(1.6)); im = Image.fromarray(fill_holes(a, b).astype(np.uint8)); im = ImageEnhance.Contrast(ImageEnhance.Color(im).enhance(1.15)).enhance(1.06).convert("RGBA"); im.putalpha(m); return im.crop(im.getbbox())


def glow(img, im, x, y, col, r=26):
    """Coloured outline + shadow, then the figure (x = centre, y = bottom)."""
    l = Image.new("RGBA", (W, H), (0, 0, 0, 0)); l.paste(im, (int(x - im.width / 2), int(y - im.height)), im); a = l.getchannel("A")
    img.paste((2, 4, 16), (0, 0), ImageChops.offset(a, 16, 18).filter(ImageFilter.GaussianBlur(26)).point(lambda v: int(v * .7))); img.paste(col, (0, 0), a.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(r)).point(lambda v: min(255, int(v * 1.5)))); img.paste(WHITE, (0, 0), a.filter(ImageFilter.MaxFilter(13)).filter(ImageFilter.GaussianBlur(1.5))); img.paste(l, (0, 0), l)


def tag(s, size, bg, fg, icon=False):
    f = font(size, "t"); w = int(f.getlength(s)); h = int(size * 1.5); ic = int(size * 1.25) if icon else 0; im = Image.new("RGBA", (w + size + ic, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.rounded_rectangle([0, 0, im.width - 1, h - 1], size // 3, fill=bg + (255,), outline=INK + (255,), width=max(5, size // 14))
    if icon: c = claude_icon(int(size * 1.05)); im.paste(c, (int(size * .4), (h - c.height) // 2), c)
    d.text((size // 2 + ic, h / 2), s, font=f, fill=fg, anchor="lm"); return im


# background: blue against red, light rays
yy, xx = np.mgrid[0:H, 0:W]; s = 1 / (1 + np.exp(-(xx - W / 2 + (yy - H / 2) * .25) / 40)); base = np.array([20, 92, 226]) * (1 - s)[..., None] + np.array([220, 26, 44]) * s[..., None]; r = np.hypot((xx - W / 2) / W, (yy - H * .45) / H); an = np.arctan2(yy - H * .5, xx - W / 2)
base = base * (1.25 - 1.0 * r)[..., None] * (1 + .10 * np.sign(np.sin(an * 14)))[..., None] + 120 * np.exp(-(r / .16) ** 2)[..., None]; img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2))
scr = ImageEnhance.Brightness(Image.open(f"{T}/bg.png").convert("RGB")).enhance(1.25); controls(scr, 0, (.8, -.3), ("SHOOT",)); phone(img, scr, W / 2, 545, .93, 8, 0, -5)
t, v = cut(0), cut(1); t = t.resize((int(t.width * 960 / t.height), 960), Image.LANCZOS); v = v.resize((int(v.width * 1050 / v.height), 1050), Image.LANCZOS)
glow(img, t, 390, 1100, (60, 190, 255)); glow(img, v, 1530, 1110, (255, 120, 60))
sh = Image.new("L", (1, H)); [sh.putpixel((0, y), int(max(0, (y - 700) / 380) * 190)) for y in range(H)]; img.paste((6, 8, 30), (0, 0), sh.resize((W, H)))


def put(im, x, y, rot=0):
    im = im.rotate(rot, Image.BICUBIC, expand=True); l = Image.new("L", (W, H), 0); l.paste(im.getchannel("A"), (int(x - im.width / 2), int(y - im.height / 2))); img.paste((3, 5, 18), (0, 0), ImageChops.offset(l, 8, 14).filter(ImageFilter.GaussianBlur(20)).point(lambda q: int(q * .75))); img.paste(im, (int(x - im.width / 2), int(y - im.height / 2)), im)


put(text_img("VS", 250, WHITE, stroke=22, depth=18), W / 2, 330, 4)
put(text_img("FC 27 MOBILE", 235, GOLD, stroke=24, depth=22), W / 2, 905, 2)
put(tag("PART 3", 118, RED, WHITE), W / 2, 110, -2); put(tag("BY AI", 70, WHITE, INK, True), 1735, 85, -3)
img.resize((1280, 720), Image.LANCZOS).save("../../videos/my-football-game-part3-thumbnail.jpg", quality=93)
