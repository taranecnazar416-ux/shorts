#!/usr/bin/env python3
"""Original night race soundtrack, synthesised in numpy: drum and bass beat, warm sub bass, wide synth chords, glassy arpeggio and a singing lead.
song(seconds, order, key) -> dict of stereo stems; every segment of the video starts its own song so the drops sit on the picture."""
import numpy as np
from scipy import signal
SR = 44100
BPM = 174
STEP = 60 / BPM / 4
BAR = STEP * 16
hz = lambda m: 440.0 * 2 ** ((m - 69) / 12)
STEMS = ("kick", "snare", "hats", "sub", "reese", "arp", "keys", "pad", "lead")
_ = None
# warm chords (MIDI), two bars each: A = drive, B = lift, C = talk, X = final match
Fm9, Db, Ab, Eb, Bbm, Cm, C7 = (53, 60, 63, 67), (49, 56, 60, 65), (56, 60, 63, 67), (51, 58, 62, 67), (58, 61, 65, 68), (48, 55, 58, 63), (48, 55, 58, 64)
PROG = {"A": (Fm9, Db, Ab, Eb), "B": (Db, Eb, Fm9, Ab), "C": (Bbm, Fm9, Db, Eb), "X": (Fm9, Fm9, Db, C7)}
# lead: one row = one bar of eight eighth notes
TUNE = {"A": [(72, _, _, 75, _, _, 77, _), (_, _, 80, _, 79, _, 75, _), (77, _, _, 72, _, _, 75, _), (_, _, _, _, 73, _, 72, _), (72, _, _, 75, _, _, 77, _), (_, _, 84, _, 82, _, 80, _), (79, _, _, 75, _, _, 77, _), (_, _, _, _, 79, _, 82, _)],
        "B": [(84, _, _, _, 80, _, _, 77), (_, _, 80, _, _, _, 82, _), (82, _, _, _, 79, _, _, 75), (_, _, 79, _, _, _, 80, _), (80, _, _, _, 77, _, _, 75), (_, _, 72, _, _, _, 75, _), (77, _, _, 75, _, _, 72, _), (75, _, _, _, _, _, _, _)],
        "C": [(77, _, _, _, _, _, 73, _), (_, _, _, _, 72, _, _, _), (75, _, _, _, _, _, 72, _), (_, _, _, _, 68, _, _, _), (72, _, _, _, _, _, 73, _), (_, _, _, _, 77, _, _, _), (79, _, _, _, _, _, 75, _), (_, _, _, _, _, _, _, _)],
        "X": [(65, _, 65, 68, _, 72, _, 71), (_, 72, _, 68, 65, _, 63, _), (65, _, 65, 68, _, 75, _, 74), (_, 75, _, 72, 68, _, 67, _), (65, _, 68, 73, _, 77, _, 75), (_, 73, _, 72, 68, _, _, _), (64, _, 67, 70, _, 72, _, 76), (_, 79, _, 76, 72, _, 70, _)]}
T = lambda d: np.arange(int(d * SR)) / SR


def filt(x, f, kind, o=2):
    b, a = signal.butter(o, np.array(f) / (SR / 2), kind); return signal.lfilter(b, a, x)


def place(buf, s, t, g=1.0, pan=0.0):
    i = int(t * SR)
    if i >= len(buf) or i < 0: return
    j = min(len(buf), i + len(s)); q = s[:j - i]
    if q.ndim == 2: buf[i:j] += q * g; return
    l, r = np.cos((pan + 1) * np.pi / 4) * 1.414, np.sin((pan + 1) * np.pi / 4) * 1.414; buf[i:j, 0] += q * g * l; buf[i:j, 1] += q * g * r


def verb(x, wet, d=1.6, seed=7, lo=220, hi=6000):
    n = int(d * SR); r = np.random.default_rng(seed); t = np.arange(n) / SR; out = x.copy()
    for c in range(2):
        ir = filt(r.standard_normal(n), [lo, hi], "band", 1) * np.exp(-t * 6.9 / d); ir[:int(.018 * SR)] = 0; ir /= np.sqrt(np.sum(ir ** 2)); out[:, c] += signal.fftconvolve(x[:, c], ir)[:len(x)] * wet
    return out


def saws(m, t, n=5, det=.11, seed=0):
    """Wide supersaw, stereo."""
    r = np.random.default_rng(seed + int(m * 7)); x = np.zeros((len(t), 2))
    for i in range(n):
        d = (i - (n - 1) / 2) / max(1, (n - 1) / 2) * det; s = signal.sawtooth(2 * np.pi * hz(m + d) * t + r.uniform(0, 6.28)); p = .5 + .5 * d / det * (1 if i % 2 else -1) * .8; x[:, 0] += s * (1 - p); x[:, 1] += s * p
    return x / n


def pad_ch(ch, d):
    t = T(d + .4); x = sum(saws(m, t, 5, .13, 1) for m in ch) + .5 * saws(ch[0] + 12, t, 3, .08, 2); sw = 900 + 700 * np.sin(np.pi * np.minimum(1, t / d)); lo = np.stack([filt(x[:, c], 850, "low") for c in range(2)], 1); hi = np.stack([filt(x[:, c], 2300, "low") for c in range(2)], 1); k = ((sw - 900) / 700)[:, None]; return (lo * (1 - k * .6) + hi * k * .6) * (np.minimum(1, t / .12) * np.clip((d + .4 - t) / .4, 0, 1))[:, None]


def key_ch(ch, d=.32):
    """Short bright chord stab with a soft click."""
    t = T(d); x = sum(saws(m + 12, t, 3, .09, 3) for m in ch); return np.stack([filt(x[:, c], 3400, "low") for c in range(2)], 1) * (np.minimum(1, t * 400) * np.exp(-t * 11))[:, None]


def glass(m, d=.55):
    """Glassy arpeggio note (soft FM)."""
    t = T(d); f = hz(m); return np.sin(2 * np.pi * f * t + 1.5 * np.exp(-t * 16) * np.sin(4 * np.pi * f * t)) * np.exp(-t * 7.5) * np.minimum(1, t * 900) + .16 * np.sin(6 * np.pi * f * t) * np.exp(-t * 20)


def lead_note(m, d):
    """Singing lead: rounded saw and sine with slow vibrato, slides in from a little below."""
    t = T(d + .16); f = hz(m) * (1 - .018 * np.exp(-t * 45)) * (1 + .0055 * np.sin(2 * np.pi * 5.6 * t) * np.clip((t - .14) * 5, 0, 1)); p = 2 * np.pi * np.cumsum(f) / SR; x = np.sin(p) * .9
    for k in range(2, max(3, int(5200 / hz(m)))): x += np.sin(k * p) / k * .62 + .3 / k * np.sin(k * p * 1.003 + k)
    return filt(x, 3300, "low") * np.minimum(1, t * 130) * np.clip((d + .16 - t) / .16, 0, 1) * (.72 + .28 * np.exp(-t * 7))


def drums():
    r = np.random.default_rng(3); t = T(.3); kick = np.sin(2 * np.pi * np.cumsum(50 + 150 * np.exp(-t * 48)) / SR) * np.exp(-t * 13) + .35 * filt(r.standard_normal(len(t)), [1800, 6000], "band") * np.exp(-t * 190); t = T(.26); n = r.standard_normal(len(t)); snare = np.sin(2 * np.pi * np.cumsum(188 + 60 * np.exp(-t * 60)) / SR) * np.exp(-t * 24) * .9 + filt(n, [1100, 8000], "band") * (np.exp(-t * 21) * .55 + np.exp(-t * 120) * .4)
    t = T(.12); ghost = filt(r.standard_normal(len(t)), [900, 5000], "band") * np.exp(-t * 42); t = T(.05); hat = filt(r.standard_normal(len(t)), 8200, "high") * np.exp(-t * 90); t = T(.24); oh = filt(r.standard_normal(len(t)), 7400, "high") * np.exp(-t * 15) * np.minimum(1, t * 900); t = T(.16); ride = (filt(r.standard_normal(len(t)), [6000, 11000], "band") * .6 + sum(np.sin(2 * np.pi * f * t) for f in (5230, 6871, 7912)) * .05) * np.exp(-t * 20)
    t = T(1.7); cr = np.stack([filt(np.random.default_rng(q).standard_normal(len(t)), 5200, "high") for q in (5, 6)], 1) * (np.exp(-t * 2.8) * np.minimum(1, t * 400))[:, None]; return kick, snare, ghost, hat, oh, ride, cr


def song(seconds, order="AB", key=0):
    """All stems of one segment. order = sections of eight bars, key = semitones up."""
    N = int(seconds * SR) + SR // 2; st = {k: np.zeros((N, 2)) for k in STEMS}; kick, snare, ghost, hat, oh, ride, crash = drums(); cache = {}
    def note(kind, *a):
        if (kind,) + a not in cache: cache[(kind,) + a] = {"glass": glass, "pad": pad_ch, "keys": key_ch, "lead": lead_note}[kind](*a)
        return cache[(kind,) + a]
    kicks = []
    for b in range(int(seconds / BAR) + 1):
        t0 = b * BAR; sec = order[(b // 8) % len(order)]; q = b % 8; ch = tuple(m + key for m in PROG[sec][(q // 2) % 4]); soft = sec == "C"; hard = sec == "X"
        kp = (0,) if soft else (0, 10) if q % 4 != 3 else (0, 6, 10); sp = (8,) if soft else (4, 12)
        for s in kp: place(st["kick"], kick, t0 + s * STEP, 1.0); kicks.append(t0 + s * STEP)
        for s in sp: place(st["snare"], snare, t0 + s * STEP, .95, .03)
        if not soft:
            for s, g in ((7, .28), (9, .22), (15, .3)) if q % 2 else ((7, .24), (14, .2)): place(st["snare"], ghost, t0 + s * STEP, g, -.2)
        if q == 7:
            for i, s in enumerate((13, 14, 15)): place(st["snare"], snare, t0 + s * STEP, .3 + .16 * i, .1)
        for s in range(0, 16, 2): place(st["hats"], hat, t0 + s * STEP + (.004 if s % 4 else 0), (.5 if s % 4 == 2 else .26) * (.6 if soft else 1), .3 if s % 4 else -.2)
        if not soft:
            for s in (2, 6, 10, 14): place(st["hats"], oh if s == 14 and q % 2 else ride, t0 + s * STEP, .4, .22)
            for s in range(1, 16, 2): place(st["hats"], hat, t0 + s * STEP, .11, -.35)
        if q == 0 and b: place(st["hats"], crash, t0, .5)
        root = ch[0] - 24 if ch[0] - 24 >= 26 else ch[0] - 12
        pat = ((0, 0, 14),) if soft else ((0, 0, 3), (3, 0, 2), (6, 12, 1.4), (8, 0, 2), (10, 0, 3), (14, 7, 1.6)) if q % 2 == 0 else ((0, 0, 3), (3, 0, 2), (6, 0, 1.4), (8, 7, 2), (11, 12, 1.4), (13, 0, 2.6))
        for s, k, d in pat:
            x = T(d * STEP); f = hz(root + k); en = np.minimum(1, x * 160) * np.minimum(1, (d * STEP - x) * 60); w = np.sin(2 * np.pi * f * x) + .28 * np.sin(4 * np.pi * f * x); place(st["sub"], np.tanh(w * 1.2) * en, t0 + s * STEP, .8); f2 = f * 2; rz = sum(signal.sawtooth(2 * np.pi * f2 * (1 + e) * x + e * 90) for e in (-.006, 0, .007)); mv = 500 + (900 if hard else 520) * (.5 + .5 * np.sin(2 * np.pi * x / (4 * STEP) + q)); a = filt(rz, 420, "low"); bb = filt(rz, 1500 if hard else 1100, "low"); u = (mv - 500) / 900; place(st["reese"], np.tanh((a * (1 - u) + bb * u) * .8) * en, t0 + s * STEP, .5)
        up = [m + 12 for m in ch] + [ch[1] + 24, ch[2] + 24]; seq = (0, 2, 3, 4, 2, 3, 1, 2, 4, 3, 2, 5, 3, 1, 2, 3)
        for s in range(0, 16, 2 if soft else 1): m = up[seq[(s + q * 3) % 16]]; place(st["arp"], note("glass", m), t0 + s * STEP, .5 if s % 4 == 0 else .3, .55 * np.sin(s * .8 + b)); place(st["arp"], note("glass", m), t0 + (s + 3) * STEP, .11, -.6 * np.sin(s * .8 + b))
        for s in ((3, 6, 11, 14) if not soft else (6,)): place(st["keys"], note("keys", ch[1:]), t0 + s * STEP, .6)
        if q % 2 == 0: place(st["pad"], note("pad", ch, BAR * 2), t0, 1)
        row = TUNE[sec][q]
        for e, m in enumerate(row):
            if m is None: continue
            ln = 1
            while e + ln < 8 and row[e + ln] is None and ln < 4: ln += 1
            d = ln * 2 * STEP * .9; tt = t0 + e * 2 * STEP; place(st["lead"], note("lead", m + key, round(d, 3)), tt, .8, -.06); place(st["lead"], note("lead", m + key, round(d, 3)), tt + 3 * STEP, .2, .5); place(st["lead"], note("lead", m + key, round(d, 3)), tt + 6 * STEP, .11, -.55)
    env = np.ones(N); n = int(.2 * SR); cv = np.linspace(.22, 1, n) ** 1.0
    for t in kicks:                                      # everything breathes with the kick
        i = int(t * SR); j = min(N, i + n)
        if i < N: env[i:j] = np.minimum(env[i:j], cv[:j - i])
    for k, a in (("pad", 1), ("reese", .8), ("sub", .7), ("keys", .5), ("arp", .4)): st[k] *= (1 - a + a * env)[:, None]
    for k, w in (("lead", .34), ("arp", .4), ("pad", .3), ("keys", .3), ("snare", .13)): st[k] = verb(st[k], w)
    ref = {"kick": .82, "snare": .74, "hats": .34, "sub": .3, "reese": .34, "arp": .42, "keys": .36, "pad": .54, "lead": .5}
    for k in STEMS: st[k] = (st[k] / max(1e-6, np.percentile(np.abs(st[k]), 99.95)) * ref[k]).astype(np.float32)
    return st


if __name__ == "__main__":
    import sys, time, soundfile as sf
    t = time.time(); s = song(48, "ABCX", 0); print(f"{time.time() - t:.1f} s"); m = sum(s.values()) * .45; sf.write(sys.argv[1], np.clip(m, -1, 1), SR)
    for k, v in s.items(): print(k, f"rms {20 * np.log10(np.sqrt(np.mean(v ** 2)) + 1e-9):.1f} peak {np.abs(v).max():.2f}")
    f, P = signal.welch(m.mean(1), SR, nperseg=8192); tot = P.sum()
    for a, b in ((20, 120), (120, 400), (400, 1500), (1500, 5000), (5000, 16000)): print(f"{a}-{b} Hz: {100 * P[(f >= a) & (f < b)].sum() / tot:.1f} %")
