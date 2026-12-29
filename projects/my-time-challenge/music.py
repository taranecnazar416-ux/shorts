#!/usr/bin/env python3
"""Original clock-themed soundtrack, synthesised in numpy: tick-tock percussion, soft game lead, plucks, strings, choir and big drums.
song(seconds, order, key) -> dict of stereo stems; every segment of the video starts its own song so the drops sit on the picture."""
import numpy as np
from scipy import signal
SR = 44100
BPM = 120                                            # one tick = half a second, like a real clock
STEP = 60 / BPM / 4
BAR = STEP * 16
hz = lambda m: 440.0 * 2 ** ((m - 69) / 12)
STEMS = ("tick", "kick", "snare", "hats", "bass", "chip", "pluck", "pad", "epic")
Em, C, G, D, Am, Bm, B7, F = (52, 55, 59), (48, 52, 55), (55, 59, 62), (50, 54, 57), (57, 60, 64), (59, 62, 66), (59, 63, 66), (53, 57, 60)
PROG = {"A": (Em, C, G, D, Em, C, Am, B7), "B": (C, D, Em, G, C, D, B7, Em), "C": (Am, Em, C, G, Am, Em, D, D), "X": (Em, Em, F, Em, Em, Em, F, D)}
_ = None
# one row = one bar, eight eighth notes, numbers are MIDI notes
TUNE = {"A": [(71, _, 76, _, 78, 79, _, 78), (76, _, _, 72, _, 76, _, 74), (74, _, 71, _, 74, 76, _, 74), (69, _, _, 66, _, 69, _, 71), (71, _, 76, _, 78, 79, _, 81), (79, _, _, 76, _, 79, _, 78), (76, _, 72, _, 76, 81, _, 79), (78, _, _, 75, _, 71, _, _)],
        "B": [(79, _, 79, _, 76, _, 79, _), (81, _, _, 78, _, 74, _, _), (83, _, _, 79, _, 76, _, _), (74, _, 76, _, 79, _, 81, _), (79, _, 79, _, 76, _, 72, _), (78, _, _, 81, _, 78, _, _), (75, _, 78, _, 81, _, 78, _), (76, _, _, _, _, _, _, _)],
        "C": [(76, _, _, _, 72, _, _, _), (71, _, _, _, 67, _, _, _), (72, _, _, _, 76, _, _, _), (74, _, _, _, _, _, 71, _), (72, _, _, _, 76, _, _, _), (79, _, _, _, 71, _, _, _), (69, _, _, _, 74, _, _, _), (78, _, _, _, 81, _, _, _)],
        "X": [(64, _, _, 64, _, 67, _, 64), (71, _, _, 69, _, 67, _, _), (65, _, _, 65, _, 69, _, 65), (64, _, _, _, _, _, _, _), (64, _, _, 64, _, 67, _, 64), (71, _, _, 74, _, 71, _, _), (72, _, _, 69, _, 65, _, _), (66, _, _, _, _, 62, _, _)]}


def filt(x, f, kind, o=2):
    b, a = signal.butter(o, np.array(f) / (SR / 2), kind); return signal.lfilter(b, a, x)


def place(buf, s, t, g=1.0, pan=0.0):
    i = int(t * SR)
    if i >= len(buf) or i < 0:
        return
    j = min(len(buf), i + len(s)); l, r = np.cos((pan + 1) * np.pi / 4) * 1.414, np.sin((pan + 1) * np.pi / 4) * 1.414
    buf[i:j, 0] += s[:j - i] * g * l; buf[i:j, 1] += s[:j - i] * g * r


T = lambda d: np.arange(int(d * SR)) / SR


def tick_s(f1, f2):
    t = T(0.09); return np.sin(2 * np.pi * f1 * t) * np.exp(-t * 95) + 0.55 * np.sin(2 * np.pi * f2 * t) * np.exp(-t * 150) + 0.25 * np.random.default_rng(1).standard_normal(len(t)) * np.exp(-t * 900)


def chip_note(m, d):
    """Soft pulse lead: two slightly detuned pulses, dark filter, gentle vibrato."""
    t = T(d + 0.05); f = hz(m) * (1 + 0.004 * np.sin(2 * np.pi * 5.5 * t) * np.clip((t - 0.12) * 6, 0, 1)); p = 2 * np.pi * np.cumsum(f) / SR; x = 0.8 * np.sin(p)
    for k in range(1, max(2, int(6500 / hz(m)))):       # only the harmonics that fit: no digital grit
        x += 1.27 * np.sin(np.pi * k * 0.3) / k * np.cos(k * p) + (0.76 / k * np.sin(k * p * 1.004) if k % 2 else 0)
    return filt(x, 3000, "low") * np.minimum(1, t * 220) * np.exp(-t * 2.6) * np.clip((d + 0.05 - t) * 25, 0, 1) * 0.3


def bell_note(m, d=1.1):
    t = T(d); f = hz(m); return (np.sin(2 * np.pi * f * t) * np.exp(-t * 4.5) + 0.4 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t * 9) + 0.18 * np.sin(2 * np.pi * f * 5.4 * t) * np.exp(-t * 18)) * np.minimum(1, t * 700)


def pluck_note(m, d=0.45, seed=0):
    n = int(SR / hz(m)); x = np.zeros(int(d * SR)); x[:n] = np.random.default_rng(seed).uniform(-1, 1, n); a = np.zeros(n + 2); a[0] = 1; a[n] = -0.496; a[n + 1] = -0.496; y = filt(signal.lfilter([1], a, x), 3600, "low"); t = np.arange(len(y)) / SR
    return y * 0.7 + 0.5 * np.sin(2 * np.pi * hz(m) * t) * np.exp(-t * 9)


def strings(ch, d, bright=1500):
    t = T(d + 0.5); x = np.zeros((len(t), 2)); r = np.random.default_rng(sum(ch))
    for m in ch:
        for c in range(2):
            for det in (-0.09, 0.0, 0.08):
                x[:, c] += signal.sawtooth(2 * np.pi * hz(m + det + r.uniform(-.02, .02)) * t + r.uniform(0, 6))
    e = np.minimum(1, t / 0.28) * np.clip((d + 0.5 - t) / 0.5, 0, 1); return np.stack([filt(x[:, c], bright, "low") for c in range(2)], 1) * e[:, None] * 0.1


def choir(ch, d):
    """'Aah': saws through three formants."""
    t = T(d + 0.4); x = np.zeros(len(t)); r = np.random.default_rng(sum(ch) + 1)
    for m in ch:
        for det in (-0.12, 0.05, 0.13):
            x += signal.sawtooth(2 * np.pi * np.cumsum(hz(m + det) * (1 + 0.004 * np.sin(2 * np.pi * (4.8 + r.uniform(-.4, .4)) * t + r.uniform(0, 6)))) / SR)
    y = filt(x, [560, 860], "band", 1) * 1.2 + filt(x, [1000, 1350], "band", 1) * 0.8 + filt(x, [2500, 3000], "band", 1) * 0.3; return y * np.minimum(1, t / 0.18) * np.clip((d + 0.4 - t) / 0.4, 0, 1) * 0.12


def brass(ch, d=0.5):
    t = T(d); x = sum(signal.sawtooth(2 * np.pi * hz(m) * k * t) for m in ch for k in (0.997, 1.003)); q = filt(x, 1900, "low"); return np.tanh(q * 0.35) * np.minimum(1, t * 60) * np.exp(-t * 4.5) * np.clip((d - t) * 14, 0, 1)


def taiko(f=62):
    t = T(0.8); return (np.sin(2 * np.pi * np.cumsum(f + 50 * np.exp(-t * 30)) / SR) * np.exp(-t * 6) + filt(np.random.default_rng(4).standard_normal(len(t)), [120, 900], "band") * np.exp(-t * 28) * 0.7)


def verb(x, wet, d=1.5, seed=7):
    n = int(d * SR); r = np.random.default_rng(seed); t = np.arange(n) / SR; out = x.copy()
    for c in range(2):
        ir = filt(r.standard_normal(n), [180, 5200], "band", 1) * np.exp(-t * 6.9 / d); ir[:int(.012 * SR)] = 0; ir /= np.sqrt(np.sum(ir ** 2)); out[:, c] += signal.fftconvolve(x[:, c], ir)[:len(x)] * wet
    return out


def song(seconds, order="AB", key=0):
    """All stems of one segment. order = sections of eight bars (A, B, C, X = boss), key = semitones up."""
    N = int(seconds * SR) + SR // 2; st = {k: np.zeros((N, 2)) for k in STEMS}; r = np.random.default_rng(3)
    t = T(0.34); kick = np.sin(2 * np.pi * np.cumsum(47 + 105 * np.exp(-t * 36)) / SR) * np.exp(-t * 11) + 0.2 * np.exp(-t * 700); t = T(0.22); nz = filt(r.standard_normal(len(t)), [700, 6500], "band"); snare = nz * np.exp(-t * 24) * 0.8 + np.sin(2 * np.pi * 190 * t) * np.exp(-t * 32) * 0.6
    t = T(0.06); hat = filt(r.standard_normal(len(t)), 7000, "high") * np.exp(-t * 80); t = T(0.2); ohat = filt(r.standard_normal(len(t)), 6500, "high") * np.exp(-t * 17); ti, to = tick_s(2350, 3900), tick_s(1750, 2900); tk, tk2 = taiko(), taiko(88); cache = {}
    def note(kind, *a):
        if (kind,) + a not in cache:
            cache[(kind,) + a] = {"chip": chip_note, "bell": bell_note, "pluck": pluck_note, "strings": strings, "choir": choir, "brass": brass}[kind](*a)
        return cache[(kind,) + a]
    for b in range(int(seconds / BAR) + 1):
        t0 = b * BAR; sec = order[(b // 8) % len(order)]; q = b % 8; ch = tuple(m + key for m in PROG[sec][q]); boss = sec == "X"
        for s in range(0, 16, 4): place(st["tick"], ti if s % 8 == 0 else to, t0 + s * STEP, 0.8, -0.12 if s % 8 == 0 else 0.12)
        for s in range(2, 16, 4): place(st["tick"], to, t0 + s * STEP, 0.16, 0.3)
        for s in ((0, 4, 8, 12) if sec in "BX" else (0, 7, 10) if q % 2 else (0, 6, 10)): place(st["kick"], kick, t0 + s * STEP, 0.95)
        for s in (4, 12): place(st["snare"], snare, t0 + s * STEP, 0.8, 0.04)
        if q == 7:
            for k, s in enumerate((13, 14, 15)): place(st["snare"], snare, t0 + s * STEP, 0.35 + 0.15 * k)
        for s in range(0, 16, 1 if sec == "B" else 2): place(st["hats"], hat, t0 + s * STEP, 0.55 if s % 4 == 2 else 0.24, 0.25 if s % 4 else -0.15)
        if sec in "AB": place(st["hats"], ohat, t0 + 14 * STEP, 0.35, 0.2)
        root = ch[0] - 12 if ch[0] < 57 + key else ch[0] - 24
        for s, k, d in (((0, 0, 1.6), (2, 0, 1.6), (4, 0, 1.6), (6, 0, 1.6), (8, 0, 1.6), (10, 0, 1.6), (12, 0, 1.6), (14, 1, 1.6)) if boss else ((0, 0, 3), (3, 12, 1), (6, 7, 2), (8, 0, 2), (10, 12, 1.5), (12, 0, 2), (14, 7, 2))):
            n = int(d * STEP * SR); x = np.arange(n) / SR; f = hz(root + k); w = np.sin(2 * np.pi * f * x) + 0.45 * np.sin(4 * np.pi * f * x) + 0.2 * np.sin(6 * np.pi * f * x); place(st["bass"], np.tanh(w * 1.1) * np.minimum(1, x * 180) * np.minimum(1, (n / SR - x) * 70) * np.exp(-x * 3), t0 + s * STEP, 0.7)
        row = TUNE[sec][q]
        for e, m in enumerate(row):
            if m is None: continue
            ln = 1
            while e + ln < 8 and row[e + ln] is None and ln < 4: ln += 1
            d = ln * 2 * STEP * 0.92; tt = t0 + e * 2 * STEP; place(st["chip"], note("chip", m + key, round(d, 3)), tt, 0.75, -0.12); place(st["chip"], note("chip", m + key, round(d, 3)), tt + 3 * STEP, 0.16, 0.5); place(st["epic"], note("bell", m + key + 12), tt, 0.13, 0.2)
        arp = (ch[0], ch[1], ch[2], ch[0] + 12, ch[2], ch[1], ch[2], ch[1] + 12)
        for s in range(16):
            m = arp[s % 8] + 12; place(st["pluck"], note("pluck", m, 0.45, m), t0 + s * STEP, 0.5 if s % 4 == 0 else 0.32, -0.35 if s % 2 else 0.35)
        s_ = note("strings", ch + (ch[0] + 12,), BAR); i = int(t0 * SR); j = min(N, i + len(s_))
        if i < N: st["pad"][i:j] += s_[:j - i]
        if boss:
            for s in (0, 3, 6, 10, 12): place(st["epic"], tk if s % 6 == 0 else tk2, t0 + s * STEP, 0.7, -0.2 if s % 4 else 0.2)
            for s in (0, 6): place(st["epic"], note("brass", (ch[0] - 12, ch[0], ch[2])), t0 + s * STEP, 0.55)
        else:
            for s in (0, 8, 11, 14) if q % 4 == 3 else (0, 10): place(st["epic"], tk if s in (0, 8) else tk2, t0 + s * STEP, 0.6, 0.15 if s % 4 else -0.15)
            c_ = note("choir", tuple(m + 12 for m in ch), BAR); place(st["epic"], c_, t0, 0.8)
            if q % 2 == 0: place(st["epic"], note("brass", ch), t0, 0.3)
    env = np.ones(N)                                     # the pad breathes with the kick
    for b in range(int(seconds / BAR) + 1):
        for s in (0, 8):
            i = int((b * BAR + s * STEP) * SR); n = int(0.22 * SR); j = min(N, i + n)
            if i < N: env[i:j] = np.minimum(env[i:j], np.linspace(0.45, 1, n)[:j - i])
    st["pad"] *= env[:, None]; [st.__setitem__(k, verb(st[k], w)) for k, w in (("chip", 0.22), ("pluck", 0.3), ("pad", 0.3), ("epic", 0.35), ("snare", 0.12), ("tick", 0.1))]
    ref = {"tick": 0.55, "kick": 0.95, "snare": 0.5, "hats": 0.22, "bass": 0.52, "chip": 0.5, "pluck": 0.42, "pad": 0.42, "epic": 0.72}
    for k in STEMS: st[k] = (st[k] / max(1e-6, np.percentile(np.abs(st[k]), 99.95)) * ref[k]).astype(np.float32)
    return st


if __name__ == "__main__":
    import sys, time, soundfile as sf
    t = time.time(); s = song(64, "ABCX", 0); print(f"{time.time() - t:.1f} s"); sf.write(sys.argv[1], np.clip(sum(s.values()) * 0.45, -1, 1), SR)
    for k, v in s.items(): print(k, f"rms {20 * np.log10(np.sqrt(np.mean(v ** 2)) + 1e-9):.1f} peak {np.abs(v).max():.2f}")
