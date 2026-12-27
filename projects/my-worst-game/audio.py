"""Mix of the worst game video: voice on top, cartoon sounds made in sounds.py, quiet places, sunny ukulele soundtrack."""
import os, random
import numpy as np
import sounds
from music import song, STEMS

HERE = os.path.dirname(os.path.abspath(__file__)); SR = 44100
SFXDIR = os.path.join(HERE, "..", "my-football-game", "sfx"); VOICE = os.path.join(HERE, "voice")
# kind -> [(sample, gain)]; "~" = made in sounds.py; "|" = pick one
SFX_MAP = {k: [("~" + k, g)] for k, g in {'pop': 0.34, 'bigpop': 0.62, 'tick': 0.2, 'tick2': 0.34, 'count3': 0.42, 'paper': 0.26, 'pen': 0.22, 'erase': 0.42, 'zip': 0.24, 'ding': 0.24, 'coin': 0.26, 'coins': 0.3, 'count': 0.2, 'tada': 0.26, 'sad': 0.24, 'fail': 0.28, 'tuba': 0.34, 'gameover': 0.22, 'wrong': 0.18, 'error': 0.2, 'ad': 0.2, 'walkback': 0.4, 'steps': 0.36, 'tinyjump': 0.3, 'jump': 0.3, 'jump2': 0.28, 'boing': 0.36, 'bonk1': 0.5, 'bonk2': 0.5, 'bonk3': 0.5, 'bonk4': 0.5, 'softbonk': 0.34, 'bonkbig': 0.68, 'dull': 0.3, 'slowhit': 0.62, 'slowmo': 0.34, 'clang': 0.36, 'clink': 0.26, 'plate': 0.4, 'squeak': 0.22, 'cry': 0.24, 'snore': 0.42, 'meow': 0.3, 'bird': 0.24, 'birds': 0.2, 'muffled': 0.6, 'sizzle': 0.26, 'motor': 0.26, 'rope': 0.36, 'magic': 0.26, 'wow': 0.4, 'slider': 0.32, 'sunmove': 0.18, 'whoosh': 0.34, 'swoosh': 0.24, 'glide': 0.24, 'splash': 0.3, 'popping': 0.3, 'pepper': 0.32, 'salt': 0.3, 'bigbutton': 0.62, 'powerdown': 0.36, 'drum': 0.42, 'gong': 0.4, 'falling': 0.2, 'falling_s': 0.14, 'bigslam': 0.72, 'slam': 0.55, 'roar': 0.44, 'bosshit': 0.62, 'dizzy': 0.18, 'bigboom': 0.85, 'land': 0.4, 'star1': 0.4, 'star2': 0.4, 'star3': 0.4, 'star4': 0.4, 'star5': 0.44, 'stamp': 0.46, 'drop': 0.75, 'key': 0.4}.items()}
SFX_MAP.update({
    "click": [("click", .7), ("~pop", .16)], "type": [("typing_a|typing_b", .32)], "enter": [("key_return", .4), ("~ding", .1)], "cheer": [("applause", .2), ("confetti", .16)], "riser": [("riser_c", .28)],
    "bigboom": [("~bigboom", .85), ("confetti", .3)], "drop": [("~drop", .7), ("shimmer", .22)], "tada": [("~tada", .26), ("sparkle", .1)],
    "cut_whip": [("~swoosh", .22)], "cut_tear": [("~tear", .26)], "cut_pop": [("~pop", .22), ("~swoosh", .12)], "cut_punch": [("kick_light", .2), ("~swoosh", .12)], "cut_photo": [("card_slide", .3), ("~swoosh", .12)], "cut_drop": [("~land", .24)],
    "roll": [("~roll", .6)], "page": [("~page", .42)], "tape": [("~tape", .34)], "iris": [("~iris", .26)], "forkpull": [("~forkpull", .42)], "starfly": [("~starfly", .32)], "squish": [("~squish", .5)], "cape": [("~cape", .44)], "panflip": [("~panflip", .4)],
})
RISER_PEAK = 1.2                                     # the loudest point of "riser" comes this long after its cue
#        kick clap shaker bass uke marimba whistle glock brass toy
MLEV = {"CUT": (0,) * 10, "BAD": (0, 0, 0, 0, 0, 0, 0, 0, 0, 1.2), "INTRO": (1, 1, .8, 1, .9, .6, 0, 0, .7, 0), "VERSE": (.9, .8, .8, .9, 1, .8, .55, .2, 0, 0), "FULL": (1, 1, 1, 1, 1, .8, 1, .7, .7, 0),
        "SNEAK": (.6, .4, .6, .9, .4, 1.1, 0, .3, 0, 0), "SOFT": (0, 0, .25, .5, 1, .6, .35, .9, 0, 0), "PARTY": (1.2, 1.1, 1, 1.1, 1, .9, 1.1, .9, 1, 0), "BOSS": (1.2, 1, .9, 1.2, .3, .7, .35, 0, 1.3, 0)}
_samples = {}


def sample(name):
    if name not in _samples:
        import soundfile as sf
        a, sr = sf.read(os.path.join(SFXDIR, name + ".wav"), dtype="float32", always_2d=True); a = np.repeat(a, 2, 1) if a.shape[1] == 1 else a[:, :2]
        if sr != SR:
            x = np.arange(int(len(a) * SR / sr)) * sr / SR; a = np.stack([np.interp(x, np.arange(len(a)), a[:, c]) for c in range(2)], 1).astype(np.float32)
        nz = np.where(np.abs(a).max(1) > 0.003)[0]; a = a[max(0, nz[0] - 50):nz[-1] + 1] if len(nz) else a; _samples[name] = a / max(1e-6, np.abs(a).max())
    return _samples[name]


def synth(name, seed):
    if ("~" + name, seed) not in _samples:
        x = sounds.make(name, seed); x = x / (np.abs(x).max() + 1e-9); _samples["~" + name, seed] = np.repeat(x[:, None], 2, 1).astype(np.float32)
    return _samples["~" + name, seed]


def ambience(kind, n, seed):
    """Quiet places: meadow with birds, sea, evening with crickets, and the empty bad game (a cheap hum)."""
    t = np.arange(n) / SR; nz = lambda k: sounds.noise(n, seed * 7 + k); st = lambda a, k=2600: np.stack([a, np.roll(a, k)], 1); slow = lambda k, f=.13: .55 + .45 * np.sin(2 * np.pi * f * t + k) ** 2; r = np.random.default_rng(seed)
    if kind == "sea": return st((sounds.band(nz(1), 200, 1500) * slow(1, .12) ** 2 + sounds.band(nz(2), 1500, 5000) * .25 * slow(2, .12) ** 3) * .24, 5000).astype(np.float32)
    if kind == "empty": return st((np.sin(2 * np.pi * 100 * t) * .05 + np.sin(2 * np.pi * 200 * t) * .03 + sounds.band(nz(1), 200, 900) * .04), 40).astype(np.float32)
    a = sounds.band(nz(1), 300, 1200) * slow(1) * .07
    for q in np.arange(.4, n / SR - .8, 1.5 if kind == "meadow" else .62):
        if kind == "meadow": x = sounds.make("bird", int(r.integers(1, 9))) * .05 * r.uniform(.3, 1); q += r.uniform(0, .8)
        else: d = sounds.T(.34); x = np.sin(2 * np.pi * 4300 * d) * (np.sin(2 * np.pi * 26 * d) > 0) * np.sin(np.pi * d / .34) * .022
        i = int(q * SR); e = min(n, i + len(x)); a[i:e] += x[:e - i]
    return st(a, 3100).astype(np.float32)


def load_voice(n):
    import soundfile as sf
    a, sr = sf.read(os.path.join(VOICE, f"part{n:02d}.wav"), dtype="float32"); a = a.mean(1) if a.ndim > 1 else a; x = np.arange(int(len(a) * SR / sr)) * sr / SR; return np.interp(x, np.arange(len(a)), a).astype(np.float32)


def mix_audio(SEQ, starts, durs, sfx, out_wav, LEAD, TRANS, TRANS_SFX, AMB, MUS, SONG, stems_out=None):
    import soundfile as sf
    from scipy.ndimage import maximum_filter1d, uniform_filter1d
    total = starts[SEQ[-1]] + durs[SEQ[-1]]; N = int(total * SR) + SR; voice = np.zeros(N, np.float32); fx, amb, music = (np.zeros((N, 2), np.float32) for _ in range(3)); rng = random.Random(5); turn = {}; last = {}

    def play(kind, t, g=1.0):
        if kind not in SFX_MAP: print("  !! no sound for", kind); return
        for name, eg in SFX_MAP[kind]:
            nm = rng.choice(name.split("|"))
            if nm[0] == "~": turn[nm] = turn.get(nm, 0) + 1; a = synth(nm[1:], turn[nm] % 4 + 1)
            else: a = sample(nm)
            i = int(t * SR)
            if kind == "riser": i += int(RISER_PEAK * SR) - int(np.argmax(np.convolve(np.abs(a).mean(1), np.ones(2048) / 2048, "same")))
            gg = g * eg * (rng.uniform(.8, 1) if kind in ("led", "ledtick", "tag") else 1)
            if t - last.get(nm, -9) < .09: gg *= .6                      # the same sound twice in a row: softer
            last[nm] = t; a = a[-i:] if i < 0 else a; i = max(0, i); j = min(N, i + len(a))
            if j > i: fx[i:j] += a[:j - i] * gg

    cues = []
    for k, n in enumerate(SEQ):
        off = starts[n]; v = load_voice(n); i = int((off + LEAD) * SR); voice[i:i + len(v)] += v[:N - i]
        for q, (a, b, kind, lvl) in enumerate(AMB.get(n, [])):
            a, b = int((off + a) * SR), min(N, int((off + b) * SR))
            if b - a < SR // 4: continue
            amb[a:b] += ambience(kind, b - a, k * 10 + q) * lvl * .5 * np.minimum(1, np.minimum(np.arange(b - a), np.arange(b - a)[::-1]) / (.25 * SR))[:, None]
        cues += [(off + t, lev) for t, lev in MUS.get(n, [])]
        for t, kind in sorted(sfx.get(n, [])):
            if t > -.5: play(kind, off + t)
        if k > 0:
            for kind in TRANS_SFX[TRANS[k - 1].split(":")[0]]: play(kind, off + (.2 if kind == "" else 0), .9)
    cues.sort(); segs = sorted((starts[n] + t, order, key) for n, t, order, key in SONG); sm = int(.05 * SR)
    for (t0, order, key), nxt in zip(segs, segs[1:] + [(total + .5,)]):
        i0, i1 = int(t0 * SR), min(N, int(nxt[0] * SR)); st = song((i1 - i0) / SR + .2, order, key); m = i1 - i0; g = np.zeros((m, len(STEMS)), np.float32); fade = np.minimum(1, np.minimum(np.arange(m) / (.004 * SR), np.arange(m)[::-1] / (.05 * SR)))
        for (a, lev), nx in zip(cues, cues[1:] + [(total + 1, None)]):
            a, b = max(0, int(a * SR) - i0), min(m, int(nx[0] * SR) - i0)
            if b > a: g[a:b] = MLEV[lev]
        for s, nm in enumerate(STEMS):
            q = uniform_filter1d(g[:, s], sm); q[:sm // 2] = g[0, s] if m else 0; music[i0:i1] += st[nm][:m] * (q * fade)[:, None]
    music /= max(1e-6, np.percentile(np.abs(music), 99.9)); env = uniform_filter1d((np.abs(voice) > .02).astype(np.float32), int(.3 * SR)); e3 = np.clip(env * 3, 0, 1)     # everything steps back while somebody talks
    music *= (.40 * (1 - .74 * e3))[:, None]; amb *= (1 - .76 * e3)[:, None]; fx /= max(1e-6, np.percentile(np.abs(fx), 99.95)) / .9; fx *= (.55 * (1 - .74 * e3))[:, None]; mix = voice[:, None] * .95 + fx + amb + music; on = env > .5; db = lambda a: 20 * np.log10(np.sqrt(np.mean(np.square(a))) + 1e-9)
    print("levels while talking: " + "  ".join(f"{n} {db(a[on]):.1f}" for n, a in (("voice", voice * .95), ("fx", fx), ("amb", amb), ("music", music))), "dB | quiet moments: " + "  ".join(f"{n} {db(a[~on]):.1f}" for n, a in (("fx", fx), ("amb", amb), ("music", music))), flush=True)
    if stems_out: sf.write(stems_out + "_music.wav", music, SR); sf.write(stems_out + "_fx.wav", fx, SR)
    e = int(total * SR); f = int(1.0 * SR); mix[e - f:e] *= np.linspace(1, 0, f)[:, None]; mix = mix[:e]; pk = np.abs(mix).max(1); gr = uniform_filter1d(maximum_filter1d(np.maximum(1, pk / .9), int(.01 * SR)), int(.01 * SR)); sf.write(out_wav, np.clip(mix / np.maximum(1, gr)[:, None], -1, 1), SR)
