# The 16 parts: SC = shots, OV = stickers and words on top. Executed inside make_video.py.
E_ = lambda n: DUR[n]
NOCAP = set()
lite = lambda c, k=.45: mix(c, WHITE, k)


def put(img, im, t, t0, x, y, t1=99, rot=0, d=.3, z=1.0, c=2.0):
    """Sticker pops in at t0 and shrinks away at t1."""
    if t < t0 or t > t1 + .16: return
    s = pop(t, t0, d, c) * (1 - ease_in((t - t1) / .16) if t > t1 else 1); paste_c(img, im, x, y, s * z, 1, rot + 14 * max(0, 1 - (t - t0) / d))


def word(img, s, t, t0, x, y, t1=99, size=110, col=YEL, rot=-4, d=.28): put(img, ktext(s, size, col, INK, white=9), t, t0, x, y, t1, rot, d)


def note(s, size=64, col=PAPER, rot=0, pad=44, tp=True, ink=INK):
    """Handwritten note on taped paper."""
    key = ("note", s, size, col, tp)
    if key not in _st:
        L_ = s.split("\n"); w = int(max(tw(l, size, "g") for l in L_)) + 2 * pad; h = int(len(L_) * size * 1.1) + pad + 22; im = paper(w, h, col, 12); d = ImageDraw.Draw(im); [d.text((w / 2, pad * .75 + size * .52 + i * size * 1.1), l, font=font(size, "g"), fill=ink, anchor="mm") for i, l in enumerate(L_)]; _st[key] = taped(im, ((.5, 0, -3),), w=min(190, w // 2)) if tp else shadowed(im, 10, .3, 8)
    return _st[key]


def rate(img, t, t0, n, once):
    """The store rating goes up after a fix."""
    if t < t0: return
    u = ease_out((t - t0) / .3); v = lerp(RATE[n - 1], RATE[n], ease((t - t0 - .4) / .5)); k = max(0, 1 - abs(t - t0 - .95) / .16); paste_c(img, badge(v), W / 2, lerp(-90, 84, u), 1.15 + .25 * k, 1, 3 * math.sin(t * 20) * k); once(t0 + .1, "swoosh"); once(t0 + .92, "ding"); bits(img, t, t0 + .92, W / 2, 90, 18, n, 620, .8, kind="star", cols=(YEL, WHITE, (255, 224, 120)))


def key_im(s, down): return toy(s, 84, PAPER, down, None, INK, 44)


def fixsfx(once, t=0): once(t + .06, "paper"); once(t + .28, "stamp"); once(t + .78, "ding")


# ======================================================================== 1  HOOK
w1 = lambda i, w, k=0: W_(1, i, w, k); hit1 = LEAD + 2.12; b1 = hit1 - .85; pw = L(1, 1) - .14; ug = w1(1, "worst") - .22; bk = w1(2, "backward"); j1 = L(1, 3) - .14; jp = w1(3, "jump") + .2; y1 = L(1, 4) - .05; ef = L(1, 5) - .14; lk = w1(5, "this", 1) - .06; fl1 = L(1, 6) - .14; fz = w1(6, "fries") - .04
SC[1] = [V(0, b1, "b12p", 1.75, fx=lambda im, t: zoom(im, 1.42 + .16 * t, 960, 560)), V(b1, pw, "b12f", 0, cut="punch", fx=lambda im, t: shake(punch(im, t, hit1, .1, .4), t, hit1, .7, 34)), V(pw, ug, "h0p", 0, cut="tear", fx=lambda im, t: zoom(im, 1.05 + .05 * (t - pw), 960, 600)), V(ug, j1, "h0a", 2.3 - (bk - ug), cut="bounce"),
         V(j1, ef, "h0j", 2.0 - (jp - j1), cut="punch", fx=lambda im, t: zoom(im, 1.12, 960, 620)), V(ef, lk, "h0p", 2.2, cut="circle"), V(lk, lk + .62, "r1", .6, cut="star", fx=lambda im, t: teaser(im, t)), V(lk + .62, lk + 1.2, "r2", .6, cut="whip_l", fx=lambda im, t: teaser(im, t)), V(lk + 1.2, fl1, "r13", 5.2, cut="whip_l", fx=lambda im, t: teaser(im, t)), B(fl1, E_(1), lambda t: fries1(t), cut="blocks")]


def teaser(im, t):
    """The finished game stays hidden behind big soft squares, a bit clearer every moment."""
    q = max(9, int(46 + 30 * ease((t - lk) / 2.2))); s = im.resize((q, int(q * .5625)), Image.BOX).resize((W, H), Image.NEAREST); return Image.blend(s, blur(im, 24, 3, 0), .45)


def carton(face=True):
    """A box of fries, drawn by hand, with a worried face."""
    if "carton" not in _st:
        im = Image.new("RGBA", (620, 760), (0, 0, 0, 0)); d = ImageDraw.Draw(im); R_ = random.Random(4)
        for i in range(13):
            x = 95 + i * 34; h = R_.randint(40, 190); f = Image.new("RGBA", (64, 460), (0, 0, 0, 0)); e = ImageDraw.Draw(f); e.rounded_rectangle([6, 6, 58, 454], 12, fill=(255, 208, 74), outline=INK, width=8); e.rectangle([16, 18, 26, 440], fill=(255, 232, 150)); f = f.rotate((6 - i) * 2.2, expand=True, resample=Image.BICUBIC); im.alpha_composite(f, (x - 20, h))
        P = [(70, 330), (550, 330), (490, 730), (130, 730)]; d.polygon(P, fill=RED); d.polygon([(70, 330), (190, 330), (215, 730), (130, 730)], fill=mix(RED, WHITE, .18)); d.line(P + P[:2], fill=INK, width=12, joint="curve"); d.ellipse([200, 420, 290, 520], fill=WHITE, outline=INK, width=8); d.ellipse([330, 420, 420, 520], fill=WHITE, outline=INK, width=8); d.ellipse([238, 440, 272, 482], fill=INK); d.ellipse([348, 440, 382, 482], fill=INK); d.arc([255, 560, 365, 640], 200, 340, fill=INK, width=12); _st["carton"] = sticker(im, 14)
    return _st["carton"]


def fries1(t):
    im = board(t, (255, 206, 60), "rays", (255, 222, 116)).convert("RGB"); u = ease((t - fl1) / (fz - fl1))
    if t < fz:
        paste_c(im, spr("fork", 620), lerp(60, 500, u), 520, 1, 1, -14 + 4 * math.sin(t * 17)); paste_c(im, spr("fork", 620, flip=True), lerp(1860, 1420, u), 520, 1, 1, 14 - 4 * math.sin(t * 17)); paste_c(im, spr("scared", 560), W / 2 + 7 * math.sin(t * 55), 520, 1 - .08 * u)
    else: paste_c(im, carton(), W / 2, 500, .95 * ease_back((t - fz) / .28, 2.2), 1, 3 * math.sin(t * 7)); bits(im, t, fz, W / 2, 480, 60, 3, 1000, 1.0, cols=(YEL, (255, 232, 150), RED))
    return im


def ov1(img, t, once):
    if t < b1: arrow(img, 1400, 330, 1180, 450, (t - .25) / .25); put(img, note("tiny potato", 92), t, w1(0, "tiny") - .05, 1470, 270, rot=5); once(w1(0, "tiny"), "pop"); once(.3, "pen")
    elif t < pw: word(img, "13 METERS!", t, hit1 + .12, 500, 210, 99, 140, RED, -4); once(.2, "riser"); once(hit1, "bigslam"); once(hit1 + .75, "roar")
    elif t < ug: pass
    elif t < j1:
        word(img, "WORST GAME EVER", t, w1(1, "worst") - .05, 1120, 150, L(1, 2) - .2, 124, RED, -2); once(w1(1, "worst"), "stamp"); u = ease_out((t - L(1, 2) + .15) / .3)
        if t > L(1, 2) - .15: paste_c(img, key_im("W", ease((t - bk + .1) / .1)), 300, lerp(1300, 760, u)); word(img, "forward?", t, w1(2, "Forward"), 320, 600, 99, 72, YEL, 4)
        once(bk - .08, "key"); once(bk, "walkback")
    elif t < ef:
        paste_c(img, key_im("SPACE", max(0, 1 - abs(t - jp) / .22)), 270, 800); once(jp - .08, "key"); once(jp, "tinyjump"); put(img, note("that's it.\nthat's the jump.", 80), t, y1, 1440, 330, rot=5); once(y1, "paper"); once(y1 + .15, "sad")
    elif t < lk:
        for i in range(8): put(img, star_im(120), t, w1(5, "eight") + .07 * i, 960 + (i - 3.5) * 150, 210 - 24 * math.sin(i / 7 * math.pi), rot=(i - 3.5) * 3)
        word(img, "8 FIXES", t, w1(5, "fixes"), 1470, 480, 99, 130, GREEN, 5); [once(w1(5, "eight") + .07 * i, "tick2") for i in range(8)]; once(w1(5, "fixes"), "pop"); once(lk - .7, "riser")
    elif t < fl1: put(img, ktext("SAME GAME?!", 170, YEL, INK, white=12), t, lk + .3, W / 2, H / 2 - 60, rot=-3); once(lk, "magic"); once(lk + .3, "bigpop")
    else: word(img, "8 FIXES OR...", t, fl1 + .12, W / 2, 140, fz - .1, 120, RED, -3); word(img, "FRIES!", t, fz + .06, 1500, 230, 99, 190, RED, 6); once(fl1 + .1, "drum"); once(fz, "splash"); once(fz + .15, "tuba")
    return img


OV[1] = ov1
# ======================================================================== 2  FRIENDS
w2 = lambda i, w, k=0: W_(2, i, w, k); lk2 = w2(1, "like"); sb2 = w2(2, "Subscribe"); de2 = w2(3, "here") - .1; f5 = w2(3, "five"); SC[2] = [V(0, E_(2), "fr", 0)]


def ov2(img, t, once):
    if t < 3.4: put(img, note("lonely.", 78), t, w2(0, "lonely") - .05, 1330, 400, 3.1, 6); [put(img, heart_im(74), t, w2(0, "friends") + .08 * i, 700 + i * 260, 300 - 60 * (i % 2), 3.1, -8 + 8 * i) for i in range(3)]; once(w2(0, "lonely"), "sad"); once(w2(0, "friends"), "pop")
    elif t < sb2 - .15:
        u = ease_back((t - 3.4) / .3); p = lk2 + .22; dn = max(0, 1 - abs(t - p) / .16); on = t > p; paste_c(img, toy("LIKED!" if on else "LIKE", 92, GREEN if on else SKY, dn, thumb(116)), 960, lerp(1300, 250, 1) if 0 else lerp(-200, 210, u), 1 - .04 * dn); k = ease((t - 3.45) / .5); paste_c(img, cursor(110), lerp(1500, 1120, k), lerp(700, 268, k) + 10 * dn); bits(img, t, p, 960, 210, 34, 2); once(3.4, "swoosh"); once(p, "click"); once(p + .05, "ding"); once(4.45 + .45, "boing")
    elif t < de2:
        u = ease_back((t - sb2 + .15) / .3); p = sb2 + .32; dn = max(0, 1 - abs(t - p) / .16); on = t > p; y = lerp(-200, 170, u) - 420 * ease_in((t - de2 + .3) / .3); paste_c(img, toy("SUBSCRIBED!" if on else "SUBSCRIBE", 92, GRAY if on else RED, dn), 960, y, 1 - .04 * dn); k = ease((t - sb2 + .1) / .36); paste_c(img, cursor(110), lerp(1500, 1190, k), lerp(700, 230, k) + 10 * dn + (y - 170 if u >= 1 else 0)); bits(img, t, p, 960, 170, 40, 3); once(sb2 - .15, "swoosh"); once(p, "click"); once(p + .04, "ding"); once(w2(2, "hat"), "tada"); [put(img, heart_im(80), t, w2(3, "loves") + .1 * i, (560, 1370, 700, 1240)[i], (420, 380, 270, 250)[i], de2 - .2, i * 9 - 12) for i in range(4)]; once(w2(3, "loves"), "pop")
    else:
        n = int(500 * ease((t - f5 + .1) / 1.1)); put(img, like_board(n), t, de2 + .15, 470, 330, rot=-3); once(de2 + .15, "paper"); once(f5 - .1, "count"); once(f5 + 1.0, "ding"); bits(img, t, f5 + 1.0, 560, 330, 40, 5); fx_ = w2(3, "fix") - .1; put(img, note("1 more terrible\ngame gets fixed", 72), t, fx_, 1440, 260, rot=4); once(fx_, "paper"); word(img, "YOU CHOOSE!", t, w2(3, "choose") - .05, 1430, 480, 99, 104, YEL, -4); once(w2(3, "choose"), "tada")
    return img


OV[2] = ov2
# ======================================================================== 3  HOW BAD
w3 = lambda i, w, k=0: W_(3, i, w, k); as3 = w3(0, "asked") - .25; wo3 = L(3, 1) - .16; tr3 = L(3, 2) - .12; co3 = L(3, 3) - .12; sc3 = L(3, 4) - .12; li3 = L(3, 5) - .12; ad3 = L(3, 6) - .12; re3 = L(3, 7) - .12; pl3 = L(3, 10) - .14; st3 = L(3, 11) - .12
ASK = "Make me the worst game ever. On purpose!"
Z = lambda t, a, x, y, z: lambda im, tt: zoom(im, 1 + (z - 1) * ease((tt - a) / .45), x, y)


def ask3(t):
    im = board(t, lite(ORG, .55), "dots"); u = ease_back((t - as3) / .35, 1.2); n = int(len(ASK) * ease_out(0) + max(0, (t - as3 - .2)) * 18); se = w3(0, "purpose") + .1; paste_c(im, prompt_box(ASK, n, t, 1360, 380, t - se if t > se else None), W / 2, lerp(1500, 430, u), 1, 1, -1); put(im, spr("scared", 330), t, as3 + .9, 1530, 760, rot=8); return im


def store(t, v, img_, t0, name="POTATO GAME", n="1 million votes"):
    """Page of the game in an invented store."""
    im = board(t, lite(SKY, .5), "stripes"); c = paper(1560, 800, PAPER, 44, INK, ew=9); d = ImageDraw.Draw(c); d.rounded_rectangle([9, 9, 1551, 96], 36, fill=GREEN); d.rectangle([9, 56, 1551, 96], fill=GREEN); d.text((56, 54), "GAME SHOP", font=font(46), fill=WHITE, anchor="lm"); d.text((1504, 54), "(not a real shop)", font=font(38, "g"), fill=WHITE, anchor="rm"); q = Image.open(os.path.join(HERE, "build", "sprites", img_ + ".png")).convert("RGBA"); q.thumbnail((250, 230)); d.rounded_rectangle([56, 136, 356, 416], 40, fill=lite(YEL, .3), outline=INK, width=7); c.alpha_composite(q, (206 - q.width // 2, 276 - q.height // 2)); d.text((400, 190), name, font=font(84), fill=INK, anchor="lm"); c.alpha_composite(stars_row(v, 92), (398, 246)); d.text((950, 306), f"{v:.1f}", font=font(92), fill=RED if v < 2 else GREEN, anchor="lm"); d.text((402, 392), n, font=font(40, "f"), fill=GRAY, anchor="lm"); d.rounded_rectangle([1210, 150, 1490, 250], 40, fill=GREEN, outline=INK, width=7); d.text((1350, 200), "FREE", font=font(58), fill=WHITE, anchor="mm"); return im, c


def review(who, txt, v, col):
    key = ("rev", who, txt)
    if key not in _st:
        im = paper(1300, 270, lite(col, .72), 34, INK, ew=6); d = ImageDraw.Draw(im); d.ellipse([34, 44, 164, 174], fill=col, outline=INK, width=6); d.text((99, 110), who[0], font=font(74), fill=WHITE, anchor="mm"); d.text((200, 66), who, font=font(40, "f"), fill=GRAY, anchor="lm"); im.alpha_composite(stars_row(v, 42), (1020, 40)); f = font(56, "f"); w_ = txt.split(" "); L_ = [""]
        for q in w_:
            if f.getlength(L_[-1] + " " + q) > 1050: L_.append(q)
            else: L_[-1] = (L_[-1] + " " + q).strip()
        [d.text((200, (140 if len(L_) > 1 else 164) + i * 64), l, font=f, fill=INK, anchor="lm") for i, l in enumerate(L_)]; _st[key] = shadowed(im, 14, .3, 12)
    return _st[key]


def revs3(t):
    im, c = store(t, .1, "old", re3); u = ease_back((t - re3) / .35, 1.1); y = lerp(1500, 520, u) - 300 * ease((t - L(3, 8) + .2) / .4); paste_c(im, c, W / 2, y, 1); put(im, review("Tim, 9", "I want my money back. The game is free.", .2, RED), t, L(3, 8) - .1, W / 2 - 60, 520, rot=-2); put(im, review("Grandson_12", "My grandma cried.", .2, VIO), t, L(3, 9) - .1, W / 2 + 80, 730, rot=2); return im


def plan3(t):
    im = board(t, lite(GREEN, .5), "check"); c = taped(paper(1240, 830, PAPER, 26, None, lines=True), ((.5, .01, -2),), w=280); paste_c(im, c, W / 2 - 100, lerp(1600, 480, ease_back((t - pl3) / .35, 1.1)), 1, 1, -2); put(im, ktext("THE PLAN", 104, RED, INK, 7), t, pl3 + .3, W / 2 - 100, 140, rot=-3); a = w3(10, "Eight") - .1
    for i in range(8):
        nm, col = FIX[i + 1]; x, y = 480 + (i // 4) * 560, 270 + (i % 4) * 142; T = ktext(f"{i + 1}. {nm}", 66, col, INK, 5); u = pop(t, a + i * .13); paste_c(im, T, x + 160, y, u, 1, -2)
    put(im, spr("smile", 420), t, pl3 + .5, 1660, 700, rot=6); return im


SC[3] = [V(0, as3, "s0", 0), B(as3, wo3, ask3, cut="blocks"), V(wo3, tr3, "s0", 1.2, cut="punch"), V(tr3, co3, "t0", .2, cut="whip_l"), V(co3, sc3, "c0", .2, cut="circle"), V(sc3, li3, "s0", 1.0, cut="punch", fx=lambda im, t: zoom(im, 1 + 1.9 * ease((t - sc3 - .15) / .5), 0, 0)), V(li3, ad3, "s0", 2.0, cut="tear", fx=lambda im, t: zoom(im, 3.0, 0, 90)), V(ad3, re3, "s0", 2.0, cut="whip_r", fx=lambda im, t: zoom(im, 1.6 + 1.3 * ease((t - w3(6, "close") + .1) / .5), 1800, 780)), B(re3, pl3, revs3, cut="photo"), B(pl3, st3, plan3, cut="bounce"), V(st3, E_(3), "h0p", .5, 1.0, cut="star")]


def ov3(img, t, once):
    if t < as3: word(img, "HOW BAD?", t, w3(0, "bad") - .1, W / 2, 210, 99, 170, YEL, -4); once(w3(0, "bad") - .1, "pop")
    once(as3 + .2, "type"); once(as3 + 1.3, "type"); once(w3(0, "purpose") + .1, "enter")
    if wo3 < t < tr3: word(img, "GOOD AT BEING BAD", t, w3(1, "good") - .05, W / 2, 170, 99, 118, RED, -3)
    once(w3(1, "good"), "stamp")
    if tr3 < t < co3: put(img, note("this is a tree.", 80), t, w3(2, "say") - .05, 1420, 260, rot=5); arrow(img, 1200, 330, 1010, 440, (t - w3(2, "say") - .2) / .3)
    once(w3(2, "say"), "paper"); once(w3(2, "tree"), "wrong")
    if co3 < t < sc3: put(img, note("yummy. undefined.", 76), t, w3(3, "undefined") - .1, 1380, 230, rot=-4)
    once(w3(3, "undefined") - .1, "error")
    if sc3 < t < li3: circle_mark(img, 640, 215, 545, 108, (t - w3(4, "not")) / .4); put(img, note("NaN = Not a Number", 78), t, w3(4, "number") - .1, 1350, 520, rot=4)
    once(w3(4, "not"), "pen"); once(w3(4, "number"), "error")
    if li3 < t < ad3: circle_mark(img, 510, 425, 420, 105, (t - w3(5, "minus")) / .35); word(img, "HOW?!", t, w3(5, "lives") - .05, 1400, 560, 99, 170, YEL, 6)
    once(w3(5, "minus"), "pen"); once(w3(5, "lives"), "pop")
    if ad3 < t < re3: put(img, note("tiny X  (for ants)", 78), t, w3(6, "ants") - .1, 760, 330, rot=-4)
    once(ad3 + .3, "ad"); once(w3(6, "ants"), "squeak"); once(re3, "paper"); once(L(3, 8) - .1, "pop"); once(w3(8, "free"), "sad"); once(L(3, 9) - .1, "pop"); once(w3(9, "cried"), "cry"); once(pl3 + .3, "stamp"); [once(w3(10, "Eight") - .1 + i * .13, "tick") for i in range(8)]
    if t > st3: word(img, "THE POTATO STAYS", t, w3(11, "potato") - .05, W / 2, 190, 99, 140, GREEN, -3)
    once(w3(11, "stays"), "stamp"); return img


OV[3] = ov3
# ======================================================================== 4  CONTROLS
w4 = lambda i, w, k=0: W_(4, i, w, k); c4 = L(4, 1) - .2; m4 = w4(1, "Two") - .1; d1, d2 = w4(2, "Delete"), w4(2, "Delete", 1); fw = L(4, 3) - .16; jm = L(4, 4) - .16; cat = w4(4, "My") - .12; bn = L(4, 5) - .16; ye = L(4, 6) - .42


def code4(t):
    im = board(t, lite(YEL, .5), "check"); a = "-" if t < d1 + .12 else ""; b = "-" if t < d2 + .12 else ""; hi = {1: (255, 214, 206) if a else (206, 240, 196), 2: (255, 214, 206) if b else (206, 240, 196)} if t > m4 else None
    ln = ["// move the potato", f"player.x = {a}key.right * speed;", f"player.z = {b}key.up * speed;", "// (looks fine to me)"]; cur = (2, 12) if t > d1 + .2 else (1, 12) if t > d1 - .4 else None; u = ease_back((t - c4) / .35, 1.1); k = ease((t - m4 + .1) / .5); paste_c(im, code_paper(ln, t, 1240, size=46, hi=hi, cur=cur), W / 2 - 150 * (1 - k) + 0 * k, lerp(1500, 420, u), 1 + .16 * k, 1, -1)
    if m4 < t:
        for y, q, s in ((403, d1, 1), (490, d2, 2)): circle_mark(im, 720, y, 40, 38, ((t - m4 - .15 * s) / .3) if t < q + .1 else 0)
    put(im, spr("angry" if t < d2 else "smile", 330), t, c4 + .3, 1660, 800, rot=5); return im


def ruler(img, x, y0, h, u):
    d = ImageDraw.Draw(img); y1 = y0 - h * u; d.rounded_rectangle([x, y1, x + 120, y0], 10, fill=YEL, outline=INK, width=6)
    for i in range(int(h * u / 30)): d.line([(x, y0 - 30 * (i + 1)), (x + (62 if i % 5 == 4 else 34), y0 - 30 * (i + 1))], fill=INK, width=5)


def cat4(t):
    """The sleeping cat dreams and jumps higher than the potato."""
    im = board(t, lite(PINK, .5), "dots"); q = (t - cat) % 1.25; h = 250 * max(0, math.sin(math.pi * min(1, max(0, (q - .3) / .6)))) if t > cat + .3 else 0; k = 1.5; S = Image.new("RGBA", (900, 620), (0, 0, 0, 0)); d = ImageDraw.Draw(S); C, C2 = (244, 164, 84), (214, 124, 50); br = 8 * math.sin(t * 3)
    d.arc([600, 250, 830, 520], 250, 80, fill=INK, width=62); d.arc([607, 257, 823, 513], 252, 78, fill=C, width=46); d.ellipse([150, 210 - br, 730, 540], fill=INK); d.ellipse([162, 222 - br, 718, 528], fill=C)
    for x in (430, 520, 610): d.arc([x, 215 - br, x + 80, 400], 200, 330, fill=C2, width=20)
    d.polygon([(120, 220), (130, 100), (220, 180)], fill=C, outline=INK, width=11); d.polygon([(270, 180), (360, 100), (370, 230)], fill=C, outline=INK, width=11); d.ellipse([90, 160, 400, 430], fill=INK); d.ellipse([102, 172, 388, 418], fill=C)
    for x in (165, 275): d.arc([x, 262, x + 58, 312], 10, 170, fill=INK, width=9)
    d.polygon([(232, 322), (262, 322), (247, 340)], fill=PINK, outline=INK); d.arc([212, 332, 248, 362], 0, 170, fill=INK, width=7); d.arc([246, 332, 282, 362], 10, 180, fill=INK, width=7); d.ellipse([300, 470, 430, 545], fill=C, outline=INK, width=10); y = 610 - h; e = ImageDraw.Draw(im); w = 330 - h * .4; e.ellipse([W / 2 - w, 850, W / 2 + w, 905], fill=shade(lite(PINK, .5), .86)); paste_c(im, S, W / 2 + 40, y, 1, 1, 0); [paste_c(im, ktext("z", 80 + 24 * i, SKY, INK), 720 - 70 * i, 380 - h - 80 * i + 10 * math.sin(t * 3 + i), pop(t, cat + .2 + .2 * i)) for i in range(3)]; put(im, note("jumps higher.\nasleep.", 76), t, cat + .9, 1500, 260, rot=6); return im


def jump4(t):
    im = board(t, lite(SKY, .5), "stripes"); tx = "0.12" if t < bn + .45 else ("0.1", "0.", "0", "", "6", "6.", "6.0")[min(6, int((t - bn - .45) / .1))]; ln = ["// jump height in meters", f"player.jump = {tx};"]; paste_c(im, code_paper(ln, t, 1240, "jump.js", 54, {1: (206, 240, 196) if t > bn + .9 else (255, 236, 170)}, cur=(1, 14 + len(tx))), W / 2, lerp(1500, 420, ease_back((t - bn) / .33, 1.1)), 1.08, 1, 1); word(im, "BIGGER!", t, w4(5, "bigger"), 1480, 700, 99, 140, RED, -6); put(im, spr("wave", 330), t, bn + .3, 380, 790, rot=-5); return im


SC[4] = [B(0, c4, lambda t: fix_card(1, t)), B(c4, fw, code4, cut="blocks"), V(fw, jm, "c4f", .1, cut="star"), V(jm, cat, "h0j", .55, cut="tear"), B(cat, bn, cat4, cut="circle"), B(bn, ye, jump4, cut="whip_l"), V(ye, E_(4), "c4j", .05, cut="punch")]


def ov4(img, t, once):
    fixsfx(once); once(c4 + .1, "paper"); once(c4 + .5, "type"); once(m4 + .15, "pen"); once(m4 + .3, "pen"); once(d1 + .1, "erase"); once(d2 + .1, "erase"); once(d2 + .35, "ding")
    if fw < t < jm: paste_c(img, key_im("W", ease((t - fw - .25) / .1)), 260, 780); word(img, "FORWARD!", t, w4(3, "forward", 0) + .3, 1380, 220, 99, 130, GREEN, 4); once(fw + .25, "key"); once(fw + .6, "steps"); once(w4(3, "happy"), "cheer")
    if jm < t < cat: ruler(img, 1190, 940, 520, ease_out((t - jm - .1) / .35)); word(img, "12 cm", t, w4(4, "Twelve") - .05, 1500, 640, 99, 130, RED, 5); once(jm + .1, "zip"); once(w4(4, "Twelve"), "sad"); once(jm + 1.45, "tinyjump")
    once(cat + .3, "snore"); once(cat + 1.55, "meow"); once(bn + .4, "type"); once(w4(5, "bigger"), "stamp")
    if t > ye:
        for k_, s in ((.45, "jump"), (2.15, "jump"), (2.62, "jump2"), (4.15, "jump"), (4.6, "jump2")): once(ye + k_, s)
        word(img, "DOUBLE JUMP!", t, w4(6, "double"), 1400, 230, E_(4) - 2.0, 118, YEL, -4); rate(img, t, E_(4) - 1.9, 1, once)
    return img


OV[4] = ov4
# ======================================================================== 5  CAMERA
w5 = lambda i, w, k=0: W_(5, i, w, k); in5 = L(5, 1) - .2; un5 = L(5, 3) - .12; bi5 = w5(3, "sometimes", 1) - .12; ti5 = L(5, 4) - .14; se5 = L(5, 5) - 1.35


def camera_im(size=230):
    key = ("camera", size)
    if key not in _st:
        k = 2; S = size * k; im = Image.new("RGBA", (int(S * 1.5), int(S * 1.15)), (0, 0, 0, 0)); d = ImageDraw.Draw(im); w = int(S * .045)
        for x, r in ((.42, .22), (.86, .17)): d.ellipse([S * (x - r), S * (.24 - r), S * (x + r), S * (.24 + r)], fill=(90, 96, 120), outline=INK, width=w); d.ellipse([S * (x - .06), S * .18, S * (x + .06), S * .30], fill=PAPER, outline=INK, width=w // 2)
        d.polygon([(S * 1.08, S * .62), (S * 1.42, S * .42), (S * 1.42, S * 1.0), (S * 1.08, S * .82)], fill=SKY, outline=INK, width=w); d.rounded_rectangle([S * .16, S * .40, S * 1.12, S * 1.06], S * .1, fill=RED, outline=INK, width=w); d.ellipse([S * .28, S * .54, S * .52, S * .78], fill=WHITE, outline=INK, width=w // 2); d.ellipse([S * .36, S * .60, S * .48, S * .72], fill=INK); d.ellipse([S * .62, S * .54, S * .86, S * .78], fill=WHITE, outline=INK, width=w // 2); d.ellipse([S * .70, S * .60, S * .82, S * .72], fill=INK); d.arc([S * .46, S * .74, S * .70, S * .94], 10, 170, fill=INK, width=w // 2); im = im.resize((im.width // k, im.height // k), Image.LANCZOS); _st[key] = sticker(im, 8)
    return _st[key]


def tie5(t):
    """Potato on the right, the camera follows it on a rope."""
    im = board(t, lite(SKY, .45), "dots"); d = ImageDraw.Draw(im); o = -(t * 420) % 240; d.rectangle([0, 800, W, H], fill=lite(GREEN, .2)); [d.rectangle([x + o - 240, 800, x + o - 120, 826], fill=GREEN) for x in range(0, W + 480, 240)]; d.line([(0, 800), (W, 800)], fill=INK, width=8); tie = ease_back((t - w5(4, "ties")) / .35, 1.4); px, py = 1420, 640; cx, cy = lerp(-300, 470, ease_out((t - ti5) / .4)), 300 + 14 * math.sin(t * 5); up = ease((t - w5(4, "Five") + .1) / .35); bk_ = ease((t - w5(4, "Ten") + .1) / .4)
    if tie > .02: P = [(lerp(cx + 130, px - 60, i / 20 * min(1, tie)), lerp(cy + 40, py - 60, i / 20 * min(1, tie)) + 90 * math.sin(math.pi * i / 20) * (1 + .15 * math.sin(t * 8))) for i in range(21)]; d.line(P, fill=INK, width=22, joint="curve"); d.line(P, fill=ORG, width=12, joint="curve")
    if up > 0: d.line([(cx, 780), (cx, 780 - (780 - 430) * up)], fill=RED, width=10); [d.line([(cx - 26, y), (cx + 26, y)], fill=RED, width=10) for y in (780, 780 - 350 * up)]
    if bk_ > 0: d.line([(px, 860), (px - (px - cx) * bk_, 860)], fill=RED, width=10); [d.line([(x, 834), (x, 886)], fill=RED, width=10) for x in (px, px - (px - cx) * bk_)]
    paste_c(im, spr("run" + str(int(t * 14) % 8), 330), px, py + 8 * abs(math.sin(t * 14))); paste_c(im, camera_im(), cx, cy, 1, 1, 5 * math.sin(t * 4)); word(im, "5 m up", t, w5(4, "Five") + .1, cx + 230, 600, 99, 84, YEL, -4); word(im, "10 m back", t, w5(4, "Ten") + .1, 960, 700, 99, 84, YEL, 3); word(im, "SMOOTH", t, w5(4, "smooth") - .1, 960, 190, 99, 140, GREEN, -4); return im


def dark5(im, t, c={}):
    """Inside of the potato: soft brown walls come nearer, then it gets dark."""
    if "m" not in c: m = Image.new("L", (W // 4, H // 4), 255); ImageDraw.Draw(m).ellipse([60, 34, 420, 214], fill=0); c["m"] = m.filter(ImageFilter.GaussianBlur(16)).resize((W, H), Image.BILINEAR)
    a, b = ease((t - w5(1, "Inside") + .1) / .4), ease((t - w5(2, "dark") + .1) / .3)
    if a > 0: im = Image.composite(Image.new("RGB", (W, H), (150, 104, 58)), im, c["m"].point(lambda v: int(v * a)))
    return dim(im, .66 * b, (52, 32, 18))


SC[5] = [B(0, in5, lambda t: fix_card(2, t)), V(in5, un5, "b5i", 0, cut="circle", fx=lambda im, t: dark5(im, t)), V(un5, bi5, "b5u", 0, cut="down"), V(bi5, ti5, "b5b", 0, cut="up"), B(ti5, se5, tie5, cut="blocks"), V(se5, E_(5), "b5f", 0, cut="star")]


def ov5(img, t, once):
    fixsfx(once)
    if in5 < t < un5: put(img, note("you are here", 80), t, w5(1, "here") - .05, 1360, 250, un5 - .1, 5); word(img, "INSIDE?!", t, w5(1, "Inside") + .1, 640, 240, L(5, 2) - .2, 140, YEL, -5); [paste_c(img, ktext("~", 130, (255, 214, 120), INK), 520 + i * 200, 560 - 60 * ((t * .7 + i * .3) % 1), pop(t, w5(2, "smells") + .1 * i), 1, 80) for i in range(5)] if t > w5(2, "smells") else None; put(img, note("mmm. fries.", 84), t, w5(2, "fries") - .1, 1000, 330, un5 - .1, -4)
    once(w5(1, "here"), "paper"); once(w5(1, "Inside"), "pop"); once(L(5, 2), "muffled"); once(w5(2, "fries"), "sizzle")
    if un5 < t < bi5: put(img, note("hello, floor", 78), t, w5(3, "floor") - .1, 1350, 260, rot=4)
    if bi5 < t < ti5: word(img, "BIRD MODE", t, w5(3, "bird") - .1, W / 2, 200, 99, 130, SKY, 4)
    once(un5, "whoosh"); once(bi5, "whoosh"); once(w5(3, "bird"), "bird"); once(ti5 + .1, "motor"); once(w5(4, "ties"), "rope"); once(w5(4, "Five") + .1, "tick"); once(w5(4, "Ten") + .1, "tick"); once(w5(4, "smooth"), "magic"); once(se5 + .8, "whoosh")
    if t > se5: word(img, "I CAN SEE!", t, w5(5, "see") - .05, W / 2, 250, L(5, 6) - .35, 130, GREEN, -3)
    a = w5(6, "Oh") - .05
    if t > a: word(img, "OH NO.", t, a, W / 2, 330, 99, 200, RED, -6)
    once(w5(5, "see"), "cheer"); once(a, "fail")
    if t > se5: rate(img, t, L(5, 6) - .98, 2, once)
    return img


OV[5] = ov5
# ======================================================================== 6  WORLD
w6 = lambda i, w, k=0: W_(6, i, w, k); fl6 = L(6, 1) - .22; T3 = [w6(2, "Three"), w6(2, "Two"), w6(2, "One", 1)]; sw = 10.74; gr = L(6, 3) - .12; se6 = L(6, 4) - .12; tr6 = w6(4, "The", 1) - .1; gy6 = L(6, 5) - .12; wm = L(6, 6) - .16; pp = w6(6, "Made") - .1
SC[6] = [B(0, fl6, lambda t: fix_card(3, t)), V(fl6, sw, "w6a", fl6, cut="bounce"), V(sw, gr, "w6b", sw, cut="none", fx=lambda im, t: flash(im, t, sw, .22, WHITE, .9)), V(gr, se6, "w6g", .1, cut="punch"), V(se6, tr6, "w6s", .2, cut="up"), V(tr6, gy6, "w6t", .2, cut="circle"), V(gy6, wm, "w6m0", .3, cut="tear"), V(wm, E_(6), "w6m", .3 + wm - gy6, cut="star")]


def ov6(img, t, once):
    fixsfx(once)
    if fl6 < t < L(6, 2): put(img, note("ERROR: picture not found", 84, ink=RED), t, w6(1, "picture") - .1, W / 2, 230, L(6, 2) - .2, -2); word(img, "PLANET NOT FOUND", t, w6(1, "planet") - .1, W / 2, 470, L(6, 2) - .2, 116, RED, 3)
    once(w6(1, "picture"), "error"); once(w6(1, "planet"), "error")
    for i, (a, c) in enumerate(zip(T3, (RED, YEL, GREEN))):
        b = T3[i + 1] - .05 if i < 2 else sw
        if a - .05 < t < b: paste_c(img, ktext(str(3 - i), 420, c, INK, white=16), W / 2, H / 2 - 40, pop(t, a - .05, .22), 1, (-6, 5, -3)[i])
        once(a - .04, "count3")
    if sw < t < gr: bits(img, t, sw, W / 2, H / 2, 90, 4, 2000, 1.6); img = shake(img, t, sw, .6, 14); word(img, "HELLO, WORLD!", t, sw + 1.5, W / 2, 170, gr - .15, 140, YEL, -3)
    once(sw - .75, "riser"); once(sw, "bigpop"); once(sw + .3, "popping"); once(sw + 1.5, "tada")
    if gr < t < se6: n = ease((t - w6(3, "Twenty-six") + .1) / .9); put(img, ktext(f"{int(26000 * n):,}", 170, GREEN, INK, white=10), t, w6(3, "Twenty-six") - .1, 1370, 200, rot=3); put(img, note("pieces of grass", 72), t, w6(3, "pieces") - .1, 1370, 370, rot=-3)
    once(w6(3, "Twenty-six"), "count"); once(w6(3, "wind"), "whoosh"); once(se6 + .1, "splash")
    if tr6 < t < gy6: word(img, "BROCCOLI", t, w6(4, "broccoli") - .05, W / 2, 190, 99, 140, GREEN, -4)
    once(w6(4, "broccoli"), "pop")
    if gy6 < t < wm: word(img, "?", t, w6(5, "building"), 1350, 330, 99, 300, YEL, 10)
    once(w6(5, "building"), "pop")
    if t > wm: put(img, note("pepper grinder", 80), t, w6(6, "pepper") - .1, 1540, 330, rot=5); arrow(img, 1290, 380, 1030, 420, (t - w6(6, "pepper") - .1) / .3); rate(img, t, E_(6) - 1.8, 3, once)
    once(wm, "magic"); once(w6(6, "pepper"), "pepper"); return img


OV[6] = ov6
# ======================================================================== 7  HERO
w7 = lambda i, w, k=0: W_(7, i, w, k); ol7 = L(7, 1) - .2; ey = w7(2, "Eyes") + .02; ne7 = ey - .25; ru7 = L(7, 4) - .16; gl7 = w7(4, "He", 1) - .1; sl7 = w7(4, "playing") + .1; bt7 = L(7, 6) - .14; ps = L(7, 6, 1) + .42


def button7(t):
    im = board(t, lite(VIO, .5), "rays"); d = ImageDraw.Draw(im); dn = ease((t - ps + .12) / .1); z = 1 + .02 * math.sin(t * 9); cx, cy = W / 2, 560
    d.ellipse([cx - 420, cy - 60, cx + 420, cy + 260], fill=INK); d.ellipse([cx - 404, cy - 48, cx + 404, cy + 230], fill=YEL); [d.pieslice([cx - 404, cy - 48, cx + 404, cy + 230], a, a + 15, fill=INK) for a in range(0, 360, 30)]; d.ellipse([cx - 330, cy - 20, cx + 330, cy + 200], fill=INK); y = 100 * (1 - dn) + 16; d.ellipse([cx - 280, cy - 10, cx + 280, cy + 170], fill=shade(RED, .6)); d.rectangle([cx - 280, cy + 80 - y, cx + 280, cy + 80], fill=shade(RED, .6)); d.ellipse([cx - 280, cy - 10 - y, cx + 280, cy + 170 - y], fill=RED, outline=INK, width=9); d.ellipse([cx - 190, cy + 14 - y, cx + 30, cy + 64 - y], fill=lite(RED, .5)); word(im, "SECRET BUTTON", t, w7(6, "secret") - .1, W / 2, 210, 99, 140, YEL, -3); put(im, note("do NOT press", 80), t, w7(6, "button") + .05, 1520, 420, rot=8); k = ease((t - ps + .55) / .45); paste_c(im, cursor(190), lerp(1700, cx + 60, k), lerp(1000, cy + 60 - y + 40, k)); return im


SC[7] = [B(0, ol7, lambda t: fix_card(4, t)), V(ol7, ne7, "p7o", .2, cut="whip_l"), V(ne7, ru7, "p7n", 0, cut="punch", fx=lambda im, t: flash(im, t, ne7, .2)), V(ru7, gl7, "p7r", .5, cut="tear"), V(gl7, sl7, "p7g", .75, cut="up"), V(sl7, bt7, "p7s", 0, cut="circle"), B(bt7, ps, button7, cut="blocks"), V(ps, E_(7), "p7d", .2, cut="star")]


def ov7(img, t, once):
    fixsfx(once)
    if ol7 < t < ne7: arrow(img, 1360, 300, 1120, 430, (t - w7(1, "like")) / .3); put(img, note("this?!", 100), t, w7(1, "like") - .1, 1500, 240, rot=6)
    once(w7(1, "like"), "tuba"); G_ = [("EYES", ey, 480, 300, SKY), ("ARMS", w7(2, "Arms"), 1450, 360, GREEN), ("BOOTS", w7(2, "Boots"), 470, 720, RED), ("CAPE", w7(2, "cape") - .05, 1450, 700, YEL)]
    if ne7 < t < ru7: [word(img, s + "!", t, a, x, y, L(7, 3) - .2, 104, c, r) for (s, a, x, y, c), r in zip(G_, (-6, 6, 5, -5))]; m = L(7, 3); T = pop(t, m + .15); paste_c(img, ktext("SIR SPUD", 220, YEL, INK, white=12), W / 2, 200, T, 1, -3); bits(img, t, m + .3, W / 2, 260, 60, 8, 1500, 1.4)
    [once(a + .02, "pop") for _, a, *_r in G_]; once(L(7, 3) + .15, "tada"); once(ru7 + .1, "steps"); once(gl7 + .4, "whoosh"); once(sl7 + .7, "snore"); once(sl7 + 1.9, "snore")
    if sl7 < t < bt7: [paste_c(img, ktext("z", 90 + 40 * i, SKY, INK), 1180 + 90 * i, 480 - 120 * i + 14 * math.sin(t * 3 + i), pop(t, sl7 + .8 + .3 * i), 1, 10) for i in range(3)]
    once(w7(6, "secret"), "stamp"); once(ps - .05, "bigbutton")
    if t > ps:
        rain(img, t, ps, 3, 80, 9); [paste_c(img, tune_im(c), x + 40 * math.sin(t * 4 + i), y + 30 * math.cos(t * 5 + i), pop(t, ps + .2 * i), 1, 16 * math.sin(t * 6 + i)) for i, (x, y, c) in enumerate(((330, 300, RED), (1560, 330, GREEN), (260, 640, SKY), (1640, 640, YEL)))]; rate(img, t, E_(7) - 1.8, 4, once)
    return img


def tune_im(col):
    """Music note sticker."""
    key = ("tune", col)
    if key not in _st:
        k = 3; im = Image.new("RGBA", (130 * k, 160 * k), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        for g, c in ((9 * k, INK), (0, col)): d.ellipse([18 * k - g, 104 * k - g, 58 * k + g, 136 * k + g], fill=c); d.ellipse([80 * k - g, 92 * k - g, 118 * k + g, 124 * k + g], fill=c); d.rectangle([48 * k - g, 34 * k - g, 58 * k + g, 120 * k], fill=c); d.rectangle([108 * k - g, 22 * k, 118 * k + g, 108 * k], fill=c); d.polygon([(48 * k - g, 34 * k - g), (118 * k + g, 20 * k - g), (118 * k + g, 44 * k + g), (48 * k - g, 58 * k + g)], fill=c)
        _st[key] = sticker(im.resize((130, 160), Image.LANCZOS), 7)
    return _st[key]


OV[7] = ov7
# ======================================================================== 8  LOADING
w8 = lambda i, w, k=0: W_(8, i, w, k); nn = w8(1, "Ninety-nine") if any(x[2].lower().startswith("ninety-nine") for x in word_times(8, 1)) else L(8, 1); st8 = L(8, 2) - .05; sb8 = w8(2, "subscribe") - .15; pr8 = sb8 + 1.05; hu = L(8, 3) - .05


def load8(t):
    ok = t > hu; bad = st8 < t < hu; im = board(t, lite(GREEN if ok else ORG if bad else SKY, .45), "rays" if ok else "stripes"); T = "DONE!" if ok else "STUCK!" if bad else "LOADING" + "." * (1 + int(t * 3) % 3); paste_c(im, ktext(T, 170, GREEN if ok else RED if bad else YEL, INK, white=10), W / 2, 190, pop(t, hu if ok else st8 if bad else .05, .25), 1, -3); v = 99 * ease_out((t - .3) / max(.2, nn - .1)) if not ok else 100; x0, x1, y0 = 260, 1660, 640; d = ImageDraw.Draw(im); sx = 8 * math.sin(t * 60) if bad and t < st8 + .5 else 0
    d.rounded_rectangle([x0 - 14 + sx, y0 - 14, x1 + 14 + sx, y0 + 124], 66, fill=INK); d.rounded_rectangle([x0 + sx, y0, x1 + sx, y0 + 110], 54, fill=PAPER); xe = x0 + max(110, (x1 - x0) * v / 100 - (22 if not ok else 0)); d.rounded_rectangle([x0 + sx, y0, xe + sx, y0 + 110], 54, fill=GREEN if ok else RED if bad else YEL); o = int(t * 60) % 60 if not bad else 0; [d.polygon([(x + 18, y0 + 100), (x + 46, y0 + 10), (x + 68, y0 + 10), (x + 40, y0 + 100)], fill=mix(GREEN if ok else RED if bad else YEL, WHITE, .3)) for x in range(int(x0) + 10 + o, int(xe) - 90, 60)]; paste_c(im, ktext(f"{int(v)}%", 84, WHITE, INK), (x0 + x1) / 2 + sx, y0 + 52); px = xe - 40
    paste_c(im, spr("front" if ok else "scared" if bad else "run" + str(int(t * 14) % 8), 290), px + sx + (0 if not ok else -20), y0 - 150 - (60 * abs(math.sin(t * 9)) if ok else 0)); return im


def ov8(img, t, once):
    if sb8 - .05 < t < hu + .4:
        u = ease_back((t - sb8 + .05) / .3); dn = max(0, 1 - abs(t - pr8) / .16); on = t > pr8; paste_c(img, toy("SUBSCRIBED!" if on else "SUBSCRIBE", 110, GRAY if on else RED, dn), W / 2, lerp(1300, 440, u) if t < hu else 440 - 900 * ease_in((t - hu) / .35), (1 + .03 * math.sin(t * 9)) if not on else 1); k = ease((t - sb8 - .3) / .5); paste_c(img, cursor(120), lerp(1700, 1230, k), lerp(980, 500, k) + 12 * dn) if t < hu else None; bits(img, t, pr8, W / 2, 440, 44, 6)
    if t > hu: rain(img, t, hu, 7, 90); word(img, "THANK YOU!", t, w8(3, "Thank") - .05, W / 2, 440, 99, 130, YEL, 4)
    once(.35, "count"); once(st8, "error"); once(st8 + .1, "powerdown"); once(sb8, "swoosh"); once(pr8, "click"); once(pr8 + .04, "ding"); once(hu, "tada"); once(w8(3, "Thank"), "cheer"); return img


SC[8] = [B(0, E_(8), load8)]; OV[8] = ov8
# ======================================================================== 9  ENEMIES
w9 = lambda i, w, k=0: W_(9, i, w, k); bx9 = L(9, 1) - .2; q9 = L(9, 2) - .16; fk = L(9, 3) - .14; ch9 = L(9, 5) - .14; jo = L(9, 6) - .7 - 1.63; bu9 = L(9, 7) - .13
SC[9] = [B(0, bx9, lambda t: fix_card(5, t)), V(bx9, q9, "e9b", .3, cut="bounce"), V(q9, fk, "e9q", 0, cut="tear"), V(fk, ch9, "e9f", .2, cut="punch", fx=lambda im, t: zoom(shake(im, t, fk, .5, 18), 1 + .55 * ease((t - w9(4, "little") + .2) / .5), 960, 760)), V(ch9, jo, "e9c", .3, cut="whip_r"), V(jo, bu9, "e9s", 0, cut="blocks"), V(bu9, E_(9), "e9k", 0, cut="circle")]


def ov9(img, t, once):
    fixsfx(once)
    if bx9 < t < q9: put(img, note("speed: grandma / 2", 78), t, w9(1, "grandma") - .3, 1400, 210, q9 - .1, 4); word(img, "I DIDN'T EVEN TOUCH IT!", t, w9(1, "without"), W / 2, 190 + 150, 99, 92, RED, -3)
    once(w9(1, "grandma"), "paper"); once(w9(1, "without"), "fail")
    if q9 < t < fk: put(img, ktext("?", 260, YEL, INK, white=12), t, w9(2, "afraid") - .05, 1440, 300, rot=8 * math.sin(t * 3)); put(img, ktext("?", 180, SKY, INK, white=12), t, w9(2, "potato"), 520, 330, rot=-12)
    once(w9(2, "afraid"), "pop"); once(w9(2, "potato"), "pop"); once(L(9, 2, 1) + .1, "drum")
    if fk < t < ch9: word(img, "FORKS!", t, fk + .12, W / 2, 170, L(9, 4) - .1, 210, RED, -5); put(img, note("cute shoes", 76), t, w9(4, "shoes") - .1, 1480, 480, rot=6)
    once(fk + .1, "clang"); once(w9(4, "shoes"), "squeak"); once(ch9 + .1, "steps"); once(ch9 + .9, "clink"); once(jo + 1.0, "jump"); once(jo + 1.63, "softbonk")
    if jo < t < bu9: word(img, "FLAT FORK", t, L(9, 6) - .04, W / 2, 190, 99, 140, YEL, -3); once(L(9, 6), "plate")
    if t > bu9: paste_c(img, spr("butter", 230), 330, 260, pop(t, w9(7, "butter") - .1), 1, 8 * math.sin(t * 3)); word(img, "BUTTER!", t, w9(7, "butter") - .05, 700, 230, 99, 140, YEL, -4); rate(img, t, E_(9) - 1.8, 5, once)
    once(w9(7, "butter"), "coin"); return img


OV[9] = ov9
# ======================================================================== 10  JUICE
w10 = lambda i, w, k=0: W_(10, i, w, k); a10 = 2.62; me = w10(1, "feels") + .25; ag = w10(2, "Boom") - .2 - 1.63; sl10 = L(10, 3) - .14; be = L(10, 4) - .1; af = L(10, 5) - .1; sp10 = L(10, 6) - .1; cb10 = L(10, 7) - .3; sb10 = sl10 + (1.63 - 1.45) / .5


def fun10(t):
    im = board(t, lite(GRAY, .5), "dots"); d = ImageDraw.Draw(im); cx, cy, R_ = W / 2, 640, 400; n = w10(1, "nothing") - .1
    for i, c in enumerate((RED, ORG, YEL, (170, 210, 80), GREEN)): d.pieslice([cx - R_, cy - R_, cx + R_, cy + R_], 180 + i * 36, 216 + i * 36, fill=c, outline=INK, width=7)
    d.pieslice([cx - 210, cy - 210, cx + 210, cy + 210], 178, 362, fill=PAPER, outline=INK, width=7); v = .5 * (1 - ease((t - me - .1) / .5)) + .025 + .012 * math.sin(t * 22); a = math.pi * (1 - v); d.line([(cx, cy), (cx + math.cos(a) * 340, cy - math.sin(a) * 340)], fill=INK, width=24); d.ellipse([cx - 40, cy - 40, cx + 40, cy + 40], fill=INK); paste_c(im, ktext("FUN", 100, INK, WHITE, 0, drop=0), cx, cy + 110); word(im, "NOTHING.", t, n, W / 2, 180, 99, 150, RED, -3); put(im, spr("scared", 340), t, me + .1, 1580, 720, rot=5); return im


def both10(ims, t):
    out = ims[1].copy(); out.paste(ims[0].crop((480, 0, 1440, H)), (0, 0)); out.paste(ims[1].crop((480, 0, 1440, H)), (960, 0)); ImageDraw.Draw(out).rectangle([952, 0, 968, H], fill=PAPER); return out


SC[10] = [B(0, a10, lambda t: fix_card(6, t)), V(a10, me, "j5", .2, cut="whip_l"), B(me, ag, fun10, cut="photo"), V(ag, sl10, "j6", 0, cut="tear"), V(sl10, be, "j6", 1.45, .5, cut="circle", fx=lambda im, t: zoom(im, 1.18, 960, 420)), V(be, af, "j5", .85, cut="blocks"), V(af, sp10, "j6", .75, cut="punch"), M(sp10, cb10, [V(sp10, cb10, "j5", .75), V(sp10, cb10, "j6", .75)], both10, cut="up"), V(cb10, E_(10), "j6c", 0, cut="star")]


def ov10(img, t, once):
    fixsfx(once); once(a10 + .8, "jump"); once(a10 + 1.43, "dull"); once(me, "swoosh"); once(w10(1, "nothing"), "sad"); once(ag + 1.0, "jump"); once(ag + 1.63, "bonkbig"); once(ag + 2.0, "coins")
    if ag + 1.63 < t < sl10: word(img, "GAME JUICE", t, w10(2, "juice") - .15, W / 2, 170, 99, 170, YEL, -4)
    once(w10(2, "juice"), "stamp"); once(sl10 + .05, "slowmo"); once(sb10, "slowhit")
    if sl10 < t < be:
        for i, (s, a, c) in enumerate((("1. TIME STOPS", w10(3, "stops"), SKY), ("2. SHAKE", w10(3, "shakes"), RED), ("3. STARS", w10(3, "Stars"), YEL), ("4. BUTTER!", w10(3, "butter"), GREEN))): word(img, s, t, a - .08, 390, 190 + i * 130, 99, 72, c, -3)
    [once(w10(3, s) - .06, "pop") for s in ("stops", "shakes", "Stars", "butter")]
    if be < t < af: put(img, ktext("BEFORE", 170, GRAY, INK, white=10), t, be + .06, W / 2, 180, rot=-3)
    if af < t < sp10: put(img, ktext("AFTER", 190, GREEN, INK, white=10), t, af + .06, W / 2, 180, rot=3)
    once(be + .78, "dull"); once(af + .88, "bonkbig"); once(af + 1.3, "coins"); once(sp10 + .88, "bonkbig")
    if sp10 < t < cb10: put(img, ktext("BEFORE", 100, GRAY, INK, white=8), t, sp10, 480, 140, rot=-3); put(img, ktext("AFTER", 100, GREEN, INK, white=8), t, sp10, 1440, 140, rot=3)
    if t > cb10: [once(cb10 + e, "bonk" + str(i + 1)) for i, e in enumerate((.57, 1.37, 2.2, 3.03))]; rate(img, t, E_(10) - 1.75, 6, once)
    return img


OV[10] = ov10
# ======================================================================== 11  LIGHT
w11 = lambda i, w, k=0: W_(11, i, w, k); g11 = L(11, 1) - .2; s11 = L(11, 2, 1) + .1; e11 = L(11, 3) - .1; rs = L(11, 4) - .1; wa = w11(4, "Shiny") - .1; ws = w11(4, "Warm") - .1; mv = L(11, 5) - .1; mi = L(11, 6) - .3


def slide11(ims, t):
    """Old picture left, new light comes in from the left with a paper edge."""
    x = int(W * ease((t - s11) / (e11 - s11))); out = ims[0]
    if x > 0: out = ims[0].copy(); out.paste(ims[1].crop((0, 0, x, H)), (0, 0)); d = ImageDraw.Draw(out); d.rectangle([x - 9, 0, x + 9, H], fill=PAPER) if x < W - 9 else None; paste_c(out, sticker(star_im(120), 8), x, H / 2, 1, 1, -t * 200) if x < W else None
    return out


def sun(size=210, c={}):
    if "im" not in c:
        k = 3; S = size * k; im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im); P = star_pts(S / 2, S / 2, S * .48, .74); P2 = [(S / 2 + math.cos(i * math.pi / 12) * S * (.48 if i % 2 else .36), S / 2 + math.sin(i * math.pi / 12) * S * (.48 if i % 2 else .36)) for i in range(24)]; d.polygon(P2, fill=(255, 166, 40)); d.ellipse([S * .2, S * .2, S * .8, S * .8], fill=YEL, outline=INK, width=S // 50); [d.ellipse([S * (x - .035), S * .40, S * (x + .035), S * .50], fill=INK) for x in (.40, .60)]; d.arc([S * .38, S * .46, S * .62, S * .66], 15, 165, fill=INK, width=S // 45); c["im"] = sticker(im.resize((size, size), Image.LANCZOS), 9)
    return c["im"]


SC[11] = [B(0, g11, lambda t: fix_card(7, t)), M(g11, rs, [V(g11, rs, "l6", 0), V(g11, rs, "l7", 0)], slide11, cut="bounce"), V(rs, wa, "r2", .3, cut="punch"), V(wa, ws, "l7w", .4, cut="up"), V(ws, mv, "l7", 6.0, cut="circle"), V(mv, mi, "l7s", 0, cut="tear"), V(mi, E_(11), "l7p", .2, cut="star")]


def ov11(img, t, once):
    fixsfx(once)
    if g11 < t < s11: word(img, "NO SHADOWS", t, w11(1, "shadows") - .1, 480, 200, s11 - .2, 104, RED, -4); put(img, note("floating!", 84), t, w11(1, "floating") - .1, 1450, 250, s11 - .2, 5)
    once(w11(1, "shadows"), "pop"); once(w11(1, "floating"), "paper"); once(s11, "slider"); once(e11 - .05, "wow"); once(e11 - .05, "ding")
    if e11 < t < rs: word(img, "WOW", t, e11, W / 2, 190, w11(3, "Only") - .2, 220, YEL, -4); word(img, "ONLY LIGHT", t, w11(3, "Only") - .05, W / 2, 180, 99, 130, SKY, 3)
    once(w11(3, "Only"), "pop")
    for a, b, s, c in ((rs, wa, "SHADOWS", VIO), (wa, ws, "WATER", SKY), (ws, mv, "SUN", YEL)):
        if a < t < b: word(img, s, t, a + .12, W / 2, 190, 99, 150, c, -3)
        once(a + .12, "stamp")
    if ws < t < mv: paste_c(img, sun(), 1500, 260, pop(t, ws + .2), 1, t * 30)
    if mv < t < mi: k = ease((t - mv - .3) / 3.2); paste_c(img, sun(), lerp(1560, 330, k), 330 - 200 * math.sin(math.pi * (.2 + .6 * k)) + 200 * k, pop(t, mv + .1), 1, 8 * math.sin(t * 2)); paste_c(img, sticker(claude_icon(130, t * 120), 8), lerp(1560, 330, k) + 150, 330 - 200 * math.sin(math.pi * (.2 + .6 * k)) + 200 * k + 120, pop(t, w11(5, "Claude")), 1)
    once(mv + .3, "sunmove"); once(mi, "magic"); once(mi + 1.0, "birds")
    if t > mi: rate(img, t, E_(11) - 1.75, 7, once)
    return img


OV[11] = ov11
# ======================================================================== 12  THE BOSS
w12 = lambda i, w, k=0: W_(12, i, w, k); qs = L(12, 1) - .15; ma = L(12, 2) - .3; pn = L(12, 3) - .15; gd = L(12, 4) - .14; SC[12] = [B(0, qs, lambda t: fix_card(8, max(0, t - .5)) if t > .5 else fix_card(8, 0)), V(qs, ma, "b12p", .4, cut="photo"), V(ma, pn, "b12f", 0, cut="punch", fx=lambda im, t: zoom(im, 1 + .75 * ease((t - w12(2, "With") + .1) / .4), 1120, 330)), V(pn, gd, "b12w", .5, cut="tear"), V(gd, E_(12), "b12c", .3, cut="punch")]


def ov12(img, t, once):
    fixsfx(once, .5)
    if qs < t < ma: word(img, "SCARIEST THING?", t, w12(1, "scariest") - .05, W / 2, 180, w12(1, "potato") + .5, 120, VIO, -3)
    once(w12(1, "scariest"), "pop"); once(w12(1, "potato") + .4, "falling"); once(ma + .85, "bigslam")
    if ma < t < pn: img = shake(img, t, ma + .85, .5, 22); word(img, "THE MASHER", t, w12(2, "masher") + .1, 440, 250, w12(2, "Thirteen") - .1, 100, RED, -5); put(img, ktext("13 m", 150, YEL, INK, white=10), t, w12(2, "Thirteen") - .05, 480, 300, w12(2, "With") - .1, 5); word(img, "NICE HAT", t, w12(2, "chef"), 470, 260, 99, 120, SKY, -4)
    once(w12(2, "masher"), "stamp"); once(w12(2, "Thirteen"), "pop"); once(w12(2, "chef"), "squeak")
    if pn < t < gd: word(img, "GIANT FRYING PAN", t, w12(3, "giant") - .05, W / 2, 170, 99, 120, YEL, -3)
    once(w12(3, "giant"), "gong"); once(w12(3, "pan"), "sizzle")
    if t > gd: word(img, "GOOD LUCK!", t, gd + .15, W / 2, 180, 99, 150, GREEN, -4)
    once(gd + .1, "roar"); return img


OV[12] = ov12
# ======================================================================== 13  THE REVEAL
w13 = lambda i, w, k=0: W_(13, i, w, k); ze = L(13, 1) - .15; ei = w13(1, "Eight") - .12; r1_ = L(13, 1, 1) + .22; r2_ = r1_ + 2.35; r3_ = r2_ + 1.6; run = L(13, 3) - .14; mu = w13(3, "Jump") - .05; jp13 = L(13, 4) - .4; gl13 = w13(4, "fly") + .5


def old13(t):
    im, c = store(t, .1, "old", ze); paste_c(im, c, W / 2, lerp(1500, 540, ease_back((t - ze) / .3, 1.1)), 1); put(im, ktext("0.1", 330, RED, INK, white=14), t, w13(1, "one") - .1, 1320, 620, rot=-6); return im


def eight13(t):
    im = board(t * 3, lite(YEL, .3), "rays")
    for i in range(8):
        nm, col = FIX[i + 1]; a = ei + i * (r1_ - ei - .25) / 8; x, y = 370 + (i % 4) * 395, 330 + (i // 4) * 330; put(im, sticker(ktext(nm.replace("A ", ""), 72 if len(nm) < 8 else 62, col, INK), 9), t, a, x, y - 30, rot=(-7, 5, -4, 8, 6, -5, 7, -6)[i], d=.18); put(im, star_im(90), t, a + .05, x, y + 70, d=.18)
    return im


SC[13] = [V(0, ze, "r0", 0), B(ze, ei, old13, cut="photo"), B(ei, r1_, eight13, cut="blocks"), V(r1_, r2_, "r1", .2, cut="none", fx=lambda im, t: flash(im, t, r1_, .4, WHITE, 1)), V(r2_, r3_, "r2", .4, cut="whip_l"), V(r3_, run, "r3", 0, cut="circle"), V(run, mu, "r13", 4.43 - (w13(3, "Bonk") + .08 - run), cut="tear"), V(mu, jp13, "r13", 7.8 - (w13(3, "mushroom") + .15 - mu), cut="up"), V(jp13, gl13, "r13", 12.35, cut="whip_l"), V(gl13, E_(13), "r14", 1.75, .89, cut="star")]


def ov13(img, t, once):
    if t < ze: put(img, note("remember this?", 84), t, w13(0, "Remember"), 1400, 250, rot=5)
    once(w13(0, "Remember"), "paper"); once(w13(1, "one") - .1, "fail"); [once(ei + i * (r1_ - ei - .25) / 8, "tick2") for i in range(8)]; once(r1_ - .9, "riser"); once(r1_, "drop")
    if r1_ < t < r2_: bits(img, t, r1_, W / 2, H / 2, 100, 12, 2100, 1.7)
    if r3_ + .2 < t < run: put(img, ktext("SIR SPUD", 290, YEL, INK, 20, drop=18, white=16), t, r3_ + .3, W / 2, 330, rot=-3, d=.4); put(img, ktext("AND THE FORKS", 92, WHITE, INK, white=0), t, r3_ + .75, W / 2, 560, rot=-3)
    once(r3_ + .3, "tada"); once(r3_ + .75, "stamp"); b = w13(3, "Bonk") + .08; once(b, "bonk1"); once(b + .84, "bonk2"); m = w13(3, "mushroom") + .15; once(m, "boing"); once(m + 1.13, "boing"); j = jp13 + 13.23 - 12.35; once(j, "jump"); once(j + .4, "jump2"); once(j + .7, "glide"); once(gl13 + 2.25, "land")
    if t > L(13, 5) - .1: word(img, "HELLO, PAN", t, L(13, 5), W / 2, 200, 99, 140, YEL, -4)
    once(L(13, 5), "gong"); return img


OV[13] = ov13
# ======================================================================== 14  FIGHT
w14 = lambda i, w, k=0: W_(14, i, w, k); hm = L(14, 6) - .05; sm14 = 20.4; vs = (22.6 - 20.4) / (hm - sm14)
SC[14] = [V(0, sm14, "fight", 0, fx=lambda im, t: zoom(im, 1.0 + .05 * ease(t / 1.5), 960, 500)), V(sm14, hm, "fight", 20.4, vs, cut="none", fx=lambda im, t: zoom(im, 1.05 + .16 * ease((t - sm14) / .5), 960, 520)), V(hm, E_(14), "fight", 22.62, cut="none", fx=lambda im, t: flash(im, t, hm, .3, WHITE, .85))]


def ov14(img, t, once):
    for e, k in ((1.13, "bigslam"), (2.1, "jump"), (6.17, "falling_s"), (7.17, "bigslam"), (7.47, "jump"), (8.5, "dizzy"), (10.33, "jump"), (10.9, "bosshit"), (12.77, "bigslam"), (13.03, "jump"), (13.87, "jump"), (14.43, "bosshit"), (17.17, "bigslam"), (17.4, "jump"), (18.23, "bigslam"), (18.4, "jump"), (19.3, "dizzy"), (20.17, "jump")): once(e, k)
    once(sm14 + (20.73 - 20.4) / vs, "bosshit"); once(sm14, "slowmo"); once(hm - 1.1, "riser"); once(hm, "bigboom"); once(hm + .5, "popping"); once(hm + .3, "cheer")
    word(img, "SO BIG!", t, w14(0, "bigger"), 380, 420, L(14, 1) - .2, 110, RED, -6); word(img, "WAVE! JUMP!", t, w14(1, "wave") - .1, 420, 420, w14(1, "over") + 1, 96, YEL, -5); word(img, "DIZZY!", t, w14(2, "dizzy") - .05, 380, 420, 10.6, 130, VIO, -5)
    for a, s, i in ((11.0, "ONE!", 0), (14.5, "TWO!", 1), (sm14 + .33 / vs + .1, "THREE!", 2)): word(img, s, t, a, 400, 420, a + 1.6, 190, (GREEN, YEL, RED)[i], -8)
    word(img, "HE'S ANGRY", t, w14(4, "angry") - .1, 1450, 420, 18.0, 100, RED, 5); once(w14(4, "angry") - .1, "roar")
    if t > hm: bits(img, t, hm, W / 2, H / 2, 110, 14, 2300, 2.0); img = shake(img, t, hm, .7, 26); word(img, "+100 FRIES", t, w14(7, "fries") - .05, 1420, 330, 99, 120, YEL, 5); put(img, note("sad. but tasty.", 80), t, w14(7, "delicious") - .1, 480, 350, rot=-5); rate(img, t, E_(14) - 1.9, 8, once)
    once(w14(7, "fries"), "coins"); once(w14(7, "delicious"), "paper"); return img


OV[14] = ov14
# ======================================================================== 15  SALT
w15 = lambda i, w, k=0: W_(15, i, w, k); nd = L(15, 2) - .3; fi = L(15, 3) - .14; sa = L(15, 3, 1) - .15; f5s = L(15, 4) - .06; SALT = "Add salt. A LOT of salt."


def rate15(t):
    v = .1 + 4.8 * ease((t - 2.9) / (L(15, 1) - 2.9)); im, c = store(t, v, "front", 0, "SIR SPUD"); u = ease_back((t - .05) / .35, 1.1); y = lerp(1500, 540, u) - 180 * ease((t - nd) / .35); paste_c(im, c, W / 2, y); put(im, spr("wave" if int(t * 3) % 2 else "smile", 400), t, .5, 560, 690, L(15, 1, .5), 4 * math.sin(t * 6)); put(im, note("better now?", 92), t, 1.0, 1160, 690, L(15, 1) - .1, -4); put(im, ktext("4.9", 330, GREEN, INK, white=14), t, L(15, 1), 1330, 640, nd - .1, -6); word(im, "WHO?!", t, w15(1, "Who") - .05, 560, 720, nd - .1, 190, RED, 5); put(im, review("PotatoLover77", "One star. Needs salt.", 1, ORG), t, nd + .1, W / 2, 660, rot=-2); return im


def salt15(t):
    im = board(t, lite(ORG, .55), "dots"); n = int(max(0, t - fi - .15) * 17); se = sa - .28; paste_c(im, prompt_box(SALT, n, t, 1300, 360, t - se if t > se else None), W / 2, lerp(1500, 420, ease_back((t - fi) / .33, 1.2)), 1.05, 1, 1); put(im, spr("angry", 360), t, fi + .3, 1560, 790, rot=5); return im


SC[15] = [B(0, fi, rate15), B(fi, sa, salt15, cut="blocks"), V(sa, E_(15), "s15", 0, cut="punch")]


def ov15(img, t, once):
    once(.1, "paper"); once(2.9, "count"); once(L(15, 1), "stamp"); once(w15(1, "Who"), "pop"); once(nd + .1, "paper"); once(nd + .3, "sad"); once(fi + .15, "type"); once(fi + 1.0, "type"); once(sa - .28, "enter"); once(sa + .6, "salt"); once(sa + 1.6, "salt"); once(sa + 2.6, "salt")
    if t > f5s:
        for i in range(5): paste_c(img, star_im(230), W / 2 + (i - 2) * 250, 240 - 26 * abs(i - 2) * 0, pop(t, f5s + .11 * i, .3, 2.6), 1, 10 * math.sin(t * 3 + i)); once(f5s + .11 * i, "star" + str(i + 1))
        rain(img, t, f5s, 15, 90, 9); word(img, "5.0", t, f5s + .7, W / 2, 470, 99, 190, GREEN, -4); once(f5s + .6, "tada"); once(f5s + .8, "cheer")
    return img


OV[15] = ov15
# ======================================================================== 16  END
w16 = lambda i, w, k=0: W_(16, i, w, k); SC[16] = [V(0, E_(16), "n16", 0)]; wr = w16(0, "Write") - .1; su = w16(1, "Subscribe") - .1; dc = w16(1, "Discord") - .5; gn = L(16, 2) - .05


def ov16(img, t, once):
    a = w16(0, "five") - .1 if any(x[2].lower().startswith("five") for x in word_times(16, 0)) else .9
    if t < su: put(img, like_board(int(500 * ease((t - a) / .9))), t, .55, 520, 320, wr - .15, -3); put(img, note("another terrible\ngame gets fixed", 74), t, w16(0, "another") - .1, 1450, 280, wr - .15, 4)
    once(.55, "paper"); once(a, "count"); once(w16(0, "another"), "paper"); bits(img, t, a + .9, 560, 320, 40, 5)
    if wr < t < su + .1:
        c = paper(1180, 250, PAPER, 60, INK, ew=8); d = ImageDraw.Draw(c); d.ellipse([40, 60, 170, 190], fill=SKY, outline=INK, width=7); d.text((105, 126), "?", font=font(90), fill=WHITE, anchor="mm"); s = "Fix this game: ..."[:int(max(0, t - wr - .3) * 16)]; d.text((210, 126), s or "|", font=font(66, "f"), fill=INK, anchor="lm"); put(img, shadowed(c, 14, .3, 12), t, wr, W / 2, 250, su - .1, -2)
    once(wr, "pop"); once(wr + .4, "type")
    if su - .1 < t < gn - .1:
        p = su + .62; dn = max(0, 1 - abs(t - p) / .16); on = t > p; u = ease_back((t - su + .05) / .3); y = lerp(-200, 170, u) - 460 * ease_in((t - gn + .4) / .3); paste_c(img, toy("SUBSCRIBED!" if on else "SUBSCRIBE", 92, GRAY if on else RED, dn), W / 2, y); k = ease((t - su - .1) / .45); paste_c(img, cursor(110), lerp(1600, 1200, k), lerp(760, 230, k) + 10 * dn) if t < dc + .4 else None; bits(img, t, p, W / 2, 170, 44, 16)
        v = ease_back((t - dc) / .35, 1.1); paste_c(img, discord_card(), W / 2, lerp(1400, 560, v) + 1100 * ease_in((t - gn + .35) / .35), 1.04, 1, -1) if t > dc else None
    once(su, "swoosh"); once(su + .62, "click"); once(su + .66, "ding"); once(dc, "paper"); once(dc + .3, "ding")
    if t > gn: word(img, "GOODNIGHT!", t, w16(2, "Goodnight"), W / 2, 200, 99, 150, YEL, -3); [paste_c(img, ktext("z", 80 + 34 * i, SKY, INK), 1420 + 90 * i, 560 - 100 * i + 14 * math.sin(t * 3 + i), pop(t, gn + .8 + .3 * i)) for i in range(3)]
    once(gn + .5, "snore"); once(gn + 1.9, "snore"); return img


OV[16] = ov16

AMB = {1: [(0, pw, "sea", .6), (pw, lk, "empty", .8)], 2: [(0, E_(2), "meadow", .8)], 3: [(0, as3, "empty", .8), (wo3, re3, "empty", .8), (st3, E_(3), "empty", .7)], 4: [(fw, cat, "empty", .7), (ye, E_(4), "empty", .7)], 5: [(se5, E_(5), "empty", .7)], 6: [(fl6, sw, "empty", .8), (sw, se6, "meadow", 1), (se6, tr6, "sea", 1), (tr6, E_(6), "meadow", 1)], 7: [(ol7, bt7, "meadow", .8)], 9: [(bx9, E_(9), "meadow", .8)],
       10: [(a10, me, "meadow", .8), (ag, E_(10), "meadow", .8)], 11: [(g11, wa, "meadow", 1), (wa, ws, "sea", 1), (ws, E_(11), "meadow", 1)], 12: [(qs, E_(12), "meadow", .7)], 13: [(0, ze, "empty", .8), (r1_, jp13, "meadow", .8), (jp13, E_(13), "sea", .8)], 14: [(0, E_(14), "sea", .6)], 15: [(sa, E_(15), "meadow", .8)], 16: [(0, E_(16), "night", 1)]}
MUS = {1: [(0, "SNEAK"), (b1, "CUT"), (hit1 + .1, "BOSS"), (pw, "CUT"), (pw + .1, "BAD"), (jp - .1, "CUT"), (ef, "SNEAK"), (lk - .1, "CUT"), (lk, "FULL"), (fl1, "SNEAK"), (fz - .1, "CUT"), (fz + .7, "SOFT")], 2: [(0, "SOFT"), (3.2, "VERSE"), (de2, "FULL")], 3: [(0, "VERSE"), (wo3, "BAD"), (re3, "SNEAK"), (pl3, "VERSE"), (st3, "FULL")],
       4: [(0, "INTRO"), (c4, "SNEAK"), (d1 - .1, "CUT"), (fw, "FULL"), (jm, "SNEAK"), (cat, "SOFT"), (bn, "SNEAK"), (ye, "FULL")], 5: [(0, "INTRO"), (in5, "SNEAK"), (ti5, "VERSE"), (se5, "FULL"), (L(5, 6) - .1, "CUT")], 6: [(0, "INTRO"), (fl6, "SNEAK"), (T3[0] - .1, "CUT"), (sw, "FULL"), (gr, "VERSE"), (gy6, "SNEAK"), (wm, "FULL")],
       7: [(0, "INTRO"), (ol7, "SNEAK"), (ne7, "VERSE"), (L(7, 3), "FULL"), (sl7, "SOFT"), (bt7, "SNEAK"), (ps - .1, "CUT"), (ps + .05, "PARTY")], 8: [(0, "VERSE"), (st8, "CUT"), (sb8, "SNEAK"), (hu, "FULL")], 9: [(0, "INTRO"), (bx9, "BAD"), (q9, "SNEAK"), (L(9, 2, 1), "CUT"), (fk, "FULL"), (L(9, 6) - .1, "CUT"), (L(9, 6) + .4, "VERSE")],
       10: [(0, "INTRO"), (a10, "CUT"), (me, "CUT"), (ag, "SNEAK"), (ag + 1.55, "CUT"), (ag + 1.75, "FULL"), (sl10, "VERSE"), (be, "CUT"), (af, "FULL"), (sp10, "VERSE"), (cb10, "PARTY")], 11: [(0, "INTRO"), (g11, "SOFT"), (s11, "SOFT"), (e11, "FULL"), (mv, "SOFT"), (mi, "SOFT")], 12: [(0, "INTRO"), (qs, "SNEAK"), (w12(1, "potato") + .4, "CUT"), (ma + .9, "BOSS")],
       13: [(0, "BAD"), (ze, "SNEAK"), (ei, "INTRO"), (r1_ - .1, "CUT"), (r1_, "PARTY"), (run, "PARTY"), (gl13, "SOFT")], 14: [(0, "BOSS"), (sm14, "SNEAK"), (hm - .1, "CUT"), (hm + .3, "PARTY")], 15: [(0, "VERSE"), (nd, "CUT"), (fi, "SNEAK"), (sa + .4, "VERSE"), (f5s, "PARTY")], 16: [(0, "VERSE"), (su, "FULL"), (gn, "SOFT"), (E_(16) - 1.2, "CUT")]}
SONG = [(1, 0, "A", 0), (1, hit1 + .1, "X", 0), (1, pw, "A", 0), (1, lk, "B", 0), (2, 0, "AB", 0), (3, 0, "CA", 0), (4, 0, "CAB", 2), (5, 0, "CB", 2), (6, 0, "C", 2), (6, sw, "BA", 2), (7, 0, "CAB", 0), (7, ps, "B", 0), (8, 0, "CB", 0), (9, 0, "CAB", 3), (10, 0, "CAB", 3), (10, cb10, "B", 3), (11, 0, "CDD", 0), (12, 0, "C", 0), (12, ma + .9, "X", 0), (13, 0, "C", 0), (13, r1_, "BAB", 3), (14, 0, "XX", 0), (14, hm + .3, "B", 3), (15, 0, "CA", 3), (15, f5s, "B", 3), (16, 0, "DBD", 0)]
