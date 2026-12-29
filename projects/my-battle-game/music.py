#!/usr/bin/env python3
"""Original adventure backing track (whistle lead, pizzicato, brass stabs, snare, bouncing bass), synthesised in numpy.
make_stems(seconds) -> dict of stereo stems: kick, clap, hats, bass, mel, pad"""
import numpy as np
from scipy import signal
SR = 44100
BPM = 128
STEP = 60 / BPM / 4
BAR = STEP * 16
hz = lambda m: 440.0 * 2 ** ((m - 69) / 12)
# four 8-bar sections in D minor / F major
PROG = {"A": [(62, 65, 69), (58, 62, 65), (53, 57, 60), (60, 64, 67)] * 2, "B": [(55, 58, 62), (62, 65, 69), (58, 62, 65), (57, 61, 64)] * 2,
        "C": [(53, 57, 60), (60, 64, 67), (62, 65, 69), (58, 62, 65)] * 2, "D": [(58, 62, 65), (60, 64, 67), (57, 60, 64), (62, 65, 69)] * 2}
ORDER = "ACABDCBA"
RHY = {"A": "x.xx..x.x.x.x...", "B": "x..xx.x...x.x.x.", "C": "x...x.x.x..x..x.", "D": "xx.x..x.xx..x.x."}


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


def whistle(m, d):
    t = np.arange(int(d * SR)) / SR; f = hz(m) * (1 + 0.006 * np.sin(2 * np.pi * 5.8 * t) * np.minimum(1, t * 5)); p = 2 * np.pi * np.cumsum(f) / SR
    return (np.sin(p) + 0.22 * np.sin(2 * p) + 0.10 * np.sin(3 * p)) * np.minimum(1, t * 60) * np.minimum(1, (d - t) * 25)


def brass(ch, d=0.26):
    t = np.arange(int(d * SR)) / SR; x = sum(signal.sawtooth(2 * np.pi * hz(m) * k * t) for m in ch for k in (1, 1.004)); return filt(x, 2300, "low") * np.minimum(1, t * 90) * np.exp(-t * 9) * 0.2


def make_stems(seconds, seed=3):
    N = int(seconds * SR) + SR; r = np.random.default_rng(seed); st = {k: np.zeros((N, 2), np.float32) for k in ("kick", "clap", "hats", "bass", "mel", "pad")}
    t = np.arange(int(0.28 * SR)) / SR; kick = np.sin(2 * np.pi * np.cumsum(48 + 110 * np.exp(-t * 38)) / SR) * np.exp(-t * 13)
    t = np.arange(int(0.2 * SR)) / SR; nz = filt(r.standard_normal(len(t)), [900, 5200], "band"); clap = nz * (np.exp(-t * 26) + sum(np.exp(-np.abs(t - o) * 420) for o in (0.0, 0.011, 0.022))) * 0.7
    t = np.arange(int(0.07 * SR)) / SR; hat = filt(r.standard_normal(len(t)), 7500, "high") * np.exp(-t * 75); sh = filt(r.standard_normal(int(.1 * SR)), [4000, 9000], "band") * np.sin(np.linspace(0, np.pi, int(.1 * SR))) ** 2
    mc, pc = {}, {}
    for b in range(int(seconds / BAR) + 1):
        t0 = b * BAR; sec = ORDER[(b // 8) % len(ORDER)]; ch = PROG[sec][b % 8]; q = b % 8
        for s in (0, 4, 8, 12) if sec in "CD" else (0, 6, 8, 14) if q % 2 else (0, 8, 10):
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
        for s, k, d in ((0, 0, 2), (2, 12, 1), (4, 0, 2), (6, 12, 1), (8, 7, 2), (10, 12, 1), (12, 0, 2), (14, 7, 2)):
            m = root + k; n = int(d * STEP * SR * 1.1); x = np.arange(n) / SR; f = hz(m)
            place(st["bass"], (np.sin(2 * np.pi * f * x) + 0.35 * np.sin(4 * np.pi * f * x) + 0.12 * np.sin(6 * np.pi * f * x)) * np.minimum(1, x * 200) * np.minimum(1, (n / SR - x) * 60) * np.exp(-x * 3.5), t0 + s * STEP, 0.75)
        tones = [ch[0] + 12, ch[1] + 12, ch[2] + 12, ch[0] + 24, ch[1] + 24]; rr = np.random.default_rng(ord(sec) * 10 + q % 4); last = 2
        for s in range(16):
            if RHY[sec][s] != "x":
                continue
            last = int(np.clip(last + rr.integers(-2, 3), 0, 4)); m = tones[last]
            if m not in mc:
                mc[m] = whistle(m, 0.21) * 0.7 + marimba(m)[:int(0.21 * SR)] * 0.5
            place(st["mel"], mc[m], t0 + s * STEP + (STEP * .12 if s % 2 else 0), 0.55, -0.25); place(st["mel"], mc[m], t0 + (s + 3) * STEP, 0.13, 0.5)
            if sec in "BD" and s % 4 == 0:
                if m + 12 not in mc:
                    mc[m + 12] = pluck(m + 12, 0.4, m)
                place(st["mel"], mc[m + 12], t0 + s * STEP, 0.2, 0.3)
        for s in (3, 6, 11) if q % 4 < 3 else (0, 3, 6, 8, 11, 14):                  # brass stabs
            place(st["pad"], brass([x if x > 57 else x + 12 for x in ch]), t0 + s * STEP, 0.34, 0.2)
        for s in range(0, 16, 2):                                                    # pizzicato arpeggio
            m = (ch + (ch[0] + 12, ch[2]))[(s // 2) % 5] + 12
            if m not in pc:
                pc[m] = pluck(m, 0.35, m)
            place(st["pad"], pc[m], t0 + s * STEP, 0.2, -0.3 if s % 4 else 0.3)
    for k in st:
        st[k] /= max(1e-6, np.abs(st[k]).max())
    return st
