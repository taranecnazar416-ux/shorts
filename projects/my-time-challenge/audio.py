"""Mix of the time challenge video: voice on top, soft hand-made sounds and CC0 samples, scene ambience and a clock-themed soundtrack that grows with every round."""
import os, random
import numpy as np
import sounds
from music import song, STEMS

HERE = os.path.dirname(os.path.abspath(__file__)); SR = 44100
SFXDIR = os.path.join(HERE, "..", "my-football-game", "sfx"); VOICE = os.path.join(HERE, "voice")
# kind -> [(sample, gain)]; "~" = made in sounds.py; "|" = pick one
SFX_MAP = {
    "tick1": [("~tick", .34)], "tick2": [("~tock", .34)], "paint1": [("~paint", .16)], "paint2": [("~paint", .16)], "typing": [("typing_a", .36)], "typing_s": [("typing_b", .36)], "key": [("key_return", .34)], "enter": [("key_return", .5), ("~blipup", .3)], "send": [("msg_out", .45), ("~blipup", .25)],
    "alarm": [("~alarm", .42)], "alarm1": [("~alarm1", .42)], "bell": [("~bell", .4)], "ding5": [("~ding5", .42)], "beep": [("~beep", .5)], "yes": [("~yes", .42)], "no": [("~no", .42)], "bug": [("~bug", .34), ("pop_in", .3)], "question": [("~question", .5)],
    "blocks_land": [("~land", .85), ("impact_med", .4)], "blocks_rise": [("~rise", .5)], "blocks_fall": [("~fallblocks", .8), ("swoosh_d", .3)], "build": [("~build", .42)], "place": [("~place", .5)], "place_big": [("~place_big", .7)], "dig": [("~dig", .5)], "chop": [("~chop", .5)], "break": [("~break", .6)],
    "boing": [("~boing", .42)], "bonk": [("~bonk", .7)], "oink": [("~oink", .4)], "capy": [("~capy", .3)], "honk": [("~honk", .4)], "gloop": [("~gloop", .6)], "roar": [("~roar", .42)], "roar_big": [("~roar_big", .62), ("boom_sub", .25)], "braam": [("~braam", .6)], "horn": [("~horn", .42)], "horn_low": [("~horn_low", .5)], "robot": [("~robot", .3)], "robot_s": [("~robot_s", .24)],
    "wings": [("~wings", .7)], "windfly": [("~windfly", .4)], "wind": [("~wind", .34)], "water": [("~water", .4)], "splash": [("~splash", .5)], "bubbles": [("~bubbles", .34)], "lava": [("~lava", .55)], "crystal": [("~crystal", .36)], "fire": [("~fire", .62)], "fireworks": [("~fireworks", .5)], "launch": [("~launch", .75), ("boom_a", .35)], "propeller": [("~propeller", .55)],
    "glitch": [("glitch_b|glitch_c", .42)], "glitch2": [("glitch_c", .4), ("glitch_a", .16)], "geiger": [("~geiger", .4)], "crack": [("~crack", .7)], "crack1": [("~crack1", .7)], "shatter": [("~shatter", .75)], "portal": [("~portal", .55)], "rewind": [("~rewind", .32)], "clockwipe": [("~clockwipe", .5), ("swoosh_d", .3)], "flaps": [("~flaps", .7)], "wall": [("~wall", .9)],
    "lock": [("~lock", .6), ("impact_hard", .4)], "stamp": [("impact_hard|boom_c", .5), ("~thumpfx", .5)], "scratch": [("~scratch", .35)], "sad": [("~sad", .3)], "pop": [("pop_big|pop_in", .45)], "ui_pop": [("pop_in", .3), ("~blipup", .12)], "click": [("click", .8), ("~blip2", .22)], "coin": [("~coin", .26)], "count": [("~count", .36)], "fill": [("~fill", .34)],
    "whoosh": [("swoosh_a|swoosh_d", .5)], "whoosh_low": [("rev_whoosh", .5)], "swoosh": [("swoosh_b|swoosh_d", .5)], "swoosh_big": [("swoosh_e", .7)], "boom": [("boom_hit", .5)], "riser": [("riser_c", .5)], "riser_s": [("riser_a", .28)], "unblur": [("rev_whoosh", .5), ("shimmer", .4)],
    "reveal": [("reveal_hit", .45), ("shimmer", .35)], "reveal_big": [("cine_drum", .75), ("choir", .5), ("shimmer", .5), ("boom_sub", .35)], "sparkle": [("sparkle", .45)], "gold": [("sparkle", .4), ("~crystal", .2)], "score": [("~score", .42)], "score_big": [("~score_big", .5), ("confetti", .35), ("applause_big", .35)], "levelup": [("~levelup", .4)], "win": [("~win", .45)],
    "hit": [("impact_med", .45), ("~thumpfx", .55)], "thud": [("impact_med", .5), ("~thumpfx", .4)], "quake": [("~quake", .75)], "explode": [("boom_a", .8), ("~rubble", .6), ("boom_sub", .35)], "explode2": [("boom_b|boom_c", .55), ("~rubble", .45)], "fuse": [("~fuse", .3)], "hurt": [("~hurt", .42)], "hurt_big": [("~hurt_big", .45)], "ouch": [("~ouch", .5)],
    "discord": [("msg_in", .45), ("~blip2", .3)], "space": [("~spacepad", .4), ("rev_whoosh", .3)], "fall": [("~falling", .3)], "slideup": [("~slideup", .3)], "drumroll": [("~drumroll", .4)],
    "cut_whip": [("~whipfx", .3), ("whip_a|whip_b", .12)], "cut_blocks": [("~cutblocks", .4)], "cut_tile": [("~tilefx", .34)], "cut_flap": [("~flap", .5)], "cut_slice": [("card_slide", .34), ("~whipfx", .16)], "cut_pixel": [("~pixelfx", .22)], "cut_punch": [("~thumpfx", .4), ("~whipfx", .14)],
}
RISER_PEAK = 2.9                                     # the loudest point of "riser" comes this long after its cue
#        tick kick snare hats bass chip pluck pad epic
MLEV = {"CUT": (0,) * 9, "TICK": (1, 0, 0, 0, 0, 0, .5, .35, 0), "HOOK": (.8, 1, .5, .6, 1, .5, .6, .4, 0), "FUN": (.3, 1, 1, 1, 1, 1, .5, .4, 0), "RULES": (.9, .6, 0, .5, .8, .25, .7, .3, 0),
        "B1": (.9, .7, .3, .6, .8, .7, .3, 0, 0), "P1": (.2, 1, .9, .9, 1, 1, .4, .2, 0), "B2": (.9, .8, .4, .7, .9, .3, 1, .3, 0), "P2": (.15, 1, 1, 1, 1, .7, 1, .5, .15), "B3": (.9, .8, .4, .7, .9, 0, .9, .8, .25), "P3": (.1, 1, 1, 1, 1, .7, .8, .9, .9),
        "WOW": (0, 0, 0, 0, .5, .4, .6, 1, 1), "BOSS": (.3, 1, .7, .8, 1.1, 0, 0, .5, 1), "NIGHT": (.5, 0, 0, .3, .6, 0, .4, .9, 0), "SOFT": (0, 0, 0, 0, .4, .5, .6, .7, 0)}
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
    """Quiet nature beds: wind and birds, crickets, cave drops, lava, open air high up."""
    r = np.random.default_rng(seed); t = np.arange(n) / SR; out = np.zeros((n, 2), np.float32); band = sounds.band
    lo, hi, g = {"day": (80, 700, .2), "night": (80, 600, .2), "cave": (30, 140, .32), "lava": (30, 220, .4), "wind": (120, 1100, .34), "space": (40, 160, .25)}[kind]; w = band(n, lo, hi, seed) * (.5 + .5 * np.sin(2 * np.pi * .09 * t + 1) ** 2); out += np.stack([w, np.roll(w, 2600)], 1) * g; k = 0.0
    while k < n / SR:
        if kind == "day":
            k += r.uniform(.6, 2.4); f0 = r.uniform(2500, 3900); pan = r.uniform(.2, .8)
            for c in range(int(r.integers(2, 5))):
                i = int((k + c * .11) * SR); m = int(.08 * SR)
                if i + m >= n: break
                q = np.arange(m) / SR; s = np.sin(2 * np.pi * np.cumsum(f0 + 1300 * np.sin(np.pi * q / .08)) / SR) * np.sin(np.pi * q / .08) ** 2 * .09; out[i:i + m, 0] += s * (1 - pan); out[i:i + m, 1] += s * pan
        elif kind in ("cave", "lava"):
            k += r.uniform(.4, 1.6); i = int(k * SR); m = int(.25 * SR)
            if i + m >= n: break
            q = np.arange(m) / SR; f = r.uniform(900, 1700) if kind == "cave" else r.uniform(110, 260); d = np.sin(2 * np.pi * np.cumsum(f + (600 if kind == "cave" else 90) * np.exp(-q * 40)) / SR) * np.exp(-q * 18) * .16; pan = r.uniform(.1, .9); out[i:i + m, 0] += d * (1 - pan); out[i:i + m, 1] += d * pan
        else: break
    if kind == "night":
        for c in range(3): out[:, c % 2] += (np.sin(2 * np.pi * (4100 + c * 350) * t) * sounds.low((np.sin(2 * np.pi * (2.2 + c * .3) * t + c) > .6) * (np.sin(2 * np.pi * 30 * t) > 0) * 1.0, 400) * .04).astype(np.float32)
    return out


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
            if nm[0] == "~": turn[nm] = turn.get(nm, 0) + 1; a = synth(nm[1:], turn[nm] % 5 + 1)
            else: a = sample(nm)
            i = int(t * SR)
            if kind == "riser": i += int(RISER_PEAK * SR) - int(np.argmax(np.convolve(np.abs(a).mean(1), np.ones(2048) / 2048, "same")))
            gg = g * eg * (rng.uniform(.82, 1) if kind in ("tick1", "tick2", "key", "place", "dig", "paint1", "paint2") else 1)
            if t - last.get(nm, -9) < .09: gg *= .6                      # the same sound twice in a row: softer
            last[nm] = t; a = a[-i:] if i < 0 else a; i = max(0, i); j = min(N, i + len(a)); fx[i:j] += a[:j - i] * gg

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
            for kind in TRANS_SFX[TRANS[k - 1].split(":")[0]]: play(kind, off + (.23 if kind == "boom" else -.08 if "swoosh" in kind else 0), .9)
    cues.sort(); segs = sorted((starts[n] + t, order, key) for n, t, order, key in SONG); sm = int(.09 * SR)
    for (t0, order, key), nxt in zip(segs, segs[1:] + [(total + .5,)]):
        i0, i1 = int(t0 * SR), min(N, int(nxt[0] * SR)); st = song((i1 - i0) / SR + .2, order, key); m = i1 - i0; g = np.zeros((m, 9), np.float32); fade = np.minimum(1, np.minimum(np.arange(m) / (.01 * SR), np.arange(m)[::-1] / (.07 * SR)))
        for (a, lev), nx in zip(cues, cues[1:] + [(total + 1, None)]):
            a, b = max(0, int(a * SR) - i0), min(m, int(nx[0] * SR) - i0)
            if b > a: g[a:b] = MLEV[lev]
        for s, nm in enumerate(STEMS): music[i0:i1] += st[nm][:m] * (uniform_filter1d(g[:, s], sm) * fade)[:, None]
    music /= max(1e-6, np.percentile(np.abs(music), 99.9)); env = uniform_filter1d((np.abs(voice) > .02).astype(np.float32), int(.3 * SR)); e3 = np.clip(env * 3, 0, 1)     # everything steps back while somebody talks
    music *= (.36 * (1 - .72 * e3))[:, None]; amb *= (1 - .76 * e3)[:, None]; fx /= max(1e-6, np.percentile(np.abs(fx), 99.95)) / .9; fx *= (.55 * (1 - .74 * e3))[:, None]; mix = voice[:, None] * .95 + fx + amb + music; on = env > .5; db = lambda a: 20 * np.log10(np.sqrt(np.mean(np.square(a))) + 1e-9)
    print("levels while talking: " + "  ".join(f"{n} {db(a[on]):.1f}" for n, a in (("voice", voice * .95), ("fx", fx), ("amb", amb), ("music", music))), "dB | quiet moments: " + "  ".join(f"{n} {db(a[~on]):.1f}" for n, a in (("fx", fx), ("amb", amb), ("music", music))), flush=True)
    if stems_out: sf.write(stems_out + "_music.wav", music, SR); sf.write(stems_out + "_fx.wav", fx, SR)
    e = int(total * SR); f = int(1.4 * SR); mix[e - f:e] *= np.linspace(1, 0, f)[:, None]; mix = mix[:e]; pk = np.abs(mix).max(1); gr = uniform_filter1d(maximum_filter1d(np.maximum(1, pk / .9), int(.01 * SR)), int(.01 * SR)); sf.write(out_wav, np.clip(mix / np.maximum(1, gr)[:, None], -1, 1), SR)
