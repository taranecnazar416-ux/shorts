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


# ======================================================================== 8  ROUND 3: BUILD
def peek(img, t, cx, cy, w, h, col=MINT, u=1.0, dark=.35):
    """Everything is blurred, only a slanted window with the bug is sharp."""
    b = blur(img, 14, 2.4, dark); w, h = w * ease_back(u, 1.2), h * ease_out(u); s = h * SK / 2
    if w < 20 or h < 20: return b
    P = [(cx - w / 2 + s, cy - h / 2), (cx + w / 2 + s, cy - h / 2), (cx + w / 2 - s, cy + h / 2), (cx - w / 2 - s, cy + h / 2)]; m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).polygon(P, fill=255); sh = m.filter(ImageFilter.GaussianBlur(26)).point(lambda v: int(v * .6)); b.paste((0, 0, 0), (0, 16), sh); b.paste(img, (0, 0), m); b = glowlay(b, lambda d: d.line([(x / 2, y / 2) for x, y in P + [P[0], P[1]]], fill=col, width=5, joint="curve"), 8, 1.0); ImageDraw.Draw(b).line(P + [P[0], P[1]], fill=mix(col, WHITE, .5), width=4, joint="curve"); return b


w8 = lambda i, w, k=0: W_(8, i, w, k)
go8 = 2.32; op = L(8, 1) - .16; v8 = L(8, 2) - .14; to8 = w8(2, "This", 1) - .16; hd8 = w8(2, "And") - .14; ch8 = L(8, 3) - .16; ro8 = w8(3, "this", 1) - .10; st8 = L(8, 4) - .14; ne8 = w8(4, "In") - .3; ty8 = L(8, 5) - .16; m16 = L(8, 6) - .2; run8 = w8(6, "start") + .66; ze = w8(7, "Zero") - .06; fl8 = L(8, 8) - .18; wg8 = L(8, 9) - .16; tr8 = L(8, 10) - .16; bk8 = w8(10, "And", 1) + .42; ln8 = L(8, 12) - .16; sm8 = L(8, 13) - .14; bo8 = w8(13, "final") - .28; rb8 = w8(13, "And") - .14; ho8 = L(8, 14) - .16
N60 = {k: letters("rounds/r60/snaps/" + v) for k, v in (("phys.js", "0574_phys.js"), ("look.js", "0775_look.js"), ("game.js", "0971_game.js"))}


def fivecars(t):
    im = studio(t, MINT, PINK, "MODELS.PY", 21); n = num(t, [(go8 + .25, 0), (v8, 2400)]); cw = typed(code("rounds/r60/snaps/0263_models.py"), n, t, 1500, 640, "models.py", None, MINT); paste_c(im, tilt(cw, .03, -.08 + .03 * (t - go8)), W / 2, 470)
    f = w8(1, "five") - .16
    for i, s in enumerate(("car3", "toasty3", "hotdog3", "chonk3", "robo3")):
        a = f + i * .11
        if t < a: continue
        u = ease_back((t - a) / .3, 1.5); q = _shade_sprite(s, i); paste_c(im, q, 236 + i * 362, 640 + (1 - u) * 420, .62)
    return im


def _shade_sprite(s, i):
    """Black shape of a car with a neon edge and a question mark (secret until it is shown)."""
    k = ("sil", s)
    if k not in _dr:
        q = sprite(s, 560); a = q.getchannel("A"); im = Image.new("RGBA", (q.width + 80, q.height + 80), (0, 0, 0, 0)); m = Image.new("L", im.size, 0); m.paste(a, (40, 40)); c = (MINT, SUN, RED, VIO, ORG)[i]; g = m.filter(ImageFilter.GaussianBlur(11)); G = Image.new("RGBA", im.size, c + (0,)); G.putalpha(g.point(lambda v: min(255, int(v * 1.5)))); im = Image.alpha_composite(im, G); im.paste((8, 9, 20, 255), (0, 0), m); T_ = ktext("?", 120, c); im.alpha_composite(T_, (int(im.width / 2 - T_.width / 2), int(im.height / 2 - T_.height / 2 + 30))); _dr[k] = im
    return _dr[k]


def typing8(t):
    """Three files at the same time, the counter runs."""
    im = studio(t, MINT, PINK, "TYPING", 22); u = (t - ty8) / (m16 - ty8)
    for i, (f, p, x, y, c, r) in enumerate((("phys.js", "0574_phys.js", 372, 470, YEL, .10), ("look.js", "0775_look.js", 960, 430, PINK, 0), ("game.js", "0971_game.js", 1548, 470, MINT, -.10))):
        a = ty8 + .05 + i * .16; v = ease_back((t - a) / .32, 1.2)
        if t < a: continue
        n = N60[f] * min(1, max(0, (u - i * .04) / (.92 - i * .02))); paste_c(im, tilt(typed(code("rounds/r60/snaps/" + p, 0, 34, 3000), n, t, 600, 560, f, None, c, 22), .02, r), x, y + (1 - v) * 900)
    return im


def dash(t):
    """Dashboard that wakes up: the needles sweep, like in a real car."""
    s = w8(6, "First") - .06; im = Image.new("RGB", (W, H), (5, 6, 14)); on = t > s; k = 0
    if on: q = (t - s) / (run8 - s); k = num(q, [(.12, 0), (.5, 10.2), (.62, 10.2), (.95, 1.2)]); im = studio(t, MINT, PINK, "START", 23)
    im = gauge(im, 420, 500, 270, k, t, 10, MINT, f"{int(k):d}", label="SPEED") if on else im; im = gauge(im, 1500, 500, 270, k * .92, t, 10, PINK, f"{int(k * .92):d}", label="BOOST") if on else im
    return im


SC[8] = [B(0, go8 + .2, startcard(3, go8)), B(go8 + .2, v8, fivecars, cut="punch"), V(v8, to8, "s_volt", .15, 1.75, cut="neon", fx=lambda im, t: zoom(bloom(im, .4), 1.18, 860, 560)), V(to8, hd8, "s_toasty", .15, 1.75, cut="whip_l", fx=lambda im, t: zoom(bloom(im, .4), 1.18, 860, 560)), V(hd8, ch8, "s_hotdog", .1, 1.2, cut="whip_r", fx=lambda im, t: zoom(bloom(im, .4), 1.18, 860, 560)), V(ch8, ro8, "s_chonk", .62, 1.35, cut="punch", fx=lambda im, t: zoom(bloom(im, .4), 1.18, 816, 600)), V(ro8, st8, "s_robo", .1, 1.04, cut="slash", fx=lambda im, t: zoom(bloom(im, .4), 1.2 + .95 * ease((t - w8(3, "Look") + .1) / .5), lerp(810, 1010, ease((t - w8(3, "Look") + .1) / .5)), lerp(600, 300, ease((t - w8(3, "Look") + .1) / .5)))),
         V(st8, ne8, "s_stad60", .1, 1.2, cut="slats", fx=lambda im, t: bloom(im, .4)), V(ne8, ty8, "c_city", .2, 1.5, cut="up", fx=lambda im, t: zoom(im, lerp(1.0, 1.12, (t - ne8) / 3))), B(ty8, m16, typing8, cut="slats"), B(m16, run8, dash, cut="none"), V(run8, fl8, "c_start", .2, cut="none", fx=lambda im, t: spoiler(im, t, 1, "CLASSIFIED", True, 2.6)),
         V(fl8, wg8, "c_flip", .9, cut="whip_l", fx=lambda im, t: peek(im, t, 975 if t > fl8 + 1.1 else lerp(975, 975, 1), lerp(470, 530, ease((t - fl8) / 1.4)), lerp(760, 1420, ease((t - fl8) / 1.4)), lerp(300, 560, ease((t - fl8) / 1.4)), YEL, (t - fl8) / .3)), V(wg8, tr8, "c_wing", 1.0, cut="whip_r", fx=lambda im, t: peek(im, t, 900, 560, 1540, 640, YEL, (t - wg8) / .3)),
         B(tr8, bk8, lambda t: trafficcode(t), cut="slats"), V(bk8, ln8, "c_gone", .25, cut="none"), B(ln8, sm8, lambda t: studio(t, GREEN, MINT, "ORDER", 25), cut="slash"), V(sm8, bo8, "c_storm", .3, cut="drift", fx=lambda im, t: blur(im, 14, 2.3, .15)), V(bo8, rb8, "c_boss", .75, cut="punch", fx=lambda im, t: blur(im, 14, 2.5, .15)), B(rb8, ho8, lambda t: redscene(t, rb8), cut="slash"), V(ho8, DUR[8], "c_intro", .2, cut="slats", fx=lambda im, t: spoiler(im, t, 1, "CLASSIFIED", True, 2.6))]


def trafficcode(t):
    im = studio(t, MINT, VIO, "CITY", 24); c, a, b = _off74("rounds/r60/snaps/1375_look.js", "const traffic"); n = num(t, [(tr8 + .1, a), (bk8 - .15, a + 560)]); paste_c(im, tilt(typed(c, n, t, 1500, 700, "look.js", None, MINT), .03, .07 - .03 * (t - tr8)), W / 2, 540); return im


def _off74(p, key):
    c = code(p, 0, 74, 9000); no = next(i + 1 for i, l in enumerate(open(os.path.join(HERE, p)).read().split("\n")) if key in l); r = [i for i, (q, n) in enumerate(c.rows) if n == no][0]; return c, int(c.cum[r]), int(c.cum[r + 1])


def wordrow(img, t, items, once, y=190, z=178):
    """Words that slam in one after the other, evenly spaced: [(word, time, colour)]."""
    g = z * .26; L_ = [tw(w, z) for w, *_ in items]; x = W / 2 - (sum(L_) + (len(items) - 1) * g) / 2
    for (w, a, c), l in zip(items, L_): slam(img, t, a, w, x + l / 2, y, z, c, None, None, once, "slam"); x += l + g


def donot(img, t, ts, once): wordrow(img, t, [(w, a - .06, c) for w, a, c in zip(("DO", "NOT", "PRESS."), ts, (WHITE, RED, WHITE))], once)


def redscene(t, t0, press_=None):
    """The red button, close."""
    im = studio(t, RED, HAZ, "DO NOT PRESS", 26); d = 0
    if press_ and t > press_: d = min(1, (t - press_) / .05) * (1 - .8 * ease((t - press_ - .12) / .2))
    u = ease_back((t - t0) / .34, 1.2); k = 1 + .02 * math.sin(t * 7); paste_c(im, redbutton(round(d, 1), 620), W / 2, 500 + (1 - u) * 900, k); return im


def ov8(img, t, once):
    if t < go8 + .2:
        o = w8(0, "One") - .08; big(img, t, .48, "ROUND 3", W / 2, 510, 250, MINT, WHITE, go8 - .3, rot=0); once(.48, "whoosh_s")
        wordrow(img, t, [(w.upper() + ".", w8(0, w) - .04 + i * .06, (WHITE, YEL, PINK)[i]) for i, w in enumerate(("One", "Full", "Hour"))], once, 725, 165)
        return lamps(img, t, .3, .28, go8, once, 210, 58)
    left = num(t, [(go8 + .2, 3600), (v8, 3337), (st8, 3280), (ty8, 3202), (m16, 2629), (run8, 2613), (fl8, 2596), (wg8, 2383), (tr8, 2300), (bk8, 2212), (ln8, 2205), (sm8, 2100), (rb8, 1960), (ho8, 1278)]); once(go8 + .2, "whoosh_s")
    if t < v8: hud(img, 3, left, t=t); keys_snd(t, once, go8 + .3, v8 - .2); [once(w8(1, "five") - .16 + i * .11, "pop") for i in range(5) if t >= w8(1, "five") - .16 + i * .11]; return img
    cars = ((v8, to8, "VOLT", (92, 70, 5), MINT, "boost"), (to8, hd8, "THE TOASTER", (64, 78, 100), SUN, "pop"), (hd8, ch8, "HOT DOG", (80, 60, 98), RED, "honk"), (ch8, ro8, "BIG CHONK", (58, 100, 20), VIO, "airhorn"))
    for a, b, nm, sts, c, s in cars:
        if a <= t < b:
            hud(img, 3, left, t=t); tn = {"VOLT": w8(2, "fast"), "THE TOASTER": w8(2, "toaster"), "HOT DOG": w8(2, "hot"), "BIG CHONK": w8(3, "monster")}[nm] - .1; once(a + .1, "build"); once(tn + .02, s); namecard(img, t, tn, nm, sts, c, 90, 640, once); return img
    if t < st8: hud(img, 3, left, t=t); once(ro8 + .1, "build"); lk8 = w8(3, "Look") - .1; namecard(img, t, w8(3, "Claude's") - .1, "CLAUDE-MOBILE", (88, 88, 0), ORG, 90, 640, once) if t < lk8 + .15 else None; (t > lk8 + .3) and (once(lk8 + .3, "shimmer"), slam(img, t, lk8 + .3, "THE STAR", W / 2, 740, 200, ORG, WHITE, None, None)); return sparks(img, t, lk8 + .3, W / 2, 420, ORG, 60, 4, 1500)
    hud(img, 3, left, t=t)
    if t < ne8: once(st8 + .1, "build"); big(img, t, w8(4, "stadium") - .1, "THE STADIUM", W / 2 + 200, 150, 140, MINT, WHITE, None, rot=0); chip(img, t, w8(4, "skyscraper") - .15, "ON A SKYSCRAPER", W / 2, 780, PINK, 60, None, once); return img
    if t < ty8: once(ne8 + .1, "whoosh_s"); big(img, t, w8(4, "neon") - .1, "NEON CITY", W / 2 + 200, 150, 150, PINK, WHITE, None, rot=0); d_ = w8(4, "duck") - .1; slam(img, t, d_, "DUCK SOAP", W / 2, 720, 210, YEL, WHITE, None, once, "slam"); once(d_ + .1, "squeak"); return img
    if t < m16:
        tot = int(sum(N60.values()) * min(1, (t - ty8) / (m16 - ty8 - .3))); keys_snd(t, once, ty8, m16 - .3); w0 = w8(5, "Without") - .1
        if t < w0: board(img, f"{tot:06d}", W / 2, 775, 92, YEL, t, ty8 + .3); chip(img, t, ty8 + .5, "LETTERS", W / 2 + 440, 775, WHITE, 48, None, once)
        else: slam(img, t, w0, "TESTS:  0", W / 2, 765, 190, RED, (255, 150, 100), None, once, "slam")
        return img
    if t < run8:
        big(img, t, m16 + .02, "MINUTE 16", W / 2 + 40, 170, 170, MINT, WHITE, None, rot=0); once(m16, "whoosh_dn"); s = w8(6, "First") - .06; once(s, "lamp"); once(s + .12, "rev"); once(run8 - .9, "riser"); chip(img, t, s, "FIRST START", W / 2, 500, WHITE, 62, None, once); return dim(img, ease((t - run8 + .14) / .14) * .95)
    if t < fl8:
        w = L(8, 7) - .08; once(run8, "goalboom"); img = flash(img, t, run8, .5, WHITE, 1.0)
        if t > w: slam(img, t, w, "IT WORKS", W / 2, 460, 230, MINT, WHITE, ze - w, once, "score")
        if t > ze: slam(img, t, ze, "0 ERRORS", W / 2, 460, 290, GREEN, WHITE, None, once, "scorebig")
        return img
    if t < wg8: flagcard(img, t, fl8 + .1, "SCREENS UPSIDE DOWN", YEL, 9, W / 2 + 170, 196, None, 56, once); return img
    if t < tr8: flagcard(img, t, wg8 + .1, "WING FLYING ALONE", YEL, 9, W / 2 + 170, 196, None, 58, once); a = w8(9, "flying") - .1; pointer(img, t, a, 330, 830, 300, 520, YEL, .25); chip(img, t, a + .1, "1 METER", 430, 845 - 20, YEL, 60, None, once); return img
    if t < bk8: keys_snd(t, once, tr8, bk8 - .2); chip(img, t, w8(10, "traffic") - .1, "+ TRAFFIC", W / 2 + 160, 130, MINT, 70, None, once); return dim(img, ease((t - w8(10, "And", 1)) / .5) * .5)
    if t < ln8:
        once(bk8, "powerdown"); g = w8(11, "gone") - .08
        if t > g: slam(img, t, g, "WORLD NOT FOUND", W / 2, 520, 180, WHITE, (150, 156, 196), None, once, "slam")
        return img
    if t < sm8:
        o = w8(12, "order") - .1; fx = w8(12, "fixes") - .05; b = Image.new("RGBA", (1100, 420), (12, 13, 28, 248)); d = ImageDraw.Draw(b); ok = ease((t - fx) / .3); c = GREEN if t > fx else RED; d.rectangle([0, 0, 9, 420], fill=c); d.rectangle([10, 0, 1100, 66], fill=(24, 26, 50, 255)); T_ = ktext("look.js", 34, WHITE, "x"); b.alpha_composite(T_, (30, int(34 - T_.height / 2))); f = font(74, "monob"); y0, y1 = 158, 306
        for s, a, z, cc in (("people();", y1, y0, (170, 220, 255)), ("traffic();", y0, y1, YEL)): y = lerp(a, z, ok); hl = s[0] == "t"; d.rectangle([24, y - 58, 1076, y + 58], fill=(shade(c, .28) if hl else (26, 28, 56)) + (255,)); d.text((70, y), s, font=f, fill=mix(c, WHITE, .75) if hl else cc, anchor="lm"); T_ = ktext("1" if y < 232 else "2", 74, c if hl else (120, 126, 170)); b.alpha_composite(T_, (int(985 - T_.width / 2), int(y - T_.height / 2)))
        u = ease_back((t - ln8) / .3, 1.2); paste_c(img, shadowed(b, 20, .6, 16), W / 2, 540 + (1 - u) * 800); once(ln8, "whoosh_s"); once(fx, "wrench")
        chip(img, t, o, "WRONG ORDER", W / 2, 268, RED, 70, fx - o - .05, once, tcol=WHITE); flagcard(img, t, fx + .02, "ORDER FIXED", GREEN, 9, W / 2 + 170, 196, None, 62, once, "fixflag"); return img
    if t < bo8: slam(img, t, w8(13, "storm") - .1, "STORM", W / 2, 500, 330, (160, 200, 255), WHITE, None, once, "thunder"); return img
    if t < rb8: slam(img, t, w8(13, "boss") - .12, "FINAL BOSS", W / 2, 500, 260, RED, YEL, None, once, "goalboom"); return shake(img, t, w8(13, "boss") - .1, .4, 24)
    if t < ho8:
        once(rb8 + .1, "alarm")
        donot(img, t, [w8(13, w) for w in ("DO", "NOT", "PRESS")], once)
        return edges(img, RED, .5 + .4 * math.sin(t * 12))
    handsoff(img, t, ho8 + .05, 0, 3, once); a = w8(14, "minute") - .1; board(img, "38:41", W / 2, 500, 230, MINT, t, a); once(a, "led"); return img


OV[8] = ov8

# ======================================================================== 9  THE REVEAL
w9 = lambda i, w, k=0: W_(9, i, w, k); it9 = w9(0, "It's") - .08; t10, t30, t60 = L(9, 1) - .14, L(9, 2) - .14, L(9, 3) - .14; op9 = 6.34; ni9 = L(9, 4) - .14; fl9 = L(9, 5) - .14; sc9 = w9(5, "And") - .1; lp9 = L(9, 6) - .16; cut9 = 8.25
SC[9] = [V(0, t10, "c_goal", 1.2, cut="none", fx=lambda im, t: spoiler(im, t, 1, r=2.6)), V(t10, t30, "a_goal", 1.05, cut="slash"), V(t30, t60, "b_goal", 1.15, cut="slats"), V(t60, op9, "c_duel", .0, .5, cut="punch", fx=lambda im, t: spoiler(im, t, 1, r=2.9)), V(op9, cut9, "c_duel", .3, cut="none", fx=lambda im, t: zoom(bloom(im, .25 + .9 * max(0, 1 - (t - op9) / .5)), 1.22 - .22 * ease_out((t - op9) / .7))),
         V(cut9, ni9, "c_intro", .0, 1.25, cut="up"), V(ni9, fl9, "c_garage", .0, 1.12, cut="punch"), V(fl9, sc9, "c_floor", .0, cut="whip_l"), V(sc9, lp9, "c_screen", .3, 1.05, cut="up", fx=kenburns(1.0, 1.25, sc9, lp9, 960, 470)), V(lp9, DUR[9], "c_loop2", .0, .995, cut="slash")]


def ov9(img, t, once):
    if t < t10:
        big(img, t, .5, "THE BLUR", W / 2, 500, 230, WHITE, YEL, it9 - .5, rot=0); slam(img, t, it9, "IT'S TIME", W / 2, 500, 280, YEL, SUN, None, once, "slam"); once(.1, "shimmer"); return img
    if t < t30: board(img, "10:00", W / 2, 132, 150, R1, t, t10 + .02); once(t10 + .05, "led"); big(img, t, t10 + .05, "10 MINUTES", W / 2, 720, 190, R1, WHITE, None, rot=0); once(t10 + .62, "goalboom"); return img
    if t < t60: board(img, "30:00", W / 2, 132, 150, R2, t, t30 + .02); once(t30 + .05, "led"); big(img, t, t30 + .05, "30 MINUTES", W / 2, 720, 190, R2, WHITE, None, rot=0); once(t30 + .55, "goalboom"); return img
    if t < op9: slam(img, t, t60 + .1, "1 HOUR", W / 2, 500, 330, MINT, WHITE, None, once, "slam"); once(op9 - .9, "riser"); return dim(img, ease((t - op9 + .1) / .1) * .9)
    if t < ni9:
        once(op9, "drop"); once(op9 + .02, "shatter"); img = flash(img, t, op9, .55, WHITE, 1.0)
        if t < op9 + .8: img = sparks(img, t, op9, W / 2, 540, MINT, 120, 5, 2600, .8, spread=6.283)
        return img
    if t < fl9:
        n = w9(4, "Nitro") - .1; a = w9(4, "an") - .1; e = w9(4, "less") - .1; once(n, "score"); tag(img, t, a, "TYPED BY AN AI", 1860, 110, ORG, 66, None, WHITE, icon=claude_icon(80, 0, WHITE), anchor="r", once=once); keys_snd(t, once, a, e); (t > e) and board(img, "60:00", 1530, 320, 150, MINT, t, e); once(e, "led"); chip(img, t, w9(4, "hour"), "REAL TIME", 1530, 470, WHITE, 50, None, once); return img
    if t < sc9: chip(img, t, w9(5, "mirror") - .15, "MIRROR FLOOR", W / 2, 160, MINT, 74, None, once); once(fl9 + .1, "pass"); return img
    if t < lp9: chip(img, t, w9(5, "Live") - .1, "LIVE", 180, 140, RED, 84, None, once, tcol=WHITE); (t > w9(5, "Live")) and int(t * 4) % 2 and ImageDraw.Draw(img).ellipse([318, 112, 374, 168], fill=RED); return img
    for w, s, c in (("wall", "UP THE WALL", MINT), ("ceiling", "OVER THE CEILING", PINK), ("side", "AND DOWN!", YEL)):
        a = w9(6, w) - .12; nxt = {"wall": w9(6, "ceiling"), "ceiling": w9(6, "side"), "side": 99}[w] - .14
        if a <= t < nxt: big(img, t, a, s, W / 2, 740, 170, c, WHITE, 1.35 if w == "side" else None, rot=0); once(a, "whoosh")
    once(lp9 + .2, "turbo"); once(lp9 + 1.0, "wallrun"); e9 = w9(6, "side") + 1.25; big(img, t, e9, "NO GRAVITY? NO PROBLEM", W / 2, 740, 130, WHITE, MINT, None, rot=0); return img


OV[9] = ov9

# ======================================================================== 10  GOALS
w10 = lambda i, w, k=0: W_(10, i, w, k); gl = w10(1, "GOAL"); f10 = gl - 1.8; ev10 = L(10, 2) - .16; so10 = w10(2, "So") - .14; tt10 = 11.82; lo10 = w10(3, "I") + .14; og = L(10, 5); ow10 = og + .12 - 5.4
SC[10] = [V(0, f10, "c_long2", .0), V(f10, ev10, "c_fly", 0, cut="slash"), V(ev10, so10, "c_dog", 0, cut="punch"), V(so10, tt10, "c_garage", 1.02, .7, cut="whip_l", fx=lambda im, t: zoom(im, 1 + .62 * ease((t - so10) / 1.3), lerp(960, 1200, ease((t - so10) / .9)), 560)), V(tt10, lo10, "c_toast", 0, cut="slats"), V(lo10, ow10, "c_crowd", .4, cut="up"), V(ow10, DUR[10], "c_own", 0, cut="drift")]


def ov10(img, t, once):
    if t < f10: big(img, t, w10(0, "Time") - .1, "TIME TO FLY", W / 2, 740, 190, MINT, WHITE, None, rot=0); once(.2, "boost"); once(w10(0, "fly"), "whoosh"); return img
    if t < ev10:
        once(f10 + .1, "boost"); once(gl - 1.2, "riser"); once(gl - .02, "goalboom"); once(gl + .1, "crowd"); n = w10(1, "Two") - .08; v = int(num(t, [(n, 0), (w10(1, "thirteen"), 213)]))
        if t > n: board(img, f"{v:03d}", W / 2 - 60, 730, 190, YEL, t, n); chip(img, t, w10(1, "kilometers") - .1, "KM/H", W / 2 + 400, 760, WHITE, 90, None, once); [once(n + i * .1, "ledtick") for i in range(8)]
        return shake(img, t, gl, .6, 30)
    if t < so10: h = ev10 + .53; once(h, "goalboom"); once(h + .1, "crowd"); big(img, t, w10(2, "own") - .1, "HOT DOG GOAL", W / 2, 740, 180, RED, YEL, None, rot=0); return shake(img, t, h, .4, 20)
    if t < tt10: once(so10 + .05, "pop"); once(so10 + .3, "riser"); return edges(img, SUN, .35 + .25 * math.sin(t * 9))
    if t < lo10: h = tt10 + .6; once(h, "goalboom"); once(h + .1, "crowd"); s = w10(3, "smiling") - .1; slam(img, t, w10(3, "giant") - .1, "GIANT", 425, 750, 140, SUN, WHITE, None, once, "slam"); slam(img, t, s, "SMILING", 948, 750, 140, YEL, WHITE, None, once, "slam"); slam(img, t, w10(3, "toast") - .06, "TOAST", 1490, 750, 140, SUN, WHITE, None, once, "slam"); return shake(img, t, h, .4, 20)
    if t < ow10: slam(img, t, lo10 + .1, "I LOVE THIS GAME", W / 2, 720, 180, PINK, WHITE, None, once, "score"); once(lo10, "crowd"); return img
    j, h_ = w10(4, "jump"), w10(4, "hit"); once(ow10 + .1, "boost")
    if t < og: ticks(img, t, [(j - .05, "PERFECT JUMP"), (h_ - .05, "PERFECT HIT")], 66, 250, once, MINT, 56, 112); once(og - 1.4, "riser"); slam(img, t, w10(4, "And") + .75, "WAIT...", W / 2, 720, 210, WHITE, YEL, None, once, "needle"); return img
    once(og + .1, "goalboom"); once(og + .25, "sad"); slam(img, t, og + .12, "OWN GOAL", W / 2, 720, 260, RED, (255, 150, 90), None, once, "slam"); return grey(shake(img, t, og + .1, .5, 26), .75 * ease((t - og - .9) / .5)) if t > og + .9 else shake(img, t, og + .1, .5, 26)


OV[10] = ov10

# ======================================================================== 11  PIT STOP (subscribe 2 of 3)
w11 = lambda i, w, k=0: W_(11, i, w, k); lk11, sb11, dn11 = w11(1, "like"), w11(1, "Subscribe") + .3, L(11, 2) - .06; wh11 = [w11(1, "wheel") + .1, w11(1, "other") + .05, w11(1, "three") + .02, w11(1, "three") + .3]
SC[11] = [V(0, DUR[11], "s_pit", 0, fx=lambda im, t: bloom(im, .45))]


def ov11(img, t, once):
    big(img, t, .2, "PIT STOP!", W / 2, 160, 200, YEL, SUN, L(11, 1) - .3, rot=0); once(.15, "skid_s"); chip(img, t, w11(0, "new") - .1, "NEEDS 4 WHEELS", W / 2, 320, WHITE, 60, L(11, 1) - .1 - w11(0, "new"), once)
    img = press(img, t, lk11 + .02, lk11 - .5, button("LIKE", "like", BLUE, size=66), button("LIKED", "like", BLUE, True, size=66), 330, 330, once, "click", (120, 180, 255)); img = press(img, t, sb11, sb11 - .5, button("SUBSCRIBE", "bell", SUBR, size=58), button("SUBSCRIBED", "bell", (90, 96, 130), True, size=54), 370, 520, once, "click", (255, 120, 120))
    for a in wh11: once(a, "wrench")
    n = sum(t >= a for a in wh11); s0 = L(11, 1) - .1
    if t > s0: v = min(t, dn11) - s0; board(img, f"{v:04.1f}", 1600, 200, 130, YEL if t < dn11 else GREEN, t, s0); tag(img, t, s0 + .1, f"WHEELS  {n} / 4", 1600, 350, MINT if n == 4 else WHITE, 50, None, once=once)
    if t > dn11: once(dn11, "bonk"); once(dn11 + .06, "score"); slam(img, t, dn11, "DONE!", W / 2, 730, 230, GREEN, WHITE, w11(2, "Fastest") - dn11 + .2, None); slam(img, t, w11(2, "Fastest") + .22, "FASTEST PIT STOP EVER", W / 2, 750, 140, YEL, WHITE, None, once, "slam"); img = sparks(img, t, dn11, W / 2, 700, YEL, 90, 4, 1900); once(w11(2, "Thank"), "turbo")
    return shake(img, t, dn11, .35, 18)


OV[11] = ov11

# ======================================================================== 12  SECRET BUTTONS
w12 = lambda i, w, k=0: W_(12, i, w, k); k1, k2, k3, k7 = w12(0, "One"), w12(1, "Two"), w12(2, "Three"), w12(3, "Seven"); rb12 = L(12, 4) - .16; pr12 = w12(5, "pressed") + .02; KEYS = ((k1, "1", MINT, "GIANT BALL"), (k2, "2", YEL, "2000 DUCKS"), (k3, "3", PINK, "DISCO"), (k7, "7", (120, 180, 255), "STORM"))


def keyboard(t):
    """Eight keys on the table, the first one goes down."""
    im = studio(t, MINT, YEL, "SECRET", 31)
    for i in range(8):
        a = .08 + i * .055; u = ease_back((t - a) / .3, 1.5)
        if t < a: continue
        d = max(0, 1 - abs(t - k1 - .05) / .12) if i == 0 else 0; x, y = 430 + (i % 4) * 353, 380 + (i // 4) * 270; paste_c(im, keycap(str(i + 1), round(d, 1), 200, (MINT, YEL, PINK, VIO, SUN, (120, 200, 255), (120, 180, 255), RED)[i]), x, y + (1 - u) * 900, 1)
    return im


SC[12] = [B(0, k1 + .12, keyboard), V(k1 + .12, k2 + .06, "c_big", .1, 1.4, cut="punch"), V(k2 + .06, k3 + .06, "c_ducks", 0, 1.75, cut="slash"), V(k3 + .06, k7 + .06, "c_disco", 1.85, .86, cut="neon"), V(k7 + .06, rb12, "c_storm", 0, 1.5, cut="slats"), B(rb12, pr12 + .16, lambda t: redscene(t, rb12, pr12), cut="drift"), V(pr12 + .16, DUR[12], "c_red", .5, cut="punch")]


def ov12(img, t, once):
    if t < k1 + .12:
        big(img, t, .5, "SECRET BUTTONS", W / 2, 165, 160, YEL, WHITE, None, rot=0); once(.5, "whoosh_s"); [once(.08 + i * .055, "ledtick") for i in range(8)]; once(k1, "button"); return punch(img, t, k1, .06, .2, 430, 380)
    if t < rb12:
        for i, (a, ch, c, nm) in enumerate(KEYS):
            if i == 0:
                if a + .12 <= t < a + 1.5: q = ease_in((t - a - 1.2) / .3); paste_c(img, keycap(ch, 0, 230, c), 250 - 500 * q, 700, 1)
                continue
            if a - .34 <= t < a + 1.4: u, q, d = ease_back((t - a + .34) / .26, 1.4), ease_in((t - a - 1.1) / .3), max(0, 1 - abs(t - a) / .1); once(a - .02, "button"); paste_c(img, keycap(ch, round(d, 1), 230, c), 250 - (1 - u) * 600 - 500 * q, 700, 1)
        for a, s in ((k1 + .2, "slam"), (k2 + .1, "ducks"), (k2 + 1.4, "ducks"), (k3 + .1, "disco"), (k3 + 2.05, "goalboom"), (k7 + .1, "thunder"), (k7 + 1.3, "thunder")):
            if t >= a: once(a, s)
        a = [x for x, *_ in KEYS if t >= x + .06]; return flash(img, t, a[-1] + .06, .22, WHITE, .8) if a else img
    if t < pr12 + .16:
        once(rb12 + .05, "alarm")
        donot(img, t, [w12(4, w) for w in ("DO", "NOT", "PRESS")], once)
        a = L(12, 4) + 1.72; e = ease((t - a) / (pr12 - a - .05)); j = 9 * math.sin(t * 34) * (e < 1) * (t > a); (t > a) and paste_c(img, icon("cursor", 170), lerp(1900, 1010, e) + j, lerp(1250, 470, e), 1 - .12 * max(0, 1 - abs(t - pr12) / .08)); once(a + .1, "heart"); once(pr12, "button"); return edges(flash(img, t, pr12, .3, RED, .8), RED, .5 + .4 * math.sin(t * 12))
    z = pr12 + .16; once(z, "alarm"); once(z + .5, "riser"); g = z + 1.62; once(g, "bigduck"); a = z + 2.3
    if t > a: q = _bubble("why did I even make that button"); u = ease_back((t - a) / .3, 1.3); paste_c(img, q, 640 - (1 - u) * 1300, 800, 1); once(a, "pop")
    return shake(flash(img, t, z, .3, RED, .7), t, g, .7, 34)


def _bubble(s):
    """The chat line of the game, big."""
    k = ("bub", s)
    if k not in _dr: w = int(tw(s, 46, "x")) + 190; b = slab(w, 118, INK, edge=(60, 64, 104), ew=4, alpha=244, bar=ORG, bw=16).copy(); b.alpha_composite(claude_icon(70), (58, 24)); T_ = ktext(s, 46, WHITE, "x"); b.alpha_composite(T_, (int(142 - (T_.width - tw(s, 46, "x")) / 2), int(59 - T_.height / 2))); _dr[k] = shadowed(b, 16, .6, 12)
    return _dr[k]


OV[12] = ov12

NOCAP = {(13, 7)}                                     # the words are already on the screen, very big
# ======================================================================== 13  THE LAST MATCH
w13 = lambda i, w, k=0: W_(13, i, w, k); cs13 = L(13, 1) - .15; ms13 = w13(1, "I") - .10; tw13 = w13(1, "Two") - .10; ot13 = w13(1, "Overtime") - .14; ky13 = L(13, 2) - .14; e13 = w13(2, "eight") + .05; fg13 = 10.38; rd13 = w13(4, "have") - .14; pr13 = 16.28; ko13 = pr13 + .18; em13 = L(13, 6) - .16; wi13 = L(13, 7) - .16
SC[13] = [B(0, cs13, lambda t: studio(t, MINT, ORG, "FINAL", 33)), V(cs13, ms13, "c_cg", .72, cut="slash"), V(ms13, ot13, "c_mg", 1.27, cut="slash"), V(ot13, ky13, "c_ot", .1, cut="slats", fx=lambda im, t: blur(im, 10, 2, .3)), B(ky13, e13 + .1, lambda t: lastkey(t), cut="drift"), V(e13 + .1, fg13, "c_boss", .45, cut="punch"), V(fg13, rd13, "c_fight", .20, cut="slash"), B(rd13, ko13, lambda t: redscene(t, rd13, pr13), cut="slats"), V(ko13, em13, "c_ko", .05, cut="punch"), V(em13, wi13, "c_empty", .45, cut="slash"), V(wi13, DUR[13], "c_win", .1, cut="punch")]


def lastkey(t):
    """The row of keys, only the last one is left."""
    im = studio(t, RED, ORG, "NUMBER 8", 34); n = w13(2, "button") + .12; f = ease((t - n) / .35)
    for i in range(8):
        a = ky13 + .04 + i * .05; u = ease_back((t - a) / .28, 1.5)
        if t < a: continue
        d = max(0, 1 - abs(t - e13) / .1) if i == 7 else (1 if i in (0, 1, 2, 6) else 0); x = 219 + i * 212
        if i < 7: paste_c(im, keycap(str(i + 1), d, 150, (90, 96, 130)), x, 520 + (1 - u) * 800 + f * 900, 1)
        else: paste_c(im, keycap("8", round(d, 1), 330, RED), lerp(x, W / 2, f), 510 + (1 - u) * 800, lerp(.46, 1.15, f))
    return im


def ov13(img, t, once):
    if t < cs13: return versus(img, t, .12, "car3", "robo3", "ME", "CLAUDE", MINT, ORG, once)
    if t < ms13: g = cs13 + .45; once(cs13 + .02, "launch"); once(g, "goalboom"); slam(img, t, w13(1, "scores") - .08, "CLAUDE  2 : 1", W / 2, 730, 190, ORG, WHITE, None, once, "slam"); return shake(img, t, g, .35, 20)
    if t < ot13:
        g = ms13 + .33; once(g, "goalboom"); once(g + .1, "crowd")
        if t > tw13: once(tw13, "led"); board(img, "2:2", W / 2, 690, 210, YEL, t, tw13)
        else: slam(img, t, w13(1, "score") - .06, "ME!", W / 2, 720, 230, MINT, WHITE, None, once, "slam")
        return shake(img, t, g, .35, 20)
    if t < ky13: once(ot13, "airhorn"); slam(img, t, ot13 + .06, "OVERTIME", W / 2, 520, 300, YEL, SUN, None, once, "slam"); return edges(img, YEL, .6)
    if t < e13 + .1: big(img, t, ky13 + .5, "THE LAST BUTTON", W / 2, 190, 160, WHITE, RED, None, rot=0); once(ky13 + .05, "whoosh_s"); once(w13(2, "button") + .1, "whoosh"); once(e13, "button"); return punch(img, t, e13, .08, .2)
    if t < fg13: z = e13 + .1; once(z + .3, "grow"); once(z + .95, "bossin"); (t > w13(3, "Claude") - .05) and once(w13(3, "Claude") - .05, "engineloop"); return shake(flash(img, t, z, .25, RED, .8), t, z + .9, .6, 26)
    if t < rd13:
        h = fg13 + .93; once(fg13 + .1, "boost"); once(h, "crash"); once(h + .3, "sad"); slam(img, t, w13(3, "mistake") + .05, "MISTAKE", W / 2, 720, 230, RED, (255, 150, 90), 1.5, once, "slam"); return shake(img, t, h, .5, 34)
    if t < ko13:
        once(rd13 + .05, "alarm"); once(rd13 + .5, "heart"); slam(img, t, w13(4, "one") + .55, "SORRY, CLAUDE.", W / 2, 200, 190, WHITE, ORG, None, once, "slam"); a = rd13 + .55; e = ease((t - a) / (pr13 - a - .05)); (t > a) and paste_c(img, icon("cursor", 170), lerp(1900, 1010, e), lerp(1250, 470, e), 1 - .12 * max(0, 1 - abs(t - pr13) / .08)); once(pr13, "button"); return edges(flash(img, t, pr13, .3, RED, .8), RED, .5 + .4 * math.sin(t * 12))
    if t < em13:
        b = ko13 + 1.95; once(ko13 + .05, "alarm"); once(ko13 + .4, "riser"); once(b, "bigduck"); once(b + .35, "ducks"); once(b + .1, "crowd"); n = w13(5, "one") - .1; v = int(num(t, [(n, 0), (w13(5, "ducks") - .05, 190)]))
        if t > n: board(img, f"{v:03d}", W / 2 - 160, 710, 160, YEL, t, n); paste_c(img, sprite("duck", 240), W / 2 + 240, 706, ease_back((t - n - .15) / .3, 1.6) if t > n + .15 else .01); [once(n + i * .06, "ledtick") for i in range(8)]; once(w13(5, "ducks"), "squeak")
        return shake(img, t, b, .7, 34)
    if t < wi13:
        g = em13 + 2.5; slam(img, t, w13(6, "empty") - .08, "EMPTY GOAL", W / 2, 200, 190, WHITE, YEL, 1.25, once, "slam"); once(em13 + .15, "engineloop"); once(em13 + .4, "riser"); once(em13 + 1.7, "turbo"); once(em13 + 1.98, "ballhit"); once(g, "goalboom"); once(g + .1, "crowd"); return shake(img, t, g, .5, 30)
    i = w13(7, "I") - .06; once(i, "score"); once(i + .2, "airhorn3"); once(i + .3, "crowd"); slam(img, t, i, "I WIN", W / 2, 640, 300, YEL, WHITE, 1.25, once, "slam"); img = sparks(img, t, i, 260, 900, MINT, 90, 3, 2300, 1.2, -1.2, 1.1); return sparks(img, t, i + .1, 1660, 900, PINK, 90, 4, 2300, 1.2, -1.9, 1.1)


OV[13] = ov13

# ======================================================================== 14  RESULTS
w14 = lambda i, w, k=0: W_(14, i, w, k); r1_, r2_, r3_ = w14(0, "Ten") - .14, L(14, 1) - .14, L(14, 2) - .14; to14 = w14(2, "And") - .12; el14 = L(14, 3) - .14; so14 = L(14, 5) - .16
RES = {1: (r1_, "10 MINUTES", R1, 20914, w14(0, "Twenty") - .1, w14(0, "letters"), 6, w14(0, "Six") - .1), 2: (r2_, "30 MINUTES", R2, 74751, w14(1, "Seventy-four") - .1, w14(1, "letters"), 8, w14(1, "Eight") - .1), 3: (r3_, "1 HOUR", MINT, 152857, w14(2, "More") - .1, w14(2, "letters"), 11, L(14, 3) - .06)}


def resback(ims, t):
    n = 1 if t < r2_ else 2 if t < r3_ else 3; a, nm, c, *_ = RES[n]; im = studio(t, c, (LIME, VIO, PINK)[n - 1], "RESULTS", 40 + n)
    if t > a or n > 1: u = ease_back((t - a) / .34, 1.1); window(im, ims[0], 600 - (1 - u) * 1100, 446, 930, 523, c, 9, 0, .10, 0, 1, 1)
    return im


def podium(ims, t):
    im = studio(t, MINT, YEL, "RESULTS", 44)
    for i, (n, x, h) in enumerate(((1, 372, 330), (2, 960, 430), (3, 1548, 560))):
        a = so14 + .04 + i * .12; u = ease_back((t - a) / .34, 1.2)
        if t < a: continue
        window(im, ims[i], x, 740 - h / 2 + (1 - u) * 1000, 510, h, RES[n][2], 9, 0, 0, 0, 1, 1, (1.0, .5, .5))
    return im


SC[14] = [M(0, r2_, [V(0, 0, "a_goal", .3, .8)], resback), M(r2_, r3_, [V(0, 0, "b_long", .0)], resback, cut="slash"), M(r3_, to14, [V(0, 0, "c_goal", .3)], resback, cut="slash"), M(to14, el14, [V(0, 0, "c_toast", .35, .85)], resback, cut="none"), M(el14, so14, [V(0, 0, "c_disco", 1.85, .70)], resback, cut="none"), M(so14, DUR[14], [V(0, 0, "a_win", .0, .8), V(0, 0, "b_goal", .4), V(0, 0, "c_win", 1.0)], podium, cut="up")]


def ov14(img, t, once):
    big(img, t, .42, "RESULTS", W / 2, 480, 280, YEL, WHITE, r1_ - .55, rot=0); once(.42, "whoosh_s")
    if t < r1_: return img
    if t >= so14:
        once(so14 + .05, "whoosh")
        for i, (n, x, s) in enumerate(((1, 372, "6"), (2, 960, "8"), (3, 1548, "11"))):
            a = so14 + .3 + i * .14
            if t > a: board(img, s, x + 20, 790 - 8, 130, RES[n][2], t, a); once(a, "led"); tag(img, t, a, RES[n][1], x + 30, (355, 255, 125)[i], RES[n][2], 48, None, once=None)
        once(w14(5, "guess"), "ooh"); slam(img, t, w14(5, "Be") - .06, "BE HONEST", 470, 165, 138, WHITE, YEL, None, once, "slam"); return img
    n = 1 if t < r2_ else 2 if t < r3_ else 3; a, nm, c, tot, l0, l1, sc, sa = RES[n]; once(a, "whoosh"); big(img, t, a + .06, nm, W / 2, 96, 126, c, WHITE, None, rot=0)
    if t > l0: v = int(num(t, [(l0, 0), (l1 + .15, tot)])); board(img, f"{v:06d}", 500, 766, 92, c, t, l0); chip(img, t, l0 + .12, "LETTERS", 880, 766, WHITE, 46, None, once); [once(l0 + i * .1, "ledtick") for i in range(int((l1 - l0) / .1) + 1) if t >= l0 + i * .1]
    k = 0 if t < sa else (sc * ease_out((t - sa) / (.5 if n < 3 else .28)) if n < 3 or t < sa + .28 else 11.25 + .12 * math.sin(t * 60)); br = n == 3 and t > sa + .26; u = ease_back((t - a - .16) / .32, 1.2)
    if t > a + .16: img = gauge(img, 1450 + (1 - u) * 900, 460, 285, k, t, 10, RED if br else c, f"{min(11, int(k + .3)):d}", br)
    if t > sa: once(sa, "needle" if n < 3 else "rev"); (n < 3) and once(sa + .42, "score")
    if br: once(sa + .26, "shatter"); once(sa + .3, "goalboom"); img = sparks(img, t, sa + .26, 1610, 420, YEL, 110, 6, 2300, .9, spread=6.283); img = shake(img, t, sa + .26, .6, 34)
    if n == 3 and t > L(14, 4) - .06: slam(img, t, L(14, 4) - .06, "OUT OF 10", 1470, 800, 120, RED, YEL, None, once, "slam")
    return img


OV[14] = ov14

# ======================================================================== 15  GOODBYE (subscribe 3 of 3, 500 likes, Discord)
w15 = lambda i, w, k=0: W_(15, i, w, k); fv15 = w15(0, "hundred") - .1; pt15 = w15(0, "part") - .1; yo15 = w15(0, "You") - .12; wr15 = w15(0, "Write") - .1; sb15 = L(15, 1) - .16; jo15 = w15(1, "And") - .14; dk15 = L(15, 2) - .12
CMTS = (("@you", "a ZOMBIE game!", VIO), ("@also_you", "KART RACING pls", SUN), ("@still_you", "boxing with frogs", GREEN))


def bye(t):
    if t < yo15: return studio(t, YEL, MINT, "PART 2", 50)
    if t < sb15: return studio(t, MINT, VIO, "YOUR IDEA", 51)
    v = 40 + 30 * ease((t - sb15) / .5); im = road(28 * t, MINT, PINK, .95); sh = Image.new("L", (W, H), 0); ImageDraw.Draw(sh).ellipse([W / 2 - 230, 826, W / 2 + 230, 884], fill=170); im.paste((2, 2, 8), (0, 0), sh.filter(ImageFilter.GaussianBlur(16))) if t < jo15 else None; return im


SC[15] = [B(0, DUR[15], bye)]


def comment(name, text, c, w=900):
    k = ("cmt", name, text)
    if k not in _dr:
        b = Image.new("RGBA", (w, 132), (0, 0, 0, 0)); d = ImageDraw.Draw(b); d.rounded_rectangle([0, 0, w - 1, 131], 28, fill=(24, 26, 48, 250), outline=(66, 70, 112), width=3); d.ellipse([24, 26, 104, 106], fill=c); d.text((64, 65), name[1].upper(), font=font(50, "b"), fill=WHITE, anchor="mm"); d.text((130, 40), name, font=font(28, "b"), fill=(158, 164, 200), anchor="lm"); d.text((130, 88), text, font=font(42, "b"), fill=WHITE, anchor="lm"); _dr[k] = shadowed(b, 16, .5, 12)
    return _dr[k]


def ov15(img, t, once):
    if t < yo15:
        val = num(t, [(fv15 - .45, 0), (fv15 + .5, 500)]); img = board500(img, t, .5, val, once, 420); once(.5, "whoosh_s"); [once(fv15 - .4 + i * .11, "ledtick") for i in range(8) if t >= fv15 - .4 + i * .11]
        if val >= 500: once(fv15 + .5, "score"); img = sparks(img, t, fv15 + .5, W / 2, 420, YEL, 90, 3, 2000, .9)
        big(img, t, .72, "REMEMBER THE DEAL?", W / 2, 735, 140, WHITE, YEL, pt15 - .72, rot=0); slam(img, t, pt15 + .02, "= PART 2", W / 2, 735, 200, MINT, WHITE, None, once, "scorebig"); return img
    if t < sb15:
        big(img, t, yo15 + .02, "YOU PICK THE GAME", W / 2, 150, 150, YEL, SUN, None, rot=0); once(yo15, "whoosh")
        for i, (nm, tx, c) in enumerate(CMTS):
            a = yo15 + .22 + i * .2; u = ease_back((t - a) / .3, 1.4)
            if t > a: paste_c(img, comment(nm, tx, c), W / 2 - 110 + i * 110, 322 + i * 150 + (1 - u) * 500, 1); once(a, "pop")
        a = wr15 + .05; u = ease_back((t - a) / .3, 1.4)
        if t > a: s = "my idea: "[:int(max(0, t - a - .1) * 22)]; b = Image.new("RGBA", (1180, 120), (0, 0, 0, 0)); d = ImageDraw.Draw(b); d.rounded_rectangle([0, 0, 1179, 119], 30, fill=(12, 13, 28, 255), outline=MINT, width=5); d.text((44, 60), s + ("_" if int(t * 5) % 2 else ""), font=font(48, "b"), fill=WHITE, anchor="lm"); paste_c(img, shadowed(b, 16, .6, 12), W / 2, 770 + (1 - u) * 500, 1); once(a, "typing")
        return img
    if t < jo15:
        s = w15(1, "Subscribe") + .22; paste_c(img, sprite("back3", 430), W / 2, 700 + 4 * math.sin(t * 31), 1); img = press(img, t, s, sb15 + .02, button("SUBSCRIBE", "bell", SUBR, size=112), button("SUBSCRIBED", "bell", (90, 96, 130), True, size=106), W / 2, 330, once, "click", (255, 120, 120)); once(sb15, "whoosh"); once(s + .1, "score"); return img
    u = ease_back((t - jo15) / .36, 1.2); once(jo15, "whoosh"); once(jo15 + .2, "score"); cy = 520; paste_c(img, discord_card(), W / 2, cy + (1 - u) * 900, 1.18)
    a = w15(1, "description") - .1
    if t > a: q = 14 * abs(math.sin((t - a) * 5)); tag(img, t, a, "LINK IN THE DESCRIPTION", W / 2, 830 - 20, YEL, 58, None, once=once)
    d = dk15 + .1
    if t > d:
        v = ease_out((t - d) / .3); j = abs(math.sin((t - d) * 4.2)) * 26 * max(0, 1 - (t - d) / 2.4); e = DUR[15] - 1.55; sq = 1 - .10 * max(0, 1 - abs(t - e) / .12) + .06 * max(0, 1 - abs(t - e - .14) / .1); once(d, "squeak"); once(d + .5, "ducks"); paste_c(img, sprite("duck", 330), 660, 206 - j + (1 - v) * -600, sq); once(e, "quack")
        if t > e: big(img, t, e, "QUACK.", 1230, 190, 170, YEL, WHITE, None, rot=0, lines=False)
    return dim(img, ease((t - DUR[15] + .5) / .45))


OV[15] = ov15

# ======================================================================== sound: places, music level at every moment, songs
E_ = lambda n: DUR[n]
AMB = {1: [(0, 5.13, "park", .7), (5.13, 8.05, "desert", .7), (8.05, E_(1), "crowd", .5)], 4: [(4.5, 13.56, "park", .9), (14.45, 23.99, "park", .9), (28.21, 39.59, "park", .9)], 5: [(0, 16.48, "park", .9)],
       6: [(2.83, 13.34, "garage", .8), (19.17, 34.72, "desert", .9), (34.72, 38.5, "garage", .8), (38.5, E_(6), "desert", 1)], 7: [(0, 18.52, "desert", .8), (0, 18.52, "crowd", .5)], 8: [(v8, st8, "garage", .8), (st8, ty8, "city", .9), (fl8, tr8, "city", .8), (sm8, bo8, "rain", 1), (bo8, rb8, "crowd", .6)],
       9: [(t10, t30, "park", .9), (t30, t60, "desert", .9), (op9, E_(9), "crowd", .8)], 10: [(0, E_(10), "crowd", .8)], 11: [(0, E_(11), "garage", .9)], 12: [(k1 + .12, rb12, "crowd", .8), (k7, rb12, "rain", 1.2), (pr12 + .16, E_(12), "crowd", .7)], 13: [(cs13, ky13, "crowd", .9), (e13 + .1, rd13, "crowd", .9), (ko13, E_(13), "crowd", .9)], 15: [(sb15, E_(15), "city", .7)]}
MUS = {1: [(0, "HOOK"), (8.05, "TENSE"), (L(1, 4) - .1, "CUT"), (L(1, 4) + 1.0, "HOOK")], 2: [(0, "B1"), (sb + .35, "P1"), (dl, "DEAL")], 3: [(0, "RULES"), (6.12, "TENSE"), (8.9, "CUT"), (9.76, "RULES"), (13.61, "B2")],
       4: [(0, "CUT"), (2.55, "B1"), (4.5, "P1"), (9.42, "TENSE"), (13.56, "B1"), (15.1, "CUT"), (16.7, "B1"), (19.58, "P1"), (23.99, "CUT"), (25.29, "SOFT"), (28.21, "P1"), (36.6, "B1"), (39.59, "IDLE")], 5: [(0, "P1"), (7.31, "B1"), (11.2, "CUT"), (12.24, "P1"), (16.48, "DEAL")],
       6: [(0, "CUT"), (2.55, "B2"), (17.45, "TENSE"), (19.17, "P2"), (21.73, "B2"), (26.94, "SOFT"), (30.14, "B2"), (38.5, "IDLE"), (42.23, "P2")], 7: [(0, "P2"), (16.6, "CUT"), (17.45, "P2"), (18.52, "TENSE")],
       8: [(0, "CUT"), (go8 + .2, "B3"), (st8, "P2"), (ty8, "B3"), (m16, "TENSE"), (run8, "B3"), (tr8, "IDLE"), (bk8, "CUT"), (ln8, "SOFT"), (sm8, "BOSS"), (ho8, "B3")], 9: [(0, "TENSE"), (t10, "HOOK"), (t60, "IDLE"), (op9 - .25, "CUT"), (op9, "P3"), (ni9, "B3"), (lp9, "P3")],
       10: [(0, "B3"), (gl - .45, "CUT"), (gl, "P3"), (so10, "TENSE"), (tt10 + .6, "P3"), (ow10, "B3"), (og - .5, "CUT"), (og + 1.4, "SOFT")], 11: [(0, "B3"), (dn11, "P3")], 12: [(0, "B3"), (k1 + .12, "P3"), (rb12, "TENSE"), (pr12 - .1, "CUT"), (pr12 + .16, "BOSS")],
       13: [(0, "BOSS"), (ot13, "TENSE"), (ky13, "IDLE"), (e13 + .1, "BOSS"), (rd13, "TENSE"), (pr13, "CUT"), (ko13, "BOSS"), (ko13 + 1.95, "P3"), (em13, "TENSE"), (em13 + 2.3, "CUT"), (em13 + 2.5, "P3")], 14: [(0, "DEAL"), (r2_, "P1"), (r3_, "P3"), (el14 - .1, "CUT"), (el14 + .4, "BOSS"), (so14, "DEAL")],
       15: [(0, "P3"), (sb15, "DEAL"), (dk15, "SOFT"), (E_(15) - 1.75, "CUT")]}
SONG = [(1, 0, "AB", 0), (3, 0, "C", 0), (4, 2.55, "CAB", 0), (5, 0, "BA", 0), (6, 2.55, "CAB", 2), (7, 0, "BA", 2), (8, go8 + .2, "CAC", 3), (8, sm8, "X", 3), (9, op9, "BAB", 3), (10, gl, "AB", 3), (12, 0, "A", 3), (12, pr12 + .16, "X", 3), (13, ko13 + 1.95, "BA", 3), (14, 0, "AB", 3), (15, 0, "BC", 3)]
