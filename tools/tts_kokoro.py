"""Kokoro voice-over: script.json -> build/voice.wav + build/timing.json

Usage: .venv/bin/python tools/tts_kokoro.py episodes/<ep> [--voice am_michael] [--speed 1.08]

timing.json holds, per line, the start/end time and a start/end for every
displayed word, so captions and animation cues can lock to the narration.
"""
import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 24000


def display_words(text):
    """Words as they appear in captions: lowercase, no sentence punctuation."""
    out = []
    for raw in text.split():
        w = raw.strip(".,;:!?\"()").lower()
        if w:
            out.append(w)
    return out


def spoken_words(tokens):
    """Merge Kokoro tokens into whitespace-delimited words with timestamps."""
    words, cur = [], None
    for tk in tokens:
        text = tk.text or ""
        is_word = bool(re.search(r"[A-Za-z0-9]", text))
        if cur is None:
            cur = {"text": "", "start": None, "end": None, "has": False}
        cur["text"] += text
        if is_word:
            cur["has"] = True
            if tk.start_ts is not None and cur["start"] is None:
                cur["start"] = float(tk.start_ts)
            if tk.end_ts is not None:
                cur["end"] = float(tk.end_ts)
        if tk.whitespace:
            if cur["has"]:
                words.append(cur)
            elif words:
                words[-1]["text"] += cur["text"]
            cur = None
    if cur is not None and cur["has"]:
        words.append(cur)
    return words


def short_espeak_data_path():
    """espeak-ng silently ignores data paths longer than ~160 chars (and then
    kills the process). If the venv lives under a long path, hand it a short
    symlink instead."""
    import os
    import tempfile

    import espeakng_loader
    from misaki import espeak  # noqa: F401  (sets the default paths on import)
    from phonemizer.backend.espeak.wrapper import EspeakWrapper

    data = espeakng_loader.get_data_path()
    if len(data) < 140:
        return
    import shutil

    # must be a real copy: phonemizer resolves symlinks back to the long path
    copy = os.path.join(os.path.realpath(tempfile.gettempdir()), "explainer-espeak", "espeak-ng-data")
    if os.path.islink(os.path.dirname(copy)) or os.path.islink(copy):
        raise RuntimeError(f"refusing to use symlinked temp path {copy}")
    if not os.path.exists(os.path.join(copy, "phontab")):
        shutil.copytree(data, copy, dirs_exist_ok=True)
    EspeakWrapper.set_data_path(copy)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("episode")
    ap.add_argument("--voice")
    ap.add_argument("--speed", type=float)
    args = ap.parse_args()

    ep = Path(args.episode)
    script = json.loads((ep / "script.json").read_text())
    vcfg = script.get("voice", {})
    voice = args.voice or vcfg.get("name", "am_michael")
    speed = args.speed or vcfg.get("speed", 1.0)
    gap = float(vcfg.get("gap", 0.1))

    short_espeak_data_path()
    from kokoro import KPipeline

    pipe = KPipeline(lang_code=voice[0], repo_id="hexgrad/Kokoro-82M")

    audio_parts, lines_out, t = [], [], 0.0
    lead = 0.05
    audio_parts.append(np.zeros(int(lead * SR), dtype=np.float32))
    t += lead

    for line in script["lines"]:
        say = line.get("say", line["text"])
        chunks, toks, offset = [], [], 0.0
        for res in pipe(say, voice=voice, speed=speed, split_pattern=None):
            a = res.audio.detach().cpu().numpy().astype(np.float32)
            for tk in (res.tokens or []):
                if tk.start_ts is not None:
                    tk.start_ts += offset
                if tk.end_ts is not None:
                    tk.end_ts += offset
                toks.append(tk)
            offset += len(a) / SR
            chunks.append(a)
        a = np.concatenate(chunks)

        # trim leading / trailing near-silence so lines butt up tightly
        env = np.abs(a)
        thr = 0.012
        idx = np.where(env > thr)[0]
        head = max(0, int(idx[0]) - int(0.02 * SR)) if len(idx) else 0
        tail = min(len(a), int(idx[-1]) + int(0.06 * SR)) if len(idx) else len(a)
        a = a[head:tail]
        shift = head / SR
        dur = len(a) / SR

        sw = spoken_words(toks)
        dw = display_words(line["text"])
        words = []
        timed = [w for w in sw if w["start"] is not None and w["end"] is not None]
        if len(sw) == len(dw) and len(timed) == len(sw):
            for d, s in zip(dw, sw):
                st = min(max(s["start"] - shift, 0.0), dur)
                en = min(max(s["end"] - shift, st + 0.04), dur)
                words.append({"w": d, "start": round(t + st, 3), "end": round(t + en, 3)})
        else:
            print(f"  ! {line['id']}: {len(sw)} spoken vs {len(dw)} shown words; spreading evenly", file=sys.stderr)
            total = sum(len(w) + 1 for w in dw)
            acc = 0
            for d in dw:
                st = dur * acc / total
                acc += len(d) + 1
                en = dur * acc / total
                words.append({"w": d, "start": round(t + st, 3), "end": round(t + en, 3)})

        entry = {"id": line["id"], "text": line["text"], "start": round(t, 3), "end": round(t + dur, 3), "words": words}
        if "title" in line:
            entry["title"] = line["title"]
        lines_out.append(entry)
        phon = " ".join((tk.phonemes or "") for tk in toks if tk.phonemes)
        print(f"{line['id']:10s} {t:6.2f}-{t + dur:6.2f}  {phon}")

        audio_parts.append(a)
        t += dur
        audio_parts.append(np.zeros(int(gap * SR), dtype=np.float32))
        t += gap

    audio = np.concatenate(audio_parts)
    peak = float(np.max(np.abs(audio))) or 1.0
    audio = audio * (0.89 / peak)

    build = ep / "build"
    build.mkdir(exist_ok=True)
    sf.write(build / "voice.wav", audio, SR)
    timing = {"title": script.get("title"), "voice": voice, "speed": speed,
              "duration": round(len(audio) / SR, 3), "lines": lines_out}
    (build / "timing.json").write_text(json.dumps(timing, indent=1))
    n = sum(len(l["words"]) for l in lines_out)
    print(f"\n{n} words, {timing['duration']:.1f}s, {n / timing['duration'] * 60:.0f} wpm -> {build / 'voice.wav'}")


if __name__ == "__main__":
    main()
