"""Flat 2D cartoon art for longform 'what if' videos: palette, character, scenes.

All scenes draw on a logical canvas of CW x CH (= 1.1 x 1920x1080, so the camera can move),
rendered at SS x supersampling and downscaled once per shot.
"""
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

CW, CH = 2112, 1188
SS = 2
OUT = (46, 58, 68)
FONT_BLACK = "/home/user/shorts/tools/assets/InterDisplay-Black.otf"
FONT_BOLD = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
_fonts = {}


def font(size, path=FONT_BOLD):
    key = (int(size), path)
    if key not in _fonts:
        _fonts[key] = ImageFont.truetype(path, int(size))
    return _fonts[key]


def mix(a, b, f):
    return tuple(int(x + (y - x) * f) for x, y in zip(a, b))


class Dr:
    """Drawing helper in logical coordinates."""

    def __init__(self, w=CW, h=CH, k=SS, bg=(255, 255, 255)):
        self.w, self.h, self.k = w, h, k
        self.im = Image.new("RGB", (int(w * k), int(h * k)), bg)
        self.d = ImageDraw.Draw(self.im)

    def P(self, pts):
        return [(x * self.k, y * self.k) for x, y in pts]

    def rect(self, x0, y0, x1, y1, fill, ol=OUT, w=3, r=0):
        box = [x0 * self.k, y0 * self.k, x1 * self.k, y1 * self.k]
        if box[2] < box[0]: box[0], box[2] = box[2], box[0]
        if box[3] < box[1]: box[1], box[3] = box[3], box[1]
        if r:
            self.d.rounded_rectangle(box, r * self.k, fill=fill, outline=ol, width=int(w * self.k) if ol else 0)
        else:
            self.d.rectangle(box, fill=fill, outline=ol, width=int(w * self.k) if ol else 0)

    def ell(self, cx, cy, rx, ry, fill, ol=OUT, w=3):
        self.d.ellipse([(cx - rx) * self.k, (cy - ry) * self.k, (cx + rx) * self.k, (cy + ry) * self.k],
                       fill=fill, outline=ol, width=int(w * self.k) if ol else 0)

    def poly(self, pts, fill, ol=OUT, w=3):
        self.d.polygon(self.P(pts), fill=fill, outline=ol, width=int(w * self.k) if ol else 0)

    def line(self, pts, fill, w=3, joint="curve"):
        self.d.line(self.P(pts), fill=fill, width=max(1, int(w * self.k)), joint=joint)

    def thick(self, pts, fill, w, ol=OUT, ow=3):
        """Line with outline and round caps."""
        if ol:
            self.line(pts, ol, w + 2 * ow)
            for x, y in (pts[0], pts[-1]):
                self.ell(x, y, (w + 2 * ow) / 2, (w + 2 * ow) / 2, ol, None)
        self.line(pts, fill, w)
        for x, y in (pts[0], pts[-1]):
            self.ell(x, y, w / 2, w / 2, fill, None)

    def arc(self, cx, cy, rx, ry, a0, a1, fill, w=3):
        self.d.arc([(cx - rx) * self.k, (cy - ry) * self.k, (cx + rx) * self.k, (cy + ry) * self.k],
                   a0, a1, fill=fill, width=max(1, int(w * self.k)))

    def text(self, x, y, s, size, fill=(255, 255, 255), anchor="mm", path=FONT_BOLD, stroke=0, sc=OUT):
        self.d.text((x * self.k, y * self.k), s, font=font(size * self.k, path), fill=fill, anchor=anchor,
                    stroke_width=int(stroke * self.k), stroke_fill=sc)

    def vgrad(self, x0, y0, x1, y1, c0, c1, steps=60):
        h = (y1 - y0) / steps
        for i in range(steps):
            self.rect(x0, y0 + i * h, x1, y0 + (i + 1) * h + 1, mix(c0, c1, i / (steps - 1)), None)

    def final(self, w=CW, h=CH):
        return self.im.resize((w, h), Image.LANCZOS)


# ============================================================ people
SKIN = (248, 226, 196)
HERO = dict(top=(76, 160, 124), pants=(52, 66, 98), hair="tuft", skin=SKIN, shoes=(245, 245, 240), hcol=(92, 64, 44))
PEOPLE = [
    dict(top=(70, 110, 190), pants=(60, 60, 70), hair="short", hcol=(40, 34, 30)),
    dict(top=(220, 90, 100), pants=(70, 80, 120), hair="long", hcol=(110, 70, 40)),
    dict(top=(240, 240, 235), pants=(90, 110, 150), hair="bun", hcol=(150, 100, 60)),
    dict(top=(110, 90, 160), pants=(40, 40, 50), hair="long", hcol=(40, 30, 60)),
    dict(top=(210, 170, 70), pants=(60, 60, 60), hair="cap", hcol=(60, 50, 40)),
    dict(top=(90, 90, 100), pants=(50, 60, 90), hair="short", hcol=(170, 150, 120)),
    dict(top=(200, 120, 60), pants=(50, 50, 70), hair="bald", hcol=(0, 0, 0)),
    dict(top=(120, 170, 200), pants=(70, 70, 80), hair="bun", hcol=(60, 40, 30)),
]


def person(D, cx, fy, s=1.0, expr="neutral", pose="idle", look=(HERO), blink=False, flip=False, canister=None):
    lk = dict(HERO); lk.update(look)
    top, pants, skin = lk["top"], lk["pants"], lk.get("skin", SKIN)
    dark = mix(top, (0, 0, 0), 0.18)
    S = lambda v: v * s
    # ---- legs
    lx = S(26)
    if pose == "walk":
        legs = [((cx - S(10), fy - S(120)), (cx - S(48), fy - S(8))), ((cx + S(10), fy - S(120)), (cx + S(44), fy - S(8)))]
    else:
        legs = [((cx - lx, fy - S(120)), (cx - lx, fy - S(8))), ((cx + lx, fy - S(120)), (cx + lx, fy - S(8)))]
    for a, b in legs:
        D.thick([a, b], pants, S(36), ow=S(3))
    for a, b in legs:
        D.ell(b[0] + S(6), fy - S(6), S(26), S(12), lk.get("shoes", (245, 245, 240)), OUT, S(3))
    # ---- arms (behind torso parts drawn after for front feel)
    shL, shR = (cx - S(58), fy - S(232)), (cx + S(58), fy - S(232))
    arms = {
        "idle": [(shL, (cx - S(80), fy - S(175)), (cx - S(78), fy - S(122))), (shR, (cx + S(80), fy - S(175)), (cx + S(78), fy - S(122)))],
        "walk": [(shL, (cx - S(84), fy - S(180)), (cx - S(60), fy - S(125))), (shR, (cx + S(84), fy - S(180)), (cx + S(100), fy - S(130)))],
        "arms": [(shL, (cx - S(130), fy - S(235)), (cx - S(195), fy - S(240))), (shR, (cx + S(130), fy - S(235)), (cx + S(195), fy - S(240)))],
        "point": [(shL, (cx - S(80), fy - S(175)), (cx - S(78), fy - S(122))), (shR, (cx + S(120), fy - S(250)), (cx + S(185), fy - S(300)))],
        "hold": [(shL, (cx - S(125), fy - S(300)), (cx - S(72), fy - S(372))), (shR, (cx + S(125), fy - S(300)), (cx + S(72), fy - S(372)))],
        "carry": [(shL, (cx - S(84), fy - S(180)), (cx - S(86), fy - S(128))), (shR, (cx + S(84), fy - S(180)), (cx + S(86), fy - S(128)))],
        "nose": [(shL, (cx - S(80), fy - S(175)), (cx - S(78), fy - S(122))), (shR, (cx + S(95), fy - S(215)), (cx + S(18), fy - S(298)))],
        "wave": [(shL, (cx - S(80), fy - S(175)), (cx - S(78), fy - S(122))), (shR, (cx + S(130), fy - S(290)), (cx + S(140), fy - S(395)))],
    }[pose]
    if flip:
        arms = [tuple((2 * cx - x, y) for x, y in arm) for arm in arms[::-1]]
    # torso
    D.rect(cx - S(66), fy - S(255), cx + S(66), fy - S(105), top, OUT, S(3), r=S(34))
    D.rect(cx - S(66), fy - S(130), cx + S(66), fy - S(105), dark, OUT, S(3), r=S(8))
    D.rect(cx - S(36), fy - S(175), cx + S(36), fy - S(138), dark, OUT, S(2.5), r=S(10))
    D.line([(cx - S(14), fy - S(250)), (cx - S(16), fy - S(205))], (250, 250, 245), S(4))
    D.line([(cx + S(14), fy - S(250)), (cx + S(16), fy - S(205))], (250, 250, 245), S(4))
    for sh, el, hd in arms:
        D.thick([sh, el, hd], top, S(32), ow=S(3))
        D.ell(hd[0], hd[1], S(17), S(17), skin, OUT, S(3))
    if pose == "carry":
        for hx in (arms[0][2][0], arms[1][2][0]):
            c = canister or (70, 130, 210)
            D.rect(hx - S(32), fy - S(115), hx + S(32), fy - S(28), c, OUT, S(3), r=S(8))
            D.rect(hx - S(10), fy - S(128), hx + S(10), fy - S(112), (240, 240, 240), OUT, S(2))
    # ---- head
    hx, hy, r = cx, fy - S(330), S(82)
    if lk["hair"] == "long":
        D.rect(hx - S(92), hy - S(40), hx + S(92), hy + S(70), lk["hcol"], OUT, S(3), r=S(40))
    D.ell(hx - r + S(2), hy + S(8), S(14), S(18), skin, OUT, S(3))
    D.ell(hx + r - S(2), hy + S(8), S(14), S(18), skin, OUT, S(3))
    D.ell(hx, hy, r, r, skin, OUT, S(3.5))
    hc = lk["hcol"]
    if lk["hair"] == "tuft":
        for a in (-0.35, 0, 0.35):
            D.line([(hx + math.sin(a) * r * 0.95, hy - math.cos(a) * r * 0.95),
                    (hx + math.sin(a) * r * 1.22 + S(8), hy - math.cos(a) * r * 1.2)], OUT, S(4))
    elif lk["hair"] in ("short", "long", "bun"):
        D.d.chord([(hx - r) * D.k, (hy - r) * D.k, (hx + r) * D.k, (hy + r) * D.k], 185, 355, fill=hc, outline=OUT,
                  width=int(S(3.5) * D.k))
        if lk["hair"] == "bun":
            D.ell(hx, hy - r - S(14), S(30), S(26), hc, OUT, S(3))
    elif lk["hair"] == "cap":
        D.d.chord([(hx - r) * D.k, (hy - r) * D.k, (hx + r) * D.k, (hy + r) * D.k], 190, 350, fill=top, outline=OUT,
                  width=int(S(3.5) * D.k))
        D.rect(hx, hy - S(34), hx + r + S(40), hy - S(22), top, OUT, S(3), r=S(6))
    face(D, hx, hy + S(6), s, expr, blink)


def face(D, x, y, s, expr, blink):
    S = lambda v: v * s
    ex = S(28)
    big = expr == "shocked"
    for sgn in (-1, 1):
        cx = x + sgn * ex
        if blink or expr in ("tired",):
            if blink:
                D.line([(cx - S(10), y), (cx + S(10), y)], OUT, S(4))
            else:
                D.ell(cx, y + S(2), S(9), S(9), (30, 30, 35), None)
                D.rect(cx - S(12), y - S(12), cx + S(12), y - S(1), SKIN, None)
                D.line([(cx - S(12), y - S(1)), (cx + S(12), y - S(1))], OUT, S(3.5))
        elif expr in ("sick", "suspicious") :
            D.ell(cx, y + S(2), S(9), S(8), (30, 30, 35), None)
            D.line([(cx - S(12), y - S(4)), (cx + S(12), y - S(4))], OUT, S(3.5))
        else:
            rx, ry = (S(11), S(15)) if big else (S(9), S(12))
            D.ell(cx, y, rx, ry, (30, 30, 35), None)
            D.ell(cx + S(3), y - S(4), S(3.2), S(3.2), (255, 255, 255), None)
        # brows
        by = y - S(26)
        if expr in ("sad", "worried", "cold"):
            D.line([(cx - S(12), by + sgn * -S(0) + (S(0) if sgn < 0 else S(6))), (cx + S(12), by + (S(6) if sgn < 0 else S(0)))], OUT, S(4))
        elif expr == "angry":
            D.line([(cx - S(12), by + (S(0) if sgn < 0 else S(8))), (cx + S(12), by + (S(8) if sgn < 0 else S(0)))], OUT, S(4.5))
        elif expr == "shocked":
            D.arc(cx, by - S(4), S(12), S(6), 200, 340, OUT, S(4))
        elif expr == "suspicious" and sgn > 0:
            D.line([(cx - S(12), by - S(6)), (cx + S(12), by - S(10))], OUT, S(4))
        elif expr == "happy":
            D.arc(cx, by + S(2), S(12), S(6), 200, 340, OUT, S(4))
        else:
            D.line([(cx - S(11), by + S(2)), (cx + S(11), by + S(2))], OUT, S(4))
    my = y + S(36)
    if expr == "happy":
        D.d.chord([(x - S(22)) * D.k, (my - S(18)) * D.k, (x + S(22)) * D.k, (my + S(14)) * D.k], 0, 180,
                  fill=(150, 60, 60), outline=OUT, width=int(S(3) * D.k))
    elif expr == "shocked":
        D.ell(x, my + S(4), S(13), S(17), (120, 50, 50), OUT, S(3))
    elif expr in ("sad", "tired"):
        D.arc(x, my + S(12), S(16), S(10), 200, 340, OUT, S(4))
    elif expr == "angry":
        D.line([(x - S(16), my + S(4)), (x + S(16), my + S(4))], OUT, S(4.5))
    elif expr in ("worried", "sick"):
        D.line([(x - S(16), my + S(4)), (x - S(5), my), (x + S(5), my + S(6)), (x + S(16), my + S(2))], OUT, S(4))
        if expr == "sick":
            for sgn in (-1, 1):
                D.ell(x + sgn * S(48), y + S(22), S(14), S(8), (170, 210, 140), None)
    elif expr == "cold":
        D.rect(x - S(17), my - S(5), x + S(17), my + S(9), (250, 250, 250), OUT, S(3), r=S(3))
        D.line([(x - S(17), my + S(2)), (x + S(17), my + S(2))], OUT, S(2))
        for sgn in (-1, 1):
            D.ell(x + sgn * S(48), y + S(22), S(14), S(8), (170, 200, 240), None)
    elif expr == "suspicious":
        D.line([(x - S(4), my + S(2)), (x + S(18), my - S(2))], OUT, S(4))
    else:
        D.line([(x - S(12), my + S(2)), (x + S(12), my + S(2))], OUT, S(4))
    if expr == "happy":
        for sgn in (-1, 1):
            D.ell(x + sgn * S(50), y + S(22), S(13), S(7), (250, 180, 170), None)


# ============================================================ shared scenery
SKY = ((178, 210, 220), (222, 236, 236))
SKY_HOT = ((214, 200, 170), (240, 226, 196))
SKY_NIGHT = ((22, 34, 66), (52, 70, 110))
SKY_DUST = ((200, 170, 130), (226, 200, 160))
BEIGE = (243, 233, 207)
WATER = ((92, 160, 186), (60, 124, 158))


def sky(D, y1, kind="day", sun=None, clouds=True, seed=0):
    c = {"day": SKY, "hot": SKY_HOT, "night": SKY_NIGHT, "dust": SKY_DUST}[kind]
    D.vgrad(0, 0, D.w, y1, c[0], c[1])
    rnd = random.Random(seed)
    if kind == "night":
        for _ in range(260):
            x, y = rnd.uniform(0, D.w), rnd.uniform(0, y1 * 0.95)
            r = rnd.choice((1.2, 1.6, 2.2, 3))
            D.ell(x, y, r, r, (255, 252, 230), None)
        D.ell(D.w * 0.78, y1 * 0.22, 42, 42, (250, 246, 220), None)
        return
    if sun:
        D.ell(sun[0], sun[1], 70, 70, (255, 244, 200), None)
        D.ell(sun[0], sun[1], 52, 52, (255, 232, 160), None)
    if clouds and kind == "day":
        for _ in range(4):
            x, y = rnd.uniform(100, D.w - 100), rnd.uniform(60, y1 * 0.6)
            cloud(D, x, y, rnd.uniform(0.7, 1.3))


def cloud(D, x, y, s=1.0, col=(250, 252, 252)):
    for dx, dy, r in ((-60, 10, 40), (-15, -12, 55), (40, 4, 42), (80, 16, 30)):
        D.ell(x + dx * s, y + dy * s, r * s, r * s * 0.8, col, None)
    D.rect(x - 90 * s, y + 8 * s, x + 105 * s, y + 38 * s, col, None, r=15 * s)


def building(D, x0, x1, ytop, ybot, col, win=(120, 170, 190), rows=None, seed=0, lit=False, sign=None):
    D.rect(x0, ytop, x1, ybot, col, OUT, 3)
    w = x1 - x0
    nc = max(2, int(w / 46))
    nr = rows or max(3, int((ybot - ytop) / 44))
    rnd = random.Random(seed)
    cw = w / nc
    rh = (ybot - ytop - 30) / nr
    for i in range(nr):
        for j in range(nc):
            wx, wy = x0 + j * cw + cw * 0.22, ytop + 20 + i * rh
            c = win
            if lit and rnd.random() < 0.35: c = (250, 220, 130)
            D.rect(wx, wy, wx + cw * 0.56, wy + rh * 0.55, c, None)
    if sign:
        D.rect(x0 + w * 0.2, ytop - 34, x1 - w * 0.2, ytop - 4, (60, 72, 84), OUT, 2, r=4)
        D.text((x0 + x1) / 2, ytop - 19, sign, 18, (240, 240, 240))


def skyline(D, y, seed=1, col=(170, 190, 200), n=22, hmax=200, x0=0, x1=None, lit=False):
    rnd = random.Random(seed)
    x1 = x1 if x1 is not None else D.w
    x = x0
    while x < x1:
        w = rnd.uniform(40, 110)
        h = rnd.uniform(40, hmax)
        D.rect(x, y - h, x + w, y, col, None)
        for i in range(int(h / 22)):
            for j in range(int(w / 20)):
                if rnd.random() < 0.6:
                    c = (250, 220, 140) if lit and rnd.random() < 0.3 else mix(col, (255, 255, 255), 0.35)
                    D.rect(x + 5 + j * 20, y - h + 8 + i * 22, x + 13 + j * 20, y - h + 18 + i * 22, c, None)
        x += w + rnd.uniform(-5, 10)


def ship(D, x, y, s=1.0, tilt=0.0, kind="cargo", seed=0):
    """Ship centred at x with waterline at y. tilt in degrees (positive = leaning right)."""
    sub = Dr(int(520 * s) + 40, int(300 * s) + 40, D.k, bg=(0, 0, 0))
    sub.im = Image.new("RGBA", sub.im.size, (0, 0, 0, 0)); sub.d = ImageDraw.Draw(sub.im)
    w, h = 520 * s, 300 * s
    ox, wl = 20, 20 + h * 0.62
    rnd = random.Random(seed)
    if kind == "cargo":
        sub.poly([(ox, wl - 70 * s), (ox + w, wl - 70 * s), (ox + w - 40 * s, wl + 50 * s), (ox + 30 * s, wl + 50 * s)], (66, 82, 102))
        sub.poly([(ox + 8 * s, wl + 5 * s), (ox + w - 6 * s, wl + 5 * s), (ox + w - 40 * s, wl + 50 * s), (ox + 30 * s, wl + 50 * s)], (190, 70, 60))
        cols = [(210, 90, 70), (70, 140, 190), (230, 180, 70), (90, 170, 120), (230, 230, 225)]
        for i in range(8):
            for j in range(rnd.randint(1, 3)):
                sub.rect(ox + 110 * s + i * 46 * s, wl - 70 * s - (j + 1) * 34 * s, ox + 150 * s + i * 46 * s,
                         wl - 70 * s - j * 34 * s, rnd.choice(cols), OUT, 2)
        sub.rect(ox + 20 * s, wl - 170 * s, ox + 95 * s, wl - 70 * s, (240, 240, 236), OUT, 3)
        for i in range(3):
            sub.rect(ox + 30 * s, wl - 160 * s + i * 30 * s, ox + 85 * s, wl - 145 * s + i * 30 * s, (110, 160, 190), None)
    elif kind == "boat":
        sub.poly([(ox + 120 * s, wl - 40 * s), (ox + 400 * s, wl - 40 * s), (ox + 370 * s, wl + 20 * s), (ox + 150 * s, wl + 20 * s)], (240, 240, 236))
        sub.rect(ox + 200 * s, wl - 100 * s, ox + 300 * s, wl - 40 * s, (210, 225, 230), OUT, 3)
        sub.line([(ox + 250 * s, wl - 100 * s), (ox + 250 * s, wl - 170 * s)], OUT, 4)
    elif kind == "sail":
        sub.poly([(ox + 60 * s, wl - 50 * s), (ox + 460 * s, wl - 60 * s), (ox + 400 * s, wl + 40 * s), (ox + 110 * s, wl + 40 * s)], (120, 86, 60))
        for mx in (170, 280, 380):
            sub.line([(ox + mx * s, wl - 50 * s), (ox + mx * s, wl - 230 * s)], (90, 64, 44), 7 * s)
            sub.line([(ox + (mx - 50) * s, wl - 180 * s), (ox + (mx + 50) * s, wl - 180 * s)], (90, 64, 44), 4 * s)
        for k in range(8):
            sub.line([(ox + (90 + k * 45) * s, wl - 30 * s), (ox + (100 + k * 45) * s, wl + 20 * s)], (90, 64, 44), 3 * s)
    elif kind == "sub":
        sub.ell(ox + w / 2, wl, w * 0.45, 46 * s, (80, 90, 96))
        sub.rect(ox + w * 0.42, wl - 100 * s, ox + w * 0.56, wl - 30 * s, (80, 90, 96), OUT, 3, r=10 * s)
    img = sub.im.rotate(-tilt, resample=Image.BICUBIC, expand=False, center=(ox * D.k + w / 2 * D.k, wl * D.k))
    D.im.paste(img, (int((x - ox - w / 2) * D.k), int((y - wl) * D.k)), img)


def fish_shape(D, x, y, s=1.0, bones=False, col=(170, 186, 196)):
    if bones:
        D.line([(x - 30 * s, y), (x + 26 * s, y)], (236, 232, 220), 3 * s)
        for i in range(5):
            xx = x - 18 * s + i * 9 * s
            D.line([(xx, y - 10 * s), (xx, y + 10 * s)], (236, 232, 220), 2.5 * s)
        D.ell(x + 30 * s, y, 9 * s, 8 * s, (236, 232, 220), None)
        return
    D.ell(x, y, 26 * s, 10 * s, col, OUT, 2)
    D.poly([(x - 24 * s, y), (x - 40 * s, y - 10 * s), (x - 40 * s, y + 10 * s)], col, OUT, 2)
    D.ell(x + 14 * s, y - 2 * s, 2.5 * s, 2.5 * s, OUT, None)


def railing(D, y, col=(90, 110, 120)):
    D.rect(0, y, D.w, y + 10, col, OUT, 2)
    D.rect(0, y + 44, D.w, y + 50, col, None)
    for x in range(0, D.w, 70):
        D.rect(x, y, x + 8, y + 80, col, None)


def lamp(D, x, ybot, h=330, lit=False):
    D.rect(x - 6, ybot - h, x + 6, ybot, (70, 84, 96), OUT, 2)
    D.rect(x - 6, ybot - h, x + 60, ybot - h + 10, (70, 84, 96), OUT, 2)
    D.ell(x + 55, ybot - h + 18, 16, 10, (255, 236, 160) if lit else (230, 230, 220), OUT, 2)


def badge_img(text, col):
    cols = {"green": (60, 150, 80), "blue": (50, 110, 180), "orange": (220, 120, 40), "red": (200, 60, 60)}
    c = cols.get(col, col if isinstance(col, tuple) else (60, 150, 80))
    f = font(44, FONT_BLACK)
    tw = f.getbbox(text)[2]
    im = Image.new("RGBA", (tw + 60, 84), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([3, 3, tw + 56, 80], 12, fill=c + (255,), outline=(255, 255, 255, 255), width=4)
    d.text((tw / 2 + 30, 42), text, font=f, fill=(255, 255, 255), anchor="mm")
    return im
