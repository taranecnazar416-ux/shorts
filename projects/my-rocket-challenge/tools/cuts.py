"""Pictures around every cut of the rendered parts: 4 frames per cut (before, during, during, after).  python tools/cuts.py 3,4,5 <out prefix> [per sheet]"""
import os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw
sys.argv0 = sys.argv[1:]; H_ = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); sys.path.insert(0, H_); os.chdir(H_); ns = [int(x) for x in sys.argv0[0].split(",")]; pre = sys.argv0[1]; per = int(sys.argv0[2]) if len(sys.argv0) > 2 else 40
import make_video as mv
w, h = 320, 180; tiles = []
for n in ns:
    p = os.path.join(mv.PARTS, f"{n}.mp4"); want = {}
    for j, s in enumerate(mv.SC[n]):
        if j == 0: continue
        f0 = mv.fr(s.t0); kind = s.cut or mv.CUTS[(j + n * 3) % len(mv.CUTS)]
        for q, df in enumerate((-1, 2, 5, 9)): want[f0 + df] = (j, q, kind, s.t0)
    raw = subprocess.Popen(["ffmpeg", "-v", "error", "-i", p, "-vf", f"scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE); i = 0; got = {}
    while True:
        b = raw.stdout.read(w * h * 3)
        if len(b) < w * h * 3: break
        if i in want: got[i] = Image.frombytes("RGB", (w, h), b)
        i += 1
    for f in sorted(want):
        if f in got: im = got[f]; j, q, kind, t0 = want[f]; ImageDraw.Draw(im).text((4, 4), f"p{n} #{j} {kind} {t0:.1f}" if q == 0 else "", fill=(255, 255, 0), stroke_width=1, stroke_fill=(0, 0, 0)); tiles.append(im)
cols = 8
for k in range(0, len(tiles), per):
    T = tiles[k:k + per]; r = -(-len(T) // cols); sh = Image.new("RGB", (cols * w, r * h))
    for i, im in enumerate(T): sh.paste(im, (i % cols * w, i // cols * h))
    o = f"{pre}_{k // per}.jpg"; sh.save(o, quality=82); print(o, len(T))
