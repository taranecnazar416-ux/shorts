"""Scene painters. Each takes (D, o) where o is the option dict of a shot and returns
the floor y where the hero stands (or None). Hero is drawn by the caller."""
import math, random
from PIL import Image, ImageDraw, ImageFilter
from art import *

HOR = 470          # horizon y for outdoor scenes


def f(o, k, d=0.0):
    try: return float(o.get(k, d))
    except ValueError: return d


def tint(D, col, a):
    ov = Image.new("RGB", D.im.size, col)
    D.im = Image.blend(D.im, ov, a)
    D.d = ImageDraw.Draw(D.im)


# ------------------------------------------------------------------ coast / promenade
def coast(D, o, people=True):
    lvl = f(o, "lvl", 1)
    night = o.get("night") == "1"
    dust = o.get("dust") == "1"
    salt = o.get("salt") == "1"
    seed = int(f(o, "seed", 3))
    sky(D, HOR + 2, "night" if night else ("dust" if dust else "day"), sun=None if night else (1650, 170), seed=seed)
    # distant hills / far shore
    D.poly([(1300, HOR), (1450, HOR - 60), (1600, HOR - 30), (1800, HOR - 80), (2112, HOR - 20), (2112, HOR)],
           (150, 176, 178) if not night else (40, 56, 80), None)
    prom = 780
    wl = prom - (prom - HOR) * (1 - lvl) if lvl > 0 else HOR
    # sea bed (exposed)
    bed0, bed1 = ((236, 234, 226), (214, 210, 198)) if salt else ((150, 132, 104), (124, 104, 80))
    if night: bed0, bed1 = mix(bed0, (20, 30, 60), 0.6), mix(bed1, (20, 30, 60), 0.6)
    D.vgrad(0, HOR, D.w, prom, bed0, bed1, 40)
    rnd = random.Random(seed)
    if lvl < 1:
        for _ in range(40):
            x, y = rnd.uniform(0, D.w), rnd.uniform(wl + 5, prom)
            if y > wl:
                D.ell(x, y, rnd.uniform(20, 70), rnd.uniform(4, 10), mix(bed1, (90, 80, 60), 0.3) if not salt else (200, 198, 188), None)
        if salt:
            for _ in range(60):
                x, y = rnd.uniform(0, D.w), rnd.uniform(max(wl, HOR) + 4, prom)
                D.line([(x, y), (x + rnd.uniform(-60, 60), y + rnd.uniform(-6, 6))], (190, 186, 176), 2)
    if lvl > 0:
        w0, w1 = WATER
        if night: w0, w1 = (30, 50, 90), (24, 40, 76)
        D.vgrad(0, HOR, D.w, wl, w0, w1, 30)
        for i in range(14):
            y = HOR + 12 + i * (wl - HOR) / 14
            for j in range(6):
                x = rnd.uniform(0, D.w)
                D.line([(x, y), (x + rnd.uniform(30, 90), y)], mix(w0, (255, 255, 255), 0.35), 2)
        D.line([(0, wl), (D.w, wl)], mix(w1, (255, 255, 255), 0.5), 4)
    else:
        # abyss edge: haze beyond the old shelf
        D.vgrad(0, HOR - 40, D.w, HOR + 30, mix(bed0, (230, 220, 200), 0.6), bed0, 10)
    # ships
    ns = int(f(o, "ships", 0))
    spots = [(500, 0.62), (1150, 0.5), (1650, 0.72), (850, 0.35)]
    for i in range(ns):
        x, fr = spots[i % 4]
        y = HOR + (prom - HOR) * fr
        s = 0.35 + 0.5 * fr
        aground = y > wl - 5
        ship(D, x, y, s, tilt=(-14 if i % 2 else 11) if aground else 0, kind="cargo" if i % 2 == 0 else "boat", seed=i)
    if o.get("fish") == "1" and lvl < 1:
        for _ in range(45):
            x, y = rnd.uniform(0, D.w), rnd.uniform(max(wl, HOR) + 10, prom - 10)
            fish_shape(D, x, y, 0.5 + 0.5 * (y - HOR) / (prom - HOR))
    # side buildings
    building(D, -20, 260, 40, prom + 30, (236, 222, 190), seed=1, lit=night)
    building(D, 1880, 2140, 120, prom + 30, (196, 214, 222), win=(130, 176, 200), seed=2, lit=night)
    # promenade
    pv = (214, 204, 182) if not night else (70, 76, 96)
    D.rect(0, prom, D.w, CH, pv, None)
    for x in range(-200, D.w + 200, 140):
        D.line([(x, prom + 80), (x - 120, CH)], mix(pv, OUT, 0.15), 2)
    D.line([(0, 960), (D.w, 960)], mix(pv, OUT, 0.15), 2)
    railing(D, prom - 70, (88, 108, 118))
    for x in (380, 1500):
        lamp(D, x, prom + 20, lit=night)
    if o.get("crowd") == "1" and people:
        for i, x in enumerate(range(300, 1900, 150)):
            if abs(x - f(o, "x", 0.5) * CW) < 160: continue
            person(D, x + rnd.uniform(-30, 30), prom + 70, 0.55, rnd.choice(["happy", "neutral", "shocked"]),
                   rnd.choice(["idle", "point", "idle"]), PEOPLE[i % len(PEOPLE)], flip=rnd.random() < .5)
    if night: tint(D, (20, 30, 70), 0.25)
    if dust: tint(D, (200, 160, 110), 0.28)
    return 1050


# ------------------------------------------------------------------ interiors
def wall(D, col=(242, 232, 206), floor=(196, 150, 110), fy=900):
    D.rect(0, 0, D.w, fy, col, None)
    D.rect(0, fy - 22, D.w, fy, mix(col, OUT, 0.15), None)
    D.rect(0, fy, D.w, CH, floor, None)
    for i in range(12):
        y = fy + 14 + i * i * 2.4
        D.line([(0, y), (D.w, y)], mix(floor, OUT, 0.12), 2)


def window_scene(D, o):
    fy = 930
    wall(D, (240, 230, 204), (180, 140, 104), fy)
    # window with coast view
    x0, y0, x1, y1 = 260, 120, 1360, 780
    sub = Dr(CW, CH, 1)
    oo = dict(o); oo["crowd"] = "0"
    coast(sub, oo, people=False)
    view = sub.im.crop((300, 250, 1900, 1100)).resize((int((x1 - x0) * D.k), int((y1 - y0) * D.k)), Image.LANCZOS)
    D.im.paste(view, (int(x0 * D.k), int(y0 * D.k)))
    D.rect(x0 - 24, y0 - 24, x1 + 24, y1 + 24, None, (250, 246, 236), 24)
    D.rect(x0 - 36, y0 - 36, x1 + 36, y1 + 36, None, OUT, 3)
    for xx in (x0 + (x1 - x0) / 3, x0 + 2 * (x1 - x0) / 3):
        D.rect(xx - 9, y0, xx + 9, y1, (250, 246, 236), OUT, 2)
    D.rect(x0 - 60, y1 + 24, x1 + 60, y1 + 50, (250, 246, 236), OUT, 3)
    if o.get("dust") == "1":
        for i in range(6):
            D.line([(x0 + 40 + i * 190, y0), (x0 + 200 + i * 190, y1)], (230, 220, 190), 10)
    # desk + laptop + plant + shelf
    D.rect(1480, 640, 1960, 670, (150, 110, 80), OUT, 3)
    D.rect(1510, 670, 1530, fy + 20, (130, 96, 70), OUT, 2)
    D.rect(1910, 670, 1930, fy + 20, (130, 96, 70), OUT, 2)
    D.poly([(1600, 640), (1760, 640), (1780, 560), (1620, 560)], (110, 120, 136))
    D.rect(1590, 636, 1790, 644, (90, 100, 116), OUT, 2)
    D.rect(1860, 560, 1920, 640, (230, 110, 80), OUT, 3, r=8)
    for a in (-0.6, -0.2, 0.2, 0.6):
        D.line([(1890, 560), (1890 + math.sin(a) * 70, 560 - math.cos(a) * 80)], (80, 150, 90), 10)
    D.rect(1500, 260, 1900, 280, (150, 110, 80), OUT, 3)
    rnd = random.Random(5)
    x = 1520
    while x < 1880:
        w = rnd.uniform(16, 30)
        D.rect(x, 170 + rnd.uniform(0, 30), x + w, 260, rnd.choice([(200, 90, 80), (80, 120, 170), (230, 190, 80), (100, 160, 120)]), OUT, 2)
        x += w + 2
    D.rect(1560, 350, 1720, 480, (250, 250, 245), OUT, 3)
    D.rect(1560, 350, 1720, 380, (200, 70, 70), OUT, 3)
    for i in range(3):
        for j in range(4):
            D.rect(1572 + j * 37, 392 + i * 28, 1596 + j * 37, 410 + i * 28, (220, 220, 214), None)
    # rug
    D.ell(1000, fy + 140, 620, 70, (120, 160, 160), OUT, 3)
    if o.get("night") == "1":
        tint(D, (20, 30, 70), 0.35)
    return fy + 120


def room(D, o):
    fy = 930
    dark = o.get("dark") == "1"
    wall(D, (236, 226, 200), (170, 130, 96), fy)
    # small window
    D.rect(1650, 140, 1990, 520, (190, 214, 222), OUT, 3)
    skyline(D, 520, seed=4, col=(160, 186, 196), x0=1650, x1=1990, hmax=230)
    D.rect(1636, 126, 2004, 534, None, (250, 246, 236), 16)
    D.rect(1812, 140, 1828, 520, (250, 246, 236), OUT, 2)
    # sofa
    D.rect(80, 700, 620, 900, (110, 150, 160), OUT, 3, r=30)
    D.rect(80, 620, 620, 740, (120, 162, 172), OUT, 3, r=30)
    D.rect(120, 900, 150, 940, OUT, None); D.rect(550, 900, 580, 940, OUT, None)
    tv = o.get("tv")
    if tv:
        D.rect(780, 760, 1280, 900, (150, 110, 80), OUT, 3)
        D.rect(760, 380, 1300, 720, (40, 46, 56), OUT, 4, r=10)
        D.rect(780, 400, 1280, 700, (80, 140, 190), None)
        D.vgrad(780, 400, 1280, 560, (110, 170, 210), (80, 140, 190), 10)
        D.rect(780, 600, 1280, 700, (190, 40, 50), None)
        D.text(1030, 650, tv.replace("_", " "), 30 if len(tv) < 18 else 24)
        D.rect(790, 410, 900, 440, (190, 40, 50), None)
        D.text(845, 425, "НОВОСТИ", 17)
        D.rect(1020, 720, 1040, 760, OUT, None)
    else:
        D.rect(820, 300, 1180, 540, (200, 220, 222), OUT, 6)
        D.poly([(840, 520), (960, 380), (1050, 480), (1100, 420), (1160, 520)], (120, 160, 120), None)
    if o.get("tap") == "1":
        D.rect(1300, 640, 1640, fy + 10, (230, 232, 230), OUT, 3)
        D.rect(1280, 620, 1660, 650, (200, 204, 206), OUT, 3)
        D.rect(1440, 540, 1456, 620, (170, 176, 180), OUT, 2)
        D.rect(1440, 540, 1520, 556, (170, 176, 180), OUT, 2)
        D.ell(1520, 575, 5, 8, (120, 180, 230), None)
        for i, x in enumerate((1330, 1380, 1580)):
            D.rect(x, 540 + i * 10, x + 36, 620, (180, 220, 240), OUT, 2, r=6)
    if dark:
        tint(D, (10, 14, 30), 0.55)
    return fy + 110


def tvclose(D, o):
    wall(D, (232, 222, 196), (170, 130, 96), 1010)
    D.rect(300, 90, 1812, 960, (36, 40, 48), OUT, 5, r=18)
    x0, y0, x1, y1 = 340, 130, 1772, 920
    D.vgrad(x0, y0, x1, y1, (110, 170, 210), (70, 120, 170), 20)
    # picture: sea dropping
    D.rect(x0, 560, x1, 700, (150, 130, 100), None)
    D.rect(x0, 520, x1, 560, (70, 130, 170), None)
    for i in range(3):
        D.line([(x0 + 200 + i * 400, 470), (x0 + 200 + i * 400, 600)], (255, 255, 255), 6)
        D.poly([(x0 + 180 + i * 400, 590), (x0 + 220 + i * 400, 590), (x0 + 200 + i * 400, 625)], (255, 255, 255), None)
    D.rect(x0, 740, x1, 860, (190, 40, 50), None)
    D.text((x0 + x1) / 2, 800, o.get("text", "").replace("_", " "), 64, path=FONT_BLACK)
    D.rect(x0, 860, x1, 920, (30, 34, 44), None)
    D.text(x0 + 30, 890, "СРОЧНО  •  ПРЯМОЙ ЭФИР  •  СРОЧНО  •  ПРЯМОЙ ЭФИР", 26, anchor="lm")
    D.rect(x0 + 30, 160, x0 + 250, 220, (190, 40, 50), None)
    D.text(x0 + 140, 190, "НОВОСТИ", 32, path=FONT_BLACK)
    return None


def calendar(D, o):
    D.rect(0, 0, D.w, D.h, (246, 238, 212), None)
    for x in range(0, D.w, 70):
        D.line([(x, 0), (x, D.h)], (236, 226, 198), 2)
    for y in range(0, D.h, 70):
        D.line([(0, y), (D.w, y)], (236, 226, 198), 2)
    x0, y0 = 360, 200
    D.rect(x0, y0, x0 + 560, y0 + 620, (252, 250, 244), OUT, 4, r=10)
    D.rect(x0, y0, x0 + 560, y0 + 110, (214, 70, 64), OUT, 4, r=10)
    for i in range(7):
        D.ell(x0 + 60 + i * 74, y0 - 4, 10, 18, (200, 200, 200), OUT, 3)
    D.text(x0 + 280, y0 + 58, o.get("month", "ИЮНЬ"), 52, path=FONT_BLACK)
    for r in range(5):
        for c in range(7):
            n = r * 7 + c + 1
            if n > 30: continue
            D.text(x0 + 50 + c * 77, y0 + 170 + r * 95, str(n), 30, (120, 120, 120) if c < 5 else (214, 70, 64))
    D.text(1450, 520, o.get("big", "").replace("_", " "), 150, (200, 56, 50), path=FONT_BLACK)
    return None


ICON_COL = {"blue": (70, 120, 200), "red": (200, 70, 60), "orange": (226, 130, 50), "green": (70, 160, 100), "gray": (120, 130, 140)}


def icon(D, o):
    c = ICON_COL.get(o.get("col", "blue"), (70, 120, 200))
    D.rect(0, 0, D.w, D.h, mix(c, (30, 40, 60), 0.35), None)
    cx, cy = 720, 594
    for i in range(36):
        a0, a1 = i * 10, i * 10 + 5
        pts = [(cx, cy)] + [(cx + 2400 * math.cos(math.radians(a)), cy + 2400 * math.sin(math.radians(a))) for a in (a0, a1)]
        D.poly(pts, mix(c, (255, 255, 255), 0.12), None)
    D.ell(cx, cy, 330, 330, mix(c, (255, 255, 255), 0.25), None)
    draw_obj(D, o.get("obj", "drop"), cx, cy)
    big = o.get("big", "").replace("_", " ")
    if big:
        size = 220 if len(big) <= 4 else (170 if len(big) <= 6 else 120)
        D.text(1500, cy, big, size, (255, 255, 255), path=FONT_BLACK, stroke=8, sc=OUT)
    return None


def draw_obj(D, obj, x, y):
    if obj == "drop":
        D.poly([(x, y - 230), (x - 150, y + 20), (x + 150, y + 20)], (90, 170, 230), None)
        D.ell(x, y + 60, 155, 150, (90, 170, 230), OUT, 6)
        D.poly([(x, y - 230), (x - 152, y + 40), (x + 152, y + 40)], (90, 170, 230), None)
        D.line([(x, y - 230), (x - 152, y + 40)], OUT, 6); D.line([(x, y - 230), (x + 152, y + 40)], OUT, 6)
        D.ell(x - 60, y + 30, 26, 50, (200, 230, 250), None)
    elif obj == "wave":
        for i in range(3):
            yy = y - 120 + i * 110
            pts = [(x - 260 + k * 10, yy + 30 * math.sin(k * 0.35)) for k in range(53)]
            D.line(pts, (240, 250, 255), 26)
        D.line([(x + 200, y - 200), (x + 200, y + 200)], (255, 255, 255), 14)
        D.poly([(x + 160, y + 190), (x + 240, y + 190), (x + 200, y + 260)], (255, 255, 255), None)
    elif obj == "watch":
        D.rect(x - 70, y - 300, x + 70, y + 300, (150, 100, 60), OUT, 6, r=20)
        D.ell(x, y, 190, 190, (230, 200, 120), OUT, 8)
        D.ell(x, y, 160, 160, (252, 250, 240), OUT, 4)
        for i in range(12):
            a = i * math.pi / 6
            D.line([(x + 135 * math.cos(a), y + 135 * math.sin(a)), (x + 150 * math.cos(a), y + 150 * math.sin(a))], OUT, 6)
        D.line([(x, y), (x, y - 110)], OUT, 10); D.line([(x, y), (x + 80, y + 30)], OUT, 10)
        D.ell(x, y, 14, 14, (200, 60, 50), None)
    elif obj == "ship":
        ship(D, x, y + 80, 1.0, 0, "cargo")
    elif obj == "salt":
        D.poly([(x - 260, y + 200), (x, y - 120), (x + 260, y + 200)], (250, 250, 250))
        for i in range(40):
            r = random.Random(i)
            D.ell(x + r.uniform(-200, 200), y + r.uniform(0, 190), 6, 6, (220, 224, 228), None)
        D.rect(x - 70, y - 300, x + 70, y - 140, (240, 240, 245), OUT, 5, r=20)
        D.rect(x - 70, y - 330, x + 70, y - 280, (170, 176, 186), OUT, 5, r=12)
    elif obj == "cloud":
        cloud(D, x, y - 40, 2.4, (250, 252, 255))
        for i in range(5):
            D.line([(x - 160 + i * 80, y + 90), (x - 180 + i * 80, y + 160)], (130, 190, 240), 12)
        D.line([(x - 260, y + 260), (x + 260, y - 280)], (220, 60, 50), 30)
    elif obj == "sun":
        for i in range(12):
            a = i * math.pi / 6
            D.line([(x + 170 * math.cos(a), y + 170 * math.sin(a)), (x + 270 * math.cos(a), y + 270 * math.sin(a))], (255, 210, 90), 28)
        D.ell(x, y, 150, 150, (255, 210, 90), OUT, 6)
    elif obj == "thermo":
        D.rect(x - 50, y - 300, x + 50, y + 150, (250, 250, 250), OUT, 6, r=50)
        D.ell(x, y + 190, 95, 95, (220, 60, 50), OUT, 6)
        D.rect(x - 22, y - 200, x + 22, y + 150, (220, 60, 50), None)
        for i in range(8):
            D.line([(x + 50, y - 260 + i * 50), (x + 90, y - 260 + i * 50)], (250, 250, 250), 6)
    elif obj == "oxygen":
        for dx, dy, r in ((0, 0, 170), (-200, -170, 80), (190, -200, 60), (210, 170, 90), (-190, 200, 50)):
            D.ell(x + dx, y + dy, r, r, (200, 236, 250), OUT, 5)
            D.ell(x + dx - r * 0.35, y + dy - r * 0.35, r * 0.2, r * 0.2, (255, 255, 255), None)
        D.text(x, y, "O₂", 150, (60, 120, 170), path=FONT_BLACK)
    elif obj == "wheat":
        for i in range(5):
            bx = x - 160 + i * 80
            D.line([(bx, y + 250), (bx + 10, y - 150)], (200, 170, 90), 10)
            for k in range(6):
                D.ell(bx + 10 + (12 if k % 2 else -12), y - 150 + k * 32, 16, 26, (220, 180, 80), OUT, 3)
        D.line([(x - 260, y + 260), (x + 260, y - 280)], (220, 60, 50), 30)
    elif obj == "cable":
        pts = [(x - 330 + k * 10, y + 60 * math.sin(k * 0.12)) for k in range(67)]
        D.line(pts, OUT, 70); D.line(pts, (60, 70, 80), 56)
        for i in range(3):
            D.arc(x, y - 120, 60 + i * 60, 60 + i * 60, 220, 320, (255, 255, 255), 22)
        D.ell(x, y - 110, 18, 18, (255, 255, 255), None)
    elif obj == "ice":
        D.poly([(x - 280, y + 160), (x - 160, y - 140), (x - 40, y - 60), (x + 60, y - 260), (x + 200, y - 30), (x + 290, y + 160)], (236, 248, 255))
        D.poly([(x + 60, y - 260), (x + 200, y - 30), (x + 290, y + 160), (x + 80, y + 160)], (196, 226, 245), None)
        D.rect(x - 330, y + 160, x + 330, y + 230, (80, 150, 200), OUT, 5)
    elif obj == "money":
        for i in range(4):
            D.rect(x - 220 + i * 20, y - 120 + i * 30, x + 180 + i * 20, y + 80 + i * 30, (130, 190, 120), OUT, 5, r=10)


def globe(D, o):
    dry = f(o, "dry", 0)
    D.rect(0, 0, D.w, D.h, (16, 22, 44), None)
    rnd = random.Random(7)
    for _ in range(300):
        r = rnd.choice((1.2, 1.8, 2.6))
        D.ell(rnd.uniform(0, D.w), rnd.uniform(0, D.h), r, r, (240, 240, 220), None)
    cx, cy, R = CW / 2, CH / 2, 430
    D.ell(cx, cy, R + 26, R + 26, mix((110, 170, 230), (210, 180, 130), dry), None)
    ocean = mix((52, 120, 190), (196, 170, 128), dry)
    D.ell(cx, cy, R, R, ocean, OUT, 5)
    land = mix((110, 170, 100), (170, 140, 96), dry * 0.8)
    conts = [
        [(-0.55, -0.55), (-0.2, -0.7), (0.05, -0.5), (-0.1, -0.25), (-0.35, -0.1), (-0.5, -0.3)],
        [(-0.3, 0.0), (-0.05, -0.05), (0.0, 0.3), (-0.15, 0.7), (-0.3, 0.45)],
        [(0.15, -0.65), (0.6, -0.6), (0.75, -0.3), (0.55, -0.05), (0.3, -0.15), (0.2, -0.35)],
        [(0.25, 0.05), (0.45, 0.0), (0.5, 0.35), (0.35, 0.55), (0.25, 0.35)],
        [(0.55, 0.35), (0.75, 0.3), (0.72, 0.5), (0.55, 0.5)],
    ]
    for c in conts:
        D.poly([(cx + R * x, cy + R * y) for x, y in c], land, OUT, 3)
    D.poly([(cx - R * 0.6, cy + R * 0.82), (cx + R * 0.6, cy + R * 0.82), (cx + R * 0.3, cy + R * 0.97), (cx - R * 0.3, cy + R * 0.97)], (240, 248, 255), OUT, 3)
    if dry > 0.3:
        for _ in range(int(60 * dry)):
            a, r = rnd.uniform(0, 6.28), rnd.uniform(0, R * 0.9)
            D.ell(cx + r * math.cos(a), cy + r * math.sin(a), rnd.uniform(6, 20), rnd.uniform(3, 8), (236, 232, 220), None)
    # terminator shadow
    sh = Image.new("L", D.im.size, 0)
    sd = ImageDraw.Draw(sh)
    sd.ellipse([(cx - R + 120) * D.k, (cy - R - 40) * D.k, (cx + R + 360) * D.k, (cy + R + 40) * D.k], fill=90)
    mask = Image.new("L", D.im.size, 0)
    ImageDraw.Draw(mask).ellipse([(cx - R) * D.k, (cy - R) * D.k, (cx + R) * D.k, (cy + R) * D.k], fill=255)
    from PIL import ImageChops
    sh = ImageChops.multiply(sh, mask)
    D.im = Image.composite(Image.new("RGB", D.im.size, (10, 16, 40)), D.im, sh)
    D.d = ImageDraw.Draw(D.im)
    return None


def street(D, o):
    dust = o.get("dust") == "1"
    sky(D, 600, "dust" if dust else "day", clouds=not dust, seed=11)
    skyline(D, 600, seed=12, col=(184, 200, 206), hmax=300)
    fy = 1030
    D.rect(0, 300, D.w, 880, (238, 226, 198), OUT, 3)
    for x in range(0, D.w, 120):
        for y in (330, 420):
            D.rect(x + 30, y, x + 90, y + 56, (140, 180, 196), OUT, 2)
    signs = [o.get("sign", "ПРОДУКТЫ"), "АПТЕКА", "ПРОДУКТЫ" if o.get("sign") != "ПРОДУКТЫ" else "ХЛЕБ"]
    cols = [(70, 120, 110), (70, 150, 110), (90, 110, 150)]
    empty = o.get("empty") == "1"
    rnd = random.Random(13)
    for i, (sx, sw) in enumerate(((140, 700), (900, 520), (1480, 520))):
        D.rect(sx, 520, sx + sw, 590, cols[i], OUT, 3)
        D.text(sx + sw / 2, 555, signs[i].replace("_", " "), 40, path=FONT_BLACK)
        D.rect(sx, 590, sx + sw, 880, (210, 230, 236), OUT, 3)
        D.rect(sx + sw - 150, 620, sx + sw - 30, 880, (160, 190, 200), OUT, 3)
        for k in range(3):
            yy = 650 + k * 70
            D.rect(sx + 20, yy + 40, sx + sw - 170, yy + 48, (150, 150, 150), None)
            if not empty:
                x = sx + 24
                while x < sx + sw - 190:
                    w = rnd.uniform(14, 30)
                    D.rect(x, yy + 40 - rnd.uniform(18, 36), x + w, yy + 40,
                           rnd.choice([(220, 90, 80), (240, 200, 90), (90, 150, 210), (120, 180, 110)]), None)
                    x += w + 3
    if signs[0] == "АПТЕКА" or True:
        D.rect(1030, 530, 1060, 580, (255, 255, 255), None); D.rect(1020, 540, 1070, 570, (255, 255, 255), None)
    D.rect(0, 880, D.w, CH, (200, 196, 186), None)
    D.line([(0, 900), (D.w, 900)], mix((200, 196, 186), OUT, 0.2), 3)
    D.rect(0, 1110, D.w, CH, (120, 124, 130), None)
    q = int(f(o, "queue", 0))
    hx = f(o, "x", 0.5) * CW
    if signs[0] in ("ВОДА",) and q:
        # water tank truck
        D.rect(1500, 700, 2050, 940, (230, 230, 226), OUT, 4, r=90)
        D.text(1775, 820, "ВОДА", 70, (60, 120, 200), path=FONT_BLACK)
        D.rect(1440, 760, 1520, 980, (200, 70, 60), OUT, 4, r=10)
        for wx in (1560, 1950):
            D.ell(wx, 990, 50, 50, (50, 50, 56), OUT, 3)
    if q:
        start = 1420 if signs[0] == "ВОДА" else 640
        step = 165
        for i in range(q):
            x = start - i * step
            if abs(x - hx) < 120: continue
            if x < 60: break
            person(D, x, fy - 30 + (i % 2) * 8, 0.72, rnd.choice(["tired", "sad", "neutral", "angry"]),
                   "carry" if i % 2 == 0 else "idle", PEOPLE[i % len(PEOPLE)], canister=(rnd.choice([(70, 130, 210), (230, 230, 230), (220, 120, 60)])))
    if o.get("crowd") == "1":
        for i, x in enumerate(range(120, 2000, 210)):
            if abs(x - hx) < 140: continue
            person(D, x, fy - 30 + (i % 3) * 10, 0.7, rnd.choice(["happy", "neutral", "worried"]),
                   rnd.choice(["carry", "idle", "point"]), PEOPLE[i % len(PEOPLE)], flip=i % 2 == 0)
    if dust: tint(D, (200, 160, 110), 0.25)
    return fy


def seabed(D, o):
    salt = o.get("salt") == "1"
    deep = o.get("deep") == "1"
    heat = o.get("heat") == "1"
    hor = 520
    sky(D, hor + 2, "hot" if (heat or deep) else "day", sun=(1700, 160), clouds=False, seed=21)
    # old coast / continental slope as a tall wall far away with city on top
    wallc = (196, 176, 140) if not deep else (170, 120, 90)
    if deep:
        D.poly([(0, hor), (0, 120), (400, 160), (700, 260), (900, hor)], wallc, OUT, 3)
        D.poly([(1300, hor), (1500, 200), (1800, 120), (2112, 140), (2112, hor)], mix(wallc, OUT, 0.1), OUT, 3)
        D.vgrad(0, hor - 100, D.w, hor + 10, (226, 190, 150), (230, 200, 160), 10)
    else:
        D.poly([(0, hor), (0, 300), (500, 330), (900, 380), (1300, 400), (1700, 420), (2112, 410), (2112, hor)], wallc, None)
        skyline(D, 330, seed=22, col=(170, 160, 150), x0=0, x1=560, hmax=60)
        D.vgrad(0, 380, D.w, hor, mix(wallc, (240, 230, 210), 0.3), wallc, 10)
    if o.get("ridge") == "1" or (deep and heat):
        for i, (x, h) in enumerate(((300, 200), (650, 300), (1000, 240), (1400, 340), (1800, 230))):
            D.poly([(x - 260, hor), (x, hor - h), (x + 260, hor)], (150, 110, 90), OUT, 3)
    g0, g1 = ((240, 238, 230), (222, 218, 206)) if salt else ((222, 196, 150), (200, 170, 124))
    if deep: g0, g1 = (200, 150, 110), (176, 126, 92)
    D.vgrad(0, hor, D.w, CH, g0, g1, 40)
    rnd = random.Random(int(f(o, "seed", 23)))
    for _ in range(30):
        x, y = rnd.uniform(0, D.w), rnd.uniform(hor + 30, CH)
        s = (y - hor) / (CH - hor)
        pts = [(x, y)]
        for k in range(4):
            pts.append((pts[-1][0] + rnd.uniform(-40, 40) * (0.5 + s), pts[-1][1] + rnd.uniform(-8, 8)))
        D.line(pts, mix(g1, OUT, 0.25), 2 + 2 * s)
    for _ in range(10):
        x, y = rnd.uniform(0, D.w), rnd.uniform(hor + 40, CH - 60)
        s = 0.4 + (y - hor) / (CH - hor)
        D.ell(x, y, 40 * s, 22 * s, mix(g1, (120, 110, 100), 0.45), OUT, 2)
    if o.get("pool") == "1":
        D.ell(1250, 760, 600, 110, (80, 150, 180), OUT, 4)
        D.ell(1250, 750, 560, 90, (100, 170, 200), None)
        for i in range(7):
            x = 800 + i * 140
            D.poly([(x, 760), (x + 20, 715), (x + 34, 760)], (90, 100, 110), OUT, 2)
        D.ell(1500, 770, 70, 18, (140, 150, 160), OUT, 2)
        D.poly([(1500, 760), (1520, 724), (1540, 760)], (140, 150, 160), OUT, 2)
    if o.get("fish") == "1":
        for _ in range(60):
            x, y = rnd.uniform(0, D.w), rnd.uniform(hor + 20, CH - 20)
            fish_shape(D, x, y, 0.4 + 0.9 * (y - hor) / (CH - hor), bones=rnd.random() < 0.4)
    if o.get("cable") == "1":
        pts = [(x, 1000 - (x / D.w) * 380 + 20 * math.sin(x / 150)) for x in range(-20, D.w + 40, 30)]
        D.line(pts, OUT, 34); D.line(pts, (60, 66, 76), 26)
    if o.get("wreck") == "1":
        ship(D, 500, 720, 0.9, -18, "sail", 1)
        ship(D, 1700, 650, 0.6, 9, "sub", 2)
        ship(D, 1150, 600, 0.45, -6, "cargo", 3)
    else:
        if not deep:
            ship(D, 1600, 590, 0.4, 12, "cargo", 5)
    if o.get("reef") == "1":
        for i in range(14):
            x = 60 + i * 150 + rnd.uniform(-30, 30)
            y = 700 + rnd.uniform(0, 80)
            for k in range(5):
                a = -math.pi / 2 + rnd.uniform(-0.8, 0.8)
                L = rnd.uniform(60, 150)
                x2, y2 = x + L * math.cos(a), y + L * math.sin(a)
                D.line([(x, y), (x2, y2)], (246, 244, 236), 14)
                D.line([(x2, y2), (x2 + rnd.uniform(-40, 40), y2 - rnd.uniform(20, 50))], (246, 244, 236), 10)
    if heat:
        tint(D, (255, 170, 100), 0.12)
    return 1080


def ship_scene(D, o):
    sky(D, 640, "day", sun=(300, 150), seed=31)
    skyline(D, 560, seed=32, col=(180, 196, 204), hmax=160)
    D.vgrad(0, 560, D.w, CH, (160, 140, 110), (124, 104, 80), 30)
    ship(D, 1200, 760, 2.4, -13, "cargo", 7)
    rnd = random.Random(33)
    for _ in range(25):
        fish_shape(D, rnd.uniform(0, D.w), rnd.uniform(900, CH - 20), 0.9)
    # rope ladder + sailors
    D.line([(1340, 470), (1380, 1000)], (120, 90, 60), 6); D.line([(1380, 470), (1420, 1000)], (120, 90, 60), 6)
    for i in range(14):
        D.line([(1342 + i * 3, 490 + i * 36), (1382 + i * 3, 490 + i * 36)], (120, 90, 60), 4)
    person(D, 1395, 760, 0.45, "worried", "hold", dict(top=(230, 230, 230), pants=(40, 50, 80), hair="cap"))
    return 1080


def cliff(D, o):
    deep = o.get("deep") == "1"
    fall = o.get("fall") == "1"
    D.vgrad(0, 0, D.w, 700, (210, 214, 210), (236, 226, 206), 30)
    # far wall of abyss
    D.poly([(0, 260), (300, 240), (700, 290), (1100, 250), (1500, 300), (1900, 260), (2112, 280), (2112, 900), (0, 900)],
           (186, 160, 124), OUT, 3)
    for i in range(8):
        y = 330 + i * 60
        D.line([(0, y + 10 * math.sin(i)), (D.w, y - 10 * math.cos(i))], mix((186, 160, 124), OUT, 0.15), 2)
    # mist in the abyss
    D.vgrad(0, 600, D.w, 960, (226, 220, 210), (246, 242, 236), 20)
    if fall:
        x0 = 380
        D.poly([(x0 - 60, 230), (x0 + 120, 230), (x0 + 160, 700), (x0 - 120, 700)], (200, 230, 245), None)
        for k in range(12):
            xx = x0 - 50 + k * 15
            D.line([(xx, 236), (xx + (k - 6) * 6, 690)], (240, 250, 255), 4)
        D.poly([(x0 - 200, 180), (x0 + 200, 180), (x0 + 120, 236), (x0 - 60, 236)], (110, 170, 200), OUT, 3)
        for i in range(10):
            cloud(D, x0 + 30 + (i - 5) * 60, 680 + (i % 3) * 40, 0.9, (250, 250, 252))
        if deep or True:
            for i in range(6):
                cloud(D, 1300 + i * 140, 760 + (i % 2) * 50, 1.0, (246, 246, 246))
    # foreground ledge
    lc = (176, 140, 100) if not deep else (170, 116, 84)
    D.poly([(0, 900), (500, 880), (900, 910), (1300, 890), (1500, 930), (2112, 900), (2112, CH), (0, CH)], lc, OUT, 4)
    D.poly([(1500, 930), (2112, 900), (2112, 980), (1700, 1000)], mix(lc, OUT, 0.15), None)
    rnd = random.Random(41)
    for _ in range(14):
        x, y = rnd.uniform(0, D.w), rnd.uniform(950, CH - 30)
        D.ell(x, y, rnd.uniform(20, 50), rnd.uniform(10, 20), mix(lc, OUT, 0.2), OUT, 2)
    if deep:
        tint(D, (255, 160, 90), 0.12)
    return 1060


def map_scene(D, o):
    mode = o.get("mode", "trade")
    D.rect(0, 0, D.w, D.h, (246, 238, 212), None)
    for x in range(0, D.w, 66):
        D.line([(x, 0), (x, D.h)], (232, 222, 194), 2)
    for y in range(0, D.h, 66):
        D.line([(0, y), (D.w, y)], (232, 222, 194), 2)
    sea = (150, 200, 225) if mode in ("trade",) else (220, 206, 170)
    land = (196, 220, 170)
    # stylised world
    D.rect(80, 90, 2032, 1100, sea, OUT, 3, r=20)
    conts = {
        "na": [(200, 200), (600, 160), (720, 300), (560, 500), (430, 520), (300, 380)],
        "sa": [(520, 580), (680, 600), (640, 900), (560, 1000), (500, 800)],
        "eu": [(900, 220), (1150, 180), (1200, 330), (1000, 420), (880, 340)],
        "af": [(920, 470), (1150, 450), (1180, 700), (1060, 900), (960, 720)],
        "as": [(1200, 150), (1800, 160), (1900, 380), (1700, 560), (1350, 560), (1200, 360)],
        "au": [(1650, 760), (1880, 740), (1900, 900), (1700, 920)],
        "an": [(500, 1040), (1600, 1040), (1500, 1090), (600, 1090)],
        "gr": [(640, 100), (800, 95), (780, 190), (680, 200)],
    }
    for k, c in conts.items():
        col = (250, 252, 255) if k in ("an", "gr") and mode == "ice" else land
        D.poly(c, col, OUT, 3)
    def pin(x, y, label, col=(214, 70, 64)):
        D.ell(x, y, 16, 16, col, OUT, 3)
        D.rect(x + 24, y - 26, x + 30 + len(label) * 22, y + 24, (255, 255, 255), OUT, 3, r=8)
        D.text(x + 28, y, label, 28, OUT, anchor="lm")
    if mode == "trade":
        rnd = random.Random(51)
        routes = [[(560, 420), (800, 380), (900, 400)], [(1150, 560), (1400, 620), (1700, 600)], [(650, 650), (850, 700), (950, 650)],
                  [(1700, 620), (1780, 700)], [(720, 300), (850, 280)]]
        for r in routes:
            for (x0, y0), (x1, y1) in zip(r, r[1:]):
                n = int(math.hypot(x1 - x0, y1 - y0) / 30)
                for i in range(0, n, 2):
                    D.line([(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n), (x0 + (x1 - x0) * (i + 1) / n, y0 + (y1 - y0) * (i + 1) / n)], (40, 80, 140), 5)
            mx, my = r[len(r) // 2]
            ship(D, mx, my, 0.18, 0, "cargo")
            D.line([(mx - 40, my - 50), (mx + 40, my + 20)], (214, 50, 50), 12)
            D.line([(mx + 40, my - 50), (mx - 40, my + 20)], (214, 50, 50), 12)
    elif mode == "baikal":
        D.d.ellipse
        pts = [(1560 + 40 * math.sin(t / 3), 280 + t * 14) for t in range(15)]
        D.line(pts, (60, 130, 200), 26)
        pin(1580, 330, "БАЙКАЛ", (50, 110, 180))
        pin(1000, 360, "ПРИМОРСК")
        for i in range(12):
            x0 = 1020 + i * 45
            D.line([(x0, 360 - i * 2), (x0 + 25, 360 - (i + 0.5) * 2)], (214, 70, 64), 6)
        D.poly([(1560, 330), (1530, 310), (1530, 350)], (214, 70, 64), None)
        D.text(1290, 420, "4 200 КМ", 40, (214, 70, 64), path=FONT_BLACK)
    elif mode == "ice":
        pin(1050, 1060, "АНТАРКТИДА", (50, 110, 180))
        pin(720, 140, "ГРЕНЛАНДИЯ", (50, 110, 180))
        D.text(1056, 640, "70% ПРЕСНОЙ ВОДЫ — ЛЁД", 64, (50, 110, 180), path=FONT_BLACK, stroke=4, sc=(255, 255, 255))
    elif mode == "caspian":
        D.poly([(1190, 380), (1230, 370), (1250, 430), (1235, 500), (1205, 470), (1190, 420)], (70, 140, 200), OUT, 3)
        pin(1250, 430, "КАСПИЙ", (50, 110, 180))
        D.poly([(1100, 300), (1160, 300), (1140, 330), (1090, 325)], (200, 186, 150), OUT, 2)
        D.text(1020, 280, "ЧЁРНОЕ — СУХО", 26, (150, 110, 80), anchor="mm")
    elif mode == "water":
        D.poly([(560, 300), (620, 290), (630, 320), (580, 330)], (70, 140, 200), OUT, 3)
        pin(610, 300, "ВЕЛИКИЕ ОЗЁРА", (50, 110, 180))
        D.ell(1060, 680, 22, 18, (70, 140, 200), OUT, 3)
        pin(1070, 690, "ВИКТОРИЯ", (50, 110, 180))
        pin(1500, 430, "ТИБЕТ", (90, 90, 160))
        pts = [(1590 + 20 * math.sin(t / 3), 260 + t * 8) for t in range(10)]
        D.line(pts, (60, 130, 200), 16)
        pin(1610, 280, "БАЙКАЛ", (50, 110, 180))
    return None


def roof(D, o):
    night = o.get("night") == "1"
    rain = o.get("rain") == "1"
    sky(D, 760, "night" if night else ("day" if rain else "hot"), sun=None if (night or rain) else (1750, 160), clouds=False, seed=61)
    if rain:
        cloud(D, 1050, 180, 3.2, (170, 180, 196))
        cloud(D, 700, 240, 2.0, (186, 194, 206))
    skyline(D, 760, seed=62, col=(150, 170, 180) if not night else (40, 52, 80), hmax=260, lit=night)
    fy = 1040
    D.rect(0, 760, D.w, CH, (150, 150, 150) if not night else (56, 60, 76), None)
    D.rect(0, 740, D.w, 790, (190, 186, 176) if not night else (70, 74, 90), OUT, 3)
    # antennas
    for x in (260, 1820):
        D.line([(x, 790), (x, 260)], (100, 110, 120), 8)
        for i in range(4):
            D.line([(x - 60 + i * 6, 300 + i * 40), (x + 60 - i * 6, 300 + i * 40)], (100, 110, 120), 5)
    if o.get("net") == "1":
        for x0, x1 in ((300, 760), (1340, 1780)):
            D.line([(x0, 820), (x0, 420)], (90, 90, 96), 8); D.line([(x1, 820), (x1, 420)], (90, 90, 96), 8)
            D.rect(x0, 440, x1, 700, (226, 232, 236), OUT, 3)
            for xx in range(int(x0), int(x1), 22):
                D.line([(xx, 440), (xx, 700)], (170, 180, 186), 2)
            for yy in range(440, 700, 22):
                D.line([(x0, yy), (x1, yy)], (170, 180, 186), 2)
            D.poly([(x0, 700), (x1, 700), ((x0 + x1) / 2 + 30, 760), ((x0 + x1) / 2 - 30, 760)], (120, 130, 140), OUT, 2)
            D.rect((x0 + x1) / 2 - 40, 770, (x0 + x1) / 2 + 40, 850, (90, 150, 200), OUT, 3)
    if o.get("barrels") == "1":
        for i, x in enumerate((330, 440, 550)):
            D.rect(x, 830, x + 100, 990, (40, 42, 48), OUT, 3, r=12)
            D.line([(x, 870), (x + 100, 870)], (90, 90, 96), 4); D.line([(x, 950), (x + 100, 950)], (90, 90, 96), 4)
        D.text(500, 1010, "«ЧЁРНОЕ МОРЕ»", 22, (250, 250, 250) if night else OUT)
    if night: tint(D, (10, 20, 50), 0.15)
    return fy + 60


def field(D, o):
    sky(D, 560, "dust" if o.get("salt") == "1" else "hot", sun=(1700, 160), clouds=False, seed=71)
    D.vgrad(0, 560, D.w, CH, (214, 190, 130), (190, 160, 100), 30)
    rnd = random.Random(72)
    for r in range(14):
        y = 580 + r * r * 3.6
        s = 0.3 + (y - 560) / 600
        for x in range(-40, D.w, int(60 * s) + 8):
            xx = x + rnd.uniform(-6, 6)
            D.line([(xx, y), (xx + 4 * s, y - 60 * s)], (200, 170, 80), 4 * s)
            D.ell(xx + 4 * s, y - 64 * s, 6 * s, 14 * s, (220, 190, 100), None)
    if o.get("salt") == "1":
        for _ in range(140):
            D.ell(rnd.uniform(0, D.w), rnd.uniform(560, CH), rnd.uniform(20, 60), rnd.uniform(4, 10), (244, 242, 236), None)
        tint(D, (230, 220, 200), 0.18)
    return 1100


def lake(D, o):
    salty = o.get("salty") == "1"
    sky(D, 560, "day", sun=(1700, 150), seed=81)
    if not salty:
        for x, h, c in ((200, 320, (120, 150, 160)), (700, 380, (110, 140, 150)), (1300, 300, (126, 156, 166)), (1850, 360, (114, 144, 156))):
            D.poly([(x - 420, 560), (x, 560 - h), (x + 420, 560)], c, OUT, 3)
            D.poly([(x - 70, 560 - h * 0.8), (x, 560 - h), (x + 70, 560 - h * 0.8), (x + 20, 560 - h * 0.75)], (250, 252, 255), None)
    wc0, wc1 = ((140, 196, 210), (120, 176, 196)) if salty else ((70, 150, 200), (50, 120, 176))
    D.vgrad(0, 560, D.w, 830, wc0, wc1, 20)
    rnd = random.Random(82)
    for _ in range(40):
        x, y = rnd.uniform(0, D.w), rnd.uniform(580, 820)
        D.line([(x, y), (x + rnd.uniform(20, 70), y)], (220, 240, 250), 2)
    if salty:
        D.rect(0, 830, D.w, 860, (246, 244, 236), None)
    D.vgrad(0, 840, D.w, CH, (200, 186, 160), (176, 160, 130), 20)
    for _ in range(80):
        x, y = rnd.uniform(0, D.w), rnd.uniform(860, CH)
        D.ell(x, y, rnd.uniform(6, 16), rnd.uniform(4, 9), rnd.choice([(150, 140, 130), (190, 180, 170), (120, 116, 110)]), None)
    # tents
    for i, x in enumerate((1450, 1650, 1850)):
        c = [(220, 120, 60), (70, 140, 110), (80, 110, 180)][i]
        D.poly([(x - 90, 940), (x, 820), (x + 90, 940)], c, OUT, 3)
        D.poly([(x - 20, 940), (x, 880), (x + 20, 940)], mix(c, OUT, 0.4), None)
    if o.get("guard") == "1":
        D.rect(80, 640, 300, 960, (220, 220, 214), OUT, 3)
        D.rect(110, 680, 270, 760, (140, 180, 196), OUT, 2)
        D.text(190, 620, "КПП", 40, OUT, path=FONT_BLACK)
        for i in range(10):
            c = (214, 60, 60) if i % 2 == 0 else (250, 250, 250)
            D.rect(300 + i * 80, 820, 380 + i * 80, 850, c, OUT, 2)
        D.rect(300, 820, 320, 960, (90, 90, 96), OUT, 2)
        person(D, 220, 1010, 0.65, "angry", "idle", dict(top=(90, 110, 70), pants=(70, 80, 60), hair="cap"))
    return 1090


def road(D, o):
    sky(D, 540, "hot", sun=(1700, 150), clouds=False, seed=91)
    D.poly([(0, 540), (400, 470), (900, 520), (1400, 460), (2112, 520), (2112, 540)], (176, 166, 140), None)
    D.rect(0, 540, D.w, CH, (206, 190, 150), None)
    D.poly([(950, 540), (1160, 540), (2112, CH), (0, CH)], (110, 114, 120), None)
    for i in range(12):
        t0, t1 = i / 12, (i + 0.5) / 12
        y0, y1 = 540 + (CH - 540) * t0 ** 1.6, 540 + (CH - 540) * t1 ** 1.6
        D.poly([(1055 - 2 * t0 * 30, y0), (1055 + 2 * t0 * 30, y0), (1055 + 2 * t1 * 30, y1), (1055 - 2 * t1 * 30, y1)], (240, 230, 160), None)
    rnd = random.Random(92)
    cars = []
    for lane in (-1, 1):
        for k in range(14):
            t = (k / 14) ** 1.5
            y = 548 + (CH - 560) * t
            s = 0.08 + 1.0 * t
            x = 1055 + lane * (40 + 520 * t)
            cars.append((y, x, s))
    for y, x, s in sorted(cars):
        c = rnd.choice([(220, 80, 70), (80, 130, 200), (240, 240, 240), (230, 190, 70), (90, 90, 100), (110, 170, 120)])
        D.rect(x - 110 * s, y - 70 * s, x + 110 * s, y, c, OUT, max(1, 3 * s), r=20 * s)
        D.rect(x - 70 * s, y - 110 * s, x + 70 * s, y - 60 * s, c, OUT, max(1, 3 * s), r=16 * s)
        D.rect(x - 58 * s, y - 100 * s, x + 58 * s, y - 70 * s, (150, 190, 210), None)
        D.rect(x - 95 * s, y - 40 * s, x - 60 * s, y - 25 * s, (220, 60, 50), None)
        D.rect(x + 60 * s, y - 40 * s, x + 95 * s, y - 25 * s, (220, 60, 50), None)
        if s > 0.3 and rnd.random() < 0.5:
            D.rect(x - 90 * s, y - 140 * s, x + 90 * s, y - 110 * s, rnd.choice([(120, 90, 60), (60, 110, 180)]), OUT, 2 * s)
    D.rect(1500, 230, 1940, 420, (40, 120, 80), OUT, 4, r=10)
    D.text(1720, 290, "ИРКУТСК", 54, path=FONT_BLACK)
    D.text(1720, 370, "4 200 КМ", 44)
    D.rect(1560, 420, 1580, 560, (120, 120, 120), OUT, 2); D.rect(1860, 420, 1880, 560, (120, 120, 120), OUT, 2)
    return 1120


SCENES = dict(coast=coast, window=window_scene, room=room, tv=tvclose, calendar=calendar, icon=icon, globe=globe,
              street=street, seabed=seabed, ship=ship_scene, cliff=cliff, map=map_scene, roof=roof, field=field,
              lake=lake, road=road)
