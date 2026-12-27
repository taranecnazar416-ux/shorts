"""Transitions (between parts, 18 frames) and short cuts (8 frames), all with toys from the game: potato, butter, tape, fork, cape, pan."""
from ui import *
from ui import _st

S2 = lambda u: math.sin(math.pi * min(1, max(0, u)))


def mask(fn, soft=0):
    m = Image.new("L", (W, H), 0); fn(ImageDraw.Draw(m)); return m.filter(ImageFilter.GaussianBlur(soft)) if soft else m


def t_roll(A, B_, u):
    """A huge potato rolls through; behind it is the next scene."""
    e = ease(u) * .55 + u * .45; r = 560; x = lerp(-r - 260, W + r + 260, e); out = A.copy(); out.paste(B_, (0, 0), mask(lambda d: (d.rectangle([-10, 0, max(-9, x), H], fill=255)))); q = spr("smile", 1180, True); paste_c(out, q, x, H / 2 + 20 - 40 * abs(math.sin(e * 9)), 1, 1, -e * 720); d = ImageDraw.Draw(out); rr = random.Random(3)
    for i in range(16): px, py = x - 420 - rr.uniform(0, 520), H - rr.uniform(0, 210); s = rr.uniform(20, 70) * (1 - .5 * rr.random()); d.ellipse([px - s, py - s, px + s, py + s], fill=mix((216, 170, 110), WHITE, rr.random() * .5))
    return out


def t_butter(A, B_, u):
    """Melted butter runs down over the picture and drips away."""
    out = (A if u < .5 else B_).copy(); cols = 13; r = random.Random(5); sp = [r.uniform(0, .34) for _ in range(cols + 1)]
    def shape(d, dy, col):
        P = []
        for i in range(cols * 8 + 1):
            k = i / 8; a = int(k); f = k - a; s = sp[min(cols, a)] * (1 - ease(f)) + sp[min(cols, a + 1)] * ease(f)
            v = ease_in((u * 2 - s * .55) / .72 + .0) if u < .5 else 0; P.append((k * W / cols, v * (H + 160) + dy + (26 * math.sin(k * 5) if 0 < v < 1 else 0)))
        if u < .5: d.polygon([(0, -20)] + P + [(W, -20)], fill=col)
        else:
            Q = [];
            for i in range(cols * 8 + 1):
                k = i / 8; a = int(k); f = k - a; s = sp[cols - min(cols, a)] * (1 - ease(f)) + sp[cols - min(cols, a + 1)] * ease(f); v = ease(((u - .5) * 2 - s * .55) / .78); Q.append((k * W / cols, v * (H + 200) - 60 + dy))
            d.polygon(Q + [(W, H + 260), (0, H + 260)], fill=col)
    d = ImageDraw.Draw(out); shape(d, 26 if u < .5 else -26, (214, 150, 20)); shape(d, 0, (255, 212, 74)); shape(d, -60 if u < .5 else 60, (255, 226, 116)); return out


def t_tape(A, B_, u):
    """Strips of tape cover the old scene and are pulled off again."""
    out = (A if u < .5 else B_).copy(); d = ImageDraw.Draw(out); n = 6; C = (YEL, RED, SKY, GREEN, PINK, ORG)
    for i in range(n):
        g = 1 if i % 2 else -1; v = ease((u * 2 - i * .07) / .62) if u < .5 else 1; w = ease(((u - .5) * 2 - i * .07) / .62) if u >= .5 else 0; y0 = i * H / n - 14; y1 = (i + 1) * H / n + 14; a, b = -80 + (W + 160) * w, -80 + (W + 160) * v
        if g < 0: a, b = W - b, W - a
        if b - a < 4: continue
        z = [(a + (12 if k % 2 else 0), y0 + (y1 - y0) * k / 12) for k in range(13)]; q = [(b - (12 if k % 2 else 0), y0 + (y1 - y0) * k / 12) for k in range(12, -1, -1)]; d.polygon([(x, y + 8) for x, y in z + q], fill=shade(C[i], .7)); d.polygon(z + q, fill=C[i]); d.rectangle([a + 20, y0 + 22, b - 20, y0 + 38], fill=mix(C[i], WHITE, .35)) if b - a > 60 else None
    return out


def t_fork(A, B_, u):
    """A fork stabs the old page and pulls it out of the picture."""
    q = spr("fork", 1000, True); out = B_.copy(); v = ease_out(u / .32); w = ease_in((u - .38) / .62); p = Image.new("RGBA", (W + 40, H + 40), WHITE + (255,)); p.paste(A, (20, 20)); paste_c(out, shadowed(p, 12, .4, 10).resize((W, H)) if 0 else p, W / 2 + 80 * w, H / 2 + 1500 * w + 14 * S2(u / .4), 1, 1, -13 * w); fy = lerp(-700, 280, v) + 1500 * w; paste_c(out, q.rotate(180, expand=True), W / 2 + 120 * w, fy, 1, 1, -13 * w); return out


def t_cape(A, B_, u):
    """A red cape swings over the picture."""
    out = (A if u < .5 else B_).copy(); e = u * 1.5 - .25; x0, x1 = lerp(-1500, W + 300, ease(u) * .6 + u * .4), 0; x1 = x0 + 1500 + 900 * S2(u); P = lambda x, k: [(x + 90 * math.sin(y / 170 + u * 9 + k) + .22 * y, y) for y in range(-20, H + 41, 30)]; d = ImageDraw.Draw(out)
    d.polygon(P(x0 - 60 * 1, 0) + P(x1 + 200, 1)[::-1], fill=(214, 44, 44)); n = 7
    for i in range(n): a = lerp(x0, x1 + 100, (i + .5) / n); w = (x1 - x0) / n * .4; d.polygon(P(a, i) + P(a + w, i + .5)[::-1], fill=(176, 28, 36) if i % 2 else (238, 74, 66))
    d.line(P(x1 + 200, 1), fill=YEL, width=26, joint="curve"); d.line(P(x0 - 60, 0), fill=YEL, width=26, joint="curve"); return out


def t_iris(A, B_, u):
    """Cartoon circle closes on the potato and opens again."""
    out = (A if u < .5 else B_).copy(); v = 1 - ease(u * 2) if u < .5 else ease(u * 2 - 1); r = 1140 * v; col = Image.new("RGB", (W, H), YEL); m = Image.new("L", (W, H), 255); ImageDraw.Draw(m).ellipse([W / 2 - r, H / 2 - r, W / 2 + r, H / 2 + r], fill=0); out.paste(col, (0, 0), m); d = ImageDraw.Draw(out)
    if r > 4: d.ellipse([W / 2 - r, H / 2 - r, W / 2 + r, H / 2 + r], outline=INK, width=16)
    paste_c(out, spr("front", 380), W / 2, H / 2, 1.1 * S2((u - .2) / .6) if .2 < u < .8 else 0, 1, 14 * math.sin(u * 14)); return out


def t_peel(A, B_, u):
    """The page is turned over from the corner."""
    e = ease(u); k = lerp(W + H * .5 + 60, -900, e); out = B_.copy(); s = .5; X = lambda y: k - s * y; out.paste(A, (0, 0), mask(lambda d: d.polygon([(-10, 0), (X(0), 0), (X(H), H), (-10, H)], fill=255))); d = ImageDraw.Draw(out); w = 420 * S2(u) + 60; sh = Image.new("L", (W, H), 0); ImageDraw.Draw(sh).polygon([(X(0), 0), (X(0) + 110, 0), (X(H) + 110, H), (X(H), H)], fill=120); out.paste((60, 40, 30), (0, 0), sh.filter(ImageFilter.BoxBlur(30))); d.polygon([(X(0) + 6, -5), (X(H) + 6, H + 5), (X(H) - w * .8, H + 5), (X(0) - w * 1.2, -5)], fill=PAPER)
    for i in range(8): a = i / 8; d.polygon([(X(0) - w * 1.2 * a, -5), (X(H) - w * .8 * a, H + 5), (X(H) - w * .8 * (a + .125), H + 5), (X(0) - w * 1.2 * (a + .125), -5)], fill=mix((225, 208, 180), PAPER, math.sin(math.pi * (a + .06))))
    d.line([(X(0) - w * 1.2, -5), (X(H) - w * .8, H + 5)], fill=(200, 180, 150), width=5); return out


def t_pan(A, B_, u):
    """Flipped in the air like a pancake."""
    q = (A if u < .5 else B_); c = abs(math.cos(math.pi * u)); out = board(u * 2, SKY, "dots"); h = max(6, int(H * (.30 + .70 * c ** 1.3) * max(.02, c))); w = int(W * (.62 + .38 * c)); y = H / 2 - 260 * S2(u); im = q.resize((w, h), Image.BILINEAR); d = ImageDraw.Draw(out); pw = 1100; py = H + 260 - 330 * S2(u); d.ellipse([W / 2 - pw / 2, py - 150, W / 2 + pw / 2, py + 150], fill=INK); d.ellipse([W / 2 - pw / 2 + 24, py - 130, W / 2 + pw / 2 - 24, py + 110], fill=(70, 78, 98)); d.rectangle([W / 2 + pw / 2 - 30, py - 30, W + 10, py + 30], fill=RED, outline=INK, width=8); d.rounded_rectangle([W / 2 - w / 2 - 14, y - h / 2 - 8, W / 2 + w / 2 + 14, y + h / 2 + 22], 18, fill=WHITE) if c < .97 else None; out.paste(im, (int(W / 2 - w / 2), int(y - h / 2))); return out


def t_stars(A, B_, u):
    """Paper stars fill the picture and fly away."""
    out = (A if u < .5 else B_).copy(); d = ImageDraw.Draw(out); r = random.Random(9); C = (YEL, RED, SKY, GREEN, PINK, WHITE); N = [(i, j) for j in range(5) for i in range(8)]
    for i, j in sorted(N, key=lambda q: (q[0] * 7 + q[1] * 13) % 11):
        x, y = (i + .5 + (j % 2) * .5 - .25) * W / 7.6, (j + .5) * H / 5; dl = (i + j) / 11 * .42; v = ease_out((u * 2 - dl) / .55) if u < .5 else 1 - ease_in(((u - .5) * 2 - dl) / .55); s = 330 * v
        if s > 6: th = (1 - v) * 2.4 + i; d.polygon(star_pts(x, y + 10, s + 12, .62, th), fill=INK); d.polygon(star_pts(x, y, s, .62, th), fill=C[(i * 2 + j) % 6])
    return out


def trans_frame(A, B_, u, kind):
    A, B_ = A.convert("RGB"), B_.convert("RGB"); return globals()["t_" + kind](A, B_, min(1, max(0, u))).convert("RGB")


def torn(x, seed=1, k=.12):
    r = random.Random(seed); return [(x + k * (H / 2 - y) + r.uniform(-16, 16), y) for y in range(-10, H + 31, 24)]


def cut_move(A, B_, u, kind):
    A, B_ = A.convert("RGB"), B_.convert("RGB"); s = math.sin(math.pi * u); e = ease(u)
    if kind in ("whip_l", "whip_r"):
        g = -1 if kind == "whip_l" else 1; x = int(W * e); out = Image.new("RGB", (W, H)); out.paste(mblur(A, 24 * s), (g * x, 0)); out.paste(mblur(B_, 24 * s), (g * (x - W), 0)); return out
    if kind in ("up", "down"):
        g = -1 if kind == "up" else 1; y = int(H * e); out = Image.new("RGB", (W, H)); out.paste(mblur(A, 24 * s, 1), (0, g * y)); out.paste(mblur(B_, 24 * s, 1), (0, g * (y - H))); return out
    if kind == "tear":                                  # torn paper edge runs across
        x = lerp(-120, W + 120, e); out = A.copy(); P = torn(x, 4); Q = torn(x + 34, 7); d = ImageDraw.Draw(out); d.polygon([(-200, -10)] + Q + [(-200, H + 30)], fill=PAPER); out.paste(zoom(B_, 1.08 - .08 * e), (0, 0), mask(lambda d: d.polygon([(-200, -10)] + P + [(-200, H + 30)], fill=255))); return out
    if kind == "circle":                                # round hole opens with a coloured ring
        r = 1200 * ease_out(u); out = A.copy(); d = ImageDraw.Draw(out)
        for o, c in ((190, RED), (120, YEL), (50, WHITE)): d.ellipse([W / 2 - r - o, H / 2 - r - o, W / 2 + r + o, H / 2 + r + o], fill=c)
        out.paste(B_, (0, 0), mask(lambda d: d.ellipse([W / 2 - r, H / 2 - r, W / 2 + r, H / 2 + r], fill=255))); return out
    if kind == "star":                                  # star shaped hole
        r = 2700 * ease_in(u * .5 + .42) + 60; r = lerp(80, 2700, e ** 1.6); out = A.copy(); d = ImageDraw.Draw(out); d.polygon(star_pts(W / 2, H / 2, r * 1.12 + 30, .5, u), fill=YEL); out.paste(B_, (0, 0), mask(lambda d: d.polygon(star_pts(W / 2, H / 2, r, .5, u), fill=255))); return out
    if kind == "punch":
        return zoom(A, 1 + 1.4 * u * 2) if u < .5 else zoom(B_, 1 + .6 * (1 - ease_out(u * 2 - 1)))
    if kind == "photo":                                 # old picture becomes a photo and falls
        out = B_.copy(); v = ease_in(u); q = A.resize((int(W * (1 - .3 * u)), int(H * (1 - .3 * u))), Image.BILINEAR).convert("RGBA"); f = Image.new("RGBA", (q.width + 44, q.height + 44), PAPER + (255,)); f.paste(q, (22, 22)); paste_c(out, f, W / 2 - 220 * v, H / 2 + 1300 * v, 1, 1, 22 * v); return out
    if kind == "blocks":                                # coloured paper stripes run ahead
        out = A.copy(); d = ImageDraw.Draw(out)
        for o, c in ((420, RED), (280, YEL), (140, SKY)): x = lerp(-500, W + 200, e) + o; d.polygon([(-20, 0), (x + 130, 0), (x - 130, H), (-20, H)], fill=c)
        x = lerp(-500, W + 200, e); out.paste(B_, (0, 0), mask(lambda d: d.polygon([(-20, 0), (x + 130, 0), (x - 130, H), (-20, H)], fill=255))); return out
    if kind == "bounce":                                # the new picture drops in and bounces
        v = u; y = -H * (1 - ease_back(v, 1.1)); out = Image.new("RGB", (W, H)); out.paste(A, (0, 0)); out.paste(B_, (0, int(min(0, y)))); return out
    return B_
