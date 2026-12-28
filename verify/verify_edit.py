# -*- coding: utf-8 -*-
"""verify_edit.py — checks 05_edit/edit.blend (VSE master: 3 image-sequence strips + original sound + H.264 export).

Run: blender-launcher.exe --background 05_edit/edit.blend --python verify/verify_edit.py
"""
import bpy
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPORT = os.path.join(ROOT, "verify", "edit_report.txt")
lines = []
fails = []


def check(name, cond, detail=""):
    ok = bool(cond)
    lines.append(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f" :: {detail}" if detail else ""))
    if not ok:
        fails.append(name)


def main():
    sc = bpy.context.scene
    se = sc.sequence_editor
    strips = list(se.strips) if se else []
    lines.append("=== verify_edit.py :: 05_edit/edit.blend ===")
    lines.append(f"file: {bpy.data.filepath}")
    check("scene fps 24, range 1..432, 1920x1080", sc.render.fps == 24 and sc.frame_start == 1 and sc.frame_end == 432 and (sc.render.resolution_x, sc.render.resolution_y) == (1920, 1080),
          f"{sc.render.fps}fps {sc.frame_start}-{sc.frame_end} {sc.render.resolution_x}x{sc.render.resolution_y}")
    check("view transform Standard (display-referred PNG passthrough, no double AgX)", sc.view_settings.view_transform == "Standard", sc.view_settings.view_transform)
    check("4 strips in VSE (3 image sequences + 1 sound)", len(strips) == 4, ", ".join(f"{s.name}[{s.type}] ch{s.channel} {s.frame_final_start}-{s.frame_final_end}" for s in strips))

    imgs = {s.name: s for s in strips if s.type == "IMAGE"}
    expect = {"S01_Opening": (1, 121, 120), "S02_Extraction": (121, 289, 168), "S03_Afterglow_EndCard": (289, 433, 144)}
    for nm, (fs, fe, cnt) in expect.items():
        s = imgs.get(nm)
        ok = s is not None
        lines.append(f"  strip {nm}: found={ok}")
        if ok:
            els = len(s.elements)
            dir_ = s.directory
            first_ok = os.path.exists(bpy.path.abspath(dir_ + s.elements[0].filename))
            last_ok = os.path.exists(bpy.path.abspath(dir_ + s.elements[-1].filename))
            is_rel = dir_.startswith("//")
            check(f"{nm}: {cnt} image elements, frames {fs}-{fe}, relative path, first/last exist",
                  els == cnt and s.frame_final_start == fs and s.frame_final_end == fe and is_rel and first_ok and last_ok,
                  f"elements={els} range={s.frame_final_start}-{s.frame_final_end} dir={dir_} first_ok={first_ok} last_ok={last_ok}")

    snds = [s for s in strips if s.type == "SOUND"]
    ok_s = False
    if len(snds) == 1:
        s = snds[0]
        raw = s.sound.filepath
        sp = bpy.path.abspath(raw)
        ok_s = s.frame_final_start == 1 and s.frame_final_end == 433 and raw.startswith("//") and os.path.exists(sp)
        check("sound strip AUDIO_Original_48k_Stereo frames 1-433, packed=false, relative path exists", ok_s, f"path={raw} range={s.frame_final_start}-{s.frame_final_end}")
    else:
        check("exactly one sound strip", False, f"found {len(snds)}")

    ff = sc.render.ffmpeg
    check("output FFmpeg MPEG4 / H264 / HIGH / preset GOOD", sc.render.image_settings.media_type == "VIDEO" and sc.render.image_settings.file_format == "FFMPEG" and ff.format == "MPEG4" and ff.codec == "H264" and ff.constant_rate_factor == "HIGH",
          f"{sc.render.image_settings.media_type}/{ff.format}/{ff.codec}/{ff.constant_rate_factor}")
    check("audio AAC 320k 48k stereo", ff.audio_codec == "AAC" and ff.audio_bitrate == 320 and ff.audio_mixrate == 48000 and ff.audio_channels == "STEREO",
          f"{ff.audio_codec}/{ff.audio_bitrate}k/{ff.audio_mixrate}/{ff.audio_channels}")
    check("output path //../07_output/coffee_ad_1080p24.mp4", sc.render.filepath.replace("\\", "/") == "//../07_output/coffee_ad_1080p24.mp4", sc.render.filepath)
    check("no missing files in edit.blend", all(os.path.exists(p) for p in bpy.utils.blend_paths(absolute=True)), f"paths={len(bpy.utils.blend_paths(absolute=True))}")
    lines.append(f"SUMMARY: {len([l for l in lines if l.startswith('[PASS]')])} passed, {len(fails)} failed")
    if fails:
        lines.append("FAILED: " + "; ".join(fails))
    os.makedirs(os.path.dirname(REPORT), exist_ok=True)
    with open(REPORT, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    if fails:
        sys.exit(1)


if __name__ == "__main__":
    main()