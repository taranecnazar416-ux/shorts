"""Finish "6:47 PM – Part 2": original synthesized sound design + captions + encode (20 s).

python3 tools/finish_part2.py <frames_dir> <out.mp4>
Frames f_0001.png ... f_0480.png from tools/scene3d_part2.py (24 fps). Every sound is synthesized here.
"""
import subprocess, sys, os, tempfile, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

FR, OUT = sys.argv[1], sys.argv[2]
SR, DUR, FPS = 48000, 20.0, 24
T_STOP, T_STAND, T_TOUCH, T_BLAST, T_END = 190 / FPS, 200 / FPS, 253 / FPS, 340 / FPS, 421 / FPS
FONT = os.path.join(os.path.dirname(__file__), "assets", "InterDisplay-Black.otf")
rng = np.random.default_rng(2)
n = int(SR * DUR)
t = np.arange(n) / SR


def spec_filter(x, fn):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(X * fn(f), len(x))


lowpass = lambda x, fc: spec_filter(x, lambda f: 1 / np.sqrt(1 + (f / fc) ** 4))
bandpass = lambda x, lo, hi: spec_filter(x, lambda f: ((f > lo) & (f < hi)).astype(float))


def env(a, b, rise=0.05, fall=0.3):
    return np.clip((t - a) / rise, 0, 1) * np.clip((b - t) / fall, 0, 1) * (t >= a)


def reverb(x, decay=2.2, mix=0.35):
    m = int(SR * decay)
    ir = lowpass(rng.standard_normal(m) * np.exp(-np.arange(m) / SR * 6.9 / decay), 5000)
    w = np.fft.irfft(np.fft.rfft(x, len(x) + m) * np.fft.rfft(ir, len(x) + m))[: len(x)]
    return x + mix * w / (np.abs(w).max() + 1e-9) * np.abs(x).max()


def after(t0):
    return np.clip(t - t0, 0, None), t >= t0


L = np.zeros(n); R = np.zeros(n)
duck = 1 - 0.85 * env(T_BLAST - 0.25, T_BLAST + 0.02, 0.15, 0.01)  # breath of silence before the blast

# ocean
for ch, seed in ((L, 1), (R, 2)):
    r = np.random.default_rng(seed)
    ch += lowpass(r.standard_normal(n), 650) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.15 * t + seed) ** 2) * 0.05

# outboard motor until the boat stops
f_m = 38 + 3 * np.sin(2 * np.pi * 0.7 * t)
ph = np.cumsum(f_m) / SR
motor = (np.sign(np.sin(2 * np.pi * ph)) * 0.5 + np.sin(4 * np.pi * ph) * 0.3)
motor = lowpass(motor, 900) * env(0, T_STOP + 0.4, 0.3, 1.0) * (0.10 - 0.04 * np.clip(t / T_STOP, 0, 1))
L += motor; R += motor * 0.8

# tension drone that grows toward the touch
drone = (np.sin(2 * np.pi * 55 * t) + 0.6 * np.sin(2 * np.pi * 82.4 * t + 1) + 0.3 * np.sin(2 * np.pi * 110.3 * t))
drone *= env(1.0, T_BLAST, 6.0, 0.2) * 0.12 * (0.6 + 0.4 * np.clip((t - 4) / 7, 0, 1))
L += drone; R += np.roll(drone, 200)

# boat creaks when he stands
for k, tc in enumerate((T_STAND, T_STAND + 0.35, T_STAND + 0.8)):
    d, m = after(tc)
    cr = bandpass(rng.standard_normal(n), 200, 1400) * np.exp(-d * 18) * m * 0.25
    L += cr; R += cr * 0.7

# the touch: crystalline chord + sub thump, then heartbeat
d, m = after(T_TOUCH)
ping = sum(np.sin(2 * np.pi * f * t) * a for f, a in ((1046.5, 1), (1568, 0.7), (2093, 0.5), (3136, 0.3)))
ping = reverb(ping * np.exp(-d * 1.2) * m * 0.12, 3.5, 0.8)
thump = np.sin(2 * np.pi * np.cumsum(np.where(m, 40 + 80 * np.exp(-d * 9), 0)) / SR) * np.exp(-d * 3) * m * 0.7
L += ping + thump; R += np.roll(ping, 400) + thump
for k in range(5):
    tb = T_TOUCH + 0.7 + k * 0.6
    for o, a in ((0, 1.0), (0.16, 0.65)):
        d, m = after(tb + o)
        hb = np.sin(2 * np.pi * 50 * d) * np.exp(-d * 13) * m * a * 0.4
        L += hb; R += hb

# rising whine into the blast
pr = np.clip((t - (T_TOUCH + 0.8)) / (T_BLAST - T_TOUCH - 0.8), 0, 1)
whine = np.sin(2 * np.pi * np.cumsum(1500 + 4500 * pr ** 2) / SR) * pr ** 2 * (t < T_BLAST) * 0.05
L += whine; R += whine

L *= duck; R *= duck

# blast: sub drop + crack + rumble, long tail
d, m = after(T_BLAST)
sub = np.sin(2 * np.pi * np.cumsum(np.where(m, 28 + 110 * np.exp(-d * 6), 0)) / SR) * np.exp(-d * 0.9) * m
crack = bandpass(rng.standard_normal(n), 80, 11000) * np.exp(-d * 7) * m
rumble = lowpass(rng.standard_normal(n), 110) * np.exp(-d * 0.55) * m * 3
boom = reverb(np.tanh(2.0 * (sub + 0.8 * crack + 0.5 * rumble)), 3.5, 0.5)
L += boom; R += boom

# beam hum while the light goes up
beam = sum(np.sin(2 * np.pi * f * t + i) for i, f in enumerate((73.4, 110, 146.8, 220.3, 293.7)))
beam *= (1 + 0.3 * np.sin(2 * np.pi * 6 * t)) * env(T_BLAST + 0.15, T_END, 0.6, 0.6) * 0.06
L += reverb(beam, 2.0, 0.4); R += reverb(np.roll(beam, 500), 2.0, 0.4)

# aftermath: near silence, water lapping, eerie detuned tone, final low hit for "PART 3?"
lap = bandpass(rng.standard_normal(n), 300, 2500) * (np.sin(2 * np.pi * 0.9 * t) > 0.6) * env(T_END, DUR, 0.5, 0.3)
eerie = (np.sin(2 * np.pi * 220 * t) + np.sin(2 * np.pi * 221.7 * t)) * env(T_END + 0.2, DUR, 1.0, 0.4) * 0.03
L += lap * 0.06 + reverb(eerie, 3, 0.6); R += np.roll(lap, 900) * 0.06 + reverb(eerie, 3, 0.6)
d, m = after(19.0)
fin = reverb(np.sin(2 * np.pi * np.cumsum(np.where(m, 35 + 50 * np.exp(-d * 8), 0)) / SR) * np.exp(-d * 1.5) * m,
             2.5, 0.5) * 0.9
L += fin; R += fin

mix = np.stack([L, R], 1)
mix *= np.clip((DUR - t) / 0.3, 0, 1)[:, None]
mix = np.tanh(mix / np.abs(mix).max() * 1.6) * 0.93
tmp = tempfile.mkdtemp()
wav = os.path.join(tmp, "a.wav")
with wave.open(wav, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mix * 32767).astype("<i2").tobytes())

# ---------- captions ----------
W, H = 1080, 1920


def caption(lines, size, path, y, color):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    font = ImageFont.truetype(FONT, size)
    dr = ImageDraw.Draw(im)
    boxes, yy = [], y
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


WHITE, CYAN = (255, 255, 255), (120, 240, 255)
caps = [
    (["PART 2", "DAY 2. THEY SENT", "A TEAM."], 88, 300, WHITE, 0.15, 4.9),
    (["RULE #1:", "DON'T TOUCH IT."], 100, 300, WHITE, 5.1, 9.95),
    (["HE TOUCHED IT."], 104, 300, CYAN, 10.6, 12.05),
    (["IT TOUCHED BACK."], 104, 300, CYAN, 12.2, 14.1),
    (["THE SKY OPENED."], 104, 300, WHITE, 14.35, 17.45),
    (["ONLY HIS HELMET", "CAME BACK."], 96, 300, WHITE, 17.6, 20.0),
    (["PART 3?"], 110, 1690, CYAN, 19.0, 20.0),
]
inputs, chain, last = [], [], "[bg]"
for i, (lines, size, y, col, a, b) in enumerate(caps):
    p = os.path.join(tmp, f"c{i}.png")
    caption(lines, size, p, y, col)
    inputs += ["-loop", "1", "-t", str(DUR), "-i", p]
    chain.append(f"[{i + 2}:v]format=rgba,fade=in:st={a}:d=0.15:alpha=1,fade=out:st={b - 0.15}:d=0.15:alpha=1[c{i}]")
    chain.append(f"{last}[c{i}]overlay=0:0:enable='between(t,{a},{b})'[v{i}]")
    last = f"[v{i}]"

# upscale, sharpen, white flash + punch-in on the blast, vignette, film grain
fb = 340
pre = (f"[0:v]scale=1080:1920:flags=lanczos,unsharp=5:5:0.6,"
       f"zoompan=z='if(between(in,{fb - 1},{fb + 10}),1.07-0.07*(in-{fb - 1})/11,1)':d=1:s=1080x1920:fps={FPS},"
       f"eq=brightness='if(between(n,{fb - 1},{fb + 3}),0.35-0.08*(n-{fb - 1}),0)':eval=frame,"
       f"vignette=PI/5,noise=alls=4:allf=t,format=yuv420p[bg]")
cmd = (["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(FR, "f_%04d.png"), "-i", wav]
       + inputs + ["-filter_complex", ";".join([pre] + chain), "-map", last, "-map", "1:a", "-t", str(DUR),
                   "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p",
                   "-af", "loudnorm=I=-14:TP=-1.0:LRA=11", "-ar", "48000", "-c:a", "aac", "-b:a", "192k",
                   "-movflags", "+faststart", OUT])
subprocess.run(cmd, check=True)
print("wrote", OUT)
