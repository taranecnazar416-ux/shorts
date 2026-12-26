# Scenes (SC) and graphics (OV) of the 15 parts. Executed inside make_video.py.
from kit import *
R1, R1b, R2, R2b, R3, R3b = RC[1][0], RC[1][1], RC[2][0], RC[2][1], RC[3][0], RC[3][1]; GOLD = (255, 214, 90); BLUE = (46, 128, 255); SUBR = (240, 36, 52)
_code = {}


def code(path, start=0, cols=74, rows=1500):
    k = (path, start, cols)
    if k not in _code: _code[k] = Code(path, start, cols, rows)
    return _code[k]


def num(t, pts):
    """Number between known moments: pts = [(time, value)]."""
    if t <= pts[0][0]: return pts[0][1]
    for (a, x), (b, y) in zip(pts, pts[1:]):
        if t < b: return lerp(x, y, (t - a) / (b - a))
    return pts[-1][1]


def board(img, text, cx, cy, h=150, col=MINT, t=None, t0=0, dur=None, frame=True):
    """LED board that falls in and bounces."""
    k = 1.0; y = cy
    if t is not None:
        if t < t0 or (dur and t > t0 + dur): return
        u = (t - t0) / .28; y = cy - 520 * (1 - ease_back(u, 1.3)); y -= 700 * ease_in((t - t0 - dur + .2) / .2) if dur else 0
    L_ = led(text, h, col)
    if frame: b = slab(int(L_.width * .98), h * 1.5, INK, edge=(56, 60, 100), ew=5, alpha=242, bar=col, bw=int(h * .1)); paste_c(img, shadowed(b, 16, .55, 12), cx, y, k)
    paste_c(img, L_, cx, y, k)


def slam(img, t, t0, text, cx, cy, size, col=WHITE, grad=None, dur=None, once=None, snd="slam", rot=0):
    """Word that falls onto the screen from close to the camera."""
    if t < t0 or (dur and t > t0 + dur): return
    if once: once(t0 + .06, snd)
    im = ktext(text, size, col, ew=9, depth=13, grad=grad, shine=True, sh=.55); u = (t - t0) / .16; k = 1 + 1.5 * (1 - ease_out(u)); o = ease_in((t - t0 - dur + .16) / .16) if dur else 0; paste_c(img, im, cx, cy + 0 * o, k * (1 - .4 * o), min(1, u * 1.6) * (1 - o), rot + (1 - ease_out(u)) * 5)


def kenburns(z0, z1, t0, t1, cx=W / 2, cy=H / 2):
    return lambda im, t: zoom(im, lerp(z0, z1, ease((t - t0) / (t1 - t0))), cx, cy)


def grey(img, k=1.0):
    return Image.blend(img, img.convert("L").convert("RGB"), k)


def lamps(img, t, t0, step=.24, go=None, once=None, cy=330, r=66):
    """Start lights: red one by one, then green at go."""
    n = min(5, int((t - t0) / step) + 1) if t >= t0 else 0; g = go is not None and t >= go; sy = -480 * (1 - ease_back((t - t0 + .3) / .3)) + (-760 * ease_in((t - go - .55) / .3) if g else 0)
    if once:
        for i in range(5): (t >= t0 + i * step) and once(t0 + i * step, "lamp")
        if g: once(go, "go")
    if t > t0 - .3 and sy > -700: img = lights(img, n, W / 2, cy, r, g, sy)
    return img


def typed(cd, n, t, w, h, title, foot=None, col=MINT, size=25):
    return shadowed(code_win(cd, int(n), t, w, h, title, size, col, foot), 20, .6, 16)


def keys_snd(t, once, a, b, step=1.0):
    if a <= t < b: once(a + int((t - a) / step) * step, "typing")


def chip(img, t, t0, text, x, y, col=MINT, size=44, dur=None, once=None, anchor="c", icon_=None, snd="tag", tcol=INK):
    tag(img, t, t0, text, x, y, col, size, dur, tcol, "k", 0, None, icon_, None, anchor, once, snd)


# ======================================================================== 1  GUESS
g1, g2, g3, g4, g5 = (L(1, i) for i in range(1, 6)); u1, u2 = g2 - .14, g4 - .14; hour = W_(1, 4, "one", 1) if [w[2] for w in word_times(1, 4)].count("One") else L(1, 4, .25)
hour = [w[0] for w in word_times(1, 4) if w[2] == "One"][0]
SC[1] = [V(0, 1.5, "a_goal", 1.0), V(1.5, 2.7, "a_kick", 2.9, cut="slash"), V(2.7, u1, "a_duck", .5, cut="whip_l"), V(u1, u1 + 1.15, "b_goal", 1.42, cut="punch"), V(u1 + 1.15, u2, "b_wall", 1.7, cut="slats"), V(u2, DUR[1], "c_goal", 1.2, cut="drift", fx=lambda im, t: spoiler(im, t, .62 if 0 < t - (g4 + 1.95) < .10 else 1, r=1.7 if 0 < t - (g4 + 1.95) < .10 else 2.6))]


def guess(img, t, a, ans, secs, name, c, c2, once, nd):
    """Question marks, wrong guesses, then the real time."""
    r = random.Random(int(t * 14)); q = t < ans
    if q:
        txt = "??:??" if int((t - a) * 14) % 5 > 1 else f"{r.randint(0, 9)}{r.randint(0, 9)}:{r.randint(0, 5)}{r.randint(0, 9)}"; once(a + int((t - a) / .25) * .25, "ledtick"); board(img, txt, W / 2, 132, 150, WHITE, t, a)
    else:
        board(img, mmss(secs), W / 2, 132, 150, c); once(ans, "led"); big(img, t, ans, name, W / 2, 700, 210, c, c2, nd, rot=3)
    return shake(flash(img, t, ans, .16, c, .5), t, ans, .3, 18)


def ov1(img, t, once):
    if t < u1:
        img = guess(img, t, 0, g1, 600, "10 MINUTES", R1, YEL, once, u1 - g1); once(.55, "goalboom"); once(1.85, "crash"); once(3.0, "squeak")
        tag(img, t, .12, "MADE BY AN AI", 66, 1012, ORG, 42, u1 - .2, INK, icon=claude_icon(64, 0, WHITE), anchor="l", once=once)
    elif t < u2: img = guess(img, t, u1, g3, 1800, "30 MINUTES", R2, YEL, once, u2 - g3); once(u1 + .28, "goalboom"); once(u1 + .4, "ducks"); once(u1 + 1.25, "wallrun")
    else:
        img = guess(img, t, u2, hour, 3600, "1 HOUR", R3, WHITE, once, 1.9); once(g4 + 1.95, "shimmer"); slam(img, t, g5 - .02, "YOU ARE NOT READY", W / 2, 520, 178, YEL, SUN, None, once, "slam"); once(g5 - 1.4, "riser"); img = shake(img, t, g5 + .1, .35, 20)
    return img


OV[1] = ov1

# ======================================================================== 2  BOOST (subscribe 1 of 3)
lk, sb = W_(2, 0, "like"), W_(2, 1, "Subscribe") + .22; dl = L(2, 2) - .2; fh = W_(2, 2, "five"); p2 = W_(2, 2, "part"); yo = W_(2, 2, "you")
_spd = lambda t: num(t, [(0, 15), (lk, 15), (lk + .5, 34), (sb, 34), (sb + .35, 95), (99, 95)])
_dist = np.cumsum([_spd(i / 30) / 30 for i in range(900)])


def boostroad(t):
    v = _spd(t); im = road(float(_dist[min(899, int(t * 30))]), k=.8 + .3 * min(1, v / 90)); bx = W / 2 + 26 * math.sin(t * 1.3); by = 806 + 4 * math.sin(t * 31) * min(1, v / 40) - (24 * ease_out((t - sb) / .3) if t > sb else 0); f = 0 if t < lk else .55 if t < sb else 1.0
    if t > sb: im = zoom(mblur(im, .0), 1 + .10 * ease_out((t - sb) / .5), W / 2, 430)
    paste_c(im, Image.new("RGBA", (10, 10)), 0, 0) if False else None; sh = Image.new("L", (W, H), 0); ImageDraw.Draw(sh).ellipse([bx - 290, by + 180, bx + 290, by + 262], fill=170); im.paste((2, 2, 8), (0, 0), sh.filter(ImageFilter.GaussianBlur(16))); paste_c(im, sprite("back2", 560), bx, by, 1 + (.05 * math.sin(t * 50) if False else 0))
    if f:
        r = random.Random(int(t * 30))
        def fn(d):
            for s in (-1, 1):
                x, y = bx + s * 76, by + 170
                for q, c in ((1.0, (255, 96, 20)), (.66, (255, 190, 60)), (.34, (255, 250, 220))): a = 62 * f * q * r.uniform(.85, 1.15); d.ellipse([(x - a) / 2, (y - a * .9) / 2, (x + a) / 2, (y + a * .9) / 2], fill=c)
        im = glowlay(im, fn, 9, 1.0)
        if t > sb: speedlines(im, t, .9, WHITE, W / 2, 440)
    return shake(im, t, sb, .5, 22)


def dealcard(t):
    return studio(t, YEL, PINK, "THE DEAL", 2)


SC[2] = [B(0, dl, boostroad), B(dl, DUR[2], dealcard, cut="punch")]


def ov2(img, t, once):
    if t < dl:
        once(.0, "engineloop"); once(3.4, "engineloop"); val = num(t, [(lk + .05, 0), (lk + .55, 50), (sb + .05, 50), (sb + .45, 100)]); big(img, t, .3, "WE NEED BOOST!", 720, 170, 146, YEL, SUN, lk - .75, rot=0); img = meter(img, 1590, 330, 210, val, t, YEL if val < 99 else MINT); img = press(img, t, lk, lk - .62, button("LIKE", "like", BLUE), button("LIKED", "like", BLUE, True), 400, 360, once, "click", (120, 180, 255)); img = press(img, t, sb, sb - .45, button("SUBSCRIBE", "bell", SUBR, size=66), button("SUBSCRIBED", "bell", (90, 96, 130), True, size=62), 420, 560, once, "click", (255, 120, 120))
        if t > lk: once(lk + .06, "fuel"); slam(img, t, lk + .08, "+50", 1590, 640, 120, YEL, SUN, sb - lk + .1, None)
        if t > sb: once(sb + .06, "full"); once(sb + .1, "turbo"); slam(img, t, sb + .25, "FULL TANK!", 760, 170, 172, MINT, WHITE, None, once, "slam")
        return img
    val = num(t, [(fh - .1, 0), (fh + 1.0, 500)]); img = board500(img, t, dl, val, once, 400 if t < p2 + .0 else 400); once(dl, "whoosh_s")
    for i in range(8): (t >= fh + i * .13) and once(fh + i * .13, "ledtick")
    if val >= 500: once(fh + 1.0, "score"); img = sparks(img, t, fh + 1.0, W / 2, 400, YEL, 90, 3, 2000, .9)
    big(img, t, dl + .12, "HERE IS THE DEAL", W / 2, 720, 150, WHITE, YEL, fh - dl - .3, rot=0)
    big(img, t, p2 - .06, "= PART 2", W / 2, 720, 190, MINT, WHITE, yo - p2 - .1, rot=0)
    if t > yo - .1:
        big(img, t, yo - .1, "YOU PICK THE GAME", W / 2, 720, 160, YEL, SUN, None, rot=0); once(yo - .1, "whoosh")
    return img


OV[2] = ov2

# ======================================================================== 3  RACE RULES
pr, ck, ev, em, zr = W_(3, 0, "prompt") - .1, W_(3, 0, "real") - .15, W_(3, 0, "every") - .2, W_(3, 0, "empty"), L(3, 1) - .2; dc, nm_ = W_(3, 1, "door"), W_(3, 1, "No") - .05; oh, toy, bl_, re_ = L(3, 2) - .3, W_(3, 2, "toy"), W_(3, 2, "Blender") - .1, W_(3, 2, "real") - .1
PROMPT = "Make me Rocket League. You have 10 minutes."


def rules(t):
    im = studio(t, MINT, VIO, "RULES", 1)
    if t < ck:
        n = int(num(t, [(.75, 0), (pr - .05, len(PROMPT))])); sent = t - pr - .28 if t > pr + .28 else None; y = 560 - 60 * ease_out((t - .5) / .3); b = shadowed(prompt_box(PROMPT, n, t, 1340, 310, sent), 22, .6, 16); paste_c(im, tilt(b, .05, -.16 + .1 * t), W / 2, y + 700 * (1 - ease_back((t - .1) / .35, 1.2)))
    elif t < ev:
        bigclock(im, 600 - max(0, (t - ck) * 1.0), W / 2, 490, 290, YEL, t); lab = ktext("REAL TIME. NO PAUSE.", 60, WHITE, "x", ew=4, sh=.5); paste_c(im, lab, W / 2, 775)
    else:
        b = Image.new("RGBA", (1300, 640), (0, 0, 0, 0)); d = ImageDraw.Draw(b); d.rectangle([0, 0, 1299, 639], fill=(12, 13, 28, 246)); d.rectangle([0, 0, 1299, 66], fill=(24, 26, 50, 255)); d.rectangle([0, 0, 9, 639], fill=MINT); T_ = ktext("game.js", 34, WHITE, "x"); b.alpha_composite(T_, (40, int(38 - T_.height / 2))); d.text((72, 96), "1", font=font(34, "mono"), fill=(84, 90, 128), anchor="ra")
        if int(t * 3) % 2 == 0: d.rectangle([98, 98, 116, 138], fill=MINT)
        i = icon("file", 230, (60, 66, 110)); b.alpha_composite(i, (650 - 115, 210)); q = ktext("0 LETTERS", 60, (150, 156, 196), "x"); b.alpha_composite(q, (int(650 - q.width / 2), 470)); u = ease_back((t - ev) / .3, 1.2); paste_c(im, tilt(shadowed(b, 22, .6, 16), .04, .18 - .12 * (t - ev)), W / 2, 545 + 800 * (1 - u))
    return im


def closing(t):
    s = max(0, dc - t); im = studio(t, RED, YEL, "STOP", 3); bigclock(im, max(0, math.ceil((dc - t) / .42 - .001)) if t < dc else 0, W / 2, 480, 330, RED if int(t * 5) % 2 or t > dc - .1 else SUN, t)
    if t > dc - .16: u = min(1, (t - dc + .16) / .24) * .45; im = trans_frame(im, im, u, "door")
    if t > nm_: pass
    return im


SC[3] = [B(0, zr, rules), B(zr, oh, closing, cut="punch"), B(oh, bl_, lambda t: studio(t, SUN, VIO, "BLENDER", 4), cut="none"), V(bl_, DUR[3], "s_truck3", .0, cut="neon", fx=lambda im, t: bloom(im, .5))]


def ov3(img, t, once):
    if t < zr:
        big(img, t, .15, "RACE RULES", W / 2, 140, 170, YEL, SUN, ev - .3, rot=0); once(.1, "horn1"); keys_snd(t, once, .8, pr - .3)
        if pr - .05 < t < ck: chip(img, t, pr, "1 PROMPT", W / 2, 840 - 40, MINT, 62, None, once); once(pr + .28, "enter")
        if ck < t < ev: chip(img, t, ck + .05, "1 REAL CLOCK", W / 2, 300, YEL, 62, None, once) if False else None; [once(ck + i * .5, "ledtick") for i in range(int((t - ck) / .5) + 1)]; once(ck, "whoosh_s")
        if t > ev: big(img, t, ev + .05, "EMPTY FILE", W / 2, 120, 160, MINT, WHITE, None, rot=0); once(ev, "whoosh_s"); once(em, "pop")
        return img
    if t < oh:
        for i in range(4): (t >= zr + .1 + i * .42 and zr + .1 + i * .42 < dc) and once(zr + .1 + i * .42, "ledtick")
        once(dc - .16, "door"); once(dc + .06, "buzzer"); img = shake(img, t, dc + .06, .4, 24)
        if t > nm_: slam(img, t, nm_, "NO MORE FIXING", W / 2, 480, 190, RED, (255, 120, 90), None, once, "slam")
        return img
    if t < bl_:
        k = (t - oh) / .3
        if k < 1: img = trans_frame(closing(oh - .01), img, .56 + .44 * k, "door"); once(oh, "door")
        for i, (w, x, c, r_) in enumerate((("ROUND 2", 560, R2, "two"), ("ROUND 3", 1360, R3, "three"))):
            q = W_(3, 2, r_) - .1; big(img, t, q, w, x, 300, 150, c, WHITE, None, side=-1 if i == 0 else 1, rot=0, lines=False); (t > q) and once(q, "tag")
        if t > toy - .1: slam(img, t, toy - .1, "NEW TOY!", W / 2, 600, 230, YEL, SUN, None, once, "score")
        return img
    big(img, t, bl_ + .02, "BLENDER", 520, 330, 230, SUN, YEL, None, rot=0); once(bl_, "shimmer"); once(bl_ + .25, "build"); chip(img, t, re_, "REAL 3D MODELS", 500, 520, WHITE, 60, None, once); chip(img, t, re_ + .9, "ONLY ROUND 2 AND 3", 500, 640, R2, 44, None, once); return img


OV[3] = ov3

# ------------------------------------------------------------------------ more tools for the rounds
def letters(path):
    return len(open(os.path.join(HERE, path)).read())


_dr = {}


def fridge(h=700):
    """The famous flying fridge."""
    if h not in _dr:
        k = 2; w = int(h * .5); im = Image.new("RGBA", ((w + 90) * k, (h + 40) * k), (0, 0, 0, 0)); d = ImageDraw.Draw(im); X = lambda *q: [v * k for v in q]; d.rounded_rectangle(X(w - 40, 16, w + 62, h + 4), 26 * k, fill=(150, 162, 190)); g = np.linspace(255, 206, w * k)[None, :, None]; face = Image.fromarray(np.broadcast_to(np.concatenate([g, g + 2, g + 8], 2).clip(0, 255), (h * k, w * k, 3)).astype(np.uint8)); m = Image.new("L", (w * k, h * k), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, w * k - 1, h * k - 1], 28 * k, fill=255); im.paste(face, (10 * k, 10 * k), m); y = 10 + h * .34
        d.rectangle(X(10, y - 5, 10 + w, y + 5), fill=(120, 130, 160)); d.rectangle(X(10, y + 5, 10 + w, y + 8), fill=(255, 255, 255))
        for a, b in ((.17, .30), (.40, .62)): d.rounded_rectangle(X(w - 48, 10 + h * a + 5, w - 26, 10 + h * b + 5), 11 * k, fill=(96, 104, 134)); d.rounded_rectangle(X(w - 52, 10 + h * a, w - 32, 10 + h * b), 10 * k, fill=(214, 220, 236))
        for x in (40, w - 50): d.rectangle(X(x, h + 8, x + 40, h + 24), fill=(60, 66, 90))
        d.rounded_rectangle(X(10, 10, 9 + w, 9 + h), 28 * k, outline=INK, width=6 * k); _dr[h] = shadowed(im.resize((im.width // k, im.height // k), Image.LANCZOS), 20, .55, 16)
    return _dr[h]


def diff(img, t, t0, rows, cx, cy, size=40, dur=None, once=None, title=None):
    """What really changed in the code: red line out, green line in."""
    if t < t0 or (dur and t > t0 + dur): return
    if once: once(t0, "tag")
    f = font(size, "monob"); w = int(max(f.getlength(s) for _, s in rows) + size * 4.2); lh = int(size * 1.9); h = lh * len(rows) + (70 if title else 0) + 24; b = Image.new("RGBA", (w, h), (12, 13, 28, 248)); d = ImageDraw.Draw(b); d.rectangle([0, 0, 9, h], fill=GREEN); y = 12
    if title: d.rectangle([10, 0, w, 62], fill=(24, 26, 50, 255)); T_ = ktext(title, 34, WHITE, "x"); b.alpha_composite(T_, (int(40 - (T_.width - tw(title, 34, "x")) / 2), int(33 - T_.height / 2))); y += 66
    for i, (sg, s) in enumerate(rows):
        a = t0 + .25 + .5 * i
        if t < a: continue
        c = RED if sg == "-" else GREEN if sg == "+" else (120, 126, 160); n = len(s) if sg != "+" else int(num(t, [(a, 0), (a + .45, len(s))])); d.rectangle([10, y + 2, w, y + lh - 4], fill=shade(c, .24) + (255,)); d.text((34, y + lh / 2), sg, font=f, fill=c, anchor="lm"); d.text((34 + size * 1.3, y + lh / 2), s[:n], font=f, fill=mix(c, WHITE, .72) if sg != " " else (190, 196, 224), anchor="lm")
        if sg == "-" and t > a + .3: d.line([34 + size * 1.3, y + lh / 2, 34 + size * 1.3 + f.getlength(s) * min(1, (t - a - .3) / .2), y + lh / 2], fill=RED, width=4)
        y += lh
    u = ease_back((t - t0) / .3, 1.2); o = ease_in((t - t0 - dur + .18) / .18) if dur else 0; paste_c(img, shadowed(b, 18, .6, 14), cx + (1 - u) * 1500 + o * 1700, cy)


def ticks(img, t, items, x, y, once=None, col=MINT, size=52, gap=104):
    for i, (a, s) in enumerate(items):
        if t < a: continue
        tag(img, t, a, s, x, y + i * gap, col, size, None, INK, icon=icon("check", 64, INK), anchor="l", once=once, snd="pop")


def pointer(img, t, t0, x0, y0, x1, y1, col=YEL, bend=.25):
    """Curved arrow from a label to the thing."""
    u = ease_out((t - t0) / .3)
    if u <= 0: return
    mx, my = (x0 + x1) / 2 - (y1 - y0) * bend, (y0 + y1) / 2 + (x1 - x0) * bend; P = [((1 - q) ** 2 * x0 + 2 * q * (1 - q) * mx + q * q * x1, (1 - q) ** 2 * y0 + 2 * q * (1 - q) * my + q * q * y1) for q in [i / 24 * u for i in range(25)]]; a = math.atan2(P[-1][1] - P[-2][1], P[-1][0] - P[-2][0]); H_ = [(P[-1][0] + math.cos(a + s) * r, P[-1][1] + math.sin(a + s) * r) for s, r in ((0, 34), (2.45, 44), (-2.45, 44))]
    def fn(d):
        for c, w, g in ((INK + (255,), 26, 8), (col + (255,), 13, 0)):
            d.line(P[:-1], fill=c, width=w, joint="curve"); c_ = (sum(p[0] for p in H_) / 3, sum(p[1] for p in H_) / 3); d.polygon([(c_[0] + (p[0] - c_[0]) * (1 + g / 26), c_[1] + (p[1] - c_[1]) * (1 + g / 26)) for p in H_], fill=c)
    overlay(img, fn)


def startcard(rnd, go):
    """Background of a new round: colours of the round, lights are drawn in OV."""
    c1, c2 = RC[rnd]; return lambda t: studio(t, c1, c2, f"ROUND {rnd}", rnd * 3)


def roundtitle(img, t, once, rnd, r_, m_, o_, only, go, end):
    c1, c2 = RC[rnd]; big(img, t, r_, f"ROUND {rnd}", W / 2, 510, 250, c1, WHITE, end - r_, rot=0); big(img, t, m_, ROUND[rnd], W / 2, 715, 130, WHITE, YEL, end - m_, side=1, rot=0, lines=False); once(r_, "whoosh_s"); once(m_, "tag")
    if o_: chip(img, t, o_, only, W / 2 + 560, 390, c2, 50, end - o_, once)
    return lamps(img, t, .35, .30, go, once, 210, 58)


def handsoff(img, t, t0, left, rnd, once, dur=9):
    flagcard(img, t, t0, "HANDS OFF", GREEN, dur, W / 2 + 120, 196, None, 62, once, "fixflag")


def deck(t):
    return studio(t, MINT, VIO, "CLAUDE", 5)


# ======================================================================== 4  ROUND 1: BUILD
go4 = 2.62; a0 = L(4, 1) - .3; bw = W_(4, 2, "But") - .15; fr_ = W_(4, 2, "fire"); fx1 = L(4, 3) - .15; nt = W_(4, 3, "New") - .1; sf = W_(4, 3, "still"); al = L(4, 4) - .12; bro = W_(4, 4, "That"); ug = L(4, 5) - .15; rip = L(4, 6) - .22; imp = L(4, 7) - .18; dk = W_(4, 7, "A") - .12; con = L(4, 8) - .15; vs_ = W_(4, 8, "Ducks") - .12; spo = W_(4, 8, "This") - .1; ho = L(4, 9) - .16; st = W_(4, 9, "Claude") - .2; stp = W_(4, 9, "stopped")
N74 = letters("rounds/r10/snaps/0074_index.html")
def _off(p, key):
    """Letters before a line (start, end) as the editor counts them, for typing exactly that line."""
    c = code(p, 0, 74, 9000); no = next(i + 1 for i, l in enumerate(open(os.path.join(HERE, p)).read().split("\n")) if key in l); r = [i for i, (q, n) in enumerate(c.rows) if n == no][0]; return c, int(c.cum[r]), int(c.cum[r + 1])


def typing4(t):
    im = studio(t, R1, R1b, "CODE", 2); n = N74 * ease((t - go4 - .2) / (a0 - go4 - .4)); cw = typed(code("rounds/r10/snaps/0074_index.html"), n, t, 1500, 700, "index.html", f"{int(n):,} LETTERS", R1); paste_c(im, tilt(cw, .03, -.08 + .03 * (t - go4)), W / 2, 580); return im


def rest(t):
    y, x = np.mgrid[0:H, 0:W].astype(np.float32); g = 74 - 50 * np.hypot((x - W / 2) / W, (y - 420) / H) * 1.5; im = Image.fromarray(np.clip(np.stack([g, g, g + 4], 2), 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im); d.rectangle([0, 800, W, H], fill=(38, 40, 42))
    r = random.Random(3)
    for i in range(420): xx = r.uniform(0, W); yy = r.uniform(796, 830) if i < 260 else r.uniform(830, 1080); h_ = r.uniform(10, 34); d.polygon([(xx, yy), (xx + 7, yy), (xx + r.uniform(-6, 12), yy - h_)], fill=(r.randint(46, 74),) * 3)
    u = ease_back((t - rip) / .34, 1.1); T_ = Image.new("RGBA", (620, 640), (0, 0, 0, 0)); e = ImageDraw.Draw(T_); e.rounded_rectangle([34, 0, 620, 900], 280, fill=(70, 72, 78)); e.rounded_rectangle([0, 0, 580, 900], 280, fill=(142, 145, 152)); e.rounded_rectangle([22, 22, 558, 900], 260, outline=(112, 115, 122), width=7)
    for s, z, yy in (("R.I.P.", 150, 190), ("MY CAR", 92, 340), ("IT WAS FAST", 50, 440)): q = ktext(s, z, (52, 54, 60), "x"); T_.alpha_composite(q, (int(290 - q.width / 2), int(yy - q.height / 2)))
    c = Image.new("RGBA", T_.size, (0, 0, 0, 0)); c.paste(T_, (0, 0)); paste_c(im, c, W / 2 - 190, 500 + (1 - u) * 760); d = ImageDraw.Draw(im); d.rectangle([0, 818, W, H], fill=(38, 40, 42)); w = sprite("car1", 430).convert("RGBA"); a = w.getchannel("A"); w = w.convert("L").convert("RGBA"); w.putalpha(a); v = ease_out((t - rip - .1) / .3); paste_c(im, w, W / 2 + 400 + (1 - v) * 900, 732, 1, 1, 180 - 4); return im


_dc, _d0, _d1 = _off("rounds/r10/snaps/0219_index.html", "hats: ducks")


def duckcode(t):
    im = studio(t, YEL, SUN, "DUCK", 7); cw = typed(_dc, _d0 + 1, t, 1500, 700, "index.html", None, YEL, 27); paste_c(im, tilt(cw, .03, .07 - .03 * (t - imp)), W / 2, 560); return dim(blur(im, 6, 1.4, 0), .35)


def alone(t):
    return studio(t, R1, VIO, "STOPPED" if t > stp else "ROUND 1", 8)


SC[4] = [B(0, go4 + .2, startcard(1, go4)), B(go4 + .2, a0, typing4, cut="slats"), V(a0, bw, "a_first", 0, cut="punch"), V(bw, fx1, "a_fire", 0, (3.38) / (fx1 - bw + .02) if fx1 - bw > 3.38 else 1, cut="none", fx=lambda im, t: punch(im, t, bw, .12, .3)),
         B(fx1, nt, lambda t: studio(t, GREEN, MINT, "FIX", 3), cut="slash"), V(nt, al, "a_fire2", .1, cut="whip_l", fx=lambda im, t: punch(im, t, sf - .05, .16, .35)), V(al, ug, "a_broc", 0, cut="up"), V(ug, rip, "a_under", .05, .62, cut="slats"), B(rip, imp, rest, cut="none"), B(imp, dk, duckcode, cut="neon"),
         V(dk, con, "a_duck", .1, cut="punch"), V(con, vs_, "a_cone", .2, cut="whip_r"), B(vs_, spo, lambda t: Image.new("RGB", (W, H), INK), cut="none"), V(spo, ho, "a_crowd", .3, cut="drift", fx=kenburns(1.0, 1.12, spo, ho, 960, 500)), V(ho, st, "a_top", 0, cut="down"), B(st, DUR[4], alone, cut="photo")]


def ov4(img, t, once):
    if t < go4 + .2: return roundtitle(img, t, once, 1, W_(4, 0, "Round") - .12, W_(4, 0, "Ten") - .1, W_(4, 0, "Only") - .05, "ONLY CODE", go4, go4 + .25)
    left = num(t, [(go4 + .2, 600), (a0, 526), (fx1, 526), (nt, 466), (al, 466), (ug, 441), (rip, 441), (imp, 400), (dk, 381), (vs_, 370), (ho, 347), (st + .3, 347), (DUR[4], 344)]); once(go4 + .2, "whoosh_s")
    if t < st: hud(img, 1, left, t=t)
    if t < a0: keys_snd(t, once, go4 + .2, a0 - .3); return img
    if t < bw:
        board(img, "1:14", 1180, 170, 150, YEL, t, a0 + .05, 1.7); once(a0 + .1, "led"); ticks(img, t, [(W_(4, 1, "cars"), "CARS"), (W_(4, 1, "ball"), "BALL"), (W_(4, 1, "stadium"), "STADIUM")], 70, 260, once, R1); return img
    if t < fx1:
        once(bw, "scratch"); once(bw + .1, "alarm"); s = W_(4, 2, "start") - .1
        big(img, t, bw, "BUT WAIT", W / 2 + 180, 190, 170, YEL, SUN, W_(4, 2, "The") - bw - .05, rot=0); chip(img, t, W_(4, 2, "The"), "3...  2...  1...", W / 2 + 160, 180, WHITE, 56, fr_ - W_(4, 2, "The") - .35, once); flagcard(img, t, fr_ - .2, "MY CAR IS ON FIRE", YEL, 9, W / 2 + 130, 196, None, 62, once); return img
    if t < nt: flagcard(img, t, fx1 + .02, "CLAUDE FIXES IT", GREEN, 9, W / 2 + 130, 196, None, 62, once, "fixflag"); diff(img, t, fx1 + .02, [("+", "f.visible=false")], W / 2, 560, 64, None, None, "index.html"); keys_snd(t, once, fx1 + .1, nt - .3); return img
    if t < al:
        if t > sf - .05: slam(img, t, sf - .05, "STILL ON FIRE", W / 2 + 150, 250, 180, YEL, RED, None, once, "slam"); once(sf, "alarm")
        else: chip(img, t, nt + .05, "TEST 2", W / 2 + 60, 100, MINT, 52, sf - nt - .1, once)
        return shake(img, t, sf, .4, 16)
    if t < ug:
        gr = W_(4, 4, "green"); tag(img, t, al + .1, "FIRE FIXED:  !!", 1866, 94, GREEN, 40, gr - al - .1, INK, anchor="r", once=once, snd="fixflag")
        if t > gr - .1 and t < bro - .02: chip(img, t, gr - .1, "GREEN CLOUDS?", W / 2 + 300, 190, LIME, 60, None, once)
        if t > bro - .02: b_ = W_(4, 4, "broccoli"); slam(img, t, b_ - .1, "BROCCOLI", W / 2, 720, 230, LIME, WHITE, None, once, "slam"); once(bro, "squeak") if False else None; pointer(img, t, b_ + .1, 690, 610, 560, 440, LIME); pointer(img, t, b_ + .2, 1230, 610, 1290, 420, LIME, -.25)
        return img
    if t < rip:
        ex = W_(4, 5, "explodes"); once(ex + .02, "crash"); flagcard(img, t, W_(4, 5, "camera") - .1, "CAMERA UNDER THE GRASS", YEL, 9, W / 2 + 170, 196, None, 56, once); return shake(img, t, ex + .02, .5, 26)
    if t < imp: once(rip, "sad"); return img
    if t < dk: keys_snd(t, once, imp + .15, dk - .25); diff(img, t, imp + .1, [("+", "// hats: ducks against traffic cones"), ("+", "box(.8, .5, 1, 0xffd21f, 0, .25, 0, h)")], W / 2, 560, 56, None, once, "THE MOST IMPORTANT LINE OF THE GAME"); return img
    if t < con: sq = W_(4, 7, "duck"); once(sq, "squeak"); once(dk, "shimmer"); slam(img, t, W_(4, 7, "rubber") - .06, "A RUBBER DUCK", W / 2, 752, 170, YEL, WHITE, None, once, "score"); on = W_(4, 7, "On"); chip(img, t, on, "ON MY ROOF", 1560, 210, WHITE, 60, None, once); pointer(img, t, on + .15, 1380, 250, 1030, 330, WHITE, .2); return sparks(img, t, sq, W / 2, 480, YEL, 60, 7, 1500)
    if t < vs_: slam(img, t, W_(4, 8, "traffic") - .06, "TRAFFIC CONES", W / 2, 752, 170, LIME, WHITE, None, once, "bonk"); once(con, "whoosh_s"); return img
    if t < spo: im = versus(img, t, vs_, "car1", "cone1", "DUCKS", "CONES", R1, LIME, once); hud(im, 1, left, t=t); return im
    if t < ho: once(spo, "crowd"); slam(img, t, W_(4, 8, "real") - .06, "A REAL SPORT", W / 2, 700, 210, YEL, WHITE, None, once, "slam"); return img
    if t < st: board(img, "4:13", W / 2, 520, 230, MINT, t, ho + .06); once(ho + .1, "led"); handsoff(img, t, W_(4, 9, "Hands") - .1, 0, 1, once); return img
    once(st, "whoosh_s")
    for i in range(3): (t >= st + .3 + i and t < stp) and once(st + .3 + i, "ledtick")
    board(img, mmss(left), W / 2, 400, 260, R1 if t < stp else YEL, t, st + .05); chip(img, t, W_(4, 9, "left") - .1, "MINUTES NOT USED", W / 2, 690, WHITE, 64, None, once)
    if t > stp: paste_c(img, icon("pause", 200, YEL), 330, 400, 1 + .8 * (1 - ease_out((t - stp) / .2)), min(1, (t - stp) / .1)); paste_c(img, claude_icon(230, 0), 1590, 400, 1 + .8 * (1 - ease_out((t - stp) / .2)), min(1, (t - stp) / .1)); once(stp, "pop")
    return img


OV[4] = ov4

# ======================================================================== 5  ROUND 1: TEST DRIVE
j5, s5, k5 = W_(5, 0, "I", 1) - .08, W_(5, 0, "And") - .08, L(5, 1) - .2; pl, wl = L(5, 2) - .15, W_(5, 3, "Bonk") - 1.72; fl, rs = L(5, 4) - .1, L(5, 6) - .22; fg = W_(5, 5, "fridge") - .06


def plan(t):
    """The plan: up the wall. Drawn like a blueprint."""
    im = studio(t, (60, 150, 255), MINT, "THE PLAN", 9); X, Y, R_ = 1480, 800, 190; P = [(120, Y), (X - R_, Y)] + [(X - R_ + math.sin(a) * R_, Y - R_ + math.cos(a) * R_) for a in np.linspace(0, math.pi / 2, 14)] + [(X, 180)]; im = glowlay(im, lambda d: d.line([(a / 2, b / 2) for a, b in P], fill=WHITE, width=5, joint="curve"), 6, 1.0); s = np.cumsum([0] + [math.dist(a, b) for a, b in zip(P, P[1:])]); u = num(t, [(pl + .2, 200), (wl + .1, s[-1] - 210)]); i = min(len(P) - 2, max(0, int(np.searchsorted(s, u)) - 1)); q = (u - s[i]) / (s[i + 1] - s[i]); x, y = P[i][0] + (P[i + 1][0] - P[i][0]) * q, P[i][1] + (P[i + 1][1] - P[i][1]) * q; a = math.atan2(P[i][1] - P[i + 1][1], P[i + 1][0] - P[i][0]); c = sprite("car1", 330); paste_c(im, c, x - math.sin(a) * 118, y - math.cos(a) * 118, 1, 1, math.degrees(a)); return im


SC[5] = [V(0, j5, "a_kick", 1.40), V(j5, s5, "a_jump", .36, cut="whip_l"), V(s5, k5, "a_goal", .62, cut="punch"), V(k5, pl, "a_goal", 6.9, cut="strip"), B(pl, wl, plan, cut="neon"), V(wl, fl, "a_wall", 0, cut="slash"), V(fl, rs, "a_fridge", 0, cut="up"), B(rs, DUR[5], lambda t: studio(t, R1, R1b, "10 MINUTES", 4), cut="slats")]


def fridgejoke(img, t, once):
    if t > fg: once(fg, "slam"); u = (t - fg) / .22; paste_c(img, fridge(620), 1470, 520 - 900 * (1 - ease_out(u)), 1, 1, 9 + 3 * math.sin((t - fg) * 5)); img = shake(img, t, fg + .1, .3, 20); big(img, t, fg + .1, "FLIES LIKE A FRIDGE", 660, 190, 120, WHITE, (170, 210, 255), None, rot=0)
    return img


def ov5(img, t, once):
    if t < rs - .0 and t < pl:
        tag(img, t, .3, "TEST DRIVE", 66, 94, R1, 60, k5 - .4, WHITE, anchor="l", once=once); y = 760
        for a, w, e in ((W_(5, 0, "boost") - .08, "BOOST", j5), (W_(5, 0, "jump") - .08, "JUMP", s5), (W_(5, 0, "score") - .08, "SCORE!", k5)):
            if a <= t < e: slam(img, t, a, w, W / 2, 720, 210, YEL, SUN, None, None)
        once(.1, "launch"); once(W_(5, 0, "boost"), "boost"); once(W_(5, 0, "jump"), "whoosh"); once(s5 + 1.6 - .62, "goalboom"); once(s5 + 1.7 - .62, "crowd")
        if t > k5: chip(img, t, W_(5, 1, "really") - .05, "FEELS GOOD", W / 2, 190, MINT, 72, None, once); once(k5 + .3, "ooh")
        return img
    if t < wl: big(img, t, pl + .1, "THE PLAN", 480, 200, 170, (120, 200, 255), WHITE, None, rot=0); once(pl, "whoosh_s"); once(pl + .3, "engineloop"); return img
    if t < fl:
        bk = W_(5, 3, "Bonk"); big(img, t, wl + .1, "THE REALITY", 560, 200, 150, YEL, SUN, bk - wl - .15, rot=0); once(bk, "bonk"); once(wl, "boost")
        if t > bk: slam(img, t, bk, "BONK.", W / 2, 470, 260, RED, (255, 140, 90), None, None)
        return shake(img, t, bk, .45, 30)
    if t < rs: big(img, t, W_(5, 4, "fly") - .1, "BUT THEY CAN FLY!", W / 2, 190, 140, MINT, WHITE, fg - W_(5, 4, "fly") - .1, rot=0); once(fl, "boost"); return fridgejoke(img, t, once)
    six, dq = W_(5, 6, "Six"), W_(5, 6, "duck") - .12; v = num(t, [(rs + .1, 0), (six - .1, 0), (six + .45, 6.4), (six + .6, 5.9), (six + .7, 6)]); k = ease((t - dq) / .35); x = lerp(W / 2, 560, k); big(img, t, rs + .04, "10 MINUTES", x, 130, 130, R1, WHITE, None, rot=0); img = gauge(img, x, 520, 310, v, t, 10, R1, f"{int(v + .01)}"); once(rs, "whoosh_s"); once(six - .05, "needle"); once(six + .55, "score")
    if t > dq: u = ease_back((t - dq) / .36, 1.4); once(dq + .05, "squeak"); img = sparks(img, t, W_(5, 6, "ten", 1), 1390, 470, YEL, 90, 5, 1900, .9); paste_c(img, sprite("hat1", 470), 1390 + (1 - u) * 900, 450, 1, 1, 6 * math.sin(t * 7)); q = W_(5, 6, "ten", 1) - .05; board(img, "10", 1390, 770, 120, YEL, t, q); once(q, "scorebig")
    return img


OV[5] = ov5


# ======================================================================== 6  ROUND 2: BUILD (Blender)
def padlock(s, k):
    """Lock that opens (k = 0..1)."""
    key = ("lock", s, round(k, 2))
    if key not in _dr:
        q = 2; S = s * q; im = Image.new("RGBA", (int(S * 1.5), int(S * 1.7)), (0, 0, 0, 0)); d = ImageDraw.Draw(im); x0, y0 = S * .2, S * .62 + S * .12; sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); e = ImageDraw.Draw(sh); w = int(S * .13); up = S * .16 * min(1, k * 2.2); e.arc([x0 + S * .15, y0 - S * .56 - up, x0 + S * .85, y0 + S * .14 - up], 180, 360, fill=(206, 214, 234), width=w); e.rectangle([x0 + S * .15, y0 - S * .22 - up, x0 + S * .15 + w, y0 + S * .1], fill=(206, 214, 234)); e.rectangle([x0 + S * .85 - w, y0 - S * .22 - up, x0 + S * .85, y0 + S * .1 - up * 1.4], fill=(206, 214, 234)); im.alpha_composite(sh)
        d = ImageDraw.Draw(im); c = GREEN if k > .3 else YEL; d.rounded_rectangle([x0, y0, x0 + S, y0 + S * .8], S * .1, fill=shade(c, .62)); d.rounded_rectangle([x0, y0, x0 + S, y0 + S * .74], S * .1, fill=c); d.ellipse([x0 + S * .4, y0 + S * .2, x0 + S * .6, y0 + S * .4], fill=INK); d.polygon([(x0 + S * .46, y0 + S * .34), (x0 + S * .54, y0 + S * .34), (x0 + S * .58, y0 + S * .58), (x0 + S * .42, y0 + S * .58)], fill=INK); _dr[key] = shadowed(im.resize((im.width // q, im.height // q), Image.LANCZOS), 16, .55, 12)
    return _dr[key]


go6 = W_(6, 0, "And") - .28; e6 = W_(6, 0, "allowed"); mo = L(6, 1) - .18; ty = W_(6, 1, "It") - .1; ap = W_(6, 1, "appear") - .3; th = L(6, 2) - .16; dk6 = W_(6, 2, "And") - .1; bk6 = L(6, 3) - .12; m7 = L(6, 4) - .2; run = W_(6, 4, "start") + .62; mg = L(6, 6) - .2; fm = L(6, 7) - .14; fn6 = L(6, 8) - .16; hl = L(6, 9) - .16; tw6 = L(6, 10) - .16; ho6 = L(6, 11) - .16
G409 = letters("rounds/r30/snaps/0409_game.js"); M159 = letters("rounds/r30/snaps/0159_models.py")
_lm = {}


def lightmap(t, t0, t1, h=620):
    """The light of the stadium, painted square by square like a render."""
    if "im" not in _lm:
        q = Image.open(os.path.join(BUILD, "models/r30/0243_light.png")).convert("RGB"); w, H_ = q.size; q = q.crop((int(w * .10), int(H_ * .07), int(w * .90), int(H_ * .93))); q = q.resize((int(h * q.width / q.height), h), Image.LANCZOS); a = np.asarray(q).astype(float); a = np.clip(255 * (a / 255) ** .8 * 1.25, 0, 255); _lm["im"] = Image.fromarray(a.astype(np.uint8)); r = random.Random(3); n = [(i, j) for i in range(8) for j in range(9)]; n.sort(key=lambda p: math.hypot(p[0] - 3.5, p[1] - 4) + r.uniform(0, 1.4)); _lm["n"] = n
    q, n = _lm["im"], _lm["n"]; out = Image.new("RGB", q.size, (18, 19, 38)); d = ImageDraw.Draw(out); tw_, th_ = q.width / 8, q.height / 9; k = (t - t0) / (t1 - t0) * len(n)
    for i, (a, b) in enumerate(n):
        box = (int(a * tw_), int(b * th_), int((a + 1) * tw_), int((b + 1) * th_))
        if i < k: out.paste(q.crop(box), box[:2])
        elif i < k + 4: d.rectangle([box[0] + 3, box[1] + 3, box[2] - 4, box[3] - 4], outline=SUN, width=4)
        else: d.rectangle(box, outline=(28, 30, 56))
    return out


def allowed(t):
    im = studio(t, SUN, VIO, "BLENDER", 11); k = max(0, min(1, (t - e6 + .05) / .3)); paste_c(im, padlock(330, k), W / 2, 420, 1 + .12 * max(0, 1 - abs(t - e6 - .1) / .12), 1, 0 if k else 3 * math.sin(t * 38)); return im


def mouse(t):
    im = studio(t, SUN, RED, "NO MOUSE", 12); u = ease_back((t - mo) / .34); mx = W / 2 + 60 * math.sin(t * 5); paste_c(im, icon("mouse", 430, (232, 236, 250)), mx, 450 + (1 - u) * 900, 1, 1, 8 * math.sin(t * 5)); x = W_(6, 1, "mouse")
    if t > x: paste_c(im, icon("cross", 640, RED), W / 2 + 20, 450, 1 + 1.2 * (1 - ease_out((t - x) / .16)), min(1, (t - x) / .06))
    return im


def typing6(t):
    im = studio(t, SUN, VIO, "MODELS.PY", 13); n = num(t, [(ty + .1, 0), (ap + .1, 1700)]); cw = typed(code("rounds/r30/snaps/0159_models.py"), n, t, 1500, 700, "models.py", "BLENDER, BUT ONLY WITH WORDS", SUN); u = ease((t - ap + .28) / .28); paste_c(im, tilt(cw, .03, -.08 + .03 * (t - ty)), lerp(W / 2, 560, u), 580, lerp(1, .8, u)); return im


def appear(im, t):
    im = bloom(im, .35); n = 1700 + (t - ap) * 420; cw = typed(code("rounds/r30/snaps/0159_models.py", 0, 46), n, t, 900, 640, "models.py", None, SUN, 24); paste_c(im, tilt(cw, .02, .12), 520, 560); return im


def three(ims, t):
    im = studio(t, SUN, VIO, "MODELS", 14)
    for i, (w, x, y, c, lb) in enumerate((("car", 372, 470, VIO, "CAR"), ("truck", 960, 470, SUN, "TRUCK"), ("stadium", 1548, 470, MINT, "STADIUM"))):
        a = W_(6, 2, "whole" if w == "stadium" else w) - .14; u = ease_back((t - a) / .3, 1.3)
        if t < a: continue
        window(im, ims[i], x + (1 - u) * (-700 if i == 0 else 0 if i == 1 else 700), y - (0 if i != 1 else (1 - u) * 800), 520, 560, c, 8, 0, (-.12, 0, .12)[i], 0, .98, 1, (1.25, .70 if i < 2 else .5, .5))
        tag(im, t, a + .12, lb, x - 40, 772, c, 56, None, WHITE if c == VIO else INK)
    return im


def sametime(t):
    im = studio(t, SUN, MINT, "LIGHT", 15); lm = lightmap(t, bk6 + .3, m7 - .3); q = Image.new("RGBA", (lm.width + 18, lm.height + 18), SUN + (255,)); q.paste(lm, (9, 9)); u = ease_back((t - bk6) / .34, 1.1); paste_c(im, tilt(shadowed(q, 18, .6, 14), .02, -.14), 470 - (1 - u) * 900, 510); g = W_(6, 3, "Claude") - .14; v = ease_back((t - g) / .34, 1.1); n = num(t, [(g + .2, 0), (m7 - .2, 5200)])
    if t > g: paste_c(im, tilt(typed(code("rounds/r30/snaps/0409_game.js", 0, 50), n, t, 960, 640, "game.js", None, MINT, 24), .02, .12), 1370 + (1 - v) * 1200, 520)
    return im


def firststart(t):
    im = Image.new("RGB", (W, H), (6, 7, 16)); d = ImageDraw.Draw(im); s = W_(6, 4, "First") - .08
    for i in range(0, H, 6): d.line([0, i, W, i], fill=(9, 10, 22))
    if t > s: k = 1.0 if run - .3 < t < run - .12 else 0.0; paste_c(im, keycap("PLAY", 0, 10) if False else keycap(">", k, 260, SUN), W / 2, 560, 1 + .25 * (1 - ease_out((t - s) / .2)), min(1, (t - s) / .1))
    return im


def magnetdoor(t):
    im = studio(t, SUN, VIO, "FRIDGE", 16); nw = W_(6, 7, "Now") - .06; f = fridge(860); u = ease_back((t - fm) / .34, 1.1); hit = nw + .42; sk = 7 * math.sin((t - hit) * 40) * max(0, 1 - (t - hit) / .35) if t > hit else 0; paste_c(im, f, W / 2 + sk, 480 + (1 - u) * 900, 1)
    if t > nw - .1: v = ease_in((t - nw + .1) / (hit - nw + .1)); c = sprite("spike2", 620); paste_c(im, c, lerp(1900, W / 2 + 10, v) + sk, lerp(1000, 560, v), 1.0 if v < 1 else 1 + .12 * max(0, 1 - (t - hit) / .12), 1, lerp(0, 82, v))
    return im


SC[6] = [B(0, go6 + .2, startcard(2, go6)), B(go6 + .2, mo, allowed, cut="punch"), B(mo, ty, mouse, cut="slash"), B(ty, ap, typing6, cut="slats"), V(ap, th, "s_car", 0, cut="none", fx=appear), M(th, dk6, [V(0, 1, "s_car", 1.0), V(0, 1, "s_truck", 0), V(0, 1, "s_stad", 0)], three, cut="slash"), V(dk6, bk6, "s_duck", 0, 1.5, cut="punch", fx=lambda im, t: bloom(im, .4)),
         B(bk6, m7, sametime, cut="slats"), B(m7, run, firststart, cut="none"), V(run, mg, "b_first", .3, cut="none", fx=lambda im, t: zoom(im, 1.25 - .25 * ease_out((t - run) / .8))), V(mg, fm, "b_magnet", 0, .72, cut="whip_r", fx=kenburns(1.0, 1.25, mg, fm, 1000, 420)), B(fm, fn6, magnetdoor, cut="slash"), V(fn6, hl, "b_fans", 0, .86, cut="whip_l"), V(hl, tw6, "s_hole", 0, .75, cut="neon", fx=lambda im, t: bloom(im, .4)), V(tw6, ho6, "b_weed", .3, cut="drift"), V(ho6, DUR[6], "b_top", 0, cut="up")]


def ov6(img, t, once):
    if t < go6 + .2: return roundtitle(img, t, once, 2, W_(6, 0, "Round") - .12, W_(6, 0, "Thirty") - .1, W_(6, 0, "Empty") - .06, "EMPTY FILE", go6, go6 + .25)
    left = num(t, [(go6 + .2, 1800), (ty, 1795), (ap, 1650), (th, 1640), (bk6, 1620), (m7, 1385), (run, 1378), (mg, 1330), (fm, 1328), (fn6, 1071), (hl, 1071), (tw6, 1010), (ho6, 956), (ho6 + .2, 956), (DUR[6], 956)]); once(go6 + .2, "whoosh_s")
    if run - .02 > t or t > run + .2: hud(img, 2, left, t=t)
    if t < mo: once(e6 - .02, "lamp"); once(e6 + .02, "shimmer"); big(img, t, W_(6, 0, "Blender") - .1, "BLENDER", W / 2, 720, 190, SUN, YEL, e6 - W_(6, 0, "Blender") + .02, rot=0); slam(img, t, e6 - .04, "ALLOWED!", W / 2, 730, 200, GREEN, WHITE, None, once, "score"); return img
    if t < ty: once(W_(6, 1, "mouse"), "buzzer"); return shake(img, t, W_(6, 1, "mouse"), .3, 18)
    if t < th: keys_snd(t, once, ty + .1, th - .4); big(img, t, ty + .02, "IT TYPES", 1130, 130, 130, SUN, WHITE, ap - ty - .1, rot=0, lines=False); once(ap + .12, "build"); once(ap + 1.5, "shimmer"); return img
    if t < dk6: [once(W_(6, 2, w) - .1, "pop") for w in ("car", "truck", "stadium") if t >= W_(6, 2, w) - .1]; once(th + .1, "build"); return img
    if t < bk6: once(W_(6, 2, "duck"), "squeak"); slam(img, t, W_(6, 2, "yes") - .05, "AND YES", 520, 420, 170, WHITE, None, W_(6, 2, "duck") - W_(6, 2, "yes") - .05, once, "tag"); slam(img, t, W_(6, 2, "duck") - .08, "A DUCK", 560, 480, 240, YEL, WHITE, None, once, "score"); return img
    if t < m7:
        g = W_(6, 3, "Claude") - .1; s = W_(6, 3, "At") - .1; tag(img, t, bk6 + .1, "BLENDER PAINTS", 470, 866 if False else 128 + 60, SUN, 50, None, once=once); tag(img, t, g, "CLAUDE TYPES", 1400, 128, MINT, 50, None, once=once); keys_snd(t, once, g, m7 - .3)
        for i in range(8): (t >= bk6 + .3 + i * .4) and once(bk6 + .3 + i * .4, "blip")
        slam(img, t, s, "AT THE SAME TIME", W / 2, 770, 150, YEL, SUN, None, once, "slam"); return img
    if t < run: big(img, t, m7 + .02, "MINUTE 7", W / 2, 300, 200, SUN, WHITE, None, rot=0); once(m7, "whoosh_dn"); chip(img, t, W_(6, 4, "First") - .08, "FIRST START", W / 2, 780, WHITE, 60, None, once); once(run - .22, "enter"); once(run - 1.2, "riser") if run - 1.2 > m7 else None; return dim(img, ease((t - run + .12) / .12) * .9)
    if t < mg:
        w = L(6, 5); once(run, "goalboom"); once(w, "ooh"); img = flash(img, t, run, .5, WHITE, 1.0)
        if t > w: slam(img, t, w, "WOW.", W / 2, 300, 300, WHITE, YEL, None, None)
        return img
    if t < fm:
        flagcard(img, t, mg + .1, "CAR STUCK ON THE WALL", YEL, 9, W / 2 + 170, 196, None, 56, once); a, b = W_(6, 6, "twenty-seven"), W_(6, 6, "seconds"); s0 = W_(6, 6, "stayed")
        if t > s0: v = num(t, [(s0, 0), (a, 6), (b, 27)]); board(img, f"00:{int(v):02d}", 1540, 640, 130, YEL if v < 27 else RED, t, s0); [once(s0 + i * .16, "ledtick") for i in range(int((min(t, b) - s0) / .16) + 1)]; chip(img, t, b, "SECONDS", 1540, 790, WHITE, 54, None, once)
        return img
    if t < fn6:
        nw = W_(6, 7, "Now") - .06; big(img, t, fm + .05, "FIRST: A FRIDGE", 400, 300, 84, WHITE, None, nw - fm - .1, rot=0, lines=False); once(nw + .42, "magnet")
        if t > nw + .42: img = sparks(img, t, nw + .42, W / 2, 560, YEL, 60, 8, 1500); m = W_(6, 7, "magnet") - .1; slam(img, t, m, "FRIDGE MAGNET", 1550, 330, 84, YEL, SUN, None, once, "slam"); (t > m) and paste_c(img, icon("magnet", 250), 1550, 570, 1, min(1, (t - m) / .1), 10 * math.sin(t * 6)); return shake(img, t, nw + .42, .3, 18)
        return img
    if t < hl:
        flagcard(img, t, fn6 + .1, "FANS IN THE GOAL", YEL, 9, W / 2 + 170, 196, None, 60, once); i_ = W_(6, 8, "INSIDE"); b_ = W_(6, 8, "Best") - .08; once(i_, "ducks") if False else None
        if t > b_: slam(img, t, b_, "BEST SEATS", W / 2, 720, 190, YEL, WHITE, None, once, "slam"); once(b_ + .1, "crowd")
        elif t > i_ - .05: once(i_, "lamp"); slam(img, t, i_ - .05, "INSIDE!", W / 2, 720, 190, WHITE, YEL, None, None)
        return img
    if t < tw6: hc = hl + 1.6 / .75; big(img, t, hl + .05, "BACK TO BLENDER", W / 2 + 200, 110, 110, SUN, YEL, hc - hl - .2, rot=0, lines=False); once(hl, "whoosh_s"); once(hc, "shatter"); slam(img, t, hc, "HOLE!", W / 2 + 200, 170, 170, GREEN, WHITE, None, once, "slam"); once(hc + .3, "ducks") if False else None; return shake(img, t, hc, .3, 14)
    if t < ho6:
        lw = W_(6, 10, "That") - .06; once(tw6 + .1, "weed"); big(img, t, W_(6, 10, "tumbleweeds") - .1, "TUMBLEWEEDS", W / 2 + 200, 170, 140, SUN, YEL, lw - W_(6, 10, "tumbleweeds") + .05, rot=0); slam(img, t, lw, "THAT IS THE LAW", W / 2, 720, 190, YEL, WHITE, None, once, "slam"); return shake(img, t, lw, .3, 18)
    handsoff(img, t, ho6 + .08, 0, 2, once); w = W_(6, 11, "With") - .1; board(img, "15:56", W / 2, 480, 220, SUN, t, w); once(w, "led"); chip(img, t, W_(6, 11, "left") - .1, "MINUTES LEFT", W / 2, 700, WHITE, 60, None, once); ag = W_(6, 11, "Again") - .05; slam(img, t, ag, "AGAIN!", W / 2, 480, 300, YEL, SUN, None, once, "slam"); return shake(img, t, ag, .3, 16)


OV[6] = ov6

# ======================================================================== 7  ROUND 2: TEST DRIVE
v7 = W_(7, 0, "Three") - .12; w7 = L(7, 1) - .16; f7 = L(7, 2) - .22; g7 = L(7, 3) - .2; t7 = L(7, 4) - .14; b7 = L(7, 5) - 1.36; r7 = L(7, 6) - .2
SC[7] = [V(0, v7, "b_menu", .4), V(v7, w7, "b_kick", 1.1, cut="slash"), V(w7, f7, "b_wall", .45, cut="whip_r"), V(f7, g7, "b_fly", 2.3 - (W_(7, 2, "sky") - .1 - f7), cut="slats"), V(g7, t7, "b_goal", 1.7 - (W_(7, 3, "explodes") - .02 - g7), cut="punch"), V(t7, b7, "b_truck", .3, cut="whip_l"), V(b7, r7, "b_wreck", 0, cut="slash"), B(r7, DUR[7], lambda t: studio(t, R2, R2b, "30 MINUTES", 6), cut="slats")]


def ov7(img, t, once):
    if t < v7: once(.05, "ducks"); return img
    if t < w7: a, b = W_(7, 0, "Three", 0), W_(7, 0, "three", 1); slam(img, t, a - .05, "3", 700, 500, 330, VIO, WHITE, None, once, "slam"); slam(img, t, W_(7, 0, "against") - .05, "VS", 960, 520, 150, WHITE, None, None, None); slam(img, t, b - .05, "3", 1220, 500, 330, SUN, WHITE, None, once, "slam"); return img
    if t < f7: c = W_(7, 1, "CAN") - .05; once(w7 + .1, "wallrun"); chip(img, t, w7 + .1, "WALLS?", W / 2, 190, WHITE, 60, c - w7 - .1, once); slam(img, t, c, "I CAN!", W / 2, 720, 230, GREEN, WHITE, None, once, "score"); return img
    if t < g7: s = W_(7, 2, "sky") - .1; big(img, t, W_(7, 2, "fly") - .1, "I CAN FLY", W / 2, 720, 170, MINT, WHITE, W_(7, 2, "And") - W_(7, 2, "fly") + .2, rot=0); once(f7 + .1, "boost"); once(s, "goalboom"); once(s + .1, "ducks"); slam(img, t, s + .05, "FROM THE SKY!", W / 2, 740, 190, YEL, WHITE, None, None); return shake(img, t, s, .4, 20)
    if t < t7:
        e = W_(7, 3, "explodes") - .02; f = W_(7, 3, "forty-six") - .1; once(e, "goalboom"); once(f + .1, "ducks"); n = int(num(t, [(f, 0), (f + .6, 46)]))
        if t > f: board(img, f"{n:02d}", 1600, 300, 170, YEL, t, f); chip(img, t, f + .1, "FLYING DUCKS", 1560, 480, YEL, 54, None, once); [once(f + i * .1, "ledtick") for i in range(6)]
        return shake(img, t, e, .4, 22)
    if t < b7: cf = W_(7, 4, "careful") - .06; tk = W_(7, 4, "trucks") - .06; once(tk, "airhorn"); slam(img, t, cf, "CAREFUL!", W / 2, 740, 190, YEL, RED, None, once, "slam"); return edges(img, HAZ, .5 + .4 * math.sin(t * 14)) if t > tk else img
    if t < r7: h = b7 + 1.25; once(h, "crash"); once(h + .12, "goalboom"); slam(img, t, L(7, 5) + .1, "YOU = FIREWORKS", W / 2, 720, 170, YEL, PINK, None, None); img = sparks(img, t, h, W / 2, 440, YEL, 130, 3, 2300, 1.0); img = sparks(img, t, h + .12, 700, 330, PINK, 80, 5, 1700, .9); img = sparks(img, t, h + .24, 1260, 330, MINT, 80, 6, 1700, .9); return shake(img, t, h, .5, 30)
    e8, kn = W_(7, 6, "Eight"), W_(7, 6, "Because") - .1; v = num(t, [(r7 + .1, 0), (e8 - .1, 0), (e8 + .45, 8.4), (e8 + .6, 7.9), (e8 + .7, 8)]); k = ease((t - kn) / .35); x = lerp(W / 2, 560, k); big(img, t, r7 + .04, "30 MINUTES", x, 130, 130, R2, WHITE, None, rot=0); img = gauge(img, x, 520, 310, v, t, 10, R2, f"{int(v + .01)}"); once(r7, "whoosh_s"); once(e8 - .05, "needle"); once(e8 + .55, "score")
    if t > kn: q = Image.new("RGB", (900, 640), (20, 22, 46)); u = ease_back((t - kn) / .36, 1.2); m = blurclip(t); window(img, m, 1370 + (1 - u) * 900, 500, 700, 500, MINT, 8, 0, .1); cm = W_(7, 6, "coming") - .1; slam(img, t, cm, "1 HOUR", 1390, 500, 170, MINT, WHITE, None, once, "slam"); once(kn, "whoosh_s")
    return img


_bc = {}


def blurclip(t):
    """Blurred look at the one hour game (a few frames, looped back and forth)."""
    if not _bc:
        c = Clip(os.path.join(CLIPS, "c_goal.mp4"), 1.3, 1, (480, 270)); _bc["f"] = [c.next().filter(ImageFilter.GaussianBlur(17)) for _ in range(60)]; c.close()
    n = int(t * 30) % 118; return _bc["f"][n if n < 60 else 118 - n]


OV[7] = ov7
