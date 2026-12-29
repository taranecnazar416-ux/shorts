"""Black + white picture -> transparent picture of the round one cars"""
import numpy as np
from PIL import Image, ImageEnhance
import os
P = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "build", "sprites", "")
for n in ("car1", "cone1", "back1", "hat1"):
    b = np.asarray(Image.open(P + f"_{n}_black.png").convert("RGB")).astype(float); w = np.asarray(Image.open(P + f"_{n}_white.png").convert("RGB")).astype(float); a = 1 - np.clip((w - b).mean(2) / 255, 0, 1); a[a < .03] = 0; c = np.where(a[..., None] > 0, b / np.maximum(a[..., None], .02), 0); im = Image.fromarray(np.dstack([np.clip(c * 1.18, 0, 255), a * 255]).astype(np.uint8)); bb = im.getchannel("A").point(lambda v: 255 * (v > 20)).getbbox(); print(n, bb); im.crop((bb[0] - 6, bb[1] - 6, bb[2] + 6, bb[3] + 6)).save(P + n + ".png")
# SPIKE, the orange car with a cone (same model as the purple car, other paint)
c = Image.open(P + "car2.png").convert("RGBA"); t = Image.open(P + "truck2.png").convert("RGBA"); a = np.asarray(c).astype(float); hsv = np.asarray(c.convert("RGB").convert("HSV")).astype(int); m = (hsv[..., 0] > 160) & (hsv[..., 0] < 225) & (hsv[..., 1] > 60); h2 = hsv.copy(); h2[..., 0][m] = 21; h2[..., 2][m] = np.clip(h2[..., 2][m] * 1.12, 0, 255)
o = np.asarray(Image.fromarray(h2.astype(np.uint8), "HSV").convert("RGB")); q = Image.fromarray(np.dstack([o, a[..., 3]]).astype(np.uint8), "RGBA"); d = np.asarray(q).copy(); d[:452, 690:1000, 3] = 0; q = Image.fromarray(d, "RGBA"); k = t.crop((790, 230, 1010, 446)); q.alpha_composite(k, (738, 246)); d = np.asarray(q).copy(); d[380:446, 725:784, 3] = 0; q = Image.fromarray(d, "RGBA"); q.save(P + "spike2.png"); print("spike2")
