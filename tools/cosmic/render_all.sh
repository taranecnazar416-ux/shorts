#!/bin/bash
# render_all.sh BLENDER ASSETS OUTDIR : renders every chunk, one thread per process; restart-safe (skips finished chunks)
HERE=$(cd "$(dirname "$0")" && pwd); export COSMIC_ASSETS=$2; mkdir -p "$3/log"
run() { L="$5/log/$3_$4.log"; [ -f "$L.ok" ] && exit 0
  "$1" -b -t 1 -P "$2/shots.py" -- $3 "$5" 576 7 $4 >"$L" 2>&1 </dev/null && ! grep -q Traceback "$L" && touch "$L.ok" || echo "FAILED $3 $4"; }
export -f run
for c in "E 391-427" "E 427-463" "F 463-496" "F 496-529" "J 758-788" "J 788-819" "B 124-156" "B 156-190" "B 190-222" "C 222-253" "C 253-285" "C 285-316" \
 "H 612-648" "H 648-685" "A 0-42" "A 42-84" "A 84-124" "D 316-353" "D 353-391" "G 529-570" "G 570-612" "I 685-721" "I 721-758"; do echo $c; done |
 xargs -P "$(nproc)" -L1 bash -c 'run "$0" "$1" "$3" "$4" "$2"' "$1" "$HERE" "$3"
echo "frames: $(ls "$3"/f*.png | wc -l)"
