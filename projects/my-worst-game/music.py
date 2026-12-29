#!/usr/bin/env python3
"""Original sunny soundtrack, synthesised in numpy: ukulele, marimba, tuba bass, whistle, hand claps, shaker, toy brass, and one terrible out-of-tune keyboard for the bad game.
song(seconds, order, key) -> dict of stereo stems."""
import numpy as np
from scipy import signal
SR = 44100
BPM = 122
STEP = 60 / BPM / 4
BAR = STEP * 16
hz = lambda m: 440.0 * 2 ** ((m - 69) / 12)
STEMS = ("kick", "clap", "shaker", "bass", "uke", "marimba", "whistle", "glock", "brass", "toy")
_ = None
C, Am, F, G, Dm, E7, Em, Fm = (60, 64, 67, 72), (57, 64, 69, 72), (57, 60, 65, 69), (59, 62, 67, 71), (62, 65, 69, 74), (56, 62, 64, 71), (59, 64, 67, 71), (56, 60, 65, 68)
ROOT = {C: 36, Am: 33, F: 29, G: 31, Dm: 38, E7: 28, Em: 28, Fm: 29}
PROG = {"A": (C, Am, F, G, C, Am, F, G), "B": (F, G, C, Am, F, G, C, C), "C": (Am, Am, Dm, E7, Am, Am, F, E7), "D": (F, C, G, Am, F, C, G, C), "X": (Am, F, Am, E7, Am, F, Dm, E7)}
# one row = one bar of eight eighth notes
TUNE = {"A": [(76, _, 79, _, 76, 74, 72, _), (_, _, 69, 72, 76, _, _, _), (77, _, 76, _, 72, _, 69, _), (71, _, 74, _, 67, _, _, _), (76, _, 79, _, 76, 74, 72, _), (_, _, 72, 74, 76, _, 81, _), (81, _, 79, _, 77, _, 76, _), (74, _, 71, _, 72, _, _, _)],
        "B": [(84, _, _, 81, _, _, 77, _), (83, _, _, 79, _, _, 74, _), (79, _, 76, 79, _, 84, _, _), (_, _, 81, 83, 84, _, _, _), (84, _, _, 81, _, _, 86, _), (86, _, _, 83, _, _, 79, _), (84, _, 79, _, 76, _, 79, _), (84, _, _, _, _, _, _, _)],
        "C": [(69, _, _, 72, _, 71, _, _), (69, _, _, 64, _, _, _, _), (65, _, _, 69, _, 68, _, _), (64, _, 68, _, 71, _, _, _), (69, _, _, 72, _, 71, _, _), (69, _, _, 76, _, _, _, _), (77, _, 76, _, 72, _, 69, _), (71, _, 68, _, 64, _, _, _)],
        "D": [(72, _, _, _, 77, _, 76, _), (76, _, _, _, 72, _, _, _), (74, _, _, _, 79, _, 77, _), (76, _, _, _, _, _, _, _), (72, _, _, _, 77, _, 81, _), (79, _, _, _, 76, _, _, _), (74, _, 76, _, 74, _, 71, _), (72, _, _, _, _, _, _, _)],
        "X": [(69, 69, _, 72, _, 69, 76, _), (77, _, 76, _, 72, _, 69, _), (69, 69, _, 72, _, 69, 76, _), (80, _, 76, _, 71, _, 68, _), (81, _, 81, 79, _, 76, _, 72), (77, _, 76, _, 72, _, 69, _), (74, _, 77, _, 81, _, 77, _), (76, _, 80, _, 83, _, 80, _)]}
T = lambda d: np.arange(int(d * SR)) / SR


def filt(x, f, kind, o=2):
    b, a = signal.butter(o, np.array(f) / (SR / 2), kind); return signal.lfilter(b, a, x)


def place(buf, s, t, g=1.0, pan=0.0):
    i = int(t * SR)
    if i >= len(buf) or i < 0: return
    j = min(len(buf), i + len(s)); q = s[:j - i]; l, r = np.cos((pan + 1) * np.pi / 4) * 1.414, np.sin((pan + 1) * np.pi / 4) * 1.414; buf[i:j, 0] += q * g * l; buf[i:j, 1] += q * g * r


def verb(x, wet, d=1.1, seed=7):
    n = int(d * SR); r = np.random.default_rng(seed); t = np.arange(n) / SR; out = x.copy()
    for c in range(2):
        ir = filt(r.standard_normal(n), [260, 6500], "band", 1) * np.exp(-t * 6.9 / d); ir[:int(.012 * SR)] = 0; ir /= np.sqrt(np.sum(ir ** 2)); out[:, c] += signal.fftconvolve(x[:, c], ir)[:len(x)] * wet
    return out


def pluck(m, d=.9, bright=.5, damp=.996, seed=1):
    """Plucked nylon string (Karplus-Strong as a filter)."""
    f = hz(m); N = int(SR / f - .5); n = int(d * SR); x = np.zeros(n); e = np.random.default_rng(seed + int(m)).uniform(-1, 1, N); e = filt(e, 2200 + 5200 * bright, "low", 1); e -= e.mean(); x[:N] = e; a = np.zeros(N + 2); a[0] = 1; a[N] = -damp * .5; a[N + 1] = -damp * .5; y = signal.lfilter([1], a, x); t = T(d)[:n]; y = y + .5 * filt(y, [180, 520], "band"); return y / (np.abs(y).max() + 1e-9) * np.minimum(1, (d - t) * 60)


def marimba(m, d=.5):
    t = T(d); f = hz(m); return (np.sin(2 * np.pi * f * t) * np.exp(-t * 9) + .35 * np.sin(2 * np.pi * f * 3.93 * t) * np.exp(-t * 26) + .12 * np.sin(2 * np.pi * f * 9.2 * t) * np.exp(-t * 60)) * np.minimum(1, t * 1500)


def glock(m, d=1.1):
    t = T(d); f = hz(m + 12); return (np.sin(2 * np.pi * f * t) * np.exp(-t * 4.5) + .3 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t * 9)) * np.minimum(1, t * 2000)


def whistle(m, d):
    t = T(d + .08); f = hz(m) * (1 - .03 * np.exp(-t * 40)) * (1 + .008 * np.sin(2 * np.pi * 5.4 * t) * np.clip((t - .12) * 6, 0, 1)); p = 2 * np.pi * np.cumsum(f) / SR; n = filt(np.random.default_rng(int(m)).standard_normal(len(t)), [900, 4200], "band", 1); return (np.sin(p) + .10 * np.sin(2 * p) + .05 * n) * np.minimum(1, t * 45) * np.clip((d + .08 - t) / .08, 0, 1)


def tuba(m, d):
    t = T(d); f = hz(m); p = 2 * np.pi * f * t; x = sum(np.sin(k * p) / k ** 1.15 * g for k, g in ((1, 1), (2, .8), (3, .5), (4, .28), (5, .16), (6, .1))); return np.tanh(x * .9) * np.minimum(1, t * 70) * np.exp(-t * 2.2) * np.clip((d - t) * 40, 0, 1)


def brass(ch, d):
    t = T(d); x = sum(signal.sawtooth(2 * np.pi * hz(m) * (1 + e) * t + e * 900) for m in ch for e in (-.002, .003)); k = np.exp(-t * 5); return (filt(x, 1100, "low") * (1 - k) + filt(x, 3200, "low") * (.3 + k)) * np.minimum(1, t * 60) * np.clip((d - t) * 30, 0, 1) * .3


def toy(m, d, i):
    """The cheapest keyboard in the world, slightly out of tune."""
    t = T(d); w = (0, .35, -.28, .18, -.4)[i % 5]; f = hz(m + w) * (1 + .012 * np.sin(2 * np.pi * 7 * t)); return np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * np.exp(-t * 3) * .5 * np.clip((d - t) * 50, 0, 1)


def drums():
    r = np.random.default_rng(3); t = T(.24); kick = np.sin(2 * np.pi * np.cumsum(52 + 95 * np.exp(-t * 40)) / SR) * np.exp(-t * 15); t = T(.2); n = r.standard_normal(len(t)); e = np.exp(-t * 34) + .6 * sum(np.exp(-np.abs(t - q) * 380) for q in (.008, .018, .028)); clap = filt(n, [900, 4200], "band") * e; t = T(.09); sh = filt(r.standard_normal(len(t)), 6200, "high") * np.sin(np.pi * np.minimum(1, t / .07)) ** 2; t = T(.08); wood = np.sin(2 * np.pi * 920 * t) * np.exp(-t * 60) + .5 * np.sin(2 * np.pi * 1460 * t) * np.exp(-t * 80); return kick, clap, sh, wood


def song(seconds, order="AB", key=0):
    """All stems of one segment. order = sections of eight bars, key = semitones up."""
    N = int(seconds * SR) + SR // 2; st = {k: np.zeros((N, 2)) for k in STEMS}; kick, clap, sh, wood = drums(); cache = {}; fn = {"pluck": pluck, "marimba": marimba, "glock": glock, "whistle": whistle, "tuba": tuba, "brass": brass, "toy": toy}
    def note(kind, *a):
        if (kind,) + a not in cache: cache[(kind,) + a] = fn[kind](*a)
        return cache[(kind,) + a]
    sw = lambda s: s * STEP + (STEP * .28 if s % 2 else 0)                       # a little swing
    for b in range(int(seconds / BAR) + 1):
        t0 = b * BAR; sec = order[(b // 8) % len(order)]; q = b % 8; c = PROG[sec][q]; ch = tuple(m + key for m in c); root = ROOT[c] + key + 12; soft = sec == "D"; sneak = sec == "C"; boss = sec == "X"
        for s in ((0, 8) if sneak else (0,) if soft else (0, 4, 8, 12) if boss else (0, 7, 8) if q % 2 else (0, 8, 10)): place(st["kick"], kick, t0 + sw(s), 1)
        for s in ((12,) if sneak else () if soft else (4, 12)): place(st["clap"], clap, t0 + sw(s), .9, .1); place(st["clap"], wood, t0 + sw(s + 2), .22, -.4)
        if q == 7 and not soft: [place(st["clap"], clap if s == 14 else wood, t0 + sw(s), .5, .3) for s in (10, 13, 14, 15)]
        for s in range(0, 16, 1 if not (soft or sneak) else 2): place(st["shaker"], sh, t0 + sw(s), (.55 if s % 4 == 2 else .28) * (.6 if soft else 1), .35)
        if boss: pat = [(s, (0, 0, 7, 0, 12, 0, 7, 3)[s // 2], 1.7) for s in range(0, 16, 2)]
        elif sneak: pat = ((0, 0, 2), (6, 7, 1.5), (8, 0, 2), (14, -1, 1.5))
        elif soft: pat = ((0, 0, 7), (8, 7, 7))
        else: pat = ((0, 0, 3), (4, 7, 2), (8, 0, 3), (12, 7, 2), (14, 9, 1.6)) if q % 2 == 0 else ((0, 0, 3), (4, 7, 2), (8, 0, 2), (10, 4, 2), (12, 7, 3))
        for s, k, d in pat: place(st["bass"], note("tuba", root + k, round(d * STEP, 3)), t0 + sw(s), .9)
        S = ((0, 1, 1), (4, 1, .9), (6, -1, .6), (7, 1, .5), (10, -1, .6), (12, 1, .9), (14, -1, .6)) if not (soft or sneak) else ((0, 1, .7), (8, 1, .6)) if soft else ((4, 1, .5), (12, 1, .5))
        for s, di, g in S:
            for i, m in enumerate(ch if di > 0 else ch[::-1]): place(st["uke"], note("pluck", m + (12 if m < 60 + key else 0), .55 if not soft else 1.4), t0 + sw(s) + i * (.011 if not soft else .055), g * .42, -.28 + .1 * i)
        ar = [ch[0] + 12, ch[1] + 12, ch[2] + 12, ch[1] + 12, ch[3] + 12, ch[2] + 12, ch[1] + 12, ch[2] + 12]
        for i in range(8):
            if not (sneak and i % 2 == 0): place(st["marimba"], note("marimba", ar[(i + q) % 8] - (12 if sneak else 0)), t0 + sw(i * 2), .55 if i % 4 == 0 else .38, .4 * np.sin(i + b))
        for i in ((0, 3) if soft else (0,)): place(st["glock"], note("glock", ch[(2 + i) % 4] + 12), t0 + sw(i * 4), .5, .3)
        for s in ((0, 3, 6, 10) if boss else (0, 6) if sec == "B" else ()): place(st["brass"], note("brass", tuple(m for m in ch[:3]), .22 if s else .34), t0 + sw(s), .8, 0)
        row = TUNE[sec][q]
        for e, m in enumerate(row):
            if m is None: continue
            ln = 1
            while e + ln < 8 and row[e + ln] is None and ln < 4: ln += 1
            d = round(ln * 2 * STEP * .88, 3); tt = t0 + sw(e * 2); place(st["whistle"], note("whistle", m + key + (12 if sneak and False else 0), d), tt, .7, .05); place(st["glock"], note("glock", m + key), tt, .28, -.3); place(st["toy"], note("toy", m + key, min(d, .4), e + b), tt + .012 * ((e * 7 + b) % 5), .5, 0)
        for s in (0, 8): place(st["toy"], note("toy", ch[0] - 12, .3, s + b), t0 + s * STEP, .4, 0)
        for s in (4, 12): place(st["toy"], note("toy", ch[1], .14, s + b + 1), t0 + s * STEP + .02, .3, 0)
    for k, w in (("clap", .12), ("uke", .14), ("marimba", .16), ("whistle", .25), ("glock", .3), ("brass", .15)): st[k] = verb(st[k], w)
    L_ = {"kick": .55, "clap": .62, "shaker": .16, "bass": .34, "uke": .50, "marimba": .34, "whistle": .20, "glock": .16, "brass": .38, "toy": .32}; return {k: (v * L_[k]).astype(np.float32) for k, v in st.items()}


if __name__ == "__main__":
    import soundfile as sf
    s = song(BAR * 16, "AB"); x = sum(v for k, v in s.items() if k != "toy"); sf.write("build/song.wav", x / np.abs(x).max() * .9, SR)
