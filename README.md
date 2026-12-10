# explainer

Cutaway-diorama explainer Shorts, built from scratch: **script → Kokoro voice → 3D toon render → vertical MP4**.

- `docs/style-guide.md` — the format, studied from the reference videos
- `docs/ideas.md` — five video ideas
- `channel/` — channel name, description, profile picture, banner
- `episodes/001-desert-ice/` — first episode ("Free Ice in the Desert")
- `videos/001-desert-ice.mp4` — the finished episode 1, ready to upload (1080×1920, 96.8 s). New renders land in `out/` (not committed); copy a finished one into `videos/`.

## Make a video

```bash
npm install
python3.12 -m venv .venv && .venv/bin/pip install "kokoro>=0.9.4" soundfile numpy
```

```bash
.venv/bin/python tools/tts_kokoro.py episodes/001-desert-ice
```

Picture frames come from Blender (line art, cel shading, shadows); captions and labels are added on top:

```bash
tools/blender-frames.sh 001-desert-ice 2 --samples 8
```

```bash
node tools/render.mjs 001-desert-ice --bl
```

Preview with sound and a scrub bar (open the printed URL):

```bash
node tools/serve.mjs
```

Quick stills while animating (picture first, then captions on top):

```bash
/Applications/Blender.app/Contents/MacOS/Blender -b -P blender/run.py -- 001-desert-ice --stills 3.5,12,40
```

```bash
node tools/render.mjs 001-desert-ice --bl --stills 3.5,12,40
```

Rendering needs Blender 5.x, Google Chrome (set `CHROME_PATH` if it lives somewhere else) and `ffmpeg`. On an 8 GB M1 use 2 Blender processes (more run out of memory and get slower); a 97-second video takes roughly 40 minutes of Blender time plus a few minutes for captions and encoding. Rendered frames are kept, so an interrupted run resumes.

## How an episode is put together

```
episodes/<name>/script.json   narration, one line per beat; "title" on a line makes a "the ___" card
episodes/<name>/scene.js      the diorama + animation, keyed to spoken words
episodes/<name>/build/        voice.wav + timing.json (generated)
```

1. **Script** (`script.json`). Each line has an `id` and `text`. Optional `say` overrides pronunciation for the voice only (e.g. `[qanat](/kɑnˈɑt/)`), `title` puts a title card on that line. Voice name, speed and gap between lines are set at the top.
2. **Voice** (`tools/tts_kokoro.py`). Kokoro runs locally and free. It writes the audio and a start/end time for every word.
3. **Scene** (`scene.js`). Everything is a pure function of time, so any frame can be rendered on its own. `T('melt', 'puddle')` returns the second the word "puddle" is spoken in the line `melt` — animations, camera moves and labels hang off those cues, so re-voicing never breaks sync.
4. **Render** (`tools/render.mjs`). Headless Chrome draws each frame; ffmpeg encodes 1080×1920, 30 fps, with the voice normalised to about −15 LUFS.

## Blender side (`blender/`)

- `kit.py` — the look: cel materials, Freestyle ink lines, sun and shadows, sky, and building blocks in a y-up space shared with the caption page.
- `base.py` — ground, cutaway soil face, pit, palette, camera shots. `textures.py` / `tex_backdrop.py` draw the hand-made textures (`.venv/bin/python blender/textures.py`).
- `figures.py` — the man (idle, dig, stir, walk, cheer) and the goat. `backdrop.py` — sky, sun, moon, clouds, mountains, dunes, oasis, village, fence, and the soil dressing (pebbles, roots, worms).
- `ep001.py` — the episode: props, animation and camera, all keyed to spoken words. `timeline.py` — easing and the camera rig. `run.py` — renders stills or frame ranges and writes `build/camera.json`, which the caption page reads so labels stick to the right spots.

Two rules keep the ink lines from flickering: nothing may lie exactly on another surface (rest things a hair above the ground, overlap neighbours slightly instead of letting them touch), and a held camera must not move at all. `tools/flicker_check.py` maps flickering pixels in rendered frames.

`episodes/<name>/scene.js` now only matters for its labels, arrows and stamps (the old three.js picture still works without `--bl`, as a fast preview).

## Engine (`engine/`)

- `stage.js` — renderer: flat pastel shading, and ink outlines drawn in a post pass from an object-id + normal buffer (every mesh gets a clean outline automatically). Sky gradient, stars, camera keyframes.
- `kit.js` — easing, `pop`/`ramp`/`win` timeline helpers, toy primitives (`box`, `ball`, `clump`, `slab`, `ribbon`…), `oneShape()` to outline a group as one silhouette.
- `overlay.js` — captions (1–2 words, word by word), title cards, labels, stamps, arrows.

## Voices

Kokoro is the default (`am_michael`; change `voice.name` in `script.json` — e.g. `am_fenrir`, `am_puck`, `af_heart`, `bm_george`).
ElevenLabs is **not** wired in and nothing here calls it. If it is approved later, it only needs a second script that writes the same `voice.wav` + `timing.json`.

## Not done yet

- No music or sound effects: the mix is voice only.
- Episode facts were written from general knowledge of yakhchāls, qanats and sarooj; check them against a source before publishing.
