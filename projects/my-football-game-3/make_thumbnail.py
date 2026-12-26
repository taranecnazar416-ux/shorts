#!/usr/bin/env python3
"""Part 3 thumbnail (1280x720): the two legends burst out of a giant phone. Rendered with Blender (Cycles), fire from a small fluid simulation.
BPY_PYTHON = a python that has the `bpy` package (pip install bpy). Usage: BPY_PYTHON=... ../../.venv/bin/python make_thumbnail.py [--quick]
Steps can be skipped with --from scene | fire | comp when their inputs already exist in build/t3."""
import os, subprocess, sys
from PIL import Image
os.chdir(os.path.dirname(os.path.abspath(__file__))); PY, BPY, Q = sys.executable, os.environ.get("BPY_PYTHON", "python3"), "--quick" in sys.argv; first = sys.argv[sys.argv.index("--from") + 1] if "--from" in sys.argv else "all"; OUT = "../../videos/my-football-game-part3-thumbnail.jpg"; T = "build/t3"; os.makedirs(T, exist_ok=True); T3 = "thumb3d/"


def together(*cmds):
    for p, c in [(subprocess.Popen(c), c) for c in cmds]:
        if p.wait(): raise SystemExit(f"failed: {c}")


if first == "all": together(["node", T3 + "tex.js"], [PY, T3 + "faces.py"], [PY, T3 + "screen.py"]); together([PY, T3 + "bake.py", "0"], [PY, T3 + "bake.py", "1"], [PY, T3 + "plate.py"])     # kits, skin, phone screen, posed characters, stadium
if first in ("all", "scene"): together([BPY, T3 + "scene.py", f"{T}/final.png", *("--w 960 --s 12 --hair .5" if Q else "--w 1920 --s 140 --hair 1 --sub 2").split()])
if first != "comp": together([PY, T3 + "fire.py"])
together([PY, T3 + "comp.py", f"{T}/final.png", f"{T}/comp.png", "1280" if Q else "1920"]); Image.open(f"{T}/comp.png").convert("RGB").resize((1280, 720), Image.LANCZOS).save(OUT if not Q else f"{T}/quick.jpg", quality=94, subsampling=0)
