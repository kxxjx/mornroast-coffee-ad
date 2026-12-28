# -*- coding: utf-8 -*-
"""build.py — rebuild the MORNROAST espresso ad scene from scratch and save coffee_ad.blend.

Run (from anywhere):
  blender-launcher.exe --background --factory-startup --python 01_project/scripts/build.py -- [options]

Options:
  --render-stills 60,200,340   render preview stills (PNG) into --outdir
  --res 960x540                override resolution for stills
  --samples 32                 override EEVEE TAA samples for stills
  --outdir <path>              directory for preview stills (default: <root>/work/look)
  --depth 8                    PNG bit depth for stills (default 16)
  --save-blend <path>          override .blend output path
"""
import bpy
import sys
import os
import time
import json
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import cx_util as U
import cx_materials as MAT
import cx_machine as MACH
import cx_fx as FX
import cx_stage as STG
import cx_anim as ANIM

ROOT = U.ROOT
LOG = os.path.join(ROOT, "work", "build.log")


def log(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    with open(LOG, "a", encoding="utf-8") as fh:
        fh.write(s + "\n")


def parse_args():
    argv = sys.argv
    argv = argv[argv.index("--") + 1:] if "--" in argv else []
    opts = {"stills": [], "res": None, "samples": None, "outdir": os.path.join(ROOT, "work", "look"),
            "depth": 16, "blend": os.path.join(ROOT, "01_project", "coffee_ad.blend")}
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--render-stills":
            opts["stills"] = [int(x) for x in argv[i + 1].split(",") if x.strip()]
            i += 2
        elif a == "--res":
            w, h = argv[i + 1].lower().split("x")
            opts["res"] = (int(w), int(h))
            i += 2
        elif a == "--samples":
            opts["samples"] = int(argv[i + 1])
            i += 2
        elif a == "--outdir":
            opts["outdir"] = argv[i + 1]
            i += 2
        elif a == "--depth":
            opts["depth"] = int(argv[i + 1])
            i += 2
        elif a == "--save-blend":
            opts["blend"] = argv[i + 1]
            i += 2
        else:
            i += 1
    return opts


def camera_for_frame(sc, f):
    cams = {m.name: m.camera for m in sc.timeline_markers if m.camera}
    if f <= 120:
        return cams.get("S01", sc.camera)
    if f <= 288:
        return cams.get("S02", sc.camera)
    return cams.get("S03", sc.camera)


def main():
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    open(LOG, "w", encoding="utf-8").write("=== MORNROAST coffee ad build log ===\n")
    opts = parse_args()
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.name = "CoffeeAd_Mornroast"
    sc.unit_settings.system = "METRIC"
    sc.unit_settings.scale_length = 1.0
    sc.render.fps = 24
    sc.render.fps_base = 1.0
    sc.frame_start = 1
    sc.frame_end = 432

    # collections
    c_machine = U.get_coll("01_MACHINE")
    c_cup = U.get_coll("02_CUP")
    c_set = U.get_coll("03_SET")
    c_light = U.get_coll("04_LIGHTS")
    c_cam = U.get_coll("05_CAMERAS")
    c_title = U.get_coll("06_TITLE")
    c_steam = U.get_coll("07_FX_STEAM")
    c_help = U.get_coll("08_HELPERS")

    # font
    font = bpy.data.fonts.load(U.FONT_PATH)
    try:
        font.pack()
    except Exception as e:
        log("font pack warn:", e)
    log("font:", font.name)

    # swirl control empty (needed by crema material)
    swirl = bpy.data.objects.new("CTRL_Swirl", None)
    swirl.empty_display_size = 0.04
    swirl.location = (MACH.CUP_POS.x, MACH.CUP_Y, 0.095)
    c_help.objects.link(swirl)

    mats = MAT.build_all(swirl)
    log("materials:", len(mats))

    parts = MACH.build_machine(c_machine, mats, font)
    log("machine parts:", len(c_machine.objects))
    cup, handle = MACH.build_cup(c_cup, mats)
    set_objs = MACH.build_set(c_set, mats, font)
    log("set objects:", len(c_set.objects))
    arm = MACH.build_rig(c_machine, parts)
    log("rig bones:", [b.name for b in arm.data.bones])

    fx = FX.build_fx(c_cup, c_help, mats)
    fx["swirl"] = swirl
    fx["cup"] = cup
    fx["cup_handle"] = handle
    log("fx built: streams", len(fx["streams"]), "drops", len(fx["drops"]), "splashes", len(fx["splashes"]))

    STG.build_world()
    lights = STG.build_lights(c_light, mats)
    steam = STG.build_steam(c_steam, mats)
    cams = STG.build_cameras(c_cam, font, mats)
    STG.setup_render(1920, 1080, 64)

    ANIM.animate_all(cams, arm, fx, mats, lights, steam=steam)
    log("animation done, elapsed %.1fs" % (time.time() - t0))

    # stats & save
    sc.frame_set(1)
    sc.camera = cams["S01"]
    blend_path = os.path.abspath(opts["blend"])
    os.makedirs(os.path.dirname(blend_path), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=blend_path, relative_remap=True)
    log("saved blend:", blend_path, "size MB:", round(os.path.getsize(blend_path) / 1e6, 2))

    # optional preview stills
    if opts["stills"]:
        outdir = os.path.abspath(opts["outdir"])
        os.makedirs(outdir, exist_ok=True)
        if opts["res"]:
            sc.render.resolution_x, sc.render.resolution_y = opts["res"]
        if opts["samples"]:
            sc.eevee.taa_render_samples = opts["samples"]
        sc.render.image_settings.color_depth = str(opts["depth"])
        sc.render.image_settings.compression = 15
        for f in opts["stills"]:
            sc.frame_set(f)
            sc.camera = camera_for_frame(sc, f)
            sc.render.filepath = os.path.join(outdir, f"still_{f:04d}.png")
            t1 = time.time()
            bpy.ops.render.render(write_still=True)
            log("still", f, "->", sc.render.filepath, "%.1fs" % (time.time() - t1))
    log("done in %.1fs" % (time.time() - t0))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        msg = traceback.format_exc()
        print(msg)
        with open(LOG, "a", encoding="utf-8") as fh:
            fh.write("ERROR:\n" + msg + "\n")
        raise