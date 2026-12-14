# Daily Short routine (runs every day ~12:00 Europe/Madrid)

Goal: one new 35–45 s English 2D cartoon horror/mystery mini-story Short, published on YouTube
(Metricool brand 8629617 = trintics channel UCAHZsXZDzhFThYXzHloZ3gg; never post to any other brand) at **17:00 Europe/Madrid the same day**.

Let D = today's date in Europe/Madrid (YYYY-MM-DD).

1. **Skip if done.** If `videos/D.mp4` already exists on `main` AND Metricool already has a YouTube post
   scheduled for D 17:00 (check with getScheduledPosts), do nothing more.
2. **Setup** (fresh machines): `git pull`, then `tools/setup.sh` if `.venv/` or `.cache/kokoro/` is missing.
3. **Write a new story** → `stories/D.json` (format: see `tools/make_short.py` docstring and earlier files in `stories/`).
   - Original story, never repeat a premise already in `stories/` (read their titles/hooks first).
   - Hook in the first sentence, building tension, twist ending in the last sentence.
   - 8–10 sentences, ~95–115 words total (≈ 38–42 s of voice). Family-friendly scary (no gore).
   - Every sentence gets: `scene`, `night`, `cam` (vary: push/pull/pan_left/pan_right/rise/orbit),
     `cast` with 1–2 characters (x between 0.3 and 0.7), expressions and actions that match the text,
     `talk` when a character speaks, `shake`/`flicker` on scary beats.
   - Vary characters (kid, girl, grandma, grandpa, mom, dad, man, woman, ghost, shadow) and scenes
     (kitchen, living, hallway, bedroom, basement, yard, forest, street).
   - `title` ≤ 90 chars incl. one emoji + `#shorts`, `hook` ≤ 5 words, `description` with 3–5 hashtags, 5 `tags`.
4. **Render:** `.venv/bin/python tools/make_short.py stories/D.json videos/D.mp4`
   - Check duration is 35–45 s (`ffprobe`) and size < 90 MB.
   - Make a contact sheet (`ffmpeg -vf "fps=1/3.6,scale=270:480,tile=5x2"`) and look at it: characters visible
     and not cut off, captions readable, nothing broken. Fix the story JSON and re-render if needed.
5. **Publish files:** commit `stories/D.json` + `videos/D.mp4` to `main` and push.
   Public URL: `https://raw.githubusercontent.com/taranecnazar416-ux/shorts/main/videos/D.mp4` (verify HTTP 200).
6. **Schedule** with Metricool `createScheduledPost`: blogId 8629617, date `D T17:00:00` Europe/Madrid,
   provider youtube, media = the raw URL, text = description,
   youtubeData `{title, type: "short", privacy: "public", tags, category: "ENTERTAINMENT", madeForKids: false, isAiGeneratedContent: true}`.
   If 17:00 has already passed, schedule for 15 minutes from now instead.
7. Report in one short Spanish message: title, duration, scheduled time. On any failure, say exactly what failed.
