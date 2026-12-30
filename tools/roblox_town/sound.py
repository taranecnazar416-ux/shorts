"""Original sound: SFX + beat, all synthesized here (copyright-free), mixed under the voice.
Usage: python sound.py AUDIODIR [--music FILE.wav]  (reads timing.json + voice.wav, writes mix.wav)
Effects follow the picture (timing_ref.json if the voice was replaced after rendering). --music replaces the synthesized beat."""
import json, os, sys
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
SR = 48000; rng = np.random.default_rng(7)
d = sys.argv[1]; TM = json.load(open(f"{d}/timing_ref.json" if os.path.exists(f"{d}/timing_ref.json") else f"{d}/timing.json")); LN = {l["id"]: l for l in TM["lines"]}; W = lambda l, i: LN[l]["words"][i][0]
vo, _ = sf.read(f"{d}/voice.wav", dtype="float32"); N = len(vo); fx = np.zeros((N + SR * 4, 2), np.float32); mus = np.zeros((N + SR * 4, 2), np.float32)
T = lambda s: np.arange(int(s * SR)) / SR
def filt(x, kind, f): return sosfilt(butter(2, f, kind, fs=SR, output="sos"), x)
noise = lambda s: rng.uniform(-1, 1, int(s * SR))
def put(x, t, g=1., pan=0., buf=None):
    buf = fx if buf is None else buf; i = int(max(0, t) * SR); x = x[:len(buf) - i] * g; buf[i:i + len(x), 0] += x * min(1, 1 - pan); buf[i:i + len(x), 1] += x * min(1, 1 + pan)
def boom(s=1.8):
    t = T(s); sub = np.sin(2 * np.pi * np.cumsum(32 + 75 * np.exp(-t * 9)) / SR) * np.exp(-t * 2.6); n = filt(noise(s), "low", 1400) * np.exp(-t * 4.5) * 1.6; c = filt(noise(s), "high", 1800) * np.exp(-t * 16) * .8
    return np.tanh(2.1 * (sub + n + c)) * .8
def whoosh(s=.8, up=True):
    t = T(s); u = t / s; n = noise(s); lo, hi = filt(n, "band", [200, 900]), filt(n, "band", [900, 5000]); e = (u ** 2.4 if up else (1 - u) ** 2) * np.minimum(1, (s - t) / .03)
    return (lo * (1 - u) + hi * u) * e * 1.6
def falling(s=1.):                                # cartoon bomb whistle
    t = T(s); f = 1900 * (.38 ** (t / s)); return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.minimum(1, t / .05) * np.minimum(1, (s - t) / .02) * .5
def crackle(s):
    n = filt(noise(s), "band", [150, 900]) * .25; k = np.zeros(int(s * SR))
    for _ in range(int(s * 26)): i = rng.integers(0, len(k) - 900); k[i:i + 800] += rng.uniform(-1, 1, 800) * np.exp(-np.arange(800) / rng.uniform(40, 220)) * rng.uniform(.2, .9)
    e = np.minimum(1, np.minimum(T(s) / .1, (s - T(s)) / .1)); return (n + filt(k, "high", 700) * .8) * e
def pop(f=520, s=.13): t = T(s); return np.sin(2 * np.pi * np.cumsum(f * (1 + 1.4 * t / s)) / SR) * np.exp(-t * 26)
def bell(f, s=1., a=5): t = T(s); return sum(np.sin(2 * np.pi * f * m * t) * g * np.exp(-t * a * m ** .5) for m, g in ((1, 1), (2, .45), (3.01, .25), (4.2, .12))) * .5
def click(): t = T(.09); return (filt(noise(.09), "band", [900, 5000]) * np.exp(-t * 90) + np.sin(2 * np.pi * 170 * t) * np.exp(-t * 45)) * .9
def clang(): t = T(.9); return sum(np.sin(2 * np.pi * f * t) * np.exp(-t * a) for f, a in ((310, 7), (843, 9), (1392, 12), (2210, 15), (3177, 20))) * .28
def rocket(s): t = T(s); u = t / s; return np.tanh((filt(noise(s), "low", 420) * 2.4 + filt(noise(s), "band", [500, 2600]) * u * .8) * np.minimum(1, t / .15) * np.minimum(1, (s - t) / .25) * 1.6) * .7
def slide(a, b, s): t = T(s); return np.sin(2 * np.pi * np.cumsum(a * (b / a) ** (t / s)) / SR) * np.minimum(1, np.minimum(t / .02, (s - t) / .04)) * .4
def cheer(s):
    t = T(s); o = np.zeros(len(t))
    for _ in range(16): f = rng.uniform(320, 720); vib = f * (1 + .08 * np.sin(2 * np.pi * rng.uniform(3, 7) * t + rng.uniform(0, 6))); saw = 2 * ((np.cumsum(vib) / SR) % 1) - 1; o += filt(saw, "band", [700, 1500]) * (.5 + .5 * np.sin(2 * np.pi * rng.uniform(1, 3) * t + rng.uniform(0, 6)))
    return o / 9 * np.minimum(1, np.minimum(t / .15, (s - t) / .3))
def trombone(t0):
    for i, (f, l) in enumerate(((311, .2), (294, .2), (277, .2), (262, .55))):
        t = T(l); ff = f * (1 + .02 * np.sin(2 * np.pi * 6 * t) * (i == 3)); saw = 2 * ((np.cumsum(ff) / SR) % 1) - 1; put(filt(saw, "low", 1300) * np.minimum(1, np.minimum(t / .02, (l - t) / .05)) * .5, t0 + i * .21, .55)
def scratch(): t = T(.32); return filt(noise(.32), "band", [500, 3800]) * np.abs(np.sin(2 * np.pi * 9 * t)) * np.exp(-t * 4) * 1.6
def riser(s): t = T(s); u = t / s; return (np.sin(2 * np.pi * np.cumsum(90 + 520 * u ** 2) / SR) * .3 + filt(noise(s), "band", [600, 5000]) * .5 * u) * u ** 1.5
S = lambda l: LN[l]["start"]
# --- cues, matched to shots.py
h = W("hook", 9) - .1; put(falling(h - .1), .05, .34); put(whoosh(.7), h - .7, .5); put(boom(), h, 1.); put(crackle(S("elem") - h), h + .2, .42)
put(pop(), S("sat"), .5); put(bell(1318, .5, 9), S("sat") + .03, .16)
h = W("elem", 2); put(falling(.8), h - .85, .3, -.4); put(whoosh(.6), h - .6, .5); put(boom(), h, 1.); put(crackle(S("middle") - h), h + .2, .4)
h = W("middle", 2); put(whoosh(.6), h - .6, .5, .5); put(boom(1.2), h, .9, .2); put(whoosh(.35), h + .07, .5, -.5); put(boom(), h + .42, 1., -.2); put(crackle(S("sub") - h - .3), h + .4, .4)
h = W("sub", 3) + .1; put(whoosh(.5), h - .5, .5); put(click(), h, 1.); put(bell(1568, .8), h + .04, .3); put(bell(2093, .8), h + .13, .3); sp = W("space", 6) - .08
put(rocket(sp - h - .1), h + .12, .75); put(slide(260, 1500, .8), sp - .85, .22)
t = T(1.1); put((np.sin(2 * np.pi * 110 * t) + np.sin(2 * np.pi * 164.8 * t) + .6 * np.sin(2 * np.pi * 220 * t) + .5 * np.sin(2 * np.pi * 329.6 * t)) * np.minimum(1, np.minimum(t / .08, (1.1 - t) / .3)) * .22, sp, .8); put(bell(1760, 1.), sp + .1, .14)
put(cheer(S("bucket") - S("party")), S("party") - .1, .42); [put(pop(f), S("party") + .3 * i, .22) for i, f in enumerate((500, 620, 740, 560, 680))]
put(crackle(S("steel") - S("bucket")), S("bucket"), .4)
[put(click(), S("bucket") + i * .185, .28, (-1) ** i * .3) for i in range(12)]; h = W("bucket", 8) + .25; put(whoosh(.25, False), h, .5); put(filt(noise(.5), "high", 3000) * np.exp(-T(.5) * 7), h + .55, .3); put(pop(300, .1), h + .2, .5)
for i in range(12): put(clang(), S("steel") + .15 + i * .125, .16, rng.uniform(-.6, .6))
h = W("steel", 11); put(boom(.5), h, .5); put(clang(), h, .7); put(bell(2637, 1.2, 4), h + .15, .16)
h = W("one", 3) + .24; put(slide(900, 420, max(.3, h - S("one") + .1)), S("one") - .1, .16); put(bell(1047, .9), h + .05, .5); put(riser(.55), h + .28, .45); put(filt(noise(1.2), "high", 2500) * np.exp(-T(1.2) * 2.5), h + .45, .3); put(boom(), h + .83, .95); put(crackle(.9), h + .9, .4)
h = W("news", 6); put(cheer(h - S("news") + .1), S("news") - .1, .36); put(scratch(), h, .7)
trombone(W("news", 6) + .3); h = S("house"); put(boom(.9), h - .06, .45)
for i, w in enumerate((6, 8)): put(boom(.6), W("house", w), .42)
put(bell(330, 1.4, 3), W("house", 8) + .02, .3); put(whoosh(.4), S("nooo") - .4, .4)
put(boom(1.2), S("last") - .08, .4); put(crackle(S("thumb") - S("last")), S("last"), .16); l = TM["duration"] - S("thumb"); put(riser(l), S("thumb"), .5)
for i in range(10): t0 = S("thumb") + l * (1 - (1 - i / 10) ** 1.0); put(bell(98, .3, 12), t0, .5); put(bell(92, .3, 12), t0 + .13, .35)
# --- beat: the repo's own phonk generator, dropped out for the punchlines
g = np.ones(N + SR * 4)
def mute(a, b, v=0.): g[int(a * SR):int(b * SR)] = v
if "--music" in sys.argv:
    m, sr = sf.read(sys.argv[sys.argv.index("--music") + 1], dtype="float32", always_2d=True); assert sr == SR; m = np.repeat(m[:, :1], 2, 1) if m.shape[1] == 1 else m
    m = np.tile(m, (int(np.ceil(N / len(m))), 1))[:N]; mus[:N] = m * (.1 / np.sqrt(np.mean(m ** 2))); mus[:int(.05 * SR)] *= np.linspace(0, 1, int(.05 * SR))[:, None]
    mute(W("news", 6), W("news", 6) + .95, .1); MG, MD = .62, .45            # record-scratch gag; level; ducking under speech
else:
    from phonk import make_phonk
    m, sr = make_phonk(41, bars=22, bpm=122); xi = np.arange(int(len(m) * SR / sr)) * sr / SR; m = np.stack([np.interp(xi, np.arange(len(m)), m[:, c]) for c in (0, 1)], 1)
    m = m[int(4 * 60 / 122 * SR) - int((W("hook", 9) - .1) % (4 * 60 / 122) * SR):]; L = min(len(m), N); mus[:L] = m[:L]
    mute(sp - .02, S("party") - .1, .12); mute(W("one", 0) - .2, S("news") - .1); mute(W("news", 6), S("house") - .06); mute(S("nooo") - .05, S("last") - .08); mute(S("last"), N / SR, .25)
    MG, MD = .2, .6
k = int(.012 * SR); g = np.convolve(g, np.ones(k) / k, "same"); mus *= g[:, None]
env = np.sqrt(np.convolve(vo ** 2, np.ones(4800) / 4800, "same")); duck = 1 - MD * np.clip(env / .1, 0, 1); dk2 = 1 - .62 * np.clip(env / .06, 0, 1)
fade = np.minimum(1, (N - np.arange(N)) / (.04 * SR))
mix = vo[:, None] * 1.25 + fx[:N] * .62 * dk2[:, None] + mus[:N] * MG * duck[:, None]
mix = np.tanh(mix * 1.05) * fade[:, None]; sf.write(f"{d}/mix.wav", mix.astype(np.float32), SR)
sf.write(f"{d}/bed.wav", (fx[:N] * .62 * dk2[:, None] + mus[:N] * MG * duck[:, None]).astype(np.float32), SR)
r = lambda x: 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9); print("rms dB voice %.1f fx %.1f music %.1f mix peak %.2f" % (r(vo * 1.25), r(fx[:N] * .62), r(mus[:N] * MG), np.abs(mix).max()))
