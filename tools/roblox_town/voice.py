"""Voice track + word timings for the 'like = school burns' Short.
Usage: python voice.py OUTDIR   -> OUTDIR/voice.wav, OUTDIR/timing.json
Uses Microsoft neural voices through edge-tts (only the script text is sent)."""
import asyncio, json, os, subprocess, sys
import certifi
CA = os.environ.get("SSL_CERT_FILE") or "/root/.ccr/ca-bundle.crt"
if os.path.exists(CA): certifi.where = lambda: CA      # respect a custom CA bundle (proxy)
import edge_tts, numpy as np, soundfile as sf

N, K, P = "en-US-AndrewMultilingualNeural", "en-US-AnaNeural", "en-US-ChristopherNeural"
FALLBACK = "en-US-BrianMultilingualNeural"
# id, voice, rate, pitch, pause after (s), text
LINES = [
 ("hook",   N, "+14%", "+4Hz", .18, "In this town, every time you like or subscribe, one school burns down!"),
 ("sat",    N, "+14%", "+0Hz", .22, "Don't worry, it's Saturday. Nobody's inside."),
 ("elem",   N, "+12%", "+4Hz", .35, "One like? Goodbye, elementary school!"),
 ("middle", N, "+14%", "+6Hz", .30, "Two likes? There goes the middle school!"),
 ("sub",    N, "+10%", "+4Hz", .05, "Then somebody hit subscribe,"),
 ("space",  N, "+6%",  "+10Hz", .40, "and the high school went to SPACE!"),
 ("party",  N, "+14%", "+2Hz", .05, "The kids were celebrating."),
 ("kid1",   K, "+10%", "+12Hz", .25, "No homework, forever!"),
 ("bucket", N, "+12%", "+0Hz", .40, "The principal tried to save it, with one tiny bucket."),
 ("steel",  N, "+16%", "+2Hz", .25, "So the mayor built a new school out of solid steel. One hundred percent fireproof!"),
 ("one",    N, "-4%",  "-4Hz", 1.5, "It got one like."),
 ("news",   N, "+12%", "+0Hz", .15, "But then the kids heard the bad news."),
 ("house",  P, "+4%",  "-6Hz", .10, "Class is now at MY house! Every day! Even Sunday!"),
 ("nooo",   K, "-25%", "+25Hz", .30, "Noooooo!"),
 ("last",   N, "+8%",  "-2Hz", .15, "And there's only one school left standing."),
 ("thumb",  N, "+4%",  "+0Hz", .25, "So whatever you do, do NOT touch that like button."),
]
SR = 48000

async def say(voice, rate, pitch, text, path):
    err = None
    for v in [voice, voice, voice, FALLBACK]:
        try:
            words = []
            with open(path, "wb") as f:
                async for x in edge_tts.Communicate(text, v, rate=rate, pitch=pitch, boundary="WordBoundary").stream():
                    if x["type"] == "audio": f.write(x["data"])
                    else: words.append((x["offset"] / 1e7, x["duration"] / 1e7, x["text"]))
            return words, v
        except Exception as e:
            err = e; await asyncio.sleep(1.5)
    raise err

def decode(p):
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", p, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()

async def main(out):
    os.makedirs(out, exist_ok=True)
    res = await asyncio.gather(*[say(l[1], l[2], l[3], l[5], f"{out}/v_{l[0]}.mp3") for l in LINES])
    t, chunks, meta = .12, [np.zeros(int(.12 * SR), np.float32)], []
    for (lid, _, _, _, gap, text), (words, used) in zip(LINES, res):
        a = decode(f"{out}/v_{lid}.mp3")
        nz = np.where(np.abs(a) > .012)[0]; i0 = max(0, nz[0] - 900); a = a[i0:nz[-1] + 2400]
        a *= .16 / np.sqrt(np.mean(a[np.abs(a) > .02] ** 2))          # even loudness per line
        stretch = 1.0
        if lid == "nooo":                                              # long dramatic scream
            stretch = 2.3; p = f"{out}/noo.wav"; sf.write(p, a, SR)
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", p, "-af", "atempo=0.66,atempo=0.6588,vibrato=f=6:d=0.35", p + ".wav"], check=True)
            a, _ = sf.read(p + ".wav", dtype="float32")
        off = t - i0 / SR
        # keep the script's own spelling / punctuation for the captions
        toks = text.split(); ws = []
        if len(toks) == len(words):
            for tk, (o, d, _) in zip(toks, words): ws.append([round(o + off, 3), round(o + d + off, 3), tk])
        else:
            for o, d, w in words: ws.append([round(o + off, 3), round(o + d + off, 3), w])
        dur = len(a) / SR
        if stretch != 1: ws = [[round(t, 3), round(t + dur, 3), text]]
        meta.append(dict(id=lid, voice=used, start=round(t, 3), end=round(t + dur, 3), next=round(t + dur + gap, 3), words=ws))
        chunks += [a, np.zeros(int(gap * SR), np.float32)]; t += len(a) / SR + int(gap * SR) / SR
    v = np.concatenate(chunks); sf.write(f"{out}/voice.wav", v, SR)
    json.dump(dict(duration=len(v) / SR, lines=meta), open(f"{out}/timing.json", "w"), indent=1)
    for m in meta: print(f"{m['start']:6.2f}-{m['end']:6.2f} {m['id']:7s} {m['voice'][6:-6]:22s} {len(m['words'])}", " ".join(w[2] for w in m["words"]))
    print("total", round(len(v) / SR, 2))
asyncio.run(main(sys.argv[1]))
