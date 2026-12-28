# -*- coding: utf-8 -*-
"""cx_anim.py — all choreography: cameras/DOF, armature bones, LED, liquids, streams, drips, title."""
import bpy
import math
from mathutils import Vector, Quaternion
from cx_util import clamp, ease, lerp, set_key, all_fcurves, smooth_action
import cx_fx as FX
from cx_machine import GAUGE_C, BREW_C, gauge_angle_deg, PF_PIVOT

D2R = math.pi / 180.0


# ============================================================================= generic
def smooth_id(idblock, linear_paths=None):
    act = idblock.animation_data.action if idblock.animation_data else None
    if not act:
        return
    fcs = []
    if hasattr(act, "fcurves") and len(getattr(act, "fcurves", [])) > 0:
        fcs = list(act.fcurves)
    else:
        try:
            for layer in act.layers:
                for strip in layer.strips:
                    for bag in strip.channelbags:
                        fcs.extend(bag.fcurves)
        except Exception:
            pass
    for fc in fcs:
        dp = fc.data_path
        lin = False
        if linear_paths:
            for lp in linear_paths:
                if lp in dp:
                    lin = True
                    break
        for kp in fc.keyframe_points:
            if lin:
                kp.interpolation = "LINEAR"
            else:
                kp.interpolation = "BEZIER"
                kp.handle_left_type = "AUTO_CLAMPED"
                kp.handle_right_type = "AUTO_CLAMPED"
        fc.update()


def _bone_local_quat(arm, name):
    return arm.data.bones[name].matrix_local.to_quaternion()


def set_bone_rot_world(arm, name, axis_world, angle, frame):
    pb = arm.pose.bones[name]
    q = _bone_local_quat(arm, name)
    la = (q.inverted() @ Vector(axis_world)).normalized()
    pb.rotation_mode = "QUATERNION"
    quat = Quaternion(la, angle)
    if quat.w < 0.0:  # keep quaternion hemisphere continuous so F-curves interpolate the short way
        quat.negate()
    pb.rotation_quaternion = quat
    pb.keyframe_insert("rotation_quaternion", frame=frame)


def add_bone_rot_world(arm, name, axis_world, angle, frame):
    """Compose rotation on top of existing pose rotation (for multi-axis)."""
    pb = arm.pose.bones[name]
    q = _bone_local_quat(arm, name)
    la = (q.inverted() @ Vector(axis_world)).normalized()
    pb.rotation_mode = "QUATERNION"
    pb.rotation_quaternion = pb.rotation_quaternion @ Quaternion(la, angle)
    pb.keyframe_insert("rotation_quaternion", frame=frame)


def set_bone_loc_world(arm, name, offset_world, frame):
    pb = arm.pose.bones[name]
    q = _bone_local_quat(arm, name)
    pb.location = q.inverted() @ Vector(offset_world)
    pb.keyframe_insert("location", frame=frame)


# ============================================================================= cameras
CAM_KEYS = {
    "S01": [
        # frame, location, target, fstop
        (1, (-0.860, -1.300, 0.620), (0.020, -0.020, 0.215), 4.5),
        (58, (-0.600, -0.990, 0.475), (0.015, -0.100, 0.215), 4.0),
        (120, (-0.330, -0.600, 0.350), (0.000, -0.186, 0.208), 3.4),
    ],
    "S02": [
        (121, (0.325, -1.140, 0.285), (0.035, -0.185, 0.220), 3.2),
        (156, (0.300, -1.040, 0.268), (0.025, -0.196, 0.208), 2.9),
        (204, (0.228, -0.740, 0.188), (0.006, -0.208, 0.114), 2.2),
        (252, (0.190, -0.640, 0.172), (0.004, -0.207, 0.103), 2.1),
        (288, (0.272, -1.110, 0.258), (0.028, -0.190, 0.202), 2.8),
    ],
    "S03": [
        (289, (0.115, -0.520, 0.162), (0.000, -0.207, 0.098), 2.2),
        (312, (0.085, -0.560, 0.178), (0.000, -0.200, 0.105), 2.4),
        (378, (-0.330, -1.000, 0.385), (0.040, -0.095, 0.176), 3.8),
        (432, (-0.640, -1.330, 0.585), (0.075, -0.040, 0.190), 4.4),
    ],
}


def animate_cameras(cams):
    for key in ("S01", "S02", "S03"):
        cam = cams[key]
        for f, loc, tgt, fs in CAM_KEYS[key]:
            cam.location = Vector(loc)
            d = Vector(tgt) - Vector(loc)
            cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
            cam.keyframe_insert("location", frame=f)
            cam.keyframe_insert("rotation_euler", frame=f)
            cam.data.dof.focus_distance = d.length
            cam.data.dof.aperture_fstop = fs
            cam.data.keyframe_insert("dof.focus_distance", frame=f)
            cam.data.keyframe_insert("dof.aperture_fstop", frame=f)
        smooth_action(cam)
        smooth_action(cam.data)


# ============================================================================= rig
def pressure_at(f):
    """Espresso pressure profile in bar over the timeline (frames)."""
    if f < 160:
        return 0.0
    if f < 166:
        return 0.0
    if f < 176:  # pre-infusion ramp
        t = (f - 166) / 10.0
        return lerp(0.0, 3.2, ease(t))
    if f < 184:
        return 3.2 + 0.15 * math.sin((f - 176) * 0.8)
    if f < 196:  # bloom drop
        t = (f - 184) / 12.0
        return lerp(3.2, 2.1, ease(t))
    if f < 226:  # ramp to 9 bar
        t = (f - 196) / 30.0
        return lerp(2.1, 9.0, ease(t))
    if f < 286:  # hold 9 bar with micro jitter
        return 9.0 + 0.10 * math.sin((f - 226) * 0.55) + 0.05 * math.sin((f - 226) * 1.37)
    if f < 304:  # pressure release (starts right at the S02 pull-back)
        t = (f - 286) / 18.0
        return lerp(9.0, 0.35, ease(t))
    if f < 340:
        return lerp(0.35, 0.0, (f - 304) / 36.0)
    return 0.0


def animate_rig(arm, fx_objs=None):
    # ---------------- portafilter lock (S02 opening) ----------------
    # f121: lowered 11 mm, yaw -33 deg; f135 lift & turn; f150 locked with tiny overshoot; settle f156
    keys_rot = [(1, -33.0), (121, -33.0), (133, -19.0), (146, 1.6), (151, -0.8), (156, 0.0), (432, 0.0)]
    keys_z = [(1, -0.011), (121, -0.011), (132, -0.004), (144, 0.0006), (150, 0.0), (432, 0.0)]
    for f, deg in keys_rot:
        set_bone_rot_world(arm, "pf_handle", (0, 0, 1), deg * D2R, f)
    for f, dz in keys_z:
        set_bone_loc_world(arm, "pf_handle", (0, 0, dz), f)

    # ---------------- gauge needle follows pressure ----------------
    frames = list(range(1, 433, 2))
    for f in frames:
        p = pressure_at(f)
        th = gauge_angle_deg(p) * D2R
        set_bone_rot_world(arm, "gauge_needle", (0, 1, 0), -th, f)

    # ---------------- brew button press (bone translation along +Y) ----------------
    for f, dy in ((1, 0.0), (155, 0.0), (159, 0.0028), (164, 0.0), (432, 0.0)):
        set_bone_loc_world(arm, "brew_button", (0, dy, 0), f)

    # smooth all bone curves: needle linear-ish (auto clamped works too)
    if arm.animation_data and arm.animation_data.action:
        act = arm.animation_data.action
        fcs = []
        if hasattr(act, "fcurves") and len(getattr(act, "fcurves", [])) > 0:
            fcs = list(act.fcurves)
        else:
            try:
                for layer in act.layers:
                    for strip in layer.strips:
                        for bag in strip.channelbags:
                            fcs.extend(bag.fcurves)
            except Exception:
                pass
        for fc in fcs:
            for kp in fc.keyframe_points:
                kp.interpolation = "BEZIER"
                kp.handle_left_type = "AUTO_CLAMPED"
                kp.handle_right_type = "AUTO_CLAMPED"
            fc.update()


# ============================================================================= LED / materials
def _emission_strength(mat, value, frame):
    nt = mat.node_tree
    node = nt.nodes.get("Emission")
    node.inputs["Strength"].default_value = value
    nt.keyframe_insert(data_path='nodes["Emission"].inputs[1].default_value', frame=frame)


def animate_emissives(mats):
    # brew ring LED
    for f, v in ((1, 0.0), (16, 0.0), (30, 0.95), (154, 0.95), (158, 3.8), (162, 5.2), (274, 5.2),
                 (282, 1.4), (432, 1.0)):
        _emission_strength(mats["led_brew"], v, f)
    # power LED wakes in S01
    for f, v in ((1, 0.0), (4, 0.0), (6, 3.0), (8, 0.4), (10, 4.5), (14, 6.0), (18, 5.2), (432, 5.2)):
        _emission_strength(mats["led_power"], v, f)
    # title fade-in (S03 — only after the camera has pulled back to the hero wide)
    for f, v in ((1, 0.0), (382, 0.0), (402, 3.0), (432, 3.0)):
        _emission_strength(mats["title_main"], v, f)
    for f, v in ((1, 0.0), (388, 0.0), (408, 1.9), (432, 1.9)):
        _emission_strength(mats["title_sub"], v, f)
    # stream flowing bump (mapping Z location animates)
    nt = mats["stream"].node_tree
    for f, v in ((1, 0.0), (176, 0.0), (282, 9.0), (432, 9.0)):
        nt.nodes["FlowMapping"].inputs["Location"].default_value[2] = v
        nt.keyframe_insert(data_path='nodes["FlowMapping"].inputs[1].default_value', frame=f, index=2)
    smooth_id(mats["stream"].node_tree, linear_paths=["FlowMapping"])
    for nm in ("led_brew", "led_power", "title_main", "title_sub"):
        smooth_id(mats[nm].node_tree)


# ============================================================================= fx
def animate_fx(fx, cams, mats):
    liq = fx["liquid"]
    crema = fx["crema"]
    swirl = fx["swirl"]
    streams = fx["streams"]

    # ---- liquid fill (xy shrinks with fill so it never pokes through the cup wall) ----
    for f in (1, 160, 164, 168, 174, 180, 186, 194, 204, 216, 228, 240, 252, 264, 274, 282, 300, 432):
        frac = max(FX.frac_at(f) if f >= 164 else 0.02, 0.02)
        sxy = max(0.05, FX.r_surf(f) / FX.R_TOP - 0.004)
        liq.scale = (sxy, sxy, frac)
        liq.keyframe_insert("scale", frame=f)

    # ---- crema disc follows surface, grows ----
    cframes = (1, 164, 168, 172, 178, 184, 190, 198, 206, 214, 222, 232, 242, 254, 266, 276, 282, 288,
               296, 306, 320, 340, 370, 432)
    for f in cframes:
        frac = FX.frac_at(f)
        reveal = FX.crema_reveal(f)
        sxy = max(0.0005, (FX.r_surf(f) / FX.R_TOP) * reveal) if frac > 0 else 0.0005
        crema.location = (FX.CUP_POS.x, FX.CUP_Y, FX.z_liq(f) + 0.0006)
        crema.scale = (sxy, sxy, 1.0)
        crema.keyframe_insert("location", frame=f)
        crema.keyframe_insert("scale", frame=f)
    # ripples
    for nm in ("Ripple_R", "Ripple_L"):
        w = crema.modifiers[nm]
        for f, h in ((1, 0.0), (164, 0.0), (168, 0.00035), (184, 0.00060), (270, 0.00060), (282, 0.00050),
                     (296, 0.00046), (340, 0.00036), (432, 0.00030)):
            w.height = h
            crema.keyframe_insert(data_path=f'modifiers["{nm}"].height', frame=f)
        w.time_offset = 0.0
        crema.keyframe_insert(data_path=f'modifiers["{nm}"].time_offset', frame=1)
        w.time_offset = 18.0
        crema.keyframe_insert(data_path=f'modifiers["{nm}"].time_offset', frame=432)
    smooth_id(crema.data if False else crema)

    # ---- espresso streams ----
    for si, st in enumerate(streams):
        cu = st.data
        sx = FX.X_L if si == 0 else FX.X_R
        # growth / cut via bevel_factor_end
        for f, v in ((1, 0.0), (175, 0.0), (179, 0.32), (186, 1.0), (275, 1.0), (279, 0.55), (283, 0.0), (432, 0.0)):
            cu.bevel_factor_end = v
            cu.keyframe_insert(data_path="bevel_factor_end", frame=f)
        # bottom points follow liquid surface + micro wobble
        for f in range(174, 290, 4):
            zl = FX.z_liq(f)
            wob = 0.00055 * math.sin(f * 0.31 + si * 1.7)
            wob2 = 0.00040 * math.sin(f * 0.43 + si * 0.8 + 1.0)
            bpts = cu.splines[0].bezier_points
            bpts[2].co = Vector((sx * 1.02 + wob, FX.CUP_Y, zl + 0.013))
            bpts[3].co = Vector((sx + wob2, FX.CUP_Y, zl + 0.0012))
            cu.keyframe_insert(data_path="splines[0].bezier_points[2].co", frame=f)
            cu.keyframe_insert(data_path="splines[0].bezier_points[3].co", frame=f)
            cu.keyframe_insert(data_path="splines[0].bezier_points[1].co", frame=f)
        # keep top endpoint steady (index 0) & handle2 auto — no keys needed for P0
        smooth_id(cu)

    # ---- drips and splashes (custom properties) ----
    for ob in bpy.data.objects:
        kind = ob.get("fx_kind")
        if kind == "drip":
            f0 = float(ob["fx_f0"])
            dur = float(ob["fx_dur"])
            x, y = ob["fx_x"], ob["fx_y"]
            z0, z1 = ob["fx_z0"], ob["fx_z1"]
            # hidden before
            ob.scale = (0.001, 0.001, 0.001)
            ob.location = (x, y, z0)
            ob.keyframe_insert("scale", frame=math.floor(f0) - 1)
            ob.keyframe_insert("location", frame=math.floor(f0) - 1)
            n = 5
            for k in range(n + 1):
                t = k / float(n)
                f = f0 + dur * t
                z = z0 - (z0 - z1) * (t ** 2)
                sz = 1.0 + 0.5 * t
                ob.location = (x, y, z)
                ob.scale = (1.0 - 0.12 * t, 1.0 - 0.12 * t, sz)
                ob.keyframe_insert("location", frame=f)
                ob.keyframe_insert("scale", frame=f)
            ob.scale = (0.001, 0.001, 0.001)
            ob.keyframe_insert("scale", frame=f0 + dur + 0.5)
            smooth_id(ob, linear_paths=["location", "scale"])
        elif kind == "splash":
            f0 = float(ob["fx_f0"])
            dur = float(ob["fx_dur"])
            x0, y0, z0 = ob["fx_start"]
            h = ob["fx_height"]
            dx = ob["fx_dx"]
            ob.scale = (0.001, 0.001, 0.001)
            ob.location = (x0, y0, z0)
            ob.keyframe_insert("scale", frame=math.floor(f0) - 1)
            ob.keyframe_insert("location", frame=math.floor(f0) - 1)
            n = 6
            for k in range(n + 1):
                t = k / float(n)
                f = f0 + dur * t
                ob.location = (x0 + dx * t, y0 + dx * 0.35 * t, z0 + h * math.sin(math.pi * t))
                s = 1.0 - 0.35 * t
                ob.scale = (s, s, s * (1.0 + 0.5 * math.sin(math.pi * t)))
                ob.keyframe_insert("location", frame=f)
                ob.keyframe_insert("scale", frame=f)
            ob.scale = (0.001, 0.001, 0.001)
            ob.keyframe_insert("scale", frame=f0 + dur + 0.5)
            smooth_id(ob, linear_paths=["location", "scale"])

    # ---- crema swirl rotation ----
    for f, deg in ((1, 0.0), (176, 0.0), (250, -55.0), (320, -92.0), (432, -118.0)):
        swirl.rotation_euler = (0, 0, deg * D2R)
        swirl.keyframe_insert("rotation_euler", frame=f)
    smooth_id(swirl)

    # ---- end-card root: hidden (scale ~0) until S03, then slides in ----
    root = cams.get("title_root")
    if root is not None:
        for f, sc_ in ((1, 0.0001), (380, 0.0001), (382, 1.0), (432, 1.0)):
            root.scale = (sc_, sc_, sc_)
            root.keyframe_insert("scale", frame=f)
        for f, y in ((1, -0.004), (376, -0.004), (412, 0.010), (432, 0.010)):
            root.location.y = y
            root.keyframe_insert("location", frame=f)
        smooth_id(root)


def animate_steam(mats):
    nt = mats["steam"].node_tree
    val = nt.nodes["DensityScale"].outputs[0]
    # v1.3: slower cup carry (f368-416) — steam stays soft while the cup travels, then billows up on the counter
    for f, v in ((1, 0.0), (282, 0.0), (292, 80.0), (312, 240.0), (350, 265.0), (368, 265.0),
                 (382, 78.0), (396, 52.0), (408, 58.0), (414, 72.0), (418, 108.0), (422, 165.0),
                 (426, 230.0), (430, 290.0), (432, 315.0)):
        val.default_value = v
        nt.keyframe_insert(data_path='nodes["DensityScale"].outputs[0].default_value', frame=f)
    drift = nt.nodes["SteamDrift"]
    for f, z in ((1, 0.0), (282, 0.0), (432, 1.15)):
        drift.inputs["Location"].default_value[2] = z
        nt.keyframe_insert(data_path='nodes["SteamDrift"].inputs[1].default_value', frame=f, index=2)
    fine = nt.nodes["SteamDriftFine"]
    for f, z in ((1, 0.0), (282, 0.0), (432, 2.20)):
        fine.inputs["Location"].default_value[2] = z
        nt.keyframe_insert(data_path='nodes["SteamDriftFine"].inputs[1].default_value', frame=f, index=2)
    # gentle side-to-side sway + counter-flowing fine fibres (adds life to the plume)
    for f in list(range(282, 433, 8)) + [432]:
        ph = (f - 282) * 0.085
        drift.inputs["Location"].default_value[0] = 0.060 * math.sin(ph * 1.05)
        drift.inputs["Location"].default_value[1] = 0.030 * math.sin(ph * 0.68 + 1.1)
        nt.keyframe_insert(data_path='nodes["SteamDrift"].inputs[1].default_value', frame=f, index=0)
        nt.keyframe_insert(data_path='nodes["SteamDrift"].inputs[1].default_value', frame=f, index=1)
        fine.inputs["Location"].default_value[0] = 0.090 * math.sin(ph * 1.45 + 0.7)
        fine.inputs["Location"].default_value[1] = 0.045 * math.sin(ph * 1.10 + 2.0)
        nt.keyframe_insert(data_path='nodes["SteamDriftFine"].inputs[1].default_value', frame=f, index=0)
        nt.keyframe_insert(data_path='nodes["SteamDriftFine"].inputs[1].default_value', frame=f, index=1)
    smooth_id(nt, linear_paths=["SteamDrift", "SteamDriftFine"])
    smooth_id(nt, linear_paths=["DensityScale"])


def animate_cup_move(fx, steam=None, lights=None):
    """v1.3 — after the last tail drop lands (f366), lift the finished cup off the drip tray and set it
    down on the walnut counter beside the machine (front-right). Everything attached to the cup
    (porcelain, handle, coffee liquid, crema, swirl control, steam plume, cup follow-spot) rides a
    dedicated CUP_Root empty; existing per-object keyframes stay local and untouched.

    Motion: ONE continuous cubic-Bezier arc in 3D (no 90-degree corner, no stop-and-go), timed with a
    quintic smootherstep so velocity AND acceleration are zero at both ends. The cup rises off the tray,
    sweeps forward around the steam-wand tip at full height, then eases down onto a spot on the right
    counter that is clear of every linen edge and coffee bean (the single bean that used to sit in the
    landing zone is relocated at the S02->S03 cut in animate_beans_s03).
    v1.3: carry extended to 48 frames (f368-416, 2.00 s) so the move reads as slow, graceful and unhurried."""
    root = bpy.data.objects.get("CUP_Root")
    if root is None:
        root = bpy.data.objects.new("CUP_Root", None)
        root.empty_display_size = 0.05
        c_cup = bpy.data.collections.get("02_CUP")
        (c_cup or bpy.context.scene.collection).objects.link(root)
    root.location = (0.0, 0.0, 0.0)

    children = [fx.get("cup"), fx.get("cup_handle"), fx.get("liquid"), fx.get("crema"), fx.get("swirl"), steam]
    if lights is not None:
        children.append(lights.get("spot_cup"))
    for ob in children:
        if ob is None:
            continue
        ob.parent = root
        # root sits at the world origin with identity transform -> parenting preserves world pose exactly
        ob.matrix_parent_inverse.identity()

    # absolute cup-base control points (world): start on tray -> lift/forward -> sweep right -> settle on counter
    P0 = Vector((0.000, -0.205, 0.038))      # on drip grille (start)
    P3 = Vector((0.350, -0.322, 0.000))      # walnut counter, right of napkin, >= 3 cm clear of every bean
    P1 = Vector((0.000, -0.355, 0.085))      # rises off tray, clears steam-wand tip (0.142,-0.273,0.070)
    P2 = Vector((0.240, -0.405, 0.090))      # full-height forward sweep in front of the wand
    F0, F_END = 368, 416                      # last drip lands f366; v1.3: 48 frames = 2.00 s slow single eased arc

    def _bez(s):
        q = 1.0 - s
        return (P0 * (q * q * q) + P1 * (3.0 * q * q * s) + P2 * (3.0 * q * s * s) + P3 * (s * s * s))

    def _abs_pos(f):
        t = (f - F0) / float(F_END - F0)
        t = max(0.0, min(1.0, t))
        s = t * t * t * (t * (t * 6.0 - 15.0) + 10.0)   # quintic smootherstep: C2-continuous ease in/out
        return _bez(s)

    root.location = (0.0, 0.0, 0.0)
    root.keyframe_insert("location", frame=1)
    root.keyframe_insert("location", frame=F0 - 1)
    for f in range(F0, F_END + 1):
        pos = _abs_pos(f)
        root.location = (pos.x, pos.y - P0.y, pos.z - P0.z)
        root.keyframe_insert("location", frame=f)
    root.location = (P3.x, P3.y - P0.y, P3.z - P0.z)
    root.keyframe_insert("location", frame=F_END + 6)
    root.keyframe_insert("location", frame=432)
    # sampled per frame; linear between samples gives the exact smooth curve without overshoot
    act = root.animation_data.action if root.animation_data else None
    if act:
        fcs = []
        if hasattr(act, "fcurves") and len(getattr(act, "fcurves", [])) > 0:
            fcs = list(act.fcurves)
        else:
            try:
                for layer in act.layers:
                    for strip in layer.strips:
                        for bag in strip.channelbags:
                            fcs.extend(bag.fcurves)
            except Exception:
                pass
        for fc in fcs:
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"
            fc.update()
    return root


def animate_beans_s03():
    """v1.2 — clear the S03 landing zone: SET_Bean_08 at (0.315,-0.330) sat inside the cup's landing footprint.
    Relocate it in front-left to (0.250,-0.440) with a CONSTANT jump exactly at the S02->S03 cut (f289),
    when the camera is on the S03 close-up and the right-hand counter is still out of frame.
    Frames 1-288 keep the original bean layout, so S01/S02 playback is unchanged."""
    ob = bpy.data.objects.get("SET_Bean_08")
    if ob is None:
        return
    old = tuple(ob.location)
    new = (0.250, -0.440, old[2])
    ob.location = old
    ob.keyframe_insert("location", frame=1)
    ob.location = new
    ob.keyframe_insert("location", frame=289)
    act = ob.animation_data.action if ob.animation_data else None
    if act:
        fcs = []
        if hasattr(act, "fcurves") and len(getattr(act, "fcurves", [])) > 0:
            fcs = list(act.fcurves)
        else:
            try:
                for layer in act.layers:
                    for strip in layer.strips:
                        for bag in strip.channelbags:
                            fcs.extend(bag.fcurves)
            except Exception:
                pass
        for fc in fcs:
            for kp in fc.keyframe_points:
                kp.interpolation = "CONSTANT"
            fc.update()


def animate_all(cams, arm, fx, mats, lights=None, steam=None):
    animate_cameras(cams)
    animate_rig(arm)
    animate_emissives(mats)
    animate_fx(fx, cams, mats)
    if steam is not None:
        animate_steam(mats)
    animate_cup_move(fx, steam=steam, lights=lights)
    animate_beans_s03()
