"""Quick check: renders a few frames of every 3D shot into contact sheets. stills.py [parts] [--at=0.25,0.8]"""
import sys; sys.argv, A = sys.argv[:1], sys.argv[1:]
from make_video import *
ns = [int(x) if x.isdigit() else x for a in A if not a.startswith("--") for x in a.split(",")] or [n for n in SEQ if layers(n)]
at = next(([float(x) for x in a[5:].split(",")] for a in A if a.startswith("--at=")), [0.25, 0.8])
keys = next((a[7:].split(",") for a in A if a.startswith("--keys=")), None)
out = os.path.join(BUILD, "stills"); os.makedirs(out, exist_ok=True)
with ProcessPoolExecutor(4) as ex: list(ex.map(export, ns))
jobs, names = {}, []
for n in ns:
    for q in layers(n):
        if keys and q.key not in keys: continue
        d = json.load(open(os.path.join(B3D, q.key + ".json"))); k = json.dumps(d["cfg"])
        for u in at:
            f = os.path.join(out, f"{q.key}_{u}.jpg"); names.append(f); jobs.setdefault(k, dict(cfg=d["cfg"], frames=[]))["frames"].append(dict(state=d["frames"][min(len(d["frames"]) - 1, int(u * len(d["frames"])))], out=f))
J = sorted(jobs.values(), key=lambda j: -len(j["frames"])); B_ = [[] for _ in range(4)]
for j in J: min(B_, key=lambda b: sum(len(x["frames"]) * 1.5 + 6 for x in b)).append(j)
P = []
for i, b in enumerate(B_):
    if b: json.dump(b, open(f"{out}/j{i}.json", "w")); P.append(subprocess.Popen(["node", "still.js", f"{out}/j{i}.json"], cwd=os.path.join(HERE, "web"), stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True))
for p in P: print("\n".join(l for l in p.communicate()[1].splitlines() if "GPU stall" not in l))
for s in range(0, len(names), 30):
    c = names[s:s + 30]; g = Image.new("RGB", (5 * 400, -(-len(c) // 5) * 240))
    for i, f in enumerate(c):
        im = Image.open(f).convert("RGB"); im.thumbnail((398, 225)); g.paste(im, (i % 5 * 400, i // 5 * 240)); ImageDraw.Draw(g).text((i % 5 * 400 + 4, i // 5 * 240 + 226), os.path.basename(f)[:-4], fill=WHITE)
    g.save(f"{out}/sheet{s // 30}.jpg", quality=88)
print(len(names), "frames")
