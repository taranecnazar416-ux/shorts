"""Three cards next to each other with the times on them.  python simple_comp.py <name> <out.jpg> [short|long]"""
import os, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..")); B = os.path.join(HERE, "..", "build"); import ui
name, out = sys.argv[1:3]; long_ = "long" in sys.argv; K = 2; W, H, G = 1920 * K, 1080 * K, 20 * K; pw = (W - 4 * G) // 3; ph = H - 2 * G; im = Image.new("RGB", (W, H), (255, 255, 255)); INK = (12, 10, 36)
for i, (k, big, small) in enumerate(((10, "10", "MIN"), (30, "30", "MIN"), (60, "1", "HOUR"))):
    x = G + i * (pw + G); p = Image.open(os.path.join(B, f"{name}{k}.png")).convert("RGB").resize((pw, ph), Image.LANCZOS); m = Image.new("L", (pw, ph), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, pw - 1, ph - 1], 46 * K, fill=255)
    parts = [(big + " ", 215), (small, 215 if small == "MIN" else 178)] if long_ else [(big + ("m" if small == "MIN" else "h"), 400)]
    if long_:                                             # one line that fills the card
        t = f"{big} {small}"; s = 100 * K; f = ImageFont.truetype(ui.FONTS["k"], s); s = int(s * (pw - 90 * K) / f.getlength(t)); y = 0.165
    else:                                                 # the same letter size on every card, as big as fits
        t = parts[0][0]; s = 100 * K; s = int(s * (pw - 96 * K) / ImageFont.truetype(ui.FONTS["k"], s).getlength("30m")); y = .175
    f = ImageFont.truetype(ui.FONTS["k"], s); q = Image.new("RGBA", (pw, ph), (0, 0, 0, 0)); d = ImageDraw.Draw(q); bb = d.textbbox((0, 0), t, font=f, anchor="mm"); c = (pw // 2 - (bb[0] + bb[2]) // 2, int(ph * y)); d.text((c[0], c[1] + 10 * K), t, font=f, fill=INK + (255,), anchor="mm", stroke_width=14 * K, stroke_fill=INK + (255,)); d.text(c, t, font=f, fill=(255, 255, 255, 255), anchor="mm", stroke_width=14 * K, stroke_fill=INK + (255,)); d.text(c, t, font=f, fill=(255, 255, 255, 255), anchor="mm")
    p.paste(q, (0, 0), q); im.paste(p, (x, G), m)
im = im.resize((1920, 1080), Image.LANCZOS); im.save(out, quality=95); print(im.size)
