#!/usr/bin/env python3
"""sheet.py 1 [cols] [width] : puts all preview pictures of a part on one sheet -> build/sheet_1.jpg"""
import glob, os, sys
from PIL import Image, ImageDraw
B = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "build"); n = sys.argv[1]; c = int(sys.argv[2]) if len(sys.argv) > 2 else 5; w = int(sys.argv[3]) if len(sys.argv) > 3 else 384; f = sorted(glob.glob(f"{B}/prev_{n}_*.jpg")); lo = int(sys.argv[4]) if len(sys.argv) > 4 else 0; hi = int(sys.argv[5]) if len(sys.argv) > 5 else 10 ** 9; f = [x for x in f if lo <= int(x[-8:-4]) <= hi]; h = w * 9 // 16; im = Image.new("RGB", (c * w, -(-len(f) // c) * h))
for i, p in enumerate(f):
    q = Image.open(p).resize((w, h), Image.LANCZOS); ImageDraw.Draw(q).text((4, 2), f"{int(p[-8:-4]) / 30:.2f}", fill=(255, 255, 0), stroke_width=2, stroke_fill=(0, 0, 0)); im.paste(q, ((i % c) * w, (i // c) * h))
im.save(f"{B}/sheet_{n}.jpg", quality=86); print(len(f), im.size)
