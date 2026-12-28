# -*- coding: utf-8 -*-
"""verify_fx.py — verifies the deterministic FX animation is alive at key frames (liquid mesh at f200/f260, crema, streams, steam)
without any bake step.  (Bid fallback clause: Mantaflow replaced by keyframed mesh FX + procedural volume; zero cache, zero re-bake.)

Run: blender-launcher.exe --background 01_project/coffee_ad.blend --python verify/verify_fx.py
Writes verify/fx_report.txt
"""
import bpy
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPORT = os.path.join(ROOT, "verify", "fx_report.txt")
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
    xs = [(mw @ v.co).x for v in me.vertices]
    ys = [(mw @ v.co).y for v in me.vertices]
    ev.to_mesh_clear()
    return (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))


def main():
    sc = bpy.context.scene
    dg = bpy.context.evaluated_depsgraph_get()
    lines.append("=== verify_fx.py :: deterministic FX at key frames (no bake required) ===")
    liq = bpy.data.objects["FX_Coffee_Liquid"]
    crema = bpy.data.objects["FX_Crema_Top"]
    steam_mat = bpy.data.materials["MAT_Vol_Steam"]
    sL = bpy.data.objects["Stream_L"]
    sR = bpy.data.objects["Stream_R"]

    rows = []
    for f in (150, 200, 260, 300, 400, 412):
        sc.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        lb = eval_bounds(liq, dg)
        cb = eval_bounds(crema, dg)
        ds = steam_mat.node_tree.nodes["DensityScale"].outputs[0].default_value
        bf = sL.data.bevel_factor_end
        rows.append((f, lb[4], lb[5], cb[0], cb[1], cb[5], bf, ds))
        lines.append(f"frame {f:3d}: liquid top_z={lb[5]*1000:6.2f} mm (bottom {lb[4]*1000:.2f})  crema width={(cb[1]-cb[0])*1000:5.1f} mm top_z={cb[5]*1000:6.2f} mm  stream_end={bf:.2f}  steam_density={ds:.1f}")

    d = {r[0]: r for r in rows}
    check("f200: coffee liquid mesh exists inside cup (no re-bake)", d[200][2] > 0.050 and d[200][2] < 0.090, f"top_z={d[200][2]*1000:.1f} mm")
    check("f260: coffee liquid mesh exists inside cup (no re-bake)", d[260][2] > 0.070 and d[260][2] < 0.092, f"top_z={d[260][2]*1000:.1f} mm")
    check("liquid rises monotonically 150 -> 200 -> 260 -> 300", d[150][2] < d[200][2] < d[260][2] < d[300][2], f"{d[150][2]*1000:.1f} < {d[200][2]*1000:.1f} < {d[260][2]*1000:.1f} < {d[300][2]*1000:.1f} mm")
    check("f260: liquid top stays below cup rim (0.1016 m) and below crema", 0.080 < d[260][2] < 0.1016)
    check("crema surface grows from f200 to f300", d[300][4] - d[300][3] > d[200][4] - d[200][3] and (d[300][4] - d[300][3]) > 0.060,
          f"width f200={(d[200][4]-d[200][3])*1000:.1f} mm, f300={(d[300][4]-d[300][3])*1000:.1f} mm")
    check("streams closed at f150 (before brew) and open at f260", d[150][6] < 0.01 and d[260][6] > 0.99, f"bevel_factor_end {d[150][6]:.2f} -> {d[260][6]:.2f}")
    check("steam density 0 at f150/f200, active by f300, soft during cup carry f400, strong again by f412", d[150][7] < 0.01 and d[200][7] < 0.01 and d[300][7] > 50 and d[400][7] > 30 and d[412][7] > 100,
          f"{d[150][7]:.1f} / {d[200][7]:.1f} / {d[300][7]:.1f} / {d[400][7]:.1f} / {d[412][7]:.1f}")
    check("stream tube geometry exists on both spouts", len(sL.data.splines) == 1 and len(sR.data.splines) == 1 and sL.data.bevel_depth > 0.001)
    check("zero fluid/bake modifiers in file", len([m for o in bpy.data.objects for m in o.modifiers if m.type == "FLUID"]) == 0)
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
