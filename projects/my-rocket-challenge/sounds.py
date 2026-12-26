"""Hand-made sounds of the rocket car challenge: engines, turbo, tyres, race lights, rubber duck, pit tools, flags. make(name, seed) -> mono samples."""
import numpy as np
from scipy import signal
SR = 44100
T = lambda d: np.arange(int(d * SR)) / SR


def noise(n, seed): return np.random.default_rng(seed).standard_normal(n)


def band(x, lo, hi, o=2):
    b, a = signal.butter(o, [lo / (SR / 2), min(hi, 21000) / (SR / 2)], "band"); return signal.lfilter(b, a, x)


def low(x, f, o=2):
    b, a = signal.butter(o, f / (SR / 2)); return signal.lfilter(b, a, x)


def high(x, f, o=2):
    b, a = signal.butter(o, f / (SR / 2), "high"); return signal.lfilter(b, a, x)


def sweep(x, f0, f1, q=2.2, blk=256):
    """Band filter that moves from f0 to f1 (Hz) over the sound."""
    out = np.zeros_like(x); zi = None; n = len(x)
    for i in range(0, n, blk):
        f = f0 * (f1 / f0) ** (i / n); b, a = signal.iirpeak(min(.98, f / (SR / 2)), q); zi = signal.lfilter_zi(b, a) * 0 if zi is None else zi; out[i:i + blk], zi = signal.lfilter(b, a, x[i:i + blk], zi=zi)
    return out


def room(x, wet=.25, d=.5, seed=3):
    n = int(d * SR); ir = noise(n, seed) * np.exp(-np.arange(n) / SR * 7 / d); ir = band(ir, 250, 6000, 1); ir /= np.sqrt(np.sum(ir ** 2)); y = np.concatenate([x, np.zeros(n // 2)]); return y + signal.fftconvolve(y, ir)[:len(y)] * wet


def add(*xs):
    n = max(len(x) for x in xs); o = np.zeros(n)
    for x in xs: o[:len(x)] += x
    return o


def at(x, t): return np.concatenate([np.zeros(int(t * SR)), x])


def env(t, a, k): return np.minimum(1, t / a) * np.exp(-t * k)


def tone(f, d, k=8, a=.002, h=(1,)):
    t = T(d); return sum(g * np.sin(2 * np.pi * f * (i + 1) * t) for i, g in enumerate(h)) * env(t, a, k) * np.minimum(1, (d - t) * 200)


def engine(rpm, seed=1, rough=.35):
    """Four-stroke like tone for a curve of firing frequencies."""
    p = 2 * np.pi * np.cumsum(rpm) / SR; r = np.random.default_rng(seed); jitter = low(r.standard_normal(len(rpm)), 60) * .9; p = p + jitter; x = sum(np.sin(p * k + r.uniform(0, 6)) / k ** .8 * g for k, g in ((.5, .8), (1, 1), (1.5, .5), (2, .7), (3, .45), (4, .3), (5.5, .22), (7, .14))); x = np.tanh(x * 1.3); nz = band(r.standard_normal(len(rpm)), 300, 3000) * (.5 + .5 * np.sin(p)) * rough; return low(x + nz, 3400)


def make(name, seed=1):
    r = np.random.default_rng(seed); u = r.uniform
    if name == "rev":                                    # engine goes up twice
        t = T(1.5); f = 58 + 110 * np.clip(np.sin(np.pi * np.minimum(1, t / .55)), 0, 1) ** 1.4 + 190 * np.clip(np.sin(np.pi * np.clip((t - .55) / .95, 0, 1)), 0, 1) ** 1.2; return room(engine(f, seed) * np.minimum(1, t / .04) * np.clip((1.5 - t) / .3, 0, 1), .18)
    if name == "launch":                                 # car shoots away
        t = T(1.7); f = 70 + 260 * (1 - np.exp(-t * 2.4)); g = np.minimum(1, t / .05) * np.exp(-t * 1.5); return engine(f, seed) * g + sweep(noise(len(t), seed), 700, 2600, .8) * .5 * np.exp(-t * 4)
    if name == "pass":                                   # car races past the ear (doppler)
        t = T(1.1); x = (t - .46) * 7; f = 150 * (1 - .24 * np.tanh(x)); g = 1 / (1 + (x * 1.1) ** 2); return engine(f, seed) * g + band(noise(len(t), seed), 400, 5000) * g ** 1.4 * .5
    if name == "boost":                                  # rocket flame
        t = T(1.2); n = noise(len(t), seed); g = np.minimum(1, t / .05) * np.clip((1.2 - t) / .45, 0, 1); return (band(n, 90, 900) * 1.1 + band(n, 900, 5200) * .5 * (.75 + .25 * np.sin(2 * np.pi * 31 * t))) * g + np.sin(2 * np.pi * np.cumsum(50 + 40 * np.exp(-t * 9)) / SR) * np.exp(-t * 5) * .8
    if name == "turbo":                                  # valve: pshhh
        t = T(.6); n = noise(len(t), seed); return band(n, 1800, 9000) * env(t, .015, 7) * (1 + .5 * np.sin(2 * np.pi * 26 * t) * np.exp(-t * 4))
    if name == "skid":
        t = T(.95); f = 980 + 120 * np.sin(2 * np.pi * 5 * t + u(0, 6)) + 70 * low(noise(len(t), seed), 30) * 6 - 160 * t; p = 2 * np.pi * np.cumsum(f) / SR; g = np.minimum(1, t / .05) * np.clip((.95 - t) / .35, 0, 1); return low((np.sin(p) + .5 * np.sin(2.01 * p) + .3 * np.sin(3 * p)) * (.55 + .45 * np.abs(low(noise(len(t), seed + 9), 90)) * 8), 4200) * g * .55 + band(noise(len(t), seed), 700, 4200) * g * .5
    if name == "skid_s": return make("skid", seed)[:int(.42 * SR)] * np.linspace(1, 0, int(.42 * SR)) ** .6
    if name == "gear":                                   # clunk-clunk + short blip
        k = lambda s: band(noise(int(.09 * SR), s), 500, 4200) * np.exp(-T(.09) * 60) + np.sin(2 * np.pi * 150 * T(.09)) * np.exp(-T(.09) * 40) * .9; t = T(.35); return add(k(seed), at(k(seed + 1), .11) * .8, at(engine(130 + 90 * np.exp(-t * 6), seed) * env(t, .01, 9) * .7, .1))
    if name == "lamp": return room(tone(440, .32, 9, .002, (1, .3, .12)), .2)
    if name == "go": return room(tone(880, .85, 3.4, .002, (1, .35, .16)), .25)
    if name == "airhorn":
        t = T(.7); f = [349, 440, 523]; return low(np.tanh(sum(signal.sawtooth(2 * np.pi * q * t * (1 - .03 * np.exp(-t * 30))) for q in f) * .7), 3600) * np.minimum(1, t / .015) * np.clip((.7 - t) / .12, 0, 1)
    if name == "airhorn3": h = make("airhorn", seed); s = h[:int(.16 * SR)] * np.minimum(1, (.16 - T(.16)) * 40); return room(add(s, at(s, .2), at(h, .4)), .2)
    if name == "squeak":                                 # rubber duck: down and up
        t = T(.17); a = np.sin(2 * np.pi * np.cumsum(1150 + 900 * np.sin(np.pi * t / .17) ** 2) / SR + .8 * np.sin(2 * np.pi * 2300 * t)) * np.sin(np.pi * t / .17) ** .6; t2 = T(.13); b = np.sin(2 * np.pi * np.cumsum(1700 - 500 * t2 / .13) / SR + .5 * np.sin(2 * np.pi * 2900 * t2)) * np.sin(np.pi * t2 / .13); return band(add(a, at(b * .75, .2)), 700, 7000)
    if name == "quack":
        t = T(.24); f = 330 - 90 * t / .24 + u(-15, 15); p = 2 * np.pi * np.cumsum(f) / SR; x = signal.sawtooth(p) + .6 * signal.sawtooth(p * 1.01); return (band(x, 800, 1500, 1) * 1.2 + band(x, 2300, 3300, 1) * .8) * np.minimum(1, t / .012) * np.clip((.24 - t) / .09, 0, 1)
    if name == "quack2": return add(make("quack", seed), at(make("quack", seed + 1) * .9, .3))
    if name == "ducks": return sum_at([(make("squeak" if i % 2 else "quack", seed + i) * u(.4, 1), u(0, 1.5)) for i in range(16)])
    if name == "bonk":
        t = T(.4); return np.sin(2 * np.pi * np.cumsum(170 + 260 * np.exp(-t * 38)) / SR) * np.exp(-t * 11) + band(noise(len(t), seed), 300, 2200) * np.exp(-t * 55) * .7 + tone(610, .4, 16) * .25
    if name == "ballhit":
        t = T(.35); return np.sin(2 * np.pi * np.cumsum(95 + 210 * np.exp(-t * 42)) / SR) * np.exp(-t * 13) * 1.1 + band(noise(len(t), seed), 500, 5200) * np.exp(-t * 70) * .7
    if name == "crash":
        t = T(1.3); m = sum(np.sin(2 * np.pi * f * t + u(0, 6)) * np.exp(-t * k) for f, k in ((412, 9), (733, 11), (1291, 14), (2140, 18), (3370, 24))) * .16; return room(low(noise(len(t), seed), 700) * np.exp(-t * 5.5) * 2.2 + band(noise(len(t), seed + 1), 1200, 8000) * np.exp(-t * 16) * .8 + m + np.sin(2 * np.pi * np.cumsum(44 + 90 * np.exp(-t * 16)) / SR) * np.exp(-t * 4.5), .3, .9)
    if name == "goalboom":
        t = T(2.0); return room(np.sin(2 * np.pi * np.cumsum(38 + 120 * np.exp(-t * 9)) / SR) * np.exp(-t * 2.6) * 1.3 + low(noise(len(t), seed), 900) * np.exp(-t * 4) * 1.6 + band(noise(len(t), seed + 1), 2500, 12000) * np.exp(-t * 7) * .35, .35, 1.2)
    if name == "shimmer": return room(sum_at([(tone(1200 * 2 ** (q / 12), .5, 9), i * .045) for i, q in enumerate((0, 3, 7, 10, 12, 15, 19, 24))]), .5, 1.0)
    if name == "flag":                                   # cloth in the wind
        t = T(.7); return band(noise(len(t), seed), 180, 2400) * (np.abs(np.sin(2 * np.pi * 8.5 * t + u(0, 3))) ** 3) * np.clip((.7 - t) / .3, 0, 1) * np.minimum(1, t / .03)
    if name == "bugflag": return add(make("flag", seed) * .8, tone(392, .16, 12, .002, (1, .5, .3)), at(tone(311, .3, 8, .002, (1, .5, .3)), .15))
    if name == "fixflag": return add(make("flag", seed) * .7, tone(523, .14, 12, .002, (1, .3)), at(tone(784, .35, 7, .002, (1, .3)), .12))
    if name == "tag": t = T(.2); return add(sweep(noise(len(t), seed), 900, 5200, 1.6) * np.sin(np.pi * t / .2) ** 1.5, at(tone(1320, .06, 50) * .3, .1))
    if name == "slam": t = T(.5); return add(sweep(noise(len(t), seed), 300, 3200, 1.0) * np.minimum(1, t / .2) ** 2 * (t < .2) * .9, at(np.sin(2 * np.pi * np.cumsum(55 + 120 * np.exp(-T(.3) * 30)) / SR) * np.exp(-T(.3) * 12), .2))
    if name == "whoosh": t = T(.42); return sweep(noise(len(t), seed), 380, 3000, .8) * np.sin(np.pi * (t / .42) ** .7) ** 2
    if name == "whoosh_s": t = T(.22); return sweep(noise(len(t), seed), 600, 4200, .9) * np.sin(np.pi * t / .22) ** 2
    if name == "whoosh_dn": t = T(.5); return sweep(noise(len(t), seed), 3600, 260, .8) * np.sin(np.pi * (t / .5) ** 1.3) ** 2
    if name == "tunnel": t = T(1.0); return sweep(noise(len(t), seed), 200, 5200, .7) * (t / 1.0) ** 2 * np.clip((1.0 - t) / .08, 0, 1) + np.sin(2 * np.pi * np.cumsum(70 + 500 * (t / 1.0) ** 3) / SR) * (t / 1.0) ** 2 * .3 * np.clip((1.0 - t) / .08, 0, 1)
    if name == "door": t = T(.6); m = band(noise(len(t), seed), 200, 2600) * (signal.square(2 * np.pi * 38 * t) > 0) * np.clip((.24 - t) / .05, 0, 1) * .6; return room(add(m, at(low(noise(int(.35 * SR), seed), 500) * np.exp(-T(.35) * 13) * 2.4 + tone(140, .35, 14) + tone(523, .35, 18) * .2, .22)), .3)
    if name == "shatter": return sum_at([(tone(u(1800, 6500), .25, u(14, 34)) * u(.2, .8), u(0, .28) ** 1.4) for _ in range(34)] + [(band(noise(int(.25 * SR), seed), 2500, 12000) * np.exp(-T(.25) * 26), 0)])
    if name == "wrench":                                 # pit stop tool: brrrt
        t = T(.45); return low(signal.square(2 * np.pi * 47 * t) * .5 + signal.sawtooth(2 * np.pi * 233 * t) * .4 + band(noise(len(t), seed), 900, 6000) * (.5 + .5 * signal.square(2 * np.pi * 47 * t)) * .7, 5200) * np.minimum(1, t / .01) * np.clip((.45 - t) / .06, 0, 1)
    if name == "shutter": k = lambda s, f: band(noise(int(.03 * SR), s), f, f * 3) * np.exp(-T(.03) * 160); return add(k(seed, 1800), at(k(seed + 1, 2600), .055))
    if name == "led": return tone(1960, .05, 40, .001, (1, .2))
    if name == "ledtick": return tone(1480, .035, 70, .001, (1, .15))
    if name == "alarm": b = tone(987, .12, 6, .003, (1, .4, .2)); return sum_at([(b, i * .19) for i in range(4)])
    if name == "buzzer":
        t = T(1.1); return low(np.tanh((signal.sawtooth(2 * np.pi * 196 * t) + signal.sawtooth(2 * np.pi * 198.5 * t) + signal.square(2 * np.pi * 98 * t)) * .8), 2600) * np.minimum(1, t / .01) * np.clip((1.1 - t) / .1, 0, 1)
    if name == "fuel":                                   # boost meter fills up
        t = T(.7); f = 260 * 2 ** (t / .7 * 1.6); return (np.sin(2 * np.pi * np.cumsum(f) / SR) + .3 * np.sin(4 * np.pi * np.cumsum(f) / SR)) * (.6 + .4 * signal.square(2 * np.pi * 22 * t)) * np.minimum(1, t / .02) * np.clip((.7 - t) / .06, 0, 1) * .6
    if name == "full": return room(add(tone(659, .3, 8, .002, (1, .3)), at(tone(880, .3, 8, .002, (1, .3)), .09), at(tone(1319, .6, 5, .002, (1, .3)), .18)), .3)
    if name == "needle":                                 # speedometer goes up with an engine
        t = T(1.25); f = 60 + 230 * (t / 1.25) ** 1.2; return engine(f, seed, .2) * np.minimum(1, t / .05) * np.clip((1.25 - t) / .12, 0, 1)
    if name == "score": return room(add(tone(523, .5, 6, .002, (1, .4, .2)), tone(659, .5, 6, .002, (1, .4)), tone(784, .6, 5, .002, (1, .4)), np.sin(2 * np.pi * 70 * T(.4)) * np.exp(-T(.4) * 10)), .3)
    if name == "scorebig": return room(sum_at([(tone(f, .9, 3.6, .002, (1, .4, .2)), i * .07) for i, f in enumerate((523, 659, 784, 1047, 1319))] + [(np.sin(2 * np.pi * np.cumsum(45 + 80 * np.exp(-T(.8) * 12)) / SR) * np.exp(-T(.8) * 5) * 1.4, .28)]), .4, 1.2)
    if name == "sad": return room(sum_at([(tone(f, .42 if i < 3 else .9, 3.5, .02, (1, .5, .3, .2)) * .8, i * .36) for i, f in enumerate((392, 370, 349, 311))]), .25)
    if name == "blip": return tone(1175, .09, 26, .002, (1, .3))
    if name == "pop": t = T(.12); return np.sin(2 * np.pi * np.cumsum(420 + 900 * t / .12) / SR) * np.exp(-t * 26)
    if name == "render":                                 # Blender paints tiles: soft digital sparkle
        return sum_at([(tone(u(1400, 4200), .05, 60, .001) * u(.2, .7), i * .035 + u(0, .02)) for i in range(26)])
    if name == "build": return sum_at([(tone(330 * 2 ** (q / 12), .16, 18, .002, (1, .4, .2)) + band(noise(int(.16 * SR), seed + i), 900, 3800) * np.exp(-T(.16) * 60) * .5, i * .1) for i, q in enumerate((0, 3, 7, 12, 15, 19))])
    if name == "wallrun": t = T(1.3); return engine(170 + 60 * np.sin(np.pi * t / 1.3), seed) * np.sin(np.pi * t / 1.3) + band(noise(len(t), seed), 500, 3600) * np.sin(np.pi * t / 1.3) ** 2 * .6
    if name == "weed": t = T(1.2); return band(noise(len(t), seed), 900, 6000) * (np.clip(np.sin(2 * np.pi * 3.4 * t), 0, 1) ** 3) * np.clip((1.2 - t) / .3, 0, 1)
    if name == "magnet": t = T(.5); return add(tone(196, .5, 8, .002, (1, .6, .4, .3)), tone(1245, .5, 10) * .4, make("bonk", seed) * .4)
    if name == "sub": t = T(1.4); return np.sin(2 * np.pi * np.cumsum(34 + 40 * np.exp(-t * 5)) / SR) * np.exp(-t * 3) * np.minimum(1, t / .01)
    if name == "riser": t = T(2.6); g = (t / 2.6) ** 2.2; return sweep(noise(len(t), seed), 250, 7000, .8) * g + sum(signal.sawtooth(2 * np.pi * np.cumsum(f * 2 ** (t / 2.6)) / SR) for f in (174.6, 207.7, 261.6)) * .09 * g
    if name == "crowd":                                  # far crowd that swells
        t = T(3.0); g = np.minimum(1, t / .35) * np.clip((3.0 - t) / 1.6, 0, 1); n = noise(len(t), seed); w = 1 + .25 * low(noise(len(t), seed + 1), 6) * 12; return (band(n, 350, 1500) + band(n, 1500, 3600) * .45) * g * np.clip(w, .4, 1.8)
    if name == "ooh": t = T(1.5); f = 235 - 50 * t; x = sum(signal.sawtooth(2 * np.pi * np.cumsum(f * (1 + r.uniform(-.09, .09)) * (1 + .01 * np.sin(2 * np.pi * r.uniform(4, 6) * t))) / SR + r.uniform(0, 6)) for _ in range(16)); return (band(x, 300, 520, 1) + band(x, 700, 950, 1) * .5) * np.minimum(1, t / .12) * np.clip((1.5 - t) / .7, 0, 1)
    if name == "radio": t = T(.16); return band(noise(len(t), seed), 1100, 3600) * np.minimum(1, t / .005) * np.clip((.16 - t) / .03, 0, 1) * .8 + tone(1720, .16, 10) * .3
    if name == "typing": return sum_at([((band(noise(int(.035 * SR), seed * 50 + i), 1300 + u(-300, 600), 5200) * np.exp(-T(.035) * 130) + tone(u(180, 260), .035, 90) * .5) * u(.45, 1), i * .072 + u(-.014, .014) + .02) for i in range(14)])
    if name == "enter": return add(band(noise(int(.06 * SR), seed), 700, 3400) * np.exp(-T(.06) * 70), tone(150, .08, 45) * .8, at(tone(1047, .18, 14, .002, (1, .3)) * .35, .03))
    if name == "honk":                                   # funny little car horn: beep-beeeep
        k = lambda d: low(sum(signal.sawtooth(2 * np.pi * f * T(d)) for f in (415, 523)), 2400) * np.minimum(1, T(d) / .008) * np.clip((d - T(d)) / .03, 0, 1); return room(add(k(.10), at(k(.26), .15)), .15)
    if name == "horn1": h = make("airhorn", seed); return room(h * .9, .25)
    if name == "engineloop":                             # car standing next to you, waiting to go
        t = T(2.6); return engine(78 + 10 * np.sin(2 * np.pi * .8 * t) + 60 * np.exp(-((t - 1.2) / .22) ** 2), seed, .3) * np.minimum(1, t / .2) * np.clip((2.6 - t) / .7, 0, 1)
    if name == "button": t = T(.3); return add(band(noise(int(.05 * SR), seed), 700, 4200) * np.exp(-T(.05) * 90) * 1.1, np.sin(2 * np.pi * np.cumsum(90 + 120 * np.exp(-t * 60)) / SR) * np.exp(-t * 16), at(tone(740, .1, 18, .002, (1, .3)) * .5, .05), at(tone(1109, .24, 10, .002, (1, .3)) * .5, .13))
    if name == "thunder":
        t = T(2.6); n = noise(len(t), seed); g = sum(a * np.exp(-np.clip(t - q, 0, None) * k) * (t >= q) for q, a, k in ((0, 1, 5), (.22, .7, 3.2), (.6, .55, 2.2), (1.05, .4, 2.4))); return room(low(n, 210, 3) * g * 4 + band(noise(len(t), seed + 1), 900, 7000) * np.exp(-t * 22) * .8, .35, 1.4)
    if name == "disco":                                  # four funky stabs and a sparkle
        q = lambda c, d: sum(signal.sawtooth(2 * np.pi * 440 * 2 ** ((m - 69) / 12) * T(d)) for m in c); z = lambda c, d: low(q(c, d), 3000) * np.minimum(1, T(d) / .004) * np.exp(-T(d) * 9) * .3; return room(sum_at([(z((65, 68, 72, 75), .3), 0), (z((65, 68, 72, 75), .16), .26), (z((68, 72, 75, 79), .3), .39), (z((70, 73, 77, 80), .5), .65)] + [(tone(1400 * 2 ** (i / 6), .2, 16) * .22, .66 + i * .05) for i in range(8)]), .3)
    if name == "powerdown":                              # everything goes off
        t = T(1.5); f = 38 + 520 * np.exp(-t * 2.6); p = 2 * np.pi * np.cumsum(f) / SR; return low(signal.sawtooth(p) + .6 * signal.square(p * .5), 1500) * np.minimum(1, t / .01) * np.clip((1.5 - t) / .5, 0, 1) * .8 + np.sin(2 * np.pi * 46 * t) * np.exp(-t * 3)
    if name == "grow":                                   # something gets very big
        t = T(1.1); f = 55 * 2 ** (t / 1.1 * 2.1) * (1 + .04 * np.sin(2 * np.pi * 13 * t)); p = 2 * np.pi * np.cumsum(f) / SR; return low(signal.sawtooth(p) + .7 * signal.sawtooth(p * 1.5), 1900) * (.2 + .8 * t / 1.1) * np.minimum(1, t / .03) * np.clip((1.1 - t) / .06, 0, 1)
    if name == "braam":                                  # low brass wall
        t = T(2.2); x = sum(signal.sawtooth(2 * np.pi * f * (1 + e) * t + i) for i, (f, e) in enumerate(((43.7, 0), (43.7, .006), (87.3, -.004), (131, .003), (174.6, -.005)))); return room(np.tanh(low(x, 900) * .8) * np.minimum(1, t / .03) * np.exp(-t * 1.5), .3, 1.4)
    if name == "deepsqueak": q = make("squeak", seed); n = int(len(q) * 3.1); return room(np.interp(np.linspace(0, len(q) - 1, n), np.arange(len(q)), q), .35, 1.0)      # rubber duck as big as a house
    if name == "heart": k = lambda g: np.sin(2 * np.pi * np.cumsum(42 + 46 * np.exp(-T(.22) * 30)) / SR) * np.exp(-T(.22) * 14) * g; return sum_at([(k(1), 0), (k(.7), .2), (k(1), .78), (k(.7), .98)])
    if name == "scratch":                                # needle off the record
        t = T(.42); f = 520 + 900 * np.abs(np.sin(2 * np.pi * 3.1 * t ** .8)); p = 2 * np.pi * np.cumsum(f) / SR; return (band(noise(len(t), seed), 700, 5200) * .7 + signal.sawtooth(p) * .35) * np.abs(np.sin(2 * np.pi * 3.1 * t ** .8)) * np.clip((.42 - t) / .05, 0, 1)
    raise KeyError(name)


def sum_at(xs):
    n = max(int(t * SR) + len(x) for x, t in xs); o = np.zeros(n)
    for x, t in xs: i = int(t * SR); o[i:i + len(x)] += x
    return o


if __name__ == "__main__":
    import re, sys, time
    names = sorted(set(re.findall(r'name == "(\w+)"', open(__file__).read()))); t0 = time.time()
    for n in names:
        x = make(n, 2); assert np.isfinite(x).all(), n; pk = np.abs(x).max(); f, P = signal.welch(x, SR, nperseg=min(1024, len(x))); c = (f * P).sum() / P.sum(); print(f"{n:10s} {len(x) / SR:4.2f}s peak {pk:5.2f} middle {c:5.0f} Hz")
    print(f"{len(names)} sounds in {time.time() - t0:.1f} s")
