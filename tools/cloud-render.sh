#!/bin/bash
# Render part of an episode's picture frames in a Linux cloud container (no GPU) and push them to a branch.
#   tools/cloud-render.sh <ep> <from> <to> [jobs=2] [samples=2]
# Frames [from, to) land in episodes/<ep>/build/bl/, then go to the orphan branch render/<ep>-<from> (pushed),
# so the session that splits the work can fetch every part into its own build/bl/ and encode.
# Blender 5.3.1 is installed to /opt/blender if missing; it draws on the lavapipe software GPU (Vulkan), the
# only one these containers have. 2 jobs x 2 samples is the fastest mix on a 4-core container (~4 s a frame).
set -e
cd "$(dirname "$0")/.."
EP="$1"; A="$2"; B="$3"; JOBS="${4:-2}"; SAMPLES="${5:-2}"
BL=/opt/blender/blender-5.3.1-linux-x64/blender
if [ ! -x "$BL" ]; then
  mkdir -p /opt/blender
  curl -sSfL https://download.blender.org/release/Blender5.3/blender-5.3.1-linux-x64.tar.xz | tar xJ -C /opt/blender
fi
if [ ! -f blender/tex/sand.png ]; then
  [ -x .venv/bin/python ] || python3 -m venv .venv
  .venv/bin/pip -q install pillow numpy
  .venv/bin/python blender/textures.py
  .venv/bin/python blender/tex_backdrop.py
fi
export VK_ICD_FILENAMES=/opt/lavapipe/lvp_icd.json
unset VK_DRIVER_FILES
OUT="episodes/$EP/build/bl"
mkdir -p "$OUT" "episodes/$EP/build/log"
STEP=$(( (B - A + JOBS - 1) / JOBS ))
pids=()
for ((j=0; j<JOBS; j++)); do
  a=$(( A + j * STEP )); b=$(( a + STEP )); [ $b -gt $B ] && b=$B
  "$BL" -b --gpu-backend vulkan -P blender/run.py -- "$EP" --from "$a" --to "$b" --samples "$SAMPLES" \
    > "episodes/$EP/build/log/cloud_$a.log" 2>&1 &
  pids+=($!)
done
fail=0
for p in "${pids[@]}"; do wait "$p" || fail=1; done
n=0; for ((i=A; i<B; i++)); do [ -f "$OUT/$(printf 'f_%05d.jpg' $i)" ] && n=$((n+1)); done
echo "frames $A..$B: $n / $((B - A)) rendered (fail=$fail)"
[ $n -eq $((B - A)) ] || exit 1

# push the frames on their own branch (no history shared with main)
BR="render/$EP-$A"
TMP=$(mktemp -d)
git worktree add --detach "$TMP" HEAD >/dev/null
( cd "$TMP" && git checkout -q --orphan "$BR" && git rm -rq --cached . && find . -mindepth 1 -maxdepth 1 ! -name .git -exec rm -rf {} + )
for ((i=A; i<B; i++)); do cp "$OUT/$(printf 'f_%05d.jpg' $i)" "$TMP/"; done
( cd "$TMP" && git add -A && git commit -qm "Frames $A..$B of $EP (cloud render)" && \
  for k in 1 2 3 4; do git push -q -u origin "$BR" && break; sleep $((2 ** k)); done )
git worktree remove --force "$TMP"
echo "pushed $BR"
