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
