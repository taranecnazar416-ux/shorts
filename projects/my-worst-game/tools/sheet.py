"""sheet.py out.jpg id... : six quick pictures of every shot, one row each"""
import sys,os
from PIL import Image,ImageDraw
ids=sys.argv[2:]; o=Image.new('RGB',(1920,180*len(ids)))
for r,i in enumerate(ids):
    for k in range(6):
        f=f'build/quick/{i}_{k}.jpg'
        if os.path.exists(f): o.paste(Image.open(f).resize((320,180)),(k*320,r*180))
    ImageDraw.Draw(o).text((5,r*180+4),i,fill=(255,255,0),stroke_width=2,stroke_fill=(0,0,0))
o.save(sys.argv[1],quality=88)
