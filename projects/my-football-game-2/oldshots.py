"""Close-up of the part 1 player, rendered with the part 1 engine (for the before / after jokes)."""
import json, math, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); OLD = os.path.join(HERE, "..", "my-football-game", "web")
out = os.path.join(HERE, "build", "3d"); os.makedirs(out, exist_ok=True)
fr = []
for f in range(250):
    t = f / 30; a = 1.9 - t * 0.17; r = 4.3 - 1.3 * min(1, max(0, (t - 3.4) / 1.2)); lh = 1.25 + 0.75 * min(1, max(0, (t - 3.4) / 1.2))
    p = [[2, 34, 0, 0, 0, 0, 0, 0]] + [[20 + 9 * i, 12 + 3 * i, 0, 0, i, 0, 0, 0] for i in range(11)]
    p[3] = [52.5, 40, math.pi / 2, 0, 0, 0, 0, 0]
    fr.append(dict(t=t + 2, cam=dict(p=[52.5 + r * math.cos(a), lh + 0.15, 40 + r * math.sin(a)], l=[52.5, lh, 40], fov=33), p=p, b=[53.4, 40.6, 0, 0], u=-1, rain=0, hype=0.4))
j = os.path.join(out, "old_turn.json"); json.dump(dict(style="pro", frames=fr), open(j, "w"))
subprocess.run(["node", os.path.join(OLD, "render.js"), j, os.path.join(out, "old_turn.mp4"), os.path.join(out, "old_turn.scr.json")], check=True)
