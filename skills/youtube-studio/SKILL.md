---
name: youtube-studio
description: >-
  Run the user's own YouTube channel end to end: plan content, write scripts, generate narrated videos
  (Shorts or landscape) and thumbnails, upload and schedule them, edit titles/descriptions/tags,
  manage playlists, read and reply to comments, moderate, and review analytics. Use when the user
  wants to create, publish or manage videos on their channel, answer comments, or grow the channel.
  For researching other people's videos or transcripts, use the `youtube` skill.
---

# YouTube Studio

Scripts live in `scripts/` next to this file (`S=~/.claude/skills/youtube-studio/scripts`).

## 0. Check setup first
```bash
python3 $S/yt_api.py channel     # shows the channel, or says what is missing
```
- "no OAuth client" or "not authorized": walk the user through `references/setup-google.md`
  (in Spanish, step by step), then run `python3 $S/yt_api.py auth` in the background and relay
  the URL + code it prints. The user approves on their phone/PC; no secret goes through the chat.
- "no YouTube channel": the user must create it at youtube.com (Google forbids automating this).
- Video-making (section 2) needs no Google setup at all.

## 1. Plan
Agree on niche, audience, format (Shorts 1080x1920 vs landscape 1920x1080), tone and cadence.
Use the `youtube` skill to study what works in the niche before writing.

**House default (user request):** every new video uses `look: "story"` (scripts/story3d.py): the story itself is staged in a 3D world (ships, cities, sea, rooms…) with 2D people as actors, and there is NO on-screen host — the narrator is voice only. Each scene has a `"story"` block (set, props, actors, shot, fx, label, big; see story3d.py docstring). Tell complete stories (~45–75 s). Voice: the original voice of the first asteroid video (005 asteroide.mp4): plain `"voice": "auto"` with NO `"piper"` pitch/tempo override (user confirmed; not voice B). Objects (spoon, scissors, paper, ring, ticket, cup, clock…) and fruits/vegetables (apple, strawberry, grapes, broccoli, corn…) are 3D models, not flat emoji: an emoji actor whose emoji is in `story3d.EMOJI3D` becomes a floating/wobbling 3D prop automatically (animals stay emoji). Every place is auto-dressed with scenery (flowers, houses, lamps, cars, palms, cacti, shelves, frames…) away from the action; `"dress": false` turns it off. Animals are 3D models too (`story3d.ANIMAL3D`; an actor can name one with `"animal": "emu"`). Outdoor places also get background people (walkers, groups chatting, people sitting on benches; `"extras": false` turns them off). Add more props of your own too: the user wants busy, detailed places. Cel style (user request, from their TikTok/Pinterest references): every 3D face has a thick ink outline; people are bean bodies with stick arms/legs, big heads and eyebrows; vary shots per scene (push, orbit, low, crane, pan) so each scene change reads as a cut, and use `fx` shakes on impacts. A story block can also show a row of white icon tiles that pop in one by one with a pop sound: `"icons": ["📰","💸","💡"], "icons_at": 0.3, "icons_step": 0.3`; use it in 2–3 scenes per video. Reference study: videos/097-silla-estilo (silla.py, audio.py). Thumbnails: scripts/thumb_story.py. Hooks state the strange act and withhold the why ("Un niño ensució a un puerco…"); the why lands at the end.

**Product promos in the story look** (example: videos/promo-odyssey-go-mango): model the product in 3D (`scent_model` in story3d.py has the bottle, mango, ginger, vanilla…) and close on the real photo with an image actor (`{"image": "product.png", "at", "size"}`, transparent PNG next to the storyboard). `fx: mist` sprays perfume (`burst` is an explosion, not confetti); `"set": "minimal"` + `"wall": "#hex"` is a plain room with `pedestal` props; give each scent its own biome (mango = beach of `mangopalm`) or that room, with no people (`"extras": false, "dress": false`); a scene's `"say"` is a phonetic spelling for the voice only (captions keep `narration`). Only published facts; no made-up personal experience, and no price in the video.

## Shorts scripts that keep people watching (user's lesson, 2026-12-18)
From "Cómo hacerse VIRAL en YouTube Shorts en 2027" (Argo YTA, youtu.be/TPDYXvPwMk8; 750 faceless
Shorts compared): same channel, same animation, 50k vs 1M+ views; the difference is WHEN the
answer is given. (Only the title, description and chapters were readable from here; if the user
pastes the transcript, refine these rules.) Apply to every Short:
1. **First sentence decides swipe or stay.** It opens a question the viewer needs answered, in
   under ~2.5 s and ~12 words, no intro, no channel name, no "hoy te voy a contar".
   e.g. "¿Qué pasaría si metieras Saturno en una bañera?", not "Saturno flotaría en el agua".
2. **Write it backwards: save the answer for the end.** Decide the payoff (the most surprising
   fact) first, then build the path to it. The payoff lands in the last ~15-20% of the Short;
   the title scene, kicker and chips must NOT give it away (thumbnail and title may tease it,
   as a question or with the key part hidden).
3. **Fill the middle with escalation, not explanation.** Every 5-8 s, a new smaller fact or
   twist that raises the stakes and points forward ("pero eso no es lo más raro…", "y aquí se
   pone peor…"), each one a scene change (new visual, host pose, camera event).
4. **End on the payoff, then stop.** One short line after it at most (a follow ask can be
   spoken over the last visual); no long outro, so the loop back to the start feels natural.
Quick tests before rendering: (a) read only the first sentence — would you stay? (b) find the
second where the main answer is said — is it in the last fifth? (c) is there a "why keep
watching" every ~7 s in the middle? If any fails, rewrite before making the storyboard.
Check retention in analytics after 2-3 days and note what worked in the video's metadata.md.

## 2. Make a video
1. Write the script, then a storyboard JSON (format in `make_video.py` docstring; example in the
   repo's `examples/demo.json`). Keep one idea per scene; Shorts under 60 s; hook in the first 2 s.
2. Render, then look at a few frames before showing it to the user:
```bash
python3 $S/make_video.py render story.json -o video.mp4          # also writes video.srt
python3 $S/make_video.py thumbnail "Texto corto" -o thumb.jpg [--image bg.jpg]
ffmpeg -v error -ss 3 -i video.mp4 -frames:v 1 -vf scale=400:-1 frame.png   # then Read frame.png
```
- Editing: `"edit": "dynamic"` (default) animates every frame like high-retention Shorts:
  word-by-word captions timed to the voice (key word in the accent colour), pop-in kicker,
  emoji icon tiles (`"icons": ["☀️","✈️"]`, up to 4), big numbers that count up, scale circles
  that grow in, punch-zoom + whoosh on each cut, background drift, progress bar, pop sounds and
  a generated ambient music bed (`"music": "ambient"|"none"|file`, `"music_volume": 0.10`),
  mixed to -14 LUFS. `"edit": "simple"` = static slides with Ken Burns (faster).
- Look: `"look": "motion"` (default, the user's chosen style, modelled on the explainer
  TikToks they shared) = smoke/nebula background with glowing particles, white UI cards that
  spring in (stat card with count-up number + highlight ring, text card, `"bars"` chart card),
  title scenes with a hero emoji over rotating light rays and floating `"chips"`
  (`["🔥 465 °C", "☁️ CO₂"]`), captions revealed word by word with the key word in a blue
  selection box, blur-in cuts, bobbing icon tiles. `"look": "classic"` = the older layout.
  Use `bars` for 2-6 comparable numbers (`{"title","unit","items":[{"label","value","highlight"}]}`,
  negatives allowed) and `chips` for 2-4 teaser facts on the title scene.
- Illustrations: `"anim": {"type": ...}` draws an animated cartoon in a rounded panel (scenes.py):
  blackout (family at home, the lights and the Sun go out), orbit (Sun vanishes, Earth flies off),
  light_travel, moon_dark, freeze (ocean freezing, fish below, thermometer), vents (deep-sea
  vent), spin (slow vs fast planet), sunrise_west, greenhouse, journey (emoji vehicle to the Sun
  or Moon with a count-up). The user asked for "more animation, like people at home going dark":
  use an illustration in roughly every other scene, alternating with cards.
  More types: reaction (people jump with jaws open + emoji/text), rocket, meteor (impact),
  supernova, black_hole, astronaut, telescope, calendar (time passing with a count-up).
- Look "studio" (`"look": "studio"`, studio.py; the user's preferred style from 2026-12-17): flat 2D
  cartoon world in the style of a TikTok they showed, with OUR OWN original host (curly hair,
  round glasses, teal hoodie with a planet badge; never copy another creator's character).
  Backgrounds: "studio" (orange acoustic-panel wall + desk, default), "stage" (spotlight rays,
  default on title scenes), "stars". The host lip-syncs to the voice and takes a pose per scene:
  `"host": "talk"|"wave"|"point"|"cheer"|"think"|"shrug"|"shock"` or `{"pose","pos":"center"|"right"|"left"}`
  or `false`. Content scenes put the host bottom-right pointing at the panel; title scenes put
  him center stage. Captions are 2-3 UPPERCASE words with the key word in yellow. Planets stay 3D.
  `"host": {"pose": "saber", "color": "#5CFF7A"}`: the host ignites a glowing energy blade in
  his hand (springy ignition, flicker, swing trail, ignition sound); default color blue.
  The user tried it and asked to remove it (2026-12-18): do NOT use the saber pose unless asked.
  Motion rules (user's request 2026-12-18): every entrance uses the spring easing
  (motion.ease_out_back: overshoot, then a small settling bounce); elements enter staggered
  (panel/card, then kicker and icons, then chips, then the host ~0.3 s later); depth is split
  into far (wall), mid (desk and props), front (content and host) and near (soft bokeh) layers
  panning at different speeds; the front layer always has a tiny breathing/float so nothing is
  ever still, even in pauses of the narration.
  Thumbnails for this look: `scripts/thumb_studio.py out.jpg --lines L1 L2 L3 --key WORD --planet
  saturn --emoji 🛁 [--bg stars]` (stage rays, big 3D planet, the host shocked, huge text, key word yellow).
  Keep thumbnail claims literally true (e.g. "el ATARDECER es azul", not "el cielo es azul").
  Voice for this look: sharvard with `"piper": {"pitch": 1.26, "tempo": 1.07}` (brighter and
  faster, closest to the reference's energetic delivery). Don't clone a real person's voice.
- 2D characters in a 3D world (world3d.py, the user's request 2026-12-18): in the studio look, a
  scene with `"world": {"preset": "studio"}` (the orange studio as a real 3D room: floor, panel
  wall, desk, crates, a desk globe, a floating Saturn) or `{"preset": "moon", "footprints": true}`
  (lunar plain to the horizon, black sky, the Earth, rocks, a lander, a footprint trail; the host
  wears a space helmet). The camera orbits the host (`"orbit"` degrees, default 11) so the
  world shows real parallax; the host is a flat cut-out with a ground shadow. Cards, panels and
  captions stay on top as 2D UI. ~0.25 s a frame. For guess-style Shorts don't let the world give
  the answer away early (use "studio" for the clues, the answer's world for the reveal), and
  make the thumbnail with `--planet none` so it keeps the secret.
- 3D bodies (globe3d.py, shaded spheres rendered with numpy, procedural textures; the user asked
  for 3D objects inside the current style): planets earth moon sun mars venus mercury jupiter
  saturn uranus neptune (Spanish names work too). Scene kinds: planet3d (one big turning planet,
  light sweeps day/night), orbit3d (a moon passing in front of and behind a planet), impact3d
  (tumbling asteroid burns in and hits, set "at" to the word of the impact), compare3d (size
  comparison: `a`, `b`, `ratio`, `a_label`, `b_label`, `text`). On a title scene,
  `"globe": "earth"` makes the hero a spinning 3D planet. Prefer these over emoji for planets.
  3D scenes cost ~0.1-0.3 s a frame, so a Short with a few of them renders in ~4 min.
- Camera & effects (fx.py, automatic): slow push-in every scene, zoom toward each illustration's
  key moment, screen shake + "boom" on impacts, flashes, confetti burst + sparkle when a stat
  lands, titles that drop in word by word, captions that bounce on each new word. Cuts rotate
  zoom-blur / whip pan / circle wipe (`"transition"` per scene to force one). Extra manual
  hooks per scene: `"camera": {"zoom": 0.15, "focus": [0.5, 0.4], "at": 0.3}`, `"shake_at": 0.5`.
  Rendering now takes about 4 min per minute of video.
  Pace: change scene every 3-8 s; give every scene a visual or 1-2 icons. Rendering takes about
  1 min per minute of video. Word timing uses faster-whisper "base" (downloaded on first use).
- Visuals per scene: `"bg": "stars"` (space background), `"kicker"` (top label), `"stat"`
  (big number + label), `"circles"` (true-scale size comparison; huge ratios are drawn as a
  giant curved limb with the small body to scale). With a visual, `"text"` becomes a caption.
- Thumbnail with a scale drawing: `thumbnail "TEXT" --bg stars --circles '[{"label":"Tierra","size":1},{"label":"Sol","size":109}]'`
- Keep each video in `videos/NNN-slug/` of the repo: storyboard.json + metadata.md
  (title, description with chapters from the .srt, tags). Media files are git-ignored.
- Fact-check every figure before narrating it; hedge estimates ("según las estimaciones").
- Voice: the user chose **sharvard (male, speaker 0)** for all videos. `"voice": "auto"` (default)
  uses it (install.sh fetches it); don't switch voices unless the user asks. Falls back
  to espeak-ng (robotic) if it is missing. Any espeak-ng voice name or piper .onnx path also works.
- Sync & sound: each scene lasts a whole number of frames (narration + 0.2 s lead + 0.45 s tail);
  the voice is one continuous track, mastered to -15 LUFS (YouTube level). Piper delivery is
  tuned for steadiness (`"piper": {"noise_scale":0.5,"noise_w":0.6,"sentence_silence":0.3}`).
- Other male Spanish piper voices: es_MX-ald-medium (Latin American), es_ES-davefx-medium.
  es_MX-claude-high and sharvard speaker 1 are female.
- Write narration for the ear: numbers in words, short sentences, commas where a pause is wanted.
- ElevenLabs: `"voice": "elevenlabs:<voice name or ID>"` (name searched in My Voices, then the
  Voice Library). The key is injected by the environment's network secret for api.elevenlabs.io
  (or env ELEVENLABS_API_KEY). Audio is cached in ~/.cache/youtube-studio/tts, so re-renders
  don't spend credits. ~1 credit per character: check the user's plan before long videos.
  Model/language per storyboard: `"elevenlabs": {"model": "eleven_v4", "language": "es"}`.
  eleven_v4 understands audio tags in the narration (`[whispers]`, `[laughs]`, `[excited]`);
  tags are spoken by ElevenLabs but stripped from captions/subtitles and from other voices.
  User's ElevenLabs voice ID: NOpBlnGInO9m6vDvFkFC (only once they provide an API key;
  the default voice stays sharvard).
- Images: only ones the user owns or that are licensed for reuse. No copyrighted music.
- Deliver files in the user's working directory and send them (SendUserFile) for review.

## 3. Publish
```bash
python3 $S/yt_api.py upload video.mp4 --title "..." --description "..." --tags "a,b" \
  --privacy private|unlisted|public [--publish-at 2027-01-05T15:00:00Z] \
  --thumbnail thumb.jpg --captions video.srt --language es --kids false --ai true
python3 $S/yt_api.py update VIDEO_ID --title "..." --privacy public
python3 $S/yt_api.py uploads -n 10            # latest videos + stats
python3 $S/yt_api.py playlists | playlist-create "Name" | playlist-add PLAYLIST VIDEO
python3 $S/yt_api.py channel-update --description "..." --keywords "..."
```
- Uploads from an unverified Google Cloud project are forced private until Google's audit:
  tell the user they can switch it to public in YouTube Studio (or after the audit, with `update`).
- `--ai true` declares realistic synthetic content (required by YouTube when it applies).
- Quota: 10,000 units/day; an upload costs ~1,600, captions 400, a reply/edit ~50, reads 1.

## 4. Comments
```bash
python3 $S/yt_api.py comments --unanswered -n 50 [--video ID]
python3 $S/yt_api.py reply COMMENT_ID "texto"
python3 $S/yt_api.py moderate ID... --status heldForReview|rejected|published [--ban]
python3 $S/yt_api.py comments --held             # held for review
```
Draft replies in the channel's voice and show them to the user before posting, unless the user
has said to reply on their own. Never reply to spam or trolls; suggest moderating instead.

## 5. Analytics
```bash
python3 $S/yt_api.py analytics --days 28 [--by video|day|country|trafficSourceType|deviceType] [--video ID]
```
Turn the numbers into 2–3 concrete next steps (topics, hooks, length, posting time).

## Always ask before
Making a video public, deleting anything (`delete-video` requires `--yes`), banning users,
posting many replies at once, or changing channel settings. Never buy views, sub4sub, or
post misleading titles/thumbnails: they break YouTube policy and can get the channel removed.
