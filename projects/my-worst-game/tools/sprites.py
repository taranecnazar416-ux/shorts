import glob, numpy as np
from PIL import Image
for b in sorted(glob.glob('build/sprites/*_black.png')):
    B = np.asarray(Image.open(b).convert('RGB')).astype(np.float32); W = np.asarray(Image.open(b.replace('_black', '_white')).convert('RGB')).astype(np.float32); a = np.clip(1 - (W - B).mean(-1) / 255, 0, 1); a[a < .04] = 0; c = np.clip(B / np.maximum(a, .01)[..., None], 0, 255); im = Image.fromarray(np.dstack([c, a * 255]).astype(np.uint8), 'RGBA'); im = im.crop(im.getbbox()); im = im.resize((im.width * 2 // 3, im.height * 2 // 3), Image.LANCZOS); im.save(b.replace('_black', '')); print(b.split('/')[-1][:-10], im.size)
