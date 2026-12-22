"""Paints the purple/teal/magenta nebula used as the sky. python nebula.py out.png"""
import sys
import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates
W, H = 3072, 1536
lon, lat = np.meshgrid(np.linspace(-np.pi, np.pi, W, False), np.linspace(np.pi / 2, -np.pi / 2, H))
P = np.stack([np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)]).astype(np.float32)
rng = np.random.default_rng(12)


def fbm(P, sc, o=5):
    out, a, tot = 0, 1., 0
    for _ in range(o):
        g = rng.random((32, 32, 32)).astype(np.float32)
        out = out + a * map_coordinates(g, (P * sc).reshape(3, -1) + rng.random((3, 1)) * 32, order=1, mode='grid-wrap').reshape(H, W)
        tot += a; a *= .55; sc *= 2.05
    return out / tot


warp = np.stack([fbm(P, 1.6, 3) for _ in range(3)]) - .5
Q = P + warp * 1.3
r = lambda x, a, b: np.clip((x - a) / (b - a), 0, 1) ** 1.6
a, b, c, d = r(fbm(Q, 1.5), .45, .78), r(fbm(Q, 1.9), .47, .8), r(fbm(Q, 2.4), .48, .8), r(fbm(Q, 3.4), .42, .75)
col = np.array([.006, .010, .040])[:, None, None] * np.ones((3, H, W))
for k, rgb in ((a, (.16, .035, .42)), (b, (.62, .06, .34)), (c, (.015, .30, .46))):
    col = col + k * np.array(rgb)[:, None, None]
col *= .35 + .9 * d
col = np.clip(col, 0, 1) ** (1 / 2.2)
Image.fromarray((col.transpose(1, 2, 0) * 255 + rng.random((H, W, 3))).clip(0, 255).astype(np.uint8)).save(sys.argv[1])
