#!/usr/bin/env python3
"""Daily Roblox Rivals gameplay Short (16-20 s): vertical, original phonk beat, a new question + new clip every ~4 s.

Usage: .venv/bin/python tools/make_gameplay_short.py YYYY-MM-DD
Reads clips/*.mp4, writes videos/D.mp4 and gameplay/D.json (title, description, tags, questions, segments used).
clips/usage.json remembers which seconds were already used so every day shows different moments.
"""
import glob, json, os, random, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from phonk import make_phonk

FONT = os.path.join(HERE, "assets", "InterDisplay-Black.otf")
W, H = 1080, 1920

QUESTIONS = [
    "¿TE SUSCRIBES?", "¿PUSISTE LIKE?", "¿ME SIGUES?", "¿CUÁL ES TU ARMA FAVORITA?", "¿SNIPER O ESCOPETA?",
    "¿ME GANARÍAS EN UN 1V1?", "¿JUEGAS RIVALS?", "¿TE GUSTÓ ESTE CLIP?", "¿ACTIVASTE LA CAMPANITA?",
    "¿QUIERES MÁS CLIPS?", "¿SCYTHE O KATANA?", "¿FUE UN BUEN TIRO?", "¿CUÁNTAS KILLS LLEVAS HOY?",
    "¿ERES PRO O NOOB?", "¿VOLVERÁS MAÑANA?", "¿LO VES HASTA EL FINAL?", "¿COMPARTES CON UN AMIGO?",
    "¿COMENTAS TU USUARIO DE ROBLOX?", "¿QUÉ MAPA TE GUSTA MÁS?", "¿TE HA PASADO ESTO?", "¿ESCRIBES GG?",
    "¿HE MEJORADO?", "¿QUÉ ARMA USO MAÑANA?", "¿JUGAMOS JUNTOS?", "¿1000 SUBS ESTE MES?",
    "¿CUÁL ES TU RANGO?", "¿RIFLE O SNIPER?", "¿TE GUSTA EL PHONK?", "¿FUE SUERTE O SKILL?", "¿DALE LIKE SI LO VISTE?",
]
TITLES = [
    "Clutch con sniper en Rivals 🔥", "¿Me ganarías un 1v1? 😈", "Jugadas locas en Roblox Rivals 💀",
    "Esto pasó en Rivals… 😳", "Modo tryhard activado 🎯", "No falles el tiro 🎯", "Rivals pero con phonk 🔥",
    "La mejor ronda de hoy 🏆", "Sniper diff 💀", "¿Suerte o skill? 🤔", "Ranked en Rivals 😤", "GG fácil 😎",
]
COLORS = [(255, 225, 40), (255, 255, 255), (80, 230, 255), (255, 90, 90), (150, 255, 120)]


def probe(path):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path])
    return float(out)


def question_png(text, color, path):
    img = Image.new("RGBA", (W, 420), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    size = 112
    while True:
        f = ImageFont.truetype(FONT, size)
        words, lines, cur = text.split(), [], ""
        for w in words:
            t = (cur + " " + w).strip()
            if d.textlength(t, font=f) <= W - 120: cur = t
            else: lines.append(cur); cur = w
        lines.append(cur)
        if len(lines) <= 2 or size < 70: break
        size -= 8
    lh = int(size * 1.1); y0 = 210 - lh * len(lines) // 2
    for i, ln in enumerate(lines):
        tw = d.textlength(ln, font=f)
        d.text(((W - tw) / 2 + 6, y0 + i * lh + 8), ln, font=f, fill=(0, 0, 0, 160))  # drop shadow
        d.text(((W - tw) / 2, y0 + i * lh), ln, font=f, fill=color, stroke_width=12, stroke_fill=(0, 0, 0))
    img.save(path)


def pick_windows(clips, n, seg, r, usage):
    ex_path = os.path.join(ROOT, "clips", "exclude.json")
    excl = json.load(open(ex_path)) if os.path.exists(ex_path) else {}  # {clip: [[from, to], ...]} menus / dead screens
    cands = []
    for c, dur in clips:
        u = usage.get(os.path.basename(c), [])
        bad = excl.get(os.path.basename(c), [])
        s = 1.0
        while s + seg < dur - 0.5:
            if any(s < b and s + seg > a for a, b in bad):
                s += 1.0; continue
            overlap = sum(1 for a in u if s - seg < a < s + seg)
            cands.append((overlap, r.random(), c, s))
            s += 1.0
    cands.sort()
    chosen = []
    for ov, _, c, s in cands:
        if all(not (c == c2 and abs(s - s2) < seg) for c2, s2 in chosen):
            chosen.append((c, s))
        if len(chosen) == n: break
    r.shuffle(chosen)
    # open with a bright, clear clip (sniper-scope / dark moments are fine later, not as the hook);
    # also avoid two dark clips in a row
    lum = {cs: brightness(*cs, seg) for cs in chosen}
    chosen.sort(key=lambda cs: -lum[cs])  # brightest first
    first, rest = chosen[0], chosen[1:]
    r.shuffle(rest)
    out = [first]
    while rest:
        nxt = next((cs for cs in rest if not (lum[out[-1]] < 135 and lum[cs] < 135)), rest[0])
        rest.remove(nxt); out.append(nxt)
    return out


def brightness(clip, start, seg):
    """Mean luma of 3 frames inside the window (0-255)."""
    import subprocess as sp
    vals = []
    for f in (0.2, 0.5, 0.8):
        raw = sp.check_output(["ffmpeg", "-loglevel", "error", "-ss", f"{start + seg * f:.2f}", "-i", clip, "-frames:v", "1",
                               "-vf", "scale=32:18,format=gray", "-f", "rawvideo", "-"])
        vals.append(sum(raw) / max(1, len(raw)))
    return sum(vals) / len(vals)


def main(D):
    r = random.Random(D)
    os.makedirs(os.path.join(ROOT, "videos"), exist_ok=True); os.makedirs(os.path.join(ROOT, "gameplay"), exist_ok=True)
    clips = [(c, probe(c)) for c in sorted(glob.glob(os.path.join(ROOT, "clips", "*.mp4")))]
    up = os.path.join(ROOT, "clips", "usage.json")
    usage = json.load(open(up)) if os.path.exists(up) else {}

    bpm = r.choice([118, 120, 122])
    seg = 8 * 60 / bpm                      # one question / clip every 2 bars (~4 s)
    n = r.choice([4, 5])                    # 16-20 s total
    dur = n * seg
    windows = pick_windows(clips, n, seg, r, usage)

    # questions: no repeats inside a video, avoid yesterday's order, always end on subscribe/like
    # user request: "¿YA ESTÁS SUSCRITO?" is always the 2nd or 3rd question; the Short ends on "¿PUSISTE LIKE?" / "¿TE SUSCRIBES?"
    pool = QUESTIONS[2:]; r.shuffle(pool)
    used = set()  # questions shown in the last 3 Shorts go to the back of the pool
    for f in sorted(glob.glob(os.path.join(ROOT, "gameplay", "*.json")))[-4:]:
        if not f.endswith(D + ".json"):
            used.update(json.load(open(f)).get("questions", []))
    pool.sort(key=lambda q: q in used)
    qs = pool[:n - 2] + [r.choice(QUESTIONS[:2])]
    qs.insert(r.choice([1, 2]), "¿YA ESTÁS SUSCRITO?")

    tmp = tempfile.mkdtemp()
    parts, cmds = [], []
    for i, ((clip, start), q) in enumerate(zip(windows, qs)):
        png = os.path.join(tmp, f"q{i}.png"); question_png(q, COLORS[i % len(COLORS)], png)
        out = os.path.join(tmp, f"p{i:02d}.mp4")
        zoom = r.choice([1.0, 1.08, 1.15])
        fc = (
            f"[0:v]fps=30,setpts=PTS-STARTPTS,split[a][b];"
            f"[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=25:2,eq=brightness=-0.18:saturation=1.3[bg];"
            f"[b]scale=-2:{int(1020 * zoom)},crop={W}:{int(1020 * zoom)}:(iw-{W})/2:0,"
            f"scale={W}:-2,eq=saturation=1.25:contrast=1.06[fg];"
            f"[bg][fg]overlay=(W-w)/2:(H-h)/2+80[v1];"
            f"[1:v]format=rgba[q];"
            f"[v1][q]overlay=0:'if(lt(t,0.18),-420+t/0.18*(420+150),150)'[v2];"
            f"[v2]fade=in:st=0:d=0.12:color=white,format=yuv420p[v]"
        )
        cmds.append(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{start:.2f}", "-t", f"{seg:.3f}", "-i", clip,
                        "-loop", "1", "-t", f"{seg:.3f}", "-i", png, "-filter_complex", fc, "-map", "[v]", "-map", "0:a?",
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-r", "30",
                        "-c:a", "aac", "-ar", "44100", "-ac", "2", "-t", f"{seg:.3f}", out])
        parts.append(out)
        usage.setdefault(os.path.basename(clip), []).append(round(start, 1))

    with ThreadPoolExecutor(2) as ex:  # two segments at a time
        list(ex.map(lambda c: subprocess.run(c, check=True), cmds))

    lst = os.path.join(tmp, "list.txt")
    open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
    joined = os.path.join(tmp, "joined.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", joined], check=True)

    beat, sr = make_phonk(r.randrange(10 ** 9), bars=2 * n, bpm=bpm)
    mus = os.path.join(tmp, "phonk.wav"); sf.write(mus, beat, sr)
    out = os.path.join(ROOT, "videos", f"{D}.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", joined, "-i", mus, "-filter_complex",
                    f"[0:a]volume=0.15[g];[1:a]volume=0.45,afade=t=out:st={dur - 0.6:.2f}:d=0.6[m];"
                    f"[g][m]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[a]",
                    "-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-preset", "medium", "-crf", "21",
                    "-maxrate", "6M", "-bufsize", "12M", "-c:a", "aac", "-b:a", "192k", "-t", f"{dur:.3f}",
                    "-movflags", "+faststart", out], check=True)

    recent = set()
    for f in sorted(glob.glob(os.path.join(ROOT, "gameplay", "*.json")))[-(len(TITLES) // 2):]:
        if not f.endswith(D + ".json"):
            recent.add(json.load(open(f))["title"].split(" #")[0])
    title = r.choice([t for t in TITLES if t not in recent] or TITLES) + " #roblox #rivals #shorts"
    meta = {
        "date": D, "title": title[:100],
        "description": f"{qs[0][0]}{qs[0][1].upper()}{qs[0][2:].lower()} 👀 Comenta abajo 👇 #roblox #rivals #robloxrivals #shorts #phonk",
        "tags": ["roblox", "rivals", "roblox rivals", "phonk", "shorts"],
        "bpm": bpm, "questions": qs, "segments": [[os.path.basename(c), s] for c, s in windows], "duration": round(dur, 2),
    }
    json.dump(meta, open(os.path.join(ROOT, "gameplay", f"{D}.json"), "w"), indent=1, ensure_ascii=False)
    json.dump(usage, open(up, "w"), indent=1)
    print(json.dumps(meta, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1])
