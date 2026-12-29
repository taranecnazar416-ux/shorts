#!/usr/bin/env python3
"""YouTube thumbnail (1280x720) from a 3D render: hero player + big text + Claude mark + DAY 1 inset.
Usage: .venv/bin/python projects/my-football-game/make_thumbnail.py hero.png day1.png out.jpg"""
import sys, os
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter
sys.argv += [] ; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from make_video import font, claude_icon, YEL, RED, ORG, WHITE

hero, day1, out = sys.argv[1:4]
W, H = 1920, 1080
img = Image.open(hero).convert("RGB").resize((W, H))
img = ImageEnhance.Color(img).enhance(1.25)
img = ImageEnhance.Contrast(img).enhance(1.08)
# darken the left side for text
sh = Image.new("L", (W, H))
ImageDraw.Draw(sh).rectangle([0, 0, W, H], fill=0)
for x in range(W):
    a = int(max(0, 1 - x / 1150) ** 1.4 * 200)
    ImageDraw.Draw(sh).line([x, 0, x, H], fill=a)
img = Image.composite(Image.new("RGB", (W, H), (5, 8, 20)), img, sh)
d = ImageDraw.Draw(img)

def txt(s, x, y, size, fill, stroke=14, rot=0):
    f = font(size)
    l, t, r, b = d.textbbox((0, 0), s, font=f, stroke_width=stroke)
    im = Image.new("RGBA", (r - l + 20, b - t + 20), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((10 - l, 10 - t), s, font=f, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))
    if rot:
        im = im.rotate(rot, Image.BICUBIC, expand=True)
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); sh.putalpha(im.getchannel("A").filter(ImageFilter.GaussianBlur(10)).point(lambda v: v * 0.7))
    img.paste(Image.new("RGB", im.size, (0, 0, 0)), (x + 10, y + 14), sh.getchannel("A"))
    img.paste(im, (x, y), im)
    return im.size

txt("I MADE MY OWN", 70, 110, 120, WHITE, 12, 2)
txt("FC 27", 55, 250, 360, YEL, 22, 2)
# "WITH AI" pill with the Claude mark
f = font(110)
pw = int(f.getlength("WITH AI")) + 230
pill = Image.new("RGBA", (pw, 170), (0, 0, 0, 0))
pd = ImageDraw.Draw(pill)
pd.rounded_rectangle([0, 0, pw - 1, 169], 40, fill=(255, 255, 255, 255), outline=(0, 0, 0, 255), width=8)
ic = claude_icon(130, 8)
pill.alpha_composite(ic, (30, 20))
pd.text((180, 88), "WITH AI", font=f, fill=(20, 20, 20), anchor="lm")
pill = pill.rotate(2, Image.BICUBIC, expand=True)
img.paste(pill, (80, 700), pill)
# DAY 1 inset with arrow to the player
inset = Image.open(day1).convert("RGB").resize((420, 236))
fr = Image.new("RGB", (436, 252), WHITE); fr.paste(inset, (8, 8))
fr = fr.rotate(-4, Image.BICUBIC, expand=True, fillcolor=(0, 0, 0))
mask = Image.new("L", (436, 252), 255).rotate(-4, Image.BICUBIC, expand=True)
img.paste(fr, (W - 520, H - 330), mask)
d = ImageDraw.Draw(img)
d.rounded_rectangle([W - 470, H - 395, W - 250, H - 325], 16, fill=RED)
d.text((W - 360, H - 360), "DAY 1", font=font(52), fill=WHITE, anchor="mm")
img.resize((1280, 720), Image.LANCZOS).save(out, quality=93)
print(out)
