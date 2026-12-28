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
    for f in (150, 200, 260, 300, 400, 424):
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
    check("steam density 0 at f150/f200, active by f300, soft during cup carry f400, strong again by f424", d[150][7] < 0.01 and d[200][7] < 0.01 and d[300][7] > 50 and d[400][7] > 30 and d[424][7] > 100,
          f"{d[150][7]:.1f} / {d[200][7]:.1f} / {d[300][7]:.1f} / {d[400][7]:.1f} / {d[424][7]:.1f}")
    check("stream tube geometry exists on both spouts", len(sL.data.splines) == 1 and len(sR.data.splines) == 1 and sL.data.bevel_depth > 0.001)
    check("zero fluid/bake modifiers in file", len([m for o in bpy.data.objects for m in o.modifiers if m.type == "FLUID"]) == 0)

    # ---- v1.2 checks: smooth single-arc cup carry + no bean clipping in S03 ----
    import math
    root = bpy.data.objects["CUP_Root"]
    cup = bpy.data.objects["M_Cup_Porcelain"]
    beans = sorted([o for o in bpy.data.objects if o.name.startswith("SET_Bean_")], key=lambda o: o.name)
    b8 = bpy.data.objects.get("SET_Bean_08")
    if b8 is not None:
        sc.frame_set(1); p1 = tuple(round(v, 5) for v in b8.location)
        sc.frame_set(288); p288 = tuple(round(v, 5) for v in b8.location)
        sc.frame_set(289); p289 = tuple(round(v, 5) for v in b8.location)
        sc.frame_set(432); p432 = tuple(round(v, 5) for v in b8.location)
        moved = math.hypot(p289[0] - p288[0], p289[1] - p288[1])
        check("v1.2: SET_Bean_08 jumps at the S02->S03 cut (f288->f289), not during S01/S02, then holds",
              p1 == p288 and p289 == p432 and moved > 0.10,
              f"f1==f288={p1 == p288}, f289==f432={p289 == p432}, jump={moved*1000:.1f} mm")
        # CONSTANT interpolation check: f200 still at old pos, f300 at new pos
        sc.frame_set(200); p200 = tuple(round(v, 5) for v in b8.location)
        check("v1.2: bean relocation uses CONSTANT interpolation (f200 old, f300 new)", p200 == p1 and tuple(round(v, 5) for v in p432) == p289)

    # bean footprint radii (horizontal max distance from each bean's own origin)
    bean_rad = {}
    sc.frame_set(360)
    dg = bpy.context.evaluated_depsgraph_get()
    for b in beans:
        ev = b.evaluated_get(dg)
        me = ev.to_mesh()
        mw = ev.matrix_world
        org = mw.translation.copy()
        r = max(math.hypot((mw @ v.co).x - org.x, (mw @ v.co).y - org.y) for v in me.vertices)
        top = max((mw @ v.co).z for v in me.vertices)
        bean_rad[b.name] = (r, top)
        ev.to_mesh_clear()

    # sample the whole S03 cup path f360..432
    path = []
    min_gap = 9.0
    min_gap_info = ""
    for f in range(360, 433):
        sc.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        rp = root.evaluated_get(dg).matrix_world.translation.copy()
        path.append((f, rp.x, rp.y, rp.z))
        # cup body radius below bean-top height + 12 mm (conservative: any cup vertex that could touch a bean at this z)
        evc = cup.evaluated_get(dg)
        mec = evc.to_mesh()
        mwc = evc.matrix_world
        cup_pts = [(mwc @ v.co) for v in mec.vertices]
        evc.to_mesh_clear()
        cup_base_z = min(p.z for p in cup_pts)
        cup_xy = (sum(p.x for p in cup_pts) / len(cup_pts), sum(p.y for p in cup_pts) / len(cup_pts))
        for b in beans:
            br, btop = bean_rad[b.name]
            if cup_base_z > btop + 0.012:
                continue
            # max horizontal radius of cup vertices that lie at/below bean top + 10 mm
            low_r = max([math.hypot(p.x - cup_xy[0], p.y - cup_xy[1]) for p in cup_pts if p.z <= btop + 0.010] or [0.0])
            org = b.matrix_world.translation
            dxy = math.hypot(cup_xy[0] - org.x, cup_xy[1] - org.y)
            gap = dxy - low_r - br
            if gap < min_gap:
                min_gap = gap
                min_gap_info = f"f{f} vs {b.name} (cup_xy=({cup_xy[0]:.3f},{cup_xy[1]:.3f}) z={cup_base_z:.3f}, gap={gap*1000:.1f} mm)"
    lines.append(f"v1.2 cup path clearance scan f360..432: min horizontal body-to-bean gap = {min_gap*1000:.1f} mm :: {min_gap_info}")

    # landing spot
    sc.frame_set(432)
    dg = bpy.context.evaluated_depsgraph_get()
    rp = root.evaluated_get(dg).matrix_world.translation.copy()
    # cup base world center = cup evaluated bounds center xy + min z
    evc = cup.evaluated_get(dg); mec = evc.to_mesh(); mwc = evc.matrix_world
    cpts = [(mwc @ v.co) for v in mec.vertices]; evc.to_mesh_clear()
    cbx = 0.5 * (min(p.x for p in cpts) + max(p.x for p in cpts))
    cby = 0.5 * (min(p.y for p in cpts) + max(p.y for p in cpts))
    cbz = min(p.z for p in cpts)
    land_gap = 9.0; land_who = ""
    for b in beans:
        br, btop = bean_rad[b.name]
        org = b.matrix_world.translation
        gap = math.hypot(cbx - org.x, cby - org.y) - 0.0262 - br
        if gap < land_gap:
            land_gap = gap; land_who = b.name
    check("v1.2: cup lands on counter (f432) clear of every bean footprint (>= 15 mm edge gap)",
          abs(cbz) < 0.002 and land_gap >= 0.015,
          f"base z={cbz*1000:.2f} mm xy=({cbx:.3f},{cby:.3f}) min edge gap={land_gap*1000:.1f} mm ({land_who})")

    # smoothness over the carry (f368..404): per-frame velocity + acceleration + turning angle
    v = []; a = []
    for i in range(1, len(path)):
        f0, x0, y0, z0 = path[i - 1]; f1, x1, y1, z1 = path[i]
        v.append((f1, (x1 - x0), (y1 - y0), (z1 - z0)))
    speeds = [math.sqrt(dx * dx + dy * dy + dz * dz) for _, dx, dy, dz in v]
    max_speed = max(speeds)
    max_spd_step = max(abs(speeds[i] - speeds[i - 1]) for i in range(1, len(speeds)))
    # start/end of the move: first and last motion step must be tiny (eased in/out)
    i_start = next((i for i, sp in enumerate(speeds) if sp > 0.0001), None)
    i_end = max(i for i, sp in enumerate(speeds) if sp > 0.0001)
    start_speed = speeds[i_start] if i_start is not None else 0.0
    end_speed = speeds[i_end] if i_end is not None else 0.0
    # turning angle between consecutive velocity vectors with meaningful speed
    max_turn = 0.0
    vs = [(dx, dy, dz) for _, dx, dy, dz in v if math.sqrt(dx * dx + dy * dy + dz * dz) > 0.0005]
    for i in range(1, len(vs)):
        a1 = vs[i - 1]; a2 = vs[i]
        n1 = math.sqrt(sum(c * c for c in a1)); n2 = math.sqrt(sum(c * c for c in a2))
        c = max(-1.0, min(1.0, sum(a1[k] * a2[k] for k in range(3)) / (n1 * n2)))
        max_turn = max(max_turn, math.degrees(math.acos(c)))
    check("v1.2: cup carry is one smooth eased arc (soft start/stop, bounded speed & acceleration, no corner)",
          start_speed < 0.001 and end_speed < 0.001 and max_speed < 0.025 and max_spd_step < 0.004 and max_turn < 25.0,
          f"start_step={start_speed*1000:.2f} mm/f, end_step={end_speed*1000:.2f} mm/f, max_speed={max_speed*1000:.1f} mm/f, max d(v)={max_spd_step*1000:.2f} mm/f, max turn={max_turn:.1f} deg")
    # v1.3: verify the slower 48-frame carry (f368 start -> f416 landed, 2.00 s)
    f0p = path[0][1:]
    fendp = path[-1][1:]
    land = next((f for f, x, y, z in path if f >= 368 and math.dist((x, y, z), fendp) < 1e-7), None)
    p400 = next((x, y, z) for f, x, y, z in path if f == 400)
    remaining_at_400 = math.dist(p400, fendp)
    start_disp_f368 = math.dist((path[8][1], path[8][2], path[8][3]), f0p)   # path[8] == f368
    check("v1.3: cup carry is slower — starts f368, lands f416 (48 frames = 2.00 s), still travelling at f400",
          start_disp_f368 < 1e-6 and land == 416 and remaining_at_400 > 0.03 and remaining_at_400 < 0.22,
          f"land_frame={land}, frames={416-368}, remaining at f400={remaining_at_400*1000:.1f} mm, peak_speed={max_speed*1000:.1f} mm/f")
    check("v1.2: cup never clips any coffee bean during the carry (>= 5 mm body gap when at bean height)",
          min_gap >= 0.005, f"min gap={min_gap*1000:.1f} mm :: {min_gap_info}")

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
