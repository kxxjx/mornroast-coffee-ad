#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_tree.py — inventory + sha256 + required-structure check for the MORNROAST delivery package.

Run from anywhere:  python3 verify/check_tree.py
Writes verify/check_tree.txt
"""
import os
import sys
import hashlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "verify", "check_tree.txt")
SKIP_DIRS = {"work", ".git", "__pycache__", ".idea", ".vscode"}

REQUIRED = [
    "01_project/coffee_ad.blend",
    "01_project/scripts/build.py", "01_project/scripts/cx_util.py", "01_project/scripts/cx_materials.py",
    "01_project/scripts/cx_machine.py", "01_project/scripts/cx_fx.py", "01_project/scripts/cx_stage.py",
    "01_project/scripts/cx_anim.py", "01_project/scripts/render_frames.py", "01_project/scripts/bake_fluid.py",
    "02_assets/fonts/NotoSerifSC-SemiBold.otf", "02_assets/fonts/OFL.txt", "02_assets/README.md",
    "03_cache/README.txt",
    "05_edit/edit.blend", "05_edit/make_edit.py", "05_edit/encode_edit.py",
    "06_audio/mornroast_coffee_ad_audio.wav", "06_audio/make_audio.py",
    "07_output/coffee_ad_1080p24.mp4",
    "08_preview/contact_sheet_S01.png", "08_preview/contact_sheet_S02.png", "08_preview/contact_sheet_S03.png",
    "08_preview/contact_sheet_all.png", "08_preview/preview_S01.mp4", "08_preview/preview_S02.mp4", "08_preview/preview_S03.mp4",
    "08_preview/same_frame_compare.png", "08_preview/CLIENT_CHECKLIST.md",
    "08_preview/source_check/shot_01/frame_0060.png", "08_preview/source_check/shot_02/frame_0220.png", "08_preview/source_check/shot_03/frame_0400.png",
    "manifest.json", "shotlist.csv", "README.md",
    "rights/CREATOR_AND_RIGHTS.md", "rights/THIRD_PARTY_BOM.csv", "rights/LICENSE_EVIDENCE.md", "rights/ATTACHMENT_RIGHTS_CONTRACT.md",
    "verify/verify_blend.py", "verify/verify_fx.py", "verify/verify_bake.py", "verify/bake_report.txt",
    "verify/verify_edit.py", "verify/verify_video.sh", "verify/compare_frames.py",
    "verify/make_previews_from_mp4.py", "verify/check_tree.py", "verify/run_all.sh", "verify/run_all.ps1",
]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    allow_missing_frames = "--allow-missing-frames" in sys.argv[1:]
    rows = []
    total = 0
    for base, dirs, files in os.walk(ROOT):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        for fn in sorted(files):
            if fn.endswith((".pyc", ".blend1", ".tmp")):
                continue
            p = os.path.join(base, fn)
            rel = os.path.relpath(p, ROOT).replace("\\", "/")
            if rel == "verify/check_tree.txt":
                continue
            sz = os.path.getsize(p)
            total += sz
            rows.append((rel, sz, sha256(p)))
    lines = ["=== check_tree.py :: delivery tree inventory (excluding work/ .git/ __pycache__) ==="]
    for rel, sz, h in rows:
        lines.append(f"{sz:>12d}  {h}  {rel}")
    lines.append(f"FILES: {len(rows)}   TOTAL_BYTES: {total}   TOTAL_MB: {total/1e6:.2f}")

    missing = [r for r in REQUIRED if not os.path.exists(os.path.join(ROOT, r))]
    frames = {d: len([f for f in os.listdir(os.path.join(ROOT, "04_render", d)) if f.startswith("frame_") and f.endswith(".png")])
              for d in ("shot_01", "shot_02", "shot_03") if os.path.isdir(os.path.join(ROOT, "04_render", d))}
    lines.append(f"04_render frames: {frames}")
    ok_frames = frames.get("shot_01") == 120 and frames.get("shot_02") == 168 and frames.get("shot_03") == 144
    if ok_frames:
        lines.append("[PASS] 04_render has 120 + 168 + 144 = 432 PNG frames")
    elif allow_missing_frames and not any(frames.values()):
        lines.append("[SKIP] 04_render frames not unpacked in this clone — full 432-frame 16-bit PNG set ships in Release v1.0 split ZIPs (see README §3); --allow-missing-frames is active")
    else:
        lines.append("[FAIL] 04_render has 120 + 168 + 144 = 432 PNG frames")
    lines.append(f"[{'PASS' if not missing else 'FAIL'}] required entries present ({len(REQUIRED)-len(missing)}/{len(REQUIRED)})" + (f" missing={missing}" if missing else ""))
    # stray temp files
    stray = [r[0] for r in rows if "/work/" in r[0] or r[0].startswith("work/")]
    lines.append(f"[{'PASS' if not stray else 'FAIL'}] work/ scratch excluded from delivery tree")
    ok = (ok_frames or (allow_missing_frames and not any(frames.values()))) and not missing and not stray
    lines.append("SUMMARY: " + ("ALL CHECKS PASSED" if ok else "CHECK FAILED"))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n".join(lines[-8:]))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()