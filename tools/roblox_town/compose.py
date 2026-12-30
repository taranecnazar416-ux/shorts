"""Frames + mix -> final Short: upscale, fire glow, word-by-word captions, counter, flashes.
Usage: python compose.py AUDIODIR FRAMEDIR OUT.mp4 [--test f1,f2,.. OUTDIR]"""
import json, math, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__)); FONT = os.path.join(HERE, "..", "assets", "InterDisplay-Black.otf")
ad, fd, out = sys.argv[1:4]; TM = json.load(open(f"{ad}/timing.json")); RF = json.load(open(f"{ad}/timing_ref.json")) if os.path.exists(f"{ad}/timing_ref.json") else TM; LN = {l["id"]: l for l in RF["lines"]}; w = lambda l, i: LN[l]["words"][i][0]
F = lambda s: ImageFont.truetype(FONT, int(s))
COL = {"kid1": (255, 120, 205), "nooo": (90, 205, 255), "house": (255, 92, 70)}
HOT = {"burns": (255, 120, 30), "down!": (255, 120, 30), "like": (70, 170, 255), "like?": (70, 170, 255), "like.": (70, 170, 255), "likes?": (70, 170, 255), "subscribe,": (255, 60, 60), "SPACE!": (190, 130, 255), "fireproof!": (80, 235, 120), "NOT": (255, 60, 60), "steel.": (190, 215, 240)}
# caption chunks: up to 3 words / ~15 letters, broken at punctuation
CH = []
for l in TM["lines"]:
    cur = []
    for i, x in enumerate(l["words"]):
        cur.append(x); nx = l["words"][i + 1] if i + 1 < len(l["words"]) else None
        if nx is None or x[2][-1] in ".,!?" or len(cur) >= 3 or len(" ".join(c[2] for c in cur) + nx[2]) > 15: CH.append([l["id"], cur]); cur = []
for i, c in enumerate(CH):
    end = c[1][-1][1] + .22; c += [c[1][0][0] - .03, min(end, CH[i + 1][1][0][0] - .03) if i + 1 < len(CH) else TM["duration"]]
hits = [w("hook", 9) - .1, w("elem", 2), w("middle", 2), w("middle", 2) + .42, w("sub", 3) + .1, w("one", 3) + .24 + .83]
COUNT = [(0, 5), (hits[0], 4), (hits[1], 3), (hits[2], 2), (w("space", 6) - .08, 1), (w("steel", 11), 2), (hits[5], 1)]
def txt(img, s, xy, size, fill, stroke, anchor="mm", sf=(0, 0, 0)):
    ImageDraw.Draw(img).text(xy, s, font=F(size), fill=fill, stroke_width=stroke, stroke_fill=sf, anchor=anchor)
def caption(img, t):
    for lid, ws, a, b in CH:
        if not a <= t < b: continue
        u = min(1, (t - a) / .11); sc = 1 + .22 * math.sin(math.pi * u) * (1 - u) + (-.25 * (1 - u)); base = 118; toks = [x[2].strip(".,").upper() for x in ws]; f = F(base); sp = base * .36
        wid = sum(f.getlength(k) for k in toks) + sp * (len(toks) - 1); base *= min(1, 930 / wid) * sc; f = F(base); sp = base * .36; ww = [f.getlength(k) for k in toks]; x = W / 2 - (sum(ww) + sp * (len(ww) - 1)) / 2; y = 1400
        if lid == "nooo": y += 9 * math.sin(t * 70); x += 9 * math.sin(t * 57)
        lay = [(k, x0, t >= q[0] - .03, q, l) for k, x0, q, l in zip(toks, np.cumsum([x] + [l + sp for l in ww[:-1]]), ws, ww)]
        act = max([i for i, v in enumerate(lay) if v[2]] or [0])
        for i, (k, x0, _, q, l) in enumerate(lay): txt(img, k, (x0 + 5, y + 9), base, (0, 0, 0), 17, "lm")
        for i, (k, x0, _, q, l) in enumerate(lay):
            c = HOT.get(q[2]) or COL.get(lid) or ((255, 226, 40) if i == act else (255, 255, 255)); s2 = base * (1.07 if i == act else 1); txt(img, k, (x0 - (s2 / base - 1) * l / 2, y), s2, c, 13, "lm")
        return
def hud(img, t):
    c0, n = [c for c in COUNT if c[0] <= t][-1]; q = t - c0 if c0 else 9; up = c0 == COUNT[5][0]; p = math.exp(-q * 5); x, y = W / 2 + 14 * p * math.sin(q * 60), 225
    s = Image.new("RGBA", (W, 200)); d = ImageDraw.Draw(s); ww = 660; d.rounded_rectangle([W / 2 - ww / 2 + (x - W / 2), 40, W / 2 + ww / 2 + (x - W / 2), 160], 34, fill=(18, 20, 30, 215), outline=(255, 255, 255, 255), width=6); img.paste(s, (0, y - 100), s)
    txt(img, "SCHOOLS LEFT", (x - ww / 2 + 36, y), 58, (255, 255, 255), 0, "lm"); txt(img, str(n), (x + ww / 2 - 66, y), 92 * (1 + .75 * p), ((80, 235, 120) if up else (255, 70, 50)) if q < 1.2 else (255, 226, 40), 9)
def arrow(img, t):
    a = w("thumb", 7)
    if t < a: return
    q = t - a; dx = 26 * math.sin(q * 13); s = min(1, q / .12); cx, cy = 800 + dx, 985; P = [(-190, -34), (-10, -34), (-10, -92), (120, 0), (-10, 92), (-10, 34), (-190, 34)]
    d = ImageDraw.Draw(img); pts = [(cx + x * s, cy + y * s) for x, y in P]; d.polygon(pts, fill=(255, 40, 40)); d.line(pts + pts[:2], fill=(255, 255, 255), width=11, joint="curve")
yy, xx = np.mgrid[0:H, 0:W]; VIG = (1 - .2 * np.clip(((xx / W - .5) ** 2 * 1.7 + (yy / H - .5) ** 2) * 2 - .25, 0, 1))[..., None].astype(np.float32)
def frame(i):
    t = i / FPS; src = Image.open(f"{fd}/f{i:05d}.png").convert("RGB"); a = np.asarray(src, np.float32) / 255
    fire = np.clip((a[..., 0] - .86) * 7, 0, 1) * np.clip((.42 - a[..., 2]) * 4, 0, 1) * np.clip((a[..., 1] - .12) * 5, 0, 1)
    g = Image.fromarray((np.clip(a * fire[..., None], 0, 1) * 255).astype(np.uint8)).resize((270, 480), Image.BOX); g = np.asarray(Image.blend(g.filter(ImageFilter.GaussianBlur(4)), g.filter(ImageFilter.GaussianBlur(17)), .55).resize((W, H), Image.BICUBIC), np.float32) / 255
    b = np.asarray(src.resize((W, H), Image.LANCZOS).filter(ImageFilter.UnsharpMask(2, 70, 2)), np.float32) / 255
    b = 1 - (1 - b) * (1 - np.clip(g * .85, 0, 1)); b *= VIG
    for h in hits:
        if 0 <= t - h < .13: b = b + (1 - b) * (.62 * (1 - (t - h) / .13))
    im = Image.fromarray((np.clip(b, 0, 1) * 255).astype(np.uint8)); hud(im, t); arrow(im, t); caption(im, t); return im
if "--test" in sys.argv:
    k = sys.argv.index("--test"); os.makedirs(sys.argv[k + 2], exist_ok=True)
    for i in map(int, sys.argv[k + 1].split(",")): frame(i).save(f"{sys.argv[k + 2]}/f{i:05d}.png")
    sys.exit()
n = int(TM["duration"] * FPS); miss = [i for i in range(n) if not os.path.exists(f"{fd}/f{i:05d}.png")]; assert not miss, f"missing frames {miss[:9]}"
p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", f"{ad}/mix.wav", "-map", "0:v", "-map", "1:a", "-af", "loudnorm=I=-14:TP=-2:LRA=9,aresample=48000,alimiter=limit=0.8:level=false",
                      "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-maxrate", "7M", "-bufsize", "14M", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-t", str(n / FPS), "-movflags", "+faststart", out], stdin=subprocess.PIPE)
with ThreadPoolExecutor(4) as ex:
    for s in range(0, n, 32):
        for im in ex.map(frame, range(s, min(n, s + 32))): p.stdin.write(im.tobytes())
p.stdin.close(); assert p.wait() == 0; print("done", out, n / FPS)
