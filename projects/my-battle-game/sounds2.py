"""Extra synths and sound map for the cardboard battle royale (tape, cardboard, bubbles, whale, frog, umbrella, rain)."""
import numpy as np
from scipy import signal
SR = 44100
T = lambda d: np.arange(int(d * SR)) / SR


def noise(n, lo, hi, seed):
    X = np.fft.rfft(np.random.default_rng(seed).standard_normal(n)); f = np.fft.rfftfreq(n, 1 / SR); X[(f < lo) | (f > hi)] = 0; y = np.fft.irfft(X, n); return y / (np.abs(y).max() + 1e-9)


def tone(f):
    return np.sin(2 * np.pi * np.cumsum(f) / SR)


def synth2(name, seed):
    r = np.random.default_rng(seed)
    if name == "tape":                      # short sticky zip
        t = T(0.2); return noise(len(t), 900, 7000, seed) * (0.5 + 0.5 * signal.sawtooth(2 * np.pi * np.cumsum(90 + 500 * t) / SR)) * np.minimum(1, t * 80) * np.exp(-t * 11) + 0.5 * tone(260 + 900 * t) * np.exp(-t * 26)
    if name == "rip":                       # tape pulled off a roll
        t = T(0.55); return noise(len(t), 700, 8000, seed) * (0.35 + 0.65 * (signal.sawtooth(2 * np.pi * np.cumsum(60 + 190 * t) / SR) > 0)) * np.minimum(1, t * 30) * np.minimum(1, (0.55 - t) * 12)
    if name == "paper":
        t = T(0.7); g = np.interp(t, np.linspace(0, 0.7, 40), r.uniform(0.15, 1, 40)); return noise(len(t), 1100, 9500, seed) * g * np.sin(np.pi * np.minimum(1, t / 0.7)) ** 0.6
    if name == "flap":                      # box flaps close: two hollow knocks
        t = T(0.5); x = np.zeros(len(t))
        for o, f in ((0.0, 150), (0.17, 118)):
            q = np.maximum(0, t - o); x += (t >= o) * (np.sin(2 * np.pi * f * q) * np.exp(-q * 22) + 0.6 * noise(len(t), 200, 2400, seed) * np.exp(-q * 34))
        return x
    if name == "chicken":                   # rubber squeak, in and out
        t = T(0.62); f = np.where(t < 0.3, 760 + 520 * np.sin(np.pi * t / 0.3), 620 + 260 * np.sin(np.pi * (t - 0.3) / 0.32)) + 22 * np.sin(2 * np.pi * 31 * t); g = np.where(t < 0.3, np.sin(np.pi * t / 0.3), 0.6 * np.sin(np.pi * np.clip((t - 0.32) / 0.3, 0, 1))) ** 0.5; return (tone(f) + 0.5 * tone(2 * f) + 0.3 * tone(3 * f) + 0.08 * noise(len(t), 2000, 8000, seed)) * g
    if name == "whale":
        t = T(2.0); f = 150 + 130 * np.sin(np.pi * t / 2.0) ** 2 + 5 * np.sin(2 * np.pi * 5.5 * t); return (tone(f) + 0.4 * tone(2 * f) + 0.2 * tone(3 * f)) * np.sin(np.pi * t / 2.0) ** 0.8
    if name == "ribbit":
        t = T(0.52); x = np.zeros(len(t))
        for o, d, f in ((0.0, 0.17, 155), (0.23, 0.26, 200)):
            q = np.clip((t - o) / d, 0, 1); p = signal.sawtooth(2 * np.pi * np.cumsum(f + 90 * q) / SR) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 42 * t))); b, a = signal.butter(2, [450 / (SR / 2), 1500 / (SR / 2)], "band"); x += signal.lfilter(b, a, p) * np.sin(np.pi * q)
        return x
    if name == "umbrella":
        t = T(0.4); return noise(len(t), 150, 3800, seed) * np.exp(-((t - 0.05) / 0.035) ** 2) + 0.7 * np.sin(2 * np.pi * 105 * t) * np.exp(-t * 16) + 0.25 * noise(len(t), 1500, 7000, seed + 1) * np.exp(-t * 9)
    if name == "blow":                      # bubble inflating
        t = T(0.55); return tone(170 + 420 * (t / 0.55) ** 1.6 + 16 * np.sin(2 * np.pi * 14 * t)) * np.sin(np.pi * t / 0.55) ** 0.7
    if name == "bubble":
        t = T(0.3); return tone(420 + 1900 * t) * np.exp(-t * 13) * np.minimum(1, t * 300)
    if name == "cannon":
        t = T(0.8); return np.tanh(3 * (tone(46 + 150 * np.exp(-t * 22)) * np.exp(-t * 7) + 0.7 * noise(len(t), 60, 2600, seed) * np.exp(-t * 13)))
    if name in ("slidewh", "slideup"):
        t = T(0.75); k = t / 0.75; f = (1250 - 900 * k) if name == "slidewh" else (330 + 1300 * k ** 1.4); return (tone(f + 14 * np.sin(2 * np.pi * 7 * t)) + 0.12 * noise(len(t), 900, 5000, seed)) * np.minimum(1, t * 40) * np.minimum(1, (0.75 - t) * 14)
    if name == "whimper":                   # small puppy sounds
        t = T(0.75); x = np.zeros(len(t))
        for o, f in ((0, 950), (0.26, 860), (0.5, 780)):
            q = np.clip((t - o) / 0.2, 0, 1); x += tone(f + 230 * np.sin(np.pi * q)) * np.sin(np.pi * q) ** 1.3
        return x
    if name == "woof":
        t = T(0.46); x = np.zeros(len(t))
        for o in (0.0, 0.23):
            q = np.clip((t - o) / 0.15, 0, 1); f = 330 + 260 * np.sin(np.pi * q); s = signal.sawtooth(2 * np.pi * np.cumsum(f) / SR) + 0.6 * noise(len(t), 300, 2500, seed); b, a = signal.butter(2, [380 / (SR / 2), 1700 / (SR / 2)], "band"); x += signal.lfilter(b, a, s) * np.sin(np.pi * q) ** 0.7 * (q < 1)
        return x
    if name == "yawn":
        t = T(1.1); return tone(420 - 230 * t / 1.1 + 40 * np.sin(np.pi * t / 1.1)) * np.sin(np.pi * t / 1.1) * 0.8
    if name == "yay":
        t = T(0.8); f = 520 + 520 * np.minimum(1, t / 0.35) - 140 * np.maximum(0, t - 0.35); return (tone(f + 9 * np.sin(2 * np.pi * 8 * t)) + 0.35 * tone(2 * f)) * np.minimum(1, t * 30) * np.minimum(1, (0.8 - t) * 5)
    if name == "soggy":                     # wet slump
        t = T(0.8); return noise(len(t), 120, 1500, seed) * np.sin(np.pi * t / 0.8) * (0.6 + 0.4 * np.sin(2 * np.pi * 13 * t)) + 0.8 * tone(210 * np.exp(-t * 2.2) + 50) * np.exp(-t * 3)
    if name == "creak":
        t = T(0.9); return signal.sawtooth(2 * np.pi * np.cumsum(38 + 60 * t + 18 * np.sin(2 * np.pi * 3 * t)) / SR, 0.1) * np.sin(np.pi * t / 0.9) * (0.4 + 0.6 * noise(len(t), 200, 900, seed))
    if name == "rattle":
        t = T(0.6); x = np.zeros(len(t))
        for i in range(9):
            k = int(i * 0.062 * SR); n = min(len(t) - k, int(0.06 * SR)); q = np.arange(n) / SR; x[k:k + n] += np.sin(2 * np.pi * r.uniform(150, 260) * q) * np.exp(-q * 70) + noise(n, 300, 2600, seed + i) * np.exp(-q * 90) * 0.5
        return x
    if name == "thunder":
        t = T(2.8); return noise(len(t), 28, 420, seed) * (np.exp(-t * 1.5) * (0.65 + 0.35 * np.sin(2 * np.pi * 3.1 * t + 1))) * np.minimum(1, t * 25)
    if name == "rainfx":
        t = T(5.5); return noise(len(t), 900, 9000, seed) * np.minimum(1, t / 0.3) * np.minimum(1, (5.5 - t) / 0.8)
    if name == "bigsplash":                 # wave across the screen
        t = T(1.15); return noise(len(t), 180, 5200, seed) * np.sin(np.pi * np.minimum(1, t / 1.15)) ** 1.4 * (0.75 + 0.25 * np.sin(2 * np.pi * 9 * t)) + 0.4 * tone(120 * np.exp(-t * 2) + 40) * np.exp(-t * 2.5)
    if name == "cutwhip":
        t = T(0.26); f = 700 + 3200 * np.sin(np.pi * t / 0.26); n = noise(len(t), 300, 6500, seed); return n * np.sin(np.pi * t / 0.26) ** 2 + 0.0 * f
    if name == "heart":
        t = T(0.7); return sum(tone(58 + 40 * np.exp(-np.maximum(0, t - o) * 30)) * np.exp(-np.maximum(0, t - o) * 15) * (t >= o) * g for o, g in ((0, 1), (0.24, 0.75)))
    if name == "switch":
        t = T(0.3); return noise(len(t), 400, 5000, seed) * (np.exp(-t * 130) + 0.7 * np.exp(-np.maximum(0, t - 0.06) * 120) * (t > 0.06)) + 0.6 * np.sin(2 * np.pi * 95 * t) * np.exp(-t * 28)
    return None


SFX2 = {
    "blub": [("~blub", 0.6)],
    "flap": [("~flap", 0.9)], "thump2": [("impact_med", 0.35)], "rip": [("~rip", 0.55)], "rip2": [("~rip", 0.5)], "bigsplash": [("~bigsplash", 0.7)], "paper": [("~paper", 0.75)], "whoosh": [("swoosh_a|swoosh_d", 0.55)],
    "cut_whip": [("~cutwhip", 0.32), ("whip_a|whip_b", 0.16)], "cut_slice": [("card_slide", 0.5), ("~cutwhip", 0.2)], "cut_drop": [("impact_med", 0.32), ("~flap", 0.3)], "cut_rip": [("~rip", 0.36)], "cut_wet": [("~bigsplash", 0.28)],
    "tape": [("~tape", 0.4)], "chicken": [("~chicken", 0.55)], "whale": [("~whale", 0.6)], "ribbit": [("~ribbit", 0.6)], "umbrella": [("~umbrella", 0.8)], "blow": [("~blow", 0.5)], "bubble": [("~bubble", 0.6)], "cannon": [("~cannon", 0.95), ("boom_a", 0.5)], "slidewh": [("~slidewh", 0.35)], "slideup": [("~slideup", 0.38)],
    "whimper": [("~whimper", 0.32)], "woof": [("~woof", 0.55)], "yawn": [("~yawn", 0.35)], "yay": [("~yay", 0.25)], "soggy": [("~soggy", 0.65)], "creak": [("~creak", 0.5)], "rattle": [("~rattle", 0.6)], "thunder": [("~thunder", 0.8)], "rainfx": [("~rainfx", 0.22)], "heart": [("~heart", 0.8)], "switch": [("~switch", 0.7)],
    "zip": [("~rip", 0.4), ("sparkle", 0.3)], "wind": [("rev_whoosh", 0.4)], "place": [("~place", 0.45)], "crunch": [("~crumble", 0.7), ("~paper", 0.4)], "shutter": [("~shut", 0.6)], "counter": [("clicks", 0.35)], "click2": [("click", 0.7)], "fanfare": [("fanfare", 0.45)], "rumble": [("~rumble", 0.6)], "ouch": [("~ouch", 0.4)], "glitch": [("glitch_b|glitch_c", 0.45)],
}
