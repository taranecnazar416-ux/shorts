#!/usr/bin/env python3
"""Stadium behind everything (our own game engine): half blue, half red crowd -> build/t3/plate.png"""
import json, os, subprocess, sys
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); os.chdir(R); sys.path.insert(0, R)
from shots3 import *
json.dump([dict(cfg=dict(style="night", cast=LEG, size=[1920, 1080]), frames=[dict(state=st(1, cam([52.5, 3.2, 58], [52.5, 14.5, -10], 44), [], ex=1.5, hype=1, lights=1), out=os.path.abspath("build/t3/plate.png"))])], open("build/t3/plate.json", "w"))
subprocess.run(["node", "still.js", "../build/t3/plate.json"], cwd="web", check=True, stderr=subprocess.DEVNULL)
