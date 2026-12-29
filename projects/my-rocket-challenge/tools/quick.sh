#!/bin/bash
# quick.sh shots/r10.js out.jpg id1 id2 ... : quick previews of the given shots, four browsers at a time, on one contact sheet
cd "$(dirname "$0")/.."; F=$1; O=$2; shift 2; L=$(mktemp); printf '%s\n' "$@" | SIZE=${SIZE:-800x450} xargs -P 4 -I{} sh -c "timeout 110 node tools/rec.js $F {} --quick 2>&1" > $L; grep -v '^    at' $L | cut -c1-260 | head -${LINES_MAX:-30}; python3 tools/sheet.py $O "$@"
