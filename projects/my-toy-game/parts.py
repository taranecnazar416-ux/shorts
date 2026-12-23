# Shots (SC), sounds (SND) and overlays (OV) of every part. Executed inside make_video.py
def r(t0, t1, world, shot, look="day", T=None, **p):
    """Shot of a world. T = parameters given as part time (converted to shot time)."""
    for k, v in (T or {}).items():
        p[k] = [x - t0 for x in v] if isinstance(v, (list, tuple)) else v - t0
    return R(t0, t1, world, shot, look, p)


def D_(n):
    return DUR[n]


ALL1 = [1, 1, 1, 1, 1]
# ---------------------------------------------------------------- 1 cold open
n = 1; bad = W_(1, 0, "very") - 0.1; go = L(1, 1) + 0.15; mp = L(1, 2) - 0.05; rb = L(1, 3) - 0.05; my = L(1, 4) - 0.05; fg = W_(1, 4, "One") - 0.05; la = W_(1, 4, "and") - 0.05
q5 = [fg + (la - fg) * i / 4 for i in range(5)]
SC[1] = [r(0, bad, "obby", "run", "lava", k0=0.4, rate=1.05, cam="front", face="smile"), r(bad, mp, "obby", "fail", "lava", k0=2.5 - 1.15 * (go - bad), rate=1.15, fail=2, cam="side", roll=-3, bots=[]), r(mp, rb, "obby", "wide", "lava"),
         B(rb, my, lambda t: mosaic(t - rb, my - rb)), V(my, fg, (5, 1), 2.6), V(q5[0], q5[1], (6, 2), 0.3), V(q5[1], q5[2], (7, 7), 0.5), V(q5[2], q5[3], (8, 5), 0.4), V(q5[3], la, (9, 5), 1.6), V(la, D_(1), (13, 0), 0.2)]
SND[1] = [(0.0, "M:L1"), (0.75, "jump"), (1.7, "jump"), (2.6, "jump"), (bad, "whip"), (bad - 0.6, "riser"), (go, "M:CUT"), (go, "boing"), (go + 0.95, "splash"), (mp, "M:L1"), (mp, "whip"), (rb, "swoosh_big"), (my, "boom"), (my, "M:L2")] + [(x, "stamp") for x in q5[:4]] + [(la, "reveal"), (la, "M:PAD")]


def ov1(img, t, scr, once):
    if 0.35 < t < bad:
        name_tag(img, t, 0.4, "GARY", 960, 170, 110)
    if bad <= t < go:
        big(img, t, bad, "BAD IDEA", 960, 170, 110, (255, 90, 90), go)
    if go + 0.95 < t < mp:
        big(img, t, go + 0.95, "OOPS!", 960, 330, 230, GOLD, mp)
    if mp < t < rb:
        for w, x, c in (("map,", 480, (90, 220, 120)), ("lava,", 960, (255, 120, 50)), ("Gary...", 1440, (150, 110, 255))):
            t0 = W2(1, 2, w); chip(img, t, t0, w.strip(".,").upper(), x, 190, c, 84, check=True); once(t0, "pop")
        t0 = W_(1, 2, "Claude") - 0.5; chip(img, t, t0, "MADE WITH CLAUDE", 960, 340, CREAM, 70, icon=True); once(t0, "ui_pop")
    if my < t < fg:
        big(img, t, my + 0.1, "I MADE MY OWN", 960, 250, 120, WHITE, fg); big(img, t, my + 0.45, "ROBLOX", 960, 440, 250, GOLD, fg)
    for i in range(4):
        if q5[i] <= t < q5[i + 1]:
            num(img, t, q5[i], i + 1, 200, 200)
    if t >= la:
        num(img, t, la, 5, 200, 200); chip(img, t, la + 0.6, "MADE BY CLAUDE ALONE", 960, 190, CREAM, 72, icon=True); once(la + 0.6, "ui_pop")


OV[1] = ov1
# ---------------------------------------------------------------- 2 the deal
lk, sb = W_(2, 0, "like,") + 0.12, W_(2, 0, "subscribe") + 0.12; g2 = L(2, 1) - 0.1; gy = W_(2, 1, "Gary") - 0.1; f5 = W_(2, 1, "five")
SC[2] = [r(0, g2, "lobby", "like", T=dict(hits=[lk, sb]), crew=1), r(g2, gy, "lobby", "crowd", a0=-0.2, a1=0.2), r(gy, D_(2), "lobby", "lonely", crew=1)]
SND[2] = [(lk - 0.65, "jump"), (lk, "stamp"), (lk + 0.05, "coin"), (sb - 0.65, "jump"), (sb, "stamp"), (sb + 0.05, "party"), (gy, "aww"), (gy, "M:SOFT")]


def ov2(img, t, scr, once):
    if t < g2:
        big(img, t, 0.25, "QUICK DEAL!", 960, 140, 110, GOLD, lk - 0.1)
    elif t < gy:
        img = blur(img, 8, 2, 0.35); goal(img, t, g2 + 0.05, f5 + 0.3, once)
    else:
        chip(img, t, gy + 0.2, "GARY NEEDS YOU", 960, 170, (150, 110, 255), 84)
    return img


OV[2] = ov2
# ---------------------------------------------------------------- 3 Gary is born
a3, got, eye1, arm, two, sml, small, sm2, perf, hello = L(3, 1), W_(3, 1, "got...") - 0.05, W_(3, 2, "One"), W_(3, 3, "Arms"), L(3, 4) - 0.1, W_(3, 4, "smile"), L(3, 5) - 0.05, W_(3, 5, "Smaller", 1), W_(3, 5, "Perfect"), L(3, 6) - 0.1
SC[3] = [r(0, got, "studio", "empty", "studio"), r(got, arm - 0.05, "studio", "one", "studio", T=dict(z=W_(3, 2, "He") - 0.1)), r(arm - 0.05, two, "studio", "arms", "studio"), r(two, small, "studio", "eyes", "studio", T=dict(b=sml + 0.1)), r(small, hello, "studio", "shrink", "studio", T=dict(b=sm2, c=perf)), r(hello, D_(3), "studio", "gary", "studio", T=dict(b=hello + 0.9))]
SND[3] = [(got, "boing"), (got, "M:CUT"), (got + 0.9, "M:L0"), (arm + 0.1, "pop"), (arm + 0.35, "pop"), (arm, "M:L1"), (two + 0.2, "pop"), (sml + 0.1, "error"), (sm2, "boing"), (perf, "sparkle"), (hello, "party"), (hello, "M:L2")]


def ov3(img, t, scr, once):
    if t < got:
        big(img, t, 0.3, "STEP 1: A CHARACTER", 960, 150, 100, WHITE, a3 - 0.1); once(0.3, "whip"); q = "?" if t < a3 else None
        if q:
            big(img, t, 0.7, "?", 960, 520, 330, GOLD, a3 - 0.1)
        ask(img, t, a3 + 0.4, "make me a little guy made of blocks", got, once)
    elif t < arm:
        note(img, t, L(3, 2), "NO ARMS", 480, 330, RED, 700, 520, arm - 0.5); note(img, t, eye1, "ONE EYE", 1440, 260, RED, 1010, 420, W_(3, 2, "He") - 0.1); once(L(3, 2), "stamp"); once(eye1, "stamp")
        big(img, t, W_(3, 2, "money") - 0.1, "PAY UP.", 1480, 330, 110, WHITE, L(3, 3)); ask(img, t, L(3, 3), "let's try again. arms, please", arm, once)
    elif t < two:
        chip(img, t, arm + 0.45, "ARMS!", 1450, 330, LIME, 100, check=True)
    elif t < small:
        ask(img, t, two, "two eyes, and a smile", sml + 0.1, once, fast=True); big(img, t, sml + 0.2, "AAAH!", 1480, 330, 170, WHITE, small)
    elif t < hello:
        ask(img, t, small, "smaller smile!!", perf, once, fast=True); chip(img, t, perf, "PERFECT", 1450, 330, LIME, 100, check=True)
    else:
        big(img, t, hello + 0.75, "GARY", 480, 330, 230, GOLD, 99); once(hello + 0.75, "boom")


OV[3] = ov3
# ---------------------------------------------------------------- 4 avatar shop
cr, sg, wi, fo, ba, pr = L(4, 1) - 0.05, L(4, 2) - 0.05, L(4, 3) - 0.05, L(4, 4) - 0.1, W_(4, 4, "banana") - 0.1, L(4, 5)
SC[4] = [r(0, cr, "studio", "shop", "studio", f=0.0, sw=-9), r(cr, sg, "studio", "shop", "studio", o=["crown"], f=0.5, sw=0, face="happy"), r(sg, wi, "studio", "shop", "studio", o=["crown", "shades"], f=0.85, sw=0, act="hips"), r(wi, fo, "studio", "shop", "studio", o=["crown", "shades", "wings"], f=0.35, sw=0, act="flex"),
         r(fo, ba, "studio", "shop", "studio", f=0.6, sw=-9, act="think", face="smile"), r(ba, D_(4), "studio", "shop", "studio", o=["banana"], f=0.35, sw=0, act="dance", face="joy")]
SND[4] = [(cr, "coin"), (cr, "sparkle"), (sg, "coin"), (wi, "coin"), (wi, "whoosh"), (fo, "M:CUT"), (fo, "drum_roll"), (ba, "reveal"), (ba, "party"), (ba, "M:L2")] + [(W_(4, 2, "he") + 0.15 + i * 0.22, "camera") for i in range(4)]


def ov4(img, t, scr, once):
    if t < cr:
        ask(img, t, W_(4, 0, "asked") - 0.2, "make an avatar shop: hats, glasses, wings", cr, once); big(img, t, 0.2, "GARY NEEDS STYLE", 960, 150, 100, WHITE, W_(4, 0, "asked") - 0.3)
    for t0, t1, nm, rar, c, p in ((cr, sg, "CROWN", "VERY FANCY", (255, 190, 40), 50), (sg, wi, "SUNGLASSES", "FAMOUS", (90, 195, 255), 80), (wi, fo, "DRAGON WINGS", "EPIC", (244, 72, 92), 250), (ba, D_(4), "BANANA SUIT", "LEGENDARY", (255, 214, 40), 999)):
        if t0 <= t < t1:
            item(img, t, t0, nm, rar, c, p)
    for i in range(4):
        img = flash(img, t, W_(4, 2, "he") + 0.15 + i * 0.22, 0.14)
    if t >= pr + 1.2:
        chip(img, t, pr + 1.2, "BEST THING EVER", 470, 200, GOLD, 76)
        once(pr + 1.2, "pop")
    return img


OV[4] = ov4
# ---------------------------------------------------------------- 5 lobby
tr, fo5, dr, e5, l5, op = W_(5, 1, "trees,"), W_(5, 1, "fountain,"), W_(5, 1, "five"), L(5, 2) - 0.1, L(5, 3) - 0.1, L(5, 4) - 0.1
so5 = W_(5, 0, "So") - 0.1
SC[5] = [V(0, so5, (2, 2), 0.1, 0.8), r(so5, e5, "lobby", "build", T=dict(b=tr - 0.1, c=fo5, d=dr), crew=1), r(e5, l5, "lobby", "doors", crew=1), r(l5, op, "lobby", "last", crew=1), r(op, D_(5), "lobby", "door", T=dict(b=op + 1.05), d=0, crew=1)]
SND[5] = [(so5, "swoosh_big"), (tr - 0.1, "pops"), (fo5, "pop"), (dr, "pops"), (dr + 0.7, "sparkle"), (L(5, 2, 0.75), "error"), (l5, "M:PAD"), (l5, "boom"), (op, "M:L1"), (op + 0.55, "tick"), (op + 1.05, "unlock"), (op + 1.9, "swoosh_big")]


def ov5(img, t, scr, once):
    if t < e5:
        ask(img, t, so5 + 0.1, "build a lobby on a floating island", tr - 0.2, once); chip(img, t, dr, "5 DOORS = 5 GAMES", 960, 170, GOLD, 84)
    elif t < l5:
        t0 = W_(5, 2, "five") - 0.1; chip(img, t, t0, "ALL LOCKED", 960, 160, RED, 84)
    elif t < op:
        big(img, t, W_(5, 3, "door"), "DOOR 5...?", 520, 180, 120, (190, 150, 255), op)
    else:
        big(img, t, op + 1.15, "OPEN!", 960, 170, 150, LIME, 99)


OV[5] = ov5
# ---------------------------------------------------------------- 6 obby
p1, p2, ea, a1, a9, a34, at0, who, eas, spn, a51, tiny = L(6, 1) - 0.1, L(6, 1, 0.5), L(6, 2) - 0.1, L(6, 3) - 0.05, W_(6, 3, "Attempt", 1) - 0.05, W_(6, 3, "Attempt", 2) - 0.05, L(6, 4) - 0.1, L(6, 5) - 0.1, L(6, 6) - 0.1, W_(6, 6, "It") - 0.35, L(6, 7) - 0.1, W_(6, 7, "with") - 0.05
fell, hitb, mk = W_(6, 4, "fell"), W_(6, 6, "hammer") + 0.25, W_(6, 7, "makes")
SC[6] = [r(0, p1, "obby", "wide", "lava"), r(p1, p2, "obby", "run", "lava", k0=2.3, rate=1.2, cam="back", bots=[[1, 1.2]]), r(p2, ea, "obby", "run", "lava", k0=5.2, rate=1.2, cam="side", bots=[[0, 1.1], [2, -1.2]]), r(ea, a1, "obby", "run", "lava", k0=8.1, rate=1.2, cam="front", face="joy"),
         r(a1, a9, "obby", "fail", "lava", k0=3.36, rate=1.2, fail=3, cam="side", roll=-4), r(a9, a34, "obby", "fail", "lava", k0=7.36, rate=1.2, fail=7, cam="front", roll=4), r(a34, at0, "obby", "fail", "lava", k0=9.3, rate=1.2, fail=9, cam="back"),
         r(at0, who, "obby", "spawnfall", "lava", T=dict(b=fell)), r(who, eas, "obby", "idle", "lava", face="flat"), r(eas, spn, "obby", "idle", "lava", act="think", face="smile", roll=3), r(spn, a51, "obby", "hammer", "lava", T=dict(b=hitb)), r(a51, tiny, "obby", "run", "lava", k0=22.2, rate=1.3, cam="low", face="angry"), r(tiny, D_(6), "obby", "finish", "lava", T=dict(b=mk))]
SND[6] = [(0.1, "boom"), (p1, "whip")] + [(p1 + 0.4 + i * 0.83, "jump") for i in range(6)] + [(p1 + 0.8 + i * 1.66, "coin") for i in range(3)] + [(a1 + 0.1, "boing"), (a1 + 0.85, "splash"), (a9 + 0.1, "boing"), (a34 + 0.1, "boing"), (a34 + 1.2, "splash"), (at0, "M:CUT"), (fell, "swoosh"), (fell + 0.75, "splash"), (who, "M:SOFT"), (eas, "M:L1"), (hitb, "bonk"), (hitb + 0.05, "whoosh"), (a51, "M:TENSE"), (tiny, "M:CUT"), (tiny, "heartbeat"), (mk - 0.3, "riser"), (mk, "win"), (mk, "M:L2")]


def ov6(img, t, scr, once):
    game_title(img, t, 1, "OBBY", (255, 79, 109), p1)
    if p1 < t < ea:
        t0 = W_(6, 1, "don't") - 0.1; chip(img, t, t0, "DON'T TOUCH THE LAVA", 960, 170, (255, 120, 50), 78); once(t0, "error")
    if ea <= t < a1:
        big(img, t, ea, "EASY!", 960, 180, 150, LIME, a1); once(ea, "pop")
    for t0, t1, k in ((a1, a9, 1), (a9, a34, 9), (a34, at0, 34), (at0, who, 35), (a51, D_(6), 51)):
        if t0 <= t < t1:
            attempt(img, t, t0, k); once(t0, "stamp")
    if a34 + 1.2 < t < at0:
        big(img, t, a34 + 1.2, "OOPS!", 960, 420, 200, GOLD, at0)
    if fell + 0.9 < t < who:
        big(img, t, fell + 0.9, "HOW?!", 960, 330, 190, WHITE, who); once(fell + 0.9, "scratch")
    if who <= t < eas:
        big(img, t, W_(6, 5, "me") - 0.1, "ME.", 1400, 330, 200, WHITE, eas); once(W_(6, 5, "me") - 0.1, "aww")
    ask(img, t, eas, "make the obby easier please", W_(6, 6, "It") + 0.2, once, fast=True)
    big(img, t, hitb + 0.05, "BONK!", 640, 260, 210, (255, 90, 90), a51)
    big(img, t, mk + 0.35, "HE MADE IT!", 960, 335, 135, LIME, 99)
    return flash(img, t, mk, 0.3)


OV[6] = ov6
# ---------------------------------------------------------------- 7 pizza tycoon
o7, get, an, fb, sf, nx, el, bt, nw, pre, rn, ri, st7 = L(7, 1) - 0.1, W_(7, 1, "get"), L(7, 2) - 0.1, W_(7, 2, "Then") - 0.05, W_(7, 2, "Then", 1) - 0.05, L(7, 3) - 0.1, L(7, 3, 0.5), L(7, 4) - 0.1, W_(7, 4, "not"), W_(7, 4, "So") - 0.1, L(7, 5) - 0.1, L(7, 6) - 0.2, W_(7, 6, "And") - 0.05
SC[7] = [V(0, o7, (7, 4), 0.8, 0.8), r(o7, an, "pizza", "first", T=dict(a=o7 + 0.5, b=get + 0.1)), r(an, fb, "pizza", "grow", n=1, T=dict(po=[-9, W_(7, 2, "another"), W_(7, 2, "machine") + 0.1]), q=3), r(fb, sf, "pizza", "belt", n=6, gap=1.1, sp=5), r(sf, el, "pizza", "grow", n=6, gap=1.3, sp=3, T=dict(f2=W_(7, 2, "second") - 0.3), q=8), r(el, bt, "pizza", "lift", n=6, f2=-1, lift=1, gap=1.3, sp=3),
         r(bt, pre, "pizza", "btn", n=6, f2=-1, gap=1.3, sp=3, T=dict(b=W_(7, 4, "not"))), r(pre, rn, "pizza", "press", n=6, f2=-1, gap=1.3, sp=3, T=dict(b=W_(7, 4, "pressed"))), r(rn, ri, "pizza", "rain", n=6, f2=-1, gap=1.3, sp=3), r(ri, D_(7), "pizza", "rich", n=6, f2=-1, gap=1.3, sp=3, T=dict(b=st7))]
SND[7] = [(o7 + 0.5, "ui_pop"), (get + 0.1, "coin"), (W_(7, 2, "another"), "pop"), (W_(7, 2, "machine") + 0.1, "pop"), (fb, "whip")] + [(fb + 0.1 + i * 0.22, "coin") for i in range(6)] + [(W_(7, 2, "second") + 0.2, "stamp"), (nx, "coin"), (nx + 0.4, "coin"), (el, "whoosh"), (bt, "M:TENSE"), (W_(7, 4, "pressed") - 0.5, "jump"), (W_(7, 4, "pressed"), "stamp"), (W_(7, 4, "pressed"), "M:CUT"), (W_(7, 4, "pressed") + 0.3, "blast"), (rn, "M:L2"), (ri, "money"), (st7, "M:CUT"), (st7, "scratch")]


def ov7(img, t, scr, once):
    game_title(img, t, 2, "PIZZA TYCOON", (255, 160, 30), o7)
    if t > o7:
        v = [(o7, 0), (get + 0.1, 1), (an, 1), (fb, 40), (sf, 900), (el, 12500), (bt, 84000), (pre, 120000), (rn, 250000), (ri, 1000000), (D_(7), 1000000)]
        money(img, t, o7, float(np.interp(t, [a for a, _ in v], [b for _, b in v])) if t > get + 0.1 else 0)
    for t0, t1, s_ in ((get + 0.1, an, "+ $1"),):
        big(img, t, t0, s_, 1300, 330, 170, LIME, t1)
    t0 = W_(7, 2, "second") + 0.2; big(img, t, t0, "2ND FLOOR", 960, 170, 110, WHITE, nx); chip(img, t, el + 0.2, "PIZZA ELEVATOR", 640, 330, GOLD, 76, t1=bt)
    big(img, t, W_(7, 4, "course") - 0.1, "PRESS IT!", 1450, 250, 140, (255, 90, 90), rn) if t < rn else None
    big(img, t, W_(7, 5, "rich") - 0.1, "I'M RICH!", 960, 200, 200, GOLD, ri); chip(img, t, ri + 0.4, "MILLIONAIRE", 960, 180, GOLD, 100, t1=st7)
    if t > st7:
        img = ImageEnhance.Color(img).enhance(1 - 0.75 * ease((t - st7) / 0.4)); chip(img, t, st7 + 0.5, "MY REAL MONEY: $0", 720, 112, RED, 80); once(st7 + 0.5, "aww")
    return img


OV[7] = ov7
# ---------------------------------------------------------------- 8 race
k8, pk, l1, pu, l2, fl, fin = L(8, 1) - 0.1, L(8, 2) - 0.1, L(8, 3) - 0.1, W_(8, 3, "Somebody") - 0.1, L(8, 4) - 0.1, L(8, 5) - 0.1, L(8, 6) - 0.1
tree8, tb8, vs8, gw8, cm8 = W_(8, 3, "tree"), W_(8, 4, "turbo") - 0.1, [W_(8, 5, w) + 0.12 for w in ("Fourth", "Third", "Second")], W_(8, 6, "Gary"), L(8, 6, 1) + 0.15
SC[8] = [r(0, k8, "race", "last"), r(k8, pk, "race", "grid", T=dict(b=99)), r(pk, l1 - 0.9, "race", "pick", sh=1), r(l1 - 0.9, l1 + 0.75, "race", "grid", T=dict(b=l1 - 0.1)), r(l1 + 0.75, pu, "race", "last"), r(pu, l2, "race", "push", T=dict(b=tree8 - 0.55)), r(l2, fl, "race", "turbo", T=dict(b=tb8)), r(fl, fin, "race", "pass", T=dict(b=vs8)), r(fin, D_(8), "race", "finish", T=dict(b=gw8, c=cm8))]
SND[8] = [(0.1, "rev"), (k8 + 0.3, "rev"), (l1 - 0.9, "beep"), (l1 - 0.5, "beep"), (l1 - 0.1, "go"), (l1 - 0.1, "rev"), (tree8 - 0.55, "bonk"), (tree8, "crash"), (tree8, "M:CUT"), (l2, "M:L2"), (tb8, "swoosh_big"), (tb8, "rev"), (tb8, "blast")] + [(x, "level_up") for x in vs8] + [(fin, "M:TENSE"), (gw8 - 0.35, "riser"), (gw8, "M:CUT"), (gw8, "heartbeat"), (gw8 + 0.1, "camera"), (cm8, "win"), (cm8, "M:L2")]


def ov8(img, t, scr, once):
    game_title(img, t, 3, "RACING", (47, 141, 245), k8)
    if k8 < t < pk:
        chip(img, t, W_(8, 1, "seven"), "7 PLAYERS WHO HATE ME", 960, 170, RED, 76); once(W_(8, 1, "seven"), "pop")
    if pk <= t < l1 - 0.9:
        t0 = W_(8, 2, "blue", 1) - 0.1; chip(img, t, t0, "BLUE = FASTER", 1330, 220, (47, 141, 245), 84, check=True); once(t0, "pop")
    big(img, t, l1 - 0.1, "GO!", 960, 420, 280, LIME, l1 + 0.75)
    P = [(l1 + 0.75, 8), (l2, 8), (tb8 + 0.6, 5), (vs8[0], 4), (vs8[1], 3), (vs8[2], 2), (cm8, 1)]
    if t >= l1 + 0.75:
        p, t0 = [(b, a) for a, b in P if a <= t][-1]; place_hud(img, t, t0, p, 1 if t < l2 else 2 if t < fl else 3)
    big(img, t, tree8 + 0.05, "CRASH!", 560, 300, 210, GOLD, l2); big(img, t, tb8 + 0.1, "TURBO!", 960, 200, 200, (120, 235, 255), fl)
    if gw8 + 0.1 < t < cm8:
        img = flash(img, t, gw8 + 0.1, 0.25); note(img, t, gw8 + 0.35, "1 CM", 1290, 300, GOLD, None, None, cm8); once(gw8 + 0.35, "stamp"); chip(img, t, gw8 + 0.2, "PHOTO FINISH", 960, 150, WHITE, 76)
    big(img, t, cm8 + 0.1, "WINNER!", 960, 180, 180, GOLD, 99)
    return img


OV[8] = ov8
# ---------------------------------------------------------------- 9 disaster island
ru, fd, rf, me, dk, se, kp = L(9, 1) - 0.1, L(9, 2) - 0.1, W_(9, 2, "Everybody") - 0.05, L(9, 3) - 0.1, L(9, 4) - 0.1, L(9, 5) - 0.1, L(9, 6) - 0.1
gb, dkw = W_(9, 3, "Goodbye") - 0.1, W_(9, 4, "giant") - 0.1
SC[9] = [V(0, ru, (9, 2), 0.1, 0.7), r(ru, fd, "isle", "intro", "storm"), r(fd, rf, "isle", "flood", "storm", b=1.5), r(rf, me, "isle", "roof", "storm"), r(me, dk, "isle", "meteor", "storm", T=dict(b=gb)), r(dk, se, "isle", "duck", "storm", T=dict(b=dk + 1.9)), r(se, kp, "isle", "stare", "storm"), r(kp, D_(9), "isle", "keep")]
SND[9] = [(W_(9, 1, "terrible"), "braam"), (fd, "rain"), (fd + 0.2, "splash"), (fd, "M:TENSE"), (me, "whoosh"), (me + 0.35, "crash"), (gb, "blast"), (gb, "M:CUT"), (gb + 0.45, "crash"), (dk + 0.2, "riser"), (dkw + 0.55, "quack"), (se, "M:SOFT"), (W_(9, 5, "duck") + 0.35, "quack"), (kp, "party"), (kp, "M:L2"), (kp + 1.3, "quack")]


def ov9(img, t, scr, once):
    game_title(img, t, 4, "DISASTER ISLAND", (38, 196, 133), ru)
    if ru < t < fd:
        s_ = max(0, 30 - 30 * ease((t - ru) / (fd - ru - 0.4))); timer(img, t, ru, f"NEXT DISASTER: {s_:02.0f}", RED if s_ < 8 else WHITE)
    for t0, t1, a, c in ((fd, me, "FLOOD", (90, 195, 255)), (me, dk, "METEOR SHOWER", (255, 120, 50)), (dkw + 0.4, se, "...DUCK?", GOLD)):
        big(img, t, t0 + 0.05, a, 960, 170, 150, c, t1)
        if t0 <= t < t1:
            once(t0, "stamp")
    chip(img, t, W_(9, 5, "questions") - 0.4, "WHY IS THERE A DUCK", 1330, 180, WHITE, 66, t1=kp); chip(img, t, kp + 0.25, "DUCK: APPROVED", 450, 190, LIME, 74, check=True)


OV[9] = ov9
# ---------------------------------------------------------------- 10 bugs
b1_, left, b2_, head, b3_, one, look, fx, s3 = L(10, 1) - 0.1, W_(10, 1, "Gary") - 0.1, L(10, 2) - 0.1, W_(10, 2, "big") - 0.1, L(10, 3) - 0.1, W_(10, 3, "one", 1) - 0.1, L(10, 4) - 0.1, L(10, 5) - 0.1, W_(10, 5, "fixed")
SC[10] = [B(0, b1_, lambda t: bug_wall(t)), r(b1_, left + 0.55, "lobby", "launch", T=dict(b=left), crew=1), r(left + 0.55, b2_, "lobby", "space", crew=1), r(b2_, b3_, "studio", "bighead", "studio", T=dict(b=head)), r(b3_, fx, "studio", "clones", "studio", T=dict(a=one, look=look + 0.2)), V(fx, D_(10), (3, 5), 0.4, 0.5)]
SND[10] = [(0.1, "glitch"), (L(10, 0, 0.55), "glitch"), (left, "boing"), (left, "swoosh_big"), (left + 0.55, "M:SOFT"), (left + 0.55, "space"), (b2_, "M:L1"), (0.5 + b2_, "boing"), (one, "pops"), (one + 0.6, "pops"), (look + 0.2, "M:CUT"), (look + 0.4, "braam"), (fx, "M:L1")] + [(s3 + i * 0.35, "coin") for i in range(3)]


def ov10(img, t, scr, once):
    if t < b1_:
        big(img, t, L(10, 0, 0.5), "MY FAVOURITE BUGS", 960, 480, 160, LIME, b1_); once(L(10, 0, 0.5), "stamp")
    for i, (t0, t1, s_) in enumerate(((b1_, b2_, "BIGGER JUMPS"), (b2_, b3_, "BIG HEAD"), (b3_, look, "100 GARYS"))):
        if t0 <= t < t1:
            chip(img, t, t0 + 0.05, f"BUG #{i + 1}: {s_}", 960, 140, LIME, 78); once(t0, "error")
    if left + 0.1 < t < b2_:
        u = (t - left); height(img, t, left + 0.1, int(min(384400, 40 * u * u * (1 + (8 * u) ** 2.6))))
    if look + 0.5 < t < fx:
        big(img, t, look + 0.6, "...HELP", 960, 250, 170, WHITE, fx)
    if t >= fx:
        img = blur(img, 8, 2, 0.35); fixbox(img, t, fx, s3, once)
    return glitch(img, 0.8 * max(0, 1 - abs(t - b1_) / 0.2) + 0.7 * max(0, 1 - abs(t - b2_) / 0.2) + 0.7 * max(0, 1 - abs(t - b3_) / 0.2), int(t * 30))


OV[10] = ov10
# ---------------------------------------------------------------- 11 friends
so, fu, cd, ev, mo, ye = W_(11, 0, "So") - 0.1, L(11, 1) - 0.1, W_(11, 1, "dance,") - 0.15, L(11, 2) - 0.1, L(11, 3) - 0.1, W_(11, 3, "A") - 0.05
sw11 = W_(11, 2, "everybody") - 0.2
SC[11] = [r(0, so, "lobby", "lonely", crew=1), r(so, fu + 1.1, "lobby", "crowd", pop=0.055, ga="cheer", a0=0.25, a1=-0.05, r0=12, r1=11), r(fu + 1.1, cd, "lobby", "crowd", tags=1, act=["wave", "idle", "wave", "dance"], a0=-0.12, a1=0.12, r0=8.5, r1=8, y=2.6, ga="wave"), r(cd, ev, "lobby", "crowd", a0=0.5, a1=-0.2, r0=10, r1=8.5, y=2.2, ga="floss"), r(ev, mo, "lobby", "crowd", T=dict(b=sw11), bs=0.9, a0=-0.15, a1=0.15, r0=11, r1=10, ga="idle", gf="smile"),
          r(mo, ye, "lobby", "crowd", b=-9, ga="idle", gf="flat", a0=0, a1=0, r0=7.4, r1=6.6, y=2.0), r(ye, D_(11), "lobby", "crowd", b=-9, ga="dance", gf="joy", gw=["banana"], a0=-0.3, a1=0.3, r0=9, r1=12, cf=0.1)]
SND[11] = [(so, "M:L1"), (so + 0.15, "pops"), (so + 0.9, "pops"), (cd, "whip"), (cd, "M:L2"), (sw11, "pops"), (sw11 + 0.6, "pops"), (sw11, "sparkle"), (mo, "M:CUT"), (mo, "scratch"), (ye, "party"), (ye, "M:L2")]


def ov11(img, t, scr, once):
    if t < so:
        chip(img, t, 0.4, "PLAYERS ONLINE: 1", 960, 150, (120, 130, 160), 76)
    elif t < fu + 1.1:
        ask(img, t, so, "add multiplayer", so + 1.6, once, fast=True); k = int(min(27, 1 + max(0, t - so - 0.15) / 0.055)); chip(img, t, so + 1.65, f"PLAYERS ONLINE: {k}", 960, 150, LIME, 76, static=True)
    elif t < cd and scr:
        for i, (s_, k) in enumerate((("hi!!", "h1"), ("gary???", "h4"), ("nice hair", "h0"), ("i love pizza", "h5"), ("quack", "h2"), ("HI!", "hG"))):
            t0 = fu + 1.2 + i * 0.22; p = scr.get(k)
            if p and p[2] and t > t0 and 60 < p[0] < 1860:
                bubble(img, p[0], max(130, p[1]), s_, WHITE if k != "hG" else GOLD, 40, t, t0); once(t0, "ui_pop")
    elif cd <= t < ev:
        big(img, t, cd, "DANCE!", 960, 150, 140, GOLD, ev)
    elif ev <= t < mo:
        k = int(np.clip((t - sw11) / 0.0405, 0, 26)); chip(img, t, ev + 0.2, f"BANANAS: {k}", 960, 150, (255, 214, 40), 84, static=True)
    elif t >= ye:
        big(img, t, ye + 0.1, "BANANA CLUB", 960, 160, 150, (255, 214, 40), 99)


OV[11] = ov11
# ---------------------------------------------------------------- 12 create mode
cb, yt, ch12, boom, sn12, dr12, hd, hat12, yes, day = W_(12, 0, "create") - 0.1, L(12, 1) - 0.1, L(12, 2) - 0.1, W_(12, 2, "boom") - 0.05, L(12, 3) - 0.1, L(12, 4) - 0.1, W_(12, 4, "Hello") - 0.05, L(12, 5) - 0.1, W_(12, 5, "Yes") - 0.05, L(12, 6) - 0.2
in12 = W_(12, 0, "In") - 0.1; pl12 = W_(12, 0, "make") - 0.1
SC[12] = [V(0, in12, (12, 9), 0.5), V(in12, pl12, (6, 1), 0.3), V(pl12, cb - 0.05, (7, 4), 1.0), r(cb - 0.05, ch12, "create", "empty"), r(ch12, boom, "create", "close"), r(boom, sn12, "create", "castle", cs=0, act="cheer", face="joy"), r(sn12, dr12, "create", "snow", cs=-9, sn=0.15, face="joy"), r(dr12, hat12, "create", "dragon", cs=-9, sn=-9, T=dict(dg=dr12 + 0.45, ro=hd + 0.5)), r(hat12, day, "create", "hat", cs=-9, sn=-9, dg=-9, T=dict(ht=yes)), r(day, D_(12), "create", "end", cs=-9, sn=-9, dg=-9, ht=-9, act="cheer", T=dict(ro=day + 0.8), gz=10.5)]
SND[12] = [(cb, "stamp"), (cb, "sparkle"), (boom, "blast"), (boom + 0.1, "pops"), (boom + 0.7, "pops"), (boom + 1.5, "pops"), (boom, "M:L2"), (sn12 + 0.1, "sparkle"), (dr12 + 0.4, "whoosh"), (dr12 + 0.9, "whoosh"), (dr12, "M:TENSE"), (hd + 0.5, "roar"), (hat12, "M:L1"), (yes, "party"), (yes, "M:L2"), (day + 0.8, "roar")]


def ov12(img, t, scr, once):
    if t < yt:
        big(img, t, 0.3, "THE BEST PART", 960, 170, 120, WHITE, W_(12, 0, "In") - 0.1)
        if t > cb:
            create_btn(img, t, cb)
    elif t < ch12:
        ask(img, t, yt + 0.1, "type any idea...", ch12, once)
    ask(img, t, ch12 + 0.1, "a castle made of cheese", boom + 0.1, once); ask(img, t, sn12 - 0.3, "make it snow", sn12 + 1.1, once, fast=True); ask(img, t, dr12, "put a dragon on top", hd - 0.05, once, fast=True); ask(img, t, hat12, "give the dragon a party hat", yes, once)
    big(img, t, boom + 1.9, "CHEESE CASTLE!", 960, 130, 120, GOLD, sn12 - 0.3); big(img, t, yes + 0.05, "YES!!!", 480, 280, 200, LIME, day)
    if day <= t:
        done12 = [("CHEESE CASTLE", GOLD), ("SNOW", WHITE), ("DRAGON", LIME), ("PARTY HAT", (255, 120, 180))]
        for i, (s_, c) in enumerate(done12):
            chip(img, t, day + 0.2 + i * 0.22, s_, 330, 190 + i * 120, c, 62, check=True); once(day + 0.2 + i * 0.22, "pop")
    return flash(img, t, boom, 0.25)


OV[12] = ov12
# ---------------------------------------------------------------- 13 Claude alone
g5, fo13, sur, opn, twr, clm, mid, abv, top, sig, cry = W_(13, 0, "Game") - 0.05, L(13, 1) - 0.1, W_(13, 1, "Surprise") - 0.1, L(13, 2) - 0.1, W_(13, 2, "tower") - 0.35, L(13, 3) - 0.1, L(13, 3, 0.36), W_(13, 3, "above") - 0.2, L(13, 4) - 0.1, L(13, 5) - 0.1, L(13, 6) - 0.1
SC[13] = [r(0, fo13, "lobby", "last", "night", open=[1, 1, 1, 1, 0], crew=1), B(fo13, opn, lambda t: chat_bg(t)), r(opn, twr, "lobby", "door", "night", d=4, open=[1, 1, 1, 1, 0], T=dict(b=opn + 0.45), crew=1), r(twr, clm, "tower", "reveal", "sunset"), r(clm, mid, "tower", "climb", "sunset", k0=30, rate=9), r(mid, abv, "tower", "spiral", "sunset", k0=120), r(abv, top, "tower", "climb", "sunset", k0=286, rate=9, D=11, dy=3.2, face="joy"),
          r(top, sig, "tower", "top", "sunset", by=104), r(sig, cry, "tower", "sign", "sunset", by=104), r(cry, D_(13) - 1.7, "tower", "cry", "sunset", T=dict(b=cry + 0.5), by=104), r(D_(13) - 1.7, D_(13), "tower", "pose", "sunset", by=104)]
SND[13] = [(g5, "braam"), (sur + 0.75, "send"), (opn + 0.45, "unlock"), (opn + 1.2, "swoosh_big"), (twr + 0.3, "reveal"), (clm, "M:L1"), (mid, "whip"), (abv, "sparkle"), (top, "M:PAD"), (top + 0.9, "reveal"), (sig, "sparkle"), (cry, "M:SOFT"), (cry + 0.5, "aww"), (D_(13) - 1.7, "win"), (D_(13) - 1.7, "M:L2")]


def ov13(img, t, scr, once):
    big(img, t, g5, "GAME 5", 440, 190, 150, (190, 150, 255), fo13); chip(img, t, g5 + 0.5, "MADE BY CLAUDE ALONE", 440, 330, CREAM, 48, icon=True, t1=fo13)
    if fo13 <= t < opn:
        chat(img, t, [(fo13 + 0.4, "you", "no plan. no rules.", "type"), (sur, "you", "Surprise me.", "type"), (sur + 0.95, "claude", "", "think")], once)
    if clm <= t < top:
        height(img, t, clm, int(np.interp(t, [clm, mid, abv, top], [120, 480, 1100, 1500])), "M")
    big(img, t, W_(13, 4, "Gary") - 0.1, "IT'S GARY!", 1420, 230, 130, GOLD, sig); once(W_(13, 4, "Gary") - 0.1, "stamp")


OV[13] = ov13
# ---------------------------------------------------------------- 14 verdict
no, five, bfr, now = W_(14, 0, "No") - 0.05, L(14, 1) - 0.1, L(14, 2) - 0.1, L(14, 3) - 0.05
v14 = [five, W_(14, 1, "one") - 0.05, W_(14, 1, "and") - 0.05]
SC[14] = [B(0, five, lambda t: mosaic(t, five)), V(v14[0], v14[1], (5, 2), 0.6), V(v14[1], v14[2], (9, 5), 1.6), V(v14[2], bfr, (4, 5), 0.6), r(bfr, D_(14), "studio", "then", "studio", T=dict(b=now))]
SND[14] = [(no, "stamp"), (no, "scratch"), (v14[0], "stamp"), (v14[1], "quack"), (v14[2], "stamp"), (bfr, "M:SOFT"), (now, "party"), (now, "boom"), (now, "M:L2")]


def ov14(img, t, scr, once):
    if t < five:
        img = blur(img, 6, 1.2, 0.35) if t < no else blur(img, 6, 1.2, 0.5); big(img, t, 0.3, "BETTER THAN ROBLOX?", 960, 400, 150, WHITE, no); big(img, t, no, "NO.", 960, 430, 420, (255, 90, 90), W_(14, 0, "Roblox", 1) - 0.1); big(img, t, W_(14, 0, "millions") - 0.3, "MILLIONS OF GAMES", 960, 420, 150, GOLD, five)
    for i, (s_, c) in enumerate((("5 GAMES", (90, 195, 255)), ("1 DUCK", GOLD), ("1 GARY", (190, 150, 255)))):
        big(img, t, v14[i], s_, 960, 200, 210, c, (v14 + [bfr])[i + 1])
    chip(img, t, bfr + 0.2, "BEFORE", 960, 150, (150, 160, 185), 90, t1=now); chip(img, t, now, "NOW", 960, 150, LIME, 110)
    return flash(img, t, now, 0.3)


OV[14] = ov14
# ---------------------------------------------------------------- 15 outro
wr, hl, f15, bye = W_(15, 0, "Write") - 0.1, L(15, 1) - 0.1, W_(15, 1, "Five"), L(15, 2) - 0.1
SC[15] = [r(0, hl, "lobby", "crowd", a0=-0.35, a1=0.3, r0=12, r1=10), V(hl, bye, (11, 6), 0.2, 0.45), r(bye, D_(15), "lobby", "bye")]
SND[15] = [(0.2, "boom"), (W_(15, 1, "subscribe"), "coin"), (W_(15, 1, "like") + 0.05, "coin"), (bye, "party")]


def ov15(img, t, scr, once):
    if t < hl:
        big(img, t, 0.2, "GAME #6 = ???", 960, 170, 170, GOLD, hl)
        for i, (nm, s_, y) in enumerate((("Player_1", "zombie school!!", 420), ("banana_fan", "Gary in space", 570), ("DuckLover", "DUCK SIMULATOR", 720))):
            comment(img, t, wr + 0.1 + i * 0.45, nm, s_, 1390, y); once(wr + 0.1 + i * 0.45, "ui_pop")
    elif t < bye:
        img = blur(img, 8, 2, 0.35); goal(img, t, hl + 0.05, f15 + 0.35, once, y=600); t1, t2 = W_(15, 1, "like") - 0.05, W_(15, 1, "subscribe") - 0.05
        chip(img, t, t1, "LIKE", 640, 210, (47, 141, 245), 100, icon=thumbs_up(110)); chip(img, t, t2, "SUBSCRIBE", 1240, 210, (255, 59, 76), 100, icon=bell_icon(110))
    else:
        big(img, t, bye + 0.35, "BYE GARY!", 960, 190, 190, GOLD, 99); chip(img, t, bye + 1.5, "500 LIKES = PART 2", 960, 370, LIME, 84); once(bye + 0.35, "boom")
    return img


OV[15] = ov15
