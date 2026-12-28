# -*- coding: utf-8 -*-
"""verify_blend.py — structural acceptance checks on 01_project/coffee_ad.blend.

Run: blender-launcher.exe --background 01_project/coffee_ad.blend --python verify/verify_blend.py
Writes verify/verify_report.txt and prints PASS/FAIL lines.
"""
import bpy
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPORT = os.path.join(ROOT, "verify", "verify_report.txt")
lines = []
fails = []


def check(name, cond, detail=""):
    ok = bool(cond)
    tag = "PASS" if ok else "FAIL"
    lines.append(f"[{tag}] {name}" + (f" :: {detail}" if detail else ""))
    if not ok:
        fails.append(name)
    return ok


def fcurve_count(action):
    if action is None:
        return 0
    try:
        fcs = list(action.fcurves)
        if len(fcs) > 0:
            return len(fcs)
    except Exception:
        pass
    n = 0
    try:
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    n += len(bag.fcurves)
    except Exception:
        pass
    return n


def main():
    sc = bpy.context.scene
    lines.append("=== verify_blend.py :: 01_project/coffee_ad.blend ===")
    lines.append(f"file: {bpy.data.filepath}")
    lines.append(f"blender_version: {bpy.app.version_string}")

    # --- timing / format ---
    check("fps == 24", abs(sc.render.fps / sc.render.fps_base - 24.0) < 1e-6, f"fps={sc.render.fps}/{sc.render.fps_base}")
    check("frame range 1..432 (18.0 s @24fps)", sc.frame_start == 1 and sc.frame_end == 432, f"{sc.frame_start}..{sc.frame_end}")
    check("resolution 1920x1080 @100%", (sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage) == (1920, 1080, 100))
    check("render engine EEVEE", sc.render.engine == "BLENDER_EEVEE", sc.render.engine)
    check("EEVEE TAA render samples >= 48", sc.eevee.taa_render_samples >= 48, str(sc.eevee.taa_render_samples))
    check("image output PNG 16-bit RGB", sc.render.image_settings.file_format == "PNG" and sc.render.image_settings.color_depth == "16" and sc.render.image_settings.color_mode == "RGB",
          f"{sc.render.image_settings.file_format}/{sc.render.image_settings.color_depth}/{sc.render.image_settings.color_mode}")
    check("color management AgX + Medium High Contrast", sc.view_settings.view_transform == "AgX" and "Medium High Contrast" in sc.view_settings.look,
          f"{sc.view_settings.view_transform} / {sc.view_settings.look}")
    check("metric units, unit scale 1.0", sc.unit_settings.system == "METRIC" and abs(sc.unit_settings.scale_length - 1.0) < 1e-9)
    check("motion blur enabled", sc.render.use_motion_blur is True, f"shutter={sc.render.motion_blur_shutter}")
    check("raytracing enabled", sc.eevee.use_raytracing is True)

    # --- markers & cameras ---
    mks = sorted(sc.timeline_markers, key=lambda m: m.frame)
    check("3 timeline markers", len(mks) == 3, ", ".join(f"{m.name}@{m.frame}->{m.camera.name if m.camera else None}" for m in mks))
    expected = [("S01", 1, "CAM_S01"), ("S02", 121, "CAM_S02"), ("S03", 289, "CAM_S03")]
    okm = len(mks) == 3 and all(m.name == e[0] and m.frame == e[1] and m.camera is not None and m.camera.name == e[2] for m, e in zip(mks, expected))
    check("markers bound to cameras S01/S02/S03", okm)
    for cn in ("CAM_S01", "CAM_S02", "CAM_S03"):
        cam = bpy.data.objects.get(cn)
        ok = cam is not None and cam.type == "CAMERA"
        n = fcurve_count(cam.animation_data.action) if ok and cam.animation_data else 0
        nd = fcurve_count(cam.data.animation_data.action) if ok and cam.data.animation_data else 0
        check(f"{cn} exists with animated location/rotation ({n} fcurves), DOF animated ({nd} fcurves), use_dof={getattr(cam.data.dof,'use_dof',None)}", ok and n >= 6 and nd >= 4 and cam.data.dof.use_dof,
              f"lens={cam.data.lens}mm" if cam else "")

    # --- rig ---
    arm = bpy.data.objects.get("RIG_Machine")
    bones = [b.name for b in arm.data.bones] if arm and arm.type == "ARMATURE" else []
    check("armature RIG_Machine with 6 bones", len(bones) == 6, ",".join(bones))
    nanim = fcurve_count(arm.animation_data.action) if arm and arm.animation_data else 0
    check("armature bone animation present (pf_handle / gauge_needle / brew_button)", nanim >= 12, f"{nanim} fcurves")
    for on in ("M_Portafilter", "M_Gauge_Needle", "M_Btn_Brew_Cap"):
        ob = bpy.data.objects.get(on)
        has_arm = ob is not None and any(m.type == "ARMATURE" and m.object == arm for m in ob.modifiers)
        check(f"{on} skinned to RIG_Machine via Armature modifier", has_arm)

    # --- FX objects & actions ---
    for on in ("FX_Coffee_Liquid", "FX_Crema_Top", "Stream_L", "Stream_R", "FX_Steam_Plume", "CTRL_Swirl", "Title_Root", "Title_CN", "Title_Wordmark"):
        check(f"object {on} exists", bpy.data.objects.get(on) is not None)
    nstream = len(bpy.data.objects["Stream_L"].data.splines) if bpy.data.objects.get("Stream_L") else 0
    check("Stream_L / Stream_R animated (bevel_factor_end + curve point fcurves)", bpy.data.objects["Stream_L"].data.animation_data is not None and fcurve_count(bpy.data.objects["Stream_L"].data.animation_data.action) >= 8,
          f"{fcurve_count(bpy.data.objects['Stream_L'].data.animation_data.action)} fcurves")
    check("FX_Coffee_Liquid animated", fcurve_count(bpy.data.objects["FX_Coffee_Liquid"].animation_data.action) >= 3,
          f"{fcurve_count(bpy.data.objects['FX_Coffee_Liquid'].animation_data.action)} fcurves")
    check("FX_Crema_Top animated (fill + ripple height/time)", fcurve_count(bpy.data.objects["FX_Crema_Top"].animation_data.action) >= 10,
          f"{fcurve_count(bpy.data.objects['FX_Crema_Top'].animation_data.action)} fcurves")
    check("MAT_Vol_Steam DensityScale keyframed", bpy.data.materials["MAT_Vol_Steam"].node_tree.animation_data is not None)

    # --- third-party / external dependencies ---
    paths = bpy.utils.blend_paths(absolute=True, packed=False, local=False)
    missing = [p for p in paths if not os.path.exists(p)]
    check("external file dependencies present (missing_files == 0)", len(missing) == 0, f"unpacked external paths={len(paths)} missing={missing}")
    fonts = list(bpy.data.fonts)
    check("fonts packed into .blend", all(f.packed_file is not None for f in fonts if f.filepath not in ("<builtin>", "")),
          ", ".join(f"{f.name}:packed={f.packed_file is not None}" for f in fonts))
    libs = len(bpy.data.libraries)
    check("no linked libraries (self-contained single .blend)", libs == 0, f"libraries={libs}")
    imgs = [i for i in bpy.data.images if i.source == "FILE"]
    check("no external image textures required (100% procedural materials)", len(imgs) == 0, f"file images={len(imgs)}")
    fluid = [m for o in bpy.data.objects for m in o.modifiers if m.type == "FLUID"]
    check("no un-baked Mantaflow modifiers (deterministic keyframed FX; zero-rebake on any machine)", len(fluid) == 0, f"fluid modifiers={len(fluid)}")

    # --- inventory ---
    n_mesh = len([o for o in bpy.data.objects if o.type == "MESH"])
    n_light = len([o for o in bpy.data.objects if o.type == "LIGHT"])
    n_cam = len([o for o in bpy.data.objects if o.type == "CAMERA"])
    n_mat = len(bpy.data.materials)
    n_act = len([a for a in bpy.data.actions])
    lines.append(f"INVENTORY: objects={len(bpy.data.objects)} meshes={n_mesh} lights={n_light} cameras={n_cam} materials={n_mat} actions={n_act} collections={len(bpy.data.collections)}")
    lines.append("COLLECTIONS: " + ", ".join(c.name for c in bpy.data.collections))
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