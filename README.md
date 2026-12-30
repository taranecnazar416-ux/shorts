# Shorts

Daily 35-45 s English horror/mystery mini-story Shorts.

- `stories/YYYY-MM-DD.json` – the story (title, hook, sentences + scene per sentence)
- `videos/YYYY-MM-DD.mp4` – the rendered video (public link used by Metricool to publish on YouTube)
- `tools/setup.sh` – installs dependencies and the free Kokoro voice
- `tools/make_short.py` – renders a story into a vertical video

```
tools/setup.sh
.venv/bin/python tools/make_short.py stories/2026-12-14.json videos/2026-12-14.mp4
```

## 3D blocky-town Short (Blender)

`tools/roblox_town/` renders `videos/like-burns-school.mp4` ("In this town, every time you like or subscribe, one school burns down").
Needs Python 3.13 with `bpy pillow numpy scipy soundfile edge-tts`, plus ffmpeg. About 50 min on 4 CPU cores.

```
cd tools/roblox_town
python voice.py OUT/audio                                # voices + word timings
python shots.py OUT/audio/timing.json OUT/frames         # Blender frames (resumes; --shots hook,party; --stills 2 for previews)
python sound.py OUT/audio                                # synthesized effects + beat, mixed with the voice
python compose.py OUT/audio OUT/frames ../../videos/like-burns-school.mp4
```
