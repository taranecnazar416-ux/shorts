"""Sound for the cardboard battle royale video: CC0 samples (shared sfx folder), a few synths and stadium ambience. Voice on top, everything else ducked under it."""
import os, random
import numpy as np
from sounds2 import SFX2, synth2

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 44100
SFXDIR = os.path.join(HERE, "..", "my-football-game", "sfx")
VOICE = os.path.join(HERE, "voice")

# event kind -> [(sample or synth name, gain)]; "|" = pick one; names starting with "~" are synths
SFX_MAP = {
    "kick": [("ball_hit", 0.75), ("kick_light", 0.35)], "pass": [("ball_hit", 0.4)], "thud": [("impact_med", 0.5)], "net": [("swoosh_d", 0.35), ("card_slide", 0.4)],
    "post": [("cine_metal", 0.9), ("impact_hard", 0.5)], "goal": [("cheer_long", 0.95), ("applause_big", 0.5), ("boom_hit", 0.45)], "cheer": [("cheer_long", 0.6)], "ooh": [("ooh", 0.7)], "groan": [("groan", 0.75)],
    "whistle": [("whistle", 0.5)], "chant": [("chant", 0.5)], "slide": [("~dig", 0.8), ("swoosh_d", 0.4)], "victory": [("fanfare", 0.6), ("confetti", 0.5), ("choir", 0.4), ("applause_big", 0.5)],
    "sparkle": [("sparkle", 0.6), ("shimmer", 0.35)], "click": [("click", 0.7)], "key": [("ui_pop", 0.4)], "join": [("logo_reveal", 0.35), ("success", 0.3)], "ring": [("~ring", 0.55)], "money": [("success", 0.5), ("shimmer", 0.4)], "sign": [("~sign", 0.5)],
    "whoosh": [("swoosh_a|swoosh_d", 0.55)], "swoosh": [("swoosh_b|swoosh_d", 0.65)], "swoosh_big": [("swoosh_e", 0.75), ("rev_whoosh", 0.4)],
    "whip": [("whip_a|whip_b", 0.45)], "pop": [("pop_big|pop_in", 0.5)], "ui_pop": [("msg_in", 0.4)],
    "reveal": [("cine_drum", 0.8), ("choir", 0.6), ("shimmer", 0.6)], "boom": [("boom_a|cine_slam|boom_hit", 0.6)], "stamp": [("impact_hard|boom_c", 0.7)],
    "riser": [("riser_b|riser_c", 0.45)], "glitch": [("glitch_b|glitch_c", 0.5)], "scan": [("power_up", 0.4), ("shimmer", 0.3)],
    "typing": [("typing_a", 0.35)], "send": [("key_return", 0.5), ("msg_out", 0.4)], "success": [("success", 0.3)],
    "coin": [("~coin", 0.45)], "boing": [("~boing", 0.6)], "jump": [("~jump", 0.4)], "quack": [("~quack", 0.95)], "rev": [("~rev", 0.6)], "splash": [("~splash", 0.75), ("~blub", 0.6)], "bonk": [("~bonk", 0.9), ("impact_hard", 0.6)], "pops": [("~pops", 0.5)], "crash": [("boom_c", 0.7), ("~crumble", 0.8)], "blast": [("boom_a", 0.8), ("~crumble", 0.7), ("~rumble", 0.5)],
    "roar": [("~roar", 0.7)], "camera": [("click", 0.8), ("~shut", 0.5)], "error": [("~error", 0.45)], "rain": [("~rain", 0.4)], "unlock": [("cine_metal", 0.35), ("success", 0.4), ("shimmer", 0.4)], "beep": [("~beep", 0.4)], "go": [("~go", 0.5)], "space": [("rev_whoosh", 0.7), ("riser_a", 0.4)], "party": [("popper", 0.7), ("confetti", 0.5), ("applause", 0.35)], "win": [("fanfare", 0.6), ("confetti", 0.5), ("applause_big", 0.5)], "aww": [("fail", 0.5)], "scratch": [("fail", 0.6)], "heartbeat": [("heartbeat", 0.9)], "drum_roll": [("war_drum", 0.5)], "level_up": [("power_up", 0.45), ("success", 0.35)], "braam": [("cine_drum", 0.6), ("sub_drop", 0.5)], "tick": [("stopwatch", 0.5)],
}
SFX_MAP.update(SFX2)
ALIGN_PEAK = {"riser", "drum_roll"}
# ambience per scene: (kind, level)
AMB = {1: ("storm", 0.5), 2: ("day", 0.6), 4: ("day", 0.7), 5: ("wind", 0.7), 6: ("day", 0.4), 7: ("day", 0.6), 8: ("storm", 0.9), 9: ("day", 0.5), 10: ("day", 0.6), 11: ("day", 0.6), 12: ("day", 0.5), 13: ("storm", 0.5), 14: ("day", 0.6), 15: ("day", 0.6)}
MLEV = {"L0": (0, 0, 0.4, 0, 0.8, 1.0), "L1": (0.8, 0.5, 0.7, 0.8, 0.9, 0.9), "L2": (1, 1, 1, 1, 1, 1), "CUT": (0, 0, 0, 0, 0, 0), "PAD": (0, 0, 0, 0.3, 0.35, 1.0), "SOFT": (0, 0, 0, 0, 0.7, 0.8), "TENSE": (0.9, 0, 0.9, 0.7, 0, 0.25), "DISCO": (1.15, 1.1, 1.2, 1.15, 1, 1)}
MUSIC_DEFAULT = {1: "TENSE", 2: "L2", 3: "L0", 4: "L0", 5: "L1", 6: "L1", 7: "L1", 8: "TENSE", 9: "L1", 10: "L1", 11: "L1", 12: "L1", 13: "PAD", 14: "SOFT", 15: "L2"}

_samples = {}


def sample(name):
    if name not in _samples:
        import soundfile as sf
        p = os.path.join(SFXDIR, name + ".wav")
        if not os.path.exists(p):
            _samples[name] = None
        else:
            a, sr = sf.read(p, dtype="float32", always_2d=True)
            if a.shape[1] == 1:
                a = np.repeat(a, 2, axis=1)
            a = a[:, :2]
            if sr != SR:
                x = np.arange(int(len(a) * SR / sr)) * sr / SR
                a = np.stack([np.interp(x, np.arange(len(a)), a[:, c]) for c in range(2)], 1).astype(np.float32)
            nz = np.where(np.abs(a).max(1) > 0.003)[0]
            if len(nz):
                a = a[max(0, nz[0] - 50):nz[-1] + 1]
            a /= max(1e-6, np.abs(a).max())
            _samples[name] = a
    return _samples[name]


def bandnoise(n, lo, hi, seed):
    x = np.random.default_rng(seed).standard_normal(n)
    X = np.fft.rfft(x); f = np.fft.rfftfreq(n, 1 / SR); X[(f < lo) | (f > hi)] = 0
    y = np.fft.irfft(X, n)
    return y / (np.abs(y).max() + 1e-9)


def T(d):
    return np.arange(int(d * SR)) / SR


def st(x):
    x = x / (np.abs(x).max() + 1e-9)
    return np.repeat(x[:, None], 2, 1).astype(np.float32)


def synth(name, seed):
    x2 = synth2(name, seed)
    if x2 is not None:
        return st(x2)
    r = np.random.default_rng(seed)
    if name == "dig":            # short gritty scrape
        t = T(0.14)
        return st(bandnoise(len(t), 300, 3500, seed) * np.exp(-t * 35) + np.sin(2 * np.pi * 140 * t) * np.exp(-t * 40) * 0.6)
    if name == "ring":           # phone ringing twice
        t = T(1.5); g = ((t % 0.75) < 0.42) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 21 * t)))
        return st((np.sin(2 * np.pi * 1180 * t) + 0.6 * np.sin(2 * np.pi * 1570 * t)) * g)
    if name == "sign":           # pen on paper
        t = T(0.9)
        return st(bandnoise(len(t), 1500, 7000, seed) * np.abs(np.sin(2 * np.pi * 4.3 * t)) ** 2)
    if name == "coin":
        t = T(0.4); return st((np.sin(2 * np.pi * 1320 * t) * (t < 0.07) + np.sin(2 * np.pi * 1760 * t) * (t >= 0.07) * np.exp(-np.maximum(0, t - 0.07) * 9)))
    if name == "boing":
        t = T(0.5); return st(np.sin(2 * np.pi * np.cumsum(190 + 230 * t + 60 * np.sin(2 * np.pi * 17 * t) * np.exp(-t * 4)) / SR) * np.exp(-t * 5.5))
    if name == "quack":
        from scipy import signal
        t = T(0.75); g = np.clip(np.minimum(t / 0.03, (0.34 - t) / 0.08), 0, 1) + 0.8 * np.clip(np.minimum((t - 0.4) / 0.03, (0.7 - t) / 0.1), 0, 1); f = 185 - 60 * (t % 0.4); x = signal.sawtooth(2 * np.pi * np.cumsum(f) / SR) + 0.25 * bandnoise(len(t), 300, 3000, seed)
        b1, a1 = signal.butter(2, [650 / (SR / 2), 1900 / (SR / 2)], "band"); return st(signal.lfilter(b1, a1, x) * g)
    if name == "rev":
        from scipy import signal
        t = T(1.5); f = 70 + 170 * np.minimum(1, t / 0.9) ** 1.3; x = signal.sawtooth(2 * np.pi * np.cumsum(f) / SR) + 0.5 * signal.square(np.pi * np.cumsum(f) / SR); b1, a1 = signal.butter(2, 1500 / (SR / 2)); return st(signal.lfilter(b1, a1, x) * np.minimum(1, t * 12) * np.minimum(1, (1.5 - t) * 3))
    if name == "splash":
        t = T(0.9); return st(bandnoise(len(t), 250, 6000, seed) * np.exp(-t * 6) * np.minimum(1, t * 60) + np.sin(2 * np.pi * np.cumsum(170 * np.exp(-t * 9) + 45) / SR) * np.exp(-t * 7))
    if name == "blub":
        t = T(0.9); x = np.zeros(len(t))
        for k in range(7):
            i = int((0.15 + k * 0.09) * SR); n = int(0.08 * SR); q = np.arange(n) / SR; x[i:i + n] += np.sin(2 * np.pi * np.cumsum(180 + r.uniform(0, 160) + 2600 * q) / SR) * np.sin(np.pi * q / 0.08)
        return st(x)
    if name == "pops":
        t = T(1.0); x = np.zeros(len(t))
        for k in range(18):
            i = int(k * 0.05 * SR); n = int(0.05 * SR); q = np.arange(n) / SR; x[i:i + n] += np.sin(2 * np.pi * np.cumsum(380 + k * 32 + 3200 * q) / SR) * np.exp(-q * 70)
        return st(x)
    if name == "shut":
        t = T(0.12); return st(bandnoise(len(t), 1500, 9000, seed) * (np.exp(-t * 90) + np.exp(-np.abs(t - 0.06) * 200)))
    if name == "error":
        t = T(0.42); return st(np.sign(np.sin(2 * np.pi * np.where(t < 0.18, 233, 175) * t)) * ((t < 0.16) | (t > 0.2)) * np.minimum(1, (0.42 - t) * 20))
    if name == "rain":
        t = T(2.6); return st(bandnoise(len(t), 700, 9000, seed) * np.minimum(1, t / 0.4) * np.minimum(1, (2.6 - t) / 0.7))
    if name in ("beep", "go"):
        t = T(0.25 if name == "beep" else 0.7); return st(np.sin(2 * np.pi * (520 if name == "beep" else 1040) * t) * np.minimum(1, t * 200) * np.minimum(1, (t[-1] - t) * 20))
    if name == "crumble":        # cluster of small grains
        t = T(0.55); x = np.zeros(len(t))
        for k in range(14):
            i = int(r.uniform(0, 0.3) * SR); n = int(0.06 * SR)
            g = bandnoise(n, 400, 5000, seed + k) * np.exp(-np.arange(n) / SR * 60) * r.uniform(0.4, 1)
            x[i:i + n] += g[:len(x) - i]
        x += np.sin(2 * np.pi * (90 + 60 * np.exp(-t * 20)) * t) * np.exp(-t * 14) * 0.8
        return st(x)
    if name == "place":          # soft woody knock
        t = T(0.16)
        f = 220 * r.uniform(0.9, 1.15)
        return st(np.sin(2 * np.pi * f * t) * np.exp(-t * 38) + 0.5 * np.sin(2 * np.pi * f * 2.7 * t) * np.exp(-t * 60) + bandnoise(len(t), 800, 4000, seed) * np.exp(-t * 90) * 0.4)
    if name == "jump":
        t = T(0.18)
        return st(np.sin(2 * np.pi * np.cumsum(250 + 500 * t / 0.18) / SR) * np.exp(-t * 12) * 0.6)
    if name == "gloop":          # bubbly bloop down
        t = T(0.42)
        f = 420 * np.exp(-t * 5) + 110
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) * (1 - np.exp(-t * 80)) * np.exp(-t * 6)
        x *= 1 + 0.4 * np.sin(2 * np.pi * 22 * t)
        return st(x)
    if name == "poof":
        t = T(0.5)
        return st(bandnoise(len(t), 600, 9000, seed) * np.exp(-t * 9) * (1 - np.exp(-t * 200)))
    if name == "ouch":
        t = T(0.22)
        return st(np.sign(np.sin(2 * np.pi * np.cumsum(520 - 900 * t) / SR)) * np.exp(-t * 14) * 0.4)
    if name == "roar":           # low growl: detuned saws + filtered noise, tremolo
        t = T(1.8)
        x = np.zeros(len(t))
        for d in (0, 0.7, -0.6, 1.9):
            ph = ((48 + d + 8 * np.sin(2 * np.pi * 0.7 * t)) * t) % 1
            x += 2 * ph - 1
        x += bandnoise(len(t), 80, 900, seed) * 1.5
        from scipy import signal
        b, a = signal.butter(2, 700 / (SR / 2))
        x = signal.lfilter(b, a, x)
        env = np.minimum(1, t / 0.25) * np.minimum(1, (1.8 - t) / 0.6) * (1 + 0.3 * np.sin(2 * np.pi * 9 * t))
        return st(np.tanh(x * env * 1.5))
    if name == "rumble":
        t = T(2.6)
        return st(bandnoise(len(t), 25, 160, seed) * np.minimum(1, t / 0.4) * np.minimum(1, (2.6 - t) / 0.8))
    if name == "bonk":
        t = T(0.3)
        return st(np.sin(2 * np.pi * np.cumsum(600 * np.exp(-t * 8) + 200) / SR) * np.exp(-t * 10))
    if name == "night":          # soft low chime
        t = T(2.0)
        return st(sum(np.sin(2 * np.pi * f * t) * np.exp(-t * 2.2) * g for f, g in ((220, 1), (330, 0.6), (440, 0.4))))
    if name == "blocks":         # quick run of little clicks
        t = T(0.4); x = np.zeros(len(t))
        for k in range(10):
            i = int(k * 0.035 * SR); n = int(0.04 * SR)
            f = 500 + k * 90
            x[i:i + n] += np.sin(2 * np.pi * f * np.arange(n) / SR) * np.exp(-np.arange(n) / SR * 90)
        return st(x)
    return None


def ambience(kind, n, seed):
    """Seamless-enough nature beds made from noise and tiny synth events."""
    if kind in ("crowd", "chant", "tense"):
        out = np.zeros((n, 2), np.float32)
        for nm, g in {"crowd": (("murmur", 1.0),), "chant": (("murmur", 0.8), ("chant", 0.55)), "tense": (("murmur", 0.45), ("hushed", 0.8))}[kind]:
            a = sample(nm)
            if a is None:
                continue
            a = a / max(1e-6, np.percentile(np.abs(a), 99)) * 0.5
            f = int(0.8 * SR); b = a[:-f].copy(); w = np.linspace(0, 1, f)[:, None]; b[:f] = b[:f] * w + a[-f:] * (1 - w)     # seamless loop
            k = (seed * 7919) % len(b)
            out += np.take(b, np.arange(k, k + n), axis=0, mode="wrap") * g
        return np.clip(out, -1, 1).astype(np.float32)
    r = np.random.default_rng(seed)
    t = np.arange(n) / SR
    out = np.zeros((n, 2), np.float32)
    if kind == "lava":
        out += np.stack([bandnoise(n, 30, 220, seed), bandnoise(n, 30, 220, seed + 1)], 1) * 0.35; kind = "arena"
    if kind == "storm":
        w = bandnoise(n, 90, 900, seed) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.13 * t)); out += np.stack([w, np.roll(w, 3000)], 1) * 0.3
        k = 0
        for c in range(2):
            out[:, c] += bandnoise(n, 2500, 9000, seed + 5 + c) * 0.09
    if kind == "wind":
        w = bandnoise(n, 120, 1100, seed) * (0.45 + 0.55 * np.sin(2 * np.pi * 0.11 * t + 2) ** 2); out += np.stack([w, np.roll(w, 4000)], 1) * 0.35
    if kind == "race":
        a = sample("murmur"); a = a / max(1e-6, np.percentile(np.abs(a), 99)) * 0.4; out += np.take(a, np.arange(n), axis=0, mode="wrap") * 0.7
        f = 95 + 14 * np.sin(2 * np.pi * 0.31 * t) + 8 * np.sin(2 * np.pi * 0.83 * t); ph = np.cumsum(f) / SR; e = ((ph % 1) * 2 - 1) + ((ph * 1.013 % 1) * 2 - 1); e = np.convolve(e, np.ones(40) / 40, "same"); out += (e * 0.12)[:, None]
    if kind in ("day", "arena", "night"):
        wind = bandnoise(n, 80, 700 if kind != "arena" else 400, seed)
        wind *= 0.5 + 0.5 * np.sin(2 * np.pi * 0.07 * t + 1) ** 2
        out += np.stack([wind, np.roll(wind, 2000)], 1) * (0.22 if kind != "arena" else 0.35)
    if kind == "day":            # birds: short chirp sweeps
        k = 0.0
        while k < n / SR:
            k += r.uniform(0.5, 2.2)
            for c in range(int(r.integers(2, 5))):
                i = int((k + c * 0.11) * SR); m = int(0.08 * SR)
                if i + m >= n:
                    break
                tt = np.arange(m) / SR
                f0 = r.uniform(2600, 4200)
                s_ = np.sin(2 * np.pi * np.cumsum(f0 + 1600 * np.sin(np.pi * tt / 0.08)) / SR) * np.sin(np.pi * tt / 0.08) ** 2 * 0.12
                pan = r.uniform(0.2, 0.8)
                out[i:i + m, 0] += s_ * (1 - pan); out[i:i + m, 1] += s_ * pan
    if kind == "night":          # crickets
        for c in range(3):
            f = 4200 + c * 350
            gate = (np.sin(2 * np.pi * (2.2 + c * 0.3) * t + c) > 0.6) * (np.sin(2 * np.pi * 30 * t) > 0)
            out[:, c % 2] += (np.sin(2 * np.pi * f * t) * gate * 0.05).astype(np.float32)
    if kind == "cave":
        rum = bandnoise(n, 30, 140, seed)
        out += np.stack([rum, rum], 1) * 0.35
        k = 0.0
        while k < n / SR:
            k += r.uniform(0.4, 1.6)
            i = int(k * SR); m = int(0.25 * SR)
            if i + m >= n:
                break
            tt = np.arange(m) / SR
            f = r.uniform(900, 1700)
            d = np.sin(2 * np.pi * np.cumsum(f + 600 * np.exp(-tt * 40)) / SR) * np.exp(-tt * 18) * 0.18
            pan = r.uniform(0.1, 0.9)
            out[i:i + m, 0] += d * (1 - pan); out[i:i + m, 1] += d * pan
    if kind == "arena":          # lava bubbling
        k = 0.0
        while k < n / SR:
            k += r.uniform(0.15, 0.6)
            i = int(k * SR); m = int(0.12 * SR)
            if i + m >= n:
                break
            tt = np.arange(m) / SR
            out[i:i + m] += (np.sin(2 * np.pi * np.cumsum(120 + 300 * tt / 0.12) / SR) * np.exp(-tt * 30) * 0.15)[:, None]
    return out


def load_voice(n):
    import soundfile as sf
    a, sr = sf.read(os.path.join(VOICE, f"part{n:02d}.wav"), dtype="float32")
    if a.ndim > 1:
        a = a.mean(axis=1)
    x = np.arange(int(len(a) * SR / sr)) * sr / SR
    return np.interp(x, np.arange(len(a)), a).astype(np.float32)


def peak_time(a):
    e = np.convolve(np.abs(a).mean(1), np.ones(2048) / 2048, "same")
    return int(np.argmax(e))


def mix_audio(SEQ, starts, durs, sfx, out_wav, LEAD, TRANS, TRANS_SFX):
    import soundfile as sf
    from scipy.ndimage import maximum_filter1d, uniform_filter1d
    from music import make_stems
    total = starts[SEQ[-1]] + durs[SEQ[-1]]
    N = int(total * SR) + SR
    voice = np.zeros(N, np.float32)
    fx = np.zeros((N, 2), np.float32)
    amb = np.zeros((N, 2), np.float32)
    rng = random.Random(5)
    syn_cache = {}

    def put(buf, a, i, g, rate=1.0):
        if a is None or i >= N:
            return
        if rate != 1.0:
            x = np.arange(0, len(a) - 1, rate)
            a = np.stack([np.interp(x, np.arange(len(a)), a[:, c]) for c in range(2)], 1)
        if i < 0:
            a = a[-i:]; i = 0
        j = min(N, i + len(a))
        buf[i:j] += a[:j - i] * g

    def play(kind, t, g=1.0):
        for name, eg in SFX_MAP.get(kind, []):
            nm = rng.choice(name.split("|"))
            if nm.startswith("~"):
                seed = rng.randrange(1000)
                a = synth(nm[1:], seed)
            else:
                a = sample(nm)
            if a is None:
                continue
            i = int(t * SR)
            if kind in ALIGN_PEAK:
                i -= peak_time(a) - (int(1.6 * SR) if kind == "riser" else 0)
            rate = 2 ** (rng.uniform(-1.5, 1.5) / 12) if kind in ("kick", "pass", "pop", "stamp", "whip") else 1.0
            put(fx, a, i, g * eg, rate)

    cues = []
    for k, n in enumerate(SEQ):
        off = starts[n]
        if isinstance(n, int):
            v = load_voice(n)
            i = int((off + LEAD) * SR)
            voice[i:i + len(v)] += v[:N - i]
        if n in AMB:
            kind, lvl = AMB[n]
            a, b = int(off * SR), min(N, int((off + durs[n]) * SR))
            bed = ambience(kind, b - a, k)
            ramp = np.minimum(1, np.minimum(np.arange(b - a), np.arange(b - a)[::-1]) / (0.3 * SR))[:, None]
            amb[a:b] += bed * lvl * 0.5 * ramp
        cues.append((off, MUSIC_DEFAULT.get(n, "L1")))
        for (t, kind) in sfx.get(n, sfx.get(str(n), [])):
            if kind.startswith("M:"):
                cues.append((off + t, kind[2:]))
                continue
            if t < -0.5:
                continue
            play(kind, off + t)
        if k > 0:
            for kind in TRANS_SFX[TRANS[(k - 1) % len(TRANS)]]:
                play(kind, off - (0.25 if "swoosh" in kind else -0.15 if kind == "boom" else 0.0), 0.9)
    stems = make_stems(total + 1)
    names = ("kick", "clap", "hats", "bass", "mel", "pad")
    cues.sort()
    music = np.zeros((N, 2), np.float32)
    sm = int(0.12 * SR)
    for si, nm in enumerate(names):
        g = np.zeros(N, np.float32)
        for (t0, lev), nxt in zip(cues, cues[1:] + [(total + 1, None)]):
            a, b = int(t0 * SR), min(N, int(nxt[0] * SR))
            g[a:b] = MLEV[lev][si]
        g = uniform_filter1d(g, sm).astype(np.float32)
        s_ = stems[nm][:N]
        music[:len(s_)] += s_ * g[:len(s_), None] * {"kick": 0.85, "clap": 0.45, "hats": 0.3, "bass": 0.7, "mel": 0.55, "pad": 0.45}[nm]
    music /= max(1e-6, np.percentile(np.abs(music), 99.9))
    # voice on top: music, ambience and effects all duck while talking
    env = uniform_filter1d((np.abs(voice) > 0.02).astype(np.float32), int(0.3 * SR))
    e3 = np.clip(env * 3, 0, 1)
    music *= (0.34 * (1 - 0.74 * e3))[:, None]
    amb *= (1 - 0.76 * e3)[:, None]
    fxd = fx * (1 - 0.78 * e3)[:, None]
    fxd /= max(1e-6, np.percentile(np.abs(fxd), 99.95)) / 0.9
    mix = voice[:, None] * 0.95 + fxd * 0.55 + amb + music
    on = env > 0.5
    db = lambda a: 20 * np.log10(np.sqrt(np.mean(np.square(a[on]))) + 1e-9)
    print(f"levels while talking: voice {db(voice[:, None] * 0.95):.1f}  fx {db(fxd * 0.55):.1f}  amb {db(amb):.1f}  music {db(music):.1f} dB", flush=True)
    fade = int(1.5 * SR); e = int(total * SR)
    mix[e - fade:e] *= np.linspace(1, 0, fade)[:, None]
    mix = mix[:e]
    pk = np.abs(mix).max(1)
    gr = uniform_filter1d(maximum_filter1d(np.maximum(1, pk / 0.9), int(0.01 * SR)), int(0.01 * SR))
    mix = mix / np.maximum(1, gr)[:, None]
    sf.write(out_wav, np.clip(mix, -1, 1), SR)
