#!/bin/bash
# shots4.sh round out.jpg "js" "js" ... : like look.js, but every snippet runs in its own browser at the same time (4 at once) — for slow scenes
cd "$(dirname "$0")/.."; R=$1; O=$2; shift 2; T=$(mktemp -d); i=0; for s in "$@"; do printf '%s' "$s" > $T/$i.js; i=$((i+1)); done
seq 0 $((i-1)) | xargs -P 4 -I{} sh -c "timeout 100 node tools/look.js $R --size ${SIZE:-960x540} --t ${TT:-4} --out $T/{}.jpg \"\$(cat $T/{}.js)\" 2>&1 | grep -v '^/tmp' | sed 's/^/[{}] /' | cut -c1-420"
montage $(for k in $(seq 0 $((i-1))); do echo $T/$k.jpg; done) -tile ${COLS:-3}x -geometry +3+3 -quality 88 $O; rm -r $T
