"""Original phonk-style beat generator (copyright-free: every sound is synthesized here).

make_phonk(seed, bars, bpm) -> (np.float32 stereo array, sample_rate)
Drift-phonk flavour: cowbell melody, sliding distorted 808, trap hats, clap, sub kick.
"""
import numpy as np

SR = 44100


def _env(n, a=0.002, d=0.2):
    t = np.arange(n) / SR
    return np.minimum(t / a, 1) * np.exp(-t / d)


def kick(n):
    t = np.arange(n) / SR
    f = 50 + 120 * np.exp(-t * 35)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.tanh(2.5 * np.sin(ph) * np.exp(-t * 7))


def clap(n, r):
    noise = r.uniform(-1, 1, n)
    env = np.zeros(n); t = np.arange(n) / SR
    for off in (0, 0.012, 0.024):
        env += np.where(t >= off, np.exp(-(t - off) * 60), 0)
    env += np.exp(-t * 14) * 0.5
    # crude band-pass: difference of moving averages
    hp = noise - np.convolve(noise, np.ones(8) / 8, "same")
    return hp * env * 0.6


def hat(n, r, open_=False):
    noise = r.uniform(-1, 1, n)
    hp = noise - np.convolve(noise, np.ones(3) / 3, "same")
    t = np.arange(n) / SR
    return hp * np.exp(-t * (18 if open_ else 90)) * 0.35


def cowbell(n, freq):
    t = np.arange(n) / SR
    s = np.sign(np.sin(2 * np.pi * freq * t)) * 0.5 + np.sign(np.sin(2 * np.pi * freq * 1.48 * t)) * 0.5
    s = np.convolve(s, np.ones(6) / 6, "same")  # soften square
    return s * _env(n, 0.001, 0.09) * 0.45


def bass808(n, f0, f1):
    t = np.arange(n) / SR
    glide = np.minimum(t / 0.06, 1)
    f = f0 + (f1 - f0) * glide
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.tanh(3.0 * np.sin(ph) * _env(n, 0.003, 0.55)) * 0.8


SCALES = {"phrygian": [0, 1, 3, 5, 7, 8, 10], "minor": [0, 2, 3, 5, 7, 8, 10], "hm": [0, 1, 4, 5, 7, 8, 10]}


def make_phonk(seed, bars=16, bpm=130):
    r = np.random.default_rng(seed)
    beat = 60 / bpm; step = beat / 4  # 16th notes
    total = int(bars * 4 * beat * SR) + SR
    L = np.zeros(total, np.float32); R = np.zeros(total, np.float32)
    root = 440 * 2 ** ((r.integers(-8, 0)) / 12)  # A3..C#4 region
    scale = SCALES[r.choice(list(SCALES))]

    def note(deg, octv=0):
        s = scale[deg % 7] + 12 * (deg // 7 + octv)
        return root * 2 ** (s / 12)

    def add(sig, t0, gain=1.0, pan=0.0):
        i = int(t0 * SR); j = min(total, i + len(sig))
        L[i:j] += sig[:j - i] * gain * (1 - max(pan, 0))
        R[i:j] += sig[:j - i] * gain * (1 + min(pan, 0))

    # cowbell riff: 2-bar pattern of 16ths
    riff = []
    for k in range(32):
        if r.random() < (0.75 if k % 2 == 0 else 0.35):
            riff.append((k, int(r.choice([0, 0, 2, 3, 4, 5, 7, -2, 1]))))
    bass_pat = [(0, 0), (6, 0), (10, -2), (16, 0), (22, 3), (26, 1)]
    hat_roll = r.choice([2, 3])
    for b in range(bars):
        t_bar = b * 4 * beat
        intro = b < 2
        for k in range(16):
            ts = t_bar + k * step
            if not intro:
                if k in (0, 7, 10): add(kick(int(0.5 * SR)), ts, 0.9)
                if k in (4, 12): add(clap(int(0.4 * SR), r), ts, 0.8)
            if k % 2 == 0 or (b % 4 == 3 and k > 11 and k % 1 == 0):
                add(hat(int(0.08 * SR), r), ts, 0.7 if k % 4 else 0.9, pan=0.25)
            if b % 2 == 1 and k == 14 and hat_roll == 3:
                for q in range(3): add(hat(int(0.05 * SR), r), ts + q * step / 3, 0.6, pan=-0.2)
        for k, deg in riff:
            if (b % 2) * 16 <= k < (b % 2) * 16 + 16:
                ts = t_bar + (k % 16) * step
                add(cowbell(int(0.25 * SR), note(deg, 1)), ts, 0.55, pan=-0.15 if k % 2 else 0.15)
        if not intro:
            for k, deg in bass_pat:
                if (b % 2) * 16 <= k < (b % 2) * 16 + 16:
                    ts = t_bar + (k % 16) * step
                    f1 = note(deg, -2); f0 = f1 * (1.5 if r.random() < 0.3 else 1.0)
                    add(bass808(int(beat * 1.8 * SR), f0, f1), ts, 0.75)
    mixd = np.stack([L, R], 1)
    mixd = np.tanh(mixd * 1.3) * 0.85  # glue / saturation
    mixd /= max(1e-6, np.abs(mixd).max()) / 0.92
    return mixd.astype(np.float32), SR
