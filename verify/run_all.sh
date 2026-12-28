#!/usr/bin/env bash
# run_all.sh — one-shot acceptance pipeline for the MORNROAST delivery (documented, reproducible).
# Requires Blender 5.3.x for the .blend checks; ffmpeg/ffprobe + python3 + Pillow for the video/preview checks.
#
# Two modes (auto-detected):
#   FULL  : 04_render/shot_01..03 (432 PNG frames) unpacked  -> runs every check incl. verify_edit + compare_frames + strict check_tree.
#   REPO  : repo-only clone (frames live in GitHub Release v1.0 split ZIPs, see README §3) -> runs all checks that do not
#           need the 3.7 GB frame sequence and builds previews from the final MP4 + 08_preview/source_check.
#           Unpack the 12 Release ZIPs into 04_render/ to get FULL mode.
# Paths can be overridden:  BLENDER=/path/to/blender bash verify/run_all.sh
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BLENDER="${BLENDER:-blender}"
cd "$ROOT"
FAIL=0
step() { echo; echo "== $* =="; }

run() {
  "$@"; rc=$?
  echo "-- exit=$rc"
  if [ "$rc" -ne 0 ]; then FAIL=1; fi
}

if [ "${REBUILD:-0}" = "1" ]; then
  step "[1/8] rebuild scene from scripts (optional; coffee_ad.blend is already shipped)"
  run "$BLENDER" --background --factory-startup --python 01_project/scripts/build.py
fi

step "[2/8] verify_blend.py (spec, markers/cameras, rig, packed font, zero external deps)"
run "$BLENDER" --background 01_project/coffee_ad.blend --python verify/verify_blend.py

step "[3/8] verify_fx.py (deterministic FX at f150/200/260/300/400)"
run "$BLENDER" --background 01_project/coffee_ad.blend --python verify/verify_fx.py

step "[4/8] verify_bake.py (bid step 2: coffee liquid at f200/f260 on fresh open, no re-bake; fallback clause)"
run "$BLENDER" --background 01_project/coffee_ad.blend --python verify/verify_bake.py

FULL=0
if [ -d 04_render/shot_01 ] && [ -d 04_render/shot_02 ] && [ -d 04_render/shot_03 ] \
   && [ "$(ls 04_render/shot_01 | grep -c '^frame_.*\.png$')" -eq 120 ] \
   && [ "$(ls 04_render/shot_02 | grep -c '^frame_.*\.png$')" -eq 168 ] \
   && [ "$(ls 04_render/shot_03 | grep -c '^frame_.*\.png$')" -eq 144 ]; then
  FULL=1
fi

if [ "$FULL" = "1" ]; then
  step "[5/8] verify_edit.py (VSE master edit.blend: strips, relative paths, H.264/AAC settings)"
  run "$BLENDER" --background 05_edit/edit.blend --python verify/verify_edit.py
else
  echo; echo "== [5/8] verify_edit.py SKIPPED (04_render frames not unpacked; repo-only mode) =="
  echo "   Unpack the 12 Release v1.0 ZIPs into 04_render/ for FULL mode. edit.blend is still present and opens;"
  echo "   its relative strip paths point to //../04_render/shot_0X/."
fi

step "[6/8] verify_video.sh (ffprobe audit of 07_output/coffee_ad_1080p24.mp4)"
run bash verify/verify_video.sh

if [ "$FULL" = "1" ]; then
  step "[7/8] compare_frames.py (contact sheets + same-frame compare + low-bitrate previews from source frames)"
  run python3 verify/compare_frames.py
else
  step "[7/8] make_previews_from_mp4.py (repo-only mode: contact sheets + same-frame compare + previews from MP4 + 08_preview/source_check)"
  run python3 verify/make_previews_from_mp4.py 07_output/coffee_ad_1080p24.mp4 08_preview 08_preview/source_check
fi

if [ "$FULL" = "1" ]; then
  step "[8/8] check_tree.py (full tree inventory + sha256 + required structure + 432 frames)"
  run python3 verify/check_tree.py
else
  step "[8/8] check_tree.py --allow-missing-frames (repo-only inventory; 04_render frames skipped)"
  run python3 verify/check_tree.py --allow-missing-frames
fi

echo
if [ "$FAIL" -eq 0 ]; then
  echo "ALL VERIFICATION SCRIPTS FINISHED — PASS (mode: $([ "$FULL" = "1" ] && echo FULL || echo REPO-only)) — see verify/*.txt"
else
  echo "VERIFICATION FAILED — inspect the failing step above; see verify/*.txt"
fi
exit "$FAIL"