#!/bin/bash
# The whole thumbnail, step by step: make.sh <python with bpy> <python with shapely + fonttools> <python with numpy, scipy, Pillow> [width] [samples]
# Real pieces of the three games -> build/t3 and build/quick, 3D render in Blender Cycles -> build/thumb, all put together -> ../../videos/my-time-challenge-thumbnail.jpg
set -e; BL=$1; GEO=$2; PY=$3; W=${4:-1920}; N=${5:-64}; cd "$(dirname "$0")/.."; O=build/thumb; mkdir -p $O
node thumb/export.js; node tools/rec.js thumb/stills.js t10,t30b --quick; $GEO thumb/title.py
$BL thumb/scene.py $O/m.png --w $W --only mist > $O/m.log 2>&1; $BL thumb/scene.py $O/c.png --w $W --s $N --only robot > $O/c.log 2>&1
$BL thumb/scene.py $O/b.png --w $W --s $N --only dragon > $O/b.log 2>&1; $BL thumb/letters.py $O/let.png --w $W --s $N > $O/let.log 2>&1; $BL thumb/scene.py $O/a.png --w $W --s $N > $O/a.log 2>&1
$PY thumb/comp.py $O ../../videos/my-time-challenge-thumbnail.jpg $W; echo thumbnail ready
