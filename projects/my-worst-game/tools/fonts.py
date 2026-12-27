import glob
from fontTools.ttLib import TTFont
for k,w,o in (("titan-one","400","Titan"),("fredoka","700","Fredoka"),("gochi-hand","400","Gochi")):
    f=glob.glob(f"/tmp/claude-0/s/994247666332/scratchpad/fnts/fontsource-{k}-*/package/files/{k}-latin-{w}-normal.woff2")[0]; t=TTFont(f); t.flavor=None; t.save(f"/home/user/shorts/projects/my-worst-game/fonts/{o}.ttf"); print(o,len(t.getGlyphOrder()))
