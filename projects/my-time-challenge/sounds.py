"""Sounds of the time challenge video, all made in numpy: clocks, blocks, stone, animals, robots, dragon. One function per name, soft and round, with a little room."""
import numpy as np
from scipy import signal
SR = 44100
T = lambda d: np.arange(int(d * SR)) / SR
PENTA = (0, 2, 4, 7, 9, 12, 14, 16, 19, 21, 24)
nt = lambda k, base=261.6: base * 2 ** (k / 12)


def band(n, lo, hi, seed):
    X = np.fft.rfft(np.random.default_rng(seed).standard_normal(n)); f = np.fft.rfftfreq(n, 1 / SR); X[(f < lo) | (f > hi)] = 0; y = np.fft.irfft(X, n); return y / (np.abs(y).max() + 1e-9)


def low(x, f, o=2):
    b, a = signal.butter(o, f / (SR / 2)); return signal.lfilter(b, a, x)


def add(x, s, t, g=1.0):
    i = int(t * SR); j = min(len(x), i + len(s))
    if 0 <= i < len(x): x[i:j] += s[:j - i] * g


def room(x, wet=0.25, d=0.7, seed=3):
    n = int(d * SR); ir = band(n, 200, 6000, seed) * np.exp(-np.arange(n) / SR * 6.9 / d); ir /= np.sqrt(np.sum(ir ** 2)); y = np.concatenate([x, np.zeros(int(n * 0.7))]); return y + signal.fftconvolve(y, ir)[:len(y)] * wet


def ping(f, d=0.5, k=8.0):                      # soft mallet / bell
    t = T(d); return (np.sin(2 * np.pi * f * t) * np.exp(-t * k) + 0.3 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t * k * 2.4) + 0.12 * np.sin(2 * np.pi * f * 5.4 * t) * np.exp(-t * k * 5)) * np.minimum(1, t * 900)


def knock(f, seed, d=0.15):                     # one wooden or stone block
    t = T(d); return np.sin(2 * np.pi * f * t) * np.exp(-t * 40) + 0.45 * np.sin(2 * np.pi * f * 2.71 * t) * np.exp(-t * 66) + 0.4 * band(len(t), 700, 4200, seed) * np.exp(-t * 95)


def thump(f=60, d=0.4):
    t = T(d); return np.sin(2 * np.pi * np.cumsum(f + f * 1.3 * np.exp(-t * 34)) / SR) * np.exp(-t * 10)


def glide(f0, f1, d, k=0.0, vib=0.0):
    t = T(d); f = f0 * (f1 / f0) ** (t / d); return np.sin(2 * np.pi * np.cumsum(f * (1 + vib * np.sin(2 * np.pi * 7 * t))) / SR) * np.minimum(1, t * 90) * np.minimum(1, (d - t) * 30) * np.exp(-t * k)


def notes(seq, step, base=523.25, d=0.35, k=9.0):
    x = np.zeros(int((len(seq) * step + d) * SR)); [add(x, ping(nt(s, base), d, k), i * step) for i, s in enumerate(seq)]; return x


def saw(f, d, cut=900):
    t = T(d); f = np.broadcast_to(f, t.shape) if not np.isscalar(f) else np.full(len(t), float(f)); return low(sum(signal.sawtooth(2 * np.pi * np.cumsum(f * m) / SR) for m in (0.996, 1.0, 1.005)), cut)


def make(name, seed):
    r = np.random.default_rng(seed); u = r.uniform
    if name in ("tick", "tock"):
        t = T(0.08); a, b = (2300, 3800) if name == "tick" else (1700, 2850); return room(np.sin(2 * np.pi * a * t) * np.exp(-t * 100) + 0.5 * np.sin(2 * np.pi * b * t) * np.exp(-t * 160) + 0.3 * band(len(t), 1500, 7000, seed) * np.exp(-t * 700), 0.12, 0.3)
    if name == "paint": return room(ping(nt(PENTA[int(r.integers(3, 11))], 523.25), 0.22, 20), 0.2, 0.4)
    if name == "place": return room(knock(u(190, 260), seed), 0.15, 0.3)
    if name == "place_big": x = np.zeros(int(.6 * SR)); [add(x, knock(u(150, 210), seed + i), i * .07) for i in range(4)]; add(x, thump(62), .2, 1.1); return room(x)
    if name in ("dig", "break"):
        x = np.zeros(int(.3 * SR)); n = 9 if name == "dig" else 14
        for i in range(n): m = int(.05 * SR); add(x, band(m, 350, 3600, seed + i) * np.exp(-np.arange(m) / SR * 75), u(0, .1), u(.4, 1))
        add(x, thump(105, .15), 0, .7); return x
    if name == "chop": return room(knock(u(125, 150), seed, .2) + np.pad(band(int(.06 * SR), 500, 2600, seed) * np.exp(-T(.06) * 60), (0, int(.2 * SR) - int(.06 * SR))) * .5, .15, .3)
    if name == "land":                            # a pile of blocks lands and settles
        x = np.zeros(int(.9 * SR)); [add(x, knock(u(150, 330), seed + i), .34 * (i / 18) ** .7, .35 + .5 * i / 18) for i in range(18)]; add(x, thump(56, .5), .3, 1.5); return room(x, .3, .8)
    if name == "rise": x = np.zeros(int(1.1 * SR)); [add(x, knock(200 * 2 ** (i / 15), seed + i), i * .036 + u(0, .01), .4 + .3 * i / 26) for i in range(26)]; return room(x, .3, .6)
    if name == "build": x = np.zeros(int(1.8 * SR)); [add(x, knock(nt(PENTA[int(r.integers(0, 9))], 220), seed + i) * .8 + np.pad(ping(nt(PENTA[int(r.integers(4, 11))], 440), .12, 26), (0, int(.15 * SR) - int(.12 * SR))) * .22, i * .045 + u(0, .02), u(.4, .9)) for i in range(36)]; return room(x, .3, .6)
    if name == "fallblocks": x = np.zeros(int(.9 * SR)); [add(x, knock(520 * 2 ** (-i / 12), seed + i), i * .021, .7) for i in range(22)]; add(x, thump(58), .46, 1.2); return room(x, .3, .7)
    if name == "clockwipe":
        x = np.zeros(int(1.0 * SR)); a = make("tick", seed); b = make("tock", seed); [add(x, a if i % 2 == 0 else b, .5 * (i / 13) ** 1.0, .7) for i in range(13)]; add(x, ping(1318.5, .6, 7), .47, .55); add(x, ping(1975.5, .6, 8), .47, .3); return x
    if name in ("flaps", "flap", "tilefx", "cutblocks"):
        n, L, f = {"flaps": (20, .5, (900, 5200)), "flap": (2, .11, (700, 4200)), "tilefx": (7, .17, (1200, 6000)), "cutblocks": (6, .2, None)}[name]; x = np.zeros(int((L + .25) * SR))
        for i in range(n):
            if f is None: s = knock(u(170, 330), seed + i)
            else: m = int(.03 * SR); s = band(m, f[0], f[1], seed + i) * np.exp(-np.arange(m) / SR * 170); s = s + .5 * knock(u(380, 520), seed + i, .03)
            add(x, s, L * i / n + u(0, .008), u(.5, 1))
        return room(x, .15, .3)
    if name == "pixelfx": x = np.zeros(int(.4 * SR)); [add(x, low(np.sign(np.sin(2 * np.pi * nt(k, 330) * T(.045))) * np.exp(-T(.045) * 30), 2600), i * .04) for i, k in enumerate((0, 7, 12, 19))]; return room(x, .2, .3)
    if name == "whipfx": t = T(.2); return band(len(t), 500, 4200, seed) * np.sin(np.pi * np.minimum(1, t / .2)) ** 3
    if name in ("crack", "crack1"):
        x = np.zeros(int(.7 * SR))
        for i in range(5 if name == "crack" else 2): m = int(.1 * SR); q = band(m, 500, 5200, seed + i) * np.exp(-np.arange(m) / SR * 60); add(x, q, i * .055, .7 + .1 * i); add(x, knock(u(110, 170), seed + i), i * .055, .8)
        return room(x, .25, .5)
    if name == "shatter":
        x = np.zeros(int(1.3 * SR)); add(x, thump(50, .5), .24, 1.2)
        for i in range(26): add(x, ping(u(1900, 5200), .3, u(12, 26)), .24 + abs(r.normal(0, .16)), u(.08, .22))
        for i in range(12): add(x, knock(u(200, 420), seed + i), .26 + u(0, .3), u(.3, .7))
        m = int(.35 * SR); add(x, band(m, 700, 6500, seed) * np.exp(-np.arange(m) / SR * 13), .24, .6); return room(x, .3, .8)
    if name == "wall":
        x = np.zeros(int(1.2 * SR)); n = int(.3 * SR); g = band(n, 90, 900, seed) * np.linspace(.2, 1, n) ** 2; add(x, g, 0, .5); add(x, thump(52, .5), .18, 1.6); [add(x, knock(u(110, 190), seed + i), .15 + i * .012, .8) for i in range(7)]; m = int(.3 * SR); add(x, band(m, 90, 900, seed + 1) * np.linspace(1, 0, m) ** 1.5, .3, .5); return room(x, .3, .8)
    if name == "portal":
        t = T(1.1); f = 160 * 2 ** (1.6 * np.sin(np.pi * np.minimum(1, t / .9))); x = sum(np.sin(2 * np.pi * np.cumsum(f * m * (1 + .03 * np.sin(2 * np.pi * 6 * t + i))) / SR) / (i + 1) for i, m in enumerate((1, 1.5, 2.01, 3.02))) * .6 + band(len(t), 400, 3000, seed) * (.5 + .5 * np.sin(2 * np.pi * 9 * t)) * .5; return room(x * np.sin(np.pi * np.minimum(1, t / 1.1)) ** .8, .4, 1.0)
    if name == "rewind":
        t = T(.62); f = 500 + 1500 * (t / .62) ** 1.6 + 260 * np.sin(2 * np.pi * 26 * t); x = low(np.sin(2 * np.pi * np.cumsum(f) / SR) + .4 * np.sin(4 * np.pi * np.cumsum(f) / SR), 4200) * (.6 + .4 * np.sin(2 * np.pi * 26 * t)) + .35 * band(len(t), 900, 5200, seed); return x * np.minimum(1, t * 30) * np.minimum(1, (.62 - t) * 14)
    if name == "alarm":
        t = T(.95); s = .5 + .5 * np.sign(np.sin(2 * np.pi * 17 * t)); x = (np.sin(2 * np.pi * 1480 * t) + .5 * np.sin(2 * np.pi * 2217 * t) + .22 * np.sin(2 * np.pi * 3110 * t)) * low(s, 300); return room(x * np.minimum(1, (.95 - t) * 7), .25, .5)
    if name == "alarm1": x = np.zeros(int(.7 * SR)); [add(x, low(saw(f, .16, 1500), 1500) * np.hanning(int(.16 * SR)) ** .3, i * .18) for i, f in enumerate((392, 330, 392))]; return room(x, .2, .4)
    if name == "lock": x = np.zeros(int(.7 * SR)); [add(x, ping(f, .4, 16), .0, g) for f, g in ((820, .8), (1310, .5), (2270, .3))]; add(x, thump(80, .3), 0, 1.2); add(x, knock(430, seed), .07, .8); return room(x, .35, .8)
    if name == "bell": x = np.zeros(int(1.2 * SR)); [add(x, ping(1568, 1.0, 5), i * .13, .8) or add(x, ping(2349, 1.0, 6), i * .13, .4) for i in range(2)]; return room(x, .3, .8)
    if name == "ding5": return room(notes((0, 2, 4, 7, 12), .11, 784, .6, 6), .3, .7)
    if name == "yes": return room(notes((7, 12), .08, 523.25, .35, 9), .25, .5)
    if name == "no": x = np.zeros(int(.5 * SR)); [add(x, saw(f, .15, 1100) * np.hanning(int(.15 * SR)) ** .3, i * .15) for i, f in enumerate((247, 185))]; return room(x, .2, .4)
    if name == "bug": t = T(.34); return room(saw(170 + 40 * np.sin(2 * np.pi * 5 * t), .34, 2200) * (.5 + .5 * np.sin(2 * np.pi * 43 * t)) * np.hanning(len(t)) ** .5, .2, .3)
    if name == "question": return room(np.concatenate([ping(523, .14, 9), glide(520, 880, .28, 3)]), .3, .6)
    if name == "gloop": t = T(.42); f = (430 * np.exp(-t * 5) + 110) * u(.85, 1.2); return room(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.minimum(1, t * 80) * np.exp(-t * 6) * (1 + .4 * np.sin(2 * np.pi * 22 * t)), .2, .4)
    if name in ("roar", "roar_big"):
        big = name == "roar_big"; d = 1.9 if big else 1.25; t = T(d); f = (46 if big else 88) * (1 + .35 * np.sin(np.pi * t / d) + .03 * np.sin(2 * np.pi * 11 * t)); x = sum(signal.sawtooth(2 * np.pi * np.cumsum(f * m) / SR) for m in (1, 1.013, .987, 1.5)) + 2.2 * band(len(t), 120, 1500, seed) * (.6 + .4 * np.sin(2 * np.pi * (19 if big else 27) * t))
        x = low(x, 750 if big else 1500); return room(np.tanh(x * .8) * np.minimum(1, t * 9) * np.minimum(1, (d - t) * 2.6), .4, 1.2)
    if name == "braam": t = T(1.5); x = sum(signal.sawtooth(2 * np.pi * f * m * t) for f in (41.2, 61.7, 82.4, 123.5) for m in (.997, 1.004)); return room(np.tanh(low(x, 180 + 900) * .35) * np.minimum(1, t * 25) * np.exp(-t * 1.8), .4, 1.3)
    if name in ("horn", "honk", "horn_low"):
        f, d, g = {"horn": ((349, 440, 523), .55, (0,)), "honk": ((370, 466), .16, (0, .22)), "horn_low": ((116.5, 174.6, 233), 1.3, (0,))}[name]; x = np.zeros(int((d + .5) * SR)); t = T(d); q = low(sum(signal.sawtooth(2 * np.pi * k * m * t) for k in f for m in (.998, 1.003)), 1700 if name != "horn_low" else 800) * np.minimum(1, t * 50) * np.minimum(1, (d - t) * 16); [add(x, q, s) for s in g]; return room(np.tanh(x * .4), .3, .8)
    if name == "oink":
        x = np.zeros(int(.62 * SR))
        for i, (s, d) in enumerate(((0, .2), (.26, .28))):
            t = T(d); f = 165 + 60 * np.sin(np.pi * t / d); q = signal.sawtooth(2 * np.pi * np.cumsum(f) / SR) * (.45 + .55 * np.sin(2 * np.pi * 34 * t) ** 2) + .5 * band(len(t), 250, 2400, seed + i); b1, a1 = signal.butter(2, [430 / (SR / 2), 1500 / (SR / 2)], "band"); add(x, signal.lfilter(b1, a1, q) * np.hanning(len(t)) ** .4, s)
        return room(x, .15, .3)
    if name == "capy": x = np.zeros(int(.5 * SR)); f = u(850, 1150); add(x, glide(f, f * 1.5, .1), 0); add(x, glide(f * 1.45, f * 1.1, .14, 4), .1, .8); return room(x, .3, .5)
    if name in ("robot", "robot_s"): n = 6 if name == "robot" else 2; x = np.zeros(int((n * .075 + .2) * SR)); [add(x, low(np.sign(np.sin(2 * np.pi * nt(PENTA[int(r.integers(2, 10))], 440) * T(.06))) * np.hanning(int(.06 * SR)) ** .4, 2300), i * .075, .8) for i in range(n)]; return room(x, .25, .4)
    if name == "wings": t = T(.42); return low(band(len(t), 60, 1300, seed), 900) * np.sin(np.pi * t / .42) ** 2.2
    if name in ("windfly", "wind"): d = 1.8; t = T(d); return (band(len(t), 250, 1500, seed) * (.6 + .4 * np.sin(2 * np.pi * 1.3 * t + 1)) + .3 * band(len(t), 2500, 7000, seed + 1)) * np.sin(np.pi * t / d) ** 1.2
    if name == "water": d = 1.6; t = T(d); x = .5 * band(len(t), 500, 4500, seed) * np.sin(np.pi * t / d) ** 1.2; [add(x, glide(u(350, 800), u(900, 1500), .06), u(.1, 1.4), .16) for _ in range(16)]; return x
    if name == "splash": t = T(.9); return room(band(len(t), 250, 5200, seed) * np.exp(-t * 6.5) * np.minimum(1, t * 60) + np.sin(2 * np.pi * np.cumsum(170 * np.exp(-t * 9) + 45) / SR) * np.exp(-t * 7), .2, .5)
    if name == "bubbles": x = np.zeros(int(1.9 * SR)); [add(x, glide(u(170, 420), u(500, 1100), u(.05, .1)), u(0, 1.75), u(.3, .9)) for _ in range(26)]; return room(x, .25, .5)
    if name == "lava": d = 1.9; t = T(d); x = .8 * band(len(t), 28, 170, seed) * np.sin(np.pi * t / d); [add(x, glide(u(80, 130), u(180, 320), u(.09, .16)), u(.05, 1.6), u(.4, .9)) for _ in range(13)]; return room(x, .2, .6)
    if name == "crystal": x = np.zeros(int(1.5 * SR)); [add(x, ping(nt(PENTA[int(r.integers(3, 11))], 1046.5), .9, 5.5), i * .085 + u(0, .02), u(.35, .8)) for i in range(8)]; return room(x, .45, 1.2)
    if name == "fire": d = 1.9; t = T(d); x = band(len(t), 180, 2800, seed) * (.75 + .25 * band(len(t), 6, 24, seed + 1)) + .8 * band(len(t), 35, 160, seed + 2) + .2 * np.sin(2 * np.pi * np.cumsum(300 + 90 * np.sin(2 * np.pi * 3 * t)) / SR); return x * np.minimum(1, t * 7) * np.minimum(1, (d - t) * 2)
    if name == "fireworks":
        x = np.zeros(int(2.6 * SR))
        for i in range(4):
            s = i * .42 + u(0, .12); add(x, glide(u(700, 900), u(1500, 2100), .22), s, .16); add(x, thump(u(66, 90), .4), s + .22, .9); m = int(.5 * SR); c = band(m, 1500, 7000, seed + i) * np.exp(-np.arange(m) / SR * 9) * (r.random(m) > .93); add(x, low(c, 6000), s + .24, 1.6)
        return room(x, .45, 1.3)
    if name == "launch": d = 3.8; t = T(d); x = band(len(t), 30, 240, seed) * 1.0 + .5 * band(len(t), 240, 3400, seed + 1) * (.8 + .2 * band(len(t), 5, 20, seed + 2)); return room(np.tanh(x * 1.6) * np.minimum(1, t * 6) * np.exp(-np.maximum(0, t - 1.2) * 1.15), .3, 1.0)
    if name == "propeller": d = 1.5; t = T(d); return low(band(len(t), 80, 1600, seed), 1000) * (.5 + .5 * np.sin(2 * np.pi * 11 * t)) ** 2 * np.sin(np.pi * t / d)
    if name == "geiger": x = np.zeros(int(1.5 * SR)); [add(x, make("tick", int(r.integers(99))), u(0, 1.35), u(.3, .9)) for _ in range(24)]; return x
    if name == "scratch": t = T(.2); return band(len(t), 1200, 5200, seed) * (.6 + .4 * np.sin(2 * np.pi * 60 * t)) * np.hanning(len(t)) ** .5
    if name == "sad":
        x = np.zeros(int(1.5 * SR))
        for i, (f, d) in enumerate(((294, .26), (277, .26), (262, .7))):
            t = T(d); q = saw(f * (1 + .012 * np.sin(2 * np.pi * 6 * t) * (i == 2)), d, 1000) * np.minimum(1, t * 30) * np.minimum(1, (d - t) * 12); add(x, q, i * .29)
        return room(x, .3, .7)
    if name == "count": x = np.zeros(int(1.5 * SR)); [add(x, ping(nt(PENTA[min(10, i // 2)], 440), .12, 24), 1.1 * (i / 22) ** 1.5, .55) for i in range(22)]; add(x, ping(1318.5, .5, 7), 1.16, .7); return room(x, .2, .5)
    if name == "fill": x = np.zeros(int(2.6 * SR)); [add(x, ping(262 * 2 ** (i / 10), .16, 18), 2.05 * i / 20, .6) for i in range(20)]; add(x, notes((0, 4, 7), .05, 1046.5, .5, 6), 2.1, .5); return room(x, .25, .5)
    if name == "levelup": return room(notes((0, 4, 7, 12, 16), .065, 523.25, .4, 8), .3, .6)
    if name == "win": x = np.zeros(int(1.6 * SR)); add(x, notes((0, 4, 7, 12), .09, 523.25, .5, 6), 0); [add(x, ping(nt(k, 523.25), .9, 4), .38, .6) for k in (7, 12, 16)]; return room(x, .35, .9)
    if name == "score": x = np.zeros(int(1.4 * SR)); [add(x, ping(nt(k, 392), .9, 4.5), 0, .6) for k in (0, 4, 7, 12)]; add(x, notes((12, 16, 19), .07, 784, .5, 7), .08, .5); return room(x, .3, .8)
    if name == "score_big":
        x = np.zeros(int(2.4 * SR)); t0 = 0
        for f, s, d in (((262, 330, 392), 0, .16), ((262, 330, 392), .2, .1), ((349, 440, 523), .34, .3), ((392, 494, 587), .68, .3), ((523, 659, 784), 1.02, 1.0)):
            t = T(d); q = low(sum(signal.sawtooth(2 * np.pi * k * m * t) for k in f for m in (.998, 1.003)), 2300) * np.minimum(1, t * 60) * np.minimum(1, (d - t) * 9); add(x, np.tanh(q * .35), s, .8)
        [add(x, ping(nt(k, 1046.5), .7, 5), 1.02 + i * .06, .4) for i, k in enumerate((0, 4, 7, 12, 16))]; return room(x, .4, 1.1)
    if name == "drumroll": d = 1.0; x = np.zeros(int(1.15 * SR)); [add(x, band(int(.07 * SR), 300, 5000, seed + i) * np.exp(-T(.07) * 45), i * .036, .2 + .8 * i / 27) for i in range(27)]; return room(x, .2, .4)
    if name == "quake": d = 1.5; t = T(d); return room((band(len(t), 24, 130, seed) + .3 * band(len(t), 130, 700, seed + 1)) * np.sin(np.pi * t / d) ** .7, .3, .8)
    if name == "rubble": x = np.zeros(int(1.3 * SR)); [add(x, knock(u(90, 260), seed + i, .18), abs(r.normal(0, .35)), u(.2, .8)) for i in range(30)]; m = int(.8 * SR); add(x, band(m, 60, 1300, seed) * np.exp(-np.arange(m) / SR * 5), 0, .9); return room(x, .3, .8)
    if name == "fuse": d = .9; t = T(d); return band(len(t), 2200, 7000, seed) * (.6 + .4 * band(len(t), 15, 60, seed + 1)) * np.linspace(.3, 1, len(t))
    if name == "hurt": return room(thump(95, .3) + np.pad(saw(230 - 90 * T(.18) / .18, .18, 1300) * np.hanning(int(.18 * SR)) ** .6, (0, int(.3 * SR) - int(.18 * SR))) * .5, .2, .4)
    if name == "hurt_big": return room(thump(52, .5) * 1.2 + np.pad(low(band(int(.3 * SR), 80, 900, seed), 700) * np.exp(-T(.3) * 9), (0, int(.5 * SR) - int(.3 * SR))), .3, .8)
    if name == "ouch": return room(glide(560, 260, .24, 5) + .3 * np.pad(knock(200, seed, .1), (0, int(.24 * SR) - int(.1 * SR))), .2, .4)
    if name == "thumpfx": return room(thump(64, .45), .15, .4)
    if name == "falling": return room(glide(1500, 260, 1.25, .5, .012), .35, .8)
    if name == "slideup": return room(glide(260, 1700, .75, .4, .008), .35, .8)
    if name == "bonk": return room(ping(310, .35, 12) + .7 * np.pad(knock(180, seed), (0, int(.35 * SR) - int(.15 * SR))), .2, .4)
    if name == "boing": t = T(.55); f = u(170, 230); return room(np.sin(2 * np.pi * np.cumsum(f + 200 * t + 55 * np.sin(2 * np.pi * 16 * t) * np.exp(-t * 4)) / SR) * np.exp(-t * 5.5), .2, .5)
    if name == "spacepad": d = 1.9; t = T(d); return room(sum(np.sin(2 * np.pi * f * t + i) * (.7 + .3 * np.sin(2 * np.pi * (.7 + .2 * i) * t)) for i, f in enumerate((220, 277.2, 329.6, 493.9, 659.3))) * np.sin(np.pi * t / d) ** .8, .6, 1.6)
    if name == "blip2": return room(notes((0, 7), .07, 659.25, .25, 12), .25, .4)
    if name == "blipup": return room(glide(500, 1050, .11) * .8, .25, .4)
    if name == "beep": t = T(.2); return room(np.sin(2 * np.pi * 660 * t) * np.minimum(1, t * 200) * np.minimum(1, (.2 - t) * 25), .25, .5)
    if name == "coin": return room(notes((0, 5), .06, 1175, .4, 9), .25, .5)
    if name == "buzz": t = T(.3); return room(np.sin(2 * np.pi * 98 * t) * (.5 + .5 * np.sin(2 * np.pi * 31 * t)) + .4 * band(len(t), 900, 4000, seed) * (np.random.default_rng(seed).random(len(t)) > .6), .1, .3) * .8
    return None
