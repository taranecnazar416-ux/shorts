# Executed inside make_video.py: SC[n] = shots on the timeline, OV[n](img, t, scr, once) = overlays and sounds.
O2 = lambda k: os.path.join(OLD2, k + ".mp4")
SEV_C, TEN_C = (255, 84, 74), (90, 210, 255)


def shift(fn, dt):
    return lambda t: fn(t + dt)


def slowmo(fn, a, k):
    return lambda t: fn(a + t * k)


def on_phone(img, t, t0, s=0.98, sway=1.0, rx=0, ry=0, rz=0, cy=None, tint=(10, 16, 60), enter=True, ui=None, batt=62):
    """Puts the game picture on the phone, with a floating move."""
    scr = img.copy(); ui(scr) if ui else None; status(scr, batt); bg = backdrop(img, tint); u = t - t0; e = ease_back(u / 0.45) if enter else 1
    phone(bg, scr, W / 2, (cy or H / 2 - 36) + 6 * math.sin(u * 1.6) + (1 - min(1, e)) * 900, s, rx + sway * 2.2 * math.sin(u * 0.9), ry + sway * 5 * math.sin(u * 0.7 + 0.6), rz + sway * 1.0 * math.sin(u * 1.1))
    return bg


def dive_in(img, t, t0, t1, ui=None, **k):
    """Camera flies into the phone until the game fills the picture."""
    u = cl((t - t0) / (t1 - t0)); v = u ** 2.2; scr = img.copy(); ui(scr) if ui and u < .5 else None; bg = backdrop(img); phone(bg, scr, W / 2, lerp(H / 2 - 36, H / 2, v), lerp(0.98, 1.56, v), 0, lerp(-8, 0, u), 0, glare=u < .4); return bg


def label(img, t, t0, text, x, y, col=GOLD, size=50, tcol=INK, icon=None):
    if t >= t0:
        paste_c(img, button_img(text, col, size, icon, tcol=tcol), x, y, ease_back((t - t0) / 0.25))


def like_goal(img, t, t0, tn, once, part="PART 4", cy=520, big=1.0):
    """500 likes: a goal bar that fills up when the number is spoken."""
    if t < t0:
        return
    once(t0, "whip"); once(tn - 0.45, "riser"); once(tn + 0.15, "goal"); u = ease((t - tn + 0.6) / 0.75); k = big * ease_back((t - t0) / 0.3) * (1 + 0.1 * max(0, 1 - abs(t - tn - 0.2) / 0.2))
    im = Image.new("RGBA", (1340, 470), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.rounded_rectangle([6, 6, 1334, 464], 40, fill=(8, 14, 40, 235), outline=GOLD + (255,), width=8)
    im.alpha_composite(thumbs_up(150, WHITE), (70, 60)); d.text((260, 135), f"{int(500 * u)}", font=font(190, "t"), fill=GOLD, anchor="lm"); d.text((730, 135), "LIKES", font=font(130, "t"), fill=WHITE, anchor="lm"); d.rounded_rectangle([60, 270, 1280, 330], 30, fill=(40, 48, 90))
    if u > 0.05:
        d.rounded_rectangle([60, 270, 60 + 1220 * u, 330], 30, fill=LIME)
    d.text((670, 397), f"= {part}!" if u >= 1 else "GOAL: 500 LIKES", font=font(100 if u >= 1 else 64, "t"), fill=LIME if u >= 1 else (170, 180, 220), anchor="mm"); paste_c(img, im, W / 2, cy, k)


def like_sub(img, t, t0, lk, sb, once, cy=470):
    like, sub = t > lk, t > sb; once(lk, "click"); once(sb, "click"); once(sb + 0.08, "sparkle")
    paste_c(img, button_img("LIKE" if not like else "LIKED", CYAN if like else (235, 235, 240), 88, thumbs_up(110, INK)), W / 2 - 360, cy, ease_back((t - t0) / 0.3) * (1.12 - 0.12 * ease((t - lk) / 0.2) if like else 1))
    paste_c(img, button_img("SUBSCRIBE" if not sub else "SUBSCRIBED", (235, 40, 50) if not sub else (120, 126, 144), 88, bell_icon(90) if sub else None, tcol=WHITE), W / 2 + 330, cy, ease_back((t - t0 - 0.1) / 0.3) * (1.12 - 0.12 * ease((t - sb) / 0.2) if sub else 1))
    if t > t0 + 0.3:
        A, B1, B2 = (1750, 930), (W / 2 - 330, cy + 30), (W / 2 + 330, cy + 30); u, v = ease((t - lk + 0.5) / 0.45), ease((t - lk - 0.12) / max(0.2, sb - lk - 0.2)); x, y = lerp(A[0], B1[0], u), lerp(A[1], B1[1], u); x, y = lerp(x, B2[0], v), lerp(y, B2[1], v) - 60 * math.sin(v * math.pi); cursor(img, x, y, abs(t - lk) < 0.1 or abs(t - sb) < 0.1)


def comment(img, t, t0, text, x, y, col, rot=0, size=46):
    """Viewer comment (no names)."""
    if t < t0:
        return
    f = font(size, "b"); w = int(f.getlength(text)) + 170; im = Image.new("RGBA", (w + 10, 122), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.rounded_rectangle([4, 10, w + 4, 118], 30, fill=(0, 0, 0, 90)); d.rounded_rectangle([0, 0, w, 108], 30, fill=(250, 250, 252)); d.ellipse([20, 18, 92, 90], fill=col); d.ellipse([44, 32, 68, 56], fill=WHITE); d.pieslice([32, 58, 80, 106], 180, 360, fill=WHITE); d.text((112, 54), text, font=f, fill=(24, 26, 40), anchor="lm"); paste_c(img, im, x, y, ease_back((t - t0) / 0.25), 1, rot)


# ======================================================================== P1 hook
m1, a1, r1 = L(1, 1) - 0.1, W_(1, 1, "Add") - 0.1, W_(1, 1, "Add", 1) - 0.1; k1 = L(1, 2) - 0.1; o1 = L(1, 3) - 0.1; e1 = L(1, 4) - 0.1
HK = [0.9, 1.7]
SC[1] = [V(0, m1, O2("10_10"), 0.3), R(m1, a1, "sunset", CAST3, match("goal", 2, "tv", seed=4, tg=1.4), SZ, cut="punch"), R(a1, r1, "night", LEG, lambda t: slalom(t + 0.35, HK, view="front", lights=.7), cut="zoomin"), R(r1, k1, "night", LEG, lambda t: siu(t + 0.35, hype=1, lights=.8), cut="whip_l"),
         R(k1, o1, "night", LEG, lambda t: both(t, o1 - k1), cut="spin"), R(o1, e1, "night", CAST3, match("play", 2.4, "tv", seed=8, fov=15), SZ, cut="punch"), R(e1, DUR[1], "night", LEG, lambda t: strike(0.9 + 0.42 * (1 - math.exp(-t * 1.3)), curve=2.2, start=(86, 38), view="follow", fl=.85, react="late", lights=.8), SZ, cut="zoomin")]


def ov1(img, t, scr, once):
    if t < m1:
        once(0.05, "goal"); title(img, t, 0.15, "PART 2", 130, 110, WHITE, m1 - 0.2)
        for j, (x, y, s, c, r) in enumerate(((520, 330, "make it for MOBILE!!", (230, 80, 80), 3), (1330, 450, "add MESSI pls", (70, 140, 240), -3), (560, 590, "where is RONALDO?", (40, 170, 110), -2), (1360, 720, "MOBILE MOBILE MOBILE", (170, 90, 220), 2))):
            t0 = 0.45 + j * 0.3; comment(img, t, t0, s, x, y, c, r); once(t0, "pop")
        return img
    if t < a1:
        once(m1, "swoosh_big"); return on_phone(img, t, m1, 0.98, 1, 0, lerp(50, 0, ease((t - m1) / 0.6)), 0, ui=lambda s: controls(s, t))
    if t < r1:
        once(a1, "boom"); title(img, t, a1 + 0.05, "NUMBER 10", 170, 150, TEN_C, 3); return img
    if t < k1:
        once(r1, "boom"); title(img, t, r1 + 0.05, "NUMBER 7", 170, 150, SEV_C, 3); return img
    if t < o1:
        once(k1, "cheer"); once(W_(1, 2, "all"), "stamp"); stamp(img, t, W_(1, 2, "all"), "ALL OF IT", 420, 200, RED, 110); return img
    if t < e1:
        once(o1, "whistle"); b = on_phone(img, t, o1, 0.98, 1, ui=lambda s: (controls(s, t, (math.sin(t * 3), -.4), ("SPRINT",)), scorebug(s, tm="00:0%d" % (1 + int(t - o1)), x=560, y=14))); return b
    once(e1, "whip"); no = W_(1, 4, "not") - 0.05; once(e1 + 0.3, "heartbeat"); once(no, "low_batt"); once(no + 0.1, "glitch"); low = t > no
    b = on_phone(img, t, e1, 1.02, 0.6, enter=False, batt=1 if low else 9, tint=(70, 6, 20))
    if low:
        paste_c(b, battery(4, 460, 210, int(t * 5) % 2 == 0), W / 2 + 10, 480, ease_back((t - no) / 0.2)); b = glitch(b, 0.8 * max(0, 1 - (t - no) / 0.4) + 0.05, int(t * 30)); b = vignette_red(b, 0.75)
    return b


OV[1] = ov1

# ======================================================================== P2 deal
g2 = L(2, 1) - 0.1; y2 = L(2, 2) - 0.1; l2 = W_(2, 2, "Let's") - 0.1
SC[2] = [R(0, y2, "sunset", CAST3, lambda t: drone(t, y2, 0.5, 0.95, smoke=1, hype=0.8)), R(y2, l2, "sunset", LEG, lambda t: both(t + 0.4, 2.2, "vee", "vee", lights=0, ex=1), cut="spin"), R(l2, DUR[2], "sunset", LEG, lambda t: last_run(t, lights=0), cut="whip_r")]


def ov2(img, t, scr, once):
    if t < g2:
        once(0.5, "swoosh"); paste_c(img, text_img("QUICK DEAL", 120, GOLD), W / 2, 190, ease_back((t - 0.5) / 0.25)); like_sub(img, t, 0.6, W_(2, 0, "like") + 0.2, W_(2, 0, "subscribe") + 0.25, once); return img
    if t < y2:
        like_goal(img, t, g2, W_(2, 1, "likes"), once); return img
    if t < l2:
        once(y2, "cheer"); once(W_(2, 2, "legend") - .3, "stamp"); stamp(img, t, W_(2, 2, "legend") - .3, "LEGEND", 275, 150, RED, 100); return img
    once(l2, "whistle"); title(img, t, l2 + 0.05, "LET'S GO!", 170, 170, WHITE, 3); return img


OV[2] = ov2

# ======================================================================== P3 the phone
c3 = L(3, 1) - 0.1; w3 = W_(3, 1, "And") - 0.1; i3 = L(3, 2) - 0.1; b3 = W_(3, 2, "Tiny", 1) - 0.1; z3 = W_(3, 2, "And") - 0.1; t3 = L(3, 3) - 0.1; gp3 = W_(3, 3, "grandpa") - 0.15


def app_icon(t):
    s = Image.new("RGB", (SW, SH), (20, 26, 84)); d = ImageDraw.Draw(s); [d.ellipse([x - 300, y - 300, x + 300, y + 300], fill=c) for x, y, c in ((200, 100, (40, 40, 140)), (1400, 640, (90, 24, 110)))]
    s = s.filter(ImageFilter.GaussianBlur(70)); k = 1 + 0.05 * math.sin(t * 5); im = Image.new("RGBA", (300, 300), (0, 0, 0, 0)); e = ImageDraw.Draw(im); e.rounded_rectangle([0, 0, 299, 299], 70, fill=(31, 150, 80)); [e.rectangle([0 if j else 0, 60 * j, 299, 60 * j + 30], fill=(38, 170, 92)) for j in range(1, 4)]; im.alpha_composite(ball_img(t * 2).resize((210, 210), Image.LANCZOS), (45, 45)); paste_c(s, im, SW / 2, 300, k); d = ImageDraw.Draw(s); d.text((SW / 2, 515), "PIXEL STRIKERS 3", font=font(56, "t"), fill=WHITE, anchor="mm"); return s


SC[3] = [B(0, c3, lambda t: stage(t, (8, 14, 60), (14, 60, 110))), B(c3, w3, lambda t: stage(t, (30, 24, 50), (14, 40, 90))), R(w3, t3, "day", CAST3, lambda t: far(t), SZ, cut="punch"), R(t3, DUR[3], "day", CAST3, lambda t: far(t + 2), SZ, cut="none")]
TAPS = [(random.Random(j).uniform(150, 1400), random.Random(j + 50).uniform(110, 620), t3 + 0.25 + j * 0.27) for j in range(13)]


def ov3(img, t, scr, once):
    if t < c3:
        p = W_(3, 0, "phone") - 0.3; once(0.25, "swoosh_big"); once(p, "reveal"); u = ease((t - 0.2) / 1.0); phone(img, app_icon(t), W / 2, 500 + (1 - u) * 500, 0.80 + 0.06 * u, 18 * (1 - u), 200 * (1 - u) + 6 * math.sin(t * 2), -8 + 6 * u); title(img, t, 0.35, "JOB No.1", 110, 100, GOLD, 3) if t < p else None; title(img, t, p, "MOBILE", 110, 130, WHITE, 3); return img
    if t < w3:
        chat(img, t, [(c3 + 0.2, "you", "Put my game on mobile.", "type"), (c3 + 1.35, "claude", "", "think")], once); return img
    ui = None
    if t >= t3:
        def ui(s):
            for x, y, a in TAPS:
                if a <= t < a + 0.45:
                    touch(s, x, y, (t - a) / 0.4, (255, 214, 40))
        for *_, a in TAPS:
            once(a, "tap")
    b = on_phone(img, t, w3, 0.98, 0.7, enter=t < t3, ui=ui); once(w3, "swoosh"); once(W_(3, 1, "technically"), "ui_pop")
    if t < i3:
        label(b, t, W_(3, 1, "worked"), "IT WORKS... TECHNICALLY", W / 2, 90, LIME, 56); once(W_(3, 1, "worked"), "success")
    elif t < t3:
        for a, s, x, y, tx, ty, c in ((i3, "TINY PLAYERS", 420, 230, 860, 470, WHITE), (b3, "TINY BALL", 1500, 250, 990, 455, GOLD), (z3, "0 BUTTONS", 480, 800, 330, 640, RED)):
            once(a, "pop")
            if t >= a:
                u = ease((t - a) / 0.2); d = ImageDraw.Draw(b); d.line([(x, y), (lerp(x, tx, u), lerp(y, ty, u))], fill=WHITE, width=6); d.ellipse([tx - 26, ty - 26, tx + 26, ty + 26], outline=GOLD, width=6) if u >= 1 else None; label(b, t, a, s, x, y, c, 52, WHITE if c == RED else INK)
    else:
        for j, a in enumerate((t3 + .3, t3 + .9, t3 + 1.45)):
            if t > a:
                paste_c(b, text_img("TAP", 90 + 14 * j, GOLD), (430, 1500, 1000)[j], (190, 330, 110)[j], ease_back((t - a) / .2), 1, (8, -9, 4)[j])
        once(gp3, "scratch"); stamp(b, t, gp3, "GRANDPA MODE", W / 2, 800, RED, 96)
    return b


OV[3] = ov3

# ======================================================================== P4 controls
j4 = W_(4, 0, "joystick") - 0.25; p4, s4, sh4 = W_(4, 0, "Pass") - 0.1, W_(4, 0, "sprint") - 0.1, W_(4, 0, "shoot") - 0.1; i4 = L(4, 1) - 0.1; f4 = W_(4, 1, "Forget") - 0.1; js4 = W_(4, 1, "Just") - 0.1
u4 = L(4, 2) - 0.1; c4 = W_(4, 2, "Curve") - 0.1; r4 = L(4, 2, 1) - 0.25; b4 = L(4, 3) - 0.1; n4 = W_(4, 3, "That", 1) - 0.1
tk_a = W_(4, 2, "shoots") - u4 - 0.05; tk_b = W_(4, 2, "ball") - c4 - 0.1
SC[4] = [R(0, i4, "sunset", LEG, lambda t: slalom(t, [2.6, 4.0, 5.2], v=4.6, x0=48, view="mobile"), SZ), R(i4, u4, "sunset", LEG, lambda t: st(t, cam([76.4, 3.0, 41.5], [92, 1.3, 35], 44), [[0, 82.6, 39.4, -0.3, 0, 0, None, 0, 1], [3, 104.6, 34, PI, 0, 0, "bounce", t, 1]], [84, 40, 0, 0, 0], hype=.4), SZ, cut="none"),
         R(u4, c4, "sunset", LEG, lambda t: strike(t, tk_a, (84, 40), (35.6, 2.0), arc=0.7, fl=0.7), SZ, cut="none"), R(c4, r4, "sunset", LEG, lambda t: strike(t, tk_b, (82, 30), (31.0, 1.9), curve=-4.6, arc=1.5, fl=0.95, wall=3), SZ, cut="whip_l"),
         R(r4, b4, "sunset", LEG, lambda t: strike(tk_b + 0.02 + t * 0.62, tk_b, (82, 30), (31.0, 1.9), curve=-4.6, arc=1.5, fl=0.95, wall=3, view="follow"), cut="zoomin"), R(b4, DUR[4], "sunset", LEG, lambda t: strike(tk_b + min(0.95, t * 0.75), tk_b, (82, 30), (31.0, 1.9), curve=-4.6, arc=1.5, fl=0.95, wall=3, view="top"), cut="up")]


def banana(S=900):
    k = 2; S *= k; im = Image.new("RGBA", (S, S // 2), (0, 0, 0, 0)); d = ImageDraw.Draw(im); up, lo = [], []
    for j in range(61):
        u = j / 60; x = S * (.06 + .88 * u); m = S * (.10 + .26 * math.sin(math.pi * u)); w = S * .062 * math.sin(math.pi * min(1, max(.10, u * .94 + .04))) ** .55; up.append((x, m - w)); lo.append((x, m + w))
    d.polygon(up + lo[::-1], fill=(255, 214, 40), outline=(120, 76, 10)); d.line(up + [lo[-1]] + lo[::-1] + [up[0]], fill=(120, 76, 10), width=14, joint="curve"); d.line([((a[0] + b[0]) / 2, a[1] * .4 + b[1] * .6) for a, b in zip(up[4:-4], lo[4:-4])], fill=(224, 164, 20), width=12)
    for q in (up[0], up[-1]):
        d.ellipse([q[0] - 26, q[1] - 6, q[0] + 26, q[1] + 50], fill=(96, 60, 14))
    return im.resize((S // k, S // 2 // k), Image.LANCZOS)


def ov4(img, t, scr, once):
    if t < i4:
        only = None if t > p4 else "joy"; pr = [n for n, a in (("PASS", p4), ("SPRINT", s4), ("SHOOT", sh4)) if a <= t < a + 0.55]; ui = (lambda s: controls(s, t, (math.cos(t * 2), math.sin(t * 2.6) * .7), pr, 1, only)) if t > j4 else None; b = on_phone(img, t, 0, 0.98, 0.6, ui=ui, enter=False)
        once(j4, "pop"); [once(a, "click") for a in (p4, s4, sh4)]; label(b, t, j4 + 0.1, "MOVE", 420, 860 - 50, CYAN, 56)
        return b
    if t < r4:
        def ui(s):
            if t < f4 + .1: controls(s, t, (0, 0))
            for a, tk, pts in ((u4, tk_a, [(760, 600), (775, 260)]), (c4, tk_b, None)):
                t0 = a + tk - 0.55; u = cl((t - t0) / 0.5)
                if a <= t < a + tk + 0.25 and t > t0:
                    P_ = [(lerp(760, 790, v), lerp(610, 200, v)) for v in np.linspace(0, u, 24)] if pts else [(760 + 60 * v - 330 * math.sin(math.pi * v * .92), 620 - 430 * v) for v in np.linspace(0, u, 30)]
                    swipe_line(s, P_)
            if js4 <= t < u4:
                v = ((t - js4) / 0.55) % 1; swipe_line(s, [(780, lerp(600, 240, x)) for x in np.linspace(0, v, 20)])
        b = on_phone(img, t, i4, 0.98, 0.5, ui=ui, enter=False); once(i4, "ui_pop")
        if t < f4: label(b, t, W_(4, 1, "Claude"), "CLAUDE HAS AN IDEA", W / 2, 90, CREAM, 56, INK, claude_icon(80, t * 90))
        elif t < js4:
            once(f4, "scratch"); stamp(b, t, f4 + 0.1, "NO BUTTON", 1330, 720, RED, 84)
        elif t < u4:
            once(js4, "whip"); label(b, t, js4, "JUST SWIPE", W / 2, 90, GOLD, 76)
        for a, tk, g, s in ((u4, tk_a, .7, "SWIPE UP"), (c4, tk_b, .95, "CURVE IT")):
            once(a + tk - 0.5, "swoosh"); once(a + tk, "kick"); once(a + tk + g, "net"); once(a + tk + g, "cheer")
        if u4 <= t < c4: label(b, t, u4 + 0.05, "SWIPE UP", W / 2, 90, GOLD, 70)
        if c4 <= t: label(b, t, c4 + 0.05, "CURVE YOUR FINGER", W / 2, 90, GOLD, 70)
        return b
    if t < b4:
        once(r4, "swoosh_big"); once(r4 + 1.45, "net"); once(r4 + 1.5, "goal"); title(img, t, r4 + 0.1, "LOOK AT THAT CURVE", 150, 100, GOLD, 3); return img
    once(b4, "whip"); once(n4 + .35, "goal"); title(img, t, b4 + 0.05, "NOT A SHOT", 140, 110, WHITE, n4 - b4 - 0.05); nb = W_(4, 3, "banana") - 0.1; once(nb, "stamp")
    if t > nb:
        paste_c(img, banana(), W / 2, 520, ease_back((t - nb) / 0.3) * (1 + .03 * math.sin(t * 9)), 1, 8 + 5 * math.sin(t * 5)); title(img, t, nb, "BANANA!", 160, 170, GOLD, 3)
    return img


OV[4] = ov4

# ======================================================================== P5 eleven fps
s5 = L(5, 1) - 0.1; h5 = W_(5, 1, "And") - 0.1; eg5 = W_(5, 1, "egg") - 0.15; c5 = L(5, 2) - 0.1; q5 = [W_(5, 2, "Simpler") - 0.1, W_(5, 2, "lighter") - 0.1, W_(5, 2, "smarter") - 0.1]; f5 = [W_(5, 3, w) - 0.05 for w in ("Eleven", "Thirty", "Sixty")]; so5 = L(5, 4) - 0.1; br5 = W_(5, 4, "breakfast") - 0.25
run5 = lambda t: slalom(t % 4.4, [1.2, 2.3, 3.4], view="mobile")
SC[5] = [R(0, h5, "day", LEG, chop(run5, 5), SZ), R(h5, c5, "day", LEG, chop(run5, 5), SZ, cut="none"), R(c5, q5[0], "day", CAST3, lambda t: drone(t, 2.5, .5, .7, hype=.7), cut="zoomin"), R(q5[0], q5[1], "day", [], lambda t: st(t, cam([30 + 5 * t, 4.2, 14], [27 + 4 * t, 7.5, -12], 40), [], hype=1), cut="whip_l"), R(q5[1], q5[2], "day", LEG, lambda t: duel(t, 2), cut="whip_l"),
         R(q5[2], f5[0] - 0.15, "day", [], lambda t: st(t, cam([60 + .8 * t, 0.16, 35.7], [62 + .8 * t, 0.16, 34], 42), [], [61.7 + .8 * t, 34.0, 0, t * 6, 0], dof=[2.2, 0.75]), cut="whip_l"), R(f5[0] - 0.15, f5[1], "day", LEG, chop(run5, 5), SZ, cut="spin"), R(f5[1], f5[2], "day", LEG, chop(run5, 12), SZ, cut="none", t_in=f5[1] - f5[0]), R(f5[2], DUR[5], "day", LEG, lambda t: run5(t + f5[2] - f5[0]), SZ, cut="none")]


def fps_box(b, t, n, x=W / 2, y=88, k=1.0):
    paste_c(b, button_img(f"{n} FPS", RED if n < 20 else (255, 190, 40) if n < 50 else LIME, 84, tcol=WHITE if n < 20 else INK), x, y, k)


def steam(b, t, a=1.0):
    ov = Image.new("L", (W // 4, H // 4), 0); d = ImageDraw.Draw(ov)
    for j in range(7):
        for q in range(14):
            v = ((t * .35 + j * .37 + q / 14) % 1); x = 480 + (j - 3) * 34 * 2.2 - 240 + 12 * math.sin(v * 7 + j); r = 4 + 11 * v; d.ellipse([x - r, 140 * (1 - v) + 10 - r, x + r, 140 * (1 - v) + 10 + r], fill=int(70 * a * (1 - v)))
    b.paste((255, 255, 255), (0, 0), ov.filter(ImageFilter.GaussianBlur(5)).resize((W, H), Image.BILINEAR))


def xray(img, u):
    """Wireframe look sweeping over the picture."""
    if u <= 0: return img
    q = img.convert("L").resize((960, 540), Image.BILINEAR).filter(ImageFilter.FIND_EDGES).point(lambda v: min(255, v * 4)).resize((W, H), Image.BILINEAR); w = Image.new("RGB", (W, H), (4, 14, 44)); w.paste((70, 220, 255), (0, 0), q); x = int(W * cl(u)); out = img.copy(); out.paste(w.crop((0, 0, x, H)), (0, 0)); ImageDraw.Draw(out).rectangle([x - 6, 0, x + 6, H], fill=(255, 255, 255)) if u < 1 else None; return out


def ov5(img, t, scr, once):
    if t < h5:
        b = on_phone(img, t, 0, 0.98, 0.5, enter=False, ui=lambda s: controls(s, t)); a = W_(5, 0, "Eleven") - 0.1; once(a, "scratch"); fps_box(b, t, 11, k=ease_back((t - a) / .25)) if t > a else None; sl = W_(5, 1, "slideshow") - .1; stamp(b, t, sl, "SLIDESHOW", W / 2, 500, RED, 170); once(sl, "stamp"); [once(sl - .9 + j * .3, "click") for j in range(3)]; return b
    if t < c5:
        once(h5, "swoosh"); once(eg5 - 1.2, "sizzle"); once(eg5, "thud"); once(eg5 + .05, "pop"); u = ease((t - h5) / .6); s = img.copy(); hot = cl((t - h5) / 1.2); s = Image.blend(s, Image.new("RGB", s.size, (255, 60, 10)), .42 * hot); b = Image.blend(backdrop(img), Image.new("RGB", (W, H), (120, 24, 6)), .55 * hot); f = phone(b, s, W / 2, H / 2 + 30, .98, -44 * u, 0, -6 * u); steam(b, t, hot)
        label(b, t, h5 + .5, f"{int(38 + 51 * cl((t - h5 - .5) / 1.6))}°C", 1560, 170, RED, 90, WHITE)
        if t > eg5 - .35:
            v = cl((t - eg5 + .35) / .35); e = egg(1, .25 * math.sin(t * 14)); e = e.resize((e.width, int(e.height * lerp(1, .72, v)))); paste_c(b, e, W / 2, lerp(-200, 520, v * v), 1 + .12 * max(0, 1 - abs(t - eg5 - .05) / .12))
        return b
    if t < f5[0] - .15:
        if t < q5[0]:
            once(c5 + .4, "scan"); img = xray(img, (t - c5 - .35) / .9); label(img, t, c5 + .1, "CLAUDE CLEANS UP", W / 2, 130, CREAM, 66, INK, claude_icon(90, t * 90)); label(img, t, W_(5, 2, "can't"), "HIDDEN STUFF: DELETED", W / 2, 260, RED, 56, WHITE); once(W_(5, 2, "can't"), "stamp"); return img
        for j, (a, s, x) in enumerate(zip(q5, ("FANS", "SHADOWS", "GRASS"), ("SIMPLER", "LIGHTER", "SMARTER"))):
            e = (q5 + [f5[0] - .15])[j + 1]; once(a + .35, "success")
            if a <= t < e:
                img = xray(img, 1.3 - (t - a) / .5) if t < a + .7 else img; title(img, t, a + .05, f"{x} {s}", 150, 112, WHITE, e - a - .05); paste_c(img, ico("check", 150), 1690, 120, ease_back((t - a - .35) / .25)) if t > a + .35 else None
        return img
    n = 11 if t < f5[1] else 30 if t < f5[2] else 60; a = max(x for x in f5 + [0] if x <= t) if t >= f5[0] else 0; b = on_phone(img, t, f5[0] - .15, .98, .5, enter=False, ui=lambda s: controls(s, t, (.9, 0), ("SPRINT",))); fps_box(b, t, n, k=1 + .3 * max(0, 1 - (t - a) / .25)); once(f5[0], "tick"); once(f5[1], "level_up"); once(f5[2], "level_up"); once(f5[2], "cheer"); once(so5, "sparkle"); label(b, t, so5, "SMOOTH", 330, 830, LIME, 76)
    if t > br5:
        once(br5, "pop"); im = Image.new("RGBA", (560, 460), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.ellipse([10, 40, 550, 450], fill=(232, 236, 244)); d.ellipse([50, 72, 510, 418], fill=(250, 251, 254)); e = egg(.72); im.alpha_composite(e, (280 - e.width // 2, 245 - e.height // 2)); paste_c(b, im, 1520, 760, ease_back((t - br5) / .3), 1, 4 * math.sin(t * 6))
    return b


OV[5] = ov5

# ======================================================================== P6 upgrades
r6 = L(6, 1) - 0.1; l6 = W_(6, 1, "Phone") - 0.1; b6 = W_(6, 1, "A") - 0.1; k6 = L(6, 2) - 0.1; v6 = W_(6, 2, "Slow") - 0.1; s6 = L(6, 3) - 0.1; w6 = W_(6, 3, "But") - 0.1; tk6 = W_(6, 1, "hit") - b6
SUIT = [dict(SEVEN, kit=dict(K_SUIT, num=7, name="SEVEN"), boots=[0x101014, 0x101014]), dict(TEN, kit=dict(K_SUIT, num=10, name="TEN"), boots=[0x101014, 0x101014])]
SC[6] = [R(0, r6, "night", CAST3, match("play", 3.2, "tv", seed=11, fov=15), SZ), R(r6, l6, "night", LEG, lambda t: duel(t, 3.2, x0=52, rain=1, hype=.8), cut="punch", wet=1), R(l6, b6, "night", CAST3, lambda t: drone(t, b6 - l6, .55, .95, h0=24, h1=19, lights=1, hype=.9), cut="up"),
         R(b6, k6, "night", LEG, lambda t: strike(t, tk6, (81, 38), (31.2, 1.9), curve=2.6, arc=1.0, fl=.85, who=1, view="mobile", lights=.7), cut="whip_l"), R(k6, v6, "night", LEG, shift(lambda t: strike(t, .5, (90, 38), (36.6, 1.6), arc=.3, fl=.42, react="save", view="net", who=1), .15), cut="slice"), R(v6, s6, "night", LEG, lambda t: bike7(.95 + t * .5, 1, lights=.8), cut="zoomin"),
         R(s6, w6, "sunset", LEG, lambda t: last_run(t, lights=0), cut="whip_r"), R(w6, DUR[6], "night", SUIT, lambda t: st(t, orbit(52.4, 40, lerp(4.3, 3.2, ease(t / 2)), 1.25, PI / 2 + lerp(.3, -.1, t / 2.4), 1.2, 36), [[0, 53.1, 40, PI / 2 + .1, 0, 0, "crossed", .4, 1], [1, 51.7, 40, PI / 2 - .1, 0, 0, "hips", .4, 1]], smoke=1, lights=.9, dof=[3.6, .45], ex=1.35), cut="spin")]


def ov6(img, t, scr, once):
    if t < r6:
        d = r6 - .55; once(.3, "ui_pop"); once(d, "swoosh_big"); b = on_phone(img, t, 0, .98, .6, enter=False, ui=lambda s: controls(s, t)) if t < d else dive_in(img, t, d, r6); label(b, t, W_(6, 0, "upgraded") - .1, "UPGRADE EVERYTHING", W / 2, 88, GOLD, 66) if t < d else None; once(W_(6, 0, "upgraded") - .1, "level_up"); return b
    for a, e, s, k in ((r6, l6, "REAL RAIN", "rain"), (l6, b6, "PHONE LIGHTS", "cheer"), (b6, k6, "BALL TRAILS", "swoosh"), (k6, v6, "SMART KEEPERS", "whip"), (v6, s6, "SLOW MOTION", "swoosh_big"), (s6, w6, "SAME GAME", "whip")):
        once(a, k); title(img, t, a + .05, s, 150, 112, CYAN if s == "REAL RAIN" else WHITE, e - a - .05)
    once(r6 + .8, "thunder"); fl = max((1 - abs(t - a) / .1 for a in (r6 + .8, r6 + .95) if abs(t - a) < .1), default=0); img = Image.blend(img, Image.new("RGB", (W, H), (220, 230, 255)), .45 * fl) if fl else img
    once(b6 + tk6, "kick"); once(b6 + tk6 + .02, "boom"); once(b6 + tk6 + .85, "net"); once(b6 + tk6 + .9, "goal"); img = shake(img, t, b6 + tk6, .35, 16); once(k6 + .35, "kick"); once(k6 + .77, "thud"); once(k6 + .8, "ooh"); once(v6 + .6, "kick")
    if v6 <= t < s6: label(img, t, v6, "REPLAY", 230, 90, RED, 50, WHITE)
    if t > w6:
        once(w6, "reveal"); title(img, t, W_(6, 3, "suit") - .2, "FANCY", 170, 140, GOLD, 3, cx=430)
    return img


OV[6] = ov6

# ======================================================================== P7 the big one
me7, ro7 = W_(7, 0, "Messi") - .1, W_(7, 0, "Ronaldo") - .1; p7 = L(7, 1) - .1; li7 = W_(7, 1, "real") - .1; an7 = W_(7, 1, "And") - .1; ho7 = W_(7, 1, "house") - .15; st7 = W_(7, 1, "street") - .3; v7 = L(7, 2) - .1; bh7 = W_(7, 2, "Big") - .15; bt7 = W_(7, 2, "big") - .1 if False else W_(7, 2, "talent") - .35; h7 = L(7, 3) - .1; t7, s7 = W_(7, 3, "Ten") - .35, W_(7, 3, "Number", 1) - .1
SC[7] = [R(0, p7, "night", LEG, lambda t: both(t, p7, None, None, r0=4.6, r1=3.7), cut="none"), B(p7, v7, lambda t: stage(t, (40, 8, 40), (10, 14, 60))), R(v7, bh7, "night", LEG, lambda t: solo(t, 2, 0, "arms", 3.0, 2.4, hs=1.0), cut="zoomin"),
         R(bh7, h7, "night", LEG, lambda t: st(t, cam([52.5, 1.45, 42.9 - .2 * t], [52.5, 1.42, 40], 38), [[0, 51.95, 40, PI / 2 - .05, 0, 0, None, 0, 1], [1, 53.05, 39.9, PI / 2 + .05, 0, 0, None, 0, 1]], hs={0: 1 + .72 * ease_out((t - .1) / .3), 1: 1 + .6 * ease_out((t - .45) / .3)}, dof=[2.7, .5], ex=1.3, lights=.8), cut="none"),
         R(h7, t7, "night", LEG, lambda t: both(t, 2, None, None, turn=PI), cut="whip_r"), R(t7, s7, "night", LEG, lambda t: solo(t, 1.2, 0, "vee"), cut="punch"), R(s7, DUR[7], "night", LEG, lambda t: solo(t, 1.6, 1, "crossed", 3.6, 2.9), cut="punch")]


def ov7(img, t, scr, once):
    if t < p7:
        once(.1, "heartbeat"); im = Image.eval(img, lambda v: int(v * .16)); bl = Image.new("RGB", (W, H), (0, 0, 0)); once(me7, "boom"); once(ro7, "boom")
        for a, x, c in ((me7, 610, TEN_C), (ro7, 1310, SEV_C)):
            if t > a: paste_c(im, text_img("?", 330, c), x, 470, ease_back((t - a) / .25) * (1 + .03 * math.sin(t * 6)))
        title(im, t, .5, "THE BIG ONE", 130, 120, GOLD, p7 - .55); return im
    if t < v7:
        once(p7, "whip"); u = cl((t - li7) / .7); n = int(4_000_000 * u + 96_000_000 * ease((t - an7) / 1.6)); once(li7, "stamp"); once(an7, "drum_roll"); once(ho7, "thud"); once(st7, "thud")
        im = Image.new("RGBA", (860, 610), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.rounded_rectangle([0, 0, 859, 609], 24, fill=(250, 249, 245)); d.rectangle([24, 24, 835, 585], outline=(196, 160, 60), width=8); d.text((430, 105), "OFFICIAL LICENSE", font=font(66, "t"), fill=INK, anchor="mm"); [d.rectangle([110, 180 + j * 34, 750 - (j % 3) * 90, 192 + j * 34], fill=(200, 200, 206)) for j in range(4)]; d.text((430, 372), "PRICE", font=font(40, "t"), fill=(120, 120, 130), anchor="mm"); d.text((430, 456), f"${n:,}", font=font(96, "t"), fill=RED, anchor="mm"); d.text((430, 545), "(sold separately)", font=font(30, "reg"), fill=(130, 130, 140), anchor="mm")
        if t > li7: paste_c(img, im, 620 if t > ho7 else W / 2, 460, ease_back((t - li7) / .3) * (.92 if t > ho7 else 1), 1, 3)
        else: title(img, t, p7 + .05, "TINY PROBLEM", 420, 150, RED, 4)
        def house(x, y, k, c):
            im = Image.new("RGBA", (300, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.rectangle([50, 130, 250, 280], fill=c); d.polygon([(25, 140), (150, 30), (275, 140)], fill=(190, 60, 50)); d.rectangle([130, 195, 178, 280], fill=(110, 70, 40)); d.rectangle([70, 160, 115, 200], fill=(170, 225, 255)); d.rectangle([192, 160, 236, 200], fill=(170, 225, 255)); paste_c(img, im, x, y, k)
        if t > ho7:
            if t < st7: house(1450, 440, 1.7 * ease_back((t - ho7) / .25), (244, 214, 150)); label(img, t, ho7 + .1, "> MY HOUSE", 1450, 780, GOLD, 60)
            else:
                [house(1240 + (j % 3) * 210, 330 + (j // 3) * 250, .8 * ease_back((t - st7 - j * .05) / .25), c) for j, c in enumerate(((244, 214, 150), (170, 214, 240), (200, 232, 170), (240, 180, 170), (214, 190, 240), (250, 230, 160)))]; label(img, t, st7 + .1, "> MY STREET", 1450, 780, GOLD, 60)
        return img
    if t < h7:
        once(v7, "whip"); label(img, t, W_(7, 2, "cartoon") - .1, "OUR OWN CARTOON VERSIONS", W / 2, 70, CREAM, 56, INK, claude_icon(80, t * 60)) if t < bh7 else None; once(bh7 + .1, "pop"); once(bh7 + .45, "pop"); once(bt7, "sparkle"); title(img, t, bh7 + .1, "BIG HEADS", 130, 120, GOLD, bt7 - bh7 - .1, cx=480); title(img, t, bt7, "BIG TALENT", 130, 120, LIME, 3, cx=480); return img
    once(h7, "drum_roll"); once(t7, "reveal"); once(t7, "boom"); once(s7, "boom"); once(s7, "goal")
    if t7 <= t < s7: img = flash(img, t, t7, .2); title(img, t, t7 + .05, "NUMBER 10", 420, 130, TEN_C, 3, cx=440)
    if t >= s7: img = flash(img, t, s7, .2); title(img, t, s7 + .05, "NUMBER 7", 420, 130, SEV_C, 3, cx=440)
    return img


OV[7] = ov7


# ======================================================================== P8 number ten
def PHOTO(who, c={}):
    """Head shot for the cards (rendered once by photos.py)."""
    if who not in c:
        im = Image.open(os.path.join(HERE, "build", f"photo{who}.png")).convert("RGBA"); c[who] = im.resize((330, 330), Image.LANCZOS)
    return c[who]


gl8 = W_(8, 0, "The") - .1; cd8 = L(8, 1) - .1; q8 = [W_(8, 1, "Dribbling") - .05, W_(8, 1, "Passing") - .05, W_(8, 1, "Running") - .05]; tw8 = W_(8, 1, "twelve") - .15; w8 = L(8, 2) - .1; n8 = [W_(8, 2, x) + .12 for x in ("One", "Two", "Three", "Four")]; ch8 = W_(8, 2, "And") - .15; ex8 = L(8, 3) - .1; pk8 = W_(8, 3, "I") - .1
T8 = [x - w8 for x in n8]; md8 = (n8[1] + n8[2]) / 2 - .1; tc8 = W_(8, 2, "chip") - ch8 + .1
SC[8] = [R(0, gl8, "sunset", LEG, lambda t: solo(t, gl8, 0, "crossed", 3.4, 2.4, lights=0, ex=.85), cut="none"), R(gl8, cd8, "day", LEG, lambda t: slalom(t, [9], v=4.6, view="feet"), cut="whip_l"), R(cd8, w8, "sunset", LEG, lambda t: slalom(t % 5, [1.1, 2.2, 3.3, 4.4], view="front"), cut="slice"),
         R(w8, md8, "sunset", LEG, lambda t: slalom(t, T8, view="behind"), cut="zoomin"), R(md8, ch8, "sunset", LEG, lambda t: slalom(t + md8 - w8, T8, view="front"), cut="whip_r"), R(ch8, ex8, "sunset", LEG, lambda t: chip(t * .95, tc8), cut="punch"),
         R(ex8, DUR[8], "sunset", LEG, lambda t: st(t, cam([99.2 + .2 * t, 1.55, 36.0], [101.6, 1.5, 34], 34), [[3, 101.6, 34, PI - .5, 0, 0, "despair", cl(t / .8), 1]], dof=[3, .5], hype=.7), cut="whip_l")]


def ov8(img, t, scr, once):
    if t < cd8:
        once(.3, "cheer"); lt(img, t, .5, "NUMBER 10", "SMALL / QUIET / LEFT FOOTED", gl8 - .55, 770, col=(35, 150, 225), num=10); g = W_(8, 0, "glued") - .15; once(g, "stamp"); title(img, t, g, "GLUED", 150, 170, GOLD, 3); return img
    if t < w8:
        once(cd8, "swoosh"); [once(a, "level_up") for a in q8[:2]]; once(tw8, "scratch"); im = blur(img, 6, 2, .35); S_ = [("DRIBBLING", 99 if t > q8[0] + .45 else None), ("PASSING", 99 if t > q8[1] + .4 else None), ("DEFENDING", 12 if t > tw8 else None)]
        paste_c(im, stat_card(10, "NUMBER 10", (24, 104, 190), S_, PHOTO(0)), 560, 470, ease_back((t - cd8) / .35) * 1.12, 1, 3)
        for a, e, s, c in ((q8[0], q8[1], "DRIBBLING 99", GOLD), (q8[1], q8[2], "PASSING 99", GOLD), (q8[2], tw8, "DEFENDING...", WHITE), (tw8, w8, "12.", RED)):
            title(im, t, a, s, 450, 118 if s != "12." else 300, c, e - a, cx=1330)
        return im
    if t < ch8:
        for j, a in enumerate(n8):
            once(a - .2, "slide"); once(a, "stamp")
            if a <= t < (n8 + [ch8])[j + 1]: paste_c(img, text_img(str(j + 1), 330, GOLD), 1600 if t > md8 else 330, 330, 1 + .6 * max(0, 1 - (t - a) / .14))
        once(n8[3], "cheer"); return img
    if t < ex8:
        g = ch8 + (tc8 + 1.05) / .95; once(ch8 + tc8 / .95, "pass"); once(g, "net"); once(g, "goal"); title(img, t, ch8 + tc8 / .95 + .1, "CHIP!", 150, 170, TEN_C, g - ch8 - tc8 / .95 - .1); title(img, t, g + .02, "GOOOAL!", 150, 170, GOLD, 3); return img
    once(ex8, "scratch"); title(img, t, ex8 + .05, "EXCUSE ME?!", 160, 130, RED, pk8 - ex8); once(pk8, "pop"); label(img, t, pk8, "I PROGRAMMED HIM", W / 2, 160, CREAM, 76, INK, claude_icon(100, t * 60)); return img


OV[8] = ov8

# ======================================================================== P9 number seven
gr9 = W_(9, 0, "gravity") - .15; cd9 = L(9, 1) - .1; q9 = [W_(9, 1, "Shooting") - .05, W_(9, 1, "Jumping") - .05, W_(9, 1, "Confidence") - .05]; cf9 = W_(9, 1, "one") - .1; f9 = L(9, 2) - .1; me9 = W_(9, 2, "Thirty") - .1; br9 = W_(9, 2, "He") - .1; bo9 = L(9, 3) - .05; kp9 = W_(9, 3, "The") - .1; fa9 = W_(9, 3, "like") - .15; ye9 = L(9, 4) - .1; ju9 = W_(9, 4, "He") - .1
FK = dict(start=(76.5, 30), goal=(37.0, 2.05), arc=.75, fl=.72, who=1, wall=4, react=None); rn9 = bo9 - .95
SC[9] = [R(0, gr9, "night", LEG, lambda t: solo(t, gr9, 1, "crossed", 4.0, 2.9), cut="none"), R(gr9, cd9, "night", LEG, lambda t: skyheader(.55 + t * .5, lights=.8), cut="up"), R(cd9, f9, "night", LEG, lambda t: siu(t % 4, view=1, lights=.8), cut="slice"),
         R(f9, br9, "night", LEG, lambda t: strike(0, 9, view="low", lights=.8, **{**FK, "react": "late"}), cut="zoomin"), R(br9, rn9, "night", LEG, lambda t: st(t, cam([76.9, 1.75, 32.0 - .15 * t], [74.2, 1.72, 28.6], 24), [[1, 74.2, 28.6, .55, 0, 0, None, 0, 1]], dof=[4.2, .7], ex=1.3, lights=.8, hype=.2), cut="whip_l"),
         R(rn9, kp9 - .0, "night", LEG, lambda t: strike(t, .95, view="low", lights=.8, **FK), cut="none"), R(kp9, fa9, "night", LEG, lambda t: strike(1.35 + t * .4, .95, view="keeper", lights=.8, **FK), cut="whip_r"), R(fa9, ye9, "night", LEG, lambda t: st(t, cam([102.4, 1.65, 34.9], [104.6, 1.62, 34], 30), [[2, 104.6, 34, PI + .2, 0, 0, "clap", t, 1]], dof=[2.4, .6], ex=1.2, hype=1), cut="punch"),
         R(ye9, ju9, "night", LEG, lambda t: st(t, shaky(cam([84 + 5.2 * t + 4.4, 1.0, 59], [84 + 5.2 * t, 1.25, 57], 38), t), [[1, 84 + 5.2 * t, 57, .05, 5.2, 5.2 * t / 3, None, 0, 1]], lights=.9, hype=1, dof=[4.6, .4]), cut="whip_l"), R(ju9, DUR[9], "night", LEG, lambda t: siu(t, tj=.3, dur=1.9, lights=1), cut="none")]


def ov9(img, t, scr, once):
    if t < cd9:
        once(.3, "cheer"); lt(img, t, .5, "NUMBER 7", "TALL / FAST / FLIES", gr9 - .55, 770, col=(216, 32, 44), num=7); once(gr9, "swoosh_big"); title(img, t, gr9 + .05, "GRAVITY: OPTIONAL", 140, 110, GOLD, 3); return img
    if t < f9:
        once(cd9, "swoosh"); [once(a, "level_up") for a in q9[:2]]; once(cf9, "reveal"); im = blur(img, 6, 2, .35); S_ = [("SHOOTING", 99 if t > q9[0] + .45 else None), ("JUMPING", 99 if t > q9[1] + .4 else None), ("CONFIDENCE", 150 if t > cf9 else None)]
        paste_c(im, stat_card(7, "NUMBER 7", (186, 24, 40), S_, PHOTO(1)), 560, 470, ease_back((t - cd9) / .35) * 1.12, 1, -3)
        for a, e, s, c in ((q9[0], q9[1], "SHOOTING 99", GOLD), (q9[1], q9[2], "JUMPING 99", GOLD), (q9[2], cf9, "CONFIDENCE...", WHITE), (cf9, f9, "150!", LIME)):
            title(im, t, a, s, 450, 118 if s != "150!" else 260, c, e - a, cx=1330)
        return im
    k = bo9; once(f9, "whistle"); once(k, "kick"); once(k + .02, "boom"); once(k + .72, "net"); once(k + .74, "goal"); once(br9, "M:CUT"); once(br9 + .2, "heartbeat"); once(br9 + 1.2, "heartbeat"); once(k, "M:HOOK")
    if t < br9: title(img, t, f9 + .05, "FREE KICK", 150, 120, WHITE, me9 - f9 - .05); title(img, t, me9, "30 METERS", 150, 150, GOLD, 3)
    if br9 <= t < rn9: d = ImageDraw.Draw(img); d.rectangle([0, 0, W, 84], fill=(0, 0, 0)); d.rectangle([0, H - 60, W, H], fill=(0, 0, 0))
    if rn9 <= t < kp9: img = shake(img, t, k, .4, 20); img = flash(img, t, k, .12); title(img, t, k + .05, "BOOM!", 170, 220, SEV_C, 3)
    if kp9 <= t < fa9: title(img, t, kp9 + .1, "...", 150, 160, WHITE, 3)
    if fa9 <= t < ye9: once(fa9, "pop"); label(img, t, fa9, "BIGGEST FAN", W / 2, 150, GOLD, 90)
    once(ju9, "riser"); ld = ju9 + .3 + .52 * 1.9; once(ld, "boom"); once(ld, "roar"); once(ld, "stamp")
    if t > ju9: img = shake(img, t, ld, .5, 26); img = flash(img, t, ld, .12); title(img, t, ld, "NUMBER 7!!!", 150, 170, GOLD, 4)
    return img


OV[9] = ov9

# ======================================================================== P10 bugs
b10 = [L(10, 1) - .1, L(10, 2) - .1, L(10, 3) - .1]; hd = [W_(10, 1, "scored"), W_(10, 1, "head"), W_(10, 1, "bigger"), W_(10, 1, "end")]; we10 = W_(10, 1, "weather") - .3; bj = W_(10, 2, "big") - .1; ne10 = W_(10, 2, "and") - .1; dr10 = W_(10, 3, "Number") - .1; pi10 = W_(10, 3, "He") - .1; sd10 = W_(10, 3, "He", 1) - .1; nv10 = W_(10, 3, "We") - .1
SC[10] = [R(0, b10[0], "night", LEG, lambda t: both(t, 1.5)), R(b10[0], b10[1], "night", LEG, lambda t: bighead(t, [x - b10[0] for x in hd]), cut="spin"), R(b10[1], ne10, "night", LEG, lambda t: siu(t, tj=.7, dur=1.75, view=1, boost=16, lights=.9), cut="whip_l"),
          R(ne10, b10[2], "night", LEG, lambda t: st(t, cam([90, 1.3, 63], [90, 2.0 + 1.0 * ease(t / 1.2), 54], 40), [[4, 86.5, 54, .6, 0, 0, "hips", .4, 1], [5, 90.2, 53, PI / 2, 0, 0, "despair", cl(t), 1], [6, 93.4, 54, PI - .6, 0, 0, None, 0, 1]], hype=.1, lights=.9), cut="none"),
          R(b10[2], pi10, "day", LEG, lambda t: slalom(t, [1.0, 1.9, 2.8], view="behind"), cut="slice"), R(pi10, sd10, "day", LEG, lambda t: offpitch(t), cut="whip_r"), R(sd10, nv10, "day", LEG, lambda t: tunnel(t), cut="zoomin"), R(nv10, DUR[10], "day", LEG, lambda t: tunnel(t, gone=True, hype=.05), cut="none")]


def cloud(k=1.0, t=0.0):
    im = Image.new("RGBA", (520, 420), (0, 0, 0, 0)); d = ImageDraw.Draw(im); [d.ellipse([x - r, y - r, x + r, y + r], fill=(70, 78, 100)) for x, y, r in ((130, 150, 80), (230, 110, 100), (340, 130, 90), (420, 165, 65), (260, 170, 90))]; [d.ellipse([x - r, y - r, x + r, y + r], fill=(104, 114, 140)) for x, y, r in ((135, 135, 60), (232, 92, 78), (338, 112, 66))]
    for j in range(12):
        y = 230 + (t * 420 + j * 61) % 170; x = 90 + j * 30; d.line([x, y, x - 8, y + 26], fill=(120, 190, 255), width=6)
    if int(t * 5) % 4 == 0: d.polygon([(250, 200), (210, 300), (250, 295), (225, 390), (310, 270), (265, 275), (300, 200)], fill=GOLD)
    return im


def ov10(img, t, scr, once):
    if t < b10[0]:
        g = max(0, 1 - abs(t - .9) / .5); img = glitch(img, .3 + g * .7, int(t * 24)); once(.5, "glitch"); once(1.0, "glitch"); title(img, t, .6, "BUGS", 440, 300, RED, 3); return img
    for j, (a, c) in enumerate(zip(b10, (LIME, CYAN, GOLD))):
        once(a, "glitch"); e = (b10 + [99])[j + 1]
        if a <= t < e: paste_c(img, button_img(f"BUG {j + 1}", RED, 60, tcol=WHITE), 230, 100, ease_back((t - a) / .25)); img = glitch(img, .8 * max(0, 1 - (t - a) / .3), int(t * 30))
    if t < b10[1]:
        for j, a in enumerate(hd): once(a, "pop"); once(a + .02, "level_up"); title(img, t, a, ("GOAL = +1 HEAD", "BIGGER", "BIGGER!!", "STOP!!!")[j], 130, 110 + 12 * j, GOLD if j < 3 else RED, (hd + [we10])[j + 1] - a)
        if t > we10:
            once(we10, "thunder"); q = (scr.get("a") or {}).get("1", [W / 2, 200]); paste_c(img, cloud(1, t), W / 2 - 440, 260, ease_back((t - we10) / .3)); paste_c(img, cloud(1, t + .7), W / 2 + 440, 300, ease_back((t - we10 - .15) / .3)) if t > we10 + .15 else None; title(img, t, we10 + .1, "LOCAL STORM", 110, 110, CYAN, 3)
        return img
    if t < b10[2]:
        tj = b10[1] + .7 + .3 * 1.75; once(tj - .4, "riser"); once(tj, "boom"); 
        if t > tj + .35 and t < ne10:
            a = cl((t - tj - .35) / .4); lum = img.convert("L").resize((480, 270)).filter(ImageFilter.MaxFilter(9)).resize((W, H)).point(lambda v: 255 if v < 26 else 0); st_ = Image.new("L", (W, H), 0); d = ImageDraw.Draw(st_); r_ = random.Random(4)
            for _ in range(150): x, y, q = r_.uniform(0, W), (r_.uniform(0, H) + 260 * (t - tj) ** 1.7) % H, r_.uniform(1, 3.4); d.ellipse([x - q, y - q, x + q, y + q], fill=int(a * r_.uniform(90, 255)))
            img.paste((235, 240, 255), (0, 0), ImageChops.multiply(st_, lum))
        if tj <= t < ne10: h = 16 * (t - tj) ** 1.7; paste_c(img, text_img(f"{int(h + 1)} m", 150, GOLD), 1560, 250)
        if t > ne10:
            nc = W_(10, 2, "never") - .1; once(ne10, "scratch"); title(img, t, ne10 + .05, "...HELLO?", 150, 130, WHITE, nc - ne10); once(nc, "stamp"); stamp(img, t, nc, "STILL UP THERE", W / 2, 190, RED, 96)
        return img
    if t < pi10: title(img, t, W_(10, 3, "stop") - .1, "CAN'T STOP", 140, 130, GOLD, 3); [once(b10[2] + x, "slide") for x in (.9, 1.8, 2.7)]; return img
    if t < sd10: once(pi10, "whistle"); title(img, t, pi10 + .05, "LEFT THE PITCH", 140, 110, WHITE, 3); return img
    if t < nv10: once(sd10, "groan"); title(img, t, sd10 + .05, "LEFT THE STADIUM", 860, 100, RED, 3); return img
    once(nv10, "heartbeat"); u = ease_back((t - nv10 - .15) / .3)
    if u > 0:
        im = Image.new("RGBA", (560, 700), (250, 246, 232, 255)); d = ImageDraw.Draw(im); d.rectangle([10, 10, 549, 689], outline=INK, width=8); d.text((280, 80), "MISSING", font=font(96, "t"), fill=RED, anchor="mm"); d.rectangle([110, 145, 450, 485], fill=(120, 190, 230)); p = PHOTO(0); im.alpha_composite(p, (115, 152)); d.text((280, 540), "NUMBER 10", font=font(58, "t"), fill=INK, anchor="mm"); d.text((280, 600), "last seen: dribbling", font=font(36, "b"), fill=(70, 70, 84), anchor="mm"); d.text((280, 648), "reward: 1 banana", font=font(34, "reg"), fill=(110, 110, 124), anchor="mm"); once(nv10 + .15, "stamp"); paste_c(img, im, 1420, 480, u, 1, -4)
    return img


OV[10] = ov10

# ======================================================================== P11 subscribe (2 of 3)
su11 = W_(11, 0, "So") - .1; cl11 = W_(11, 0, "subscribe") + .2; ju11 = L(11, 1, 1) - .1
SC[11] = [R(0, ju11, "sunset", LEG, lambda t: st(t, cam([50.6 + .1 * t, 1.25, 43.8], [51.3, 1.35, 40], 40), [[1, 52.4, 40, PI / 2 + .1, 0, 0, "point" if t > su11 else "hips", cl((t - su11) / .5) if t > su11 else .4, 1]], dof=[3.9, .4], smoke=1, hype=.6), cut="none"), R(ju11, DUR[11], "sunset", LEG, lambda t: siu(t + .32, tj=.35, dur=1.6, pals=False, conf=[.6, max(0, t - .7)]), cut="none")]


def ov11(img, t, scr, once):
    if t < ju11:
        if t > su11:
            on = t > cl11; once(su11, "swoosh"); once(cl11, "click"); once(cl11 + .1, "sparkle"); k = ease_back((t - su11) / .3) * (1 + .04 * math.sin(t * 7)) * (1.15 - .15 * ease((t - cl11) / .2) if on else 1); paste_c(img, button_img("SUBSCRIBED" if on else "SUBSCRIBE", (110, 116, 134) if on else (235, 30, 40), 104, bell_icon(100) if on else None, tcol=WHITE), 620, 400, k); u = ease((t - su11 - .15) / .5); cursor(img, lerp(200, 660, u), lerp(980, 440, u), abs(t - cl11) < .1)
            f = W_(11, 1, "free") - .1; label(img, t, f, "IT'S FREE", 420, 570, LIME, 66); once(f, "pop"); j = W_(11, 1, "makes") - .1; label(img, t, j, "= 1 JUMP", 780, 700, GOLD, 66); once(j, "pop")
        else:
            title(img, t, .5, "STILL HERE?", 200, 130, GOLD, su11 - .55, cx=600); once(.5, "swoosh")
        return img
    ld = ju11 + .03 + .52 * 1.6; once(ju11, "riser"); once(ld, "boom"); once(ld, "roar"); once(ld, "stamp"); img = shake(img, t, ld, .5, 24); title(img, t, ld, "THANK YOU!", 150, 170, GOLD, 4); return img


OV[11] = ov11

# ======================================================================== P12 ten vs seven
wh12 = W_(12, 0, "Who") - .1; te12, se12, om12, ph12 = L(12, 1) - .1, W_(12, 1, "Seven") - .15, W_(12, 1, "One") - .1, W_(12, 1, "On") - .1; k12 = L(12, 2) - .1; pa12, pb12 = W_(12, 2, "one") + .1, W_(12, 2, "two") + .1; an12 = W_(12, 2, "and") - .1; sc12 = W_(12, 2, "scores") + .1; nil12 = W_(12, 2, "One", 1) - .1
a12 = L(12, 3) - .1; cr12 = W_(12, 3, "A") - .15; hh12 = W_(12, 3, "header") + .05; oo12 = W_(12, 3, "One") - .1; c12 = L(12, 4) - .1; it12 = W_(12, 4, "It") - .1; tw12 = W_(12, 4, "Two") - .1; b12 = L(12, 5) - .1; bi12 = W_(12, 5, "Bicycle") + .1; nw12 = W_(12, 5, "No") - .05; tt12 = W_(12, 5, "Two") - .1
MB = [pa12 - k12, pb12 - k12]; CU = dict(start=(80, 27), goal=(31.1, 2.05), curve=-4.8, arc=1.7, fl=1.35, wall=0)
SC[12] = [R(0, te12, "night", LEG, lambda t: both(t, te12, r0=5.0, r1=4.4)), R(te12, se12, "night", LEG, lambda t: solo(t, 1, 0, None, 2.6, 2.0), cut="slice"), R(se12, om12, "night", LEG, lambda t: solo(t, 1, 1, "crossed", 3.3, 2.7), cut="slice"), R(om12, k12, "night", CAST3, match("play", 2.4, "tv", seed=8, fov=15, lights=.8), SZ, cut="punch"),
          R(k12, an12, "night", LEG, lambda t: slalom(t, MB, x0=62, view="mobile", lights=.8), SZ, cut="none"), R(an12, nil12, "night", LEG, lambda t: strike(t, sc12 - an12 - .55, (88, 38), (31.4, 1.2), arc=.3, fl=.5, view="low", lights=.8), cut="zoomin"), R(nil12, a12, "night", LEG, lambda t: st(t, shaky(cam([98, .8, 57.5], [94 + 3 * t, 1.0, 53], 40), t), [[0, 92.6 + 4 * t, 53, .3, 4, 4 * t / 3, "vee", .6, .8]], lights=1, hype=1, conf=[.3, t]), cut="whip_l"),
          R(a12, cr12, "night", LEG, lambda t: st(t, cam([92.6 - .2 * t, 1.75, 35.5], [90.2, 1.72, 33.5], 26), [[1, 90.2, 33.5, .7, 0, 0, "hips", .5, 1]], dof=[3, .6], ex=1.2, lights=.8), cut="punch"), R(cr12, hh12 - .95, "night", LEG, lambda t: cross(t, hh12 - 1.1 - cr12, lights=.8), cut="whip_r"), R(hh12 - .95, oo12, "night", LEG, lambda t: skyheader(.15 + t, lights=.8), cut="none"), R(oo12, c12, "night", LEG, lambda t: siu(t + .45, tj=.1, dur=1.3, lights=1), cut="up"),
          R(c12, it12, "night", LEG, lambda t: strike(t, it12 - c12 - .05, view="mobile", lights=.8, **CU), SZ, cut="spin"), R(it12, tw12, "night", LEG, lambda t: strike(it12 - c12 - .05 + t * min(1, 1.38 / (tw12 - it12)), it12 - c12 - .05, view="follow", lights=.9, **CU), cut="punch"), R(tw12, b12, "night", LEG, lambda t: knee10(t + .45, lights=1, conf=[.3, t]), cut="slice"),
          R(b12, bi12 - .55, "night", LEG, lambda t: st(t, cam([92.0 + .2 * t, 1.5, 37.2], [95.2, 1.75, 34.2], 32), [[1, 95.2, 34.2, PI, 0, 0, None, 0, 1], [7, 93.6, 32.3, .6, 0, 0, None, 0, 1]], dof=[4.2, .5], ex=1.2, lights=.8), cut="whip_l"), R(bi12 - .55, nw12, "night", LEG, lambda t: bike7(t + .7, 0, lights=.9), cut="none"), R(nw12, tt12, "night", LEG, lambda t: bike7(.95 + t * .8, 1, lights=.9), cut="zoomin"), R(tt12, DUR[12], "night", LEG, lambda t: siu(t + .4, x=92, tj=.1, dur=1.4, lights=1), cut="spin")]


def ov12(img, t, scr, once):
    if t < te12:
        once(.3, "success"); label(img, t, .35, "BUGS FIXED", W / 2, 120, LIME, 72) if t < wh12 else None; once(wh12, "boom"); title(img, t, wh12, "WHO IS BETTER?", 110, 110, GOLD, 4); return img
    if t < om12:
        once(te12, "boom"); once(se12, "boom"); title(img, t, te12 + .03, "10", 180, 280, TEN_C, se12 - te12 - .03, cx=360); title(img, t, se12 + .03, "7", 180, 280, SEV_C, 3, cx=1560); return img
    s = (0, 0) if t < sc12 else (1, 0) if t < hh12 + .38 else (1, 1) if t < tw12 else (2, 1) if t < bi12 + .5 else (2, 2); fl = any(a < t < a + .7 for a in (sc12, hh12 + .38, tw12, bi12 + .5)); m = 1 + 88 * cl((t - k12) / (DUR[12] - k12)); tm = f"{int(m):02d}:{int(m * 60 % 60):02d}"
    if t < an12:
        once(om12, "swoosh"); once(k12, "whistle"); once(ph12, "ui_pop"); [once(a - .2, "slide") for a in (pa12, pb12)]
        b = on_phone(img, t, om12, .98, .5, ui=lambda q: (controls(q, t, (.9, -.2 * math.sin(t * 5)), ("SPRINT",)), scorebug(q, tm=tm, x=540, y=14)), enter=t < k12, batt=31)
        for a, x in ((pa12, "PAST 1"), (pb12, "PAST 2")): label(b, t, a, x, 420 if x[-1] == "1" else 1500, 92, GOLD, 60)
        d = an12 - .3
        return b if t < d else dive_in(img, t, d, an12)
    if c12 <= t < it12:
        once(it12 - .05, "kick"); b = on_phone(img, t, c12, .98, .5, enter=False, batt=14, ui=lambda q: (scorebug(q, s=s, tm=tm, x=540, y=14), swipe_line(q, [(760 + 60 * v - 330 * math.sin(math.pi * v * .92), 620 - 430 * v) for v in np.linspace(0, cl((t - it12 + .6) / .5), 30)]) if t > it12 - .6 else None)); return b
    scorebug(img, s=s, tm=tm, flash_=1 if fl else 0)
    once(sc12 - .55, "kick"); once(sc12, "net"); once(sc12, "goal"); title(img, t, nil12, "1 - 0", 170, 220, TEN_C, a12 - nil12); once(a12, "scratch"); title(img, t, a12 + .1, "ANGRY", 170, 170, RED, cr12 - a12 - .1)
    once(hh12 - 1.1, "pass"); once(hh12, "thud"); once(hh12 + .38, "net"); once(hh12 + .4, "goal"); 
    if cr12 <= t < oo12: title(img, t, hh12 + .02, "HEADER!", 170, 180, SEV_C, 3)
    title(img, t, oo12, "1 - 1", 170, 220, SEV_C, c12 - oo12); once(oo12 + .1 + .52 * 1.3 - .45, "boom")
    if it12 <= t < tw12: w2 = W_(12, 4, "it", 0) if False else (it12 + tw12) / 2; title(img, t, it12 + .1, "CURLING...", 170, 110, WHITE, w2 - it12 - .1); title(img, t, w2, "STILL CURLING...", 170, 110, GOLD, 3); once(it12, "riser")
    once(tw12 - .05, "net"); once(tw12, "goal"); title(img, t, tw12, "2 - 1", 170, 220, TEN_C, b12 - tw12); once(b12, "heartbeat"); once(bi12 - .4, "riser"); once(bi12, "kick"); once(bi12 + .02, "boom"); once(bi12 + .48, "net"); once(bi12 + .5, "goal")
    if bi12 - .55 <= t < nw12: img = shake(img, t, bi12, .4, 18); img = flash(img, t, bi12, .12); title(img, t, bi12 + .1, "BICYCLE KICK!", 170, 140, GOLD, 3)
    if nw12 <= t < tt12: once(nw12, "swoosh_big"); title(img, t, nw12 + .03, "NO WAY!!", 170, 170, WHITE, 3)
    once(tt12, "roar"); title(img, t, tt12, "2 - 2", 170, 230, SEV_C, 4); return img


OV[12] = ov12

# ======================================================================== P13 one percent
r13 = L(13, 1) - .1; be13 = W_(13, 1, "Seven") - .1; sh13 = W_(13, 1, "shoots") + .1; my13 = L(13, 2) - .1; ba13 = L(13, 3) - .12; no13 = L(13, 4) - .1; off13 = L(13, 4, 1) + .75
AIR = lambda t: strike(.62 + .5 * (1 - math.exp(-t * .9)), .5, (86, 37), (36.9, 1.9), curve=1.4, arc=1.3, fl=.9, view="follow", lights=.9, scr=dict(s=[2, 2], time="90+4", hot=1))
SC[13] = [R(0, r13, "night", CAST3, lambda t: drone(t, r13, .5, .62, h0=30, h1=27, lights=1, scr=dict(s=[2, 2], time="90+4", hot=1))), R(r13, be13, "night", LEG, lambda t: last_run(t), SZ, cut="punch"), R(be13, sh13 - .75, "night", LEG, lambda t: st(t, shaky(cam([70 + 6.3 * t + 3.2, 1.5, 37.2], [70 + 6.3 * t - .9, 1.45, 35.6], 32), t), last_run(t, 70)["a"], last_run(t, 70)["b"], dof=[3.9, .5], ex=1.2, lights=.8, hype=.9), cut="whip_l"),
          R(sh13 - .75, my13, "night", LEG, lambda t: strike(t, .75, (86, 37), (36.9, 1.9), curve=1.4, arc=1.3, fl=1.6, view="low", lights=.9), cut="zoomin"), R(my13, DUR[13], "night", LEG, AIR, SZ, cut="punch")]


def ov13(img, t, scr, once):
    if t < my13:
        once(.2, "chant"); once(.5, "heartbeat"); title(img, t, .55, "LAST MINUTE", 230, 130, WHITE, W_(13, 0, "Next") - .65); title(img, t, W_(13, 0, "Next") - .1, "NEXT GOAL WINS", 230, 130, GOLD, 3) if t < r13 else None
        if t < r13: scorebug(img, s=(2, 2), tm="90:0" + str(int(t))); return img
        if t < be13: return on_phone(img, t, r13, .98, .5, enter=False, batt=3, ui=lambda q: (controls(q, t, (.95, .1), ("SPRINT",)), scorebug(q, s=(2, 2), tm="90+4", x=540, y=14)))
        scorebug(img, s=(2, 2), tm="90+4"); once(sh13 - .6, "riser"); once(sh13, "kick"); once(sh13 + .02, "boom"); img = shake(img, t, sh13, .4, 18); title(img, t, sh13 + .05, "HE SHOOTS...", 200, 140, GOLD, 3); return img
    if t < off13:
        low = t > ba13; once(my13, "swoosh_big"); once(my13, "M:CUT"); once(ba13, "low_batt"); [once(no13 + x, "heartbeat") for x in (.1, .85, 1.6, 2.35)]; b = on_phone(img, t, my13, lerp(.98, 1.04, cl((t - my13) / 6)), .35, enter=False, batt=1 if low else 2, tint=(60, 4, 16) if low else (10, 16, 60), ui=(lambda q: q.paste(Image.new("RGB", q.size, (60, 0, 0)), (0, 0), Image.new("L", q.size, 70))) if low and int(t * 4) % 2 else None)
        if low:
            im = Image.new("RGBA", (900, 520), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.rounded_rectangle([0, 0, 899, 519], 60, fill=(16, 18, 30, 235), outline=(255, 70, 70), width=8); im.alpha_composite(battery(4, 330, 150, int(t * 4) % 2 == 0), (270, 50)); d.text((450, 300), "1%", font=font(150, "t"), fill=(255, 70, 70), anchor="mm"); d.text((450, 420), "BATTERY VERY LOW", font=font(52, "t"), fill=WHITE, anchor="mm"); paste_c(b, im, W / 2, 470, ease_back((t - ba13) / .25) * (1 + .02 * math.sin(t * 12))); b = vignette_red(b, .5 + .3 * math.sin(t * 8))
        for j, (a, x, y) in enumerate(((no13, 260, 200), (no13 + .55, 1660, 260), (no13 + .95, 250, 720), (no13 + 1.3, 1670, 740))):
            if t > a: once(a, "stamp"); paste_c(b, text_img("NO!", 120 + 14 * j, WHITE), x, y, ease_back((t - a) / .2), 1, (9, -8, -6, 8)[j])
        return shake(b, t, no13, 2.6, 8)
    u = t - off13; once(off13, "power_off"); s = Image.new("RGB", (SW, SH), (3, 3, 6))
    if u < .28:
        h = max(4, int(SH * (1 - u / .28) ** 2)); q = Image.blend(img, Image.new("RGB", img.size, (255, 255, 255)), .6).resize((SW, h)); s.paste(q, (0, (SH - h) // 2))
    b = Image.new("RGB", (W, H), (5, 6, 14)); phone(b, s, W / 2, H / 2 - 36, 1.04, 0, 0, 0)
    return b


OV[13] = ov13

# ======================================================================== P14 verdict
d14 = L(14, 1) - .1; so14 = W_(14, 1, "So") - .1; t14, s14 = W_(14, 1, "Ten") - .1, W_(14, 1, "or") - .05; j14 = W_(14, 1, "Join") - .1; v14 = W_(14, 1, "vote") - .1; k14 = W_(14, 1, "The") - .1; p14 = L(14, 2) - .1; w14 = W_(14, 2, "Now") - .1; g14 = W_(14, 2, "two") - .1; f14 = W_(14, 2, "and") - .1
VS14 = lambda t: both(t, j14 - d14, "crossed", "hips", r0=4.7, r1=4.2)
SC[14] = [B(0, d14, lambda t: Image.new("RGB", (W, H), (5, 6, 14))), R(d14, j14, "night", LEG, VS14, cut="zoomin"), R(j14, p14, "night", CAST3, lambda t: drone(t, p14 - j14, .3, 1.0, lights=1, hype=.6), cut="up"), V(p14, w14, O("13_empty_high"), .2, cut="slice") if False else V(p14, w14, O("13_empty_high"), .2), V(w14, g14, O2("8_00"), .8), R(g14, f14, "night", LEG, lambda t: both(t, 1.4, "vee", "vee"), cut="spin"), R(f14, DUR[14], "sunset", CAST3, match("goal", 2.8, "tv", seed=4, tg=1.5), SZ, cut="punch")]


def ov14(img, t, scr, once):
    if t < d14:
        once(.05, "M:CUT"); once(.5, "groan"); s = Image.new("RGB", (SW, SH), (3, 3, 6)); d = ImageDraw.Draw(s)
        if t > .5: b_ = battery(3, 260, 120, int(t * 2.5) % 2 == 0); s.paste(b_, (SW // 2 - 145, SH // 2 - 65), b_)
        phone(img, s, W / 2, H / 2 - 36, 1.04 - .08 * ease(t / 2), 0, 6 * math.sin(t), 3 * math.sin(t * .8)); title(img, t, W_(14, 0, "ball") - .3, "BALL IN THE AIR", 860 - 40, 100, WHITE, 3); return img
    if t < j14:
        once(d14, "M:L1"); title(img, t, d14 + .1, "WHO WON?", 130, 150, GOLD, so14 - d14 - .1); once(so14, "whip"); title(img, t, so14, "YOU DECIDE", 130, 150, WHITE, t14 - so14); once(t14, "boom"); once(s14, "boom")
        for a, x, s, c in ((t14, 330, "TEN", TEN_C), (s14, 1585, "SEVEN", SEV_C)):
            if t > a: paste_c(img, text_img(s, 165, c), x, 130, ease_back((t - a) / .25), 1, 4 if x < 900 else -4)
        paste_c(img, text_img("VS", 130, GOLD), W / 2, 130, ease_back((t - s14) / .25)) if t > s14 else None; return img
    if t < p14:
        once(j14, "reveal"); once(j14 + .1, "join"); paste_c(img, discord_card(), W / 2, 330, ease_back((t - j14) / .35) * 1.12); 
        if t > v14:
            once(v14, "pop"); u = .5 + .16 * math.sin((t - v14) * 3.1) * math.exp(-(t - v14) * .15); im = Image.new("RGBA", (1300, 150), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.rounded_rectangle([0, 0, 1299, 149], 40, fill=(216, 40, 50)); d.rounded_rectangle([0, 0, int(1300 * u), 149], 40, fill=(35, 150, 225)); d.text((60, 77), "TEN", font=font(84, "t"), fill=WHITE, anchor="lm"); d.text((1240, 77), "SEVEN", font=font(84, "t"), fill=WHITE, anchor="rm"); d.text((650, 77), "VOTE", font=font(70, "t"), fill=GOLD, anchor="mm", stroke_width=6, stroke_fill=INK); paste_c(img, im, W / 2, 680, ease_back((t - v14) / .3))
        label(img, t, k14, "LINK IN THE DESCRIPTION", W / 2, 835, GOLD, 60); once(k14, "pop"); return img
    if t < w14: once(p14, "whip"); img = vhs(img, t); title(img, t, p14 + .1, "PART 1", 170, 130, WHITE, 3); return img
    if t < g14: once(w14, "boom"); title(img, t, w14 + .08, "PART 2", 150, 130, GOLD, 3); return img
    if t < f14: once(g14, "boom"); title(img, t, g14 + .05, "PART 3", 130, 130, LIME, 3); return img
    once(f14, "swoosh_big"); b = on_phone(img, t, f14, .92, 1, 0, lerp(-60, 0, ease((t - f14) / .7)), ui=lambda q: controls(q, t), batt=100); label(b, t, W_(14, 2, "pocket") - .3, "IN MY POCKET", W / 2, 90, GOLD, 80); once(W_(14, 2, "pocket") - .3, "stamp"); return b


OV[14] = ov14

# ======================================================================== P15 outro (subscribe 3 of 3)
s15 = L(15, 1) - .1; h15, u15, d15, c15 = W_(15, 1, "like") + .1, W_(15, 1, "subscribe") + .1, W_(15, 1, "join") - .1, W_(15, 1, "please") - .1
SC[15] = [R(0, s15, "sunset", CAST3, lambda t: drone(t, s15, .9, .5, smoke=1, hype=1)), R(s15, DUR[15], "night", LEG, lambda t: both(t, DUR[15] - s15, "jump", "clap", r0=4.8, r1=4.2, conf=[.5, t + 1]), cut="spin")]
SC[15][1].fn = lambda t: dict(both(t, DUR[15] - s15, "vee", "crossed", r0=5.4, r1=4.7), conf=[.5, t + 1])


def ov15(img, t, scr, once):
    if t < s15:
        like_goal(img, t, .35, W_(15, 0, "likes"), once, "PART 4", 470); label(img, t, W_(15, 0, "finishes") - .1, "WE FINISH THIS MATCH", W / 2, 810, WHITE, 60) if t > W_(15, 0, "finishes") - .1 else None; return img
    once(s15, "cheer"); like_sub(img, t, s15 + .05, h15, u15, once, 130)
    if t > d15: once(d15, "join"); paste_c(img, discord_card(), W / 2 + (0 if t < c15 else -190), 730, ease_back((t - d15) / .3) * .8)
    if t > c15:
        q = W_(15, 1, "charge") - .1; once(q, "ring" if False else "level_up"); p = 1 + int(99 * ease((t - q) / 1.6)); paste_c(img, battery(p, 380, 180), 1620, 700, ease_back((t - c15) / .3), 1, 4); paste_c(img, text_img(f"{p}%", 84, LIME if p > 20 else RED), 1620, 850)
    return img


OV[15] = ov15


def board(n, f):
    """Keeps the big screen of the stadium in step with the score."""
    for q in SC[n]:
        if isinstance(q, R):
            def g(t, fn=q.fn, q=q):
                d = fn(t); T = q.t0 + t - q.t_in; s, tm = f(T); d["scr"] = dict(s=list(s), time=tm, **({"hot": 1} if n == 13 else {})); return d
            q.fn = g


board(12, lambda t: ((0, 0) if t < sc12 else (1, 0) if t < hh12 + .38 else (1, 1) if t < tw12 else (2, 1) if t < bi12 + .5 else (2, 2), f"{int(1 + 88 * cl((t - k12) / (DUR[12] - k12)))}'"))
board(13, lambda t: ((2, 2), "90+4"))
