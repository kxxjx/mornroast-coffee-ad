# -*- coding: utf-8 -*-
"""render_frames.py — render final 1920x1080 16-bit PNG frames for one shot of coffee_ad.blend.

Usage:
  blender-launcher.exe --background 01_project/coffee_ad.blend --python 01_project/scripts/render_frames.py -- \
      --shot S01 --start 1 --end 120 [--samples 48] [--outdir <04_render>]
"""
import bpy
import sys
import os
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))

SHOTS = {"S01": ("shot_01", 1, 120, "CAM_S01"),
         "S02": ("shot_02", 121, 288, "CAM_S02"),
         "S03": ("shot_03", 289, 432, "CAM_S03")}


def main():
    argv = sys.argv
    argv = argv[argv.index("--") + 1:] if "--" in argv else []
    opts = {"shot": "S01", "samples": 48, "outdir": os.path.join(ROOT, "04_render"), "start": None, "end": None}
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--shot":
            opts["shot"] = argv[i + 1]; i += 2
        elif a == "--samples":
            opts["samples"] = int(argv[i + 1]); i += 2
        elif a == "--outdir":
            opts["outdir"] = argv[i + 1]; i += 2
        elif a == "--start":
            opts["start"] = int(argv[i + 1]); i += 2
        elif a == "--end":
            opts["end"] = int(argv[i + 1]); i += 2
        else:
            i += 1
    shot = opts["shot"]
    folder, f0, f1, cam_name = SHOTS[shot]
    start = opts["start"] if opts["start"] is not None else f0
    end = opts["end"] if opts["end"] is not None else f1
    sc = bpy.context.scene
    outdir = os.path.join(os.path.abspath(opts["outdir"]), folder)
    os.makedirs(outdir, exist_ok=True)
    logpath = os.path.join(os.path.dirname(os.path.abspath(opts["outdir"])), "04_render", "render_log.txt")
    os.makedirs(os.path.dirname(logpath), exist_ok=True)

    def log(msg):
        print(msg)
        with open(logpath, "a", encoding="utf-8") as fh:
            fh.write(msg + "\n")

    # final delivery render settings
    sc.render.resolution_x = 1920
    sc.render.resolution_y = 1080
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.image_settings.color_depth = "16"
    sc.render.image_settings.compression = 30
    sc.eevee.taa_render_samples = opts["samples"]
    sc.eevee.volumetric_samples = 64
    try:
        sc.eevee.motion_blur_steps = 5
    except Exception:
        pass
    sc.render.fps = 24
    sc.render.fps_base = 1.0
    sc.camera = bpy.data.objects[cam_name]
    t_all = time.time()
    for f in range(start, end + 1):
        fp = os.path.join(outdir, f"frame_{f:04d}.png")
        if os.path.exists(fp) and os.path.getsize(fp) > 100000:
            continue  # resume-friendly: skip already rendered frames
        sc.frame_set(f)
        sc.render.filepath = fp
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        log(f"{shot} frame {f:04d} done {time.time()-t0:.1f}s size={os.path.getsize(fp)}")
    log(f"{shot} COMPLETE {start}-{end} total {time.time()-t_all:.1f}s")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        msg = traceback.format_exc()
        print(msg)
        with open(os.path.join(ROOT, "04_render", "render_error.txt"), "a", encoding="utf-8") as fh:
            fh.write(msg + "\n")
        raise