#!/bin/bash
# Fetch the frame branches pushed by tools/cloud-render.sh into episodes/<ep>/build/bl/ and check every frame.
#   tools/collect-frames.sh <ep> <from> [<from> ...]     e.g. tools/collect-frames.sh 010-colosseum-lifts 0 380 760
# Each <from> names the branch render/<ep>-<from>. Prints the frames still missing or broken (none = ready to encode).
set -e
cd "$(dirname "$0")/.."
EP="$1"; shift
OUT="episodes/$EP/build/bl"
mkdir -p "$OUT"
for A in "$@"; do
  git fetch -q origin "render/$EP-$A" && git archive FETCH_HEAD | tar x -C "$OUT" && echo "got render/$EP-$A"
done
N=$(python3 -c "import json; print(round(json.load(open('episodes/$EP/build/timing.json'))['duration']*30))")
miss=0
for ((i=0; i<N; i++)); do
  f="$OUT/$(printf 'f_%05d.jpg' $i)"
  if ! { [ -s "$f" ] && [ "$(tail -c 2 "$f" | od -An -tx1 | tr -d ' ')" = ffd9 ]; }; then echo "missing $i"; miss=$((miss+1)); fi
done | tail -5
echo "$EP: $N frames expected"
