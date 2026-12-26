cd "$(dirname "$0")"; for p in 0 1 2 3; do v/bin/python render.py out/p$p.mp4 $p 4 & done; wait
printf "file p%s.mp4\n" 0 1 2 3 > out/l.txt
ffmpeg -v error -y -f concat -i out/l.txt -i out/a.wav -c:v copy -af loudnorm=I=-14:TP=-1.5:LRA=11,alimiter=limit=0.84:level=false -ar 44100 -c:a aac -b:a 192k -shortest -movflags +faststart "$1"
