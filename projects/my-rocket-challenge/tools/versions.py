"""Puts every saved moment of a round together again (newest copy of each file at that second) in build/versions/<round>_<second>/ so it can be filmed."""
import os, re, shutil, sys
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); rnd = sys.argv[1]; D = os.path.join(R, "rounds", rnd, "snaps"); fs = sorted(os.listdir(D)); times = sorted({f[:4] for f in fs}); out = []
for t in times:
    got = {}
    for f in fs:
        if f[:4] <= t: got[f[5:]] = f
    if "index.html" not in got: continue
    V = os.path.join(R, "build", "versions", f"{rnd}_{t}"); os.makedirs(V, exist_ok=True); out.append(t)
    for n, f in got.items(): shutil.copyfile(os.path.join(D, f), os.path.join(V, n))
    B = os.path.join(R, "build", "models", rnd)
    if os.path.isdir(B):
        for f in sorted(os.listdir(B)):
            if f[:4] <= t: shutil.copyfile(os.path.join(B, f), os.path.join(V, f[5:]))
print(rnd, " ".join(out))
