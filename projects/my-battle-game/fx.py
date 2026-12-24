"""Transitions of the cardboard video (flaps, tape, torn paper, water, postmark) and the movement of every cut."""
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from ui import *

_c = {}


def card_tex(w, h, col=CARD, seed=1):
    """Cardboard sheet: fibres, corrugation shadows, darker edge."""
    k = (w, h, col, seed)
    if k not in _c:
        r = np.random.default_rng(seed); a = np.ones((h, w, 3), np.float32) * np.array(col, np.float32); n = np.repeat(r.standard_normal((h, w // 24 + 1)), 24, 1)[:, :w]; a += n[..., None] * 5; a *= (1 + 0.035 * np.sin(np.arange(w) * 2 * np.pi / 26))[None, :, None]
        yy, xx = np.mgrid[0:h, 0:w]; e = np.minimum(np.minimum(xx, w - xx), np.minimum(yy, h - yy)); a *= (0.8 + 0.2 * np.clip(e / 26, 0, 1))[..., None]; _c[k] = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    return _c[k]


def tape_tex(w, h, seed=1):
    k = ("t", w, h, seed)
    if k not in _c:
        r = random.Random(seed); im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im); z = [(0, 0)] + [(w - (14 if i % 2 else 0) - r.randint(0, 5), h * i / 14) for i in range(15)] + [((14 if i % 2 else 0) + r.randint(0, 5), h * i / 14) for i in range(14, -1, -1)]; d.polygon(z, fill=TAPE + (255,))
        for y, c in ((0.08, (255, 255, 255, 120)), (0.9, (150, 116, 62, 90))):
            d.rectangle([20, h * y, w - 20, h * y + h * 0.05], fill=c)
        f = font(h * 0.5, "t"); x = 60
        while x < w - 200:
            d.text((x, h * 0.5), "FRAGILE", font=f, fill=(214, 72, 52, 255), anchor="lm"); x += f.getlength("FRAGILE") + h * 0.9
        _c[k] = im
    return _c[k]


def shadow(im, r=16, a=0.5, off=10):
    q = Image.new("RGBA", (im.width + 4 * r, im.height + 4 * r), (0, 0, 0, 0)); m = Image.new("L", q.size, 0); m.paste(im.getchannel("A"), (2 * r, 2 * r + off)); q.putalpha(m.filter(ImageFilter.GaussianBlur(r)).point(lambda v: int(v * a))); q.alpha_composite(im, (2 * r, 2 * r)); return q


def flaps(img, c, u):
    """Four box flaps close (c=1) over the picture and open again; the camera leans in a little."""
    k = ease(min(1, c * 1.18)); out = zoom(img, 1 + 0.12 * k)
    for vert in (False, True):
        q = ease(min(1, max(0, c * 1.5 - (0.0 if not vert else 0.42)))) if c < 1 else 1
        if q <= 0.01:
            continue
        L_ = int((W if not vert else H) / 2 * q) + 2; full = card_tex(W // 2, H, CARD2 if not vert else CARD, 3 + vert) if not vert else card_tex(W, H // 2, CARD, 5)
        sh = 0.62 + 0.38 * q
        for s in (0, 1):
            p = full.resize((L_, H) if not vert else (W, L_), Image.BILINEAR).point(lambda v: int(v * sh)); pos = ((0 if s == 0 else W - L_), 0) if not vert else (0, (0 if s == 0 else H - L_)); m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).rectangle([pos[0] - 14, pos[1] - 14, pos[0] + p.width + 14, pos[1] + p.height + 14], fill=150); out.paste((20, 10, 5), (0, 0), m.resize((W // 4, H // 4)).filter(ImageFilter.GaussianBlur(6)).resize((W, H))); out.paste(p, pos)
            d = ImageDraw.Draw(out); e = (228, 180, 122)
            if vert:
                y = L_ if s == 0 else H - L_; d.rectangle([0, y - 5, W, y + 5], fill=e)
            else:
                x = L_ if s == 0 else W - L_; d.rectangle([x - 5, 0, x + 5, H], fill=e)
    if c > 0.72:                      # tape slaps over the seam while it is shut
        t = tape_tex(W + 200, 170, 2); a = min(1, (c - 0.72) / 0.14); x = int(-100 - (W + 200) * (1 - a) * (1 if u < 0.5 else -1)); q = shadow(t, 12, 0.4); out.paste(q, (x - 24, H // 2 - 85 - 24), q)
    return out


def tapes(A, B_, u):
    """Strips of tape are slapped across the frame, then ripped off with the old picture."""
    n = 7; h = 170; out = (A if u < 0.5 else B_).copy()
    for i in range(n):
        y = int((i + 0.5) * H / n - h / 2); s = 1 if i % 2 else -1; o = i * 0.035
        if u < 0.5:
            v = ease((u - o) / 0.22); x = s * (1 - v) * (W + 300)
        else:
            v = ease((u - 0.52 - o) / 0.24); x = s * -v * (W + 300)
        if abs(x) < W + 290:
            q = tape_tex(W + 240, h, i + 3); out.paste(q, (int(x) - 120, y), q)
    return out


def edge_line(n, seed, amp):
    r = np.random.default_rng(seed); x = np.linspace(0, 1, n); return amp * (np.interp(x, np.linspace(0, 1, 12), r.uniform(-1, 1, 12)) * 0.6 + np.interp(x, np.linspace(0, 1, 60), r.uniform(-1, 1, 60)) * 0.25 + np.interp(x, np.linspace(0, 1, 240), r.uniform(-1, 1, 240)) * 0.12)


def tear(A, B_, u):
    """The old picture is torn in two; the halves fall apart with white paper edges."""
    ys = np.arange(H); cut = W / 2 + (ys - H / 2) * -0.22 + edge_line(H, 7, 60); rim = 20 + edge_line(H, 9, 12); xx = np.arange(W)[None, :]
    if "tm" not in _c:
        soft = lambda m: Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8)); _c["tm"] = (soft(xx < cut[:, None]), soft(xx < (cut + rim)[:, None]), soft(xx >= (cut + rim)[:, None]), soft(xx >= cut[:, None]))
    a, a2, b, b2 = _c["tm"]; out = zoom(B_, 1.12 - 0.12 * u); paper = Image.new("RGB", (W, H), (246, 242, 234)); v = u ** 1.5
    for big_, pic, s in ((a2, a, -1), (b2, b, 1)):
        L_ = paper.copy(); L_.paste(A, (0, 0), pic); L_ = L_.convert("RGBA"); L_.putalpha(big_); L_ = L_.rotate(-s * 13 * v, resample=Image.BILINEAR, center=(W / 2 + s * W * 0.4, H)); dx, dy = int(s * W * 0.72 * v), int(260 * v * v)
        m = Image.new("L", (W, H), 0); m.paste(L_.getchannel("A"), (dx + 10, dy + 18)); out.paste((0, 0, 0), (0, 0), m.resize((W // 4, H // 4)).filter(ImageFilter.GaussianBlur(5)).resize((W, H)).point(lambda q: int(q * 0.45))); out.paste(L_, (dx, dy), L_)
    return out


def splash(A, B_, u):
    """A wave of water rises over the picture and drains away on the next one."""
    up = u < 0.5; lv = ease(u / 0.46) if up else 1 - ease((u - 0.54) / 0.46); base = (A if up else B_); out = base.copy(); xs = np.arange(0, W + 8, 8); d0 = ImageDraw.Draw(out)
    for j, (c, off, am) in enumerate((((214, 246, 255), 0, 46), ((92, 198, 240), 34, 40), ((34, 132, 214), 92, 34), ((22, 96, 178), 190, 30))):
        y = H + 130 - lv * (H + 330) + off; pts = [(int(x), y + am * math.sin(x * 0.0052 + u * 13 + j * 1.4) + am * 0.5 * math.sin(x * 0.013 - u * 19 + j)) for x in xs]; d0.polygon([(0, H + 400)] + pts + [(W, H + 400)], fill=c)
    r = random.Random(4)
    for i in range(46):
        x, z = r.uniform(0, W), r.uniform(6, 26); y = H + 60 - lv * (H + 260) - r.uniform(-40, 240) * math.sin(min(1, lv) * math.pi) + 40; d0.ellipse([x - z, y - z, x + z, y + z], fill=(214, 246, 255)) if 0.03 < lv < 0.97 else None
    for i in range(40):
        x, z = r.uniform(0, W), r.uniform(5, 18); y = (r.uniform(0, H) - u * 700) % H
        if y > H + 260 - lv * (H + 330):
            d0.ellipse([x - z, y - z, x + z, y + z], outline=(170, 226, 250), width=4)
    return out


def postmark(size):
    if ("pm", size) not in _c:
        S = size * 2; im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c = S / 2; col = (206, 46, 40, 255); d.ellipse([10, 10, S - 10, S - 10], fill=(250, 244, 230, 255), outline=col, width=S // 26); d.ellipse([S * 0.13, S * 0.13, S * 0.87, S * 0.87], outline=col, width=S // 60)
        d.text((c, c - S * 0.13), "LAST ONE", font=font(S * 0.13, "t"), fill=col, anchor="mm"); d.text((c, c + S * 0.06), "DRY", font=font(S * 0.27, "t"), fill=col, anchor="mm"); d.text((c, c + S * 0.25), "* AIR MAIL *", font=font(S * 0.062, "t"), fill=col, anchor="mm"); _c["pm", size] = im.resize((size, size), Image.LANCZOS)
    return _c["pm", size]


def stamp_t(A, B_, u):
    """A postmark is slammed onto the picture, then its circle opens onto the next one."""
    if u < 0.5:
        k = min(1, u / 0.24); z = 1 + 0.06 * max(0, 1 - abs(u - 0.27) / 0.08); out = zoom(A, z); out = Image.blend(out, Image.new("RGB", (W, H), (60, 34, 20)), 0.35 * k); paste_c(out, shadow(postmark(820), 18, 0.5), W / 2, H / 2, 2.9 - 1.9 * ease(k), min(1, k * 2), -12); return out
    v = ease((u - 0.5) / 0.46); out = Image.blend(A, Image.new("RGB", (W, H), (60, 34, 20)), 0.35); R = 410 + v * 900; q = postmark(820); s = R / 410; paste_c(out, q, W / 2, H / 2, s, 1, -12); m = Image.new("L", (W // 2, H // 2), 0); r = (R * v ** 0.45) / 2; ImageDraw.Draw(m).ellipse([W / 4 - r, H / 4 - r, W / 4 + r, H / 4 + r], fill=255); out.paste(zoom(B_, 1.25 - 0.25 * v), (0, 0), m.resize((W, H), Image.BILINEAR)); return out


def cut_move(A, B_, u, kind):
    """0.3 s of movement at a cut. A = last picture of the old shot."""
    e = 1 - (1 - u) ** 3
    if kind == "punch":
        return zoom(B_, 1 + 0.2 * (1 - e))
    if kind == "zoomin":
        a, v = (A, u * 2) if u < 0.4 else (B_, 1 - (u - 0.4) / 0.6); q = zoom(a, 1 + 1.4 * v ** 2); return Image.blend(q, zoom(q, 1 + 0.16 * v), 0.5)
    if kind.startswith("whip"):
        s = -1 if kind == "whip_l" else 1; x = int(W * e); w = Image.new("RGB", (W, H)); w.paste(A, (s * x, 0)); w.paste(B_, (s * x - s * W, 0)); return mblur(w, 34 * (1 - u) ** 1.5)
    if kind == "drop":
        b = 1 - abs(math.cos(u * 4.4)) * (1 - u) ** 1.6; y = int(H * (1 - b)); w = A.copy(); w.paste(B_, (0, -y)); return w if y > 2 else B_
    if kind == "spin":
        a, b = (A, u * 2) if u < 0.42 else (B_, (1 - u) / 0.58); v = b ** 1.6; q = zoom(a, 1.03 + 1.25 * min(1, v * 1.6)).rotate((-26 if a is A else 26) * v, resample=Image.BILINEAR); return mblur(q, 10 * v)
    if kind == "slice":
        out = A.copy(); n = 6; h = H // n
        for i in range(n):
            v = 1 - (1 - min(1, max(0, (u - i * 0.06) / 0.7))) ** 3; x = int((1 - v) * W) * (1 if i % 2 else -1); out.paste(B_.crop((0, i * h, W, i * h + h)), (x, i * h))
        return out
    if kind == "tape1":
        out = A.copy(); x = int((W + 520) * u) - 260; ImageDraw.Draw(out); out.paste(B_.crop((0, 0, max(1, min(W, x)), H)), (0, 0)) if x > 0 else None; q = tape_tex(H + 240, 230, 9).rotate(90, expand=True); q = shadow(q, 12, 0.45); out.paste(q, (x - q.width // 2, -140), q); return out
    if kind == "wet":
        y = e * (H + 160) - 80; pts = [(x, y + 46 * math.sin(x * 0.011 + 2) + 30 * math.sin(x * 0.027)) for x in range(0, W + 16, 16)]; out = A.copy(); m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).polygon([(0, -200)] + pts + [(W, -200)], fill=255); d = ImageDraw.Draw(out); d.line([(x, q + 14) for x, q in pts], fill=(120, 208, 244), width=60); d.line([(x, q + 30) for x, q in pts], fill=(222, 247, 255), width=16); out.paste(B_, (0, 0), m); return out
    return B_
