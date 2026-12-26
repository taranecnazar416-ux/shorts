# Scenes (SC) and graphics (OV) of the 14 parts. Executed inside make_video.py.
R1, R2, R3 = RC[1][0], RC[2][0], RC[3][0]
SNAP = "rounds/{}/snaps/{}"


def clk(t, pts):
    """Clock hands between known moments: pts = [(time in the part, seconds on the clock)]."""
    if t <= pts[0][0]:
        return pts[0][1], 0
    for (a, x), (b, y) in zip(pts, pts[1:]):
        if t < b:
            return lerp(x, y, (t - a) / (b - a)), (y - x) / (b - a)
    return pts[-1][1], 0


def ticks(t, once, a, b, step=0.5, snd="tick1"):
    """Clock ticking sound between a and b."""
    k = int((t - a) / step)
    if a <= t < b:
        once(a + k * step, snd if k % 2 == 0 else snd.replace("1", "2"))


def bug(img, t, t0, dur, n, text, once, cy=150):
    label(img, t, t0, f"BUG #{n}: {text}", W / 2, cy, RED, 50, dur, WHITE, pix("bug", 6), side="l" if n % 2 else "r", once=once, snd="bug")


def crow(img, t, t0, ok, text, x, y, once, col=WHITE, size=52):
    """One line of a check list: stone plate with a tick or a cross."""
    if t < t0:
        return
    once(t0, "yes" if ok else "no"); im = label_img(text, size, col, INK, pix("check" if ok else "cross", int(size / 7))); u = t - t0; paste_c(img, im, x + im.width / 2 - 900 * (1 - ease_out(u / 0.25)), y, 1 + 0.12 * max(0, 1 - abs(u - 0.25) / 0.1))


def key_cap(ch, down, s=170):
    """A keyboard key."""
    im = Image.new("RGBA", (s, s + 26), (0, 0, 0, 0)); d = ImageDraw.Draw(im); y = 22 * down; d.rounded_rectangle([0, 26, s - 1, s + 25], 26, fill=(90, 94, 116)); d.rounded_rectangle([0, y, s - 1, s - 1 + y * 0.4], 26, fill=(246, 247, 252), outline=(150, 156, 180), width=5); d.text((s / 2, s / 2 + y - 2), ch, font=font(s * 0.62, "t"), fill=INK, anchor="mm"); return im


def strip3(ims, t, k=(1, 1, 1), z=1.0, gap=14):
    """Three tall pictures side by side; k = how bright each one is."""
    out = Image.new("RGB", (W, H), INK); w = (W - 2 * gap) // 3
    for j, im in enumerate(ims):
        x0 = (W - w) // 2; q = im.crop((x0, 0, x0 + w, H)); q = dim(q, 0.62 * (1 - k[j])) if k[j] < 1 else q; out.paste(q, (j * (w + gap), 0))
    return out


def like_button(on, k=1.0):
    q = vox("LIKE", 14, WHITE); im = pbox(216 + q.width + 40, 190, (64, 150, 255) if on else (74, 80, 108), c=14).copy(); im.alpha_composite(pix("thumb", 10), (54, 32)); im.alpha_composite(q, (206, 95 - q.height // 2)); return im


def sub_button(on):
    q = vox("SUBSCRIBED" if on else "SUBSCRIBE", 11 if on else 12, WHITE); b = pix("bell", 9); im = pbox(960, 190, (110, 116, 140) if on else (240, 40, 40), c=14).copy(); im.alpha_composite(q, (46, 95 - q.height // 2)); im.alpha_composite(b, (960 - b.width - 44, 95 - b.height // 2)); return im


def click(img, t, t0, im_off, im_on, cx, cy, once, col, from_=(1500, 1250), appear=None, hand=True):
    """A button that pops in and is pressed by the hand at t0."""
    a = t0 - 0.75 if appear is None else appear
    if t < a:
        return
    once(a, "pop"); once(t0, "click"); on = t >= t0; u = t - t0; k = ease_back((t - a) / 0.28) * (1 - 0.1 * max(0, 1 - abs(u) / 0.09)) * (1 + (0.1 * max(0, 1 - abs(u - 0.16) / 0.1) if on else 0)); paste_c(img, im_on if on else im_off, cx, cy, k); burst(img, t, t0, cx, cy, [col, WHITE, GOLD], 30, int(cx), 1000)
    if hand and t < t0 + 0.55:
        v = ease((t - a - 0.05) / max(0.1, t0 - a - 0.1)); w = ease((u - 0.2) / 0.35) if u > 0.2 else 0; pointer(img, lerp(from_[0], cx + 90, v) + w * 500, lerp(from_[1], cy + 20, v) + w * 700, 1 if abs(u) < 0.08 else 0, 9)


def big_clock(img, secs, rate, col, cx, cy, h=300, k=1.0, rot=0):
    paste_c(img, shadowed(clock(secs, h, col, rate), 20, 0.5, 16), cx, cy, k, rot=rot)


def framed(im, w, h, col, c=10):
    """A picture inside a stone frame."""
    q = pbox(w + 40, h + 40, col, c=c).copy(); q.paste(im.resize((w, h), Image.BILINEAR), (20, 20)); return q


def blurred(k=10, r=3.0, d=0.25, z=1.12):
    return lambda im, t: zoom(blur(im, k, r, d), z)


PROMPT = "Make me Minecraft, you have 10 minutes."

# ============================================================ 1  HOOK
a1, a2, a3, a4, a5 = 3.4, 4.72, 6.42, 9.98, DUR[1]


def f1(ims, t):
    e = ease((t - W_(1, 3, "Only") + 0.1) / 0.35); out = strip3([ims[0], ims[1], blur(ims[2], 12, 3, 0.1)], t)
    for j, (s0, c) in enumerate(((600, R1), (1800, R2), (3600, R3))):
        big_clock(out, s0 - (t - a3) * (1 + 40 * e), 1 + 40 * e, c, 317 + j * 643, 300 + 60 * e, 118 + 34 * e)
    return out


_fl = ["c_ride2", "c_castle", "c_fight2", "c_launch", "c_titan", "c_isl"]
_ft = [a4 + (a5 - a4) * k / 6 for k in range(7)]
SC[1] = [V(0, a1, "a_run", 0.3), V(a1, a2, "b_hook", 0.6, cut="flap"), V(a2, a3, "c_wide", 0.4, cut="flap", fx=blurred(14, 3.4, 0.2)), M(a3, a4, [V(0, 0, "a_wide", 0.5), V(0, 0, "b_wide", 0.5), V(0, 0, "c_isl", 0.2)], f1, cut="cols"),
         *[V(_ft[k], _ft[k + 1], n, s, cut="punch", fx=blurred(13, 3.0, 0.12)) for k, (n, s) in enumerate(zip(_fl, (0.4, 3.2, 0.8, 1.2, 1.6, 0.2)))]]


def o1(img, t, once):
    if t < a1:
        t0 = W_(1, 0, "ten") - 0.42; once(t0 + 0.3, "blocks_land"); label(img, t, 0.35, "I GAVE THIS AI", W / 2 - 40, 150, WHITE, 60, a1 - 0.35, INK, claude_icon(74, t * 60), once=None); word3d(img, "k_w10", t, t0, W / 2, 470, 1.18)
    elif t < a2:
        once(a1 + 0.35, "blocks_land"); word3d(img, "k_w30", t, a1 - 0.12, W / 2, 440, 1.18)
    elif t < a3:
        once(a2 + 0.4, "blocks_land"); once(a2 + 0.6, "reveal"); word3d(img, "k_w60", t, a2 - 0.05, W / 2, 440, 1.3)
    elif t < a4:
        ticks(t, once, a3, a4, 0.25); t0 = W_(1, 3, "Same"); tp = min(len(PROMPT), int((t - a3) * 34)); once(a3 + 0.02, "typing"); paste_c(img, shadowed(prompt_card("Make me Minecraft, you have...", tp, t, 940, 280, None if t < t0 + 0.9 else t - t0 - 0.9), 16, 0.5), W / 2, 620, ease_back((t - a3 + 0.05) / 0.25) * (1 - ease((t - W_(1, 3, "Same", 1) + 0.05) / 0.2)))
        t1 = W_(1, 3, "Same", 1)
        for j in range(3):
            if t > t1 + j * 0.08:
                once(t1 + j * 0.08, "pop"); paste_c(img, shadowed(claude_icon(250, t * 90), 12, 0.6), 317 + j * 643, 610, ease_back((t - t1 - j * 0.08) / 0.3))
    else:
        for k in range(6):
            once(_ft[k], "hit")
        label(img, t, a4 + 0.15, "BLURRED ON PURPOSE. NO SPOILERS!", W / 2, 130, GOLD, 48, once=once); slam(img, t, a4 + 0.4, "???", W / 2, 470, 46, WHITE, None, R3 and (92, 30, 200), mode="pop"); once(a4 + 0.02, "riser_s")
        return flash(img, t, _ft[max(0, min(5, int((t - a4) / (a5 - a4) * 6)))], 0.1, k=0.4)
    return flash(img, t, a1, 0.12, k=0.5) if t < a2 else flash(img, t, a2, 0.12, k=0.5)


OV[1] = o1

# ============================================================ 2  THE DEAL
SC[2] = [B(0, DUR[2], lambda t: stage(t, 0))]


def o2(img, t, once):
    tl, ts, t5, th, td = W_(2, 0, "like"), W_(2, 0, "subscribe"), W_(2, 1, "five"), W_(2, 1, "ten"), L(2, 2)
    if t < L(2, 1) - 0.15:
        rays(img, W / 2, 470, t, (255, 255, 255), 14); slam(img, t, 0.1, "THE DEAL", W / 2, 190, 22, GOLD); once(0.3, "blocks_land"); click(img, t, tl + 0.12, like_button(0), like_button(1), 480, 500, once, (64, 150, 255), (900, 1200), 0.75); click(img, t, ts + 0.2, sub_button(0), sub_button(1), 1300, 500, once, RED, (700, 1250), 0.95); once(ts + 0.3, "bell")
        return img
    if t < td - 0.1:
        u = ease((t - L(2, 1)) / max(0.1, W_(2, 1, "likes") - L(2, 1) + 0.25)); n = int(500 * u); once(L(2, 1), "fill"); y = 250; paste_c(img, pbox(1520, 170, (30, 28, 50), c=14), W / 2, y); paste_c(img, pix("thumb", 13), 330, y - 6)
        for i in range(20):
            if u * 20 > i:
                paste_c(img, _slot(mix((64, 150, 255), GOLD, i / 19)), 470 + i * 60, y, ease_back(min(1, (u * 20 - i) * 1.2)))
        paste_c(img, vox(f"{n} LIKES", 15, WHITE if n < 500 else GOLD), W / 2, 430, 1 + (0.12 * max(0, 1 - (t - L(2, 1) - 3) / 0.2) if n >= 500 else 0)); once(th - 0.12, "blocks_land"); word3d(img, "k_10h", t, th - 0.75, W / 2, 640, 1.05); return shake(img, t, th - 0.1, 0.4, 16)
    once(td, "whoosh"); u = t - td; ck = t - W_(2, 2, "Start") - 0.4; big_clock(img, 600 - max(0, ck), 1 if ck > 1 else 0.001, R1, W / 2, 440, 330, ease_back(u / 0.3)); label(img, t, W_(2, 2, "Good") - 0.1, "DEAL!", 420, 190, LIME, 64, once=once, rot=8); once(W_(2, 2, "Start") + 0.4, "click"); ticks(t, once, W_(2, 2, "Start") + 0.45, DUR[2], 0.5)
    return img


_sl = {}


def _slot(c):
    if c not in _sl:
        _sl[c] = pbox(52, 118, c, c=6)
    return _sl[c]


OV[2] = o2

# ============================================================ 3  THE RULES
r1, r2, r3, r4 = L(3, 0), L(3, 1) - 0.12, L(3, 2) - 0.12, L(3, 3) - 0.12
SC[3] = [B(0, r2, lambda t: stage(t, 0, 0.25)), B(r2, r3, lambda t: stage(t + 4, 1, 0.2), cut="flap"), B(r3, r4, lambda t: stage(t + 7, 0, 0.35), cut="cols"), B(r4, DUR[3], lambda t: stage(t + 9, 2, 0.35), cut="flap")]


class Empty(Code):
    def __init__(self):
        self.rows = [([], 1)]; self.len = [1]; self.cum = np.array([0, 1])


EMPTY = Empty()


def rule(img, t, t0, n, text, once, col):
    label(img, t, t0, f"RULE {n}", 230, 120, col, 58, once=once); label(img, t, t0 + 0.12, text, 400 + label_img(text, 50).width / 2, 120, WHITE, 50, side="r")


def o3(img, t, once):
    if t < r2:
        slam(img, t, 0.12, "THE RULES", W / 2, 300, 24, WHITE, W_(3, 0, "One") - 0.12, mode="drop"); once(0.32, "blocks_land"); ta = W_(3, 0, "One"); rule(img, t, ta - 0.05, 1, "ONE PROMPT", once, GOLD); tm = W_(3, 0, "Make"); n = int(max(0, (t - tm) / (L(3, 0, 1.0) - tm - 0.25)) * len(PROMPT)); once(tm, "typing"); ts = L(3, 0, 1.0) - 0.15; once(ts, "send")
        if t > ta:
            q = prompt_card(PROMPT, n, t, 1300, 360, None if t < ts else t - ts); paste_c(img, shadowed(tilt(q, 0.05, -0.12 + 0.05 * math.sin(t))), W / 2, 500, ease_back((t - ta) / 0.3))
        if t > 1.2:
            ImageDraw.Draw(img).text((W / 2, 1022), "All three games are original: own names, own monsters, own pixels. Not affiliated with Minecraft.", font=font(27, "b"), fill=(214, 220, 244), anchor="mm")
        return
    if t < r3:
        rule(img, t, r2 + 0.1, 2, "THE CLOCK NEVER STOPS", once, R1); s = 600 - (t - r2) * 1.0; big_clock(img, s, 1 if s < 599 else 0.001, R1, W / 2, 490, 340, ease_back((t - r2) / 0.3)); ticks(t, once, r2, r3, 0.5)
        tn = W_(3, 1, "never"); label(img, t, tn, "NO PAUSE BUTTON", W / 2 + 330, 740, RED, 48, None, WHITE, pix("cross", 7), rot=-4, once=once, snd="no"); return
    if t < r4:
        rule(img, t, r3 + 0.1, 3, "START FROM NOTHING", once, CYAN); u = t - r3; q = code_window(EMPTY, 0, t, 1180, 620, "game.js", 34, False, "0 letters"); paste_c(img, shadowed(tilt(q, 0.04, 0.12)), W / 2, 500 - 700 * (1 - bounce(u / 0.45))); once(r3 + 0.22, "thud"); label(img, t, W_(3, 2, "empty"), "EMPTY", W / 2 + 60, 480, GOLD, 84, rot=-6, once=once); return
    tz, tk, tb = W_(3, 3, "zero"), W_(3, 3, "locks"), W_(3, 3, "broken"); rule(img, t, r4 + 0.1, 4, "ZERO = LOCKED", once, RED); s = max(0, 1 + (tz - t)) if t < tz + 1 else 0; code = CODES["r10"]; q = code_window(code, 1500, t, 1180, 560, "game.js", 25, False, "game.js"); q = tilt(q, 0.04, -0.1)
    if t > tb:
        m = crack_mask(0.2 + 0.3 * min(1, (t - tb) / 0.25)).resize(q.size, Image.NEAREST); q = q.copy(); q.paste((255, 90, 70, 255), (0, 0), ImageChops.multiply(m, q.getchannel("A")))
        once(tb, "crack1")
    paste_c(img, shadowed(q), W / 2 - 120, 510); big_clock(img, max(0, tz + 0.02 - t) if t < tz else 0, 1, RED, 1560, 330, 130); ticks(t, once, r4, tz, 0.25); once(tz, "alarm")
    if t > tk:
        once(tk + 0.1, "lock"); paste_c(img, shadowed(pix("lock", 30)), W / 2 - 120, 500, 2.6 - 1.6 * ease_out((t - tk) / 0.14), min(1, (t - tk) / 0.05)); burst(img, t, tk + 0.12, W / 2 - 120, 500, [GOLD, WHITE, RED], 40, 3, 1200)
    label(img, t, W_(3, 3, "stays"), "NO FIXING. NO CHEATING.", W / 2, 782, WHITE, 46, once=once); return shake(img, t, tk + 0.1, 0.45, 24)


OV[3] = o3
CODES = {"r10": Code(SNAP.format("r10", "0051_index.html"), 20, 76), "r30": Code(SNAP.format("r30", "0159_world.js"), 4, 76), "r30b": Code(SNAP.format("r30", "0362_game.js"), 30, 76), "r60": Code(SNAP.format("r60", "0305_world.js"), 12, 76), "r60b": Code(SNAP.format("r60", "1136_game.js"), 60, 76)}

# ============================================================ 4  BUILD: TEN MINUTES
b1, b2, b3 = L(4, 1) - 0.1, W_(4, 1, "first") - 0.1, L(4, 2) - 0.1
c1, c2, c3, c4 = L(4, 3) - 0.05, W_(4, 3, "clouds") - 0.08, W_(4, 3, "night") - 0.08, W_(4, 3, "pigs") - 0.08
d1, d2, d3, d4 = L(4, 4) - 0.1, W_(4, 4, "The") - 0.05, W_(4, 4, "The", 1) - 0.05, L(4, 5) - 0.1
e1, e2, e3 = L(4, 6) - 0.1, W_(4, 6, "stops") - 0.15, W_(4, 6, "It", 1) - 0.1
K4 = [(0.9, 600), (b1, 599), (b2, 549), (b3, 545), (c1, 520), (c4, 470), (d1, 400), (d4, 330), (e1, 300), (e2, 200), (e2 + 1.4, 168), (99, 100)]


def f4a(t):
    img = stage(t, 1); u = max(0, (t - b1) / (b2 - b1)); q = code_window(CODES["r10"], int(6500 * u ** 1.1), t, 1300, 760, "game.js", 25, foot=f"{int(9000 * u):,} letters", accent=R1); paste_c(img, shadowed(tilt(q, 0.06, -0.24 + 0.1 * u)), W / 2 + 80, 430, 1 + 0.06 * u); return img


def f4b(t):
    """Claude: one world. Me: one shoe."""
    img = stage(t, 1, 0.15); d = ImageDraw.Draw(img); d.rectangle([W / 2 - 8, 220, W / 2 + 8, 800], fill=INK); return img


def tree_zoom(im, t):
    x = lerp(830, 1180, min(1, (t - d4) / 2.6)); return zoom(im, 1.9, x, 470)


SC[4] = [V(0, b1, "k_r1", 0.1), B(b1, b2, f4a, cut="zoomin"), V(b2, b3, "a_first", 0.5, cut="cols"), B(b3, c1, f4b, cut="slice"), V(c1, c2, "a_cave", 1.5, cut="tile"), V(c2, c3, "a_g3", 0.2, cut="whip_l"), V(c3, c4, "a_night", 0.5, cut="pixel"), V(c4, d1, "a_g2", 0.1, cut="up"), V(d1, d2, "a_g4", 0.2, cut="punch", fx=lambda im, t: glitch(im, 1.3, int(t * 15))),
         V(d2, d3, "a_bflower", 0.35, cut="flap", fx=lambda im, t: zoom(im, 1.5, 960, 420)), V(d3, d4, "a_bface", 0.25, cut="whip_r"), V(d4, e1, "a_btree", 0.0, cut="spin", fx=tree_zoom), B(e1, e2, lambda t: stage(t, 1, 0.1), cut="cols"), B(e2, e3, lambda t: stage(t, 1, 0.1), cut="punch"), V(e3, DUR[4], "a_wide", 1.0, cut="zoomin", fx=lambda im, t: dim(blur(im, 6, 2, 0), 0.1))]


def o4(img, t, once):
    s, rt = clk(t, K4)
    if t < b1:
        once(0.55, "blocks_rise"); once(1.3, "blocks_land"); slam(img, t, W_(4, 0, "Go") - 0.08, "GO!", W / 2, 240, 34, GOLD, None, mode="pop"); once(W_(4, 0, "Go") - 0.08, "horn"); return
    if not (b3 <= t < c1 or t >= e2):
        hud(img, 1, s, rt)
    if t < b2:
        once(b1, "typing"); ticks(t, once, b1, b2, 0.125); return
    if t < b3:
        once(b2, "place_big"); label(img, t, b2 + 0.1, "51 SECONDS: A WORLD", W / 2 + 60, 120, R1, 52, once=once); ticks(t, once, b2, b3, 0.5); return
    if t < c1:
        slam(img, t, b3 + 0.02, "51 SECONDS!", W / 2, 130, 19, WHITE); once(b3 + 0.24, "blocks_land"); q = framed(_still("a_first", 1.5), 700, 394, R1); paste_c(img, shadowed(q), 490, 470, ease_back((t - b3 - 0.1) / 0.3), rot=2); label(img, t, b3 + 0.3, "CLAUDE: 1 WORLD", 490, 738, R1, 42, None, INK, claude_icon(52, t * 70), once=once)
        tq = W_(4, 2, "I"); ts = W_(4, 2, "shoes"); label(img, t, tq, "ME: 0 SHOES" if t < ts + 0.75 else "ME: 1 SHOE", 1430, 738, WHITE, 42, once=once); x = 1430 + 170 * math.sin(t * 5.2) * (1 if t < ts else 0)
        if t < ts:
            if t > tq:
                paste_c(img, vox("?", 34, GOLD), x, 460, ease_back((t - tq) / 0.3), rot=12 * math.sin(t * 9))
        else:
            once(ts, "boing"); u = t - ts; paste_c(img, shadowed(pix("shoe", 34)), 1430, 470 - 90 * abs(math.sin(u * 5)) * max(0, 1 - u / 1.4), ease_back(u / 0.25), rot=-8 * math.sin(u * 6))
        return
    if t < d1:
        for a, b, w, c in ((c1, c2, "CAVES", (214, 170, 120)), (c2, c3, "CLOUDS", WHITE), (c3, c4, "NIGHT", (150, 160, 255)), (c4, d1, "PIGS", (255, 160, 190))):
            if a <= t < b:
                once(a, "hit"); slam(img, t, a, w, W / 2 + 60, 215, 24, c, mode="pop")
        return
    if t < d2:
        stamp(img, t, d1 + 0.02, "AND BUGS!", W / 2, 430, RED, 120); once(d1, "glitch"); return shake(img, t, d1 + 0.05, 0.5, 26)
    if t < d3:
        bug(img, t, d2 + 0.03, 9, 1, "FLYING FLOWERS", once); ring(img, 956, 500, 150, RED, 11, t); return
    if t < d4:
        bug(img, t, d3 + 0.03, 9, 2, "MONSTER IN MY FACE", once); once(d3 + 0.72, "gloop"); once(d3 + 0.78, "ouch"); return shake(img, t, d3 + 0.72, 0.5, 30)
    if t < e1:
        bug(img, t, d4 + 0.03, 9, 3, "HALF AND HALF TREE", once); label(img, t, W_(4, 5, "summer"), "SUMMER", 560, 560, (84, 190, 60), 58, once=once, rot=5, tcol=WHITE); label(img, t, W_(4, 5, "autumn"), "AUTUMN", 1400, 560, (240, 140, 30), 58, once=once, rot=-5, tcol=WHITE); return
    if t < e2:
        for j, w in enumerate(("FLYING FLOWERS", "MONSTER IN MY FACE", "HALF AND HALF TREE")):
            y = 300 + j * 150; label(img, t, e1 - 0.2 + j * 0.05, w, 800, y, RED, 56, None, WHITE, pix("bug", 6)); tf = e1 + 0.35 + j * 0.3; stamp(img, t, tf, "FIXED", 1420, y - 6, LIME, 60, -7, INK); once(tf + 0.05, "stamp")
        return
    if t < e3:
        once(e2, "whoosh"); big_clock(img, s, rt, R1, W / 2, 400, 330, ease_back((t - e2) / 0.25)); ticks(t, once, e2, e3, 0.125); label(img, t, W_(4, 6, "minute"), "MINUTE 7: HANDS OFF", W / 2, 720, WHITE, 54, None, INK, pix("hand", 5), once=once); return
    u = t - e3; label(img, t, e3 + 0.1, "2 MINUTES 48 SECONDS LEFT", W / 2, 130, R1, 50, once=once); paste_c(img, shadowed(claude_icon(430, t * 20)), W / 2, 470, ease_back(u / 0.3)); ts = W_(4, 6, "Show-off")
    if t > ts - 0.3:
        v = bounce((t - ts + 0.3) / 0.45); once(ts - 0.05, "stamp"); paste_c(img, pix("glasses", 26), W / 2 + 10, 455 - 620 * (1 - v)); label(img, t, ts + 0.1, "SHOW-OFF", W / 2, 745, GOLD, 60, once=once, snd="sparkle")


_stl = {}


def _still(name, ss):
    if (name, ss) not in _stl:
        c = Clip(os.path.join(CLIPS, name + ".mp4"), ss); _stl[name, ss] = c.next(); c.close()
    return _stl[name, ss]


OV[4] = o4

# ============================================================ 5  TEST: TEN MINUTES
g1, g2, g3, g4 = L(5, 1) - 0.1, W_(5, 1, "I", 1) - 0.08, W_(5, 1, "And") - 0.08, L(5, 1, 1.0) + 0.72
h1, h2, h3 = L(5, 3) - 0.1, W_(5, 3, "So") - 0.08, W_(5, 3, "Okay") - 0.1
i1, i2, i3, i4 = L(5, 4) - 0.1, W_(5, 4, "So") - 0.1, L(5, 5) - 0.12, L(5, 6) - 0.1
SC[5] = [V(0, g1, "a_run", 0.6), V(g1, g2, "a_mine", 0.15, cut="cols"), V(g2, g3, "a_box", 0.2, speed=1.7, cut="flap"), V(g3, g4, "a_pig", 0.62, cut="whip_l"), V(g4, h1, "k_space", 0.25, cut="up"), V(h1, h2, "a_night", 1.0, cut="pixel"), V(h2, h3, "a_box", 1.4, speed=2.3, cut="slice"), V(h3, i1, "a_box", 5.0, cut="zoomin"),
         V(i1, i2, "a_sq", 0.0, cut="cols"), V(i2, i3, "a_edge", 1.75, cut="whip_r"), V(i3, i4, "a_sq", 3.2, cut="punch"), V(i4, DUR[5], "a_wide", 0.6, cut="tile", fx=lambda im, t: blur(im, 6, 2.2, 0.28))]


def o5(img, t, once):
    if t < g4 or h1 <= t < i4:
        chip(img, 1)
    if t < g1:
        slam(img, t, W_(5, 0, "Let's") - 0.1, "LET'S PLAY!", W / 2, 300, 24, R1); once(W_(5, 0, "Let's") + 0.12, "blocks_land"); return
    if t < g2:
        label(img, t, g1 + 0.1, "DIG", W / 2, 200, WHITE, 70, once=once); [once(g1 + 0.15 + k * 0.3, "dig") for k in range(3)]; return
    if t < g3:
        label(img, t, g2 + 0.05, "BUILD", W / 2, 200, WHITE, 70, once=once); [once(g2 + 0.12 + k * 0.2, "place") for k in range(4)]; return
    if t < g4:
        ta = g3 + 1.58; once(ta, "bonk"); once(ta + 0.05, "oink"); once(ta + 0.15, "slideup"); label(img, t, W_(5, 1, "hit"), "DON'T HIT THE PIG", W / 2, 200, RED, 56, ta - W_(5, 1, "hit"), WHITE, once=once); return shake(img, t, ta, 0.4, 26)
    if t < h1:
        u = t - g4; once(g4, "space"); km = int(3 + 380 * ease_out(u / 1.6) + u * 4); paste_c(img, pbox(470, 150, (24, 26, 50), c=10, alpha=230), 300, 160); ImageDraw.Draw(img).text((96, 126), "ALTITUDE", font=font(38, "t"), fill=CYAN, anchor="lm"); paste_c(img, vox(f"{km} KM", 7, WHITE), 300, 188); slam(img, t, W_(5, 2, "space") - 0.15, "BYE, PIG!", 500, 470, 20, (255, 170, 200), mode="pop"); once(W_(5, 2, "space"), "sparkle"); return
    if t < h2:
        label(img, t, W_(5, 3, "Gloops") - 0.05, "GLOOPS", W / 2, 200, PURP, 74, None, WHITE, pix("gloop", 6), once=once, snd="gloop"); once(h1 + 0.25, "gloop"); once(h1 + 1.1, "gloop"); return
    if t < h3:
        label(img, t, W_(5, 3, "house") - 0.1, "MY HOUSE", W / 2, 200, WHITE, 70, once=once); [once(h2 + 0.1 + k * 0.17, "place") for k in range(7)]; return
    if t < i1:
        tb = W_(5, 3, "box"); label(img, t, h3 - 0.3, "MY HOUSE", W / 2, 200, WHITE, 70)
        if t > tb - 0.05:
            once(tb, "scratch"); u = ease((t - tb) / 0.15); ImageDraw.Draw(img).line([(700, 220), (700 + 520 * u, 178)], fill=RED, width=18)
        stamp(img, t, W_(5, 3, "box", 1) - 0.1, "BOX", W / 2, 420, GOLD, 150, -6, INK); once(W_(5, 3, "box", 1), "stamp"); return
    if t < i2:
        label(img, t, W_(5, 4, "small") - 0.1, "THE WHOLE WORLD: 128 x 128 BLOCKS", W / 2, 150, WHITE, 46, once=once); return
    if t < i3:
        tf = i2 + 1.85
        if t > tf:
            once(tf, "fall"); u = (t - tf) / (i3 - tf); paste_c(img, vox("AAAAAAAH!", int(12 + 20 * u), WHITE), W / 2 + 14 * math.sin(t * 50), 300 + 160 * u)
        return
    if t < i4:
        stamp(img, t, i3 + 0.25, "FLAT EARTH: CONFIRMED", W / 2, 330, RED, 84, -6); once(i3 + 0.3, "stamp"); return shake(img, t, i3 + 0.3, 0.35, 18)
    crow(img, t, W_(5, 6, "No"), 0, "CRAFTING", 200, 250, once); crow(img, t, W_(5, 6, "No", 1), 0, "SHADOWS", 200, 380, once); crow(img, t, W_(5, 6, "But"), 1, "ONLY 10 MINUTES", 200, 510, once); ts = W_(5, 6, "Five") - 0.35; once(ts + 0.35, "blocks_land"); once(ts + 0.5, "score"); word3d(img, "k_s5", t, ts, 1400, 400, 0.98); burst(img, t, ts + 0.5, 1360, 400, [R1, WHITE], 40, 2, 1100); return shake(img, t, ts + 0.4, 0.4, 16)


OV[5] = o5

# ============================================================ 6  BUILD: THIRTY MINUTES
j1, j2, j3 = L(6, 1) - 0.1, L(6, 2, 0.42) - 0.1, W_(6, 2, "First") - 0.1
k0, k1, k2, k3, k4, k5, k6 = L(6, 3) - 0.1, W_(6, 3, "Snow") - 0.08, W_(6, 3, "desert") - 0.08, W_(6, 3, "pink") - 0.08, W_(6, 3, "Then") - 0.1, W_(6, 3, "with") - 0.1, L(6, 4) - 0.1
l1, l2, l3, l4 = L(6, 5) - 0.1, L(6, 6) - 0.1, W_(6, 6, "And") - 0.1, L(6, 7) - 0.1
K6 = [(1.2, 1800), (j1, 1799), (j2, 1438), (k0, 1418), (k6, 1331), (l1, 1251), (l2, 1043), (l3, 931), (l4, 880), (l4 + 1.0, 849), (99, 800)]


def f6a(t):
    img = stage(t, 2); u = (t - j1) / (j2 - j1); a, b = CODES["r30"], CODES["r30b"]; q2 = code_window(b, int(11000 * u), t, 1080, 640, "game.js", 23, True, accent=R2); q1 = code_window(a, int(9000 * u), t + 1, 980, 600, "world.js", 23, True, accent=R2); paste_c(img, shadowed(tilt(q1, 0.06, 0.34)), 520, 470, 0.94); paste_c(img, shadowed(tilt(q2, 0.06, -0.2)), 1250, 450, 1 + 0.05 * u); return img


SC[6] = [V(0, j1, "k_r2", 0.1), B(j1, j2, f6a, cut="zoomin"), V(j2, j3, "b_menu", 0.2, cut="punch"), V(j3, k0, "b_g1", 0.1, cut="cols"), V(k0, k1, "b_wide", 0.5, speed=1.4, cut="whip_l"), V(k1, k2, "b_snow", 0.2, cut="flap"), V(k2, k3, "b_desert", 0.2, cut="flap"), V(k3, k4, "b_cherry", 0.2, cut="flap"), V(k4, k5, "b_hook", 1.8, speed=1.2, cut="cols"), V(k5, k6, "b_talk", 1.0, cut="zoomin"), V(k6, l1, "b_king", 0.75, cut="pixel"),
         V(l1, l2, "b_two", 0.95, cut="punch"), V(l2, l3, "b_cyan", 0.5, cut="tile"), V(l3, l4, "b_icebug", 0.1, cut="slice"), V(l4, DUR[6], "b_nightv", 2.4, cut="spin", fx=lambda im, t: dim(im, 0.12))]


def o6(img, t, once):
    s, rt = clk(t, K6)
    if t < j1:
        once(0.5, "blocks_rise"); once(1.3, "blocks_land"); return
    if t < l4:
        hud(img, 2, s, rt)
    if t < j2:
        once(j1, "typing"); once(j1 + 1.9, "typing"); ticks(t, once, j1, j2, 0.125); label(img, t, W_(6, 1, "tests") - 0.05, "TESTS: 0", 1560, 130, WHITE, 60, once=once); tr = W_(6, 1, "Risky") - 0.08; stamp(img, t, tr, "RISKY!", W / 2 + 60, 430, RED, 150, -8); once(tr + 0.03, "alarm1"); return shake(img, t, tr + 0.05, 0.4, 20)
    if t < j3:
        once(j2, "reveal"); return flash(img, t, j2, 0.3)
    if t < k0:
        ts = j3 + 0.12; stamp(img, t, ts, "FIRST TRY", W / 2, 330, LIME, 120, -5, INK); once(ts + 0.03, "stamp"); burst(img, t, ts + 0.1, W / 2, 330, [LIME, GOLD, WHITE], 40, 5, 1200); return shake(img, t, ts + 0.08, 0.35, 18)
    if t < k6:
        for a, b, w, c in ((k0, k1, "ENDLESS LAND", WHITE), (k1, k2, "SNOW", (210, 236, 255)), (k2, k3, "DESERT", (255, 226, 140)), (k3, k4, "PINK TREES", (255, 170, 214)), (k4, k5, "VILLAGES", (255, 190, 100)), (k5, k6, "STRAW HATS!", GOLD)):
            if a <= t < b:
                once(a, "hit"); slam(img, t, a + 0.02, w, W / 2 + 90, 190, 17 if len(w) > 10 else 21, c, mode="pop")
        return
    if t < l1:
        tk = W_(6, 4, "King") - 0.05; label(img, t, tk, "KING GLOOP", W / 2, 330, PURP, 90, None, WHITE, pix("crown", 9), once=once, snd="braam"); return shake(img, t, k6 + 0.95, 0.5, 22)
    if t < l2:
        once(l1, "glitch"); tt = W_(6, 5, "two") - 0.05; bug(img, t, l1 + 0.05, 9, 1, "TWO KINGS", once); slam(img, t, tt, "x2", W / 2, 560, 40, RED, mode="pop"); once(tt, "hit"); return glitch(img, 1.2 * (1 - (t - l1) / 0.35), int(t * 30)) if t < l1 + 0.35 else None
    if t < l3:
        bug(img, t, l2 + 0.05, 9, 2, "BLUE LAMPS", once); ring(img, 990, 400, 150, CYAN, 11, t); return
    if t < l4:
        bug(img, t, l3 + 0.05, 9, 3, "THE SEA IS ICE", once); label(img, t, W_(6, 6, "secretly"), "WATER", 760, 560, (64, 150, 255), 50, once=once, tcol=WHITE, rot=4); label(img, t, W_(6, 6, "ice"), "ICE", 1480, 560, (206, 240, 255), 50, once=once, rot=-4); return
    big_clock(img, s, rt, R2, 1480, 380, 170, ease_back((t - l4) / 0.25)); ticks(t, once, l4, l4 + 1, 0.125)
    for j, w in enumerate(("TWO KINGS", "BLUE LAMPS", "THE SEA IS ICE")):
        y = 240 + j * 135; label(img, t, l4 - 0.2, w, 420, y, RED, 48, None, WHITE, pix("bug", 5)); tf = L(6, 7, 0.45) + j * 0.17; stamp(img, t, tf, "FIXED", 850, y - 4, LIME, 52, -7, INK); once(tf + 0.05, "stamp")


OV[6] = o6

# ============================================================ 7  TEST: THIRTY MINUTES
m1, m2 = W_(7, 0, "I", 1) - 0.08, W_(7, 0, "This") - 0.1
n1, n2, n3 = L(7, 1) - 0.1, W_(7, 1, "I", 1) - 0.1, W_(7, 1, "And") - 0.1
p1, p2, p3, p4 = L(7, 2) - 0.1, L(7, 4) - 0.1, W_(7, 4, "And") - 0.1, L(7, 4, 1.0) + 0.3
q1, q2, q4, q5 = L(7, 6) - 0.1, L(7, 7) - 0.8, W_(7, 7, "The") - 0.1, L(7, 8) - 0.1


def craft_zoom(im, t):
    return zoom(im, 1 + 0.7 * ease((t - m1) / 0.35), 1300, 330)


SC[7] = [V(0, m1, "b_tree", 0.1), V(m1, m2, "b_craft", 0.45, speed=1.0, cut="cols", fx=craft_zoom), V(m2, n1, "b_craft", 4.22, cut="punch"), V(n1, n2, "b_walk", 0.3, speed=1.3, cut="whip_l"), V(n2, n3, "b_talk", 0.9, cut="zoomin"), V(n3, p1, "b_chest", 0.25, cut="flap"), V(p1, p2, "b_pig", 0.35, speed=1.25, cut="slice"), V(p2, p3, "b_sea", 0.4, speed=1.5, cut="tile"), V(p3, p4, "b_nightv", 0.5, speed=1.4, cut="pixel"), V(p4, q1, "b_king", 0.2, cut="up"),
         V(q1, q2, "b_king", 4.95, cut="punch"), V(q2, q4, "b_kdead", 0.5, cut="punch"), V(q4, q5, "b_boom", 0.5, speed=1.35, cut="flap"), V(q5, DUR[7], "b_wide", 1.2, cut="tile", fx=lambda im, t: blur(im, 6, 2.2, 0.28))]


def o7(img, t, once):
    if t < q5:
        chip(img, 2)
    if t < m1:
        slam(img, t, 0.12, "LET'S PLAY!", W / 2, 230, 22, R2, W_(7, 0, "punch") - 0.2); once(0.34, "blocks_land"); [once(1.2 + k * 0.33, "chop") for k in range(int((m1 - 1.2) / 0.33))]; return
    if t < m2:
        for j, w in enumerate(("planks", "table", "pickaxe")):
            crow(img, t, W_(7, 0, w) - 0.05, 1, w.upper(), 90, 230 + j * 120, once, size=50)
        return
    if t < n1:
        label(img, t, m2 + 0.1, "REAL SURVIVAL", W / 2, 200, R2, 66, once=once, snd="levelup"); return
    if t < n2:
        label(img, t, W_(7, 1, "village") - 0.1, "A VILLAGE!", W / 2, 200, WHITE, 64, once=once); return
    if t < n3:
        label(img, t, W_(7, 1, "hello") - 0.05, "HELLO, FARMER!", W / 2, 200, WHITE, 60, once=once); return
    if t < p1:
        ts = W_(7, 1, "steal"); once(n3 + 0.95, "break"); [once(n3 + 1.2 + k * 0.12, "coin") for k in range(5)]; label(img, t, ts, "STEAL MODE: ON", W / 2, 200, RED, 60, W_(7, 1, "Sorry") - ts, WHITE, once=once); slam(img, t, W_(7, 1, "Sorry") - 0.05, "SORRY!", W / 2, 320, 30, WHITE, mode="pop"); return
    if t < p2:
        tc = W_(7, 2, "car") - 0.1; label(img, t, tc, "MY NEW CAR", W / 2, 190, (255, 160, 190), 76, once=once, snd="honk"); once(p1 + 0.35, "oink"); once(p1 + 2.2, "oink"); u = t - tc
        if u > 0:
            v = int(7 + 5 * math.sin(t * 3)); x = 1600 + 700 * (1 - ease_out(u / 0.35)); paste_c(img, pbox(520, 420, (24, 26, 50), c=12, alpha=235), x, 420); d = ImageDraw.Draw(img)
            if u > 0.35:
                d.text((1376, 262), "SPEED", font=font(36, "t"), fill=R2, anchor="lm"); paste_c(img, vox(f"{v} KM/H", 8, WHITE), 1590, 330); tl = L(7, 3); tz = W_(7, 3, "Zero") - 0.05
                if t > tl:
                    once(tl, "pop"); d.text((1376, 432), "LEGS", font=font(44, "t"), fill=WHITE, anchor="lm"); paste_c(img, vox("4", 9, LIME), 1790, 430)
                if t > tz:
                    once(tz, "no"); d.text((1376, 540), "BRAKES", font=font(44, "t"), fill=WHITE, anchor="lm"); paste_c(img, vox("0", 9, RED), 1790, 540)
        return
    if t < p3:
        label(img, t, p2 + 0.15, "NIGHT IS COMING", W / 2, 200, (90, 80, 190), 58, once=once, tcol=WHITE); return
    if t < p4:
        once(p3 + 0.2, "riser_s"); ty = W_(7, 4, "sky"); label(img, t, ty - 0.1, "LOOK UP...", W / 2, 230, WHITE, 60, once=once); return
    if t < q1:
        tl = p4 + 1.25; once(tl, "quake"); th = W_(7, 5, "bigger") - 0.1; label(img, t, th, "BIGGER THAN MY HOUSE", W / 2, 780, RED, 52, None, WHITE, once=once); [once(p4 + 2.75 + k * 0.27, "hurt") for k in range(3)]; return shake(img, t, tl, 0.6, 30)
    if t < q2:
        tb = W_(7, 6, "BOOM") - 0.08; label(img, t, tb, "BOOM BARRELS", W / 2, 250, (255, 110, 20), 84, 1.5, WHITE, cube("boom", 40), once=once); [once(q1 + 1.58 + k * 0.27, "place") for k in range(4)]; tf = q1 + 7.53 - 4.95; once(tf - 0.05, "fuse"); te = q1 + 8.05 - 4.95; once(te, "explode"); img = flash(img, t, te, 0.3, (255, 240, 200)); return shake(img, t, te, 0.7, 40)
    if t < q4:
        tk = q2 + 0.9; once(tk, "win"); burst(img, t, tk, W / 2, 420, [PURP, GOLD, WHITE], 50, 4, 1300); return
    if t < q5:
        once(q4 + 0.16, "explode"); once(q4 + 0.6, "explode2"); once(q4 + 1.0, "explode2"); img = shake(img, t, q4 + 0.16, 1.2, 34)
        stamp(img, t, W_(7, 7, "also") - 0.05, "VILLAGE: ALSO DEFEATED", W / 2, 300, RED, 80, -5); once(W_(7, 7, "also"), "stamp"); once(W_(7, 7, "also") + 0.1, "sad"); return
    for j, w in enumerate(("SURVIVAL", "VILLAGES", "A BOSS FIGHT")):
        crow(img, t, q5 + 0.12 + j * 0.28, 1, w, 200, 250 + j * 130, once)
    ts = W_(7, 8, "Eight") - 0.35; once(ts + 0.35, "blocks_land"); once(ts + 0.5, "score"); word3d(img, "k_s8", t, ts, 1400, 400, 0.98); burst(img, t, ts + 0.5, 1360, 400, [R2, WHITE], 40, 2, 1100); tg = W_(7, 8, "crazy") - 0.15
    if t > tg:
        once(tg, "glitch2"); once(tg, "riser_s"); return dim(glitch(img, 1.4 * min(1, (t - tg) / 0.4), int(t * 24)), 0.25 * min(1, (t - tg) / 0.5), (110, 30, 220))
    return shake(img, t, ts + 0.4, 0.4, 16)


OV[7] = o7

# ============================================================ 8  BUILD: ONE HOUR
u1, u2, u3, u4 = L(8, 1) - 0.1, L(8, 2) - 0.1, W_(8, 2, "Water") - 0.08, W_(8, 2, "Northern") - 0.08
v1, v2 = L(8, 3) - 0.1, W_(8, 3, "The", 1) - 0.08
w1, w2, w3, w4, x1, x2, x3, x4 = L(8, 4) - 0.1, W_(8, 4, "dragon") - 0.08, W_(8, 4, "A", 1) - 0.08, W_(8, 4, "And") - 0.05, L(8, 6) - 0.1, L(8, 7) - 0.1, L(8, 8) - 0.1, L(8, 9) - 0.12
K8 = [(1.2, 3600), (u1, 3599), (u2, 3295), (v1, 2900), (w1, 2700), (w4, 2464), (x1, 2333), (x2, 2200), (x3, 2005), (x3 + 2.0, 1306), (99, 1240)]
TEX = sorted(f[:-4] for f in os.listdir(os.path.join(HERE, "cards", "tex")) if f.endswith(".png")); random.Random(4).shuffle(TEX)
_tw = {}


def tex_tile(name, s, v):
    """A texture that is painted pixel row by pixel row; v = 0..1."""
    k = (name, s, int(v * 16))
    if k not in _tw:
        a = Image.fromarray(texture(name).astype(np.uint8)).resize((s, s), Image.NEAREST); im = Image.new("RGB", (s, s), (30, 26, 58)); n = int(v * 16) * s // 16; im.paste(a.crop((0, 0, s, n)), (0, 0)); d = ImageDraw.Draw(im)
        if 0 < n < s: d.rectangle([0, n, s, n + 5], fill=WHITE)
        d.rectangle([0, 0, s - 1, s - 1], outline=INK, width=4); _tw[k] = im
    return _tw[k]


def f8a(t):
    """Sixty textures appear one after another."""
    img = stage(t, 3); u = (t - u1) / (u2 - u1 - 0.55); s = 128; x0, y0 = W / 2 - 6 * s, 236
    for i, name in enumerate(TEX):
        v = min(1, max(0, (u * 60 - i) / 7))
        if v > 0:
            q = tex_tile(name, s, v); k = 1 + 0.18 * max(0, 1 - abs((u * 60 - i) / 7 - 1) / 0.6); X, Y = x0 + i % 12 * s + s / 2, y0 + i // 12 * s + s / 2; q = q if k <= 1.01 else q.resize((int(s * k), int(s * k)), Image.NEAREST); img.paste(q, (int(X - q.width / 2), int(Y - q.height / 2)))
    return img


def f8b(t):
    img = stage(t, 3); u = (t - w1) / (w2 - w1); q = code_window(CODES["r60b"], int(4000 * u) + 900, t, 1300, 700, "game.js", 25, True, accent=R3); paste_c(img, shadowed(tilt(q, 0.06, 0.2 - 0.12 * u)), W / 2 + 40, 440, 1 + 0.05 * u); return img


def mosaic(im, t):
    k = 1 - ease((t - W_(8, 5, "Yes") - 0.02) / 0.3); im = zoom(im, 1.18, 1100, 622); return pixelate(im, 1 + 95 * k) if k > 0.01 else im


_g8 = [("c_g1", "MINUTE 7"), ("c_g2", "MINUTE 7"), ("c_g3", "MINUTE 11"), ("c_g4", "MINUTE 18")]
_g8t = [x3 + k * 0.42 for k in range(5)]
SC[8] = [V(0, u1, "k_r3", 0.1), B(u1, u2, f8a, cut="zoomin"), V(u2, u3, "c_shadow", 0.3, cut="cols"), V(u3, u4, "c_mirror", 0.3, cut="whip_l"), V(u4, v1, "c_sky", 0.4, cut="tile"), V(v1, v2, "c_black", 0.0, cut="pixel"), V(v2, w1, "c_radio", 0.2, cut="punch"), B(w1, w2, f8b, cut="flap"), V(w2, w3, "c_dface", 0.1, cut="zoomin"), V(w3, w4, "c_tface", 0.6, cut="slice"), V(w4, x1, "c_robot", 0.0, speed=0.93, cut="pixel", fx=mosaic), V(x1, x2, "c_block", 0.3, cut="punch"), V(x2, x3, "c_park", 0.9, cut="up"),
         *[V(_g8t[k], _g8t[k + 1], _g8[k][0], 0.3, cut="punch") for k in range(4)], V(_g8t[4], x4, "c_g6", 0.0, speed=0.72, cut="zoomin"), V(x4, DUR[8], "c_wide", 0.0, cut="flap", fx=blurred(16, 3.4, 0.22))]


def o8(img, t, once):
    s, rt = clk(t, K8)
    if t < u1:
        once(0.5, "blocks_rise"); once(1.35, "blocks_land"); once(1.6, "gold"); return
    if t < u2 or w1 <= t < x3:
        hud(img, 3, s, rt)
    if t < u2:
        n = int(min(1, (t - u1) / (u2 - u1 - 0.55)) * 60); ticks(t, once, u1, u2 - 0.5, 0.1, "paint1"); label(img, t, u1 + 0.05, f"{n} TEXTURES", 1050, 124, GOLD, 60); label(img, t, W_(8, 1, "With") - 0.05, "100% CODE", 1560, 124, WHITE, 52, once=once, rot=-4); return
    if t < v1:
        hud(img, 3, s, rt)
        for a, b, w, c in ((u2, u3, "SHADOWS", WHITE), (u3, u4, "MIRROR WATER", (150, 224, 255)), (u4, v1, "NORTHERN LIGHTS", (120, 255, 190))):
            if a <= t < b:
                once(a, "hit"); slam(img, t, a + 0.04, w, W / 2 + 90, 200, 15 if len(w) > 13 else 18 if len(w) > 10 else 22, c, mode="pop")
        return
    if t < v2:
        once(v1, "glitch"); bug(img, t, v1 + 0.1, 9, 1, "BLACK HILLS", once); return glitch(img, 1.4 * (1 - (t - v1) / 0.35), int(t * 30)) if t < v1 + 0.35 else None
    if t < w1:
        bug(img, t, v2 + 0.05, 9, 2, "RADIOACTIVE FOREST", once); im = pix("warn", 22); paste_c(img, im, 1500, 520, 1 + 0.08 * math.sin(t * 12), ease((t - v2 - 0.3) / 0.2)); once(v2 + 0.3, "geiger"); return
    if t < w2:
        once(w1, "typing"); return
    if t < w3:
        label(img, t, w2 + 0.02, "A DRAGON", W / 2, 190, CYAN, 80, once=once, snd="roar"); return
    if t < w4:
        label(img, t, w3 + 0.02, "A GIANT", W / 2, 190, PURP, 80, None, WHITE, once=once, snd="braam"); return
    if t < x1:
        ty = W_(8, 5, "Yes"); ts = W_(8, 4, "itself") - 0.05
        if t < ty:
            if t > ts:
                once(ts, "question"); paste_c(img, vox("ITSELF?!", 34, WHITE), W / 2, 420, ease_back((t - ts) / 0.25))
            return
        once(ty, "reveal"); burst(img, t, ty + 0.05, W / 2 + 60, 560, [ORG, GOLD, WHITE], 40, 2, 1200); tl = W_(8, 5, "Claude") - 0.3; label(img, t, tl, "THIS IS CLAUDE", 1430, 380, WHITE, 58, None, INK, claude_icon(78, t * 60), side="r", once=once, snd="robot"); label(img, t, W_(8, 5, "lives") - 0.05, "IT LIVES HERE", 1430, 520, ORG, 54, None, WHITE, pix("heart", 6), side="r", once=once); return
    if t < x2:
        bug(img, t, x1 + 0.1, 9, 3, "TOO MUCH LOVE", once); once(x1 + 0.75, "robot"); tl = W_(8, 6, "loves")
        for k in range(16):
            a = tl + k * 0.14; u = t - a
            if 0 < u < 1.5:
                r = random.Random(k); paste_c(img, pix("heart", 9 + k % 3 * 3), 960 + r.uniform(-620, 620) + 40 * math.sin(u * 5 + k), 800 - u * 420, ease_back(u / 0.2) * (1 - ease((u - 1.1) / 0.4)))
        ts = W_(8, 6, "All") - 0.05; stamp(img, t, ts, "PERSONAL SPACE: 0", W / 2, 330, RED, 90, -5); once(ts + 0.05, "stamp"); return
    if t < x3:
        bug(img, t, x2 + 0.1, 9, 4, "DRAGON PARKING", once); once(x2 + 0.5, "roar"); ts = W_(8, 7, "head") - 0.1; stamp(img, t, ts, "NO PARKING", W / 2, 420, RED, 120, -7); once(ts + 0.05, "stamp"); return shake(img, t, x2 + 0.5, 0.5, 20)
    if t < x4:
        for k in range(4):
            if _g8t[k] <= t < _g8t[k + 1]:
                once(_g8t[k], "hit"); slam(img, t, _g8t[k], _g8[k][1], W / 2, 250, 26, WHITE, mode="pop")
        if t >= _g8t[4]:
            once(_g8t[4], "hit"); big_clock(img, s, rt, R3, W / 2, 300, 230, ease_back((t - _g8t[4]) / 0.25)); label(img, t, _g8t[4] + 0.15, "MINUTE 38: HANDS OFF", W / 2, 545, WHITE, 56, None, INK, pix("hand", 5), once=once); label(img, t, W_(8, 8, "Twenty-one") - 0.05, "21 MINUTES LEFT", W / 2, 680, GOLD, 56, once=once, rot=-2)
        return
    once(x4, "riser"); slam(img, t, x4 + 0.08, "ARE YOU", W / 2, 176, 26, WHITE); once(x4 + 0.3, "blocks_land"); slam(img, t, W_(8, 9, "ready") - 0.12, "READY?", W / 2, 520, 46, GOLD); once(W_(8, 9, "ready") + 0.1, "blocks_land"); return shake(img, t, W_(8, 9, "ready") + 0.08, 0.6, 26)


OV[8] = o8

# ============================================================ 9  TEST: ONE HOUR
y1, y2, y3, y4, y5, y6, y7, y8, y9, y10 = L(9, 1) - 0.1, W_(9, 1, "A") - 0.06, W_(9, 1, "And") - 0.06, L(9, 2) - 0.1, W_(9, 2, "The", 2) - 0.08, W_(9, 2, "And") - 0.08, L(9, 3) - 0.1, W_(9, 3, "and") - 0.08, L(9, 4) - 0.1, L(9, 5) - 0.12


def unblur(im, t):
    k = 1 - ease((t - 0.75) / 0.75)
    if k < 0.01: return im
    sm = im.resize((W // 4, H // 4), Image.BILINEAR).filter(ImageFilter.GaussianBlur(12 * k)).resize((W, H), Image.BICUBIC); return dim(Image.blend(im, sm, min(1, k * 3)), 0.2 * k)


SC[9] = [V(0, y1, "c_wide", 0.0, fx=unblur), V(y1, y2, "c_isl", 0.3, cut="whip_l"), V(y2, y3, "c_wide", 7.4, cut="zoomin"), V(y3, y4, "c_ship", 0.3, cut="flap"), V(y4, y5, "c_wind", 0.3, cut="cols"), V(y5, y6, "c_river", 0.6, cut="tile"), V(y6, y7, "c_fish", 0.3, cut="down"), V(y7, y8, "c_lava", 0.3, cut="pixel"), V(y8, y9, "c_crystal", 0.1, cut="slice"), V(y9, y10, "c_spa", 0.0, speed=1.1, cut="whip_r"), V(y10, DUR[9], "c_spa2", 0.0, cut="zoomin", fx=lambda im, t: im.point(BRIGHT))]


BRIGHT = [int(255 * (v / 255) ** 0.72) for v in range(256)] * 3


def review(t):
    """A five star card from a capybara."""
    im = pbox(720, 236, CREAM, c=12).copy(); d = ImageDraw.Draw(im); d.text((48, 74), "5.0", font=font(66, "t"), fill=INK, anchor="lm")
    for i in range(5):
        x, y = 262 + i * 80, 70; p = []
        for k in range(10):
            a = -math.pi / 2 + k * math.pi / 5; r = 34 if k % 2 == 0 else 15; p.append((x + r * math.cos(a), y + r * math.sin(a)))
        d.polygon(p, fill=(255, 176, 0), outline=INK, width=4)
    d.text((48, 146), "\u201cVery warm. Free orange.\u201d", font=font(44, "b"), fill=INK, anchor="lm"); d.text((48, 196), "a happy capybara", font=font(32, "reg"), fill=(110, 104, 128), anchor="lm"); return im


def o9(img, t, once):
    if t > 1.4:
        chip(img, 3)
    if t < y1:
        once(0.74, "unblur"); once(1.42, "reveal_big")
        for k, w in enumerate(("What", "Is", "This")):
            a = W_(9, 0, w) - 0.04; b = W_(9, 0, ("Is", "This", "This")[k]) - 0.04 if k < 2 else y1 - 0.5
            if a <= t < b:
                once(a, "hit"); slam(img, t, a, w.upper() + ("?" if k == 2 else ""), W / 2, 430, 46, (WHITE, WHITE, GOLD)[k], mode="pop")
        return flash(img, t, 1.42, 0.35, k=0.7)
    if t < y4:
        for a, b, w, c in ((y1, y2, "GRAVITY: OFF", WHITE), (y2, y3, "FREE SHOWER", (150, 224, 255)), (y3, y4, "NEXT STOP: NOWHERE", (255, 206, 46))):
            if a <= t < b:
                label(img, t, a + 0.08, w, W / 2 + 60, 112, c, 58, once=once, side="l" if a == y2 else "r"); once(a + 0.1, "sparkle" if a == y1 else "water" if a == y2 else "propeller")
        return
    if t < y7:
        for a, b, w, c in ((y4, y5, "EVERY LEAF MOVES", (180, 240, 130)), (y5, y6, "REAL REFLECTIONS", (150, 224, 255)), (y6, y7, "HELLO, FISH!", (255, 180, 80))):
            if a <= t < b:
                label(img, t, a + 0.08, w, W / 2 + 60, 112, c, 58, once=once, side="l" if a == y5 else "r"); once(a, "wind" if a == y4 else "water" if a == y5 else "splash")
        return
    if t < y8:
        label(img, t, W_(9, 3, "rivers") - 0.05, "RIVERS OF LAVA", W / 2, 200, (255, 130, 40), 62, once=once, tcol=WHITE); once(y7 + 0.1, "lava"); return
    if t < y9:
        label(img, t, W_(9, 3, "crystals") - 0.3, "CRYSTALS", W / 2, 200, CYAN, 62, once=once, snd="crystal"); [once(y8 + 0.25 + k * 0.42, "dig") for k in range(3)]; return
    if t < y10:
        label(img, t, W_(9, 4, "spa") - 0.05, "THE CAPYBARA SPA", W / 2, 160, (255, 196, 120), 62, once=once); once(y9 + 0.1, "bubbles"); a = L(9, 4, 1.0) + 0.15
        if t > a:
            once(a, "ding5"); paste_c(img, shadowed(review(t)), 1470, 420 + 700 * (1 - ease_back((t - a) / 0.35)), rot=-3)
        return
    label(img, t, W_(9, 5, "oranges") - 0.05, "FREE ORANGE HATS", W / 2, 160, (255, 160, 40), 58, W_(9, 5, "This") - W_(9, 5, "oranges") - 0.05, once=once); ts = W_(9, 5, "favorite") - 0.1; label(img, t, ts, "MY FAVORITE GAME", W / 2, 160, WHITE, 66, None, INK, pix("heart", 8), once=once, snd="levelup"); once(y10, "bubbles")
    for k in range(18):
        a = ts + k * 0.07; u = t - a
        if 0 < u < 1.6:
            r = random.Random(k + 40); paste_c(img, pix("heart", 8 + k % 3 * 3), r.uniform(200, 1720) + 40 * math.sin(u * 5 + k), 820 - u * 430, ease_back(u / 0.2) * (1 - ease((u - 1.1) / 0.5)))


OV[9] = o9

# ============================================================ 10  JUST TYPE IT
z0 = W_(10, 0, "press") - 1.12
z1, z2, z3, z4 = z0 + 4.95, L(10, 3) - 0.12, L(10, 3) + 0.86, L(10, 4) - 0.12
z5, z6, z7, z8, z9 = L(10, 5) - 0.12, L(10, 5) + 0.82, L(10, 6, 1.0) + 0.02, L(10, 8) - 0.1, L(10, 10) - 0.1
CUTX = DUR[10] - z9                              # clip time of c_sub at the end of part 10
SC[10] = [V(0, z0, "c_spawn", 1.6, speed=1.0), V(z0, z1, "c_type1", 0.0, cut="punch"), V(z1, z2, "c_castle", 0.0, speed=1.1, cut="cols"), V(z2, z3, "c_night", 0.6, cut="punch", fx=lambda im, t: dim(blur(im, 5, 1.6, 0), 0.25)), V(z3, z4, "c_village", 0.0, cut="cols"), V(z4, z5, "c_bots", 2.0, speed=0.98, cut="whip_l"), V(z5, z6, "c_bots", 4.1, speed=0.9, cut="punch", fx=lambda im, t: dim(blur(im, 5, 1.6, 0), 0.25)), V(z6, z7, "c_rocket", 0.1, speed=1.0, cut="cols"), V(z7, z8, "c_launch", 0.25, cut="punch"), V(z8, z9, "c_capy", 0.0, cut="tile"), V(z9, DUR[10], "c_sub", 0.0, cut="flap")]


def cmd(img, t, t0, word, once, enter=0.72):
    """Key T goes down and a word is typed into a big stone bar."""
    u = t - t0; once(t0 + 0.08, "key"); y = 460; paste_c(img, shadowed(key_cap("T", 1 if 0.08 < u < 0.2 else 0, 190)), 330, y, ease_back(u / 0.2)); n = int(max(0, (u - 0.2) / (enter - 0.24)) * len(word)) if u < enter - 0.04 else len(word); on = u > enter; k = ease_back((u - 0.03) / 0.22)
    if k > 0:
        im = pbox(1240, 210, GOLD if on else (30, 28, 50), c=14).copy()
        if n: q = vox(word[:n], 17, WHITE); im.alpha_composite(q, (60, 105 - q.height // 2))
        if not on and int(t * 6) % 2 == 0: ImageDraw.Draw(im).rectangle([70 + (vox(word[:n], 17, WHITE).width if n else 0), 52, 92 + (vox(word[:n], 17, WHITE).width if n else 0), 158], fill=WHITE)
        paste_c(img, shadowed(im), 1110, y, k * (1 + 0.06 * max(0, 1 - abs(u - enter) / 0.08)))
    for i in range(len(word)):
        once(t0 + 0.2 + i * (enter - 0.24) / len(word), "key")
    once(t0 + enter, "enter")


def counter(img, t, t0, t1, n, word, y=170):
    v = int(n * ease((t - t0) / (t1 - t0))); paste_c(img, vox(f"{v:,} {word}", 15 if v < n else 16, WHITE if v < n else GOLD), W / 2, y, 1 + 0.14 * max(0, 1 - abs(t - t1 - 0.06) / 0.1))


def o10(img, t, once):
    if t < z5 or t > z6:
        chip(img, 3)
    if t < z0 + 1.0:
        ta = W_(10, 0, "crazy") - 0.3; slam(img, t, ta, "THE CRAZY PART", W / 2, 250, 24, GOLD, z0 + 0.98 - ta); once(ta + 0.2, "blocks_land")
    if t < z0:
        return
    if t < z1:
        tk = z0 + 1.12; [once(z0 + 2.05 + k * 0.25, "key") for k in range(6)]; once(z0 + 4.3, "enter")
        if t < z0 + 2.3:
            once(tk, "key"); paste_c(img, shadowed(key_cap("T", 1 if tk < t < tk + 0.18 else 0, 240)), W / 2, 420, ease_back((t - z0 - 0.35) / 0.25) * (1 - ease((t - z0 - 2.05) / 0.2)))
        label(img, t, W_(10, 0, "type") - 0.05, "TYPE ANYTHING", W / 2, 190, WHITE, 60, once=once); return
    if t < z2:
        tb = z1 + 4.0 / 1.1; once(z1 + 0.1, "build"); once(z1 + 1.9, "build"); once(tb, "win"); once(tb + 0.3, "fireworks"); counter(img, t, z1, tb, 22026, "BLOCKS"); label(img, t, W_(10, 2, "I") - 0.05, "MY WORK: 0 BLOCKS", W / 2, 330, WHITE, 50, once=once, rot=-2); return
    if t < z3:
        cmd(img, t, z2, "VILLAGE", once); return
    if t < z4:
        once(z3 + 0.05, "build"); once(z3 + 1.6, "win"); counter(img, t, z3, z3 + 1.6, 8360, "BLOCKS"); return
    if t < z5:
        label(img, t, W_(10, 4, "nine") - 0.05, "9 TINY ROBOTS", W / 2, 180, ORG, 70, None, WHITE, claude_icon(84, t * 60, WHITE), once=once, snd="robot"); [once(z4 + 0.4 + k * 0.3, "robot_s") for k in range(7)]; tl = W_(10, 4, "love")
        for k in range(12):
            u = t - tl - k * 0.05
            if 0 < u < 1.2:
                r = random.Random(k + 9); paste_c(img, pix("heart", 8 + k % 3 * 3), r.uniform(300, 1620), 800 - u * 430, ease_back(u / 0.2) * (1 - ease((u - 0.8) / 0.4)))
        return
    if t < z6:
        cmd(img, t, z5, "ROCKET", once); return
    if t < z7:
        once(z6 + 0.05, "build"); a = [W_(10, 6, w) - 0.05 for w in ("Three", "Two", "One")] + [z7]; counter(img, t, z6, z6 + 2.7, 850, "BLOCKS") if t < a[0] else None
        for k in range(3):
            if a[k] <= t < a[k + 1]:
                once(a[k], "beep"); slam(img, t, a[k], str(3 - k), W / 2, 420, 70, (RED, (255, 146, 22), GOLD)[k], mode="pop")
        return
    if t < z8:
        once(z7, "launch"); u = t - z7; tf = W_(10, 7, "flies") - 0.05; label(img, t, tf, "IT FLIES!", W / 2, 730, GOLD, 76, once=once, snd="win"); return shake(img, t, z7, 2.2, 26)
    if t < z9:
        [once(z8 + 0.02 + k * 0.065, "key") for k in range(8)]; once(z8 + 0.73, "enter"); [once(z8 + 1.7 + k * 0.42, "boing") for k in range(9)]; a = L(10, 9) - 0.05
        if t > a:
            once(a, "pop"); im = pbox(760, 210, (64, 150, 255), c=12).copy(); d = ImageDraw.Draw(im); d.text((46, 66), "WEATHER TODAY", font=font(46, "t"), fill=WHITE, anchor="lm"); im.alpha_composite(vox("100% CAPYBARA", 7, GOLD), (40, 110)); paste_c(img, shadowed(im), 1440, 230 - 420 * (1 - ease_back((t - a) / 0.3)), rot=-2)
        return
    once(z9 + 0.2, "key"); [once(z9 + 0.35 + k * 0.125, "key") for k in range(9)]; once(z9 + 1.9, "enter"); once(z9 + 0.3, "riser_s"); label(img, t, z9 + 0.15, "THE MAGIC WORD", W / 2, 180, GOLD, 60, once=once)


OV[10] = o10

# ============================================================ 11  SUBSCRIBE
_s0 = CUTX - XF                                  # the clip goes on without a cut
s1 = min(9.0 - _s0 - 0.05, W_(11, 1, "And") - 0.12)
SC[11] = [V(0, s1, "c_sub", _s0), B(s1, DUR[11], lambda t: stage(t, 0), cut="flap")]


def o11(img, t, once):
    if t < s1:
        chip(img, 3); tb = 1.9 - _s0; once(tb + 0.15, "build"); once(4.75 - _s0, "win"); once(4.9 - _s0, "fireworks"); once(4.75 - _s0 + 1.2, "robot"); th = W_(11, 1, "Hit") + 0.32; click(img, t, th, sub_button(0), sub_button(1), W / 2, 700, once, RED, (1500, 1250), W_(11, 1, "Hit") - 0.45); once(th + 0.1, "bell"); return
    rays(img, W / 2, 440, t, (255, 255, 255), 16); q = discord_card(); once(s1 + 0.05, "whoosh"); paste_c(img, shadowed(q, 20, 0.5, 16), W / 2, 430, ease_back((t - s1) / 0.32) * (1 + 0.012 * math.sin(t * 5)), rot=1.2 * math.sin(t * 1.7)); once(s1 + 0.3, "discord"); td = W_(11, 1, "link") - 0.05; label(img, t, td, "LINK IN THE DESCRIPTION", W / 2, 768, GOLD, 50, None, INK, pix("arrow", 5), once=once)


OV[11] = o11

# ============================================================ 12  THE TITAN
_a = 3.95
t1, t2, t3, t4, t5, t6 = _a, L(12, 2) + 0.05, L(12, 3) - 0.15, L(12, 3, 1.0) + 0.55, L(12, 4) - 0.1, L(12, 4, 1.0) + 0.05
t7, t8, t9 = L(12, 5) - 1.22, L(12, 6) - 0.1, L(12, 7) - 0.12
SC[12] = [V(0, t1, "c_shake", 0.0, speed=1.0), V(t1, t2, "c_titan", 0.05, cut="punch"), V(t2, t3, "c_call", 0.0, cut="flap"), V(t3, t4, "c_ride", 0.2, speed=1.3, cut="zoomin"), V(t4, t5, "c_ride2", 0.1, cut="whip_l"), V(t5, t6, "c_fight", 0.1, cut="punch"), V(t6, t7, "c_fight2", 0.2, cut="slice"), V(t7, t8, "c_dead", 0.25, cut="zoomin"), V(t8, t9, "c_win", 0.0, speed=1.15, cut="cols"), V(t9, DUR[12], "c_isl", 0.2, speed=0.95, cut="tile", fx=lambda im, t: blur(im, 6, 2.2, 0.28))]


def o12(img, t, once):
    if t < t9:
        chip(img, 3)
    if t < t1:
        ts = 0.95; once(ts, "quake"); once(ts + 1.2, "quake"); label(img, t, 0.55, "NIGHT TWO", W / 2, 118, (120, 110, 230), 66, 1.6, WHITE, once=once); return shake(img, t, ts, 2.6, 16)
    if t < t2:
        once(t1 + 0.05, "roar_big"); th = W_(12, 1, "Seventeen") - 0.05; label(img, t, th, "17 BLOCKS TALL", 480, 500, PURP, 54, None, WHITE, side="l", once=once); tr = t1 + 3.35; once(tr, "whoosh_low"); label(img, t, W_(12, 1, "throws") - 0.05, "ROCKS! ROCKS!", 480, 640, RED, 54, None, WHITE, side="l", once=once); once(t1 + 4.05, "explode2"); return shake(shake(img, t, t1 + 0.1, 0.9, 22), t, t1 + 4.05, 0.5, 26)
    if t < t3:
        tk = t2 + 0.2; once(tk, "key"); paste_c(img, shadowed(key_cap("F", 1 if tk < t < tk + 0.2 else 0, 240)), 400, 480, ease_back((t - t2) / 0.2) * (1 - ease((t - t2 - 1.5) / 0.25))); once(tk + 0.35, "horn_low"); once(t2 + 2.1, "wings"); once(t2 + 2.7, "wings"); once(t2 + 3.3, "roar"); label(img, t, W_(12, 2, "dragon") - 0.1, "MY DRAGON", W / 2, 120, CYAN, 72, once=once); return
    if t < t5:
        once(t3 + 0.05, "wings"); once(t3 + 0.7, "wings"); once(t3 + 0.3, "windfly"); label(img, t, W_(12, 3, "ride") - 0.15, "I CAN RIDE IT!", W / 2, 120, GOLD, 66, 1.2, once=once, snd="levelup"); [once(t4 + 0.2 + k * 0.6, "wings") for k in range(3)]; once(t4 + 0.9, "roar"); return
    if t < t7:
        once(t5 + 0.02, "fire"); once(t6 + 0.05, "fire"); label(img, t, W_(12, 4, "blue") - 0.05, "BLUE FIRE", W / 2, 180, CYAN, 84, once=once); [once(t5 + 0.5 + k * 0.5, "hurt_big") for k in range(6)]; return shake(img, t, t5, 0.6, 16)
    if t < t8:
        te = t7 + 1.25; once(te - 1.2, "roar_big"); once(te, "explode"); once(te + 0.35, "win"); once(te + 0.6, "fireworks"); return shake(flash(img, t, te, 0.35, (220, 240, 255)), t, te, 0.7, 40)
    if t < t9:
        once(t8 + 0.05, "build"); once(t8 + 2.45, "win"); once(t8 + 2.6, "fireworks"); return
    ts = W_(12, 7, "Eleven") - 0.4; label(img, t, t9 + 0.1, "1 HOUR", W / 2, 170, GOLD, 74, once=once); to = W_(12, 7, "Out") - 0.05
    if t < ts + 0.12:
        if t > to: paste_c(img, vox("?/10", 40, WHITE), W / 2, 450, ease_back((t - to) / 0.25)); once(to, "drumroll")
    once(ts + 0.35, "blocks_land"); once(ts + 0.5, "score_big"); word3d(img, "k_s11", t, ts, W / 2, 480, 1.2)
    for k in range(5):
        burst(img, t, ts + 0.5 + k * 0.32, (960, 420, 1500, 700, 1240)[k], (480, 330, 360, 620, 250)[k], [GOLD, WHITE, CYAN, (255, 120, 200)], 36, k, 1200)
    once(ts + 0.8, "fireworks"); return shake(img, t, ts + 0.4, 0.6, 26)


OV[12] = o12

# ============================================================ 13  SIDE BY SIDE
q0, q9 = L(13, 1) - 0.1, L(13, 4) - 0.12
NUM = ((32901, "10 MIN", R1, "mossy"), (90926, "30 MIN", R2, "planks"), (182620, "1 HOUR", R3, "gold"))


def f13(ims, t):
    a = [ease((t - L(13, k + 1) + 0.15) / 0.25) for k in range(3)]; cur = sum(1 for v in a if v > 0.5) - 1; k = [1.0 if t < q0 or j == cur else 0.55 if j < cur else 0.4 for j in range(3)]; return strip3(ims, t, k)


SC[13] = [M(0, q9, [V(0, 0, "a_wide", 0.2, speed=0.6), V(0, 0, "b_wide", 0.2, speed=0.6), V(0, 0, "c_wide", 1.0)], f13), B(q9, DUR[13], lambda t: stage(t, 0), cut="cols")]
_cube = {}


def tower(img, t, t0, n, cx, name):
    """A tower of blocks as tall as the code."""
    if t < t0:
        return
    if name not in _cube:
        _cube[name] = cube(name, 62)
    c = _cube[name]; m = int(math.ceil(n / 182620 * 6.8))
    for i in range(m):
        u = (t - t0 - i * 0.07) / 0.22
        if u > 0:
            paste_c(img, c, cx, 800 - i * 58 - 700 * (1 - bounce(u)))


def o13(img, t, once):
    if t < q9:
        for j, (n, w, c, tx) in enumerate(NUM):
            t0 = L(13, j + 1) - 0.05; x = 317 + j * 643; label(img, t, 0.25 + j * 0.12, w, x, 96, c, 56, once=once)
            if t > t0:
                tower(img, t, t0 + 0.05, n, x, tx); [once(t0 + 0.2 + i * 0.07, "place") for i in range(int(math.ceil(n / 182620 * 6.8)))]; v = int(n * ease_out((t - t0) / 1.2)); once(t0, "count"); y = 232; paste_c(img, vox(f"{v:,}", 11, WHITE if v < n else c), x, y); paste_c(img, label_img("LETTERS OF CODE", 30, WHITE), x, 316, ease_back((t - t0 - 0.2) / 0.25))
        return
    tm = W_(13, 4, "me") - 0.05; label(img, t, tm, "AND ME?", W / 2, 150, WHITE, 70, once=once); tp = W_(13, 4, "I") - 0.1; n = int(max(0, (t - tp) / (L(13, 4, 1.0) - tp + 0.1)) * len(PROMPT)); once(tp, "typing_s"); ts = L(13, 4, 1.0) + 0.2; once(ts, "send"); paste_c(img, shadowed(prompt_card(PROMPT, n, t, 1240, 330, None if t < ts else t - ts)), W / 2, 440, ease_back((t - q9) / 0.3)); stamp(img, t, ts + 0.15, "1 SENTENCE", 1370, 680, GOLD, 90, -6, INK); once(ts + 0.2, "stamp")


OV[13] = o13

# ============================================================ 14  END
o1a, o2a, o3a = W_(14, 0, "Thirty") - 0.1, W_(14, 0, "One") - 0.1, L(14, 1) - 0.12
o4a, o5a, o6a = L(14, 2) - 0.12, L(14, 3) - 0.12, L(14, 4) - 0.12
_pick = (("10", "ten", R1), ("30", "thirty", R2), ("60", "sixty", R3))


def f14c(ims, t):
    """The three games on cards; each card jumps when its number is said."""
    im = stage(t, 0)
    for j, (q, (_, w, c)) in enumerate(zip(ims, _pick)):
        e = ease_back((t - o3a - 0.16 - j * 0.12) / 0.38)
        if e > 0:
            b = pbox(596, 372, c, c=11).copy(); b.paste(q.crop((38, 0, 1882, 1080)).resize((548, 321), Image.BILINEAR), (24, 25)); v = t - W_(14, 1, w) + 0.08; paste_c(im, shadowed(b), 346 + j * 614, 505 + 700 * (1 - e) + 5 * math.sin(t * 2.2 + j), 1 + (0.07 * math.sin(min(v / 0.3, 1) * math.pi) if v > 0 else 0), rot=(1.6, -1.2, 1.4)[j])
    return im


SC[14] = [V(0, o1a, "a_wide", 1.0), V(o1a, o2a, "b_wide", 1.0, cut="cols"), V(o2a, o3a, "c_wide", 5.0, cut="cols"), M(o3a, o4a, [V(0, 0, "a_pig", 0.1), V(0, 0, "b_king", 4.6), V(0, 0, "c_fight2", 0.2)], f14c, cut="flap"), V(o4a, o5a, "c_word500", 0.3, speed=1.12, cut="punch"), B(o5a, o6a, lambda t: stage(t + 3, 3), cut="tile"), V(o6a, DUR[14], "c_bye", 0.0, speed=4.95 / (DUR[14] - o6a), cut="zoomin")]


def bubble(text, col, k=1.0):
    """A comment bubble."""
    im = Image.new("RGBA", (470, 330), (0, 0, 0, 0)); b = pbox(470, 270, col, c=14); im.alpha_composite(b, (0, 0)); d = ImageDraw.Draw(im); d.polygon([(90, 256), (90, 326), (160, 256)], fill=INK); d.polygon([(102, 250), (102, 300), (150, 250)], fill=shade(col, 0.8)); q = vox(text, 24, WHITE); im.alpha_composite(q, (235 - q.width // 2, 132 - q.height // 2)); return im


_bb = {}


def o14(img, t, once):
    if t < o3a:
        for a, b, w in ((0.6, o1a, "k_toy"), (o1a, o2a, "k_game"), (o2a, o3a, "k_world")):
            if a <= t < b:
                t0 = max(a - 0.1, W_(14, 0, {"k_toy": "toy", "k_game": "game", "k_world": "world"}[w]) - 0.95); once(t0 + 0.6, "blocks_land"); word3d(img, w, t, t0, W / 2, 470, 1.2)
        label(img, t, 0.4, "10 MINUTES", W / 2, 130, R1, 58, o1a - 0.4, once=once); label(img, t, o1a + 0.02, "30 MINUTES", W / 2, 130, R2, 58, o2a - o1a, once=once); label(img, t, o2a + 0.02, "1 HOUR", W / 2, 130, R3, 58, once=once)
        if t > o2a: once(o2a, "reveal_big")
        return
    if t < o4a:
        label(img, t, o3a + 0.1, "WHICH ONE WOULD YOU PLAY?", W / 2, 120, WHITE, 64, once=once); [once(o3a + 0.16 + j * 0.12, "swoosh") for j in range(3)]
        for j, (w, k, c) in enumerate(_pick):
            a = W_(14, 1, k) - 0.08
            if w not in _bb: _bb[w] = shadowed(bubble(w, c))
            if t > a: once(a, "pop"); paste_c(img, _bb[w], 346 + j * 614, 704 + 8 * math.sin(t * 4 + j), 0.64 * ease_back((t - a) / 0.28), rot=3 * math.sin(t * 3 + j * 2))
        label(img, t, W_(14, 1, "Comment") - 0.05, "COMMENT:", W / 2, 246, GOLD, 56, once=once); return
    if t < o5a:
        once(o4a + 0.1, "build"); once(W_(14, 2, "Five") + 0.4, "win"); a = W_(14, 2, "Claude") - 0.1; once(a + 0.55, "blocks_land"); once(a + 0.8, "score_big"); word3d(img, "k_10h", t, a, W / 2, 694, 1.1, gold=True, edge=9); return shake(img, t, a + 0.6, 0.4, 18)
    if t < o6a:
        rays(img, W / 2, 470, t, (255, 255, 255), 14); a, b, c = W_(14, 3, "like") + 0.1, W_(14, 3, "subscribe") + 0.12, W_(14, 3, "Discord") - 0.3; click(img, t, a, like_button(0), like_button(1), 480, 210, once, (64, 150, 255), (300, 1250), o5a + 0.05); click(img, t, b, sub_button(0), sub_button(1), 1300, 210, once, RED, (1500, 1250), o5a + 0.15); once(b + 0.1, "bell")
        if t > c: once(c, "discord"); paste_c(img, discord_card(), W / 2, 560, 0.74 * ease_back((t - c) / 0.28))
        return
    tb = W_(14, 4, "bye") - 0.1; slam(img, t, tb, "BYE!", W / 2, 220, 38, GOLD, None, mode="drop"); once(tb + 0.2, "blocks_land"); [once(o6a + 0.4 + k * 0.8, "capy") for k in range(4)]; e = DUR[14] - 2.4
    label(img, t, L(14, 4) + 0.05, "SEE YOU IN THE NEXT ONE", W / 2, 130, WHITE, 52, tb - L(14, 4) - 0.1, once=once)
    if t > e:
        click(img, t, e + 0.75, sub_button(0), sub_button(1), W / 2, 640, once, RED, (1600, 1250), e); once(e + 0.85, "bell")
    k = ease((t - DUR[14] + 0.55) / 0.5); return dim(img, k) if k > 0 else None


OV[14] = o14

# ============================================================ ambience, music levels and where a new song starts
E_ = lambda n: DUR[n]
AMB = {1: [(0, a3, "day", .5)], 4: [(b2, b3, "day", .6), (c1, c2, "cave", .7), (c2, c3, "day", .5), (c3, c4, "night", .6), (c4, d3, "day", .6), (d3, d4, "night", .6), (d4, e1, "day", .6)], 5: [(0, g4, "day", .7), (g4, h1, "space", .8), (h1, h2, "night", .7), (h2, h3, "day", .6), (i1, i4, "wind", .7), (i4, E_(5), "day", .4)],
       6: [(j2, k6, "day", .6), (k6, l3, "night", .6), (l3, l4, "day", .6), (l4, E_(6), "night", .5)], 7: [(0, p3, "day", .7), (p3, q4, "night", .7), (q4, E_(7), "day", .5)], 8: [(u2, v1, "day", .6), (v1, w1, "wind", .5), (w2, x4, "day", .6)], 9: [(1.4, y7, "day", .8), (y7, y8, "lava", .9), (y8, y9, "cave", .9), (y9, E_(9), "day", .8)],
       10: [(0, z2, "day", .7), (z2, z3, "night", .5), (z3, E_(10), "day", .7)], 11: [(0, s1, "day", .7)], 12: [(0, t9, "night", .8), (t9, E_(12), "day", .4)], 13: [(0, q9, "day", .5)], 14: [(0, o3a, "day", .5), (o4a, o5a, "day", .5), (o6a, E_(14), "day", .8)]}
MUS = {1: [(0, "HOOK"), (a2, "P3"), (a3, "TICK"), (W_(1, 3, "Only"), "RULES"), (a4, "BOSS")], 2: [(0, "FUN"), (L(2, 2), "TICK")], 3: [(0, "RULES"), (W_(3, 3, "zero"), "CUT"), (W_(3, 3, "broken"), "TICK")],
       4: [(0, "CUT"), (0.5, "TICK"), (W_(4, 0, "Go"), "B1"), (b3, "FUN"), (c1, "B1"), (d1, "TICK"), (d4, "B1"), (e3, "P1")], 5: [(0, "P1"), (g4, "SOFT"), (h1, "NIGHT"), (h2, "P1"), (i2, "B1"), (i2 + 1.85, "CUT"), (i3, "P1")],
       6: [(0, "CUT"), (0.5, "TICK"), (1.3, "B2"), (j2, "P2"), (k6, "NIGHT"), (l1, "B2"), (l4, "P2")], 7: [(0, "P2"), (p2, "NIGHT"), (p4 + 1.2, "BOSS"), (q2, "CUT"), (q2 + 0.9, "P2"), (W_(7, 8, "crazy") - 0.15, "NIGHT")],
       8: [(0, "CUT"), (0.5, "TICK"), (1.4, "B3"), (v1, "TICK"), (w1, "B3"), (w4, "SOFT"), (W_(8, 5, "Yes"), "P2"), (x3, "B3"), (x4, "CUT")], 9: [(0, "CUT"), (1.42, "WOW"), (y1, "P3"), (y7, "NIGHT"), (y9, "SOFT"), (W_(9, 5, "favorite") - 0.1, "P3")],
       10: [(0, "B3"), (z1, "P3"), (z2, "TICK"), (z3, "P3"), (z5, "TICK"), (z6, "B3"), (W_(10, 6, "Three") - 0.05, "TICK"), (z7, "P3"), (z8, "FUN"), (z9, "TICK")], 11: [(0.1, "P3"), (s1, "FUN")], 12: [(0, "NIGHT"), (t1, "BOSS"), (t2, "NIGHT"), (t3, "P3"), (t7, "BOSS"), (t7 + 1.25, "CUT"), (t7 + 1.7, "WOW"), (t9, "TICK"), (W_(12, 7, "Eleven") - 0.4, "P3")],
       13: [(0, "TICK"), (L(13, 1), "B1"), (L(13, 2), "B2"), (L(13, 3), "P3"), (q9, "TICK")], 14: [(0, "P1"), (o1a, "P2"), (o2a, "P3"), (o3a, "FUN"), (o4a, "P2"), (o5a, "FUN"), (o6a, "P3")]}
SONG = [(1, 0, "AB", 0), (4, 0.5, "ABA", 0), (6, 0.5, "BAC", 2), (7, p4 + 1.2, "X", 0), (7, q2 + 0.9, "B", 2), (8, 0.5, "CAB", 0), (9, 1.42, "BACB", 3), (12, 0, "C", 0), (12, t1, "X", 0), (12, t3, "B", 3), (12, t7 + 1.7, "BA", 3), (13, 0, "A", 0), (14, 0, "ABC", 3)]
