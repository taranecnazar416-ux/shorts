#!/usr/bin/env python3
"""YouTube thumbnail (1280x720) for the 'seas' longform video: before/after split,
blue sea on the left, dry seabed with stranded ships on the right, shocked hero, big title.

Usage: python thumb_seas.py out.png"""
import os, sys
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from art import CW, CH, font, FONT_BLACK, OUT
from render import plate

out = sys.argv[1]
full = plate({"scene": "coast", "lvl": "1", "gulls": "1", "nochar": "1"})
dry = plate({"scene": "coast", "lvl": "0.0", "ships": "4", "fish": "1", "salt": "1", "x": "0.36", "s": "1.5",
             "expr": "shocked", "pose": "arms"})
W, H = 1280, 720
# crop 16:9 windows from the 2112x1188 plates
def crop(im, cx):
    w = CH * 16 // 9
    x0 = max(0, min(CW - w, int(cx - w / 2)))
    return im.crop((x0, 0, x0 + w, CH)).resize((W, H), Image.LANCZOS)
a, b = crop(full, CW / 2), crop(dry, CW * 0.45)
# diagonal split: sea on the left, dry seabed on the right
mask = Image.new("L", (W, H), 0)
ImageDraw.Draw(mask).polygon([(470, 0), (W, 0), (W, H), (330, H)], fill=255)
img = Image.composite(b, a, mask)
d = ImageDraw.Draw(img)
d.line([(470, 0), (330, H)], fill=(255, 255, 255), width=12)
d.line([(470, 0), (330, H)], fill=OUT, width=4)

def label(x, y, s, size, fill, stroke=10, anchor="mm"):
    f = font(size, FONT_BLACK)
    # soft shadow
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((x + 6, y + 8), s, font=f, fill=(0, 0, 0, 150), anchor=anchor, stroke_width=stroke,
                            stroke_fill=(0, 0, 0, 150))
    img.paste(sh.filter(ImageFilter.GaussianBlur(6)), (0, 0), sh.filter(ImageFilter.GaussianBlur(6)))
    ImageDraw.Draw(img).text((x, y), s, font=f, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=OUT)

size = 160
while font(size, FONT_BLACK).getlength("МОРЕ ВЫСОХЛО") > W - 90: size -= 4
label(W // 2, 105, "МОРЕ ВЫСОХЛО", size, (255, 255, 255), stroke=14)
label(170, 650, "ДЕНЬ 1", 72, (255, 255, 255))
label(1110, 650, "ГОД 5", 72, (255, 214, 64))
img.convert("RGB").save(out, quality=92)
print(out, img.size)
