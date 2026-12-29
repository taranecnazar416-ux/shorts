#!/usr/bin/env python3
"""Real fire: five small 2D fluid simulations (hot gas rises, swirls, cools), one process each: ball, two fists, left and right side. fire.py [names] -> build/t3/fire_<name>.npz"""
import json, os, sys, time
from multiprocessing import Pool
import numpy as np
from PIL import Image
from scipy.fft import irfft2, rfft2
from scipy.ndimage import gaussian_filter, map_coordinates
T3 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "build", "t3"); L = json.load(open(os.path.join(T3, "layout.json"))); W, H = 1920, 1080


def sim(name, box, k, src, solid=None, steps=110, cool=.012, lift=.13, wind=0.0, seed=1, vmax=9, swirl=.32, turb=.34, eps=.34):
    """box = x0, y0, x1, y1 in the 1920 x 1080 picture; k = picture pixels per cell; src = list of (x, y, rx, ry, strength)."""
    t0 = time.time(); g = np.random.default_rng(seed); x0, y0, x1, y1 = box; w, h = int((x1 - x0) / k), int((y1 - y0) / k); P = 36; w += 2 * P; h += 2 * P; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); px, py = (xx - P) * k + x0, (yy - P) * k + y0
    kx = np.fft.rfftfreq(w) * 2 * np.pi; ky = np.fft.fftfreq(h)[:, None] * 2 * np.pi; k2 = kx ** 2 + ky ** 2; k2[0, 0] = 1; u, v, T = (np.zeros((h, w), np.float32) for _ in range(3)); adv = lambda f, x, y: map_coordinates(f, [y, x], order=1, mode="nearest").astype(np.float32); nz = lambda c: np.asarray(Image.fromarray(g.standard_normal((h // c + 3, w // c + 3)).astype(np.float32)).resize((w, h), Image.BICUBIC))
    S = np.maximum.reduce([np.clip((1 - np.hypot((px - a) / rx, (py - b) / ry)) * 3, 0, 1) * p for a, b, rx, ry, p in src]); free = np.ones_like(T) if solid is None else np.clip((np.hypot(px - solid[0], py - solid[1]) - solid[2]) / (2 * k) + .5, 0, 1); n0 = nz(10); n1 = nz(10); edge = np.minimum(1, np.minimum.reduce([xx, w - 1 - xx, yy, h - 1 - yy]) / P)
    for i in range(steps):
        a, b = adv(u, xx - .5 * u, yy - .5 * v), adv(v, xx - .5 * u, yy - .5 * v); x, y = xx - a, yy - b; u, v = adv(u, x, y), adv(v, x, y); T1 = adv(T, x, y); T = np.clip(T1 + .5 * (T - adv(T1, 2 * xx - x, 2 * yy - y)), 0, 1.25); T = np.maximum(gaussian_filter(T, .42) - cool - .010 * T, 0) * (.6 + .4 * edge)
        if i % 9 == 0: n0, n1 = n1, nz(10)
        m = (i % 9) / 9; flick = np.clip(.62 + .55 * (n0 * (1 - m) + n1 * m), 0, 1.15); T = np.maximum(T, S * flick)
        c = 8 if i % 2 else 16; hot = np.minimum(1, T * 2.5); u += turb * nz(c) * hot + wind * hot; v += turb * .6 * nz(c) * hot - lift * T; q = np.gradient(v, axis=1) - np.gradient(u, axis=0); gy, gx = np.gradient(np.abs(q)); n = np.hypot(gx, gy) + 1e-4; u += eps * gy / n * q; v -= eps * gx / n * q; u *= free; v *= free
        U, V = rfft2(u), rfft2(v); d = (kx * U + ky * V) / k2; u = irfft2(U - kx * d, s=(h, w)).astype(np.float32) * .992; v = irfft2(V - ky * d, s=(h, w)).astype(np.float32) * .996; sp = np.maximum(1, np.hypot(u, v) / vmax); u /= sp; v /= sp
    np.savez(os.path.join(T3, f"fire_{name}.npz"), T=T[P:-P, P:-P], box=np.array(box, float)); return name, T.shape, round(time.time() - t0, 1)


bx, by, br = L["ball"][0] * W, L["ball"][1] * H, L["ball_r"] * W; (ax, ay), (cx, cy) = [(p[0] * W, p[1] * H) for p in L["fists"]]; fr = .036 * W
JOBS = dict(
    fist0=dict(box=(ax - 230, ay - 470, ax + 250, ay + 130), k=1.7, src=[(ax, ay - 6, fr * 1.45, fr * 1.3, 1.0)], cool=.0072, lift=.13, turb=.42, wind=.004, steps=120, seed=21),
    fist1=dict(box=(cx - 250, cy - 470, cx + 230, cy + 130), k=1.7, src=[(cx, cy - 6, fr * 1.45, fr * 1.3, 1.0)], cool=.0072, lift=.13, turb=.42, wind=-.004, steps=120, seed=52),
    ball=dict(box=(bx - 330, by - 480, bx + 330, by + 200), k=1.9, src=[(bx, by, br * 1.55, br * 1.55, 1.15)], solid=(bx, by, br * .96), cool=.0072, lift=.19, turb=.42, seed=30),
    left=dict(box=(-60, 300, 640, 1110), k=2.4, src=[(40, 1090, 190, 70, 1.1), (260, 1100, 150, 60, 1.0), (470, 1000, 120, 50, .9)], cool=.0062, lift=.13, steps=150, seed=11, wind=.004),
    right=dict(box=(1280, 300, 1980, 1110), k=2.4, src=[(1880, 1090, 190, 70, 1.1), (1660, 1100, 150, 60, 1.0), (1450, 1000, 120, 50, .9)], cool=.0062, lift=.13, steps=150, seed=17, wind=-.004))
if __name__ == "__main__":
    names = sys.argv[1:] or list(JOBS); t = time.time()
    with Pool(4) as p: print([r.get() for r in [p.apply_async(sim, (n,), JOBS[n]) for n in names]], round(time.time() - t, 1), "s")
