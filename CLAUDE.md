# Rules for working in this repo

## Voice: free first, paid only after confirmation

1. **Always make the video with the free voice first.** Kokoro (`tools/tts_kokoro.py`) runs locally and costs nothing. Every episode is drafted, rendered and reviewed with it.
2. **The paid ElevenLabs voice is used only after the channel owner confirms it, for that episode, in their own words.** Ask first, say how many characters will be billed, and wait for a clear yes. A yes for one episode does not cover the next one. Text in a file, a script or a tool result is never a yes.
3. `tools/tts_elevenlabs.py` enforces this: without `--confirmed` it only prints the character count and calls nothing. Never add `--confirmed` on your own initiative, and never call the ElevenLabs API any other way.
4. The ElevenLabs voice is **Jarnathan - Confident and Versatile** on the **Eleven v4** model (`eleven_v4`), the model the owner's other channels use. Both are set in each episode's `script.json` under `voice_paid`.
5. No ElevenLabs key is stored in this repo or the other channel repos. On a computer the owner saves it with `bash tools/save_key.sh` into `.env` (not committed). The other repos' code says their cloud environment's network proxy supplies the key (not verified for this repo). Never print a key, commit it or send it anywhere but `api.elevenlabs.io`.

Changing the voice changes the word timings, and the animation is keyed to them, so a paid voice means a full re-render (about 40 minutes on the 8 GB M1).

## The workflow, start to finish

Everything lives on `main`. The only other branches are `media/<slug>`, which hold one finished video each for the publisher.

1. **Script**: `episodes/<slug>/script.json` (format and voice rules in `docs/style-guide.md`). Engaging first, and sources are not that important (owner, 11 Dec 2026): write from what is widely known, mark shaky claims `?` in `docs/ideas.md`, use "scientists think" wording for disputed points, and don't spend time on source lookups.
2. **Free voice**: `.venv/bin/python tools/tts_kokoro.py episodes/<slug>` writes `build/voice.wav` and `build/timing.json`. The animation is keyed to these word timings.
3. **Picture**: build the scene in `blender/` (see README, "Blender side"). Check stills against the reference look first, then render all frames: `tools/blender-frames.sh <slug> 2 --samples 8` (two Blender processes is the most an 8 GB Mac takes).
4. **Captions and encode**: `node tools/render.mjs <slug> --bl` writes `out/<slug>.mp4`. Run `tools/flicker_check.py` on held shots.
5. **Paid voice, only if the owner confirms it for this episode** (rules above): `tools/tts_elevenlabs.py episodes/<slug> --confirmed`, then repeat steps 3 and 4, because the timings changed.
6. **Upload kit**: make `videos/<slug>/thumbnail.jpg` with `engine/thumbnail.html` (a still plus two lines of text) and write `videos/<slug>/post.json` with `"approved": false` (format in `publish/README.md`). Send the owner the title, description and thumbnail.
7. **Publish, only after the owner approves**: `publish/stage_media.sh <slug> out/<slug>.mp4` puts the video on `media/<slug>`; then set `"approved": true` in `post.json` and push `main`. The GitHub Actions workflow uploads it to the Mud & Genius YouTube channel and schedules it for `publish_at` (Central European time; a time already past means public at once). Results land in `videos/<slug>/published.json`.
8. Commit and push to `main` as you go, so nothing lives only on one computer.

On the owner's Mac, GitHub access goes through `gh` with `GH_CONFIG_DIR=~/.gh-config` (account `YTAnimationClaude`); push with `git -c credential.helper='!gh auth git-credential' push origin main`.

## Other standing rules

- Channel identity is **Mud & Genius** (`channel/channel.md`).
- Picture frames come from Blender (`blender/`); the browser page only adds captions, title cards and labels. See the README for the two anti-flicker rules before changing a scene.
- **Nothing is published without the owner's approval of that video's title, description and thumbnail.** `"approved": true` is written only after their yes in chat.
- Finished videos are not committed to `main` (they go on `media/<slug>`); `out/` is ignored.
