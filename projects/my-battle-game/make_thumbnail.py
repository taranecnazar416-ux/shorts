#!/usr/bin/env python3
"""Thumbnail of the cardboard battle royale video."""
import json, os, subprocess, sys
sys.argv = sys.argv[:1]
from ui import *
HERE = os.path.dirname(os.path.abspath(__file__)); J = os.path.join(HERE, "build", "thumb.json"); O = os.path.join(HERE, "build", "thumb3d.jpg")
json.dump([dict(cfg=dict(world="thumb", look="day"), frames=[dict(state=dict(shot="thumb", t=1, u=0.5), out=O)])], open(J, "w"))
subprocess.run(["node", os.path.join(HERE, "web", "still.js"), J], check=True, stderr=subprocess.DEVNULL)
from PIL import ImageEnhance
img = ImageEnhance.Contrast(ImageEnhance.Color(Image.open(O).convert("RGB")).enhance(1.16)).enhance(1.07); NAVY = (20, 26, 72)
sh = Image.new("L", (W, H), 0); ImageDraw.Draw(sh).ellipse([-300, -330, 1250, 300], fill=60); img.paste((14, 40, 150), (0, 0), sh.filter(ImageFilter.GaussianBlur(70)))
def put_(im, x, y, rot=0):
    im = im.rotate(rot, expand=True, resample=Image.BICUBIC); img.paste(im, (int(x - im.width / 2), int(y - im.height / 2)), im)
def line(text, cx, cy, size, col, rot=0, st=16, d_=14):
    put_(text_img(text, size, col, stroke=st, depth=d_, sfill=NAVY), cx, cy, rot)
def panel_(src, title, w, h, box, col):
    """Picture card with a white frame and a title tab."""
    k = 2; im = Image.new("RGBA", (w * k, (h + 14) * k), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.rounded_rectangle([0, 14 * k, w * k - 1, (h + 14) * k - 1], 30 * k, fill=NAVY + (190,)); d.rounded_rectangle([0, 0, w * k - 1, h * k - 1], 30 * k, fill=WHITE)
    p = Image.open(src).convert("RGB").resize((1920, 1080)).crop(box).resize(((w - 20) * k, (h - 20) * k), Image.LANCZOS); m = Image.new("L", p.size, 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, p.width - 1, p.height - 1], 22 * k, fill=255); im.paste(p, (10 * k, 10 * k), m)
    f = font(50 * k, "t"); tw = f.getlength(title) + 56 * k; d.rounded_rectangle([10 * k, 10 * k, 10 * k + tw, 84 * k], 22 * k, fill=col); d.text((38 * k, 48 * k), title, font=f, fill=WHITE, anchor="lm"); return im.resize((w, h + 14), Image.LANCZOS)
line("MY OWN", 330, 92, 120, (255, 201, 23), 2); line("FORTNITE", 575, 262, 232, WHITE, 2, 20, 18)
B_ = os.path.join(HERE, "build")
put_(panel_(os.path.join(B_, "st_7_04_1.jpg"), "BUILD", 500, 300, (560, 40, 1660, 700), (47, 111, 208)), 290, 890, 3)
put_(panel_(os.path.join(B_, "st_12_06_1.jpg"), "CREATIVE", 500, 300, (420, 60, 1620, 780), (122, 77, 255)), 1620, 850, -3)
k = 2; ic = Image.new("RGBA", (520 * k, 140 * k), (0, 0, 0, 0)); d = ImageDraw.Draw(ic); d.rounded_rectangle([0, 10 * k, 520 * k - 1, 140 * k - 1], 34 * k, fill=NAVY); d.rounded_rectangle([0, 0, 520 * k - 1, 130 * k], 34 * k, fill=WHITE); d.rounded_rectangle([9 * k, 9 * k, 511 * k, 121 * k], 26 * k, fill=ORG); ic.alpha_composite(claude_icon(84 * k, 0, (255, 255, 255)), (34 * k, 23 * k)); d.text((140 * k, 66 * k), "MADE BY AI", font=font(64 * k, "t"), fill=WHITE, anchor="lm"); put_(ic.resize((520, 140), Image.LANCZOS), 960, 985, 0)
img.save(os.path.join(HERE, "..", "..", "videos", "my-battle-game-thumbnail.jpg"), quality=93)
