"""python3 tools/sheet.py out.jpg id1 id2 ... — one contact sheet of the quick previews (6 stills per shot)"""
import os, sys
from PIL import Image, ImageDraw
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "build", "quick"); ids = sys.argv[2:]; w, h = 400, 225
im = Image.new("RGB", (6 * w, len(ids) * h)); d = ImageDraw.Draw(im)
for r, s in enumerate(ids):
    for c in range(6):
        p = os.path.join(D, f"{s}_{c}.jpg")
        if os.path.exists(p): im.paste(Image.open(p).resize((w, h), Image.LANCZOS), (c * w, r * h))
    d.text((6, r * h + 4), s, fill=(255, 0, 0))
im.save(sys.argv[1], quality=85)
