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

## Longform (15–20 min) narrated cartoons

- `longform/<topic>/script.txt` – one shot per line: `scene key=value ... | narration` (scenes in `tools/longform/scenes.py`)
- `tools/longform/tts.py` – Russian narration with the free Piper voice `ru_RU-denis-medium` (huggingface.co/rhasspy/piper-voices)
- `tools/longform/render.py` – 1920x1080 flat 2D animation + voice + ambient pad; `--sheet` for a contact sheet of all shots

```
pip install piper-tts soundfile numpy pillow
python tools/longform/tts.py longform/seas/script.txt ru_RU-denis-medium.onnx work/ 1.05
JOBS=4 python tools/longform/render.py longform/seas/script.txt work/ out.mp4
```
