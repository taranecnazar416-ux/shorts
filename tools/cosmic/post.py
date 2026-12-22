"""python post.py FRAMES_DIR SONG OUT.mp4 : beat punches, whip cuts, flashes, grade, 1080x1920"""
import sys, subprocess, math, os
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image, ImageFilter
D, SONG, OUT = sys.argv[1:4]
F0, F1 = map(int, sys.argv[4].split('-')) if len(sys.argv) > 4 else (0, 819)   # optional frame range for previews
W, H, FPS, N = 1080, 1920, 30, 819
B0, B = .79, .6122
CUTS = [124, 222, 316, 391, 463, 481, 499, 518, 529, 612, 685, 758]
# frames whose motion blur straddles a cut inside shot F -> use the clean neighbour
SWAP = {480: 479, 481: 482, 498: 497, 499: 500, 517: 516, 518: 519}
DROPS = (13.03, 22.83)
gy, gx = np.mgrid[0:H, 0:W].astype(np.float32)
vig = 1 - .38 * np.clip(((gx / W - .5) ** 2 * 1.5 + (gy / H - .5) ** 2) * 1.6, 0, 1)[..., None]
grain = np.random.default_rng(0).normal(0, 1.8, (H + 64, W + 64, 1)).astype(np.float32)


def zoom(im, z, dx=0, dy=0, rot=0):
    w, h = im.size
    c, s = math.cos(rot) / z, math.sin(rot) / z
    cx, cy = w / 2, h / 2
    return im.transform(im.size, Image.AFFINE, (c, s, cx - c * (cx + dx) - s * (cy + dy), -s, c, cy + s * (cx + dx) - c * (cy + dy)), Image.BICUBIC)


def frame(i):
    t = i / FPS
    im = Image.open(os.path.join(D, 'f%04d.png' % SWAP.get(i, i))).convert('RGB').resize((W, H), Image.LANCZOS)
    im = im.filter(ImageFilter.UnsharpMask(2, 60, 2))
    b = (t + .012 - B0) / B
    k = math.exp(-9 * (b - math.floor(b)) * B) if b >= 0 and not (9.5 < t < 13 or 20.5 < t < 22.8) else 0
    q = min((t - d for d in DROPS if t >= d - .02), default=9)
    drop = math.exp(-3.2 * max(q, 0))
    # zoom punch + shake
    z = 1.035 + .03 * k + .10 * drop
    a = 5 * k + 26 * drop
    fx = zoom(im, z, a * math.sin(i * 2.7), a * math.cos(i * 3.9), .010 * drop * math.sin(i * 2.1))
    x = np.asarray(fx, np.float32)
    # radial whip around each cut
    near = min(((i - c if i >= c else c - 1 - i), c) for c in CUTS)
    if near[0] < 3:
        s = (.30, .16, .07)[near[0]]
        sm = fx.resize((W // 2, H // 2), Image.BILINEAR)
        acc = sum(np.asarray(zoom(sm, 1 + s * j / 9), np.float32) for j in range(10)) / 10
        x = np.asarray(Image.fromarray(acc.clip(0, 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32)
    # chromatic split
    c = int(round(2 + 4 * k + 14 * drop + (8 if near[0] < 2 else 0)))
    y = x.copy()
    y[:, c:, 0] = x[:, :-c, 0]; y[:, :-c, 2] = x[:, c:, 2]
    x = y
    # flashes
    fl = .10 * k + (.95 * math.exp(-11 * max(q, 0)) if q < 1 else 0)
    if near[0] == 0:
        fl = max(fl, .30)
    lum = x.mean(2, keepdims=True)
    x = lum + (x - lum) * 1.10
    x = x * vig * (1 + .10 * k)
    x = x + (np.array([255, 236, 214], np.float32) - x) * min(fl, 1) * np.array([1, .95, .9], np.float32)
    ox, oy = (i * 37) % 64, (i * 23) % 64
    x = x + grain[oy:oy + H, ox:ox + W]
    return x.clip(0, 255).astype(np.uint8).tobytes()


p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-ss', str(F0 / FPS), '-i', SONG,
                      '-map', '0:v', '-map', '1:a', '-af', 'volume=-3dB,alimiter=limit=0.89:level=false,afade=t=out:st=%.2f:d=0.18' % ((F1 - F0) / FPS - .18) + '', '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-maxrate', '20M', '-bufsize', '30M',
                      '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '256k', '-t', '%.3f' % ((F1 - F0) / FPS), '-movflags', '+faststart', OUT], stdin=subprocess.PIPE)
with ThreadPoolExecutor(4) as ex:
    for s in range(F0, F1, 16):
        for d in ex.map(frame, range(s, min(F1, s + 16))):
            p.stdin.write(d)
p.stdin.close()
sys.exit(p.wait())
