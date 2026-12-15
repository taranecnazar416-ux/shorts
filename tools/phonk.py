"""Original drift-phonk beat generator (copyright-free: every sound is synthesized here).

make_phonk(seed, bars, bpm) -> (stereo float32 array, sample_rate)
Composed cowbell riffs (not random notes), deep 808 that follows the kick, side-chain pump,
clean filtered hats with rolls, clap with room, cowbell echo.
"""
import numpy as np

SR = 44100
rng0 = np.random.default_rng(0)


def _bandpass(x, lo, hi):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    X[(f < lo) | (f > hi)] = 0
    return np.fft.irfft(X, len(x))


def _t(n): return np.arange(n) / SR


def kick(n):
    t = _t(n)
    f = 45 + 140 * np.exp(-t * 40)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 6)
    click = rng0.uniform(-1, 1, n) * np.exp(-t * 400) * 0.3
    return np.tanh(2.2 * (s + click)) * 0.95


def clap(n, r):
    t = _t(n); noise = _bandpass(r.uniform(-1, 1, n), 900, 6000)
    env = sum(np.where(t >= o, np.exp(-(t - o) * 90), 0) for o in (0, 0.011, 0.022)) + 0.6 * np.exp(-t * 11)
    return noise * env * 0.5


def hat(n, r, open_=False):
    t = _t(n); noise = _bandpass(r.uniform(-1, 1, n), 7000, 16000)
    return noise * np.exp(-t * (14 if open_ else 70)) * 0.5


def cowbell(n, freq):
    """Pitched 808-style cowbell, softened: two detuned triangle-ish partials + band-pass."""
    t = _t(n)
    tri = lambda f: 2 / np.pi * np.arcsin(np.sin(2 * np.pi * f * t))
    s = 0.6 * tri(freq) + 0.4 * tri(freq * 1.504)
    s = _bandpass(s, freq * 0.7, freq * 5)
    env = np.minimum(t / 0.002, 1) * (0.7 * np.exp(-t * 28) + 0.3 * np.exp(-t * 7))
    return np.tanh(1.6 * s * env) * 0.55


def bass808(n, f, slide_from=None):
    t = _t(n)
    fr = np.full(n, f) if slide_from is None else f + (slide_from - f) * np.exp(-t * 18)
    s = np.sin(2 * np.pi * np.cumsum(fr) / SR)
    env = np.minimum(t / 0.004, 1) * np.exp(-t * 1.6)
    return np.tanh(2.0 * s * env) * 0.8


# Cowbell riffs: 32 sixteenth-steps (2 bars), value = scale degree or None. Written by hand, phonk-style.
RIFFS = [
    [0, None, 0, None, 2, None, 0, None, 4, None, 2, None, 1, None, 0, None,
     0, None, 0, None, 2, None, 0, None, 5, None, 4, None, 2, None, 1, None],
    [4, None, None, 4, None, None, 2, None, 1, None, None, 1, None, None, 0, None,
     4, None, None, 4, None, None, 2, None, 5, None, 4, None, 2, None, 1, None],
    [0, 0, None, 2, None, 0, None, 4, None, 2, None, 0, None, 1, None, None,
     0, 0, None, 2, None, 0, None, 6, None, 5, None, 4, None, 2, None, None],
    [7, None, 4, None, 7, None, 4, None, 6, None, 4, None, 2, None, 1, None,
     7, None, 4, None, 7, None, 4, None, 8, None, 7, None, 6, None, 4, None],
    [0, None, 2, 0, None, 2, 0, None, 3, None, 2, None, 1, None, 0, None,
     0, None, 2, 0, None, 2, 0, None, 4, None, 3, None, 2, None, 1, None],
]
SCALE = [0, 1, 3, 5, 7, 8, 10]  # phrygian: the dark phonk sound


def make_phonk(seed, bars=8, bpm=120):
    r = np.random.default_rng(seed)
    beat = 60 / bpm; step = beat / 4
    total = int(bars * 4 * beat * SR) + int(SR * 1.5)
    drums = np.zeros(total); bell = np.zeros(total); bass = np.zeros(total); side = np.ones(total)
    root = 55 * 2 ** (int(r.integers(0, 7)) / 12)  # A1..E2
    riff = RIFFS[int(r.integers(len(RIFFS)))]

    def hz(deg, base):
        o, d = divmod(deg, 7)
        return base * 2 ** ((SCALE[d] + 12 * o) / 12)

    def put(buf, sig, t0, g=1.0):
        i = int(t0 * SR); j = min(total, i + len(sig)); buf[i:j] += sig[:j - i] * g

    K = kick(int(0.6 * SR)); duck = 1 - 0.65 * np.exp(-_t(int(0.35 * SR)) * 9)
    kick_steps = [0, 10]; alt_kick = [0, 6, 10]
    for b in range(bars):
        tb = b * 4 * beat
        full = b >= 1  # bar 0 = intro (bell + hats only) for a quick build
        ks = alt_kick if b % 2 else kick_steps
        for k in range(16):
            ts = tb + k * step
            if full and k in ks:
                put(drums, K, ts, 0.95)
                i = int(ts * SR); j = min(total, i + len(duck)); side[i:j] = np.minimum(side[i:j], duck[:j - i])
                f = hz(0 if k == 0 else (riff[(b % 2) * 16 + k] or 0) % 7, root)
                put(bass, bass808(int(beat * 2 * SR), f, f * 2 if (k == 0 and b % 4 == 3) else None), ts, 0.9)
            if full and k in (4, 12):
                put(drums, clap(int(0.5 * SR), r), ts, 0.75)
            if k % 2 == 0:
                put(drums, hat(int(0.06 * SR), r), ts, 0.35 if k % 4 else 0.45)
            if full and b % 2 == 1 and k in (13, 14, 15):
                for q in range(2): put(drums, hat(int(0.04 * SR), r), ts + q * step / 2, 0.28)
        for k in range(16):
            deg = riff[(b % 2) * 16 + k]
            if deg is not None:
                put(bell, cowbell(int(0.35 * SR), hz(deg, root * 8)), tb + k * step, 0.6)
    # cowbell echo (dotted 8th) for width
    d = int(step * 3 * SR); echoL = np.zeros(total); echoR = np.zeros(total)
    echoL[d:] = bell[:-d] * 0.35; echoR[2 * d:] = bell[:-2 * d] * 0.22
    L = drums + bass * side + bell * side * 0.9 + echoL
    R = drums + bass * side + bell * side * 0.9 + echoR
    mixd = np.stack([L, R], 1)
    mixd = np.tanh(mixd * 1.15)
    mixd /= np.abs(mixd).max() / 0.9
    return mixd.astype(np.float32), SR
