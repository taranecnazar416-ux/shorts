# Daily Short routine (runs every day ~11:53 Europe/Madrid)

Theme (since 2026-12-16): **Roblox Rivals gameplay Shorts** made from the user's own clips in `clips/`,
vertical, original phonk beat (synthesized, copyright-free), a new Spanish question on screen
("¿TE SUSCRIBES?", "¿PUSISTE LIKE?"…) and a new gameplay moment every ~4 s (2 bars at ~120 BPM); 16–20 s per Short.
(The old cartoon horror routine is retired; `tools/make_short.py` is kept but not used.)

Publish on YouTube via Metricool **brand 8629617 = trintics channel UCAHZsXZDzhFThYXzHloZ3gg; never post to any other brand**,
at **17:00 Europe/Madrid the same day**.

Let D = today's date in Europe/Madrid (YYYY-MM-DD).

1. **Skip if done.** If `videos/D.mp4` already exists on `main` AND Metricool already has a YouTube post
   for D (getScheduledPosts on brand 8629617), do nothing more.
2. **Setup** (fresh machines): `git pull`, then `tools/setup.sh` if `.venv/` is missing.
3. **Render:** `.venv/bin/python tools/make_gameplay_short.py D` → `videos/D.mp4`, `gameplay/D.json`, updates `clips/usage.json`.
   - Check duration 16–21 s, loudness about -14 LUFS, and a contact sheet (`ffmpeg -vf "fps=1/4.07,scale=270:480,tile=5x1"`): every tile must be
     real gameplay (no menus / black / loading screens) and the question readable. If a tile is a menu, add that time range
     to `clips/exclude.json` and re-render.
   - If new clips were added to `clips/`, check them for menus the same way and extend `clips/exclude.json`.
4. **Publish files:** commit `videos/D.mp4`, `gameplay/D.json`, `clips/usage.json` (and exclude.json if changed) to `main`, push.
   Public URL `https://raw.githubusercontent.com/taranecnazar416-ux/shorts/main/videos/D.mp4` (verify HTTP 200).
5. **Schedule** with Metricool `createScheduledPost`: blogId 8629617, date `D T17:00:00` Europe/Madrid, provider youtube,
   media = raw URL, text = description from gameplay/D.json,
   youtubeData `{title, type: "short", privacy: "public", tags, category: "GAMING", madeForKids: false, isAiGeneratedContent: false}`.
   If 17:00 already passed, schedule 15 minutes from now.
6. Report in one short Spanish message: title, duration, scheduled time. If every second of `clips/` has already been used
   at least twice, also remind the user to send new gameplay clips. On any failure, say exactly what failed.
