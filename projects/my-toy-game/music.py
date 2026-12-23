#!/usr/bin/env python3
"""Original happy toy-world backing track (marimba, plucks, claps, round bass), synthesised in numpy.
make_stems(seconds) -> dict of stereo stems: kick, clap, hats, bass, mel, pad"""
import numpy as np
from scipy import signal
SR = 44100
BPM = 116
STEP = 60 / BPM / 4
BAR = STEP * 16
hz = lambda m: 440.0 * 2 ** ((m - 69) / 12)
# four 8-bar sections in C major / A minor, so the loop does not get boring
PROG = {"A": [(60, 64, 67), (55, 59, 62), (57, 60, 64), (53, 57, 60)] * 2, "B": [(53, 57, 60), (55, 59, 62), (52, 55, 59), (57, 60, 64)] * 2,
        "C": [(57, 60, 64), (53, 57, 60), (60, 64, 67), (55, 59, 62)] * 2, "D": [(50, 53, 57), (55, 59, 62), (60, 64, 67), (57, 60, 64)] * 2}
ORDER = "ABACDBCA"
RHY = {"A": "x..x..x.x..x.x..", "B": "x.x..x..x.x.x...", "C": "x...x..x..x.x.x.", "D": "x..x.x..x..x..x."}


def place(buf, s, t, g=1.0, pan=0.0):
    i = int(t * SR)
    if i >= len(buf):
        return
    j = min(len(buf), i + len(s)); l, r = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
    buf[i:j, 0] += s[:j - i] * g * l * 1.414; buf[i:j, 1] += s[:j - i] * g * r * 1.414


def filt(x, f, kind, o=2):
    b, a = signal.butter(o, np.array(f) / (SR / 2), kind); return signal.lfilter(b, a, x)


def marimba(m, d=0.5):
    t = np.arange(int(d * SR)) / SR; f = hz(m)
    return (np.sin(2 * np.pi * f * t) * np.exp(-t * 7) + 0.35 * np.sin(2 * np.pi * f * 3.93 * t) * np.exp(-t * 22) + 0.12 * np.sin(2 * np.pi * f * 9.2 * t) * np.exp(-t * 60)) * np.minimum(1, t * 800)


def pluck(m, d=0.7, seed=0):                       # Karplus-Strong string
    n = int(SR / hz(m)); x = np.zeros(int(d * SR)); x[:n] = np.random.default_rng(seed).uniform(-1, 1, n)
    a = np.zeros(n + 2); a[0] = 1; a[n] = -0.497; a[n + 1] = -0.497
    y = signal.lfilter([1], a, x); return filt(y, 4200, "low") * 0.8


def make_stems(seconds, seed=3):
    N = int(seconds * SR) + SR; r = np.random.default_rng(seed); st = {k: np.zeros((N, 2), np.float32) for k in ("kick", "clap", "hats", "bass", "mel", "pad")}
    t = np.arange(int(0.28 * SR)) / SR; kick = np.sin(2 * np.pi * np.cumsum(48 + 110 * np.exp(-t * 38)) / SR) * np.exp(-t * 13)
    t = np.arange(int(0.2 * SR)) / SR; nz = filt(r.standard_normal(len(t)), [900, 5200], "band"); clap = nz * (np.exp(-t * 26) + sum(np.exp(-np.abs(t - o) * 420) for o in (0.0, 0.011, 0.022))) * 0.7
    t = np.arange(int(0.07 * SR)) / SR; hat = filt(r.standard_normal(len(t)), 7500, "high") * np.exp(-t * 75); sh = filt(r.standard_normal(int(.1 * SR)), [4000, 9000], "band") * np.sin(np.linspace(0, np.pi, int(.1 * SR))) ** 2
    mc, pc = {}, {}
    for b in range(int(seconds / BAR) + 1):
        t0 = b * BAR; sec = ORDER[(b // 8) % len(ORDER)]; ch = PROG[sec][b % 8]; q = b % 8
        for s in (0, 6, 8) if q % 2 else (0, 8, 11):
            place(st["kick"], kick, t0 + s * STEP, 0.9)
        for s in (4, 12):
            place(st["clap"], clap, t0 + s * STEP, 0.7, 0.05)
        if q == 7:
            for s in (13, 14, 15):
                place(st["clap"], clap, t0 + s * STEP, 0.3 + 0.1 * (s - 12))
        for s in range(16):
            sw = STEP * 0.12 if s % 2 else 0
            place(st["hats"], hat if s % 2 == 0 else sh, t0 + s * STEP + sw, 0.5 if s % 4 == 2 else 0.25, 0.3 if s % 2 else -0.2)
        root = ch[0] - 24 if ch[0] > 55 else ch[0] - 12
        for s, k, d in ((0, 0, 3), (3, 0, 2), (6, 7, 2), (8, 12, 2), (11, 7, 2), (14, 0, 2)):
            m = root + k; n = int(d * STEP * SR * 1.1); x = np.arange(n) / SR; f = hz(m)
            place(st["bass"], (np.sin(2 * np.pi * f * x) + 0.35 * np.sin(4 * np.pi * f * x) + 0.12 * np.sin(6 * np.pi * f * x)) * np.minimum(1, x * 200) * np.minimum(1, (n / SR - x) * 60) * np.exp(-x * 3.5), t0 + s * STEP, 0.75)
        tones = [ch[0] + 12, ch[1] + 12, ch[2] + 12, ch[0] + 24, ch[1] + 24]; rr = np.random.default_rng(ord(sec) * 10 + q % 4); last = 2
        for s in range(16):
            if RHY[sec][s] != "x":
                continue
            last = int(np.clip(last + rr.integers(-2, 3), 0, 4)); m = tones[last]
            if m not in mc:
                mc[m] = marimba(m)
            place(st["mel"], mc[m], t0 + s * STEP + (STEP * .12 if s % 2 else 0), 0.55, -0.25); place(st["mel"], mc[m], t0 + (s + 3) * STEP, 0.13, 0.5)
            if sec in "BD" and s % 4 == 0:
                if m + 12 not in mc:
                    mc[m + 12] = marimba(m + 12)
                place(st["mel"], mc[m + 12], t0 + s * STEP, 0.2, 0.3)
        for s, ud in ((0, 1), (4, 1), (6, -1), (10, -1), (12, 1), (14, -1)):       # strummed ukulele chords
            for k, m in enumerate((ch if ud > 0 else ch[::-1]) + (ch[0] + 12,)):
                m += 12 if m < 64 else 0
                if m not in pc:
                    pc[m] = pluck(m, 0.55, m)
                place(st["pad"], pc[m], t0 + s * STEP + k * 0.011, 0.22 if s % 8 == 0 else 0.15, 0.25)
    for k in st:
        st[k] /= max(1e-6, np.abs(st[k]).max())
    return st
