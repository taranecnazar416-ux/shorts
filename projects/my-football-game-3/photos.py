"""Head shots of the two legends for the cards -> build/photo0.png, photo1.png (cut out with a second picture without the player)."""
import json, os, subprocess
from shots3 import *
import numpy as np
from scipy.ndimage import binary_fill_holes, gaussian_filter
from PIL import Image, ImageFilter


def fill_holes(a, b, s=9):
    """Background seen between the hairs is replaced by the colour of the figure around it."""
    w = np.abs(a - b).max(2) > 16; ys = np.where(w.sum(1) > 12)[0]; top = np.zeros_like(w); top[: ys[0] + int((ys[-1] - ys[0]) * .24)] = True; r, g_, b_ = a[..., 0], a[..., 1], a[..., 2]
    w = (w & ~(top & ((b_ > r + 8) | ((g_ < .52 * r) & (r > 45)) | (np.abs(a - b).max(2) < 40)))).astype(float); g = gaussian_filter(w, s) + 1e-4; q = np.stack([gaussian_filter(a[..., k] * w, s) / g for k in range(3)], -1); return np.where(w[..., None] > 0, a, np.clip(q, 0, 255))


def main():
    H_ = os.path.dirname(os.path.abspath(__file__)); B = os.path.join(H_, "build"); J = []
    for who, h in ((0, 1.42), (1, 1.73)):
        c = cam([52.5, h, 42.0], [52.5, h - .02, 40], 27 if who == 0 else 29); a = [[who, 52.5, 40, PI / 2 + .12, 0, 0, None, 0, 1]]
        J += [dict(state=st(1, c, a, ex=1.45), out=f"{B}/ph{who}a.png"), dict(state=st(1, c, [], ex=1.45), out=f"{B}/ph{who}b.png")]
    if "--no3d" not in __import__("sys").argv: json.dump([dict(cfg=dict(style="night", cast=LEG, size=[900, 900]), frames=J)], open(f"{B}/photos.json", "w")); subprocess.run(["node", "still.js", f"{B}/photos.json"], cwd=f"{H_}/web", check=True, stderr=subprocess.DEVNULL)
    for who in (0, 1):
        a, b = (np.asarray(Image.open(f"{B}/ph{who}{x}.png").convert("RGB")).astype(int) for x in "ab"); m = (np.abs(a - b).max(2) > 14).astype(np.uint8) * 255
        m = Image.fromarray(m).filter(ImageFilter.MaxFilter(15)); m = Image.fromarray(binary_fill_holes(np.asarray(m) > 0).astype(np.uint8) * 255).filter(ImageFilter.MinFilter(15)).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(1.5)); im = Image.fromarray(fill_holes(a, b).astype(np.uint8)).convert("RGBA"); im.putalpha(m); im.save(f"{B}/photo{who}.png")


if __name__ == "__main__":
    main()
