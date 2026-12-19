"""Finish the 3D Short: original synthesized sound design + story captions + encode.

python3 tools/finish_3d_short.py <frames_dir> <out.mp4>
Frames: f_0001.png ... (24 fps, from tools/scene3d_monolith.py). Every sound is synthesized here.
"""
import subprocess, sys, os, tempfile, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

FR, OUT = sys.argv[1], sys.argv[2]
SR, DUR, FPS = 48000, 10.0, 24
T_HIT, T_RISE0, T_RISE1 = 62 / FPS, 140 / FPS, 228 / FPS
FONT = os.path.join(os.path.dirname(__file__), "assets", "InterDisplay-Black.otf")
rng = np.random.default_rng(647)
n = int(SR * DUR)
t = np.arange(n) / SR


def lowpass(x, fc):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(X / np.sqrt(1 + (f / fc) ** 4), len(x))


def bandpass(x, lo, hi):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    X[(f < lo) | (f > hi)] = 0
    return np.fft.irfft(X, len(x))


def env(a, b, rise=0.05, fall=0.3):
    e = np.clip((t - a) / rise, 0, 1) * np.clip((b - t) / fall, 0, 1)
    return e * (t >= a)


def reverb(x, decay=2.2, mix=0.35):
    m = int(SR * decay)
    ir = rng.standard_normal(m) * np.exp(-np.arange(m) / SR * 6.9 / decay)
    ir = lowpass(np.pad(ir, (0, 0)), 5000)[:m]
    w = np.fft.irfft(np.fft.rfft(x, len(x) + m) * np.fft.rfft(ir, len(x) + m))[: len(x)]
    return x + mix * w / (np.abs(w).max() + 1e-9) * np.abs(x).max()


L = np.zeros(n); R = np.zeros(n)

# ocean: slow surging filtered noise, stereo
for ch, seed in ((L, 1), (R, 2)):
    r = np.random.default_rng(seed)
    surf = lowpass(r.standard_normal(n), 700) * (0.55 + 0.45 * np.sin(2 * np.pi * 0.17 * t + seed) ** 2)
    ch += surf * 0.05

# meteor whoosh: rising band of noise + descending tone, ends at impact
wh = rng.standard_normal(n)
prog = np.clip(t / T_HIT, 0, 1)
w_env = prog ** 2.5 * (t < T_HIT)
whoosh = bandpass(wh, 300, 6000) * w_env
tone = np.sin(2 * np.pi * np.cumsum(900 - 650 * prog) / SR) * w_env * 0.25
L += (whoosh * (1 - 0.4 * prog) + tone) * 0.5
R += (whoosh * (0.6 + 0.4 * prog) + tone) * 0.5

# impact: sub drop + noise crack + rumble tail
dt = np.clip(t - T_HIT, 0, None); on = t >= T_HIT
sub = np.sin(2 * np.pi * np.cumsum(np.where(on, 30 + 90 * np.exp(-dt * 7), 0)) / SR) * np.exp(-dt * 1.4) * on
crack = bandpass(rng.standard_normal(n), 80, 9000) * np.exp(-dt * 9) * on
rumble = lowpass(rng.standard_normal(n), 120) * np.exp(-dt * 0.8) * on * 3
boom = np.tanh(1.8 * (sub * 1.0 + crack * 0.7 + rumble * 0.5))
boom = reverb(boom, 3.0, 0.5)
L += boom * 0.9; R += boom * 0.9

# glow shimmer: detuned high sines that breathe, after impact
sh = np.zeros(n)
for f0, ph in ((1318.5, 0), (1760, 1), (1975.5, 2), (2637, 3)):
    sh += np.sin(2 * np.pi * f0 * t + ph) * (0.5 + 0.5 * np.sin(2 * np.pi * (0.7 + ph * 0.13) * t))
sh *= env(T_HIT + 0.3, DUR, 1.2, 0.6) * 0.02
L += reverb(sh, 2.5, 0.6); R += reverb(np.roll(sh, 900), 2.5, 0.6)

# heartbeat pulses between impact and rise
for k in range(4):
    tb = T_HIT + 0.9 + k * 0.62
    for o, a in ((0, 1.0), (0.17, 0.7)):
        d = np.clip(t - tb - o, 0, None); m = t >= tb + o
        p = np.sin(2 * np.pi * 52 * d) * np.exp(-d * 14) * m * a * 0.45
        L += p; R += p

# the rise: low brass-like "braaam" (stacked saws, opening filter), crescendo into the final hit
saw = lambda f: 2 * ((t * f) % 1) - 1
chord = saw(36.7) + saw(36.9) * 0.9 + saw(55.0) * 0.7 + saw(73.4) * 0.5 + saw(87.3) * 0.35
rise = env(T_RISE0, DUR, T_RISE1 - T_RISE0, 0.4) ** 1.5
op = np.clip((t - T_RISE0) / (T_RISE1 - T_RISE0), 0, 1)
braam = 0.6 * lowpass(chord, 180) + 0.4 * lowpass(chord, 900) * op
braam = np.tanh(braam * 1.4) * rise * 0.55
L += reverb(braam, 2.0, 0.3); R += reverb(np.roll(braam, 300), 2.0, 0.3)

# final hit when the spire stops
d2 = np.clip(t - T_RISE1, 0, None); m2 = t >= T_RISE1
hit = np.sin(2 * np.pi * np.cumsum(np.where(m2, 40 + 60 * np.exp(-d2 * 10), 0)) / SR) * np.exp(-d2 * 1.6) * m2
hit += bandpass(rng.standard_normal(n), 2000, 12000) * np.exp(-d2 * 3) * m2 * 0.3
hit = reverb(hit, 2.5, 0.5)
L += hit; R += hit

mix = np.stack([L, R], 1)
mix *= np.clip((DUR - t) / 0.35, 0, 1)[:, None]  # tail fade
mix = np.tanh(mix / np.abs(mix).max() * 1.6) * 0.93
tmp = tempfile.mkdtemp()
wav = os.path.join(tmp, "a.wav")
with wave.open(wav, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mix * 32767).astype("<i2").tobytes())

# ---------- captions (1080x1920 transparent PNGs) ----------
W, H = 1080, 1920


def caption(lines, size, path, y, color=(255, 255, 255)):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    font = ImageFont.truetype(FONT, size)
    dr = ImageDraw.Draw(im)
    yy = y
    boxes = []
    for ln in lines:
        bw = dr.textbbox((0, 0), ln, font=font)
        boxes.append((ln, (W - (bw[2] - bw[0])) // 2, yy))
        yy += int(size * 1.15)
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ds = ImageDraw.Draw(sh)
    for ln, x, yy in boxes:
        ds.text((x, yy + 6), ln, font=font, fill=(0, 0, 0, 200))
    sh = sh.filter(ImageFilter.GaussianBlur(12))
    for ln, x, yy in boxes:
        dr.text((x, yy), ln, font=font, fill=color + (255,), stroke_width=4, stroke_fill=(0, 0, 0, 255))
    Image.alpha_composite(sh, im).save(path)


caps = [
    (["6:47 PM.", "SOMETHING FELL", "FROM THE SKY..."], 92, 330, (255, 255, 255), 0.15, 2.55),
    (["THEN THE OCEAN", "STARTED GLOWING."], 92, 330, (120, 240, 255), 2.75, 5.75),
    (["IT WASN'T", "A METEOR."], 118, 300, (255, 255, 255), 6.0, 9.2),
    (["PART 2?"], 110, 1690, (120, 240, 255), 9.25, 10.0),
]
inputs, chain, last = [], [], "[bg]"
for i, (lines, size, y, col, a, b) in enumerate(caps):
    p = os.path.join(tmp, f"c{i}.png")
    caption(lines, size, p, y, col)
    inputs += ["-loop", "1", "-t", str(DUR), "-i", p]
    fi = f"[{i + 2}:v]format=rgba,fade=in:st={a}:d=0.18:alpha=1,fade=out:st={b - 0.18}:d=0.18:alpha=1[c{i}]"
    chain.append(fi)
    chain.append(f"{last}[c{i}]overlay=0:0:enable='between(t,{a},{b})'[v{i}]")
    last = f"[v{i}]"

# upscale render to 1080x1920, gentle sharpen, punch-in at impact, slight vignette + grain
pre = (f"[0:v]scale=1080:1920:flags=lanczos,unsharp=5:5:0.6,"
       f"zoompan=z='if(between(in,{62},{70}),1.06-0.06*(in-62)/8,1)':d=1:s=1080x1920:fps={FPS},"
       f"vignette=PI/5,noise=alls=4:allf=t,format=yuv420p[bg]")
fc = ";".join([pre] + chain)
cmd = (["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(FR, "f_%04d.png"), "-i", wav]
       + inputs + ["-filter_complex", fc, "-map", last, "-map", "1:a", "-t", str(DUR),
                   "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-pix_fmt", "yuv420p",
                   "-af", "loudnorm=I=-14:TP=-1.0:LRA=11", "-ar", "48000", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", OUT])
subprocess.run(cmd, check=True)
print("wrote", OUT)
