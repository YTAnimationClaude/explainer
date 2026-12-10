#!/bin/bash
# Render an episode's picture frames with several Blender processes at once.
#   tools/blender-frames.sh 001-desert-ice [jobs=4] [extra run.py options, e.g. --force]
# Frames land in episodes/<ep>/build/bl/ (already-rendered frames are skipped, so it can be resumed).
# Then: node tools/render.mjs <ep> --bl     adds captions and the voice -> out/<ep>.mp4
set -e
cd "$(dirname "$0")/.."
EP="$1"; JOBS="${2:-4}"; shift; shift || true
BLENDER="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
FRAMES=$(python3 -c "import json,sys; print(round(json.load(open('episodes/$EP/build/timing.json'))['duration']*30))")
mkdir -p "episodes/$EP/build/bl" "episodes/$EP/build/log"
STEP=$(( (FRAMES + JOBS - 1) / JOBS ))
pids=()
for ((j=0; j<JOBS; j++)); do
  A=$(( j * STEP )); B=$(( A + STEP ))
  "$BLENDER" -b -P blender/run.py -- "$EP" --from "$A" --to "$B" "$@" > "episodes/$EP/build/log/bl_$j.log" 2>&1 &
  pids+=($!)
done
fail=0
for p in "${pids[@]}"; do wait "$p" || fail=1; done
echo "frames: $(ls "episodes/$EP/build/bl" | wc -l | tr -d ' ') / $FRAMES  (fail=$fail)"
exit $fail
