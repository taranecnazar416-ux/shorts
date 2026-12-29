"""Hand-made cartoon sounds for the worst game: bonks, butter, forks, tape, paper, frying pan. make(name, seed) -> mono samples."""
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



def gliss(f0, f1, d, k=4, p=1.0, h=(1, .3)):
    """Sliding tone."""
    t = T(d); f = f0 * (f1 / f0) ** ((t / d) ** p); q = 2 * np.pi * np.cumsum(f) / SR; return sum(g * np.sin((i + 1) * q) for i, g in enumerate(h)) * np.minimum(1, t * 300) * np.exp(-t * k) * np.minimum(1, (d - t) * 80)


def seq(xs): return add(*[at(x, t) for t, x in xs])


def horn(f, d, k=1.2):
    t = T(d); p = 2 * np.pi * f * t * 1.0; return np.tanh(sum(np.sin(i * p) / i ** .9 for i in range(1, 9))) * np.minimum(1, t * 50) * np.exp(-t * k) * np.minimum(1, (d - t) * 25)


def hit(f=90, d=.4, k=11, nz=.4, seed=1):
    t = T(d); return np.sin(2 * np.pi * np.cumsum(f * (1 + 1.6 * np.exp(-t * 36))) / SR) * np.exp(-t * k) + nz * low(noise(len(t), seed), 1600) * np.exp(-t * 30)


def bell(f, d=.9, k=5): return tone(f, d, k, .002, (1, .35, .18, .06)) + .25 * tone(f * 2.76, d, k * 2)


def metal(d=1.0, seed=1, f=(520, 830, 1290, 1870, 2610, 3480), k=6):
    r = np.random.default_rng(seed); t = T(d); return sum(np.sin(2 * np.pi * q * r.uniform(.98, 1.02) * t) * np.exp(-t * k * (1 + i * .35)) / (1 + i * .4) for i, q in enumerate(f)) + .4 * high(noise(len(t), seed), 3000) * np.exp(-t * 60)


def boingy(f0, d=.6, dep=.35):
    t = T(d); f = f0 * (1 + 1.1 * t / d) * (1 + dep * np.sin(2 * np.pi * 13 * t) * np.exp(-t * 4)); return np.sin(2 * np.pi * np.cumsum(f) / SR + 1.2 * np.sin(2 * np.pi * np.cumsum(f * 2) / SR) * np.exp(-t * 7)) * np.exp(-t * 5) * np.minimum(1, t * 300)


def make(name, seed=1):
    r = np.random.default_rng(seed); j = r.uniform(.95, 1.05); n = lambda d: noise(int(d * SR), seed)
    if name == "pop": return gliss(320 * j, 980 * j, .12, 14, .6)
    if name == "bigpop": return add(gliss(170, 760, .24, 8, .5), at(high(n(.3), 2500) * np.exp(-T(.3) * 14) * .5, .05), hit(70, .5, 7, .3))
    if name == "tick": return tone(1350 * j, .07, 60) + .4 * high(n(.07), 3000) * np.exp(-T(.07) * 90)
    if name == "tick2": return seq([(0, tone(740 * j, .1, 34)), (0, high(n(.1), 2400) * np.exp(-T(.1) * 60) * .5)])
    if name == "count3": return add(tone(523, .4, 8, h=(1, .4, .2)), hit(120, .3, 14, .5))
    if name == "paper": x = n(.26); return add(band(x, 1400, 9000) * (np.sin(np.pi * np.minimum(1, T(.26) / .22)) ** 2) * (.6 + .4 * np.sin(2 * np.pi * 38 * T(.26) + seed)), at(hit(150, .1, 40, .6) * .5, .14))
    if name == "tear": t = T(.34); return high(n(.34), 1500) * (np.abs(np.sin(2 * np.pi * np.cumsum(60 + 300 * t) / SR)) ** 3) * np.minimum(1, t * 60) * np.exp(-t * 3)
    if name == "tape": t = T(.62); return add(band(n(.62), 900, 6500) * (.35 + .65 * (np.sin(2 * np.pi * np.cumsum(70 + 160 * t) / SR) > .2)) * np.minimum(1, t * 30) * np.exp(-t * 1.5), at(gliss(500, 1400, .1, 10), .5) * .6)
    if name == "page": t = T(.55); return add(sweep(n(.55), 700, 4200, .8) * np.sin(np.pi * t / .55) ** 1.4, at(hit(110, .16, 24, .5) * .4, .42))
    if name == "stamp": return add(hit(78, .32, 15, .9, seed), at(tone(210, .12, 30), .01) * .5)
    if name == "pen": t = T(.36); return band(n(.36), 1800, 6000) * (.4 + .6 * np.abs(np.sin(2 * np.pi * 9 * t))) * np.minimum(1, t * 40) * np.minimum(1, (.36 - t) * 30)
    if name == "erase": return seq([(0, band(n(.05), 1500, 5000) * np.exp(-T(.05) * 50)), (.03, tone(260, .1, 26)), (.10, gliss(700, 300, .12, 10) * .6)])
    if name == "zip": return gliss(260, 1500, .34, 2, 1) * .6 + sweep(n(.34), 800, 5000, 2) * .5
    if name == "ding": return add(bell(1318 * j, .9, 5), at(bell(1760 * j, 1.0, 5), .08))
    if name == "coin": return add(tone(988, .1, 12, h=(1, .5, .25)), at(tone(1319, .5, 7, h=(1, .5, .25)), .07))
    if name == "coins": return seq([(i * .075, make("coin", seed + i) * (.9 - .06 * i)) for i in range(7)])
    if name == "count": return seq([(1.05 * (i / 16) ** .8, tone(500 * 2 ** (i / 14), .07, 40, h=(1, .4)) * .8) for i in range(17)])
    if name == "tada": return room(add(horn(392, .14, 3), at(horn(523, .75, 2) + horn(659, .75, 2) + horn(784, .75, 2), .16)), .25, .6)
    if name == "sad": return add(horn(311, .28, 1.5), at(horn(277, .28, 1.5), .3), at(gliss(233, 196, .6, 2, 1, (1, .7, .5, .35, .2)), .6))
    if name == "fail": return seq([(i * .24, horn(f, .24 if i < 3 else .8, 1.4) * (1 + (.0 if i < 3 else 0))) for i, f in enumerate((349, 330, 311, 293))])
    if name == "tuba": return add(horn(87, .22, 3), at(horn(65, .5, 3), .24))
    if name == "gameover": return seq([(i * .15, np.sign(np.sin(2 * np.pi * f * T(.15 if i < 3 else .6))) * np.exp(-T(.15 if i < 3 else .6) * 4)) for i, f in enumerate((392, 330, 262, 196))])
    if name == "wrong": return low(np.sign(np.sin(2 * np.pi * 146 * T(.3))) + np.sign(np.sin(2 * np.pi * 155 * T(.3))), 1500) * np.exp(-T(.3) * 5)
    if name == "error": return low(seq([(0, make("wrong", seed)[:5000]), (.16, make("wrong", seed))]), 1800)
    if name == "ad": return seq([(0, bell(1200, .3, 9)), (.14, bell(900, .3, 9)), (.28, bell(1500, .5, 7))])
    if name == "key": return add(high(n(.05), 2200) * np.exp(-T(.05) * 110), tone(190, .08, 50), at(high(n(.04), 2600) * np.exp(-T(.04) * 130) * .6, .09))
    if name == "walkback": return seq([(i * .2, gliss(200, 130, .12, 14) + .3 * low(n(.12), 900) * np.exp(-T(.12) * 40)) for i in range(7)])
    if name == "steps": return seq([(i * .165, (hit(130 + 25 * (i % 2), .1, 38, .7, seed + i)) * .9) for i in range(8)])
    if name == "tinyjump": return gliss(600, 760, .07, 18) * .8
    if name == "jump": return gliss(260 * j, 820 * j, .24, 7, .8) + .2 * sweep(n(.24), 500, 2600, 1) * np.exp(-T(.24) * 8)
    if name == "jump2": return gliss(420 * j, 1240 * j, .24, 7, .8)
    if name == "boing": return boingy(170 * j, .7)
    if name in ("bonk1", "bonk2", "bonk3", "bonk4"): k = int(name[-1]) - 1; f = 1.19 ** k; return add(hit(150, .28, 14, .8, seed), boingy(280 * f, .34, .2) * .7, at(make("coin", 1) * .5, .12))
    if name == "softbonk": return add(hit(130, .25, 16, .5), at(boingy(240, .3) * .5, .02))
    if name == "bonkbig": return room(add(hit(105, .5, 8, 1.1, seed) * 1.2, boingy(230, .45, .25) * .7, at(metal(.5, seed, (900, 1500, 2300), 10) * .4, .02), high(n(.3), 2200) * np.exp(-T(.3) * 18) * .5), .2, .4)
    if name == "dull": return low(hit(100, .12, 40, .3), 500)
    if name == "slowhit": return add(gliss(90, 45, 1.1, 3, 1, (1, .4)), low(n(1.0), 700) * np.exp(-T(1.0) * 5))
    if name == "slowmo": t = T(.8); return gliss(300, 70, .8, 1.6, .7, (1, .5, .3)) * .8 + sweep(n(.8), 1800, 200, .8) * np.sin(np.pi * t / .8) * .7
    if name == "clang": return room(metal(1.1, seed, k=4.5), .25, .7)
    if name == "clink": return seq([(i * .13, metal(.3, seed + i, (1500, 2400, 3700), 13) * (.9 - .1 * i)) for i in range(4)])
    if name == "plate": t = T(1.1); return seq([(0, metal(.3, 1, k=14)), *[(.09 + .10 * i * (1 - i * .035), metal(.12, 2 + i, (700, 1130, 1720), 26) * (.8 - .06 * i)) for i in range(11)]])
    if name == "squeak": return seq([(0, gliss(900, 1500, .1, 5, 1, (1, .5, .3))), (.12, gliss(1300, 800, .12, 6, 1, (1, .5, .3)))])
    if name == "cry": return seq([(i * .33, gliss(880 - 60 * i, 560 - 40 * i, .3, 3, 1.4, (1, .4, .3)) * (1 + .4 * np.sin(2 * np.pi * 8 * T(.3)))) for i in range(3)])
    if name == "snore": t = T(1.1); return add(low(n(.62), 420) * (.45 + .55 * np.abs(np.sin(2 * np.pi * 17 * T(.62)))) * np.sin(np.pi * T(.62) / .62) * 3, at(gliss(500, 900, .42, 2, 1) * np.sin(np.pi * T(.42) / .42) * .4, .62))
    if name == "meow": t = T(.55); f = 520 + 380 * np.sin(np.pi * np.minimum(1, t / .5)) ** 1.3; p = 2 * np.pi * np.cumsum(f) / SR; return band(sum(np.sin(k * p) / k for k in range(1, 9)), 600, 3600) * np.sin(np.pi * np.minimum(1, t / .55)) ** .7
    if name == "bird" or name == "birds": return seq([(i * .17 + (.35 if i > 2 else 0), gliss(2500 * r.uniform(.9, 1.2), 3700 * r.uniform(.8, 1.1), .09, 6, 1) * np.sin(np.pi * T(.09) / .09)) for i in range(3 if name == "bird" else 7)])
    if name == "muffled": return low(seq([(0, hit(60, .5, 5, .6)), (.35, hit(55, .5, 5, .5))]), 240)
    if name == "sizzle": t = T(1.3); return high(n(1.3), 3200) * (.35 + .65 * (np.abs(low(noise(len(t), seed + 9), 60)) / .05).clip(0, 1)) * np.minimum(1, t * 14) * np.exp(-t * 1.7)
    if name == "motor": t = T(.8); return low(signal.sawtooth(2 * np.pi * np.cumsum(70 + 60 * np.minimum(1, t * 2)) / SR), 900) * np.sin(np.pi * t / .8) ** .5
    if name == "rope": return seq([(0, gliss(180, 420, .2, 4, 1, (1, .6, .4))), (.2, hit(200, .14, 25, .8))])
    if name == "magic": return room(seq([(i * .055, bell(f * 2, .5, 8) * .7) for i, f in enumerate((523, 659, 784, 988, 1175, 1319))]), .35, .8)
    if name == "wow": return room(add(*[tone(f, 2.2, 1.6, .25, (1, .3, .1)) for f in (262, 330, 392, 523, 659)], at(make("magic", 2) * .5, .05)), .4, 1.2)
    if name == "slider": t = T(2.2); return add(sweep(n(2.2), 300, 3600, 1.4) * np.sin(np.pi * t / 2.2) * .7, gliss(220, 660, 2.2, .3, 1, (1, .3)) * np.sin(np.pi * t / 2.2) * .5)
    if name == "sunmove": t = T(3.2); return gliss(700, 260, 3.2, .3, 1, (1, .2)) * np.sin(np.pi * t / 3.2) * (1 + .2 * np.sin(2 * np.pi * 5 * t))
    if name == "whoosh" or name == "swoosh": d = .5 if name == "whoosh" else .3; t = T(d); return sweep(n(d), 380 * j, 2600 * j, .9) * np.sin(np.pi * t / d) ** 1.6
    if name == "glide": t = T(2.0); return sweep(n(2.0), 900, 500, .7) * np.minimum(1, t * 4) * np.minimum(1, (2.0 - t) * 2) * (.7 + .3 * np.sin(2 * np.pi * 3 * t))
    if name == "splash": t = T(1.2); return add(band(n(1.2), 400, 5000) * np.minimum(1, t * 12) * np.exp(-t * 3), seq([(.1 + i * .09, gliss(500 + 200 * r.random(), 1100, .06, 12) * .3) for i in range(6)]))
    if name == "popping": return seq([(r.uniform(0, 1.5), gliss(260 * q, 820 * q, .1, 14, .6) * r.uniform(.3, .9)) for q in r.uniform(.7, 1.9, 24)])
    if name == "pepper": return seq([(i * .22, band(n(.17), 1200, 5000) * (np.abs(np.sin(2 * np.pi * 24 * T(.17)))) * np.sin(np.pi * T(.17) / .17)) for i in range(4)])
    if name == "salt": t = T(.9); return high(n(.9), 5200) * (.5 + .5 * np.sin(2 * np.pi * 5.6 * t)) ** 2 * np.minimum(1, (.9 - t) * 8)
    if name == "bigbutton": return room(add(hit(70, .5, 8, 1.0), at(high(n(.06), 1800) * np.exp(-T(.06) * 90), .0), at(bell(880, .8, 5) * .4, .1)), .2)
    if name == "powerdown": return gliss(520, 60, .9, 1.4, .8, (1, .6, .4, .2))
    if name == "drum": return seq([(i * .062, hit(170, .12, 30, 1.1, seed + i) * (.35 + .05 * i)) for i in range(11)])
    if name == "gong": return room(metal(2.0, 3, (130, 212, 330, 470, 690, 1020), 2.0), .3, 1.0)
    if name == "falling" or name == "falling_s": d = 1.35 if name == "falling" else .75; return gliss(1500, 320, d, .3, 1.1, (1, .15)) * (1 + .15 * np.sin(2 * np.pi * 9 * T(d)))
    if name == "bigslam": return room(add(hit(52, .9, 5, 1.3, seed) * 1.3, metal(.9, seed, (180, 290, 430, 610), 6) * .5, low(n(.6), 900) * np.exp(-T(.6) * 8)), .2, .6)
    if name == "slam": return add(hit(65, .5, 8, 1.2), make("paper", 2) * .4)
    if name == "roar": t = T(1.0); f = 92 * (1 + .25 * np.sin(np.pi * t)) * (1 + .05 * np.sin(2 * np.pi * 27 * t)); p = 2 * np.pi * np.cumsum(f) / SR; return band(np.tanh(sum(np.sin(k * p) / k ** .7 for k in range(1, 12)) + .8 * n(1.0)[:len(t)]), 120, 2200) * np.sin(np.pi * np.minimum(1, t / 1.0)) ** .6
    if name == "bosshit": return room(add(hit(88, .5, 8, 1.2, seed), metal(.8, seed, k=6) * .55, boingy(200, .5) * .5), .2)
    if name == "dizzy": return seq([(i * .16, gliss(1100 if i % 2 else 900, 1000 if i % 2 else 1020, .15, 3, 1) * .7) for i in range(8)])
    if name == "bigboom": return room(add(hit(42, 1.5, 3, 1.5) * 1.4, low(n(1.4), 1800) * np.exp(-T(1.4) * 4), at(high(n(.8), 3000) * np.exp(-T(.8) * 6) * .4, .05)), .3, 1.0)
    if name == "land": return hit(110, .25, 16, .8)
    if name[:4] == "star" and name[4:].isdigit(): f = (523, 587, 659, 784, 1047)[int(name[4]) - 1]; return room(add(bell(f, .9, 5), hit(140, .2, 20, .4) * .5), .2)
    if name == "roll": t = T(.75); return add(low(n(.75), 260) * (.5 + .5 * np.sin(2 * np.pi * 7 * t)) * np.sin(np.pi * t / .75) * 4, at(boingy(150, .5) * .35, .1))
    if name == "squish": t = T(.7); return add(low(n(.7), 900) * (.4 + .6 * np.abs(np.sin(2 * np.pi * np.cumsum(9 + 30 * t) / SR))) * np.sin(np.pi * t / .7) * 1.4, gliss(130, 420, .6, 2, 1.5, (1, .5, .3)) * .5)
    if name == "iris": return add(gliss(900, 200, .3, 2, 1), at(gliss(240, 1000, .3, 2, 1), .32))
    if name == "forkpull": return add(at(metal(.6, 2, k=8), .16), at(sweep(n(.4), 500, 2400, 1) * np.sin(np.pi * T(.4) / .4), .26))
    if name == "starfly": return add(make("magic", 1) * .7, make("whoosh", 2) * .8)
    if name == "cape": t = T(.65); return band(n(.65), 250, 2600) * np.abs(np.sin(2 * np.pi * 6 * t)) ** .6 * np.sin(np.pi * t / .65) * 1.3
    if name == "panflip": return add(make("whoosh", 1), at(metal(1.0, 4, (230, 370, 590, 880), 5) * .8, .5))
    if name == "drop": return room(add(hit(46, 1.2, 3.5, 1.2) * 1.3, *[tone(f, 1.6, 2.2, .01, (1, .5, .3)) * .3 for f in (262, 330, 392, 523)]), .35, 1.0)
    raise KeyError(name)
