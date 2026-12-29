"""Mix of the rocket car challenge: voice on top, hand-made race sounds and CC0 samples, places (park, desert, neon city, garage, storm) and a night race soundtrack."""
import os, random
import numpy as np
import sounds
from music import song, STEMS

HERE = os.path.dirname(os.path.abspath(__file__)); SR = 44100
SFXDIR = os.path.join(HERE, "..", "my-football-game", "sfx"); VOICE = os.path.join(HERE, "voice")
# kind -> [(sample, gain)]; "~" = made in sounds.py; "|" = pick one
SFX_MAP = {
    "led": [("~led", .22)], "ledtick": [("~ledtick", .14)], "blip": [("~blip", .22)], "click": [("click", .7), ("~blip", .16)], "enter": [("key_return", .4), ("~enter", .3)], "typing": [("typing_a|typing_b", .32)], "tag": [("~tag", .22)], "pop": [("pop_big|pop_in", .36)], "button": [("~button", .6), ("impact_med", .2)],
    "lamp": [("~lamp", .34)], "go": [("~go", .42), ("~rev", .3)], "horn1": [("~horn1", .28)], "airhorn": [("~airhorn", .3)], "airhorn3": [("~airhorn3", .32)], "honk": [("~honk", .3)], "alarm": [("~alarm", .22)], "buzzer": [("~buzzer", .32)], "heart": [("~heart", .7)],
    "rev": [("~rev", .5)], "engineloop": [("~engineloop", .26)], "launch": [("~launch", .5)], "boost": [("~boost", .46)], "turbo": [("~turbo", .36), ("~boost", .26)], "pass": [("~pass", .5)], "skid_s": [("~skid_s", .24)], "needle": [("~needle", .34)], "fuel": [("~fuel", .3)], "full": [("~full", .36)], "wallrun": [("~wallrun", .4)],
    "whoosh": [("~whoosh", .36), ("swoosh_a|swoosh_d", .14)], "whoosh_s": [("~whoosh_s", .3)], "whoosh_dn": [("~whoosh_dn", .4)], "swoosh": [("~whoosh_s", .24)], "slam": [("~slam", .42)], "riser": [("riser_c", .34)], "shimmer": [("~shimmer", .26)], "scratch": [("~scratch", .3)], "powerdown": [("~powerdown", .6), ("glitch_b", .3)],
    "score": [("~score", .34)], "scorebig": [("~scorebig", .42), ("sparkle", .2)], "sad": [("~sad", .26)], "flag": [("~bugflag", .42), ("whistle", .16)], "fixflag": [("~fixflag", .42)], "build": [("~build", .3), ("~render", .22)], "door": [("~door", .6), ("impact_hard", .3)], "wrench": [("~wrench", .36)], "magnet": [("~magnet", .5)], "weed": [("~weed", .4)],
    "bonk": [("~bonk", .6)], "ballhit": [("~ballhit", .6), ("ball_hit", .3)], "crash": [("~crash", .6), ("boom_c", .3)], "goalboom": [("~goalboom", .55), ("boom_a", .3), ("confetti", .22)], "shatter": [("~shatter", .5), ("impact_hard", .3)], "drop": [("sub_drop", .55), ("cine_slam", .42), ("~goalboom", .4), ("shimmer", .3)], "thunder": [("~thunder", .62)], "disco": [("~disco", .5)],
    "grow": [("~grow", .42)], "bossin": [("~braam", .62), ("cine_drum", .45)], "bigduck": [("~deepsqueak", .5), ("boom_a", .7), ("~bonk", .4), ("boom_sub", .3)], "squeak": [("~squeak", .34)], "quack": [("~quack", .7)], "ducks": [("~ducks", .4)],
    "crowd": [("cheer_long", .26), ("~crowd", .16)], "ooh": [("ooh", .3)],
    "cut_whip": [("~whoosh_s", .22)], "cut_slash": [("~whoosh_s", .2), ("~turbo", .08)], "cut_slats": [("~gear", .18)], "cut_punch": [("kick_light", .2), ("~whoosh_s", .12)], "cut_drift": [("~skid_s", .16)], "cut_photo": [("~shutter", .34)], "cut_neon": [("~radio", .14), ("~whoosh_s", .12)],
    "tunnel": [("~tunnel", .42)], "skid": [("~skid", .3), ("~whoosh", .2)], "gears": [("~gear", .4), ("~rev", .26)], "ballwhoosh": [("~whoosh", .36), ("~ballhit", .36)], "duckpass": [("~whoosh", .34), ("~squeak", .34)], "flagpass": [("~flag", .5), ("~whoosh", .24)],
}
RISER_PEAK = 1.2                                     # the loudest point of "riser" comes this long after its cue
#        kick snare hats sub reese arp keys pad lead
MLEV = {"CUT": (0,) * 9, "IDLE": (0, 0, .5, .5, 0, .8, 0, .5, 0), "HOOK": (1, .9, .9, 1, .8, .7, .6, .5, .6), "DEAL": (.9, .8, .8, .9, .5, .7, .9, .4, .4), "RULES": (.8, 0, .7, .8, .3, .8, .7, .3, 0),
        "B1": (.8, .7, .8, .8, .4, .9, .4, .2, 0), "P1": (1, 1, 1, 1, .8, .6, .9, .3, .7), "B2": (.9, .8, .9, .9, .7, 1, .4, .5, 0), "P2": (1, 1, 1, 1, 1, .9, .8, .6, 1), "B3": (.9, .8, .9, 1, .9, 1, .5, .8, .2), "P3": (1, 1, 1, 1, 1, 1, .9, .9, 1.1),
        "WOW": (0, 0, 0, .5, 0, 1, .5, 1.1, .5), "BOSS": (1.1, 1, 1, 1.1, 1.4, .3, 0, .7, .9), "TENSE": (.5, 0, .4, .8, .7, 0, 0, .8, 0), "SOFT": (0, 0, .3, .4, 0, .9, .5, 1, 0)}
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
    """Quiet places: small park, desert arena, neon stadium with a big crowd, workshop, rain."""
    t = np.arange(n) / SR; nz = lambda k: sounds.noise(n, seed * 7 + k); st = lambda a, k=2600: np.stack([a, np.roll(a, k)], 1); slow = lambda k, f=.13: .55 + .45 * np.sin(2 * np.pi * f * t + k) ** 2
    if kind == "crowd": return st((sounds.band(nz(1), 280, 1300) * slow(1) + sounds.band(nz(2), 1300, 3000) * .3 * slow(2, .21)) * .22, 4100).astype(np.float32)
    if kind == "park": return st((sounds.band(nz(1), 300, 1200) * slow(1) * .5 + sounds.band(nz(3), 90, 500) * slow(3)) * .17).astype(np.float32)
    if kind == "desert": return st((sounds.band(nz(1), 140, 900) * slow(2, .09) + sounds.band(nz(2), 280, 1300) * .35) * .22, 5200).astype(np.float32)
    if kind == "city": return st((sounds.low(nz(1), 160) * 1.4 + sounds.band(nz(2), 400, 1800) * .12 * slow(1)) * .2, 3900).astype(np.float32)
    if kind == "garage": return st((np.sin(2 * np.pi * 50 * t) * .10 + np.sin(2 * np.pi * 150 * t) * .035 + sounds.band(nz(1), 200, 900) * .08), 40).astype(np.float32)
    if kind == "rain": return st((sounds.band(nz(1), 1500, 9000) * .5 + sounds.band(nz(2), 300, 1200) * .35) * .2, 7100).astype(np.float32)
    raise KeyError(kind)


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
            for kind in TRANS_SFX[TRANS[k - 1].split(":")[0]]: play(kind, off + (.2 if kind in ("shatter", "goalboom") else 0), .9)
    cues.sort(); segs = sorted((starts[n] + t, order, key) for n, t, order, key in SONG); sm = int(.05 * SR)
    for (t0, order, key), nxt in zip(segs, segs[1:] + [(total + .5,)]):
        i0, i1 = int(t0 * SR), min(N, int(nxt[0] * SR)); st = song((i1 - i0) / SR + .2, order, key); m = i1 - i0; g = np.zeros((m, 9), np.float32); fade = np.minimum(1, np.minimum(np.arange(m) / (.004 * SR), np.arange(m)[::-1] / (.05 * SR)))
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
