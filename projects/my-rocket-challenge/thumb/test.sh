#!/bin/bash
# usage: test.sh <name> [width] [samples] ; renders the picture, the city behind it and the masks
D=/home/user/shorts/projects/my-rocket-challenge; PY=/tmp/claude-0/s/994247666332/scratchpad/blv/bin/python; cd $D/thumb
timeout 1500 nice -n 3 $PY scene.py ../build/$1.png ${2:-640} ${3:-20} 2>&1 | tail -1 &
(timeout 300 nice -n 3 $PY scene.py ../build/$1.png ${2:-640} 8 city 2>&1 | tail -1; timeout 300 nice -n 3 $PY scene.py ../build/$1.png ${2:-640} 8 masks 2>&1 | tail -1) &
wait
