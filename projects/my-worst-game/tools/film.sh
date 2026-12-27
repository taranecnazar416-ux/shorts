#!/bin/bash
# film.sh shots/r30.js N [ids…] : records the shots in Full HD, N browsers at a time (skips the ones already filmed unless ids are given)
cd "$(dirname "$0")/.."; F=$1; N=$2; shift 2; IDS="$@"; [ -z "$IDS" ] && IDS=$(node -e "const fs=require('fs');console.log(require('./$F').map(s=>s.id).filter(i=>!fs.existsSync('build/clips/'+i+'.mp4')).join(' '))")
printf '%s\n' $IDS | xargs -P $N -I{} node tools/rec.js $F {}
