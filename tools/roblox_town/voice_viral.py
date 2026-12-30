"""Hyped voices with Chatterbox (MIT, ONNX on CPU). Generates several takes per line and keeps the clearest one that best fits
the picture's existing word timings, so finished frames can be reused.
Usage: python voice_viral.py takes  AUDIODIR MODELDIR [--part i/n] [--n TAKES]     then     python voice_viral.py pick AUDIODIR WHISPERDIR"""
import json, os, re, subprocess, sys
import numpy as np, soundfile as sf
SR, START, STOP = 24000, 6561, 6562
# id -> (character, emotion 0.25..2, text as it should be performed)
SAY = {"hook": ("N", .75, "In this town, every time you like or subscribe, one school burns down!"), "sat": ("N", .6, "Don't worry, it's Saturday. Nobody's inside."),
 "elem": ("N", .8, "One like? Goodbye, elementary school!"), "middle": ("N", .8, "Two likes? There goes the middle school!"), "sub": ("N", .75, "Then somebody hit subscribe!"),
 "space": ("N", .95, "And the high school went to SPACE!"), "party": ("N", .7, "The kids were celebrating."), "kid1": ("K", .95, "No homework, forever!"),
 "bucket": ("N", .65, "The principal tried to save it, with one tiny bucket."), "steel": ("N", .7, "So the mayor built a new school out of solid steel. One hundred percent fireproof!"),
 "one": ("N", .4, "It got one like."), "news": ("N", .7, "But then the kids heard the bad news."), "house": ("P", .9, "Class is now at MY house! Every day! Even Sunday!"),
 "nooo": ("K", 1.0, "No! No! Nooooo!"), "last": ("N", .55, "And there's only one school left standing."), "thumb": ("N", .7, "So whatever you do, do NOT touch that like button.")}
SHIFT = {"N": 0, "K": 6.5, "P": -3.5}          # semitones applied to the reference voice for each character
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
norm = lambda s: re.sub(r"[^a-z0-9 ]", "", s.lower().replace("100", "one hundred").replace("%", " percent").replace("1 ", "one ").replace("2 ", "two ")).split()

def takes(ad, md):
    import librosa, onnxruntime as ort
    from transformers import PreTrainedTokenizerFast
    pi, pn = map(int, arg("--part", "0/1").split("/")); n = int(arg("--n", "4")); only = arg("--only", ""); os.makedirs(f"{ad}/takes", exist_ok=True)
    o = ort.SessionOptions(); o.intra_op_num_threads = max(1, os.cpu_count() // pn); S = lambda f: ort.InferenceSession(f"{md}/onnx/{f}.onnx", o)
    enc, emb, lm, dec = S("speech_encoder"), S("embed_tokens"), S("language_model_q4"), S("conditional_decoder"); tok = PreTrainedTokenizerFast(tokenizer_file=f"{md}/tokenizer.json")
    ref, _ = librosa.load(f"{md}/default_voice.wav", sr=SR); cond = {}
    for i, (lid, (who, ex, text)) in enumerate(SAY.items()):
        if i % pn != pi or (only and lid not in only.split(",")): continue
        if who not in cond:
            k = 2 ** (SHIFT[who] / 12); r = ref if k == 1 else librosa.resample(ref, orig_sr=int(SR * k), target_sr=SR)      # pitch + formant shift = younger / bigger speaker
            cond[who] = enc.run(None, {"audio_values": r[None].astype(np.float32)})
        ce, pt, xv, pf = cond[who]; ids = tok(text, return_tensors="np")["input_ids"].astype(np.int64)
        for tk in range(n):
            out = f"{ad}/takes/{lid}_{tk}.wav"
            if os.path.exists(out): continue
            g = np.random.default_rng(100 * tk + i); e = np.array([ex], np.float32); pos = np.where(ids >= START, 0, np.arange(ids.shape[1])[None] - 1)
            x = np.concatenate((ce, emb.run(None, {"input_ids": ids, "position_ids": pos, "exaggeration": e})[0]), 1); L = x.shape[1]
            pk = {f"past_key_values.{l}.{kv}": np.zeros((1, 16, 0, 64), np.float32) for l in range(30) for kv in ("key", "value")}; toks = [START]
            for s in range(220):
                lg, *pr = lm.run(None, dict(inputs_embeds=x, attention_mask=np.ones((1, L), np.int64), **pk)); pk = dict(zip(pk, pr)); v = lg[0, -1].astype(np.float64)
                u = np.unique(toks); v[u] = np.where(v[u] < 0, v[u] * 1.2, v[u] / 1.2); v /= .75; p = np.exp(v - v.max()); p[p < .05 * p.max()] = 0; t = int(g.choice(len(p), p=p / p.sum()))
                toks.append(t); L += 1
                if t == STOP: break
                x = emb.run(None, {"input_ids": np.array([[t]]), "position_ids": np.array([[s + 1]]), "exaggeration": e})[0]
            sp = np.array([[t for t in toks[1:] if t < START]], np.int64); w = dec.run(None, {"speech_tokens": np.concatenate([pt, sp], 1), "speaker_embeddings": xv, "speaker_features": pf})[0].squeeze()
            sf.write(out, w, SR); print(lid, tk, round(len(w) / SR, 2), flush=True)

if __name__ == "__main__" and sys.argv[1] == "takes": takes(*sys.argv[2:4])

# ---------------------------------------------------------------- choose + fit
KEY = {"hook": 9, "elem": 2, "middle": 2, "sub": 3, "space": 6, "bucket": 8, "steel": 11, "one": 3, "news": 6, "house": 6, "thumb": 5}      # words the picture reacts to
def stretch(x, r, tmp):
    """r > 1 = faster, pitch kept"""
    if abs(r - 1) < .01: return x
    sf.write(tmp, x, SR); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp, "-af", f"atempo={r:.4f}", tmp + ".o.wav"], check=True); return sf.read(tmp + ".o.wav", dtype="float32")[0]
def pick(ad, wd):
    import glob, librosa
    from faster_whisper import WhisperModel
    wm = WhisperModel(wd, device="cpu", compute_type="int8", cpu_threads=4); T = json.load(open(f"{ad}/timing_ref.json")); out = np.zeros(int(T["duration"] * SR), np.float32); rep = []
    for li, l in enumerate(T["lines"]):
        lid = l["id"]; want = norm(" ".join(w[2] for w in l["words"])); best = None
        lim = (T["lines"][li + 1]["start"] if li + 1 < len(T["lines"]) else T["duration"]) - .03       # may run up to the next line
        for f in sorted(glob.glob(f"{ad}/takes/{lid}_*.wav")):
            x, _ = sf.read(f, dtype="float32"); full = librosa.resample(x, orig_sr=SR, target_sr=16000); a = np.abs(x); nz = np.where(a > .03 * a.max())[0]; x = x[max(0, nz[0] - 480):nz[-1] + 1900]
            seg, _ = wm.transcribe(full, language="en", word_timestamps=True, beam_size=5, initial_prompt=None); ws = [w for s in seg for w in s.words]; off = max(0, nz[0] - 480) / SR
            toks, st = [], []
            for w in ws:
                for k in norm(w.word): toks.append(k); st.append((max(0, w.start - off), w.end - off))
            err = 0 if lid == "nooo" else sum(1 for a_, b_ in zip(toks, want) if a_ != b_) + abs(len(toks) - len(want)); dur = len(x) / SR
            r = max(dur / (l["end"] - l["start"]), .88)
            if lid == "nooo": r = max(.7, dur / (lim - l["start"]))
            r0 = r; r = max(min(r, 1.32), dur / (lim - l["start"])); kerr = 0
            if lid in KEY and not err: kerr = st[KEY[lid]][0] / r + l["start"] - l["words"][KEY[lid]][0]
            score = err * 3 + abs(np.log(r)) * 1.5 + abs(kerr) * 2 + (2 if r > 1.45 else 0)
            rep.append(f"{os.path.basename(f):14s} err {err} r {r:.2f} key {kerr:+.2f} score {score:.2f} | {' '.join(toks)}")
            if best is None or score < best[0]: best = (score, x, r, st, err, os.path.basename(f), kerr)
        _, x, r, st, err, name, kerr = best; y = stretch(x, r, f"{ad}/tmp.wav"); y = y * .16 / np.sqrt(np.mean(y[np.abs(y) > .02] ** 2)); y[-240:] *= np.linspace(1, 0, 240)
        t0 = l["start"] - (float(np.clip(kerr, -.12, .12)) if li else 0); t0 = max(t0, rep_end if li else 0); i = int(t0 * SR); y = y[:len(out) - i]; out[i:i + len(y)] += y; rep_end = t0 + len(y) / SR
        if not err and lid != "nooo":
            for w, (a_, b_) in zip(l["words"], st if len(st) == len(l["words"]) else []): w[0], w[1] = round(t0 + a_ / r, 3), round(t0 + b_ / r, 3)
        elif lid == "nooo": l["words"] = [[round(t0, 3), round(rep_end, 3), "No! No! NOOO!"]]
        l.update(start=round(t0, 3), end=round(rep_end, 3), voice=name); rep.append(f"  ==> {name} at {t0:.2f}-{rep_end:.2f} speed {r:.2f}")
    print("\n".join(rep)); sf.write(f"{ad}/dry.wav", librosa.resample(out, orig_sr=SR, target_sr=48000), 48000)
    # short-form "in your face" voice: tight compression + presence
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{ad}/dry.wav", "-af", "highpass=f=85,acompressor=threshold=0.09:ratio=3.5:attack=4:release=70:makeup=1.7,equalizer=f=3800:t=q:w=1:g=3,highshelf=f=8500:g=2.5,alimiter=limit=0.9:level=false", "-c:a", "pcm_f32le", f"{ad}/voice.wav"], check=True); json.dump(T, open(f"{ad}/timing.json", "w"), indent=1)
if __name__ == "__main__" and sys.argv[1] == "pick": pick(*sys.argv[2:4])
