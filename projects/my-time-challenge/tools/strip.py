"""strip.py out.jpg fps id1 id2 ... — film strip of whole clips with the second written on every picture"""
import subprocess, sys, os
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image, ImageDraw, ImageFont
H_ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "build", "clips"); out, fps, ids = sys.argv[1], float(sys.argv[2]), sys.argv[3:]; w, h, per = 240, 135, int(os.environ.get("PER", 10)); f = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Bold.otf", 17)
def job(i):
    p = i if os.path.exists(i) else os.path.join(H_, i + ".mp4"); r = subprocess.run(["ffmpeg", "-v", "error", "-threads", "1", "-i", p, "-vf", f"fps={fps},scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout; return [Image.frombytes("RGB", (w, h), r[k:k + w * h * 3]) for k in range(0, len(r) - w * h * 3 + 1, w * h * 3)]
with ThreadPoolExecutor(3) as ex: L = list(ex.map(job, ids))
rows = []
for i, fr in zip(ids, L):
    for k in range(0, len(fr), per): rows.append((i if k == 0 else "", k, fr[k:k + per]))
im = Image.new("RGB", (w * per, h * len(rows)), (20, 20, 30)); d = ImageDraw.Draw(im)
for y, (i, k, fr) in enumerate(rows):
    for x, q in enumerate(fr): im.paste(q, (x * w, y * h)); d.text((x * w + 4, y * h + 2), f"{(k + x) / fps:.1f}", font=f, fill=(255, 255, 0), stroke_width=2, stroke_fill=(0, 0, 0))
    if i: d.text((4, y * h + 112), os.path.basename(i), font=f, fill=(255, 90, 90), stroke_width=2, stroke_fill=(0, 0, 0))
im.save(out, quality=84); print(im.size)
