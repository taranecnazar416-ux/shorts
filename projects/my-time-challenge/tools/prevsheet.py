"""prevsheet.py out.jpg part [columns] — contact sheet of the preview pictures of one part, with the second on each"""
import glob, os, sys
from PIL import Image, ImageDraw, ImageFont
B = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "build"); n = sys.argv[2]; per = int(sys.argv[3]) if len(sys.argv) > 3 else 5; L = sorted(glob.glob(f"{B}/prev_{n}_*.jpg")); w, h = 2400 // per, 2400 // per * 9 // 16; f = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Bold.otf", 20); im = Image.new("RGB", (w * per, h * -(-len(L) // per)), (20, 20, 30)); d = ImageDraw.Draw(im)
for i, p in enumerate(L):
    x, y = i % per * w, i // per * h; im.paste(Image.open(p).resize((w, h), Image.LANCZOS), (x, y)); d.text((x + 4, y + h - 26), f"{int(p[-8:-4]) / 30:.1f}", font=f, fill=(255, 90, 255), stroke_width=3, stroke_fill=(0, 0, 0))
im.save(sys.argv[1], quality=85); print(im.size, len(L))
