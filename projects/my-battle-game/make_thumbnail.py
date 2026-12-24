#!/usr/bin/env python3
"""Thumbnail of the cardboard battle royale video."""
import json, os, subprocess, sys
sys.argv = sys.argv[:1]
from ui import *
HERE = os.path.dirname(os.path.abspath(__file__)); J = os.path.join(HERE, "build", "thumb.json"); O = os.path.join(HERE, "build", "thumb3d.jpg")
json.dump([dict(cfg=dict(world="thumb", look="day"), frames=[dict(state=dict(shot="thumb", t=1, u=0.5), out=O)])], open(J, "w"))
subprocess.run(["node", os.path.join(HERE, "web", "still.js"), J], check=True, stderr=subprocess.DEVNULL)
img = Image.open(O).convert("RGB"); sh = Image.new("L", (W, H), 0); ImageDraw.Draw(sh).rectangle([0, 0, W, 330], fill=40); img.paste((20, 12, 60), (0, 0), sh.filter(ImageFilter.GaussianBlur(90)))
def line(text, cx, cy, size, col, rot, st=20, d_=16):
    im = text_img(text, size, col, stroke=st, depth=d_); im = im.rotate(rot, expand=True, resample=Image.BICUBIC); img.paste(im, (int(cx - im.width / 2), int(cy - im.height / 2)), im)
line("I MADE MY OWN", 960, 92, 118, WHITE, 2); line("FORTNITE", 960, 250, 262, (255, 201, 23), 2, 24, 18)
ic = Image.new("RGBA", (560, 170), (0, 0, 0, 0)); d = ImageDraw.Draw(ic); d.rounded_rectangle([0, 8, 559, 169], 60, fill=INK); d.rounded_rectangle([0, 0, 559, 158], 60, fill=WHITE); d.rounded_rectangle([12, 12, 547, 146], 50, fill=ORG); ic.alpha_composite(claude_icon(104, 0, (255, 255, 255)), (40, 27)); d.text((170, 80), "WITH AI", font=font(96, "t"), fill=WHITE, anchor="lm"); ic = ic.rotate(3, expand=True, resample=Image.BICUBIC); img.paste(ic, (680, 880), ic)
img.save(os.path.join(HERE, "..", "..", "videos", "my-battle-game-thumbnail.jpg"), quality=93)
