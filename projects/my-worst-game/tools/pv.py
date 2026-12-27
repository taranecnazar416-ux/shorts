"""Contact sheet of preview pictures: pv.py out.jpg part [part...]"""
import glob, sys
from PIL import Image
f = [p for n in sys.argv[2:] for p in sorted(glob.glob(f"build/prev_{n}_*.jpg"))]; c = 5; o = Image.new("RGB", (400 * c, 225 * -(-len(f) // c)))
for i, p in enumerate(f): o.paste(Image.open(p).resize((400, 225), Image.LANCZOS), (i % c * 400, i // c * 225))
o.save(sys.argv[1], quality=88); print(len(f), o.size)
