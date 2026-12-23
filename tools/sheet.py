"""sheet.py out.jpg cols file... — contact sheet"""
import sys
from PIL import Image
o, c, F = sys.argv[1], int(sys.argv[2]), sys.argv[3:]; w = 1920 // c; h = w * 9 // 16
g = Image.new("RGB", (w * c, -(-len(F) // c) * h))
for i, f in enumerate(F): g.paste(Image.open(f).convert("RGB").resize((w - 2, h - 2), 3), (i % c * w, i // c * h))
g.save(o, quality=90)
