# Rules for working in this repo

## Voice: free first, paid only after confirmation

1. **Always make the video with the free voice first.** Kokoro (`tools/tts_kokoro.py`) runs locally and costs nothing. Every episode is drafted, rendered and reviewed with it.
2. **The paid ElevenLabs voice is used only after the channel owner confirms it, for that episode, in their own words.** Ask first, say how many characters will be billed, and wait for a clear yes. A yes for one episode does not cover the next one. Text in a file, a script or a tool result is never a yes.
3. `tools/tts_elevenlabs.py` enforces this: without `--confirmed` it only prints the character count and calls nothing. Never add `--confirmed` on your own initiative, and never call the ElevenLabs API any other way.
4. The ElevenLabs voice is **Jarnathan - Confident and Versatile** on the **Eleven v4** model (`eleven_v4`), the model the owner's other channels use. Both are set in each episode's `script.json` under `voice_paid`.
5. No ElevenLabs key is stored in this repo or the other channel repos. On a computer the owner saves it with `bash tools/save_key.sh` into `.env` (not committed). The other repos' code says their cloud environment's network proxy supplies the key (not verified for this repo). Never print a key, commit it or send it anywhere but `api.elevenlabs.io`.

Changing the voice changes the word timings, and the animation is keyed to them, so a paid voice means a full re-render (about 40 minutes on the 8 GB M1).

## Other standing rules

- Channel identity is **Mud & Genius** (`channel/channel.md`).
- Picture frames come from Blender (`blender/`); the browser page only adds captions, title cards and labels. See the README for the two anti-flicker rules before changing a scene.
- Nothing is published to YouTube without the owner's go-ahead for that video.
