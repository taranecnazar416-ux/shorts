"""The phone, the touch controls, and the new cuts and transitions of part 3."""
import math, random
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter
from ui import *

SW, SH, BZ = 1560, 720, 30
PW_, PH_ = SW + 2 * BZ, SH + 2 * BZ
_m = {}


def _masks():
    if not _m:
        k = 2; a = Image.new("L", (PW_ * k, PH_ * k), 0); ImageDraw.Draw(a).rounded_rectangle([0, 0, PW_ * k - 1, PH_ * k - 1], 104 * k, fill=255); _m["body"] = a.resize((PW_, PH_), Image.LANCZOS)
        b = Image.new("L", (SW * k, SH * k), 0); d = ImageDraw.Draw(b); d.rounded_rectangle([0, 0, SW * k - 1, SH * k - 1], 78 * k, fill=255); d.ellipse([26 * k, (SH / 2 - 17) * k, 60 * k, (SH / 2 + 17) * k], fill=0); _m["scr"] = b.resize((SW, SH), Image.LANCZOS)
        im = Image.new("RGBA", (PW_, PH_), (9, 10, 16, 255)); d = ImageDraw.Draw(im); d.rounded_rectangle([1, 1, PW_ - 2, PH_ - 2], 103, outline=(214, 220, 234), width=7); d.rounded_rectangle([8, 8, PW_ - 9, PH_ - 9], 97, outline=(92, 98, 116), width=4); im.putalpha(_m["body"]); _m["im"] = im
        g = Image.new("L", (SW, SH), 0); d = ImageDraw.Draw(g); d.polygon([(SW * .60, 0), (SW * .74, 0), (SW * .50, SH), (SW * .36, SH)], fill=20); d.polygon([(SW * .77, 0), (SW * .80, 0), (SW * .56, SH), (SW * .53, SH)], fill=14); _m["gl"] = g.filter(ImageFilter.GaussianBlur(6))
    return _m


def _proj(pts, cx, cy, s, rx, ry, rz):
    out = []; a, b, c = (math.radians(v) for v in (rx, ry, rz)); D = 2700
    for x, y, z in pts:
        x, y, z = x * s, y * s, z * s
        x, y = x * math.cos(c) - y * math.sin(c), x * math.sin(c) + y * math.cos(c); y, z = y * math.cos(a) - z * math.sin(a), y * math.sin(a) + z * math.cos(a); x, z = x * math.cos(b) + z * math.sin(b), -x * math.sin(b) + z * math.cos(b)
        f = D / (D + z); out.append((cx + x * f, cy + y * f))
    return out


def _round(hw, hh, r, z, n=9):
    p = []
    for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for j in range(n + 1):
            a = math.radians(a0 + 90 * j / n); p.append((sx * (hw - r) + r * math.cos(a), sy * (hh - r) + r * math.sin(a), z))
    return p


def _back():
    """The back of the phone: graphite glass, camera bump, our ball as the logo (symmetric, so the mirrored mapping does not show)."""
    if "back" not in _m:
        m = _masks(); y, x = np.mgrid[0:PH_, 0:PW_]; u = (x / PW_ * .6 + y / PH_ * .4)[..., None]; c = np.array([64, 74, 112]) * (1 - u) + np.array([20, 24, 44]) * u
        c = c + 26 * np.exp(-((x - y * .7 - 420) / 150.0) ** 2)[..., None] + 14 * np.exp(-((x - y * .7 - 700) / 50.0) ** 2)[..., None]
        im = Image.fromarray(np.clip(c, 0, 255).astype(np.uint8), "RGB").convert("RGBA"); d = ImageDraw.Draw(im)
        d.rounded_rectangle([1, 1, PW_ - 2, PH_ - 2], 103, outline=(214, 220, 234), width=9)
        X, Y = PW_ - 250, 70; d.rounded_rectangle([X + 8, Y + 12, X + 178, Y + 482], 85, fill=(14, 16, 28)); d.rounded_rectangle([X, Y, X + 170, Y + 470], 85, fill=(46, 53, 82), outline=(90, 200, 255), width=5)
        for lx, ly in ((X + 85, Y + 90), (X + 85, Y + 228), (X + 85, Y + 366)):
            for q, f in ((66, (170, 178, 204)), (58, (12, 13, 22)), (40, (30, 36, 70)), (22, (10, 12, 26))): d.ellipse([lx - q, ly - q, lx + q, ly + q], fill=f)
            d.ellipse([lx - 26, ly - 30, lx - 8, ly - 12], fill=(190, 205, 255))
        d.ellipse([X + 69, Y + 432, X + 101, Y + 462], fill=(255, 244, 214)); b = ball_img(.4).resize((250, 250), Image.LANCZOS); im.paste(b, (PW_ // 2 - 125, PH_ // 2 - 125), b); im.putalpha(m["body"]); _m["back"] = im
    return _m["back"]


def phone(img, screen, cx=W / 2, cy=H / 2 - 20, s=0.95, rx=0.0, ry=0.0, rz=0.0, shadow=True, glare=True):
    """Draws the phone with `screen` on it into img (in place). Returns f(x, y): screen pixel -> picture position."""
    m = _masks(); hw, hh = PW_ / 2, PH_ / 2; flat = m["im"].copy(); scr = screen.convert("RGB"); (x0, y0), (x1, y1), (x2, y2) = _proj([(-hw, -hh, 0), (hw, -hh, 0), (hw, hh, 0)], cx, cy, s, rx, ry, rz); away = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0) < 0          # turned round: we see its back
    if scr.size != (SW, SH):
        scr = scr.resize((SW, SH), Image.BILINEAR)
    if glare:
        scr.paste((255, 255, 255), (0, 0), m["gl"])
    flat.paste(scr, (BZ, BZ), m["scr"])
    if shadow:
        q = 8; sm = Image.new("L", (W // q, H // q), 0); ImageDraw.Draw(sm).polygon([((x + 18) / q, (y + 46) / q) for x, y in _proj(_round(hw, hh, 104, 40), cx, cy, s, rx, ry, rz)], fill=170); img.paste((0, 0, 0), (0, 0), sm.filter(ImageFilter.GaussianBlur(5)).resize((W, H), Image.BILINEAR))
    d = ImageDraw.Draw(img)
    if rx or ry or rz:
        Z = 46 if away else 0; flat = _back() if away else flat
        for z, c in (((0, (70, 76, 92)), (12, (110, 116, 134)), (24, (150, 156, 174)), (36, (120, 126, 144))) if away else ((46, (70, 76, 92)), (36, (120, 126, 144)), (24, (150, 156, 174)), (12, (110, 116, 134)))):
            d.polygon(_proj(_round(hw, hh, 104, z), cx, cy, s, rx, ry, rz), fill=c)
        q = _proj([(-hw, -hh, Z), (hw, -hh, Z), (hw, hh, Z), (-hw, hh, Z)], cx, cy, s, rx, ry, rz); A, B = [], []
        for (X, Y), (u, v) in zip(q, ((0, 0), (PW_, 0), (PW_, PH_), (0, PH_))):
            A += [[X, Y, 1, 0, 0, 0, -u * X, -u * Y], [0, 0, 0, X, Y, 1, -v * X, -v * Y]]; B += [u, v]
        co = np.linalg.solve(np.array(A, float), np.array(B, float)); w = flat.transform((W, H), Image.PERSPECTIVE, tuple(co), Image.BICUBIC); img.paste(w, (0, 0), w)
    else:
        w = flat.resize((max(1, int(PW_ * s)), max(1, int(PH_ * s))), Image.LANCZOS if s < 1 else Image.BILINEAR); img.paste(w, (int(cx - w.width / 2), int(cy - w.height / 2)), w)
    return lambda x, y: _proj([(x + BZ - hw, y + BZ - hh, 0)], cx, cy, s, rx, ry, rz)[0]


def backdrop(screen, tint=(10, 16, 60), k=0.45):
    """Soft blurred picture of the game behind the phone."""
    im = screen.resize((120, 68), Image.BILINEAR).filter(ImageFilter.GaussianBlur(5)).resize((W, H), Image.BICUBIC); return Image.blend(im, Image.new("RGB", (W, H), tint), k)


def controls(scr, t, joy=(0.8, -0.3), press=(), a=1.0, only=None):
    """Touch controls on the phone screen: joystick left, three buttons right."""
    ov = Image.new("RGBA", (SW, SH), (0, 0, 0, 0)); d = ImageDraw.Draw(ov); A = lambda v: int(v * a)
    if only in (None, "joy"):
        x, y, r = 230, 520, 112; d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, A(46)), outline=(255, 255, 255, A(170)), width=6); jx, jy = x + joy[0] * 58, y + joy[1] * 58; d.ellipse([jx - 56, jy - 56, jx + 56, jy + 56], fill=(255, 255, 255, A(205)))
    if only in (None, "btn"):
        for nm, x, y, r, c in (("SHOOT", 1360, 420, 88, (255, 74, 74)), ("PASS", 1200, 570, 74, (60, 170, 255)), ("SPRINT", 1395, 605, 62, (255, 190, 40))):
            on = nm in press; r = r * (0.92 if on else 1); d.ellipse([x - r, y - r, x + r, y + r], fill=c + (A(235 if on else 135),), outline=(255, 255, 255, A(230)), width=8 if on else 5); d.text((x, y + 2), nm, font=font(34 if nm != "SPRINT" else 27, "t"), fill=(255, 255, 255, A(255)), anchor="mm")
    scr.paste(ov, (0, 0), ov)


def touch(scr, x, y, u=1.0, col=(255, 255, 255)):
    """Finger contact: soft dot with a ring that opens."""
    ov = Image.new("RGBA", scr.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov); r = 44; q = 44 + 60 * min(1, u); d.ellipse([x - r, y - r, x + r, y + r], fill=col + (150,), outline=(255, 255, 255, 240), width=5); d.ellipse([x - q, y - q, x + q, y + q], outline=col + (int(200 * (1 - min(1, u))),), width=7); scr.paste(ov, (0, 0), ov)


def swipe_line(scr, pts, col=(255, 214, 40)):
    ov = Image.new("RGBA", scr.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov); n = len(pts)
    for i in range(n - 1):
        w = 6 + 26 * (i / n); d.line([pts[i], pts[i + 1]], fill=col + (int(60 + 190 * i / n),), width=int(w)); d.ellipse([pts[i + 1][0] - w / 2, pts[i + 1][1] - w / 2, pts[i + 1][0] + w / 2, pts[i + 1][1] + w / 2], fill=col + (int(60 + 190 * i / n),))
    scr.paste(ov, (0, 0), ov)
    if pts:
        touch(scr, *pts[-1])


def status(scr, batt=62, clock="21:07"):
    """Clock and battery of the phone."""
    d = ImageDraw.Draw(scr); d.text((110, 34), clock, font=font(28, "b"), fill=WHITE, anchor="lm"); x, y = SW - 170, 20; c = (90, 220, 110) if batt > 20 else (255, 60, 60)
    d.rounded_rectangle([x, y, x + 56, y + 28], 8, outline=WHITE, width=3); d.rectangle([x + 58, y + 9, x + 62, y + 19], fill=WHITE); d.rectangle([x + 6, y + 6, x + 6 + max(3, int(44 * batt / 100)), y + 22], fill=c); d.text((x - 10, 34), f"{batt}%", font=font(26, "b"), fill=WHITE if batt > 20 else c, anchor="rm")


# ------------------------------------------------------------------ cuts inside a part (first frames of a new shot)
def cut_move(A, B_, u, kind):
    e = 1 - (1 - u) ** 3
    if kind == "punch":
        return zoom(B_, 1 + 0.22 * (1 - e))
    if kind == "zoomin":
        a, v = (A, u * 2) if u < 0.4 else (B_, 1 - (u - 0.4) / 0.6); q = zoom(a, 1 + 1.4 * v ** 2); return Image.blend(q, zoom(q, 1 + 0.16 * v), 0.5)
    if kind in ("whip_l", "whip_r"):
        s = -1 if kind == "whip_l" else 1; x = int(W * e); w = Image.new("RGB", (W, H)); w.paste(A, (s * x, 0)); w.paste(B_, (s * x - s * W, 0)); return mblur(w, 34 * (1 - u) ** 1.5)
    if kind == "up":
        y = int(H * e); w = Image.new("RGB", (W, H)); w.paste(A, (0, -y)); w.paste(B_, (0, H - y)); return mblur(w, 30 * (1 - u) ** 1.5, 1)
    if kind == "spin":
        a, b = (A, u * 2) if u < 0.42 else (B_, (1 - u) / 0.58); v = b ** 1.6; q = zoom(a.rotate((-26 if a is A else 26) * v, resample=Image.BILINEAR), 1.03 + 1.25 * min(1, v * 1.6)); return mblur(q, 10 * v)
    if kind == "slice":
        out = A.copy(); n = 6; h = H // n
        for i in range(n):
            v = 1 - (1 - min(1, max(0, (u - i * 0.06) / 0.7))) ** 3; x = int((1 - v) * W) * (1 if i % 2 else -1); out.paste(B_.crop((0, i * h, W, i * h + h)), (x, i * h))
        return out
    if kind == "split":                                             # the old picture opens like two doors
        out = B_.copy(); x = int(W / 2 * e); out.paste(A.crop((0, 0, W // 2, H)), (-x, 0)); out.paste(A.crop((W // 2, 0, W, H)), (W // 2 + x, 0)); d = ImageDraw.Draw(out); d.rectangle([W // 2 - x - 10, 0, W // 2 - x, H], fill=(64, 205, 255)); d.rectangle([W // 2 + x, 0, W // 2 + x + 10, H], fill=(255, 206, 52)); return out
    return B_


# ------------------------------------------------------------------ transitions between parts
_ball = {}


def ball_img(rot, S=560):
    """The match ball, drawn as a shaded sphere (transparent background)."""
    key = int(rot * 8) % 48
    if key not in _ball:
        a = key / 8; y, x = np.mgrid[0:S, 0:S]; x = (x - S / 2) / (S / 2 - 3); y = (S / 2 - y) / (S / 2 - 3); r2 = x * x + y * y; z = np.sqrt(np.clip(1 - r2, 0, 1)); n = np.stack([x, y, z], -1)
        ca, sa = math.cos(a), math.sin(a); R1 = np.array([[ca, 0, sa], [0, 1, 0], [-sa, 0, ca]]); R2 = np.array([[math.cos(.6), -math.sin(.6), 0], [math.sin(.6), math.cos(.6), 0], [0, 0, 1]]); o = n @ (R2 @ R1); f = (1 + 5 ** .5) / 2; L_ = math.hypot(1, f)
        vs = np.array([v for p in (-1, 1) for q in (-f, f) for v in ((0, p, q), (p, q, 0), (q, 0, p))]) / L_; mx = (o @ vs.T).max(-1); col = np.where((mx > .945)[..., None], np.array([24, 60, 190]), np.array([246, 247, 250])); col = np.where((mx > .985)[..., None], np.array([255, 196, 40]), col).astype(float)
        sh = np.clip(.38 + .75 * (n @ np.array([-.4, .62, .67])), .2, 1.08)[..., None]; col = col * sh + 255 * np.clip((n @ np.array([-.35, .55, .76])), 0, 1)[..., None] ** 40 * .5
        al = np.clip((1 - np.sqrt(r2)) * S / 3, 0, 1); _ball[key] = Image.fromarray(np.dstack([np.clip(col, 0, 255), al * 255]).astype(np.uint8), "RGBA")
    return _ball[key]


def trans3(A, B_, u, kind):
    if kind == "ball":                                              # the ball flies into the camera and away again
        k = u * 2 if u < 0.5 else (1 - u) * 2; out = (A if u < 0.5 else B_).copy(); D = int(60 + 2700 * k ** 2.6); cx, cy = (lerp_(1700, W / 2, k), lerp_(980, H / 2, k)) if u < 0.5 else (lerp_(180, W / 2, k), lerp_(60, H / 2, k)); im = ball_img(u * 5).resize((D, D), Image.BILINEAR); out.paste(im, (int(cx - D / 2), int(cy - D / 2)), im); return out
    if kind == "apps":                                              # phone app switcher
        e = lambda v: max(0, min(1, v)) ** 2 * (3 - 2 * max(0, min(1, v))); z = 1 - 0.34 * (e(u / 0.32) if u < 0.5 else e((1 - u) / 0.32)); s = e((u - 0.22) / 0.56); out = Image.new("RGB", (W, H), (14, 18, 52)); ImageDraw.Draw(out).ellipse([200, -500, 1720, 700], fill=(28, 34, 92)); w, h = int(W * z), int(H * z); gap = w + 70
        ms = Image.new("L", (w, h), 0); ImageDraw.Draw(ms).rounded_rectangle([0, 0, w - 1, h - 1], int(1 + 190 * (1 - z)), fill=255)
        for j, q in enumerate((A, B_)):
            x = int(W / 2 - w / 2 + (j - s) * gap)
            if -w < x < W:
                out.paste(q.resize((w, h), Image.BILINEAR), (x, (H - h) // 2), ms)
        return out
    if kind == "turn":                                              # the picture turns like a rotated phone
        a, v = (A, u * 2) if u < 0.5 else (B_, (1 - u) * 2); v = v * v; q = a.resize((int(W * (1 - .45 * v)), int(H * (1 - .45 * v))), Image.BILINEAR).convert("RGBA").rotate((-90 if u < 0.5 else 90) * v, expand=True, resample=Image.BILINEAR); out = Image.new("RGB", (W, H), (10, 14, 44)); out.paste(q, ((W - q.width) // 2, (H - q.height) // 2), q); return out
    if kind == "off":                                               # screen switched off: collapses into a line
        if u < 0.5:
            v = 1 - u * 2; h = max(6, int(H * v ** 2.2)); out = Image.new("RGB", (W, H), (0, 0, 0)); q = Image.blend(A, Image.new("RGB", (W, H), (255, 255, 255)), min(.8, 1 - v)).resize((W, h), Image.BILINEAR); out.paste(q, (0, (H - h) // 2)); return out
        return Image.blend(Image.new("RGB", (W, H), (0, 0, 0)), B_, (u - .5) * 2)
    if kind == "door":
        return cut_move(A, B_, u, "split")
    return None


def lerp_(a, b, u):
    return a + (b - a) * u


# ------------------------------------------------------------------ small drawings
def egg(s=1.0, wob=0.0):
    k = 2; S = int(520 * s) * k; im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c = S / 2; r = random.Random(3); am = [(r.uniform(.03, .08), n, r.uniform(0, 6)) for n in (2, 3, 5, 7)]
    f = lambda q, R: [(c + math.cos(a) * R * (1 + sum(m * math.sin(n * a + p + wob) for m, n, p in am)), c + math.sin(a) * R * .82 * (1 + sum(m * math.sin(n * a + p + wob) for m, n, p in am))) for a in np.linspace(0, 6.283, q)]
    d.polygon(f(140, c * .84), fill=(196, 120, 40)); d.polygon(f(140, c * .815), fill=(255, 253, 246)); d.polygon(f(140, c * .62), fill=(255, 255, 255)); y = c * .34; d.ellipse([c - y, c - y * .95, c + y, c + y * .95], fill=(245, 150, 20)); d.ellipse([c - y * .94, c - y * .92, c + y * .9, c + y * .8], fill=(255, 190, 40)); d.ellipse([c - y * .55, c - y * .62, c - y * .05, c - y * .28], fill=(255, 240, 180)); return im.resize((S // k, S // k), Image.LANCZOS)


def battery(pct, w=560, h=250, on=True):
    im = Image.new("RGBA", (w + 50, h + 10), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.rounded_rectangle([5, 5, w, h], 48, outline=WHITE, width=16); d.rounded_rectangle([w + 8, h * .33, w + 40, h * .7], 12, fill=WHITE)
    if on:
        d.rounded_rectangle([34, 34, 34 + max(34, (w - 64) * pct / 100), h - 29], 22, fill=(255, 52, 52) if pct < 20 else (90, 220, 110))
    return im


def discord_logo(s=120, col=WHITE):
    """Plain chat bubble with two eyes (our own drawing)."""
    k = 4; S = s * k; im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.rounded_rectangle([S * .06, S * .14, S * .94, S * .76], S * .2, fill=col); d.polygon([(S * .28, S * .7), (S * .28, S * .95), (S * .54, S * .72)], fill=col)
    for x in (.34, .66):
        d.ellipse([S * (x - .075), S * .35, S * (x + .075), S * .54], fill=(88, 101, 242))
    return im.resize((s, s), Image.LANCZOS)


INVITE = "discord.gg/Hzr9Ed5wg"


def qr(size=300, c={}):
    if size not in c:
        import segno
        M = [list(r) for r in segno.make("https://" + INVITE, error="m").matrix]; n = len(M); q = size // (n + 4); im = Image.new("RGBA", ((n + 4) * q,) * 2, (255, 255, 255, 255)); d = ImageDraw.Draw(im)
        for y, r in enumerate(M):
            for x, v in enumerate(r):
                if v:
                    d.rectangle([(x + 2) * q, (y + 2) * q, (x + 3) * q - 1, (y + 3) * q - 1], fill=(20, 24, 60))
        c[size] = im
    return c[size]


def discord_card(with_qr=True):
    w = 1290 if with_qr else 960; h = 370 if with_qr else 210; im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.rounded_rectangle([0, 10, w - 1, h - 1], 44, fill=(30, 36, 110)); d.rounded_rectangle([0, 0, w - 1, h - 12], 44, fill=(88, 101, 242), outline=WHITE, width=7)
    im.alpha_composite(discord_logo(130), (46, h // 2 - 70)); d.text((206, h / 2 - 48), "JOIN MY DISCORD", font=font(72, "t"), fill=WHITE, anchor="lm"); d.text((206, h / 2 + 36), INVITE, font=font(54, "b"), fill=(255, 226, 90), anchor="lm")
    if with_qr:
        q = qr(300); im.alpha_composite(q, (w - q.width - 34, (h - 12 - q.height) // 2))
    return im


def stat_card(num, name, col, stats, photo=None, w=520, h=700):
    im = Image.new("RGBA", (w + 24, h + 24), (0, 0, 0, 0)); d = ImageDraw.Draw(im); P = lambda o: [(12 + o, 54 + o), (w * .5 + 12, 12 + o), (w + 12 - o, 54 + o), (w + 12 - o, h * .87), (w * .5 + 12, h + 12 - o), (12 + o, h * .87)]
    d.polygon(P(0), fill=(255, 206, 52)); d.polygon(P(9), fill=col); d.polygon([(40, 70), (w * .5 + 12, 34), (w - 16, 70), (w - 16, h * .3), (40, h * .52)], fill=shade_col(col, 1.3))
    if photo is not None:
        im.alpha_composite(photo, (w - photo.width - 6, int(h * .555 - photo.height)))
    d.text((132, 156), str(num), font=font(150, "t"), fill=WHITE, anchor="mm", stroke_width=5, stroke_fill=INK); d.rectangle([44, h * .555, w - 20, h * .562 + 3], fill=(255, 206, 52)); d.text((w / 2 + 12, h * .615), name, font=font(58, "t"), fill=WHITE, anchor="mm")
    for i, (a, v) in enumerate(stats):
        y = h * (.70 + .072 * i)
        if v is not None:
            d.text((74, y), a, font=font(33, "t"), fill=(255, 226, 120), anchor="lm"); d.text((w - 56, y), str(v), font=font(46, "t"), fill=(255, 90, 90) if isinstance(v, int) and v < 50 else WHITE, anchor="rm")
    return im
