# -*- coding: utf-8 -*-
"""cx_fx.py — coffee liquid, crema (with wave ripples), espresso streams, drips, splash droplets."""
import bpy
import bmesh
import math
import random
from mathutils import Vector
from cx_util import add_mesh, revolve, clamp, ease, lerp
from cx_machine import CUP_POS, CUP_Y, SPOUTS

FPS = 24
# vertical anchors (metres, world)
LIQ_Z0 = 0.0458
LIQ_ZMAX = 0.0885
LIQ_H = LIQ_ZMAX - LIQ_Z0
R_BOT = 0.0234
R_TOP = 0.0368
SPOUT_Z = 0.1265
X_L = SPOUTS[0].x   # -0.0125
X_R = SPOUTS[1].x   # +0.0125

# ---- choreography anchors (frames) ----
F_PRE_IN = 164        # pre-infusion starts (first drops)
F_PRE_END = 183
F_STREAM_ON = 178     # streams emerge
F_STREAM_FULL = 186
F_STREAM_CUT0 = 276   # streams begin to cut
F_STREAM_CUT1 = 283
F_FILL0 = 164
F_FILL1 = 282


def frac_at(f):
    """Liquid fill fraction 0..1 as a function of frame."""
    if f <= F_FILL0:
        return 0.0
    if f <= F_PRE_END:
        t = (f - F_FILL0) / float(F_PRE_END - F_FILL0)
        return lerp(0.025, 0.105, t * t)
    if f <= F_FILL1:
        t = (f - F_PRE_END) / float(F_FILL1 - F_PRE_END)
        return lerp(0.105, 1.0, ease(t))
    return 1.0


def z_liq(f):
    return LIQ_Z0 + LIQ_H * frac_at(f)


def r_surf(f):
    return R_BOT + (R_TOP - R_BOT) * frac_at(f)


def crema_reveal(f):
    if f <= 168:
        return 0.0
    if f >= 242:
        return 1.0
    t = (f - 168) / float(242 - 168)
    return ease(t)


def build_fx(coll_cup, coll_helpers, mats):
    out = {}
    # ---- swirl control empty (object coords of crema follow its rotation) ----
    swirl = bpy.data.objects.new("CTRL_Swirl", None)
    swirl.empty_display_size = 0.04
    swirl.location = (CUP_POS.x, CUP_Y, 0.090)
    coll_helpers.objects.link(swirl)
    out["swirl"] = swirl

    # ---- liquid volume inside the cup (frustum, scaled in Z) ----
    seg = 96
    verts, faces = [], []
    # bottom ring (z=0, r=R_BOT) & top ring (z=LIQ_H, r=R_TOP), plus caps
    for k, (r, z) in enumerate(((R_BOT, 0.0), (R_TOP, LIQ_H))):
        for i in range(seg):
            a = 2 * math.pi * i / seg
            verts.append((r * math.cos(a), r * math.sin(a), z))
    for i in range(seg):
        j = (i + 1) % seg
        faces.append((i, j, seg + j, seg + i))
    # caps
    faces.append(tuple(range(seg - 1, -1, -1)))
    faces.append(tuple(range(seg, 2 * seg)))
    liq = add_mesh("FX_Coffee_Liquid", verts, faces, coll_cup, mats["liquid"], smooth=True, recalc=True)
    liq.location = (CUP_POS.x, CUP_Y, LIQ_Z0)
    liq.scale = (1, 1, 0.02)
    out["liquid"] = liq

    # ---- crema disc with radial grid for ripples ----
    rings, sectors = 30, 72
    cverts, cfaces = [(0.0, 0.0, 0.0)], []
    for ri in range(1, rings + 1):
        rr = R_TOP * (ri / float(rings)) ** 0.92
        for si in range(sectors):
            a = 2 * math.pi * si / sectors
            cverts.append((rr * math.cos(a), rr * math.sin(a), 0.0))
    for si in range(sectors):
        j = (si + 1) % sectors
        cfaces.append((0, 1 + si, 1 + j))
    for ri in range(0, rings - 1):
        b0 = 1 + ri * sectors
        b1 = 1 + (ri + 1) * sectors
        for si in range(sectors):
            sj = (si + 1) % sectors
            cfaces.append((b0 + si, b1 + si, b1 + sj, b0 + sj))
    crema = add_mesh("FX_Crema_Top", cverts, cfaces, coll_cup, mats["crema"], smooth=True)
    crema.location = (CUP_POS.x, CUP_Y, LIQ_ZMAX + 0.0006)
    # slight dome: move vertices up a bit by radius (soft meniscus)
    for v in crema.data.vertices:
        rr = math.hypot(v.co.x, v.co.y)
        v.co.z = 0.00045 * (1.0 - (rr / R_TOP) ** 2) + 0.00025 * (rr / R_TOP) ** 6
    # wave modifiers driven by the two impact points
    for nm, sx in (("Ripple_R", X_R), ("Ripple_L", X_L)):
        w = crema.modifiers.new(nm, "WAVE")
        w.use_x = True
        w.use_y = True
        w.use_cyclic = True
        w.use_normal = True
        w.height = 0.0
        w.width = 0.0026
        w.narrowness = 1.7
        w.speed = 0.020
        w.start_position_x = sx
        w.start_position_y = 0.0
        w.time_offset = 0.0
        w.lifetime = 0.0
        w.damping_time = 0.55
        w.falloff_radius = 0.038
    out["crema"] = crema

    # ---- espresso streams from the two spouts ----
    streams = []
    for nm, sx in (("Stream_L", X_L), ("Stream_R", X_R)):
        pts = [(sx, CUP_Y, SPOUT_Z + 0.0005),
               (sx * 0.96, CUP_Y, SPOUT_Z - 0.010),
               (sx * 1.02, CUP_Y, LIQ_Z0 + 0.018),
               (sx, CUP_Y, LIQ_Z0 + 0.0015)]
        st = _stream_curve(nm, pts, coll_cup, mats["stream"])
        streams.append(st)
    out["streams"] = streams

    # ---- pre-infusion drops + post-extraction drips + splash droplets ----
    drops = []
    # (spout index, start frame, fall duration, radius)
    plan = [
        (1, 165, 9, 0.0026), (0, 169, 9, 0.0022), (1, 171, 8, 0.0024),
        (0, 176, 8, 0.0022), (1, 180, 7, 0.0022),
        # post-extraction drips (S03 opening: "last drop falls")
        (1, 289.5, 9, 0.0026), (0, 297.0, 10, 0.0022), (1, 306.0, 9, 0.0024),
        (0, 318.0, 10, 0.0019), (1, 334.0, 9, 0.0016), (0, 356.0, 10, 0.0013),
    ]
    for i, (si, f0, dur, rad) in enumerate(plan):
        sx = SPOUTS[si].x
        z_end = z_liq(int(f0 + dur)) + 0.001
        d = _make_droplet(f"FX_Drip_{i:02d}", rad, coll_cup, mats["stream"], sx, CUP_Y, SPOUT_Z, z_end, f0, dur)
        drops.append(d)
    out["drops"] = drops

    # splash droplets during the pour
    splashes = []
    random.seed(77)
    sf = 188.0
    sidx = 0
    while sf < 274:
        side = 1 if sidx % 2 == 0 else -1
        if sidx % 4 in (0, 1):
            sx = side * 0.0125
        else:
            sx = side * 0.0125 * random.uniform(0.75, 1.15)
        z_base = z_liq(int(sf)) + 0.0012
        rad = random.uniform(0.0007, 0.00125)
        sp = _make_splash(f"FX_Splash_{sidx:02d}", rad, coll_cup, mats["stream"],
                          (sx + random.uniform(-0.004, 0.004), CUP_Y + random.uniform(-0.004, 0.004), z_base),
                          sf, random.uniform(9, 14), random.uniform(0.0055, 0.0105),
                          random.uniform(-0.006, 0.006))
        splashes.append(sp)
        sf += random.uniform(3.4, 6.2)
        sidx += 1
    out["splashes"] = splashes
    return out


def _stream_curve(name, pts, coll, mat):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.resolution_u = 28
    cu.bevel_depth = 0.00155
    cu.bevel_resolution = 7
    cu.use_fill_caps = True
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(len(pts) - 1)
    radii = [1.18, 1.02, 0.86, 0.80]
    for bp, p, r in zip(sp.bezier_points, pts, radii):
        bp.co = Vector(p)
        bp.handle_left_type = "AUTO"
        bp.handle_right_type = "AUTO"
        bp.radius = r
    cu.bevel_factor_start = 0.0
    cu.bevel_factor_end = 0.0
    ob = bpy.data.objects.new(name, cu)
    coll.objects.link(ob)
    cu.materials.append(mat)
    return ob


def _uv_sphere_data(name, radius, loc, coll, mat, seg=20, rings=12, smooth=True):
    verts, faces = [], []
    verts.append((0, 0, radius))
    for r in range(1, rings):
        phi = math.pi * r / rings
        z = radius * math.cos(phi)
        rr = radius * math.sin(phi)
        for s in range(seg):
            th = 2 * math.pi * s / seg
            verts.append((rr * math.cos(th), rr * math.sin(th), z))
    verts.append((0, 0, -radius))
    # top cap
    for s in range(seg):
        faces.append((0, 1 + s, 1 + (s + 1) % seg))
    for r in range(0, rings - 2):
        a = 1 + r * seg
        b = a + seg
        for s in range(seg):
            sj = (s + 1) % seg
            faces.append((a + s, b + s, b + sj, a + sj))
    last = len(verts) - 1
    b = 1 + (rings - 2) * seg
    for s in range(seg):
        faces.append((last, b + (s + 1) % seg, b + s))
    ob = add_mesh(name, verts, faces, coll, mat, smooth=True, recalc=True)
    ob.location = loc
    return ob


def _make_droplet(name, rad, coll, mat, x, y, z0, z1, f0, dur):
    ob = _uv_sphere_data(name, rad, (x, y, z0), coll, mat, seg=16, rings=10)
    ob["fx_kind"] = "drip"
    ob["fx_f0"] = f0
    ob["fx_dur"] = dur
    ob["fx_x"] = x
    ob["fx_y"] = y
    ob["fx_z0"] = z0
    ob["fx_z1"] = z1
    return ob


def _make_splash(name, rad, coll, mat, start, f0, dur, height, dx):
    ob = _uv_sphere_data(name, rad, start, coll, mat, seg=12, rings=8)
    ob["fx_kind"] = "splash"
    ob["fx_f0"] = f0
    ob["fx_dur"] = dur
    ob["fx_start"] = tuple(start)
    ob["fx_height"] = height
    ob["fx_dx"] = dx
    return ob