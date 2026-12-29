"""Fast check before the big render: finished pictures (3D still + graphics + captions). quick.py 1,2,3 [step seconds] | quick.py 7@3.2,4.5"""
import glob, sys; A = sys.argv[1:]; sys.argv = sys.argv[:1]
from make_video import *
out = os.path.join(BUILD, "quick"); os.makedirs(out, exist_ok=True); step = float(A[1]) if len(A) > 1 and "@" not in A[1] else 0.9; W_LIST = []
for a in A:
    if "@" in a:
        n, ts = a.split("@"); W_LIST += [(int(n), float(x)) for x in ts.split(",")]
if not W_LIST:
    W_LIST = [(int(n), round((j + .5) * step, 2)) for n in A[0].split(",") for j in range(int(DUR[int(n)] / step))]
def shot(n, t): return next((q for q in SC[n] if q.t0 <= t < q.t1), SC[n][-1])
for n in {n for n, _ in W_LIST}: layers(n)
jobs = {}
for n, t in W_LIST:
    q = shot(n, t); f = f"{out}/raw_{n}_{t}.jpg"
    if isinstance(q, R):
        cfg = dict(style=q.style, cast=q.cast, **q.cfg, **({"size": q.size} if q.size else {})); jobs.setdefault(json.dumps(cfg), dict(cfg=cfg, frames=[]))["frames"].append(dict(state=q.fn(q.t_in + t - q.t0), out=f))
B_ = [[] for _ in range(4)]
for f_ in glob.glob(f"{out}/raw_*"): os.remove(f_)
for j in sorted(jobs.values(), key=lambda j: -len(j["frames"])): min(B_, key=lambda b: sum(len(x["frames"]) * 1.5 + 5 for x in b)).append(j)
P = []
for i, b in enumerate(B_):
    if b: json.dump(b, open(f"{out}/j{i}.json", "w")); P.append(subprocess.Popen(["node", "still.js", f"{out}/j{i}.json"], cwd=os.path.join(HERE, "web"), stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True))
for p in P:
    e = [l for l in p.communicate()[1].splitlines() if "GPU stall" not in l]; print("\n".join(e[:5])) if e else None
def fin(x):
    n, t = x; q = shot(n, t)
    if isinstance(q, B): img = q.fn(t)
    elif isinstance(q, V): img = Clip(q.path, q.ss + (t - q.t0) * q.speed).next()
    else: img = Image.open(f"{out}/raw_{n}_{t}.jpg").convert("RGB")
    r = OV[n](img, t, {}, lambda *a: None); img = r if r is not None else img
    if img.size != (W, H): img = img.resize((W, H), Image.LANCZOS)
    captions(img, n, t); f = f"{out}/fin_{n}_{t}.jpg"; img.convert("RGB").save(f, quality=90); return f
for q_ in glob.glob(f"{out}/q*.jpg"): os.remove(q_)
with ProcessPoolExecutor(4) as ex: names = list(ex.map(fin, W_LIST))
for s in range(0, len(names), 20):
    c = names[s:s + 20]; g = Image.new("RGB", (4 * 482, -(-len(c) // 4) * 290))
    for i, f in enumerate(c):
        g.paste(Image.open(f).resize((480, 270), Image.LANCZOS), (i % 4 * 482, i // 4 * 290)); ImageDraw.Draw(g).text((i % 4 * 482 + 4, i // 4 * 290 + 274), os.path.basename(f)[4:-4], fill=WHITE)
    g.save(f"{out}/q{s // 20}.jpg", quality=88)
print(len(names), "ok")
