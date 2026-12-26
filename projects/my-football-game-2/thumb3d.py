"""3D frames for the part 2 thumbnail -> build/thumb/*.jpg"""
import json, os, subprocess
from shots import *
from shots import TEAM
T = "build/thumb"; os.makedirs(T, exist_ok=True)
def lift(c, dof, conf=1.0, t=1.7):
    d = huddle_lift(t, 3.0, 0, conf); d["cam"] = c; d["dof"] = dof; return d
F = []
def hero(c, act, x=52.5, u=1, mates=True, dof=(2.6, .5), conf=.35, d=PI / 2):
    s = lift(c, list(dof), conf); s["a"] = [[0, x, 40, d, 0, 0, act, u, 1]] + ([[j, 52.5 + dx, 40 - 2.6 - (j % 2) * .8, PI / 2, 0, 0, "jump", 1.7 + j * .37, 1] for j, dx in ((1, -1.9), (2, -.6), (3, 1.0), (4, 2.3), (5, -3.3), (6, 3.6))] if mates else [])
    s["ex"] = 1.55; return s
for n, act, u in (("n1", None, 0), ("n2", "crossed", .5)):
    s = hero(cam([52.3, 1.68, 41.55], [52.12, 1.66, 40], 32, -3), act, u=u, mates=False, dof=(1.5, .7), conf=.7, d=PI / 2 + .12); s["trophy"] = dict(p=[53.0, 1.18, 40.1], r=.5, s=1.35); F.append((n, s))
cfg = dict(style="night", cast=TEAM)
json.dump([dict(cfg=cfg, frames=[dict(state=s, out=os.path.abspath(f"{T}/{n}.jpg")) for n, s in F])], open(f"{T}/j.json", "w"))
print(subprocess.run(["node", "still.js", os.path.abspath(f"{T}/j.json")], cwd="web", capture_output=True, text=True).stdout)
