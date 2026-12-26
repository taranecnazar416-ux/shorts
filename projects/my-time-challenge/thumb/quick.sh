#!/bin/bash
# quick look at the four layers (world, dragon, robot, distance): quick.sh <blender python> <folder> <width> <samples> [extra options]
B=$1; O=$2; W=$3; N=$4; shift 4; cd "$(dirname "$0")/.."; $B thumb/scene.py $O/a.png --w $W --s $N --t 2 "$@" > $O/a.log 2>&1 & $B thumb/scene.py $O/b.png --w $W --s $N --t 1 --only dragon "$@" > $O/b.log 2>&1 & $B thumb/scene.py $O/c.png --w $W --s $N --t 1 --only robot "$@" > $O/c.log 2>&1 & $B thumb/scene.py $O/m.png --w $W --s 8 --t 1 --only mist "$@" > $O/m.log 2>&1 & wait; grep -h "Error:\|line " $O/[abcm].log; exit 0
