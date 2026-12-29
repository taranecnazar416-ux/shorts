#!/bin/bash
# one.sh shots.js id... : quick pictures (6 of every shot), 4 at a time
cd "$(dirname "$0")/.."; F=$1; shift; printf '%s\n' "$@" | xargs -P4 -I{} timeout 170 node tools/rec.js $F {} --quick
