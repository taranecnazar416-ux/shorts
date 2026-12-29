"""Paints the skin/face textures (one per player look) and the shirt fold normal map. Everything is generated from noise."""
import os, sys
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, distance_transform_edt, zoom
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "..", "web", "assets"); R = 1024
d = np.load(os.path.join(HERE, "uv_head.npz")); V, F, uv = d["V"][:, [0, 2, 1]] * [1, 1, -1], d["F"], d["uv"]
# position of the body under every texel
pos = np.full((R, R, 3), np.nan); px = np.stack([uv[:, 0] * R, (1 - uv[:, 1]) * R], 1)
for t in F:
    a, b, c = px[t]; x0, y0 = np.floor(np.minimum(np.minimum(a, b), c)).astype(int); x1, y1 = np.ceil(np.maximum(np.maximum(a, b), c)).astype(int) + 1
    x0, y0 = max(0, x0), max(0, y0); X, Y = np.meshgrid(np.arange(x0, min(R, x1)) + .5, np.arange(y0, min(R, y1)) + .5)
    D = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    if abs(D) < 1e-9 or X.size == 0: continue
    w1 = ((X - a[0]) * (c[1] - a[1]) - (Y - a[1]) * (c[0] - a[0])) / D; w2 = ((b[0] - a[0]) * (Y - a[1]) - (b[1] - a[1]) * (X - a[0])) / D; w0 = 1 - w1 - w2
    m = (w0 > -.02) & (w1 > -.02) & (w2 > -.02); yy, xx = np.where(m)
    pos[y0 + yy, x0 + xx] = w0[m][:, None] * V[t[0]] + w1[m][:, None] * V[t[1]] + w2[m][:, None] * V[t[2]]
bad = np.isnan(pos[..., 0]); ii = distance_transform_edt(bad, return_distances=False, return_indices=True); pos = pos[tuple(ii)]
x, y, z = pos[..., 0], pos[..., 1], pos[..., 2]; ax = np.abs(x); head = y > 1.45
rng = np.random.default_rng(3)
def noise(s, seed=0): n = gaussian_filter(np.random.default_rng(seed).standard_normal((R, R)), s, mode="wrap"); return n / n.std()
sm = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(v) - a) / (b - a), 0, 1))
g = lambda cx, cy, sx, sy: np.exp(-((ax - cx) / sx) ** 2 - ((y - cy) / sy) ** 2)
front = sm(.05, .075, z) * head
# hairline height as a function of how far forward the point is
hl = np.interp(z, [-.06, -.03, .0, .022, .036, .05, .066, .085, .105], [1.525, 1.535, 1.565, 1.575, 1.572, 1.615, 1.640, 1.652, 1.664])
ear = (ax > .074) & (y > 1.53) & (y < 1.606) & (z > -.012) & (z < .034)
hair = sm(-.006, .010, y - hl + .0035 * noise(5, 8)) * head * ~ear
np.savez(os.path.join(HERE, "hairline.npz"), z=[-.06, -.03, .0, .022, .036, .05, .066, .085, .105], y=[1.525, 1.535, 1.565, 1.575, 1.572, 1.615, 1.640, 1.652, 1.664])
def face(i, skin, haircol, stubble, buzz, brow=1.0):
    skin, haircol = np.array(skin) / 255., np.array(haircol) / 255.; dark = 1 - skin.mean()
    c = np.ones((R, R, 3)) * skin
    c *= (1 + .022 * noise(22, i) + .020 * noise(6, i + 40) + .018 * noise(1.2, i + 80))[..., None]
    red = (.55 * g(.040, 1.548, .020, .020) + .5 * g(0, 1.553, .016, .012)) * front + .5 * ear + .30 * np.exp(-((y - .47) / .035) ** 2)
    c = c * (1 - red[..., None] * np.array([.02, .16, .16]) * (1.2 - dark))
    sock = g(.033, 1.587, .020, .013) * front; c *= 1 - .20 * sock[..., None] * np.array([.8, 1, .95])
    c *= 1 - (.30 * g(.0078, 1.5455, .005, .0028) * front)[..., None]                      # nostrils
    c *= 1 - (.16 * np.exp(-((ax - .026 - (1.545 - y) * .35) / .0035) ** 2) * sm(1.518, 1.530, y) * (1 - sm(1.541, 1.549, y)) * front)[..., None]
    # lips
    up = 1.5165 + .0066 * (1 - (ax / .027) ** 2) - .0022 * np.exp(-(ax / .004) ** 2); lo = 1.5165 - .0098 * (1 - (ax / .025) ** 2)
    lip = sm(-.0012, .0012, up - y) * sm(-.0012, .0012, y - lo) * (ax < .026) * front; lc = skin * np.array([.86, .60, .60]) if dark < .55 else skin * np.array([.92, .72, .74])
    c = c * (1 - .8 * lip[..., None]) + lc * .8 * lip[..., None]; seam = np.exp(-((y - 1.5165) / .0013) ** 2) * (ax < .026) * front; c *= 1 - .55 * seam[..., None]
    # stubble
    n = np.random.default_rng(i + 9).random((R, R)); st = sm(1.560, 1.535, y) * sm(.0, .06, z) * head * sm(1.462, 1.476, y) * (1 - lip) * (1 - .9 * g(.030, 1.553, .016, .013)); st = np.maximum(st, sm(1.574, 1.562, y) * sm(.026, .040, z) * sm(.062, .050, z) * head)
    s = stubble * gaussian_filter(st, 3) * (.55 + .45 * (gaussian_filter(n, .7) > .5)); c = c * (1 - s[..., None]) + haircol * .8 * s[..., None]
    # brows
    by = 1.6015 + .0045 * np.sin(np.clip((ax - .013) / .040, 0, 1) * 2.4) ; th = np.interp(ax, [.012, .018, .036, .054], [.0025, .0047, .0040, .0012])
    b = sm(1.25, .45, np.abs(y - by) / th) * (ax > .012) * (ax < .055) * front * (.75 + .25 * (noise(1.0, i + 7) > -.4)) * brow; c = c * (1 - .88 * b[..., None]) + haircol * .7 * .88 * b[..., None]
    # lash line
    e = np.exp(-(((ax - .0327) / .0165) ** 2 + ((y - 1.5865) / .0062) ** 2 - 1) ** 2 * 7) * front; c *= 1 - .42 * e[..., None]
    h = hair * buzz * (.72 + .28 * (gaussian_filter(n, .8) > .5)); c = c * (1 - h[..., None]) + haircol * .72 * h[..., None]
    Image.fromarray((np.clip(c, 0, 1) * 255).astype(np.uint8)).save(os.path.join(OUT, f"face_{i}.jpg"), quality=90)
LOOKS = [((226, 172, 138), (58, 36, 22), .30, .9), ((150, 98, 66), (22, 17, 15), .35, .95), ((228, 172, 138), (150, 100, 52), .18, .8), ((104, 66, 44), (15, 12, 11), .25, .95),
         ((214, 158, 120), (30, 22, 18), .55, .95), ((234, 180, 146), (205, 160, 92), .10, .7), ((190, 134, 96), (26, 19, 16), .45, .95), ((84, 54, 38), (12, 10, 10), .15, .95),
         ((230, 178, 148), (120, 54, 26), .35, .8), ((128, 82, 56), (18, 14, 12), .60, .95)]
from multiprocessing import Pool
with Pool(4) as pool: pool.starmap(face, [(i, *l) for i, l in enumerate(LOOKS)])
# ---- shirt folds: anisotropic ridged noise -> normal map (body in the top half, like the uv layout)
N = 1024; yy, xx = np.mgrid[0:N, 0:N] / N
def an(sx, sy, ang, seed):
    n = np.random.default_rng(seed).standard_normal((N * 2, N * 2)); n = gaussian_filter(n, (sy, sx)); from scipy.ndimage import rotate
    n = rotate(n, ang, reshape=False, mode="wrap", order=1)[N // 2:N // 2 + N, N // 2:N // 2 + N]; return n / n.std()
h = sum(w * (1 - np.abs(np.tanh(an(sx, sy, a, k)))) for k, (sx, sy, a, w) in enumerate([(70, 9, 32, 1.0), (70, 9, -32, 1.0), (45, 7, 60, .6), (45, 7, -60, .6), (90, 14, 0, .7), (25, 5, 15, .35), (25, 5, -20, .35)]))
h = gaussian_filter(h, 2.2) * 9; knit = .10 * np.sin(xx * N * 2.1) * np.sin(yy * N * 2.1)
gx, gy = np.gradient(h + knit, axis=1), np.gradient(h + knit, axis=0); n = np.dstack([-gx, gy, np.full_like(gx, 1.4)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
Image.fromarray(((n * .5 + .5) * 255).astype(np.uint8)).save(os.path.join(OUT, "folds.jpg"), quality=92)
