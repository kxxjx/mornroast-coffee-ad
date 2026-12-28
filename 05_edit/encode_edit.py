# -*- coding: utf-8 -*-
"""encode_edit.py — renders the VSE master (05_edit/edit.blend) to 07_output/coffee_ad_1080p24.mp4 via Blender FFmpeg (H.264/AAC).

Run: blender-launcher.exe --background 05_edit/edit.blend --python 05_edit/encode_edit.py
"""
import bpy
import os
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LOG = os.path.join(ROOT, "07_output", "encode_log.txt")


def log(s):
    print(s)
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as fh:
        fh.write(s + "\n")


def main():
    sc = bpy.context.scene
    os.makedirs(os.path.join(ROOT, "07_output"), exist_ok=True)
    sc.frame_start = 1
    sc.frame_end = 432
    sc.frame_step = 1
    t0 = time.time()
    log(f"encode start: {time.strftime('%Y-%m-%d %H:%M:%S')} engine={sc.render.engine} fmt={sc.render.image_settings.file_format} "
        f"ffmpeg={sc.render.ffmpeg.format}/{sc.render.ffmpeg.codec}/{sc.render.ffmpeg.constant_rate_factor} path={sc.render.filepath}")
    bpy.ops.render.render(animation=True)
    out = os.path.join(ROOT, "07_output", "coffee_ad_1080p24.mp4")
    log(f"encode done in {time.time()-t0:.1f}s exists={os.path.exists(out)} size={os.path.getsize(out) if os.path.exists(out) else 0}")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        log("ERROR:\n" + traceback.format_exc())
        raise