# Shots (SC), sounds (SND) and overlays (OV) of every part. Executed inside make_video.py
def r(t0, t1, world, shot, look="day", T=None, **p):
    """Shot of a world. T = parameters given as part time (converted to shot time)."""
    for k, v in (T or {}).items():
        p[k] = [x - t0 for x in v] if isinstance(v, (list, tuple)) else v - t0
    for k in ("slow",):
        if p.get(k):
            p[k] = (p[k][0] - t0, p[k][1] - t0, p[k][2])
    return R(t0, t1, world, shot, look, p)


I = lambda t0, t1, shot, look="day", T=None, **p: r(t0, t1, "isle", shot, look, T, **p)
Q = lambda t0, t1, shot, T=None, **p: r(t0, t1, "lab", shot, "lab", T, **p)
WARM, TEAL, VIO, PINK = (255, 138, 61), (45, 196, 182), (122, 77, 255), (255, 110, 180)


def frozen(img, t, a, b, name, col, x):
    """Freeze frame: the picture stops, loses colour, and the name slams in."""
    if not a <= t < b:
        return img
    img = ImageEnhance.Color(img).enhance(0.35); img = ImageEnhance.Brightness(img).enhance(0.82); img = zoom(img, 1.05 + 0.03 * (t - a)); d = ImageDraw.Draw(img); u = ease((t - a) / 0.16); w = int(980 * u); y = 700
    if x < 960:
        d.rectangle([0, y, w, y + 150], fill=col)
    else:
        d.rectangle([W - w, y, W, y + 150], fill=col)
    big(img, t, a + 0.05, name, x, y + 78, 130, WHITE); flash(img, t, a, 0.16); return img


def rarity(img, t, t0, name, rar, col, stats, t1):
    """Weapon card on the right: name, rarity, three bars that fill up."""
    if not t0 <= t < t1:
        return
    im = hud_box(img, 0, 0, 780, 520, (52, 36, 30)); d = ImageDraw.Draw(im); d.rounded_rectangle([34, 34, 746, 104], 16, fill=col); d.text((390, 69), rar, font=font(50, "t"), fill=INK if sum(col) > 460 else WHITE, anchor="mm"); s = 78
    while font(s, "t").getlength(name) > 700:
        s -= 2
    d.text((390, 168), name, font=font(s, "t"), fill=WHITE, anchor="mm")
    for i, (k, v) in enumerate(stats):
        y = 256 + i * 82; u = ease((t - t0 - 0.25 - i * 0.12) / 0.4); d.text((40, y), k, font=font(40, "t"), fill=(226, 196, 160), anchor="lm"); d.rounded_rectangle([300, y - 22, 740, y + 22], 10, fill=(28, 18, 14)); d.rounded_rectangle([300, y - 22, 300 + max(20, 440 * min(1, v) * u), y + 22], 10, fill=col)
        if v > 1:
            d.text((520, y), "OH NO", font=font(34, "t"), fill=INK, anchor="mm")
    paste_c(img, im, 1370 + 900 * (1 - ease((t - t0) / 0.28)), 500 + math.sin(t * 2) * 6)


def left(img, t, n_, t0):
    """Players-left counter."""
    im = hud_box(img, 0, 0, 430, 120); d = ImageDraw.Draw(im); d.text((38, 62), "LEFT", font=font(54, "t"), fill=(226, 196, 160), anchor="lm"); d.text((392, 62), str(n_), font=font(92, "t"), fill=GOLD if n_ > 3 else (255, 96, 80), anchor="rm"); paste_c(img, im, 1660, 104, 1 + 0.35 * max(0, 1 - (t - t0) / 0.25))


def rank(img, t, t0, n_, text, col, t1):
    big(img, t, t0, f"#{n_}", 250, 190, 230, col, t1); chip(img, t, t0 + 0.25, text, 960, 170, col, 78, t1=t1)


# ---------------------------------------------------------------- 1 cold open
bi, ge, he, l2, isl, hr, wp, l3, evr, l4, ex = W_(1, 1, "That's") - 0.08, W_(1, 1, "And") - 0.05, W_(1, 1, "He") - 0.1, L(1, 2) - 0.1, W_(1, 2, "island") - 0.45, W_(1, 2, "heroes") - 0.4, W_(1, 2, "weapons") - 0.4, L(1, 3) - 0.08, W_(1, 3, "So") - 0.05, L(1, 4) - 0.1, W_(1, 4, "Exactly") - 0.05
one, rn = W_(1, 0, "One") - 0.05, W_(1, 0, "And") - 0.05; fb, fg_ = W_(1, 1, "Biscuit") + 0.12, W_(1, 1, "Gerald") + 0.12
SC[1] = [I(0, one, "duel", "drama", cam="w"), I(one, rn, "duel", "drama", cam="o", fx="whip_l"), I(rn, bi, "fly", "drama", i=5, f=46, roll=6, fx="zoomin"), I(bi, ge, "duel", "drama", cam="b", fz=(fb, ge), fx="punch"), I(ge, he, "duel", "drama", cam="g", fz=(fg_, he), fx="whip_r"), I(he, l2, "duel", "drama", cam="f", g2="chicken", fx="spin"),
         I(l2, isl, "fly", i=0, w=1, fx="wet"), I(isl, hr, "fly", i=2, fx="whip_l"), V(hr, wp, (5, "whale", 1), 0.2), V(wp, l3, (6, "confire"), 0.15), I(l3, evr, "fly", i=6, roll=-3, fx="tape1"), I(evr, l4, "fly", i=1, fx="drop"), I(l4, DUR[1], "melt", "drama", T=dict(b=ex + 0.1), fx="slice")]
SND[1] = [(0, "M:TENSE"), (0, "thunder"), (one, "heart"), (fb, "stamp"), (fb, "shutter"), (fg_, "stamp"), (fg_, "shutter"), (fg_ + 0.25, "ribbit"), (he, "chicken"), (l2 - 0.9, "riser"), (l2, "boom"), (l2, "M:L2"), (evr, "M:L1"), (l4, "thunder"), (l4, "M:CUT"), (ex + 0.1, "soggy"), (ex + 0.95, "crash"), (rn, "thunder")]


def ov1(img, t, scr, once):
    if t < bi:
        left(img, t, 2, 0)
    img = frozen(img, t, fb, ge, "BISCUIT", (224, 160, 0), 520); img = frozen(img, t, fg_, he, "GERALD", (74, 150, 40), 1400)
    if l2 < t < isl:
        big(img, t, l2 + 0.1, "I MADE MY OWN", 960, 190, 110, WHITE, isl); a = W_(1, 2, "Fortnite") - 0.25; big(img, t, a, "FORTNITE", 960, 370, 230, GOLD, isl); once(a, "boom"); chip(img, t, a + 0.45, "WITH CLAUDE", 960, 545, CREAM, 66, icon=True, t1=isl)
    for a, b, tx, c in ((isl, hr, "MY ISLAND", LIME), (hr, wp, "MY HEROES", GOLD), (wp, l3, "MY WEAPONS", PINK)):
        if a <= t < b:
            chip(img, t, a + 0.08, tx, 960, 160, c, 92); once(a + 0.08, "pop")
    if l3 < t < evr:
        chip(img, t, l3 + 0.5, "NO COPYING", 960, 160, RED, 92); once(l3 + 0.5, "stamp")
    if evr < t < l4:
        a = W_(1, 3, "cardboard") - 0.1; big(img, t, a, "100% CARDBOARD", 960, 180, 120, GOLD); once(a, "stamp")
    if t > ex + 1.05:
        big(img, t, ex + 1.05, "OH NO.", 960, 230, 170, WHITE)
    return img


OV[1] = ov1
# ---------------------------------------------------------------- 2 the deal
lk, sb = W_(2, 0, "like") + 0.1, W_(2, 0, "subscribe") + 0.12; g2 = L(2, 1) - 0.12; bv = W_(2, 1, "Biscuit") - 0.1; f5 = W_(2, 1, "Five")
SC[2] = [I(0, g2, "deal", T=dict(b=[lk, sb])), I(g2, bv, "fly", i=7), I(bv, DUR[2], "believe", "gold", act="cheer")]
SND[2] = [(lk - 0.5, "whoosh"), (lk, "crash"), (lk + 0.25, "party"), (sb - 0.5, "whoosh"), (sb, "crash"), (sb + 0.25, "party"), (bv + 0.2, "woof"), (bv, "M:L1")]


def ov2(img, t, scr, once):
    if t < g2:
        big(img, t, 0.35, "QUICK DEAL", 960, 130, 110, GOLD, lk - 0.1); chip(img, t, lk + 0.12, "LIKE", 480, 800, SKY, 110); chip(img, t, sb + 0.12, "SUBSCRIBE", 1430, 800, RED, 96)
    elif t < bv:
        img = blur(img, 8, 2, 0.35); goal(img, t, g2 + 0.05, f5 + 0.3, once)
    else:
        chip(img, t, bv + 0.35, "HE BELIEVES IN YOU", 960, 830, GOLD, 80); once(bv + 0.35, "pop")
    return img


OV[2] = ov2
# ---------------------------------------------------------------- 3 the hero
a3, got, lg, no, two, ct, rc, evy, scd = L(3, 1), W_(3, 1, "potato") - 0.15, W_(3, 2, "legs") - 0.05, W_(3, 2, "No") - 0.1, L(3, 3) - 0.1, L(3, 4) - 0.1, W_(3, 4, "raincoat") - 0.05, L(3, 5) - 0.1, W_(3, 5, "scared") - 0.05
SC[3] = [Q(0, got, "empty", col="blue", T=dict(b=got)), Q(got, lg, "potato", col="warm", T=dict(z=got + 1.0), fx="punch"), Q(lg, two, "legs", col="red", many=max(1.6, two - lg - 1.2), fx="slice"), Q(two, ct, "dog", col="mint", fx="whip_l"), Q(ct, evy, "coat", col="violet", T=dict(b=rc), fx="spin"), I(evy, scd, "believe", act="hips", fx="drop"), I(scd, DUR[3], "believe", "drama", act="cower", fx="punch")]
SND[3] = [(0.3, "whip"), (got - 0.6, "rattle"), (got, "boing"), (got, "M:CUT"), (got + 1.4, "M:L0"), (no, "error"), (lg + 0.2, "pops"), (lg + 0.9, "pops"), (lg + 1.6, "pops"), (two, "success"), (two, "M:L1"), (two + 0.4, "woof"), (rc, "zip"), (rc, "sparkle"), (evy + 0.1, "party"), (evy, "M:L2"), (scd, "thunder"), (scd, "M:CUT"), (scd + 0.2, "whimper")]


def ov3(img, t, scr, once):
    if t < got:
        big(img, t, 0.35, "STEP 1: A HERO", 960, 150, 110, WHITE, a3 - 0.05); ask(img, t, a3 + 0.25, "make me a brave dog", got - 0.05, once)
    elif t < lg:
        big(img, t, W_(3, 1, "ears") + 0.1, "POTATO", 960, 170, 150, GOLD, L(3, 2)); once(W_(3, 1, "ears") + 0.1, "stamp"); ask(img, t, L(3, 2), "add legs, please", lg, once, fast=True)
    elif t < two:
        big(img, t, no, "TOO MANY LEGS!", 960, 160, 130, (255, 96, 80), two)
    elif t < ct:
        for i, (w, x) in enumerate((("arms", 400), ("legs", 960), ("tail", 1520))):
            a = W_(3, 3, w) - 0.1; chip(img, t, a, ("2 ARMS", "2 LEGS", "1 TAIL")[i], x, 160, LIME, 76, check=True); once(a, "pop")
    elif t < evy:
        ask(img, t, ct + 0.05, "give him a yellow raincoat", rc + 0.25, once, fast=True)
        a = W_(3, 4, "rain") - 0.1; chip(img, t, a, "RAIN = ENEMY", 960, 160, SKY, 88); once(a, "stamp")
    elif t < scd:
        a = W_(3, 5, "Biscuit") - 0.1; big(img, t, a, "BISCUIT", 1420, 330, 150, GOLD); once(a, "boom")
    else:
        chip(img, t, scd + 0.35, "SCARED OF EVERYTHING", 960, 830, SKY, 80); once(scd + 0.35, "pop")


OV[3] = ov3
# ---------------------------------------------------------------- 4 the island
bor, m4, tw, lo, tp, bt, ls, bh, ti = W_(4, 0, "boring") - 0.1, L(4, 1) - 0.15, L(4, 2) - 0.1, W_(4, 2, "Look") - 0.05, W_(4, 2, "There's") - 0.05, L(4, 3) - 0.1, W_(4, 3, "We", 1) - 0.05, W_(4, 3, "And") - 0.05, W_(4, 3, "I") - 0.1
gb = [W_(4, 1, "mountains") + 0.1, W_(4, 1, "lake") + 0.05, W_(4, 1, "forest") + 0.05]
SC[4] = [I(0, m4, "flat"), I(m4, tw, "growa", T=dict(b=gb), fx="wet"), I(tw, tp, "growt", d=max(2.0, lo - tw), fx="whip_r"), I(tp, bt, "roof", fx="punch"), I(bt, ls, "fly", i=1, f=48, fx="tape1"), I(ls, bh, "fly", i=2, f=46, fx="wet"), I(bh, ti, "fly", i=3, fx="drop"), I(ti, DUR[4], "tired", "gold", fx="punch")]
SND[4] = [(0.3, "whip"), (0, "M:L0"), (bor, "aww"), (gb[0] - 0.1, "rumble"), (gb[0], "M:L1"), (gb[1], "splash"), (gb[2], "pops"), (gb[2] + 0.3, "sparkle"), (lo, "M:L2"), (tp, "camera"), (tp + 0.35, "rip"), (ti, "M:CUT"), (ti + 0.2, "yawn")] + [(tw + 0.15 + (i + 0.5) * max(2.0, lo - tw) / 12.5, "place") for i in range(12)]


def ov4(img, t, scr, once):
    if t < m4:
        big(img, t, 0.35, "STEP 2: THE ISLAND", 960, 150, 105, WHITE, W_(4, 0, "My") - 0.05); a = W_(4, 0, "relaxing") - 0.1; chip(img, t, a, "RELAXING", 620, 160, LIME, 84); chip(img, t, bor, "BORING", 1300, 160, (170, 160, 150), 84); once(a, "pop"); once(bor, "stamp")
    elif t < tw:
        for i, (x, c, w) in enumerate(((420, (190, 170, 255), "MOUNTAINS"), (960, SKY, "LAKE"), (1500, LIME, "FOREST"))):
            chip(img, t, gb[i], w, x, 150, c, 76, check=True)
    elif t < tp:
        ask(img, t, tw + 0.05, "build a town out of cardboard boxes", lo, once, fast=True)
    elif t < bt:
        note(img, t, tp + 0.35, "TAPE!", 1480, 220, GOLD, 1120, 560, bt)
    else:
        for a, b, w, c in ((bt, ls, "BOX TOWN", WARM), (ls, bh, "LAKE SOUP", SKY), (bh, ti, "BIG HILL", LIME)):
            if a <= t < b:
                a += 0.5 if c is not SKY else 0.3; name_tag(img, t, a, w, 960, 190, 150); once(a, "stamp")
        if t > ti:
            chip(img, t, ti + 0.25, "NAMES BY ME", 960, 830, CREAM, 76); once(ti + 0.25, "pop")


OV[4] = ov4
# ---------------------------------------------------------------- 5 the drop
th, mw, dl, ju, um, k1, k2, k3 = L(5, 1) - 0.1, W_(5, 1, "It's") - 0.05, W_(5, 1, "It", 0) - 0.05, L(5, 2) - 0.1, W_(5, 2, "open") - 0.05, L(5, 3) - 0.1, L(5, 4) - 0.1, L(5, 5) - 0.1
e1, e2, e3 = L(5, 3, 1) - 0.1, L(5, 4, 1) - 0.1, L(5, 5, 1) - 0.25
SC[5] = [I(0, th, "fly", i=5, f=40), I(th, mw, "whale", cam="front", fx="wet"), I(mw, dl, "whale", fx="whip_l"), I(dl, ju, "whale", cam="deck", fx="punch"), I(ju, um - 0.02, "dive", fx="spin"), I(um - 0.02, k1, "dive", T=dict(b=um + 0.35), fx="none"), I(k1, k2, "lake", T=dict(b=e1), fx="drop"), I(k2, k3, "tree", T=dict(b=e2), fx="whip_r"), I(k3, DUR[5], "tree", T=dict(b=e3), again=1, fx="whip_r")]
SND[5] = [(th, "whale"), (th, "M:L2"), (mw + 0.2, "stamp"), (ju, "wind"), (ju, "M:PAD"), (ju + 0.1, "yay"), (um + 0.35, "umbrella"), (um + 0.35, "M:L2"), (k1, "slidewh"), (e1, "splash"), (e1, "M:CUT"), (e1 + 0.8, "blub"), (k2, "M:L1"), (k2 + 0.6, "slidewh"), (e2, "crunch"), (e2, "M:CUT"), (e3, "crunch"), (e3 + 0.5, "aww")]


def ov5(img, t, scr, once):
    if t < th:
        a = W_(5, 0, "I") - 0.1
        big(img, t, 0.4, "HOW DO YOU GET THERE?", 960, 150, 90, WHITE, a); once(0.4, "whip"); ask(img, t, a, "something special. surprise me", th, once, fast=True)
    elif t < mw:
        chip(img, t, W_(5, 1, "thirty") - 0.1, "30 PLAYERS", 960, 150, GOLD, 88); once(W_(5, 1, "thirty") - 0.1, "pop")
    elif t < dl:
        big(img, t, mw + 0.2, "THE MAIL WHALE", 960, 160, 120, GOLD)
    elif um + 0.35 < t < k1:
        a = W_(5, 2, "feels") - 0.1; chip(img, t, a, "FEELS SO GOOD", 960, 140, LIME, 82, t1=k1); once(a, "pop")
    for i, (a, b, e, w) in enumerate(((k1, k2, e1, "SPLASH"), (k2, k3, e2, "TREE"), (k3, 99, e3, "SAME TREE"))):
        if a <= t < b:
            chip(img, t, a + 0.1, f"TRY {i + 1}", 230, 120, (GOLD, WARM, RED)[i], 84); once(a + 0.1, "pop"); big(img, t, e + 0.12, w, 1300 if i else 960, 190, 140, WHITE, b)


OV[5] = ov5
# ---------------------------------------------------------------- 6 loot
lt, q1, f1, q2, f2, q3, f3, q4, ru, hit, bl, nw = W_(6, 0, "surprise") - 0.05, L(6, 1) - 0.1, W_(6, 1, "very") - 0.05, L(6, 2) - 0.1, W_(6, 2, "nobody") - 0.1, L(6, 3) - 0.1, W_(6, 3, "maximum") - 0.1, L(6, 4) - 0.1, W_(6, 4, "rubber") - 0.1, L(6, 4, 1) + 0.45, L(6, 5) - 0.1, L(6, 6) - 0.1
h4 = L(6, 4, 1) + 0.02
SC[6] = [I(0, q1, "open", T=dict(b=lt)), Q(q1, f1, "weapon", k="tape", col="warm", fx="punch"), I(f1, q2, "tapefire", T=dict(b=f1 + 0.15), fx="whip_l"), Q(q2, f2, "weapon", k="bubble", col="blue", fx="spin"), I(f2, q3, "bubfire", T=dict(b=f2 + 0.7), fx="whip_r"), Q(q3, f3, "weapon", k="confetti", col="violet", fx="drop"), I(f3, q4, "confire", T=dict(b=f3 + 0.5), slow=(f3 + 0.62, f3 + 1.3, 0.4), fx="slice"),
         Q(q4, h4, "weapon", k="chicken", col="pink", fx="tape1"), I(h4, bl, "bonk", T=dict(b=hit), slow=(hit + 0.03, hit + 0.45, 0.25), fx="whip_l"), Q(bl, W_(6, 5, "So") - 0.05, "balance", col="gray", fx="punch"), I(W_(6, 5, "So") - 0.05, nw, "duel", "day", cam="g", g2="chicken", dry=1, fx="whip_r"), Q(nw, DUR[6], "balance", col="mint", fx="spin")]
SND[6] = [(0.3, "whip"), (lt - 1.0, "riser"), (lt, "reveal"), (lt, "M:L2"), (q1, "stamp"), (q2, "stamp"), (q3, "stamp"), (ru, "reveal"), (ru, "M:L2"), (q4, "M:CUT"), (q4, "drum_roll"), (ru + 0.25, "chicken"), (f2 + 0.12, "blow"), (f2 + 0.7, "bubble"), (f2 + 1.6, "whimper"), (f3 + 0.5, "cannon"), (f3 + 0.5, "party"), (f3 + 0.6, "party"), (hit, "chicken"), (hit, "bonk"), (hit, "boom"), (hit + 0.9, "sparkle"), (bl, "M:L0"), (nw, "M:L1")] + [(f1 + 0.15 + i * 0.22, "tape") for i in range(7)]


def ov6(img, t, scr, once):
    if t < q1:
        big(img, t, 0.35, "STEP 3: LOOT", 960, 140, 110, WHITE, lt - 0.1)
    rarity(img, t, q1 + 0.12, "TAPE BLASTER", "COMMON", (200, 190, 176), (("SPEED", 0.95), ("STICKY", 1.0), ("AIM", 0.7)), f1); rarity(img, t, q2 + 0.12, "BUBBLE LAUNCHER", "RARE", SKY, (("SPEED", 0.2), ("CATCH", 1.0), ("SOAP", 0.85)), f2); rarity(img, t, q3 + 0.12, "CONFETTI CANNON", "EPIC", (176, 110, 255), (("AIM", 0.0), ("PARTY", 1.0), ("MESS", 0.95)), f3)
    if q4 < t < ru:
        big(img, t, q4 + 0.3, "LEGENDARY?", 1370, 480, 100, GOLD, ru)
    rarity(img, t, ru, "RUBBER CHICKEN", "LEGENDARY", GOLD, (("SPEED", 0.8), ("SQUEAK", 1.0), ("DAMAGE", 1.2)), h4)
    if hit < t < bl:
        flash(img, t, hit, 0.18); big(img, t, hit + 0.12, "BONK!", 520, 220, 210, GOLD, bl)
    if t >= bl:
        a = W_(6, 5, "million") - 0.5; n_ = int(1000000 * ease((t - a) / 0.6)) if t < nw else 1000000 - int(100000 * ease((t - W_(6, 6, "nine") + 0.1) / 0.8)); im = hud_box(img, 0, 0, 1000, 250); d = ImageDraw.Draw(im); d.text((500, 62), "DAMAGE", font=font(60, "t"), fill=(226, 196, 160), anchor="mm"); d.text((500, 162), f"{n_:,}", font=font(150, "t"), fill=(255, 96, 80) if t < nw else LIME, anchor="mm")
        if t > a - 0.1:
            paste_c(img, im, 960, 200, ease_back((t - a + 0.1) / 0.3)); once(a, "counter")
        if t > nw:
            p = W_(6, 6, "Perfect") - 0.1; chip(img, t, p, "VERY FAIR", 1480, 440, LIME, 84, check=True); once(p, "success"); once(W_(6, 6, "nine"), "counter")
        elif t > W_(6, 5, "So"):
            chip(img, t, W_(6, 5, "Claude") - 0.1, "CLAUDE, BALANCE IT", 1400, 440, CREAM, 62, icon=True, t1=nw); once(W_(6, 5, "Claude") - 0.1, "ui_pop")


OV[6] = ov6
# ---------------------------------------------------------------- 7 building
p7 = [W_(7, 1, "wall") - 0.08, W_(7, 1, "ramp") - 0.08, W_(7, 1, "floor") - 0.08]; cd, b7, t7, f7, u7, h7 = W_(7, 0, "And") - 0.05, L(7, 1) - 0.12, L(7, 2) - 0.1, L(7, 2, 1) + 0.05, L(7, 3) - 0.1, L(7, 4) - 0.35
SC[7] = [V(0, cd, (13, "miss"), 0.4), I(cd, b7, "roof", "gold", fx="punch"), I(b7, t7, "build", T=dict(b=p7), fx="tape1"), I(t7, u7, "wob", T=dict(b=f7), fx="drop"), I(u7, h7, "up", p0=0.1, fx="whip_r"), I(h7, DUR[7], "high", fx="zoomin")]
SND[7] = [(x, "stamp") for x in p7] + [(x, "place") for x in p7] + [(0.3, "whip"), (t7, "M:L1"), (f7 - 0.9, "creak"), (f7, "M:CUT"), (f7 + 0.1, "slidewh"), (f7 + 0.75, "crash"), (f7 + 1.0, "crunch"), (f7 + 1.5, "aww"), (u7, "M:L2"), (h7, "M:PAD"), (h7 + 0.1, "wind"), (h7 + 0.7, "whimper")] + [(W_(7, 1, "Click", k), "click2") for k in range(3)] + [(u7 + 0.5 + i * 0.31, "place") for i in range(int((h7 - u7 - 0.5) / 0.31))]


def ov7(img, t, scr, once):
    if t < b7:
        big(img, t, 0.4, "STEP 4: BUILDING", 960, 150, 105, WHITE, cd); a = W_(7, 0, "cardboard") - 0.1; chip(img, t, a, "CARDBOARD, OF COURSE", 960, 150, WARM, 76); once(a, "pop")
    elif t < t7:
        for i, (w, x) in enumerate((("WALL", 480), ("RAMP", 960), ("FLOOR", 1440))):
            chip(img, t, p7[i], w, x, 140, (GOLD, SKY, LIME)[i], 88, check=True)
    elif t < u7:
        a = W_(7, 2, "amazing") - 0.1; big(img, t, a, "AMAZING", 960, 160, 140, GOLD, f7); once(a, "sparkle"); big(img, t, f7 + 0.95, "2 SECONDS", 960, 180, 130, (255, 96, 80), u7)
    elif t < h7:
        chip(img, t, W_(7, 3, "Claude") - 0.1, "PHYSICS: FIXED", 960, 140, CREAM, 72, icon=True, t1=W_(7, 3, "And") + 0.2); once(W_(7, 3, "Claude") - 0.1, "ui_pop"); m = int(4 + (t - u7) * 9)
        if t > W_(7, 3, "And") + 0.2:
            im = hud_box(img, 0, 0, 420, 130); ImageDraw.Draw(im).text((210, 67), f"{m} m", font=font(96, "t"), fill=GOLD, anchor="mm"); paste_c(img, im, 1650, 110)
    else:
        chip(img, t, W_(7, 4, "too") - 0.1, "TOO HIGH", 960, 140, RED, 96); once(W_(7, 4, "too") - 0.1, "stamp")


OV[7] = ov7
# ---------------------------------------------------------------- 8 the rain
ns, r1, cw, s8, f8, y8, sh, bb = W_(8, 0, "It's") - 0.05, L(8, 1) - 0.1, W_(8, 1, "And") - 0.05, L(8, 2) - 0.1, W_(8, 2, "Towers") - 0.08, W_(8, 2, "And") - 0.05, L(8, 3) - 0.1, L(8, 4) - 0.1
SC[8] = [I(0, ns, "gclose", "drama"), I(ns, r1, "front", "drama", fx="wet"), I(r1, cw, "ring", "drama", fx="whip_l"), V(cw, s8, (1, "melt"), 0.1), I(s8, f8, "sag", "drama", fx="drop"), I(f8, y8, "melt", "drama", b=0.15, fx="punch"), I(y8, sh, "soggy", "drama", fx="wet"), I(sh, bb, "ship", "drama", T=dict(b=[W_(8, 3, "box") - 0.1, W_(8, 3, "shipped") + 0.1]), fx="tape1"), I(bb, DUR[8], "bye", "gold", fx="whip_r")]
SC[8][0] = I(0, ns, "believe", "drama", act="cower")
SND[8] = [(0.1, "thunder"), (0, "M:TENSE"), (ns, "thunder"), (r1, "riser"), (s8, "soggy"), (f8 + 0.4, "soggy"), (f8 + 0.95, "crash"), (y8 + 0.4, "whimper"), (sh + 0.4, "boing"), (W_(8, 3, "box") + 0.05, "rip"), (W_(8, 3, "box") + 0.25, "stamp"), (W_(8, 3, "shipped") + 0.1, "umbrella"), (bb, "M:SOFT"), (bb + 0.2, "whale")]


def ov8(img, t, scr, once):
    if t < ns:
        big(img, t, 0.35, "THE SCARY PART", 960, 150, 115, (255, 96, 80), W_(8, 0, "In")); chip(img, t, W_(8, 0, "magic") - 0.1, "NO MAGIC STORM", 960, 100, VIO, 84); once(W_(8, 0, "magic") - 0.1, "pop")
    elif t < r1:
        big(img, t, W_(8, 0, "rain") - 0.1, "JUST RAIN.", 960, 170, 150, SKY); once(W_(8, 0, "rain") - 0.1, "boom")
    elif t < cw:
        u = (t - r1) / (cw - r1); im = hud_box(img, 0, 0, 640, 130); ImageDraw.Draw(im).text((320, 67), f"RAIN IN 0:{int(12 - 11 * u):02d}", font=font(76, "t"), fill=SKY, anchor="mm"); paste_c(img, im, 960, 120)
    elif s8 < t < sh:
        for a, b, w in ((s8, f8, "SOFT"), (f8, y8, "FALLING"), (y8, sh, "SOGGY")):
            if a <= t < b:
                big(img, t, a + 0.3, w, 960 if w != "SOGGY" else 420, 170 if w != "SOGGY" else 330, 140, WHITE); once(a + 0.3, "stamp")
        if t > y8:
            d = ImageDraw.Draw(img); u = ease((t - y8 - 0.3) / 1.2); d.rounded_rectangle([1240, 700, 1800, 760], 18, fill=WHITE); d.rounded_rectangle([1250, 710, 1790, 750], 12, fill=(28, 40, 60)); d.rounded_rectangle([1250, 710, 1250 + max(30, 540 * u), 750], 12, fill=SKY); d.text((1520, 670), f"SOGGY {int(100 * u)}%", font=font(50, "t"), fill=WHITE, anchor="mm", stroke_width=6, stroke_fill=INK)
    elif sh < t < bb:
        a = W_(8, 3, "shipped") + 0.15; big(img, t, a, "RETURN TO SENDER", 960, 170, 100, RED); once(a, "stamp")
    elif t > bb:
        big(img, t, bb + 0.2, "BYE BYE, BUNNY", 960, 170, 110, WHITE)


OV[8] = ov8
# ---------------------------------------------------------------- 9 Gerald
ev, sg9, ti9, g9, un, fr9, ju9, sm9, fx9, sd9, bk = W_(9, 0, "Every") - 0.05, W_(9, 0, "Single") - 0.05, W_(9, 0, "Time") - 0.05, L(9, 1) - 0.1, L(9, 2) - 0.1, W_(9, 2, "Frogs") - 0.05, W_(9, 2, "Everybody") - 0.05, W_(9, 2, "Smiling") - 0.1, L(9, 3) - 0.1, L(9, 4) - 0.1, L(9, 5) - 0.1; sam = W_(9, 0, "And") - 0.05; hat = W_(9, 4, "hat") - 0.05
SC[9] = [V(0, sam, (5, "whale", 2), 0.1), I(sam, ev, "podium", i=0, fx="tape1"), I(ev, sg9, "podium", i=1, act="wave", fx="whip_l"), I(sg9, ti9, "podium", i=2, act="flex", fx="whip_l"), I(ti9, g9, "podium", "gold", i=0, act="hips", fx="whip_l"), I(g9, un, "gclose", fx="punch"), V(un, fr9, (8, "ring"), 0.3), I(fr9, ju9, "stand", "drama", fx="wet"), I(ju9, sm9, "stand", "drama", fx="punch"), I(sm9, fx9, "stand", "drama", close=1, fx="punch"), I(fx9, sd9, "hurt", "drama", T=dict(b=W_(9, 3, "bad") - 0.1), fx="slice"), I(sd9, bk, "gsad", T=dict(b=hat), fx="whip_r"), I(bk, DUR[9], "gsad", "gold", on=1, act="hips", fx="punch")]
SND[9] = [(sam, "fanfare"), (ev, "camera"), (sg9, "camera"), (ti9, "camera"), (g9, "M:CUT"), (g9 + 0.1, "stamp"), (g9 + 0.5, "ribbit"), (un, "M:SOFT"), (fr9, "rainfx"), (fr9, "ribbit"), (sm9, "M:CUT"), (sm9 + 0.1, "ribbit"), (fx9, "M:L1"), (W_(9, 3, "bad") - 0.1, "ouch"), (W_(9, 3, "Even") + 0.1, "whimper"), (sd9, "M:SOFT"), (sd9 + 0.2, "aww"), (hat, "sparkle"), (hat, "pop"), (bk, "M:L2"), (bk + 0.1, "party"), (bk + 0.5, "coin"), (bk + 0.9, "coin"), (bk + 1.3, "coin")]


def ov9(img, t, scr, once):
    for i, a, b in ((1, sam, ev), (2, ev, sg9), (3, sg9, ti9), (4, ti9, g9)):
        if a <= t < b:
            chip(img, t, a + 0.06, f"MATCH {i}", 300, 130, GOLD, 80); chip(img, t, a + 0.16, "WINNER: GERALD", 1330, 130, LIME, 72); once(a + 0.1, "pop")
    if g9 < t < un:
        big(img, t, W_(9, 1, "Gerald") - 0.02, "GERALD", 420, 330, 150, LIME, un); chip(img, t, W_(9, 1, "frog") - 0.1, "THE FROG", 420, 480, WHITE, 70, t1=un)
    if fr9 < t < ju9:
        chip(img, t, W_(9, 2, "love") - 0.1, "FROGS LOVE RAIN", 960, 140, LIME, 88); once(W_(9, 2, "love") - 0.1, "stamp")
    if sm9 + 0.3 < t < fx9:
        img = zoom(img, 1 + 0.08 * ease((t - sm9 - 0.3) / 1.2), 960, 420)
    if fx9 < t < sd9:
        ask(img, t, fx9 + 0.05, "rain hurts frogs too", W_(9, 3, "bad") + 0.1, once, fast=True); chip(img, t, W_(9, 3, "Even") - 0.1, "EVEN FROGS", 960, 140, SKY, 84); once(W_(9, 3, "Even") - 0.1, "pop")
    if hat + 0.15 < t < bk:
        note(img, t, hat + 0.15, "TINY HAT", 1500, 250, GOLD, 1080, 300, bk)
    if t > bk:
        a = W_(9, 5, "bank") - 0.35; big(img, t, a, "BANK OF GERALD", 960, 150, 105, GOLD); once(a, "boom")
    return img


OV[9] = ov9
# ---------------------------------------------------------------- 10 bugs
b3, u3, b2, in5, b1, hit1, gb1, gd = L(10, 1) - 0.1, W_(10, 1, "up") - 0.05, L(10, 2) - 0.1, W_(10, 2, "In", 1) - 0.08, L(10, 3) - 0.1, L(10, 3, 1) + 0.25, L(10, 4) - 0.1, W_(10, 4, "It") - 0.05
SC[10] = [V(0, W_(10, 0, "Here") - 0.05, (6, "bonk"), 0.3), V(W_(10, 0, "Here") - 0.05, b3, (7, "wob"), 1.2), I(b3, b2, "umbup", T=dict(b=u3), fx="drop"), I(b2, in5, "stuck", fx="whip_l"), I(in5, b1, "stuck", "gold", f="joy", fx="punch"), I(b1, gb1, "wfall", T=dict(b=hit1), slow=(hit1 + 0.1, hit1 + 0.9, 0.35), fx="slice"), I(gb1, DUR[10], "after", fx="punch")]
SND[10] = [(0.2, "glitch"), (W_(10, 0, "Here"), "glitch"), (b3, "stamp"), (u3, "umbrella"), (u3 + 0.1, "slideup"), (W_(10, 1, "Not"), "error"), (b2, "stamp"), (in5, "fanfare"), (in5 + 0.3, "cheer"), (b1, "stamp"), (b1, "M:CUT"), (b1 + 0.3, "whale"), (hit1 - 1.0, "slidewh"), (hit1, "crash"), (hit1, "boom"), (hit1 + 0.1, "rumble"), (hit1 + 0.7, "crunch"), (gb1, "M:SOFT"), (gb1 + 0.3, "whale")] + [(b2 + 0.3 + i * 0.35, "place") for i in range(int((in5 - b2 - 0.3) / 0.35))]


def ov10(img, t, scr, once):
    if t < b3:
        img = glitch(img, 0.35 + 0.3 * math.sin(t * 9), int(t * 12)); big(img, t, 0.35, "TOP 3 BUGS", 960, 480, 170, WHITE); once(0.35, "boom")
    elif t < b2:
        rank(img, t, b3, 3, "UMBRELLA GOES UP", SKY, b2)
    elif t < b1:
        rank(img, t, b2, 2, "BEAR IN A BOX", WARM, in5)
        if t > in5:
            big(img, t, in5 + 0.1, "5TH PLACE!", 960, 170, 150, GOLD); confetti2d(img, t - in5)
    elif t < gb1:
        rank(img, t, b1, 1, "WHALE WANTS TO PLAY", GOLD, hit1); flash(img, t, hit1, 0.2)
    else:
        a = gb1 + 0.25; big(img, t, a, "BOX TOWN", 960, 150, 120, WHITE); chip(img, t, W_(10, 4, "good") - 0.1, "IT WAS A GOOD TOWN", 960, 290, (200, 190, 176), 60); once(a, "aww")
    return img


def confetti2d(img, u):
    d = ImageDraw.Draw(img); g = random.Random(3)
    for i in range(90):
        x, v, s = g.uniform(0, W), g.uniform(380, 900), g.uniform(12, 26); y = -60 + v * u - g.uniform(0, 500); a = u * 6 + i
        if -40 < y < H:
            d.polygon([(x + s * math.cos(a), y + s * 0.6 * math.sin(a)), (x + s * 0.5 * math.cos(a + 1.6), y + s * 0.6 * math.sin(a + 1.6)), (x - s * math.cos(a), y - s * 0.6 * math.sin(a)), (x + s * 0.5 * math.cos(a - 1.6), y + s * 0.6 * math.sin(a - 1.6))], fill=TCOL[i % 6])


OV[10] = ov10
# ---------------------------------------------------------------- 11 modes
m1, m2, m3, sw = L(11, 1) - 0.1, L(11, 2) - 0.1, L(11, 3) - 0.1, W_(11, 3, "or") - 0.05
SC[11] = [I(0, m1, "fly", i=4, f=46), I(m1, m2, "up", "gold", p0=5.0, fx="drop"), I(m2, m3, "nob", fx="whip_l"), I(m3, DUR[11], "water", fx="wet")]
SND[11] = [(0.3, "whip"), (m1, "stamp"), (m2, "stamp"), (m2 + 0.2, "tape"), (m2 + 0.6, "tape"), (m2 + 1.1, "tape"), (W_(11, 2, "me"), "aww"), (m3, "bigsplash"), (m3, "M:L2"), (sw + 0.2, "splash"), (sw + 0.9, "blub")] + [(m1 + 0.4 + i * 0.31, "place") for i in range(5)]


def ov11(img, t, scr, once):
    if t < m1:
        big(img, t, 0.35, "3 GAME MODES", 960, 160, 130, WHITE)
    for i, (a, b, w, c, s) in enumerate(((m1, m2, "BUILD", GOLD, "THE CLASSIC"), (m2, m3, "NO BUILD", WARM, "FOR ME"), (m3, 99, "FLOOR IS WATER", SKY, "MY FAVOURITE"))):
        if a <= t < b:
            chip(img, t, a + 0.1, f"MODE {i + 1}", 250, 120, c, 76); big(img, t, a + 0.25, w, 1080, 130, 110, WHITE, b); q = (W_(11, 1, "classic"), W_(11, 2, "me"), a + 1.3)[i]; chip(img, t, q - 0.1, s, 1080, 260, c, 56, t1=b); once(q - 0.1, "pop")


OV[11] = ov11
# ---------------------------------------------------------------- 12 creative
c1, bo, c2, oh, c3, ds, c4 = L(12, 1) - 0.1, W_(12, 1, "boom") - 0.1, L(12, 2) - 0.1, W_(12, 2, "Oh") - 0.35, L(12, 3) - 0.1, W_(12, 3, "disco") + 0.05, L(12, 4) - 0.1; nt = W_(12, 3, "night") - 0.05
SC[12] = [I(0, c1, "plain", act="wave"), I(c1, c2, "robot", T=dict(b=bo), fx="punch"), I(c2, oh, "robot", b=-9, fx="whip_r"), I(oh, c3, "robot", b=-9, dance=1, fx="spin"), V(c3, nt, (12, "robot", 2), 0.6), I(nt, ds, "robot", "night", b=-9, dance=1, fx="none"), I(ds, c4, "robot", "night", b=-9, dance=1, disco=1, fx="punch"), I(c4, DUR[12], "robot", "night", b=-9, dance=1, disco=1, fx="spin")]
SND[12] = [(bo - 0.9, "riser"), (bo, "boom"), (bo, "M:L2"), (c2, "M:L1"), (oh, "reveal"), (oh, "M:L2"), (c3, "M:L1"), (nt, "switch"), (nt, "M:PAD"), (ds, "switch"), (ds, "boom"), (ds, "M:DISCO"), (ds + 0.2, "cheer"), (c4 + 0.2, "yay")] + [(bo + x + 0.05, "stamp") for x in (0, 0.12, 0.3, 0.5, 0.6, 0.78)]


def ov12(img, t, scr, once):
    if t < c1:
        big(img, t, 0.35, "CREATIVE MODE", 960, 150, 115, WHITE, W_(12, 0, "You") - 0.05); a = W_(12, 0, "You") - 0.05; chip(img, t, a, "TYPE IT", 640, 150, CREAM, 84, icon=True); b = W_(12, 0, "and", 1) - 0.05; chip(img, t, b, "GET IT", 1300, 150, LIME, 84, check=True); once(a, "pop"); once(b, "pop")
    ask(img, t, c1 + 0.1, "a giant robot made of boxes", bo + 0.1, once); ask(img, t, c2 + 0.1, "teach him how to dance", oh, once); ask(img, t, c3 + 0.05, "make it night, and turn on the disco!", ds, once)
    if bo + 1.2 < t < c2:
        big(img, t, bo + 1.2, "GIANT ROBOT!", 960, 140, 120, GOLD, c2)
    if t > c4:
        a = W_(12, 4, "party") - 0.35; chip(img, t, W_(12, 4, "battle") - 0.2, "NOT A BATTLE", 960, 130, (170, 160, 190), 76, t1=a); big(img, t, a, "PARTY!", 960, 170, 190, GOLD); once(a, "party")
    if ds <= t:
        flash(img, t, ds, 0.2)


OV[12] = ov12
# ---------------------------------------------------------------- 13 the final match
iw, ld, op, bd, od, tn, tb, ms, t3, t2, oc, gr, ck, cf, tr, x3, x2, x1, bw, bd2 = W_(13, 0, "And") - 0.05, L(13, 1) - 0.12, W_(13, 1, "I", 1) - 0.05, W_(13, 1, "Tape") - 0.05, W_(13, 1, "One") - 0.05, L(13, 2) - 0.1, L(13, 3) - 0.1, W_(13, 3, "miss") - 0.3, L(13, 4) - 0.1, W_(13, 4, "Two") - 0.02, W_(13, 4, "And") - 0.05, W_(13, 4, "Gerald") - 0.1, L(13, 5) - 0.1, L(13, 6) - 0.1, W_(13, 6, "and") - 0.05, L(13, 7) - 0.1, W_(13, 7, "Two") - 0.05, W_(13, 7, "One") - 0.05, L(13, 8) - 0.1, W_(13, 8, "Biscuit", 1) - 0.1
bz = x1 + 0.42
SC[13] = [I(0, iw, "whale", "gold", cam="front"), I(iw, ld, "whale", "gold", cam="deck", fx="punch"), I(ld, op, "land", b=max(0.6, op - ld - 0.35), fx="wet"), I(op, bd, "open", T=dict(b=(op + bd) / 2 + 0.1), fx="whip_l"), I(bd, tn, "snipe", T=dict(b=od), fx="punch"), I(tn, tb, "run", "drama", fx="wet"), I(tb, t3, "miss", "drama", fx="drop"), I(t3, oc, "three", "drama", T=dict(b=t2), slow=(t2 + 0.05, t2 + 0.4, 0.4), fx="whip_r"), I(oc, gr, "duel", "drama", cam="b", fb="shock", hat=1, R0=9, R1=8.5, fx="punch"), I(gr, ck, "duel", "drama", cam="g", hat=1, R0=8.5, R1=8, fx="whip_l"), I(ck, cf, "duel", "drama", cam="g", g2="chicken", hat=1, R0=8, R1=8, fx="punch"), I(cf, tr, "duel", "drama", cam="b", g1="confetti", hat=1, R0=8, R1=7.5, fx="whip_r"), I(tr, x3, "duel", "drama", cam="f", g1="confetti", g2="chicken", hat=1, R0=7.5, R1=7, fx="spin"),
          I(x3, x2, "duel", "drama", cam="b", g1="confetti", hat=1, R0=7, R1=6.5, fx="punch"), I(x2, x1, "duel", "drama", cam="g", g2="chicken", hat=1, R0=6.5, R1=6, fx="punch"), I(x1, bw, "blast", "drama", T=dict(b=bz), slow=(bz + 0.1, bz + 1.0, 0.3), fx="punch"), I(bw, bd2, "win", w=1, fx="wet"), I(bd2, DUR[13], "win", "gold", act="dance", w=1, fx="spin")]
SND[13] = [(0, "whale"), (0, "M:PAD"), (ld, "M:L2"), (ld, "umbrella"), ((op + bd) / 2 + 0.1, "reveal"), (od + 0.35, "crunch"), (od, "success"), (tn, "thunder"), (tn, "M:TENSE"), (tb, "M:L2"), (t2, "bonk"), (t2, "chicken"), (t2 + 0.9, "splash"), (oc, "M:CUT"), (gr, "stamp"), (gr + 0.3, "ribbit"), (ck, "reveal"), (ck + 0.5, "chicken"), (cf, "M:TENSE"), (tr, "ui_pop"), (x3, "M:CUT"), (x3, "beep"), (x2, "beep"), (x1, "go"), (x3 - 0.2, "riser"), (bz, "cannon"), (bz, "boom"), (bz + 0.02, "party"), (bz + 0.1, "cheer"), (bw, "goal"), (bw, "M:L2"), (bw + 0.3, "woof"), (bd2, "fanfare")] + [(bd + 0.1 + i * 0.14, "tape") for i in range(6)] + [(tb + 0.4 + i * 0.3, "tape") for i in range(int((t3 - tb - 0.4) / 0.3))] + [(x, "heart") for x in (oc, gr + 0.9, cf + 0.6)]


def ov13(img, t, scr, once):
    cnt = [(0, 30), (od, 29), (tn, 20), (tb, 10), (t3, 3), (t2 + 0.05, 2)]; a, n_ = [c for c in cnt if c[0] <= t][-1]
    if t < bz:
        if not x3 <= t:
            left(img, t, n_, a if a else -9)
        for c in cnt[1:]:
            once(c[0], "pop")
    if t < iw:
        big(img, t, 0.4, "THE REAL TEST", 760, 170, 110, WHITE, iw)
    elif t < ld:
        a = W_(13, 0, "one", 0) - 0.1; chip(img, t, a, "JUST ONE WIN", 700, 120, GOLD, 80); once(a, "pop")
    elif bd <= t < tn:
        chip(img, t, bd + 0.05, "TAPE BLASTER!", 700, 120, (244, 226, 178), 76, t1=od); chip(img, t, od + 0.3, "ONE DOWN!", 700, 120, LIME, 84)
    elif tn <= t < tb:
        chip(img, t, W_(13, 2, "run") - 0.1, "RUN!", 700, 120, RED, 100)
    elif tb <= t < t3:
        for i in range(5):
            a = ms + i * 0.32; b = ((420, 300), (1350, 330), (760, 200), (1500, 560), (420, 620))[i]
            if a < t:
                chip(img, t, a, "MISS", *b, (RED, WARM)[i % 2], 64); once(a, "error" if i == 0 else "pop")
    elif gr <= t < ck:
        big(img, t, gr + 0.05, "GERALD", 460, 230, 140, LIME)
    elif ck <= t < cf:
        flash(img, t, ck, 0.15); a = W_(13, 5, "chicken") - 0.1; big(img, t, a, "OH NO.", 420, 250, 150, GOLD); once(a, "stamp")
    elif tr <= t < x3:
        chip(img, t, W_(13, 6, "terrible") - 0.1, "TERRIBLE IDEA", 700, 120, RED, 84); once(W_(13, 6, "terrible") - 0.1, "pop")
    for a, b, w in ((x3, x2, "3"), (x2, x1, "2"), (x1, bz, "1")):
        if a <= t < b:
            u = t - a; paste_c(img, text_img(w, 560, GOLD if w != "1" else (255, 96, 80)), 960, 470, 1.7 - 0.7 * ease(u / 0.16), min(1, u / 0.06))
    flash(img, t, bz, 0.3)
    if t > bw:
        a = bw + 0.15; big(img, t, a, "BISCUIT WINS!", 960, 180, 170, GOLD, bd2); confetti2d(img, t - bw)
        if t >= bd2:
            big(img, t, bd2 + 0.1, "THE LAST ONE DRY", 960, 160, 125, SKY); confetti2d(img, t - bd2 + 0.3)
    return img


OV[13] = ov13
# ---------------------------------------------------------------- 14 verdict
nw14, hu, d1, d2, d3, pt, now = W_(14, 0, "No") - 0.08, W_(14, 0, "Fortnite", 1) - 0.1, L(14, 1) - 0.1, W_(14, 1, "one", 1) - 0.05, W_(14, 1, "and") - 0.05, L(14, 2) - 0.1, W_(14, 2, "And") - 0.05; ptt = W_(14, 2, "potato") - 0.35
SC[14] = [I(0, nw14, "believe", "gold", act="think"), I(nw14, d1, "tired", fx="punch"), I(d1, d2, "trio", n=1, fx="tape1"), I(d2, d3, "trio", n=2, fx="punch"), I(d3, pt, "trio", n=3, fx="punch"), I(pt, ptt, "robot", "gold", b=-9, fx="whip_l"), V(ptt, now, (3, "potato"), 0.4), I(now, DUR[14], "fly", "gold", i=0, w=1, fx="wet")]
SND[14] = [(0, "M:SOFT"), (nw14, "error"), (d1, "M:L1"), (d1 + 0.3, "woof"), (d2 + 0.2, "whale"), (d3 + 0.3, "ribbit"), (ptt, "boing"), (now - 0.9, "riser"), (now, "reveal"), (now, "M:L2")]


def ov14(img, t, scr, once):
    if t < nw14:
        big(img, t, 0.4, "BETTER THAN FORTNITE?", 960, 84, 84, WHITE); once(0.4, "whip")
    elif t < d1:
        big(img, t, nw14 + 0.05, "NO WAY!", 960, 105, 140, (255, 96, 80), hu + 0.3); a = W_(14, 0, "huge") - 0.1; b = W_(14, 0, "many") - 0.1; chip(img, t, a, "HUGE TEAM", 620, 150, SKY, 78); chip(img, t, b, "MANY YEARS", 1300, 150, WARM, 78); once(a, "pop"); once(b, "pop")
    elif t < pt:
        for i, (a, w, c) in enumerate(((d1, "1 DOG", GOLD), (d2, "1 WHALE", SKY), (d3, "1 FROG + HAT", LIME))):
            chip(img, t, a + 0.2, w, (380, 900, 1500)[i], 130, c, 74, check=True); once(a + 0.2, "pop")
    elif ptt <= t < now:
        chip(img, t, ptt + 0.1, "DAY ONE", 300, 130, CREAM, 80)
    elif t >= now:
        chip(img, t, now + 0.15, "NOW", 250, 130, GOLD, 92); a = now + 0.7; big(img, t, a, "LAST ONE DRY", 960, 250, 190, GOLD); once(a, "boom")


OV[14] = ov14
# ---------------------------------------------------------------- 15 outro
cm, l15, cb, by = W_(15, 0, "Write") - 0.1, L(15, 1) - 0.1, W_(15, 1, "and", 1) - 0.05, L(15, 2) - 0.1
SC[15] = [I(0, cm, "crowd"), V(cm, l15, (14, "fly"), 0.0, 0.6), I(l15, cb, "fly", "gold", i=7, w=1), I(cb, by, "believe", act="cheer", fx="punch"), I(by, DUR[15], "crowd", "gold", bye=1, w=1, conf=1, fx="tape1")]
SND[15] = [(0.3, "whip"), (cb + 0.2, "woof"), (by, "M:L2"), (by, "party"), (by + 0.3, "whale"), (W_(15, 2, "Good") - 0.3, "ribbit"), (L(15, 2, 1) + 0.3, "cheer")]


def ov15(img, t, scr, once):
    if t < cm:
        big(img, t, 0.4, "NEXT WEAPON?", 960, 150, 130, GOLD)
    elif t < l15:
        img = blur(img, 8, 2, 0.35)
        for i, (nm, tx) in enumerate((("Mia", "a giant spoon!"), ("Leo", "soap rocket"), ("Sam", "sleepy banana"), ("Zoe", "angry duck launcher"))):
            a = cm + 0.15 + i * 0.4; comment(img, t, a, nm, tx, 960, 200 + i * 160); once(a, "ui_pop")
    elif t < cb:
        img = blur(img, 8, 2, 0.35); goal(img, t, l15 + 0.05, W_(15, 1, "Five") + 0.3, once)
        for i, (w, x, c) in enumerate((("like", 640, SKY), ("subscribe", 1240, RED))):
            a = W_(15, 1, w) - 0.05; chip(img, t, a, w.upper(), x, 150, c, 80, check=True); once(a, "coin")
    elif t < by:
        chip(img, t, cb + 0.2, "BISCUIT COMES BACK", 960, 830, GOLD, 80)
    else:
        big(img, t, by + 0.15, "BYE!", 960, 170, 190, GOLD, L(15, 2, 1) + 0.6); a = L(15, 2, 1) + 0.7; big(img, t, a, "PART 2 = 500 LIKES", 960, 160, 110, WHITE); once(a, "pop")
    return img


OV[15] = ov15
