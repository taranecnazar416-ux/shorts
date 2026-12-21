# Executed inside make_video.py: SC[n] = shots on the timeline, OV[n](img, t, scr, once) = overlays and sounds.

def slow(fn, k):
    return lambda t: fn(t * k)


def shift(fn, dt):
    return lambda t: fn(t + dt)


# ======================================================================== P1 hook
a1 = W_(1, 1, "this") + 0.12; b1 = L(1, 2) - 0.08
q1 = [W_(1, 2, "online"), W_(1, 2, "a"), W_(1, 2, "and"), L(1, 3) - 0.15]
SC[1] = [V(0, a1, O("11_pro_close"), 0.6),
         R(a1, b1, "sunset", TRIO, lambda t: hero_run(t, b1 - a1)),
         R(b1, q1[0], "night", TRIO, lambda t: portraits(t, 1.1, [4, 0, 6], smoke=1)),
         R(q1[0], q1[1], "day", TRIO, lambda t: duel(t, 1.4)),
         R(q1[1], q1[2], "sunset", [dict(VOLTA, kit=dict(K_ROY, num=9, name="VOLTA"))], lambda t: kit_show(t, 1.2, act="vee", r0=4.4, r1=3.2)),
         R(q1[2], q1[3], "night", TRIO, shift(lambda t: pen(t, gy=36.7, gz=1.5, scr=dict(s=[1, 1], time="PENALTIES", hot=1)), 0.05)),
         R(q1[3], DUR[1], "night", TRIO, lambda t: trophy_spin(t, 2.6))]


def ov1(img, t, scr, once):
    if t < a1:
        img = vhs(img, t); d = ImageDraw.Draw(img); d.text((70, 28), "PART 1", font=font(34, "t"), fill=WHITE, anchor="lm"); d.ellipse([W - 150, 18, W - 130, 38], fill=RED); d.text((W - 120, 28), "REC", font=font(30, "t"), fill=WHITE, anchor="lm")
        stamp(img, t, L(1, 0, 0.55), "THIS WAS MY GAME", 1420, 200, RED, 60); once(L(1, 0, 0.55), "stamp")
        return img
    once(a1, "boom"); once(a1, "cheer"); once(a1 - 0.5, "riser")
    img = flash(img, t, a1, 0.3)
    title(img, t, a1 + 0.12, "PART 2", 330, 170, GOLD, b1 - a1 - 0.12, "PIXEL STRIKERS II", cx=440)
    for a, b, s in ((b1, q1[0], "NEW PLAYERS"), (q1[0], q1[1], "ONLINE"), (q1[1], q1[2], "CAREER MODE")):
        once(a, "whip"); once(a + 0.02, "boom"); title(img, t, a, s, 120, 130, WHITE, b - a); img = flash(img, t, a, 0.14) if t < a + 0.14 else img
    once(q1[2], "swoosh_big"); once(q1[2] + 1.4, "kick")
    if q1[2] <= t < q1[3]:
        pen_board(img, [1, 1, 1, 1], [1, 1, 1, 1, 0]); title(img, t, q1[2] + 0.35, "WORLD CUP FINAL", 300, 92, GOLD, 1.6)
    once(q1[2] + 1.95, "net"); once(q1[3], "reveal"); once(q1[3] + 0.4, "heartbeat")
    return img


OV[1] = ov1

# ======================================================================== P2 promises
b2 = L(2, 2) - 0.12; g2 = L(2, 3) - 0.1
SC[2] = [V(0, W_(2, 0, 'online') - 0.35, O('12_pro_tv'), 0.4), B(W_(2, 0, 'online') - 0.35, b2, lambda t: stage(t)), R(b2, DUR[2], "sunset", CAST22, lambda t: drone(t, DUR[2] - b2, 0.5, 0.95, smoke=1, hype=0.8))]


def like_goal(img, t, t0, tn, once):
    """500 likes = part 3: a goal bar that fills up when the number is spoken."""
    if t < t0:
        return
    once(t0, "whip"); once(tn - 0.45, "riser"); once(tn + 0.15, "goal"); u = ease((t - tn + 0.6) / 0.75); k = ease_back((t - t0) / 0.3) * (1 + 0.1 * max(0, 1 - abs(t - tn - 0.2) / 0.2))
    im = Image.new("RGBA", (1340, 470), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.rounded_rectangle([6, 6, 1334, 464], 40, fill=(8, 14, 40, 235), outline=GOLD + (255,), width=8)
    th = thumbs_up(150, WHITE); im.alpha_composite(th, (70, 60)); d.text((260, 135), f"{int(500 * u)}", font=font(190, "t"), fill=GOLD, anchor="lm"); d.text((730, 135), "LIKES", font=font(130, "t"), fill=WHITE, anchor="lm")
    d.rounded_rectangle([60, 270, 1280, 330], 30, fill=(40, 48, 90))
    if u > 0.05:
        d.rounded_rectangle([60, 270, 60 + 1220 * u, 330], 30, fill=LIME)
    if u >= 1:
        d.text((670, 397), "= PART 3!", font=font(100, "t"), fill=LIME, anchor="mm")
    else:
        d.text((670, 397), "GOAL: 500 LIKES", font=font(64, "t"), fill=(170, 180, 220), anchor="mm")
    paste_c(img, im, W / 2, 560, k)


def ov2(img, t, scr, once):
    ts = [W_(2, 0, "online"), W_(2, 0, "career"), W_(2, 0, "and")]; e = b2
    if t < b2:
        if t < ts[0] - 0.35:
            title(img, t, 0.3, "LAST TIME...", 150, 120, WHITE, ts[0]); once(0.3, "swoosh"); return img
        title(img, t, ts[0] - 0.3, "3 PROMISES", 120, 110, GOLD, e); once(ts[0] - 0.35, "whip")
        for j in range(3):
            once(ts[j], "stamp")
            if t >= ts[j] - 0.12:
                k = 1.7 - 0.7 * min(1, (t - ts[j] + 0.12) / 0.12); im = promise_card(j, 0); paste_c(img, im, W / 2 + (j - 1) * 520, 510 + 8 * math.sin(t * 2 + j), k * (0.92 + 0.0 * j), min(1, (t - ts[j] + 0.12) / 0.1))
        c0 = W_(2, 1, "Claude")
        if t > c0:
            u = ease_back((t - c0) / 0.3); paste_c(img, button_img("CLAUDE + ME", (250, 249, 245), 60, claude_icon(90, t * 40)), W / 2, 835, u); once(c0, "pop")
        return img
    lp = W_(2, 3, "play"); lk, sb = W_(2, 2, "like"), W_(2, 2, "subscribe"); once(b2, "whip")
    like, sub = t > lk + 0.25, t > sb + 0.25; once(lk + 0.25, "click"); once(sb + 0.25, "click"); once(sb + 0.35, "sparkle")
    if t < lp - 0.25:
        paste_c(img, text_img("PART 3?", 120, GOLD), W / 2, 190, ease_back((t - b2 - 0.1) / 0.25))
    if t < g2:
        paste_c(img, button_img("LIKE" if not like else "LIKED", CYAN if like else (235, 235, 240), 84, thumbs_up(110, INK)), W / 2 - 330, 560, ease_back((t - b2 - 0.2) / 0.3) * (1.1 - 0.1 * ease((t - lk - 0.25) / 0.2) if like else 1))
        paste_c(img, button_img("SUBSCRIBE" if not sub else "SUBSCRIBED", (235, 40, 50) if not sub else (150, 156, 170), 84, tcol=WHITE), W / 2 + 330, 560, ease_back((t - b2 - 0.3) / 0.3))
        if t > b2 + 0.3:
            P0, P1, P2_ = (1700, 900), (W / 2 - 330, 590), (W / 2 + 330, 590); u = ease((t - lk + 0.35) / 0.5); v = ease((t - lk - 0.4) / max(0.2, sb - lk - 0.3)); x, y = lerp(P0[0], P1[0], u), lerp(P0[1], P1[1], u); x, y = lerp(x, P2_[0], v), lerp(y, P2_[1], v) - 60 * math.sin(v * math.pi)
            cursor(img, x, y, abs(t - lk - 0.27) < 0.1 or abs(t - sb - 0.27) < 0.1)
    like_goal(img, t, g2, W_(2, 3, "likes"), once)
    once(lp - 0.2, "whistle"); title(img, t, lp - 0.25, "LET'S PLAY!", 170, 130, WHITE, 2)
    return img


OV[2] = ov2

# ======================================================================== P3 new players
c3 = L(3, 2) - 0.1; s3 = W_(3, 2, "First") - 0.1; e3 = L(3, 3) - 0.1
bod, ski, fac, har, kit3 = (W_(3, 2, w) for w in ("body", "skin", "face", "hair", "proper")); bod -= 0.15; ski -= 0.1
ev3 = W_(3, 3, "Every") - 0.12; ac3 = W_(3, 3, "That's") - 0.1
BUILD_CAST = [dict(VOLTA, mode="bones"), dict(VOLTA, mode="clay"), VOLTA]


def build3(t):
    T = t + s3; a = PI / 2 + 0.55 - 0.16 * t; close = ss((T - ski - 0.3) / 0.6) - ss((T - kit3) / 0.5) * 0.75
    c = orbit(52.5, 38, lerp(4.6, 1.75, close), lerp(1.25, 1.68, close), a, lerp(1.0, 1.62, close), 30); act = "arms" if T < ski else None; w = 1 - ss((T - ski) / 0.4) if T >= ski else 1; top = 2.2
    h1 = top * ss((T - bod) / 0.55); h2 = top * ss((T - ski) / 0.55); A = []
    act, w = ("arms", 1 - ss((T - ski + 0.5) / 0.5)); P = [52.5, 38, PI / 2, 0, 0, act, 0, w]
    if h1 < top - .01: A.append([0] + P)
    if T > bod and h2 < top - .01: A.append([1] + P + [[h2, h1]])
    if T > ski: A.append([2] + P + [[-1, h2 if h2 < top - .01 else 9]])
    return st(t, c, A, dof=[lerp(4.6, 1.75, close), 0.6], hype=0.4)


SC[3] = [V(0, c3, os.path.join(B3D, "old_turn.mp4"), 0.0), B(c3, s3, lambda t: stage(t, (30, 24, 50), (14, 40, 90))), R(s3, e3, "night", BUILD_CAST, build3),
         R(e3, ev3, "sunset", TRIO, lambda t: kit_show(t, 1.6, act="crossed", r0=2.6, r1=1.9)),
         R(ev3, ac3, "sunset", [man(0, 2), man(0, 8), man(0, 4), man(0, 0), man(0, 7), man(0, 10)], lambda t: portraits(t, ac3 - ev3, [0, 1, 2, 3, 4, 5], gap=1.05)),
         R(ac3, DUR[3], "sunset", TRIO, lambda t: hero_run(t + 0.2, DUR[3] - ac3 + 0.2, y=30))]


def callout(img, t, t0, text, x, y, tx, ty, col=GOLD):
    if t < t0:
        return
    u = ease((t - t0) / 0.2); d = ImageDraw.Draw(img); d.line([(x, y), (lerp(x, tx, u), lerp(y, ty, u))], fill=WHITE, width=6); d.ellipse([tx - 12, ty - 12, tx + 12, ty + 12], outline=WHITE, width=5) if u >= 1 else None
    paste_c(img, button_img(text, col, 48), x, y, ease_back((t - t0) / 0.25))


def ov3(img, t, scr, once):
    if t < c3:
        img = vhs(img, t); sa, eg = W_(3, 1, "sausages"), W_(3, 1, "boiled")
        title(img, t, W_(3, 0, "talk"), "THIS GUY", 300, 130, RED, sa - W_(3, 0, "talk") - 0.35, cx=1440); once(W_(3, 0, "talk"), "stamp")
        callout(img, t, sa - 0.1, "SAUSAGE ARMS", 440, 420, 800, 560) if t < eg - 0.1 else None; once(sa - 0.1, "pop"); once(eg, "pop")
        callout(img, t, eg, "BOILED EGG", 1450, 260, 1040, 300); 
        s = W_(3, 1, "star"); stamp(img, t, s, "MY STAR STRIKER", W / 2, 830, RED, 78); once(s, "scratch"); return img
    if t < s3:
        once(c3, "whip"); chat(img, t, [(c3 + 0.25, "you", "Make real football players.", "type"), (c3 + 1.65, "claude", "", "think")], once); return img
    if t < e3:
        once(s3, "swoosh"); once(bod, "scan"); once(ski, "scan"); once(kit3, "sparkle")
        lab = [(s3, "SKELETON", CYAN), (bod, "BODY", WHITE), (ski, "SKIN", ORG), (fac, "FACE", GOLD), (har, "HAIR", LIME), (kit3, "KIT", CYAN)]
        for j, (a, s, c) in enumerate(lab):
            if t >= a:
                paste_c(img, button_img(f"{j + 1}  {s}", c if t < (lab[j + 1][0] if j < 5 else 99) else (200, 206, 220), 46), 300, 200 + j * 98, ease_back((t - a) / 0.25)); once(a, "pop")
        return img
    once(e3, "boom"); once(e3, "cheer"); img = flash(img, t, e3, 0.3); lt(img, t, e3 + 0.2, "VOLTA", "STRIKER  /  PIXELIA", ev3 - e3 - 0.2)
    once(ev3, "swoosh"); title(img, t, ev3 + 0.1, "EVERY FACE IS DIFFERENT", 170, 84, WHITE, ac3 - ev3 - 0.1); once(ac3, "boom"); title(img, t, ac3 + 0.15, "A REAL FOOTBALLER!", 190, 100, GOLD, 2.4)
    return img


OV[3] = ov3

# ======================================================================== P4 stadium
g4 = [L(4, 1) - 0.1, W_(4, 1, "Giant") - 0.08, W_(4, 1, "Flags") - 0.08, W_(4, 1, "and") - 0.08, L(4, 2) - 0.1, W_(4, 2, "Night") - 0.08, W_(4, 2, "Even") - 0.08, L(4, 3) - 0.1]
w4 = W_(4, 3, "New"); n4 = W_(4, 3, "I") - 0.1


def grass(t):
    x = 60 + 1.6 * t; return st(t, cam([x - 1.4 + 0.4 * t, 0.16, 35.7], [x + 0.6, 0.16, 34], 42), [], [x + 0.35, 34.0, 0, x / 0.13, 0], dof=[2.2, 0.75], hype=0.5)


def screens(t):
    return st(t, cam([88 - 3 * t, 9 - t, 44], [127, 25.2, 34], 38 - 5 * t), [], hype=0.8, scr=dict(big="GOAL!", hot=1) if t > 0.35 else dict(s=[3, 1], time="67'"))


def stands(t, x=30, smoke=1):
    return st(t, cam([x + 5 * t, 4.2, 14], [x - 3 + 4 * t, 7.5, -12], 40), [], smoke=smoke, hype=1.0)


NEWTV = match("goal", 3.0, "tv", seed=4, tg=1.9, scr=dict(s=[2, 0], time="54'"), smoke=0.8)
SC[4] = [V(0, g4[0], O("1_pro_orbit"), 0.3), R(g4[0], g4[1], "sunset", [], grass), R(g4[1], g4[2], "sunset", [], screens), R(g4[2], g4[3], "sunset", [], stands), R(g4[3], g4[4], "sunset", [], lambda t: stands(t + 1, 58, 0.5)),
         R(g4[4], g4[5], "sunset", CAST22, match("goal", 1.2, "low", seed=3, tg=5)), R(g4[5], g4[6], "night", CAST22, lambda t: drone(t + 1, 3, 0.7, 1.1, smoke=0.6)), R(g4[6], g4[7], "snow", TRIO, lambda t: duel(t, 1.4, snow=1)),
         D2(V(g4[7], n4, O("12_pro_tv"), 0.8), R(g4[7], n4, "sunset", CAST22, NEWTV), lambda a, b, t: wipe4(a, b, t)), R(n4, DUR[4], "sunset", CAST22, lambda t: drone(t, DUR[4] - n4, 0.9, 0.55, h0=22, h1=26, smoke=1, hype=1))]


def wipe4(a, b, t):
    u = ease((t - w4 + 0.12) / 0.45); x = int(lerp(W, 0, u)) if u < 1 else 0; a = vhs(a, t).copy(); a.paste(b.crop((x, 0, W, H)), (x, 0))
    if 0 < u < 1:
        ImageDraw.Draw(a).rectangle([x - 8, 0, x + 8, H], fill=WHITE)
    return a


def ov4(img, t, scr, once):
    if t < g4[0]:
        img = vhs(img, t); toast(img, t, 0.45, "build me a stadium that feels alive", g4[0] - 0.5, once); return img
    for a, b, s in ((g4[0], g4[1], "REAL GRASS"), (g4[1], g4[2], "GIANT SCREENS"), (g4[2], g4[3], "FLAGS + SMOKE"), (g4[3], g4[4], "31,000 FANS"), (g4[4], g4[5], "SUNSET"), (g4[5], g4[6], "NIGHT"), (g4[6], g4[7], "SNOW?!")):
        once(a, "whip"); once(a + 0.03, "pop"); title(img, t, a + 0.04, s, 190, 112, WHITE if s != "SNOW?!" else CYAN, b - a - 0.04)
    once(g4[2], "chant"); once(g4[3], "cheer"); once(g4[7], "scratch"); once(w4 - 0.1, "swoosh_big"); once(w4 + 0.2, "cheer")
    if g4[7] <= t < n4:
        title(img, t, g4[7] + 0.05, "OLD GAME", 190, 120, RED, w4 - g4[7] - 0.1); title(img, t, w4 + 0.2, "NEW GAME", 190, 120, LIME, n4 - w4 - 0.2)
    nb = W_(4, 3, "never"); once(nb, "stamp"); stamp(img, t, nb, "NEVER GOING BACK", W / 2, 230, (31, 95, 232), 92) if t > n4 else None
    return img


OV[4] = ov4

# ======================================================================== P5 moves
m5 = [W_(5, 0, "Slide") - 0.55, W_(5, 0, "Diving") - 0.35, W_(5, 0, "Knee") - 0.2, L(5, 1) - 0.05]; k5 = W_(5, 1, "the") - 0.75; r5 = L(5, 2) - 0.1; r5b = lerp(r5, DUR[5] - 2.6, 0.5); c5 = DUR[5] - 2.55
SC[5] = [R(0, m5[0], "day", CAST22, match("play", 2, "low", seed=5)), R(m5[0], m5[1], "day", TRIO, shift(slide_tackle, 0.25)), R(m5[1], m5[2], "day", TRIO, shift(diving_header, 0.42)), R(m5[2], m5[3], "day", TRIO, shift(knee_slide, 0.35)),
         R(m5[3], k5, "day", TRIO, lambda t: st(t, cam([93.5 - 0.5 * t, 1.55, 36.2], [95.2, 1.6, 34.2], 26 - 3 * t), [[0, 95.2, 34.2, 2.3, 0, 0, None, 0, 1], [1, 93.0, 32.3, 0.6, 0, 0, None, 0, 1]], dof=[2.6, 0.7])),
         R(k5, r5, "day", TRIO, shift(bicycle, 0.45)), R(r5, r5b, "day", TRIO, lambda t: bicycle(0.78 + t * 0.42, 1)), R(r5b, c5, "day", TRIO, lambda t: bicycle(0.95 + t * 0.45, 2)), R(c5, DUR[5], "day", TRIO, lambda t: knee_slide(t + 0.25, scr=dict(big="GOAL!", hot=1), conf=[0.35, t]))]


def ov5(img, t, scr, once):
    if t < m5[0]:
        toast(img, t, 0.2, "add new moves", m5[0] - 0.05, once) if m5[0] > 1.2 else None
    for a, b, s, k in ((m5[0], m5[1], "SLIDE TACKLE", "X"), (m5[1], m5[2], "DIVING HEADER", "B"), (m5[2], m5[3], "KNEE SLIDE", "Y")):
        once(a, "whip")
        if a <= t < b:
            title(img, t, a + 0.05, s, 180, 104, WHITE, b - a - 0.05); pads(img, t, [(a + 0.15, a + 0.6, k)])
    once(m5[0] + 0.5, "slide"); once(m5[0] + 0.62, "thud"); once(m5[1] + 0.43, "kick"); once(m5[1] + 0.85, "net"); once(m5[2] + 0.1, "slide"); once(m5[2] + 0.1, "cheer")
    if m5[3] <= t < k5:
        title(img, t, W_(5, 1, "zero"), "SELF-CONTROL: 0%", 230, 96, RED, 2); once(W_(5, 1, "zero"), "scratch")
    tc = k5 + 0.8; once(tc - 0.5, "riser"); once(tc, "kick"); once(tc + 0.02, "boom"); once(tc + 0.46, "net"); once(tc + 0.5, "goal")
    if k5 <= t < r5:
        img = shake(img, t, tc, 0.4, 16); img = flash(img, t, tc, 0.12); pads(img, t, [(tc - 0.35, tc + 0.1, "B"), (tc - 0.35, tc + 0.1, "Y")])
        title(img, t, tc + 0.12, "BICYCLE KICK!", 210, 150, GOLD, 3)
    if r5 <= t < c5:
        d = ImageDraw.Draw(img); d.rectangle([0, 0, W, 70], fill=INK); d.rectangle([0, H - 70, W, H], fill=INK) if False else None
        paste_c(img, button_img("REPLAY", RED, 44, tcol=WHITE), 210, 120, 1 if int(t * 2.4) % 2 == 0 else 0.97); n = int(1 + 49 * ease((t - r5) / (c5 - r5 - 0.4)))
        paste_c(img, text_img(f"x{n}", 130, GOLD), W - 230, 190, 1 + 0.08 * ((t * 12) % 1 < 0.3)); once(r5, "swoosh_big"); once(r5b, "whip"); once(r5 + 1.1, "sparkle"); [once(r5 + 0.3 * j, "tick") for j in range(0)]
    if t >= c5:
        once(c5, "goal"); once(c5, "boom"); title(img, t, c5 + 0.05, "GOOOAL!", 125, 170, GOLD, 2.4); lt(img, t, c5 + 0.4, "VOLTA", "WHAT DID I JUST DO?!", 1.9, 800)
    return img


OV[5] = ov5

# ======================================================================== P6 online
r6, cd6, pj6, two6 = L(6, 1) - 0.1, W_(6, 1, "code"), W_(6, 1, "player") - 0.1, W_(6, 1, "Two") - 0.15
lag6 = L(6, 2) - 0.1; la6 = W_(6, 2, "Lag"); tel6 = W_(6, 2, "teleporting") - 0.3; bal6 = W_(6, 2, "ball") - 0.1; fx6 = L(6, 3) - 0.1; sm6 = W_(6, 3, "now") - 0.05; sc6 = L(6, 4) - 0.1; dn6 = W_(6, 4, "danced") - 0.35; fi6 = W_(6, 4, "I'm") - 0.15
ONL = [VOLTA, dict(man(1, 7), kit=dict(K_P2, num=10, name="PLAYER 2")), MURO, man(0, 2), man(1, 4), man(0, 7), man(1, 9)]
HS = [956, 1080]


def duel_state(t):
    """Blue carries the ball in a curve, red hunts it."""
    v = 6.0; R0_ = 15; a = v * t / R0_; x, y = 50 + R0_ * math.sin(a), 44 - R0_ * (1 - math.cos(a)); d = -a; ph = v * t / stride(v)
    lagd = 0.34 + 0.05 * math.sin(t * 2); a2 = a - lagd * v / R0_; x2, y2 = 50 + (R0_ - 1.1) * math.sin(a2), 44 - 1.1 - (R0_ - 1.1) * (1 - math.cos(a2))
    A = [[0, x, y, d, v, ph, None, 0, 1], [1, x2, y2, -a2, v, ph + 0.4, None, 0, 1], [3, x - 9, y - 9, -0.4, 5.5, ph + .2, None, 0, 1], [4, x + 11, y - 7, 2.6, 4.5, ph + .6, None, 0, 1], [5, x + 6, y - 13, -0.3, 5.5, ph + .1, None, 0, 1], [6, x + 15, y - 1, 2.9, 4, ph + .7, None, 0, 1]]
    return A, dribble(x, y, d, ph, v), (x, y, d), (x2, y2, -a2)


def split_cam(t, who):
    A, b, p, q = duel_state(t); x, y, d = p if who == 0 else q; o = q if who == 0 else p
    c = cam([x - 5.2 * math.cos(d) + 0.7 * math.sin(d), 2.7, y - 5.2 * math.sin(d) - 0.7 * math.cos(d)], [x + 3 * math.cos(d), 1.05, y + 3 * math.sin(d)], 48); return st(t, c, A, b, hype=0.6, u=who, scr=dict(top="ONLINE", h="ME", a="P2", s=[0, 0], time="LIVE"))


def lag_state(t, lag):
    A, b, p, q = duel_state(t)
    if lag:
        r = random.Random(int(t / 0.30)); tq = max(0, int(t / 0.42) * 0.42 - 0.1); A, b, *_ = duel_state(tq)
        for k, a in enumerate(A):
            a[1] += r.uniform(-2.6, 2.6); a[2] += r.uniform(-2.2, 2.2)
        if int(t * 15) % 2:
            b = [b[0] + 2.6, b[1] - 1.8, 0.5, 0, 0]
        else:
            b[2] = 0
    x, y, d = p; c = cam([x + 0.5, 3.4, y + 10.5], [x + 1.2, 0.9, y], 36)
    return st(t, c, A, b, hype=0.5, u=-1)


def dance_state(t, sad=False):
    a = [[1, 97, 52, PI / 2, 0, 0, "dance", t, 1], [0, 95.1, 54.6, -PI / 2 + 0.55, 0, 0, "despair" if sad else None, cl(t / 1.0), 1], [6, 99.2, 50.4, PI / 2 + 0.2, 0, 0, "jump", t, 1], [4, 95.0, 50.0, PI / 2 - 0.2, 0, 0, "clap", t, 1]]
    return st(t, shaky(cam([96.1 - 0.12 * t, 1.75, 57.6], [96.9, 1.25, 52], 34), t, 0.004), a, None, dof=[5.4, 0.35], hype=0.9, smoke=0.8, scr=dict(top="ONLINE", h="ME", a="P2", s=[0, 1], time="LIVE"))


SC[6] = [V(0, r6, SB(2, 1), 0.2), V(r6, two6, SB(2, 1), 1.0),
         D2(R(two6, lag6, "day", ONL, lambda t: split_cam(t + 0.4, 0), HS), R(two6, lag6, "day", ONL, lambda t: split_cam(t + 0.4, 1), HS), lambda a, b, t: split6(a, b, t)),
         R(lag6, fx6, "day", ONL, lambda t: lag_state(t + 0.5, t + lag6 > la6)), R(fx6, sc6, "day", ONL, lambda t: lag_state(t + 0.8, t + fx6 < sm6 - 1.2)),
         R(sc6, dn6, "day", ONL, shift(lambda t: pen(t, slots=(1, 2), gy=31.3, gz=1.3, view="net", scr=dict(top="ONLINE", h="ME", a="P2", s=[0, 1], time="LIVE")), 1.1)), R(dn6, DUR[6], "day", ONL, lambda t: dance_state(t, t + dn6 > fi6))]


def split6(a, b, t):
    img = Image.new("RGB", (W, H), WHITE); img.paste(a, (0, 0)); img.paste(b, (964, 0)); return img


def ov6(img, t, scr, once):
    if t < two6:
        img = blur(img, dark=0.45)
        if t < r6:
            paste_c(img, promise_card(0, 0), W / 2, 500, ease_back((t - 0.25) / 0.3)); once(0.3, "stamp"); return img
        once(r6, "ui_pop"); d = ImageDraw.Draw(img); paste_c(img, text_img("ONLINE LOBBY", 92, WHITE), W / 2, 150, ease_back((t - r6) / 0.25)); once(cd6 - 0.55, "typing")
        code = "PX27K9"; n = int(cl((t - cd6 + 0.5) / 0.5) * 6)
        for j in range(6):
            x = W / 2 + (j - 2.5) * 130; d.polygon([(x - 48, 260), (x + 62, 260), (x + 48, 400), (x - 62, 400)], fill=(8, 14, 40), outline=CYAN, width=5)
            if j < n:
                d.text((x, 332), code[j], font=font(96, "t"), fill=GOLD, anchor="mm")
        for j, (nm, col, t0) in enumerate((("ME", (31, 95, 232), r6 + 0.15), ("PLAYER 2", (216, 32, 44), pj6 + 0.25))):
            x = W / 2 + (j - 0.5) * 640; on = t >= t0; d.polygon([(x - 270, 500), (x + 310, 500), (x + 270, 760), (x - 310, 760)], fill=col if on else (24, 30, 60), outline=WHITE, width=5)
            d.text((x, 600), nm if on else "WAITING" + "." * (1 + int(t * 4) % 3), font=font(74 if on else 48, "t"), fill=WHITE, anchor="mm"); d.text((x, 690), "READY" if on else "", font=font(44, "t"), fill=LIME, anchor="mm")
        once(pj6 + 0.25, "join"); return img
    if t < lag6:
        once(two6, "boom"); once(two6, "whistle"); d = ImageDraw.Draw(img); d.rectangle([956, 0, 964, H], fill=WHITE)
        paste_c(img, button_img("ME", (31, 95, 232), 48, tcol=WHITE), 170, 80); paste_c(img, button_img("PLAYER 2", (216, 32, 44), 48, tcol=WHITE), W - 240, 80); title(img, t, two6 + 0.2, "2 SCREENS, 1 BALL", 300, 90, GOLD, lag6 - two6 - 0.2); return img
    if t < fx6:
        bad = t > la6; once(la6, "glitch"); once(la6 + 0.05, "scratch"); once(tel6, "glitch"); once(bal6, "glitch"); once(tel6 + 0.8, "glitch"); once(bal6 + 1.0, "glitch")
        if bad:
            k = (t * 3.3) % 1; img = glitch(img, 0.75 if k < 0.22 else 0.12, int(t * 30)); title(img, t, la6, "LAG", 230, 230, RED, tel6 - la6 - 0.05); title(img, t, tel6, "TELEPORTING?!", 220, 120, RED, bal6 - tel6 - 0.1); title(img, t, bal6 + 0.1, "2 BALLS??", 220, 130, GOLD, fx6 - bal6 - 0.1)
        ping = 24 if not bad else 1840 + int(900 * abs(math.sin(t * 5))); paste_c(img, button_img(f"PING {ping} ms", RED if bad else LIME, 40, tcol=WHITE if bad else INK), W - 260, 80); return img
    if t < sc6:
        toast(img, t, fx6 + 0.05, "predict the next move so nothing jumps", sm6 - fx6 + 0.2, once); ok = t > sm6 - 1.2
        if ok and scr.get("a"):
            d = ImageDraw.Draw(img)
            for s, c in (("0", CYAN), ("1", GOLD)):                    # predicted path
                q = scr["a"].get(s)
                if q and q[2]:
                    for j in range(1, 7):
                        x, y = q[3] + j * 58, q[4] - j * j * 1.4; r = 11 - j; d.ellipse([x - r * 1.6, y - r * 0.7, x + r * 1.6, y + r * 0.7], fill=c)
        paste_c(img, button_img(f"PING {24 if ok else 1903} ms", LIME if ok else RED, 40), W - 260, 80); title(img, t, sm6 + 0.25, "SMOOTH!", 230, 150, LIME, 3); once(sm6 + 0.25, "sparkle"); return img
    once(sc6 + 0.35, "kick"); once(sc6 + 0.9, "net"); once(sc6 + 0.95, "groan"); once(dn6, "whip"); scorebug(img, "ME", "P2", (0, 0 if t < sc6 + 0.9 else 1), "LIVE", flash_=1 if sc6 + 0.9 < t < sc6 + 1.5 else 0); title(img, t, sc6 + 0.9, "PLAYER 2 SCORES", 230, 110, RED, dn6 - sc6 - 0.9)
    f2 = W_(6, 4, "totally") - 0.1
    if t > dn6 and scr.get("a", {}).get("1"):
        x, y = scr["a"]["1"][:2]; bubble(img, min(1500, x + 210), max(200, y - 20), "EZ", WHITE, 72, t, dn6 + 0.4)
    if t > fi6:
        stamp(img, t, fi6, "I'M FINE.", 520, 250, (31, 95, 232), 90); once(fi6, "stamp")
    if t > f2:
        stamp(img, t, f2, "TOTALLY FINE.", 620, 400, RED, 90, -3); once(f2, "stamp")
    return img


OV[6] = ov6


# ======================================================================== T1..T3 promise kept
def mk_board(done, new, extra):
    def ov(img, t, scr, once):
        once(0.75, "stamp"); once(0.8, "level_up"); once(0.35, "swoosh"); board(img, t, done, new, cy=620); paste_c(img, text_img(extra, 100, GOLD), W / 2, 190, ease_back((t - 0.85) / 0.25)) if t > 0.85 else None
        return img if t < 0.75 else shake(img, t, 0.75, 0.35, 12)
    return ov


for n_, d_, w_, x_ in (("T1", (), 0, "PROMISE 1: KEPT!"), ("T2", (0,), 1, "PROMISE 2: KEPT!"), ("T3", (0, 1), 2, "ALL 3 PROMISES: KEPT!")):
    SC[n_] = [B(0, DUR[n_], lambda t: stage(t + 3))]; OV[n_] = mk_board(d_, w_, x_)

# ======================================================================== P7 career
n7 = L(7, 1) - 0.1; t7 = L(7, 2) - 0.1; pl7, sc7, up7 = W_(7, 2, "play") - 0.25, W_(7, 2, "score") - 0.35, W_(7, 2, "rating") - 0.35; s66, s75, s88 = W_(7, 2, "Sixty-six"), W_(7, 2, "Seventy-five"), W_(7, 2, "Eighty-eight")
ph7 = L(7, 3) - 0.1; gi7 = W_(7, 3, "giant"); mil7 = W_(7, 3, "ninety") - 0.15; si7 = L(7, 4) - 0.1; di7 = W_(7, 4, "I", 1) - 0.1
ROV = [dict(VOLTA, kit=dict(K_ROV, num=9, name="VOLTA"), boots=[0x2a2a2a, 0xffffff])]; ROV3 = ROV + [man(1, 7), MURO, PEET, man(0, 2, kit=K_ROV), man(1, 4), man(0, 7, kit=K_ROV), man(1, 9)]; ROYV = [dict(VOLTA, kit=dict(K_ROY, num=9, name="VOLTA"), boots=[0xffc23a, 0x111111])]


def lonely(t):
    return st(t, cam([52.5 + 1.8 - 0.4 * t, 1.5, 44.6], [52.5, 1.25, 38], 32), [[0, 52.5, 38, PI / 2 + 0.1, 0, 0, None, 0, 1]], [53.3, 38.5, 0, 0.5, 0], hype=0.05, dof=[6.6, 0.4], scr=dict(top="LAST PLACE", h="ROV", a="UTD", s=[0, 7], time="FULL TIME"), snow=1)


def train(t):
    v = 5.6; x = 40 + v * t; y = 34 + 1.1 * math.sin(x * 0.9); d = math.atan2(1.1 * 0.9 * math.cos(x * 0.9), 1); ph = x / stride(v); return st(t, cam([x + 3.0, 0.9, 39.5], [x + 0.4, 0.95, y], 36), [[0, x, y, d, v, ph, None, 0, 1]], dribble(x, y, d, ph, v), dof=[5.6, 0.5], hype=0.3)


_ph = {}


def PHOTO():
    """Head shot for the career card, cut from the kit clip."""
    if not _ph:
        c = Clip(os.path.join(B3D, "7_05.mp4"), 2.0); im = c.next(); c.p.kill(); x, y, w = PH_BOX; im = im.crop((x, y, x + w, y + w)).resize((270, 270), Image.LANCZOS).convert("RGBA")
        yy, xx = np.mgrid[0:270, 0:270] / 269.0; a = np.clip(np.minimum(xx, 1 - xx) / 0.16, 0, 1) * np.clip(yy / 0.12, 0, 1); im.putalpha(Image.fromarray((a * 255).astype(np.uint8))); _ph[0] = im
    return _ph[0]


PH_BOX = (775, 95, 380)
SC[7] = [B(0, n7, lambda t: stage(t, (8, 50, 40), (10, 20, 80))), R(n7, t7, "snow", ROV, lonely, dim=dict(empty=0.9)), R(t7, pl7, "day", ROV, train, dim=dict(empty=0.6)), R(pl7, sc7, "day", ROV3, lambda t: duel(t + 0.1, 1.4)), R(sc7, up7, "day", ROV3, shift(lambda t: pen(t, view="side", gy=36.4, gz=1.4, tk=0.95), 0.6)),
         R(up7, ph7, "sunset", ROV, lambda t: kit_show(t, ph7 - up7, act="crossed", r0=3.4, r1=2.5)), B(ph7, si7, lambda t: stage(t, (40, 10, 60), (10, 30, 90))), B(si7, di7, lambda t: stage(t, (12, 20, 60), (20, 20, 40))), R(di7, DUR[7], "night", ROYV, lambda t: kit_show(t, DUR[7] - di7, act="vee", r0=4.6, r1=3.2, scr=dict(big="WELCOME", hot=1)))]


def ov7(img, t, scr, once):
    if t < n7:
        paste_c(img, promise_card(1, 0), W / 2, 500, ease_back((t - 0.25) / 0.3)); once(0.3, "stamp"); return img
    if t < t7:
        once(n7, "groan"); f = W_(7, 1, "Rated") - 0.1; paste_c(img, rating_card(58, photo=PHOTO()), 340, 480, ease_back((t - f) / 0.3)) if t > f else None; once(f, "stamp"); title(img, t, n7 + 0.15, "A NOBODY", 200, 120, WHITE, f - n7 + 0.3, cx=1250); w = W_(7, 1, "worst") - 0.1
        stamp(img, t, w, "WORST TEAM IN THE LEAGUE", 1260, 230, RED, 62); once(w, "stamp"); return img
    if t < up7:
        for a, b, s in ((t7, pl7, "TRAIN"), (pl7, sc7, "PLAY"), (sc7, up7, "SCORE")):
            once(a, "whip"); title(img, t, a + 0.05, s, 200, 160, WHITE, b - a - 0.05)
        once(sc7 + 0.35, "kick"); once(sc7 + 0.85, "goal"); r = 58
    if up7 <= t < ph7:
        r = 58 + int(4 * ease((t - up7) / (s66 - up7))); lv = 0
        for j, (a, v_) in enumerate(((s66, 66), (s75, 75), (s88, 88))):
            once(a, "level_up")
            if t >= a:
                r, lv = v_, a
        k = 1 + 0.18 * max(0, 1 - (t - lv) / 0.25) if lv else 1; col = {66: (110, 116, 130), 75: (176, 130, 20), 88: (96, 36, 190)}.get(r, (120, 78, 40)); 
        if r == 88:
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); rays(img, 1420, 480, t, GOLD, 60)
        paste_c(img, rating_card(r, col=col, photo=PHOTO()), 1420, 480, k * 1.08); title(img, t, s88, "88!", 230, 200, GOLD, 2, cx=520); return img
    if t < ph7:
        return img
    if t < si7:
        once(ph7 + 0.05, "ring"); pk = gi7 - 0.2; d = ImageDraw.Draw(img); x0, y0 = W / 2 - 230, 90; sh = 10 * math.sin(t * 70) if t < pk and (t - ph7) % 0.75 < 0.42 else 0; x0 += sh
        d.rounded_rectangle([x0, y0, x0 + 460, y0 + 800], 60, fill=(14, 16, 26), outline=(210, 214, 226), width=8); d.rounded_rectangle([x0 + 24, y0 + 24, x0 + 436, y0 + 776], 44, fill=(28, 34, 66)); cx = x0 + 230
        d.ellipse([cx - 90, y0 + 130, cx + 90, y0 + 310], fill=(244, 244, 248)); im = ico("star", 110); im = Image.composite(Image.new("RGBA", im.size, (224, 172, 40, 255)), Image.new("RGBA", im.size, (0, 0, 0, 0)), im.getchannel("A")); img.paste(im, (int(cx - 55), y0 + 163), im)
        d.text((cx, y0 + 370), "ROYAL PIXEL FC", font=font(40, "t"), fill=WHITE, anchor="mm"); d.text((cx, y0 + 424), "is calling..." if t < pk else "WE WANT YOU", font=font(32, "t"), fill=CYAN if t < pk else GOLD, anchor="mm")
        d.ellipse([cx - 150, y0 + 600, cx - 50, y0 + 700], fill=(235, 50, 60)); d.ellipse([cx + 50, y0 + 600, cx + 150, y0 + 700], fill=(60, 210, 90)); d.text((cx - 100, y0 + 650), "NO", font=font(32, "t"), fill=WHITE, anchor="mm"); d.text((cx + 100, y0 + 650), "YES", font=font(32, "t"), fill=WHITE, anchor="mm")
        if t > mil7:
            n = int(90 * ease((t - mil7) / 0.6)); once(mil7, "money"); paste_c(img, text_img(f"${n},000,000", 170, GOLD), W / 2, 520, ease_back((t - mil7) / 0.25)); 
            r = random.Random(4)
            for j in range(34):
                x, sp = r.random() * W, 500 + r.random() * 500; y = -80 + (t - mil7) * sp - r.random() * 700
                if -60 < y < H:
                    paste_c(img, _bill(), x, y, 1, 1, (t * 200 + j * 40) % 360)
        return img
    if t < di7:
        once(si7, "whip"); once(si7 + 0.15, "sign"); im = _contract().copy(); d = ImageDraw.Draw(im); u = cl((t - si7 - 0.15) / 0.55); pts = [(260 + 330 * v, 640 - 40 * math.sin(v * 17) * (1 - v * 0.6) - 24 * v) for v in np.linspace(0, u, 60)]; d.line(pts, fill=(20, 40, 170), width=7, joint="curve") if u > 0 else None
        paste_c(img, im, W / 2, 490, 1, 1, 3); 
        if u >= 1: stamp(img, t, si7 + 0.75, "SIGNED", 1240, 330, LIME, 90)
        once(si7 + 0.75, "stamp"); return img
    once(di7, "boom"); once(di7, "goal"); img = flash(img, t, di7, 0.25); title(img, t, di7 + 0.1, "DIDN'T READ IT", 420, 92, GOLD, 4, "WELCOME TO ROYAL PIXEL FC", cx=420)
    return img


def _bill(c={}):
    if not c:
        im = Image.new("RGBA", (120, 60), (110, 200, 120, 255)); d = ImageDraw.Draw(im); d.rectangle([3, 3, 116, 56], outline=(30, 110, 60), width=4); d.text((60, 31), "$", font=font(40, "t"), fill=(30, 110, 60), anchor="mm"); c["x"] = im
    return c["x"]


def _contract(c={}):
    if not c:
        im = Image.new("RGBA", (860, 760), (250, 249, 245, 255)); d = ImageDraw.Draw(im); d.rectangle([0, 0, 859, 759], outline=(200, 196, 186), width=6); d.text((430, 80), "CONTRACT", font=font(70, "t"), fill=INK, anchor="mm"); r = random.Random(2)
        for j in range(13):
            d.rectangle([80, 160 + j * 30, 80 + (700 if j % 4 != 3 else 400) - r.random() * 60, 170 + j * 30], fill=(190, 190, 196))
        d.line([220, 670, 640, 670], fill=INK, width=4); d.text((430, 700), "sign here", font=font(26, "reg"), fill=(120, 120, 130), anchor="mm"); c["x"] = im
    return c["x"]


OV[7] = ov7

# ======================================================================== P8 World Cup
f8 = L(8, 1) - 0.1; g8 = W_(8, 1, "Groups") - 0.1; tr8 = W_(8, 1, "and") - 0.1; gs8 = L(8, 2) - 0.1; qf8 = W_(8, 2, "Quarter-final") - 0.1; sf8 = W_(8, 2, "Semi-final") - 0.1; br8 = L(8, 3) - 0.1
NAMES = [k for k in FLAGS]; random.Random(3).shuffle(NAMES)
sfg = 1.75
SC[8] = [R(0, f8, "night", TRIO, lambda t: trophy_spin(t, 3.2, hype=0.6)), B(f8, tr8, lambda t: stage(t, (30, 8, 70), (8, 30, 100))), R(tr8, gs8, "night", TRIO, lambda t: trophy_spin(t + 1, 3.4, smoke=1)), B(gs8, qf8, lambda t: stage(t, (30, 8, 70), (8, 30, 100))),
         R(qf8, sf8, "sunset", TRIO, shift(lambda t: pen(t, slots=(1, 2), result="save", view="net", gy=36.3, gz=1.5, tk=0.9), 0.35)), R(sf8, br8, "sunset", CAST22, match("goal", br8 - sf8, "tv", seed=6, tg=sfg, zoom=(1.0, 1.35), scr=dict(s=[1, 1], time="90+4", hot=1))), B(br8, DUR[8], lambda t: stage(t, (30, 8, 70), (8, 30, 100)))]


def ov8(img, t, scr, once):
    if t < f8:
        once(0.2, "reveal"); title(img, t, W_(8, 0, "World") - 0.1, "PIXEL WORLD CUP", 830, 130, GOLD, 3); return img
    if t < tr8:
        n = int(cl((t - f8) / (g8 - f8 - 0.15)) * 32 + 0.999); gq = t >= g8; once(f8, "whip"); [once(f8 + j * 0.16, "key") for j in range(int((g8 - f8) / 0.16))]; once(g8, "swoosh")
        paste_c(img, text_img("32 COUNTRIES" if not gq else "8 GROUPS", 92, GOLD), W / 2, 100); d = ImageDraw.Draw(img); u = ease((t - g8) / 0.35) if gq else 0
        for j in range(n):
            x0, y0 = 240 + (j % 8) * 206, 270 + (j // 8) * 160; g = j // 4; x1, y1 = 290 + (g % 4) * 450 + (j % 2) * 160, 290 + (g // 4) * 320 + (j % 4 // 2) * 115
            k = ease_back((t - f8 - j * (g8 - f8 - 0.3) / 32) / 0.2); paste_c(img, _flag(NAMES[j]), lerp(x0, x1, u), lerp(y0, y1, u), k * lerp(1.12, 0.92, u))
        if u > 0.9:
            for g in range(8):
                x, y = 290 + (g % 4) * 450, 290 + (g // 4) * 320; d.text((x + 80, y - 82), f"GROUP {'ABCDEFGH'[g]}", font=font(28, "t"), fill=CYAN, anchor="mm")
        return img
    if t < gs8:
        once(tr8, "sparkle"); title(img, t, W_(8, 1, "designed") - 0.1, "DESIGNED BY CLAUDE", 830, 100, WHITE, 3); ic = claude_icon(120, t * 60); paste_c(img, ic, W / 2 - 660, 830) if t > W_(8, 1, "designed") else None; return img
    if t < qf8:
        once(gs8, "swoosh"); paste_c(img, text_img("GROUP STAGE", 92, GOLD), W / 2, 120)
        for j, (nm, a, b) in enumerate((("GABON", 3, 0), ("UKRAINE", 4, 1), ("NETHERLANDS", 2, 0))):
            t0 = gs8 + 0.12 + j * 0.27; once(t0, "pop"); x = W / 2 + (1 - ease_back((t - t0) / 0.25)) * 900
            if t > t0:
                im = Image.new("RGBA", (1100, 170), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.polygon([(36, 0), (1100, 0), (1064, 160), (0, 160)], fill=(8, 14, 40, 235)); im.paste(_flag("PIXELIA"), (90, 30)); im.paste(_flag(nm), (850, 30)); d.text((550, 82), f"{a} - {b}", font=font(96, "t"), fill=LIME, anchor="mm"); paste_c(img, im, x, 320 + j * 200)
        return img
    if t < sf8:
        once(qf8, "whip"); once(qf8 + 0.55, "kick"); once(qf8 + 1.0, "thud"); once(qf8 + 1.05, "ooh"); title(img, t, qf8 + 0.05, "QUARTER-FINAL", 180, 110, WHITE, 0.95); title(img, t, qf8 + 1.02, "WHAT A SAVE!", 200, 120, LIME, 3); return img
    if t < br8:
        g = sf8 + sfg; once(sf8, "whip"); once(g - 0.6, "kick"); once(g, "net"); once(g + 0.02, "goal"); once(g - 1.6, "tick"); sc = (2, 1) if t > g else (1, 1); scorebug(img, "PIX", "FRA", sc, f"90+{4 if t < g else 5}", ca=(20, 40, 130), flash_=1 if g < t < g + 0.6 else 0); title(img, t, sf8 + 0.1, "SEMI-FINAL", 210, 110, WHITE, 1.3); title(img, t, g + 0.05, "LAST MINUTE WINNER!", 230, 110, GOLD, 3)
        return img
    once(br8, "braam"); fi = W_(8, 3, "We're") - 0.1; paste_c(img, text_img("THE FINAL", 130, GOLD), W / 2, 150, ease_back((t - br8) / 0.25)); once(fi, "boom")
    for j, nm in enumerate(("PIXELIA", "BELGIUM")):
        x = W / 2 + (j - 0.5) * 2 * lerp(1100, 440, ease_back((t - br8 - 0.1) / 0.35)); im = _flag(nm).resize((540, 360), Image.LANCZOS); paste_c(img, im, x, 500, 1, 1, 4 if j == 0 else -4); paste_c(img, text_img(nm, 84, WHITE), x, 760)
    paste_c(img, text_img("VS", 190, RED), W / 2, 500, ease_back((t - fi) / 0.25)) if t > fi else None
    return img


def _flag(n, c={}):
    if n not in c:
        c[n] = flag(n)
    return c[n]


OV[8] = ov8

# ======================================================================== P9 the final
f9 = W_(9, 0, "A", 1) - 0.1; o9 = W_(9, 0, "One") - 0.1; k9 = L(9, 1) - 0.1; g9 = W_(9, 1, "score"); c9 = W_(9, 1, "One-nil") - 0.1; e9 = L(9, 2) - 0.12; g9b = W_(9, 2, "hit"); s9b = W_(9, 2, "One-one") - 0.1; h9 = L(9, 3) - 0.1; at9, df9, cl9 = W_(9, 3, "We") - 0.15, W_(9, 3, "they") - 0.15, W_(9, 3, "and") - 0.1; ft9 = L(9, 4) - 0.1; bl9 = W_(9, 4, "Nobody") - 0.1; pn9 = W_(9, 4, "This") - 0.1
SC[9] = [R(0, f9, "night", CAST22, lambda t: walkout(t, 2.0)), R(f9, o9, "night", CAST22, lambda t: drone(t, 1.6, 1.2, 0.95, h0=25, h1=22, smoke=1, hype=1)), R(o9, k9, "night", TRIO, lambda t: anthem(t, k9 - o9)),
         R(k9, c9, "night", CAST22, match("goal", 3, "tv", seed=8, tg=g9 - k9 + 0.15, zoom=(1.0, 1.3), scr=dict(s=[0, 0], time="09'"))), R(c9, e9, "night", TRIO, lambda t: knee_slide(t + 0.4, scr=dict(big="GOAL!", hot=1))),
         R(e9, s9b, "night", CAST22, match("goal", 3, "goal", seed=9, tg=g9b - e9 + 0.15, home=1, gy=31.8, user=False, scr=dict(s=[1, 0], time="45+2"))), R(s9b, h9, "night", TRIO, lambda t: st(t, cam([52.5 + 0.8, 1.66, 40.2], [52.5, 1.62, 38], 26), [[0, 52.5, 38, PI / 2, 0, 0, "despair", cl(t / 0.8), 1], [2, 51.1, 36.4, PI / 2, 0, 0, None, 0, 1]], dof=[2.3, 0.6], scr=dict(s=[1, 1], time="HALF TIME"))),
         R(h9, at9, "night", CAST22, match("play", 1.5, "low", seed=12)), R(at9, df9, "night", TRIO, shift(lambda t: pen(t, result="save", view="net", gy=36.6, gz=1.2, tk=0.7, scr=dict(s=[1, 1], time="57'")), 0.35)), R(df9, cl9, "night", TRIO, shift(slide_tackle, 0.35)), R(cl9, ft9, "night", CAST22, match("post", 2.2, "tv", seed=14, tg=1.35, zoom=(1.0, 1.3), scr=dict(s=[1, 1], time="90+3", hot=1))),
         R(ft9, bl9, "night", CAST22, lambda t: drone(t, 1.2, 0.5, 0.62, h0=30, h1=30, hype=0.4, scr=dict(s=[1, 1], time="FULL TIME"))), D2(R(bl9, pn9, "night", TRIO, lambda t: st(t, cam([52.75, 1.66, 40.0 - 0.3 * t], [52.5, 1.64, 38], 20), [[0, 52.5, 38, PI / 2, 0, 0, None, 0, 1]], dof=[2, 0.7]), HS), R(bl9, pn9, "night", TRIO, lambda t: st(t, cam([52.25, 1.64, 40.0 - 0.3 * t], [52.5, 1.62, 38], 20), [[1, 52.5, 38, PI / 2, 0, 0, None, 0, 1]], dof=[2, 0.7]), HS), lambda a, b, t: split6(a, b, t)),
         R(pn9, DUR[9], "night", TRIO, lambda t: st(t, cam([92.6 - 0.3 * t, 0.35, 34.9], [98, 0.8, 34], 36), [[3, 104.6, 34, PI, 0, 0, "bounce", t, 1]], [94, 34, 0, 0.4, 0], dof=[1.8, 0.3], hype=0.3, scr=dict(s=[1, 1], time="PENALTIES", hot=1)))]


def ov9(img, t, scr, once):
    once(0.1, "chant"); once(f9, "boom"); once(o9, "whip"); title(img, t, 0.3, "THE FINAL", 190, 150, GOLD, f9 - 0.3)
    if t < k9:
        return img
    once(k9, "whistle"); gt = k9 + (g9 - k9 + 0.15); once(gt - 0.6, "kick"); once(gt, "goal"); once(gt, "net"); once(c9, "whip"); once(c9 + 0.05, "slide")
    s = (0, 0) if t < gt else (1, 0); tb = e9 + (g9b - e9 + 0.15); once(tb - 0.6, "kick"); once(tb, "net"); once(tb, "groan"); once(s9b, "whip"); s = (1, 1) if t > tb else s
    if t < c9: tm = f"0{8 + int(cl((t - k9) / 1.6))}:{int((t * 23) % 60):02d}"
    elif t < h9: tm = "45+2"
    elif t < ft9: m = 46 + (t - h9) / (ft9 - h9) * 44; tm = f"{int(m)}:{int(m * 60 % 60):02d}"
    else: tm = "90:00"
    fl = 1 if gt < t < gt + 0.6 or tb < t < tb + 0.6 else 0
    if t < bl9: scorebug(img, s=s, tm=tm, flash_=fl)
    title(img, t, gt + 0.05, "GOAL!", 230, 200, GOLD, c9 - gt - 0.05); title(img, t, c9 + 0.05, "1 - 0", 220, 200, LIME, e9 - c9 - 0.05); title(img, t, tb + 0.05, "OH NO...", 230, 150, RED, s9b - tb - 0.05); title(img, t, s9b + 0.05, "1 - 1", 220, 200, WHITE, h9 - s9b - 0.05)
    title(img, t, h9 + 0.05, "SECOND HALF", 200, 110, WHITE, at9 - h9 - 0.05); once(h9, "whistle"); once(at9 + 0.35, "kick"); once(at9 + 0.85, "thud"); once(at9 + 0.85, "ooh"); once(df9 + 0.45, "slide"); once(cl9, "tick"); po = cl9 + 1.35; once(po - 0.55, "kick"); once(po, "post"); once(po + 0.05, "ooh")
    if at9 <= t < df9: title(img, t, at9 + 0.75, "SAVED!", 210, 140, RED, 2)
    if cl9 <= t < ft9:
        title(img, t, po, "THE POST!!", 230, 150, RED, 2)
    once(ft9, "whistle"); once(ft9 + 0.35, "whistle"); title(img, t, ft9 + 0.05, "FULL TIME", 230, 150, WHITE, bl9 - ft9 - 0.05); once(bl9, "heartbeat"); once(bl9 + 0.05, "M:PAD"); once(pn9, "braam")
    title(img, t, W_(9, 4, "penalties") - 0.25, "PENALTIES", 260, 190, RED, 3)
    return img


OV[9] = ov9

# ======================================================================== P10 penalties
p10 = [L(10, 1) - 0.1, W_(10, 1, "They") - 0.12, W_(10, 1, "We", 1) - 0.12, W_(10, 1, "And") - 0.12, L(10, 2) - 0.12]; ki10, if10 = W_(10, 2, "One") - 0.1, W_(10, 2, "If") - 0.1; ru10 = L(10, 3) - 0.15; sh10 = W_(10, 3, "shoots") + 0.15; go10 = L(10, 4) - 0.1; ce10 = go10 + 1.35; ce11 = lerp(ce10, DUR[10], 0.42)
wall = lambda t, a=0: st(t, cam([52.5 + lerp(-1.6, 1.6, cl(t / 2.6)), 1.5, 41.4], [52.5 + lerp(-1.2, 1.2, cl(t / 2.6)), 1.42, 38], 34), [[j, 52.5 + (j - 3) * 0.98, 38, PI / 2, 0, 0, "arms", 0, 1] for j in range(7)], dof=[3.4, 0.5], hype=0.2, scr=dict(s=[1, 1], time="PENALTIES", hot=1))
SCP = dict(scr=dict(s=[1, 1], time="PENALTIES", hot=1)); bump = lambda i: 1.45 - 0.42
SC[10] = [R(0, p10[0], "night", TEAM, wall), R(p10[0], p10[1], "night", TRIO, shift(lambda t: pen(t, view="net", gy=31.4, gz=1.5, **SCP), bump(0))), R(p10[1], p10[2], "night", TRIO, shift(lambda t: pen(t, slots=(1, 2), view="side", gy=36.5, gz=0.9, **SCP), bump(1))),
          R(p10[2], p10[3], "night", TRIO, shift(lambda t: pen(t, slots=(6, 3), view="tv", gy=36.7, gz=1.7, **SCP), bump(2))), R(p10[3], p10[4], "night", TRIO, shift(lambda t: pen(t, slots=(1, 2), view="net", result="post", gy=37.5, gz=1.3, **SCP), bump(3) - 0.25)),
          R(p10[4], ki10, "night", TRIO, lambda t: st(t, cam([88.6 + 0.5 * t, 1.6, 36.6], [90.6, 1.55, 32.3], 26), [[0, 90.6, 32.3, 0.75, 0, 0, None, 0, 1]], dof=[4.6, 0.7], hype=0.2)), R(ki10, if10, "night", TRIO, lambda t: st(t, cam([95.3 - 0.2 * t, 0.3, 34.5], [94, 0.2, 34], 30), [[0, 90.4, 32.2, 0.4, 0, 0, None, 0, 1]], [94, 34, 0, 0.4, 0], dof=[1.35, 0.7], hype=0.2)),
          R(if10, ru10, "night", TRIO, lambda t: st(t, cam([101.2, 1.7 - 0.05 * t, 35.6 - 0.2 * t], [104.6, 1.35, 34], 30), [[3, 104.6, 34, PI, 0, 0, "bounce", t, 1]], None, dof=[3.7, 0.6], hype=0.2)),
          R(ru10, go10, "night", TRIO, shift(lambda t: pen(t, view="behind", gy=36.75, gz=1.75, **SCP), 1.45 - (sh10 - ru10))), R(go10, ce10, "night", TRIO, lambda t: pen(1.45 + 0.03 + t * 0.5, view="net", gy=36.75, gz=1.75, celebrate=False, **SCP)),
          R(ce10, ce11, "night", TRIO, lambda t: knee_slide(t + 0.3, scr=dict(big="CHAMPIONS", hot=1), conf=[0.8, t])), R(ce11, DUR[10], "night", TEAM, lambda t: huddle_lift(t + 0.6, 4, 0))]


def ov10(img, t, scr, once):
    H1 = [1] if t > p10[0] + 0.94 else []; A1 = [1] if t > p10[1] + 0.94 else []; H1 = [1, 1] if t > p10[2] + 0.94 else H1
    if t < p10[0]:
        title(img, t, 0.45, "PENALTIES", 120, 130, RED, 3); once(0.4, "heartbeat"); return img
    for j, a in enumerate(p10[:4]):
        dl = 0.25 if j == 3 else 0; once(a, "whip"); once(a + 0.42 + dl, "kick"); once(a + 0.94 + dl, ("net", "net", "net", "post")[j]); once(a + 0.96 + dl, ("cheer", "groan", "cheer", "goal")[j])
    ps = p10[3] + 1.19; H1 = [1, 1, 1, 1] if t > p10[2] + 0.94 else ([1, 1, 1] if t > p10[0] + 0.94 else [1, 1]); A1 = [1, 1, 1, 1, 0] if t > ps else ([1, 1, 1, 1] if t > p10[1] + 0.94 else [1, 1, 1])
    if t < go10 + 0.98:
        pen_board(img, H1, A1)
    if t < p10[4]:
        title(img, t, ps, "THE POST!!", 330, 170, LIME, 3); return img
    once(p10[4], "M:CUT"); [once(p10[4] + 0.3 + j * 1.05, "heartbeat") for j in range(int((sh10 - p10[4]) / 1.05))]
    if ki10 <= t < if10: title(img, t, ki10 + 0.05, "1 KICK", 330, 170, WHITE, 4)
    if if10 <= t < ru10: title(img, t, W_(10, 2, "world") - 0.1, "WORLD CHAMPIONS?", 330, 110, GOLD, 4)
    if ru10 <= t < go10:
        d = ImageDraw.Draw(img); u = cl((t - sh10 + 0.55) / 0.5); x, y = W / 2 - 200, 880; d.polygon([(x, y), (x + 420, y), (x + 408, y + 30), (x - 12, y + 30)], fill=INK, outline=WHITE, width=3); d.polygon([(x + 4, y + 5), (x + 4 + 400 * u, y + 5), (x - 4 + 400 * u, y + 25), (x - 4, y + 25)], fill=(255, int(210 - 170 * u), 50)); pads(img, t, [(sh10 - 0.55, sh10, "B")])
    once(sh10, "kick"); once(go10 + 0.98, "net"); once(go10 + 0.98, "goal"); once(go10 + 1.0, "boom"); once(go10 + 1.0, "M:L2")
    img = flash(img, t, go10 + 0.98, 0.25); once(ce10, "victory"); once(ce11, "cheer"); title(img, t, go10 + 1.0, "GOOOAL!!!", 230, 220, GOLD, ce10 - go10 + 0.5); title(img, t, ce10 + 0.55, "WORLD CHAMPIONS", 120, 130, GOLD, ce11 - ce10 - 0.55)
    if t > ce11 + 0.3:
        title(img, t, ce11 + 0.3, "PIXELIA", 850, 170, WHITE, 5, "WORLD CHAMPIONS")
    return img


OV[10] = ov10

# ======================================================================== P11 verdict
no11 = W_(11, 0, "Still") - 0.1; bt11 = W_(11, 0, "But") - 0.1; an11 = L(11, 1) - 0.12
SC[11] = [R(0, bt11, "sunset", TRIO, lambda t: hero_run(t, 3.4, y=38, x0=48)), V(bt11, an11, O("13_empty_high"), 0.2), R(an11, DUR[11], "night", TEAM, lambda t: huddle_lift(t + 0.2, DUR[11] - an11, 1))]


def ov11(img, t, scr, once):
    if t < bt11:
        title(img, t, 0.5, "BETTER THAN FC 27?", 200, 120, WHITE, no11 - 0.55); once(0.5, "swoosh"); stamp(img, t, no11, "STILL NO", W / 2, 260, RED, 150); once(no11, "stamp"); once(no11, "scratch"); return img
    if t < an11:
        img = vhs(img, t); once(bt11, "whip"); g = W_(11, 0, "green") - 0.1; title(img, t, g, "DAY 1", 200, 150, WHITE, 4, "A GREEN RECTANGLE"); once(g, "pop"); return img
    once(an11, "swoosh_big"); once(an11, "goal"); img = flash(img, t, an11, 0.25); title(img, t, an11 + 0.15, "NOW", 190, 190, GOLD, 2.0)
    a = W_(11, 1, "talking") - 0.1
    if t > a:
        paste_c(img, button_img("MADE BY TALKING TO CLAUDE", CREAM, 56, claude_icon(90, t * 50)), W / 2, 190, ease_back((t - a) / 0.3)); once(a, "pop")
    return img


OV[11] = ov11

# ======================================================================== P12 outro
o12 = [W_(12, 0, "Street") - 0.1, W_(12, 0, "build") - 0.1, W_(12, 0, "or") - 0.05]; c12 = L(12, 1) - 0.1; s12 = L(12, 2) - 0.1; g12 = L(12, 3) - 0.1
SC[12] = [B(0, s12, lambda t: stage(t, (8, 14, 60), (90, 20, 60))), R(s12, DUR[12], "sunset", CAST22, lambda t: drone(t, DUR[12] - s12, 0.4, 0.75, smoke=1, hype=1))]


def ov12(img, t, scr, once):
    if t < s12:
        paste_c(img, text_img("PART 3: YOU DECIDE", 104, GOLD), W / 2, 130, ease_back((t - 0.4) / 0.25)); once(0.4, "swoosh"); pick = int((t - c12) / 0.28) % 3 if t > c12 else -1
        for j, (nm, ic, col) in enumerate((("STREET FOOTBALL", "street", (232, 96, 30)), ("BUILD A STADIUM", "build", (22, 104, 232)), ("MANAGER MODE", "board", (30, 160, 96)))):
            once(o12[j], "stamp")
            if t < o12[j]:
                k_ = ease_back((t - 0.5 - j * 0.1) / 0.3)
                if k_ > 0:
                    gh = Image.new("RGBA", (470, 490), (0, 0, 0, 0)); d_ = ImageDraw.Draw(gh); d_.rounded_rectangle([4, 4, 466, 486], 34, fill=(255, 255, 255, 22), outline=(255, 255, 255, 120), width=5); d_.text((235, 240), "?", font=font(200, "t"), fill=(255, 255, 255, 150), anchor="mm"); paste_c(img, gh, W / 2 + (j - 1) * 560, 450, k_)
                continue
            im = Image.new("RGBA", (500, 520), (0, 0, 0, 0)); d = ImageDraw.Draw(im); on = pick == j; d.rounded_rectangle([8, 8, 492, 512], 34, fill=shade_col(col, 1.2 if on else 0.85) + (255,), outline=(GOLD if on else WHITE) + (255,), width=12 if on else 7); im.alpha_composite(ico(ic, 230), (135, 80)); d.text((250, 395), nm, font=font(42, "t"), fill=WHITE, anchor="mm"); d.text((250, 455), f"OPTION {j + 1}", font=font(30, "t"), fill=GOLD, anchor="mm")
            paste_c(img, im, W / 2 + (j - 1) * 560, 470, ease_back((t - o12[j]) / 0.25) * (1.05 if on else 1))
        if t > c12:
            paste_c(img, button_img("COMMENT 1, 2 OR 3", CYAN, 60), W / 2, 830, ease_back((t - c12) / 0.25)); once(c12, "pop")
        return img
    lk, sb = W_(12, 2, "like"), W_(12, 2, "subscribe"); like, sub = t > lk + 0.2, t > sb + 0.25
    once(s12, "swoosh_big"); once(lk + 0.2, "click"); once(sb + 0.25, "click"); once(sb + 0.35, "sparkle")
    if t < g12:
        paste_c(img, button_img("LIKED" if like else "LIKE", CYAN if like else (235, 235, 240), 92, thumbs_up(120, INK)), W / 2 - 350, 520, ease_back((t - s12 - 0.05) / 0.25))
        paste_c(img, button_img("SUBSCRIBED" if sub else "SUBSCRIBE", (150, 156, 170) if sub else (235, 40, 50), 92, tcol=WHITE), W / 2 + 350, 520, ease_back((t - s12 - 0.12) / 0.25))
        u, v = ease((t - s12) / max(0.2, lk + 0.15 - s12)), ease((t - lk - 0.3) / max(0.2, sb - lk - 0.1)); x, y = lerp(lerp(1700, W / 2 - 330, u), W / 2 + 370, v), lerp(lerp(950, 560, u), 560, v)
        cursor(img, x, y, abs(t - lk - 0.22) < 0.1 or abs(t - sb - 0.27) < 0.1)
    like_goal(img, t, g12, W_(12, 3, "likes"), once); se = W_(12, 3, "see"); title(img, t, se - 0.05, "SEE YOU IN PART 3", 180, 130, WHITE, 9)
    return img


OV[12] = ov12
