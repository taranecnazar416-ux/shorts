# Cosmic Christmas lyric Short (Blender)

Smooth, glossy, glowing (non-voxel) lyric video, cut to a 98 BPM song. Ten procedural scenes, 27.3 s, 1080x1920.

1. Blender 4.5 LTS, plus `TitanOne-Regular.ttf` (google/fonts, OFL) in an assets folder
2. `python nebula.py ASSETS/neb.png` (numpy, scipy, pillow)
3. `render_all.sh BLENDER ASSETS FRAMES` renders all frames on the CPU; re-running skips finished chunks
4. `python post.py FRAMES SONG OUT.mp4` adds beat punches, whip cuts, flashes, grade and audio

Word timings live in each `shot_X()` in `shots.py`. The song is not stored here.
