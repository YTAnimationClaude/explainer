"""ElevenLabs voice-over (PAID): script.json -> build/voice.wav + build/timing.json

Rule (see CLAUDE.md): every episode is made with the free Kokoro voice first.
This script is run only after the channel owner has confirmed the paid voice
for that episode. Without --confirmed it prints what would be billed and
calls nothing.

Usage:
  .venv/bin/python tools/tts_elevenlabs.py episodes/<ep>              # dry run, no network
  .venv/bin/python tools/tts_elevenlabs.py episodes/<ep> --confirmed  # calls the API (billed)

The API key is read from the ELEVENLABS_API_KEY environment variable or from
a line `ELEVENLABS_API_KEY=...` in .env at the repo root (not committed). With
neither, a placeholder is sent: the other channel repos run in a cloud
environment whose network proxy puts the real key on the request (probably
the one named "youtube-god"; not verified yet).

Voice and settings come from `voice_paid` in script.json:
  {"engine": "elevenlabs", "name": "Jarnathan", "model": "eleven_v4", "gap": 0.2}
Optional: "stability", "similarity", "speed" (sent only when set).
A line may carry `say_paid` to change what this voice is given to read
(Kokoro's `say` phoneme markup is not understood by ElevenLabs).

The free voice's files are kept as build/voice.kokoro.wav and
build/timing.kokoro.json before they are replaced.
"""
import argparse
import base64
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://api.elevenlabs.io"
SR = 24000
ROOT = Path(__file__).resolve().parent.parent


def display_words(text):
    """Words as they appear in captions (same rule as tts_kokoro.py)."""
    out = []
    for raw in text.split():
        w = raw.strip(".,;:!?\"()").lower()
        if w:
            out.append(w)
    return out


def api_key():
    key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    env = ROOT / ".env"
    if not key and env.exists():
        for line in env.read_text().splitlines():
            name, _, value = line.partition("=")
            if name.strip() == "ELEVENLABS_API_KEY":
                key = value.strip().strip("\"'")
    return key


def call(method, path, key, body=None):
    req = urllib.request.Request(API + path, method=method,
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={"xi-api-key": key, "Content-Type": "application/json", "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")[:400]
        if e.code == 401:
            raise SystemExit("ElevenLabs refused the key (HTTP 401). Run this in the cloud environment that supplies the key, "
                             "or put ELEVENLABS_API_KEY=... in .env at the repo root (it is not committed).")
        raise SystemExit(f"ElevenLabs {method} {path.split('?')[0]} failed: HTTP {e.code} {detail}")


def find_voice(key, name):
    """Voice id by name among the account's voices (My Voices + defaults)."""
    found = call("GET", "/v2/voices?" + urllib.parse.urlencode({"search": name, "page_size": 50}), key).get("voices", [])
    if not found:
        found = [v for v in call("GET", "/v1/voices", key).get("voices", []) if name.lower() in v.get("name", "").lower()]
    exact = [v for v in found if v.get("name", "").lower().startswith(name.lower())]
    pick = (exact or found or [None])[0]
    if not pick:
        raise SystemExit(f"No voice named '{name}' in this ElevenLabs account. Add it to My Voices from the Voice Library, then run again.")
    return pick["voice_id"], pick.get("name", name)


def words_from_alignment(al):
    """Character timings -> whitespace-delimited words that contain a letter or digit."""
    chars = al["characters"]
    st = al["character_start_times_seconds"]
    en = al["character_end_times_seconds"]
    words, cur = [], None
    for c, a, b in zip(chars, st, en):
        if c.isspace():
            if cur and cur["has"]:
                words.append(cur)
            cur = None
            continue
        if cur is None:
            cur = {"text": "", "start": None, "end": None, "has": False}
        cur["text"] += c
        if c.isalnum():
            cur["has"] = True
            if cur["start"] is None:
                cur["start"] = float(a)
            cur["end"] = float(b)
    if cur and cur["has"]:
        words.append(cur)
    return words


def decode(mp3_bytes):
    """mp3 -> mono float32 at SR, through ffmpeg."""
    import numpy as np
    with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f:
        f.write(mp3_bytes)
        tmp = f.name
    try:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", tmp, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                             check=True, capture_output=True).stdout
    finally:
        os.unlink(tmp)
    return np.frombuffer(raw, dtype=np.float32).copy()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("episode")
    ap.add_argument("--confirmed", action="store_true",
                    help="the channel owner has confirmed the paid voice for this episode; without it nothing is called")
    args = ap.parse_args()

    ep = Path(args.episode)
    script = json.loads((ep / "script.json").read_text())
    cfg = script.get("voice_paid") or {}
    name = cfg.get("name", "Jarnathan")
    model = cfg.get("model", "eleven_v4")
    gap = float(cfg.get("gap", 0.2))
    texts = [line.get("say_paid", line["text"]) for line in script["lines"]]
    n_chars = sum(len(t) for t in texts)

    print(f"ElevenLabs voice '{name}', model {model}: {len(texts)} lines, {n_chars} characters would be billed.")
    if not args.confirmed:
        print("Dry run: nothing was sent. This voice is paid; run with --confirmed only after the channel owner says yes for this episode.")
        return
    # With no key of our own, send a placeholder: in the channel's cloud environment the network
    # proxy swaps in the real key. Anywhere else ElevenLabs answers 401 and nothing is billed.
    key = api_key() or "proxy-injected"

    import numpy as np
    import soundfile as sf

    voice_id, voice_name = find_voice(key, name)
    # only what script.json sets is sent; otherwise the voice's own defaults apply
    settings = {api: float(cfg[name]) for name, api in (("stability", "stability"), ("similarity", "similarity_boost"), ("speed", "speed")) if name in cfg}
    stitch = model.startswith(("eleven_multilingual_v2", "eleven_turbo", "eleven_flash"))  # models known to take previous/next text

    cache = ep / "build" / "elevenlabs"
    cache.mkdir(parents=True, exist_ok=True)
    billed = 0
    audio_parts, lines_out, t = [], [], 0.05
    audio_parts.append(np.zeros(int(t * SR), dtype=np.float32))
    for i, (line, say) in enumerate(zip(script["lines"], texts)):
        body = {"text": say, "model_id": model}
        if settings:
            body["voice_settings"] = settings
        if stitch and i > 0:
            body["previous_text"] = " ".join(texts[max(0, i - 2):i])
        if stitch and i + 1 < len(texts):
            body["next_text"] = texts[i + 1]
        # each line's answer is kept, so a second run (after a crash, or to change one line) only pays for what changed
        h = hashlib.sha1(json.dumps([voice_id, body], sort_keys=True).encode()).hexdigest()[:16]
        kept = cache / f"{line['id']}-{h}.json"
        if kept.exists():
            res = json.loads(kept.read_text())
        else:
            res = call("POST", f"/v1/text-to-speech/{voice_id}/with-timestamps?output_format=mp3_44100_128", key, body)
            kept.write_text(json.dumps(res))
            billed += len(say)
        a = decode(base64.b64decode(res["audio_base64"]))

        idx = np.where(np.abs(a) > 0.012)[0]
        head = max(0, int(idx[0]) - int(0.02 * SR)) if len(idx) else 0
        tail = min(len(a), int(idx[-1]) + int(0.06 * SR)) if len(idx) else len(a)
        a = a[head:tail]
        shift, dur = head / SR, len(a) / SR

        sw = words_from_alignment(res.get("alignment") or res["normalized_alignment"])
        dw = display_words(line["text"])
        words = []
        if len(sw) == len(dw):
            for d, s in zip(dw, sw):
                st = min(max(s["start"] - shift, 0.0), dur)
                en = min(max(s["end"] - shift, st + 0.04), dur)
                words.append({"w": d, "start": round(t + st, 3), "end": round(t + en, 3)})
        else:
            print(f"  ! {line['id']}: {len(sw)} spoken vs {len(dw)} shown words; spreading evenly", file=sys.stderr)
            total, acc = sum(len(w) + 1 for w in dw), 0
            for d in dw:
                st = dur * acc / total
                acc += len(d) + 1
                words.append({"w": d, "start": round(t + st, 3), "end": round(t + dur * acc / total, 3)})

        entry = {"id": line["id"], "text": line["text"], "start": round(t, 3), "end": round(t + dur, 3), "words": words}
        if "title" in line:
            entry["title"] = line["title"]
        lines_out.append(entry)
        print(f"{line['id']:10s} {t:6.2f}-{t + dur:6.2f}")
        audio_parts += [a, np.zeros(int(gap * SR), dtype=np.float32)]
        t += dur + gap

    audio = np.concatenate(audio_parts)
    audio = audio * (0.89 / (float(np.max(np.abs(audio))) or 1.0))

    build = ep / "build"
    build.mkdir(exist_ok=True)
    for cur, keep in (("voice.wav", "voice.kokoro.wav"), ("timing.json", "timing.kokoro.json")):
        if (build / cur).exists() and not (build / keep).exists():
            shutil.copy2(build / cur, build / keep)
    sf.write(build / "voice.wav", audio, SR)
    timing = {"title": script.get("title"), "voice": f"elevenlabs:{voice_name}", "model": model, "speed": float(cfg.get("speed", 1.0)),
              "duration": round(len(audio) / SR, 3), "lines": lines_out}
    (build / "timing.json").write_text(json.dumps(timing, indent=1))
    n = sum(len(l["words"]) for l in lines_out)
    print(f"\n{n} words, {timing['duration']:.1f}s, {n / timing['duration'] * 60:.0f} wpm -> {build / 'voice.wav'}")
    print(f"Characters sent to ElevenLabs in this run: {billed} (the rest came from build/elevenlabs/).")
    print("Word timings changed: re-render the picture (tools/blender-frames.sh) before encoding.")


if __name__ == "__main__":
    main()
