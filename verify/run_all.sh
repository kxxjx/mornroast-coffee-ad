#!/usr/bin/env bash
# run_all.sh — one-shot acceptance pipeline for the MORNROAST delivery (documented, reproducible).
# Blender 5.3.x is required for the first block; ffmpeg/ffprobe + python3 + Pillow are required for the second block.
# Paths can be overridden:  BLENDER=/path/to/blender bash verify/run_all.sh
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BLENDER="${BLENDER:-blender}"
cd "$ROOT"

echo "== [1/7] rebuild scene from scripts (optional; coffee_ad.blend is already shipped) =="
if [ "${REBUILD:-0}" = "1" ]; then
  "$BLENDER" --background --factory-startup --python 01_project/scripts/build.py
fi

echo "== [2/7] verify_blend.py =="
"$BLENDER" --background 01_project/coffee_ad.blend --python verify/verify_blend.py
echo "== [3/7] verify_fx.py =="
"$BLENDER" --background 01_project/coffee_ad.blend --python verify/verify_fx.py
echo "== [4/7] verify_edit.py =="
"$BLENDER" --background 05_edit/edit.blend --python verify/verify_edit.py

echo "== [5/7] verify_video.sh (ffprobe) =="
bash verify/verify_video.sh

echo "== [6/7] compare_frames.py (contact sheets / same-frame compare / previews) =="
python3 verify/compare_frames.py

echo "== [7/7] check_tree.py (inventory + sha256 + required structure) =="
python3 verify/check_tree.py

echo "ALL VERIFICATION SCRIPTS FINISHED — see verify/*.txt"