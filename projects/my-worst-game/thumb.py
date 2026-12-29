"""Thumbnail: two separate pictures, worst game (0.1 stars) and fixed game (5.0 stars)."""
import sys; sys.path.insert(0, '.')
from ui import *
im = board(.6, (255, 206, 60), "rays", (255, 222, 116)).convert("RGB")
def card(p, cx, cy, half, w, h, edge):
    q = Image.open(p).convert("RGB"); r = w / h; q = q.crop((int(cx - half * r), int(cy - half), int(cx + half * r), int(cy + half))).resize((w, h), Image.LANCZOS); k = 2; m = Image.new("L", (w * k, h * k), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, w * k - 1, h * k - 1], 46 * k, fill=255); c = Image.new("RGBA", (w + 60, h + 60), (0, 0, 0, 0)); f = Image.new("L", ((w + 60) * k, (h + 60) * k), 0); ImageDraw.Draw(f).rounded_rectangle([0, 0, (w + 60) * k - 1, (h + 60) * k - 1], 70 * k, fill=255); c.paste(INK + (255,), (0, 0), f.resize(c.size, Image.LANCZOS)); f = Image.new("L", ((w + 60) * k, (h + 60) * k), 0); ImageDraw.Draw(f).rounded_rectangle([10 * k, 10 * k, (w + 50) * k - 1, (h + 50) * k - 1], 62 * k, fill=255); c.paste(edge + (255,), (0, 0), f.resize(c.size, Image.LANCZOS)); c.paste(q, (30, 30), m.resize((w, h), Image.LANCZOS)); return shadowed(c, 22, .45, 18)
L = card('build/quick/thc_5.jpg', 850, 575, 400, 700, 860, WHITE); R = card('build/quick/thd_5.jpg', 950, 478, 474, 1090, 960, WHITE)
paste_c(im, L, 395, 545, 1, 1, 3); paste_c(im, R, 1345, 540, 1, 1, -2)
def rate_(v, col, size):
    T = ktext(v, size, col, INK, 16, drop=16, white=14); s = sticker(star_im(int(size * .82)), 14); o = Image.new("RGBA", (T.width + s.width - 60, max(T.height, s.height) + 20), (0, 0, 0, 0)); o.alpha_composite(T, (0, (o.height - T.height) // 2)); o.alpha_composite(s, (T.width - 60, (o.height - s.height) // 2 - 4)); return o
paste_c(im, rate_("0.1", RED, 230), 330, 945, 1, 1, 3); paste_c(im, rate_("5.0", GREEN, 250), 1560, 940, 1, 1, -3)
paste_c(im, ktext("WORST", 172, RED, INK, 16, drop=16, white=14), 385, 112, 1, 1, 4); paste_c(im, ktext("GAME", 172, RED, INK, 16, drop=16, white=14), 385, 272, 1, 1, 4); paste_c(im, ktext("FIXED!", 230, GREEN, INK, 16, drop=16, white=14), 1190, 170, 1, 1, 4)
A = Image.new("RGBA", (420, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(A)
P = [(30, 110), (215, 110), (215, 30), (390, 150), (215, 270), (215, 190), (30, 190)]
d.line(P + P[:2], fill=INK, width=44, joint="curve"); [d.ellipse([x - 22, y - 22, x + 22, y + 22], fill=INK) for x, y in P]; d.line(P + P[:2], fill=WHITE, width=16, joint="curve"); d.polygon(P, fill=RED); paste_c(im, shadowed(A, 12, .4, 10), 800, 610, .95, 1, 4)
out = '../../videos/my-worst-game-thumbnail.jpg'; im.resize((1280, 720), Image.LANCZOS).save(out, quality=94)
