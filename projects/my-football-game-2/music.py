#!/usr/bin/env python3
"""Original trap / hype backing track, synthesised in numpy (no samples needed).

make_stems(seconds) -> dict of stereo stems (n, 2) float32 at 44.1 kHz:
    kick, clap, hats, bass (808), mel (FM bell + ping-pong delay), pad (soft detuned saw chords)
The video mixer scales each stem over time to get calm / building / full sections.
"""
import numpy as np
from scipy import signal

SR = 44100
BPM = 140
STEP = 60 / BPM / 4                     # one 16th note
BAR = STEP * 16
# F minor: i - VI - III - VII  (Fm, Db, Ab, Eb)
CHORDS = [(53, 56, 60), (49, 53, 56), (56, 60, 63), (51, 55, 58)]
ROOTS = [29, 37, 32, 27 + 12]           # 808 notes (MIDI)


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def place(buf, s, t, gain=1.0, pan=0.0):
    i = int(t * SR)
    if i >= len(buf):
        return
    j = min(len(buf), i + len(s))
    l, r = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
    buf[i:j, 0] += s[:j - i] * gain * l * 1.414
    buf[i:j, 1] += s[:j - i] * gain * r * 1.414


def bp(x, lo, hi, order=2):
    b, a = signal.butter(order, [lo / (SR / 2), hi / (SR / 2)], "band")
    return signal.lfilter(b, a, x)


def hp(x, f, order=2):
    b, a = signal.butter(order, f / (SR / 2), "high")
    return signal.lfilter(b, a, x)


def lp(x, f, order=2):
    b, a = signal.butter(order, f / (SR / 2), "low")
    return signal.lfilter(b, a, x)


def reverb(x, secs=1.4, wet=0.25, seed=0):
    rng = np.random.default_rng(seed)
    n = int(secs * SR)
    ir = rng.standard_normal((n, 2)) * np.exp(-np.arange(n) / (secs / 6.9 * SR))[:, None]
    ir[:int(0.012 * SR)] = 0
    ir = lp(ir.T, 6000).T
    ir /= np.sqrt((ir ** 2).sum(axis=0))
    out = np.stack([signal.fftconvolve(x[:, c], ir[:, c])[:len(x)] for c in range(2)], axis=1)
    return x + out * wet


def make_stems(seconds, seed=7):
    rng = np.random.default_rng(seed)
    N = int(seconds * SR) + SR
    st = {k: np.zeros((N, 2), np.float32) for k in ("kick", "clap", "hats", "bass", "mel", "pad")}
    T = lambda d: np.arange(int(d * SR)) / SR

    # ---- one-shots
    t = T(0.25)
    kick = np.sin(2 * np.pi * np.cumsum(55 + 140 * np.exp(-t * 45)) / SR) * np.exp(-t * 14)
    kick += bp(rng.standard_normal(len(t)), 1500, 6000) * np.exp(-t * 300) * 0.25
    kick = np.tanh(kick * 1.6) * 0.8

    t = T(0.35)
    noise = rng.standard_normal(len(t))
    clap = np.zeros(len(t))
    for j, d in enumerate((0, 0.011, 0.022, 0.034)):
        i = int(d * SR)
        clap[i:] += np.exp(-t[:len(t) - i] * (90 if j < 3 else 18))
    clap = bp(noise * clap, 900, 4200) * 0.9 + np.sin(2 * np.pi * 185 * t) * np.exp(-t * 30) * 0.35
    clap /= np.abs(clap).max()

    def hat(dec):
        t = T(0.12)
        return hp(rng.standard_normal(len(t)), 7500, 4) * np.exp(-t * dec)

    hats_c = [hat(70) for _ in range(4)]
    hat_o = hat(14)

    def eight08(m, dur):
        t = T(dur)
        f = hz(m) * (1 + 0.9 * np.exp(-t * 28))
        x = np.sin(2 * np.pi * np.cumsum(f) / SR)
        env = np.minimum(1, t * 400) * np.exp(-t * 1.3) * np.minimum(1, (dur - t) * 30)
        return np.tanh(x * env * 2.4) * 0.75

    def bell(m, dur=0.9):
        t = T(dur)
        f = hz(m)
        idx = 2.6 * np.exp(-t * 9)
        x = np.sin(2 * np.pi * f * t + idx * np.sin(2 * np.pi * f * 3.0 * t)) * np.exp(-t * 4.5)
        x += 0.25 * np.sin(2 * np.pi * f * 2 * t) * np.exp(-t * 7)
        return x * np.minimum(1, t * 600)

    def pad(notes, dur):
        t = T(dur)
        x = np.zeros(len(t))
        for m in notes:
            for det in (-0.08, 0.0, 0.08):
                ph = (hz(m) * 2 ** (det / 12) * t + rng.random()) % 1.0
                x += 2 * ph - 1
        x = lp(x, 1100, 2) / (3 * len(notes))
        env = np.minimum(1, t / 0.35) * np.minimum(1, (dur - t) / 0.3)
        return x * env

    # ---- pattern
    kick_steps = [0, 7, 10]
    kick_steps_b = [0, 3, 10, 13]
    arp = [(0, 0), (2, 2), (4, 1), (6, 2), (8, 0), (10, 1), (11, 2), (14, 1)]
    nbars = int(seconds / BAR) + 2
    for b in range(nbars):
        t0 = b * BAR
        ch = b // 2 % 4                     # each chord holds two bars
        ks = kick_steps if b % 2 == 0 else kick_steps_b
        for s in ks:
            place(st["kick"], kick, t0 + s * STEP, 1.0)
        # 808 follows the kick, long notes with glides into the next chord
        for j, s in enumerate(ks):
            nxt = ks[j + 1] if j + 1 < len(ks) else 16
            m = ROOTS[ch] + (12 if (b % 4 == 3 and j == len(ks) - 1) else 0)
            place(st["bass"], eight08(m, (nxt - s) * STEP), t0 + s * STEP, 0.9)
        place(st["clap"], clap, t0 + 8 * STEP, 1.0)
        if b % 4 == 3:
            place(st["clap"], clap, t0 + 15 * STEP, 0.45)
        # hats: 8ths, with 16th/32nd rolls at the end of every second bar
        for s in range(0, 16, 2):
            place(st["hats"], hats_c[s // 2 % 4], t0 + s * STEP, 0.55 + 0.2 * rng.random(), pan=0.25)
        if b % 2 == 1:
            for k in range(8):
                place(st["hats"], hats_c[k % 4], t0 + 12 * STEP + k * STEP / 2, 0.35 + 0.05 * k, pan=0.25)
        else:
            place(st["hats"], hats_c[1], t0 + 5 * STEP, 0.4, pan=0.25)
        if b % 4 == 2:
            place(st["hats"], hat_o, t0 + 14 * STEP, 0.4, pan=-0.2)
        # bell arpeggio over the chord, an octave up every other phrase
        notes = CHORDS[ch]
        up = 12 if b // 8 % 2 else 0
        for (s, k) in arp:
            m = notes[k] + 12 + up + (12 if (b % 2 and s >= 10) else 0)
            place(st["mel"], bell(m), t0 + s * STEP, 0.32 + 0.05 * rng.random(), pan=(-0.3 if s % 4 else 0.3))
        if b % 2 == 0:
            place(st["pad"], pad(notes, BAR * 2 + 0.3), t0, 0.5)

    # ---- effects
    d = int(STEP * 3 * SR)
    mel = st["mel"]
    echo = np.zeros_like(mel)
    for k in range(1, 5):
        g = 0.42 ** k
        sh = mel[:-d * k] * g if d * k < len(mel) else None
        if sh is None:
            break
        if k % 2:
            echo[d * k:, 0] += sh[:, 1]; echo[d * k:, 1] += sh[:, 0]
        else:
            echo[d * k:] += sh
    st["mel"] = reverb(mel + lp(echo.T, 3500).T * 0.8, 1.6, 0.3, 1).astype(np.float32)
    st["clap"] = reverb(st["clap"], 1.1, 0.22, 2).astype(np.float32)
    st["pad"] = reverb(st["pad"], 2.2, 0.35, 3).astype(np.float32)
    # sidechain: pad, melody and bass breathe with the kick
    env = np.zeros(N)
    t = T(0.3)
    sc = 1 - 0.55 * np.exp(-t * 14)
    for b in range(nbars):
        for s in (kick_steps if b % 2 == 0 else kick_steps_b):
            i = int((b * BAR + s * STEP) * SR)
            j = min(N, i + len(sc))
            if i < N:
                env[i:j] = np.minimum(env[i:j] if env[i:j].any() else 1, sc[:j - i])
    env[env == 0] = 1
    for k in ("pad", "mel"):
        st[k] *= env[:, None].astype(np.float32)
    return st


if __name__ == "__main__":
    import soundfile as sf, sys
    secs = float(sys.argv[1]) if len(sys.argv) > 1 else 30
    st = make_stems(secs)
    mix = st["kick"] * 0.9 + st["clap"] * 0.5 + st["hats"] * 0.35 + st["bass"] * 0.8 + st["mel"] * 0.55 + st["pad"] * 0.5
    mix /= np.abs(mix).max() / 0.9
    sf.write(sys.argv[2] if len(sys.argv) > 2 else "music_test.wav", mix, SR)
