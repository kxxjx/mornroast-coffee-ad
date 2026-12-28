# -*- coding: utf-8 -*-
"""verify_bake.py — bid step (2): "第 200/260 帧咖啡液网格存在、不重烘".

Under the bid's fallback clause ("Mantaflow 烘焙超时则液体改曲线网格 + 粒子滴落（目录与承诺不变）"),
v1.0 ships deterministic keyframed FX meshes + procedural volume instead of a Mantaflow cache.
This verifier proves that the coffee liquid mesh exists at frames 200 and 260 on a fresh open with
zero bake step, and that scrubbing away and back reproduces the exact same evaluated geometry
(deterministic playback, no re-bake, no cache needed).

Run: blender --background 01_project/coffee_ad.blend --python verify/verify_bake.py
Writes verify/bake_report.txt
"""
import bpy
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPORT = os.path.join(ROOT, "verify", "bake_report.txt")
lines = []
fails = []


def check(name, cond, detail=""):
    ok = bool(cond)
    lines.append(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f" :: {detail}" if detail else ""))
    if not ok:
        fails.append(name)


def eval_bounds(ob, dg):
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    mw = ev.matrix_world
    zs = [(mw @ v.co).z for v in me.vertices]
    nv = len(me.vertices)
    ev.to_mesh_clear()
    return nv, min(zs), max(zs)


def main():
    sc = bpy.context.scene
    lines.append("=== verify_bake.py :: cache-free playback under the bid fallback clause ===")
    lines.append('BID_CLAUSE: "Mantaflow 烘焙超时则液体改曲线网格+粒子滴落（目录与承诺不变）"')
    lines.append("APPROACH: deterministic keyframed mesh FX (liquid meniscus, crema w/ Wave ripples, bevel-curve streams, 11 drips, 18 splashes) + procedural Principled Volume steam; zero simulation caches; 03_cache/README.txt documents the fallback.")
    lines.append("NOTE: this replaces the bid's Mantaflow-cache wording (03_cache cache frames = simulation frames). All other promises are unchanged.")

    liq = bpy.data.objects.get("FX_Coffee_Liquid")
    crema = bpy.data.objects.get("FX_Crema_Top")
    steam_mat = bpy.data.materials.get("MAT_Vol_Steam")
    check("FX_Coffee_Liquid object exists", liq is not None)
    check("FX_Crema_Top object exists", crema is not None)
    check("MAT_Vol_Steam material exists", steam_mat is not None)

    fluid_mods = [f"{o.name}:{m.name}" for o in bpy.data.objects for m in o.modifiers if m.type == "FLUID"]
    check("zero FLUID (Mantaflow) modifiers — nothing to bake", len(fluid_mods) == 0, f"found={fluid_mods}")
    fluid_datablocks = len(getattr(bpy.data, "fluid_fluid", []))
    check("zero fluid simulation datablocks in .blend", fluid_datablocks == 0, f"fluid datablocks={fluid_datablocks}")

    # fresh open -> scrub to 200 / 260 (no bake op called anywhere)
    for f, lo, hi in ((200, 0.050, 0.090), (260, 0.070, 0.092)):
        sc.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        nv, zmin, zmax = eval_bounds(liq, dg)
        check(f"f{f}: coffee liquid mesh exists inside cup on fresh open (no re-bake)",
              nv > 0 and lo < zmax < hi, f"verts={nv} top_z={zmax*1000:.2f} mm (bottom {zmin*1000:.2f} mm)")

    # determinism: scrub away and back, compare evaluated geometry
    sc.frame_set(200); dg = bpy.context.evaluated_depsgraph_get(); a = eval_bounds(liq, dg)
    sc.frame_set(400); dg = bpy.context.evaluated_depsgraph_get(); _ = eval_bounds(liq, dg)
    sc.frame_set(150); dg = bpy.context.evaluated_depsgraph_get(); _ = eval_bounds(liq, dg)
    sc.frame_set(200); dg = bpy.context.evaluated_depsgraph_get(); b = eval_bounds(liq, dg)
    sc.frame_set(260); dg = bpy.context.evaluated_depsgraph_get(); c1 = eval_bounds(liq, dg)
    sc.frame_set(60);  dg = bpy.context.evaluated_depsgraph_get(); _ = eval_bounds(liq, dg)
    sc.frame_set(260); dg = bpy.context.evaluated_depsgraph_get(); c2 = eval_bounds(liq, dg)
    same200 = a[0] == b[0] and abs(a[2] - b[2]) < 1e-7
    same260 = c1[0] == c2[0] and abs(c1[2] - c2[2]) < 1e-7
    check("f200 re-evaluated after scrubbing 400/150 -> identical geometry (no simulation drift)",
          same200, f"verts {a[0]}=={b[0]}, top_z {a[2]*1000:.4f} vs {b[2]*1000:.4f} mm")
    check("f260 re-evaluated after scrubbing 60 -> identical geometry (deterministic, cache-free)",
          same260, f"verts {c1[0]}=={c2[0]}, top_z {c1[2]*1000:.4f} vs {c2[2]*1000:.4f} mm")

    # animation curves that drive the cache-free FX (Blender 5.x slotted actions: layers/strips/channelbags)
    def fcurve_count(action):
        if action is None:
            return 0
        try:
            return len(action.fcurves)
        except Exception:
            pass
        n = 0
        for layer in getattr(action, "layers", []):
            for strip in layer.strips:
                for bag in getattr(strip, "channelbags", []):
                    n += len(bag.fcurves)
        if n == 0:
            for layer in getattr(action, "layers", []):
                for strip in layer.strips:
                    for bag in getattr(strip, "channelbags", []):
                        for fc in bag.fcurves:
                            n += len(fc.keyframe_points)
        return n
    n_liq = fcurve_count(liq.animation_data.action if liq and liq.animation_data else None)
    n_crema = fcurve_count(crema.animation_data.action if crema and crema.animation_data else None)
    steam_fc = fcurve_count(steam_mat.node_tree.animation_data.action if steam_mat and steam_mat.node_tree and steam_mat.node_tree.animation_data else None)
    check("liquid / crema / steam driven by keyframes (liquid fcurves>=3, crema>=10, steam DensityScale keyed)",
          n_liq >= 3 and n_crema >= 10 and steam_fc > 0, f"liquid fcurves={n_liq}, crema fcurves={n_crema}, steam fcurves={steam_fc}")

    # cache directory contents & missing external cache references
    cache_dir = os.path.join(ROOT, "03_cache")
    cache_files = [f for f in os.listdir(cache_dir)] if os.path.isdir(cache_dir) else []
    check("03_cache holds documentation only (no binary simulation cache required)",
          cache_files == ["README.txt"], f"files={cache_files}")
    missing = [p for p in bpy.utils.blend_paths(absolute=True) if not os.path.exists(p)]
    check("no missing cache/external paths on fresh open", len(missing) == 0, f"missing={missing}")
    check("frame range 1..432 so 200 & 260 lie inside the shot timeline", sc.frame_start == 1 and sc.frame_end == 432, f"{sc.frame_start}..{sc.frame_end}")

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