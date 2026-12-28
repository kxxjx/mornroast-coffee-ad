# -*- coding: utf-8 -*-
"""bake_fluid.py — Mantaflow bake entry referenced in the bid's fallback clause.

Bid text: "Mantaflow 烘焙超时则液体改曲线网格+粒子滴落（目录与承诺不变）".

In v1.0 the fallback clause is ACTIVE: the coffee liquid, crema, streams, drips and splashes are
deterministic keyframed meshes/curves and the steam is a procedural volume, so there is NO
simulation cache to bake. 03_cache/README.txt documents this and 03_cache intentionally contains
no binary cache. This script therefore performs a verification-only no-op: it confirms the file
needs no bake step and reports what replaces the Mantaflow cache.

Run: blender --background 01_project/coffee_ad.blend --python 01_project/scripts/bake_fluid.py
Exit code 0 = nothing to bake (fallback approach in effect); exit code 1 = unexpected FLUID modifier found.
"""
import bpy
import sys


def main():
    sc = bpy.context.scene
    fluid_mods = [f"{o.name}:{m.name}" for o in bpy.data.objects for m in o.modifiers if m.type == "FLUID"]
    fx_objs = [o.name for o in bpy.data.objects if o.name.startswith(("FX_Coffee", "FX_Crema", "Stream_", "FX_Drip", "FX_Splash", "FX_Steam"))]
    print("=== bake_fluid.py :: MORNROAST v1.0 ===")
    print("STATUS: fallback clause ACTIVE — deterministic keyframed FX + procedural volume; NO Mantaflow bake required.")
    print(f"frame range: {sc.frame_start}..{sc.frame_end} @ {sc.render.fps} fps")
    print(f"FLUID modifiers: {len(fluid_mods)} {fluid_mods}")
    print(f"deterministic FX objects: {len(fx_objs)} (liquid, crema, 2 streams, 11 drips, 18 splashes, steam plume, title helpers)")
    print("cache: none — 03_cache/README.txt only; any frame renders directly (see verify/verify_bake.py -> verify/bake_report.txt)")
    if fluid_mods:
        print("ERROR: unexpected FLUID modifier found; if you switch to real Mantaflow you must bake and save cache to //../03_cache yourself.")
        sys.exit(1)
    print("NOTHING TO BAKE — exit 0")


if __name__ == "__main__":
    main()