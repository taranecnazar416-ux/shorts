"""Three separate cards with the three cars; the last car breaks out of its card.  python pop_comp.py <name> <out.jpg>"""
import io, json, os, subprocess, sys
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..")); B = os.path.join(HERE, "..", "build"); import ui
name, out = sys.argv[1:3]; op = lambda k, l: Image.open(os.path.join(B, f"{name}{k}{l}.png")).convert("RGBA"); K = max(1.0, op(10, "car").width / 800); P = lambda v: int(round(v * K)); W, H = P(1920), P(1080); G = 26; PW = (1920 - 4 * G) / 3; TOP, BOT = 62, 1052; LW, LH = P(800), P(1080); INK = (12, 10, 36)
yy, xx = np.mgrid[0:LH, 0:LW].astype(np.float32); xx /= LW; yy /= LH; AS = LW / LH
hexc = lambda h: np.array([h >> 16 & 255, h >> 8 & 255, h & 255], np.float32) / 255
gau = lambda im, r: im.filter(ImageFilter.GaussianBlur(r * K))


def still(clip, t, x0):                                   # a real picture of the game, 686 wide, out of focus
    b = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", os.path.join(B, "clips", clip + ".mp4"), "-frames:v", "1", "-f", "image2pipe", "-c:v", "png", "-"], capture_output=True).stdout
    return Image.open(io.BytesIO(b)).convert("RGB").crop((x0, 0, x0 + 800, 1080)).resize((LW, LH), Image.LANCZOS)


def rays(cx, cy, n, seed, soft=.35):
    a = np.arctan2((yy - cy), (xx - cx) * AS); r = np.random.default_rng(seed); s = np.zeros_like(a)
    for k, amp in ((n, 1), (n * 2 + 1, .5), (n * 3 + 2, .35)): s += amp * np.cos(a * k + r.uniform(0, 6.28))
    return np.clip(s / 1.2 * .5 + soft, 0, 1)


def noise2(sx, sy, seed):
    n = np.random.default_rng(seed).random((64, 64)).astype(np.float32); u, w = sx % 64, sy % 64; i, j = np.floor(u).astype(int), np.floor(w).astype(int); a, b = u - i, w - j; a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b); i2, j2 = (i + 1) % 64, (j + 1) % 64
    return (n[j, i] * (1 - a) + n[j, i2] * a) * (1 - b) + (n[j2, i] * (1 - a) + n[j2, i2] * a) * b


def fire(img, x0, y0, x1, y1, w0, w1, seed, bend=0.0, cool=False):
    ax, ay = (x1 - x0) * AS, y1 - y0; L = np.hypot(ax, ay); ux, uy = ax / L, ay / L; px, py = (xx - x0) * AS, yy - y0; u = (px * ux + py * uy) / L; vv = -px * uy + py * ux - bend * u * u; uu = np.clip(u, 0, 1)
    n = sum(noise2(u * L * f * 9, vv * f * 22, seed + i) / 2 ** i for i, f in enumerate((1, 2.1, 4.3))) / 1.75; wd = (w0 + (w1 - w0) * uu) * (1 - uu ** 2.0); e = np.clip(1 - np.abs(vv + (n - .5) * .06 * np.clip(u * 2, 0, 1)) / np.maximum(wd * (.55 + .9 * n), 1e-4), 0, 1) * np.clip(u * 30, 0, 1) * (u < 1); h = e * (1.25 - .75 * uu)
    c = np.stack([np.clip(h * 3.4, 0, 1), np.clip(h * 2.4 - .35, 0, 1), np.clip(h * 2.6 - 1.25, 0, 1)], -1); k = np.clip(h * 4, 0, 1)[..., None]; g = np.exp(-(np.abs(vv) / (.10 + .05 * uu)) ** 2) * np.clip(u * 6, 0, 1) * np.clip(1.15 - uu, 0, 1)
    return img * (1 - k) + c * k * 1.1 + g[..., None] * hexc(0xff7a1a) * .35 * (1 - k)


def ring(img, cx, cy, rx, ry, col, w=.010, a=1.0):
    d = np.abs(np.hypot((xx - cx) / rx, (yy - cy) / ry) - 1) * min(rx * AS, ry); return img + (np.exp(-(d / w) ** 2) + .45 * np.exp(-(d / (w * 4)) ** 2))[..., None] * hexc(col) * a


def text(t, size, top, bot, glow=None):                   # thick letters with a dark block behind them
    s = P(size); f = ImageFont.truetype(ui.FONTS["k"], s); pad = P(60); bb = ImageDraw.Draw(Image.new("L", (1, 1))).textbbox((0, 0), t, font=f, stroke_width=P(size * .062)); w, h = bb[2] - bb[0] + 2 * pad, bb[3] - bb[1] + 2 * pad; o = (pad - bb[0], pad - bb[1]); im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im); sw = P(size * .062)
    if glow: m = Image.new("L", (w, h), 0); ImageDraw.Draw(m).text(o, t, font=f, fill=255, stroke_width=sw + P(8), stroke_fill=255); im.paste(glow + (255,), (0, 0), gau(m, 16)); d = ImageDraw.Draw(im)
    for q in range(P(size * .075), -1, -1): d.text((o[0], o[1] + q), t, font=f, fill=INK + (255,), stroke_width=sw, stroke_fill=INK + (255,))
    m = Image.new("L", (w, h), 0); ImageDraw.Draw(m).text(o, t, font=f, fill=255); y = np.clip((np.arange(h) - pad) / max(1, h - 2 * pad), 0, 1)[:, None, None]; a, b = np.array(top, np.float32), np.array(bot, np.float32); im.paste(Image.fromarray(np.broadcast_to(a + (b - a) * y, (h, w, 3)).astype(np.uint8)), (0, 0), m); return im


CARDS = [dict(k=10, clip="a_kick", t=.6, x0=0, blur=7, tint=0x2fa8ff, ta=.10, low=(0x35c04a, .45), dark=.0, text=("10m", 208, (255, 255, 255), (214, 232, 255)), ty=908),
         dict(k=30, clip="b_first", t=.6, x0=40, blur=8, tint=0xff8a20, ta=.16, low=(0xff7a0a, .80), dark=.0, text=("30m", 208, (255, 255, 255), (255, 232, 190)), ty=908),
         dict(k=60, clip="c_empty", t=.6, x0=60, blur=8, tint=0x7a1cff, ta=.24, low=(0x4a10d0, .70), dark=.10, text=("1h", 300, (255, 244, 120), (255, 160, 10)), ty=880)]
canvas = Image.new("RGB", (W, H), (255, 255, 255)); top_layers = []
for i, c in enumerate(CARDS):
    k = c["k"]; cx = G + i * (PW + G) + PW / 2; ox = P(cx) - LW // 2; pos = json.load(open(os.path.join(B, f"{name}{k}car.json"))); car, ball = op(k, "car").resize((LW, LH), Image.LANCZOS), op(k, "ball").resize((LW, LH), Image.LANCZOS)
    im = gau(ImageEnhance.Color(still(c["clip"], c["t"], c["x0"])).enhance(1.15), c["blur"]); a = np.asarray(im).astype(np.float32) / 255; ce = (.5, .40); D = np.hypot((xx - ce[0]) * AS, yy - ce[1]); a = a * (1 - c["ta"]) + hexc(c["tint"]) * c["ta"]; lo = (np.clip((yy - .52) / .34, 0, 1) * c["low"][1])[..., None]; a = a * (1 - lo) + hexc(c["low"][0]) * lo
    r = rays(ce[0], ce[1], 9, 3)[..., None] * np.exp(-(D / .62) ** 2)[..., None]; a = a * (1 - c["dark"]) + r * {10: .17, 30: .26, 60: .28}[k] * (hexc(0xffffff) if k < 60 else hexc(0xff5ad0)) + np.exp(-(D / .26) ** 2)[..., None] * {10: .10, 30: .18, 60: .22}[k] * hexc(0xfff2d0 if k < 60 else 0xff7ae0); a *= 1 - .30 * np.clip(D / .62 - .55, 0, 1)[..., None]
    if k == 60: a = ring(a, .5, .40, .40, .27, 0x1cf2c0, .006, .9); a = ring(a, .5, .40, .52, .37, 0xff2e8a, .005, .7)
    if pos["exh"]:
        (ex0, ex1), t = pos["exh"], pos["tail"]
        for n, e in enumerate((ex1, ex0)): a = fire(a, e[0] + .03, e[1] - .01, e[0] - (.17 if k == 30 else .15), e[1] + (.15 if k == 30 else .22), .040 if k == 30 else .055, .10 if k == 30 else .15, 5 + n * 7, .03)
    im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).convert("RGBA")
    if k == 10:                                           # softer shadows on the grass
        for q in (car, ball): z = np.asarray(q).copy(); sh = (z[..., :3].max(-1) < 26) & (z[..., 3] < 250); z[..., 3] = np.where(sh, z[..., 3] * .62, z[..., 3]); q.paste(Image.fromarray(z))
    def stuck(im, q, solid):                               # thing with a thin white line around it
        m = q.getchannel("A").point(lambda v: 255 if v > 200 else 0) if solid else q.getchannel("A"); e = gau(m.filter(ImageFilter.MaxFilter(P(9) | 1)), 1.0); im.paste((255, 255, 255, 255), (0, 0), e); im.alpha_composite(q)
    thing = Image.new("RGBA", (LW, LH), (0, 0, 0, 0))
    if k == 10: thing.alpha_composite(car); thing.alpha_composite(ball)
    else: stuck(thing, ball, False); stuck(thing, car, False)
    m = Image.new("L", (LW, LH), 0); x0 = LW // 2 - P(PW / 2); ImageDraw.Draw(m).rounded_rectangle([x0, P(TOP), x0 + P(PW) - 1, P(BOT) - 1], P(44), fill=255)
    sh = Image.new("L", (LW, LH), 0); sh.paste(m, (0, P(8))); canvas.paste((150, 150, 175), (ox, 0), gau(sh, 9).point(lambda v: int(v * .75)))
    if k < 60: im.alpha_composite(thing)
    else:                                                  # shadow inside the card, then the whole car on top of everything
        s = Image.new("L", (LW, LH), 0); s.paste(thing.getchannel("A"), (P(10), P(18))); im.paste((10, 0, 40, 255), (0, 0), gau(s, 12).point(lambda v: int(v * .55)))
    canvas.paste(im.convert("RGB"), (ox, 0), m)
    if k == 60: s = Image.new("L", (LW, LH), 0); s.paste(thing.getchannel("A"), (P(8), P(12))); s = ImageChops.multiply(gau(s, 9).point(lambda v: int(v * .5)), ImageChops.invert(m)); canvas.paste((20, 10, 60), (ox, 0), s); canvas.paste(thing.convert("RGB"), (ox, 0), thing.getchannel("A"))
    tx, size, t0, t1 = c["text"]; q = text(tx, size, t0, t1, (255, 120, 20) if k == 60 else None); canvas.paste(q.convert("RGB"), (P(cx) - q.width // 2, P(c["ty"]) - q.height // 2), q.getchannel("A"))
canvas = canvas.resize((1920, 1080), Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.4, 40, 2)); canvas.save(out, quality=95); print("ok", K)
