# -*- coding: utf-8 -*-
"""cx_machine.py — hero espresso machine, portafilter, cup, kitchen set, armature rig."""
import bpy
import math
import random
from mathutils import Vector
from cx_util import (box, revolve, strut, curve_tube, text_obj, join, apply_transform,
                     weight_all, get_coll, look_at, add_mesh, FONT_PATH)

D2R = math.pi / 180.0

# ---------------------------------------------------------------- shared anchors (metres)
GROUP_C = Vector((0.0, -0.158, 0.192))          # group head centre on front fascia
CUP_POS = Vector((0.0, -0.205, 0.038))          # cup base centre on drip grille
CUP_Y = -0.205
SPOUTS = [Vector((-0.0125, -0.205, 0.126)), Vector((0.0125, -0.205, 0.126))]
GAUGE_C = Vector((-0.078, -0.1640, 0.278))
GAUGE_R = 0.036
BREW_C = Vector((0.078, -0.1638, 0.278))
PF_PIVOT = Vector((0.0, -0.205, 0.172))


def gauge_angle_deg(p):
    """Pressure (bar, 0..15) -> needle direction angle in the XZ dial plane (deg, CCW from +X)."""
    return 225.0 - max(0.0, min(15.0, p)) / 15.0 * 270.0


def _extrude_polygon_y(name, pts_xz, y0, thick, coll, mat=None):
    """Flat polygon in XZ plane extruded along +Y from y0 to y0+thick."""
    n = len(pts_xz)
    verts = [(x, y0, z) for (x, z) in pts_xz] + [(x, y0 + thick, z) for (x, z) in pts_xz]
    faces = [list(range(n)), list(range(2 * n - 1, n - 1, -1))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i))
    return add_mesh(name, verts, faces, coll, mat)


def _dial_face_material():
    m = bpy.data.materials.get("MAT_Gauge_Face")
    if m:
        return m
    m = bpy.data.materials.new("MAT_Gauge_Face")
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (0.86, 0.81, 0.69, 1)
    b.inputs["Roughness"].default_value = 0.42
    b.inputs["Coat Weight"].default_value = 0.25
    return m


def _linen_material():
    m = bpy.data.materials.get("MAT_Linen")
    if m:
        return m
    m = bpy.data.materials.new("MAT_Linen")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (0.47, 0.41, 0.33, 1)
    b.inputs["Roughness"].default_value = 0.92
    b.inputs["Sheen Weight"].default_value = 0.35
    b.inputs["Sheen Roughness"].default_value = 0.5
    return m


def build_machine(coll, mats, font):
    P = []
    # ---- base plinth -------------------------------------------------------
    P.append(box("M_Base_Plinth", (0.326, 0.386, 0.030), (0, 0.002, 0.015), coll, mats["black_matte"], bevel=0.006, seg=3))
    P.append(box("M_Base_Trim", (0.329, 0.389, 0.0022), (0, 0.002, 0.0290), coll, mats["brass"], bevel=0.001, seg=2))
    # ---- main housing ------------------------------------------------------
    P.append(box("M_Body_Main", (0.300, 0.330, 0.315), (0, 0.0125, 0.1875), coll, mats["steel"], bevel=0.013, seg=5))
    # top cap plate
    P.append(box("M_Top_Cap", (0.303, 0.333, 0.011), (0, 0.0125, 0.3505), coll, mats["steel"], bevel=0.0035, seg=3))
    # cup-warming rail (polished tube)
    rail_pts = [(-0.118, -0.108, 0.356), (-0.118, -0.108, 0.388), (-0.118, 0.118, 0.388),
                (0.118, 0.118, 0.388), (0.118, -0.108, 0.388), (0.118, -0.108, 0.356)]
    P.append(curve_tube("M_Top_Rail", rail_pts, 0.0032, coll, mats["chrome"], res=12, bevel_res=6, handle="VECTOR"))
    # ---- front fascia & trims ---------------------------------------------
    P.append(box("M_Front_Fascia", (0.258, 0.012, 0.300), (0, -0.1568, 0.194), coll, mats["black_matte"], bevel=0.006, seg=3))
    P.append(box("M_Front_Trim_Top", (0.260, 0.006, 0.0032), (0, -0.1618, 0.3435), coll, mats["brass"], bevel=0.0012, seg=2))
    P.append(box("M_Front_Trim_Bot", (0.260, 0.006, 0.0022), (0, -0.1618, 0.0455), coll, mats["brass"], bevel=0.0010, seg=2))
    # ---- walnut side panels ------------------------------------------------
    for sx, nm in ((-1, "L"), (1, "R")):
        P.append(box(f"M_Side_Walnut_{nm}", (0.008, 0.270, 0.244), (sx * 0.1518, 0.020, 0.190), coll,
                     mats["walnut"], bevel=0.0035, seg=3))
        P.append(box(f"M_Side_Brass_Top_{nm}", (0.0045, 0.272, 0.0028), (sx * 0.1530, 0.020, 0.3135), coll,
                     mats["brass"], bevel=0.001, seg=2))
        P.append(box(f"M_Side_Brass_Bot_{nm}", (0.0045, 0.272, 0.0028), (sx * 0.1530, 0.020, 0.0665), coll,
                     mats["brass"], bevel=0.001, seg=2))
    # ---- brand wordmark ----------------------------------------------------
    P.append(text_obj("M_Badge_Wordmark", "MORNROAST", 0.0150, coll, font, mats["brass"],
                      loc=(0, -0.1638, 0.3265), rot=(90 * D2R, 0, 0), extrude=0.0007, bevel=0.00018, spacing=1.22))
    P.append(text_obj("M_Badge_Tagline", "ESPRESSO  ·  MILANO", 0.0036, coll, font, mats["brass"],
                      loc=(0, -0.1635, 0.3170), rot=(90 * D2R, 0, 0), extrude=0.0004, spacing=1.35))
    # ---- pressure gauge ----------------------------------------------------
    gx, gy, gz = GAUGE_C
    # chrome bezel ring (built along +Z then rotated to face -Y)
    bez_prof = [(0.0305, 0.0), (0.0358, 0.0), (0.0392, 0.0022), (0.0392, 0.0062), (0.0366, 0.0088),
                (0.0318, 0.0088), (0.0305, 0.0072), (0.0305, 0.0)]
    P.append(revolve("M_Gauge_Bezel", bez_prof, coll, mats["chrome"], seg=72,
                     loc=(gx, gy - 0.0002, gz), rot=(90 * D2R, 0, 0)))
    # dial face
    face_mat = _dial_face_material()
    P.append(revolve("M_Gauge_Face", [(0, 0), (0.0312, 0), (0.0312, 0.0008), (0, 0.0008)], coll, face_mat,
                     seg=72, loc=(gx, gy - 0.0002, gz), rot=(90 * D2R, 0, 0)))
    # ticks and numerals on the dial (y just in front of face)
    yt = gy - 0.0011
    for k in range(0, 31):
        bar = k * 0.5
        major = (k % 6 == 0)
        mid = (k % 2 == 0 and not major)
        if not major and not mid and (k % 2 != 0):
            continue
        th = gauge_angle_deg(bar) * D2R
        ln = 0.0052 if major else (0.0036 if mid else 0.0022)
        rr = 0.0300 - ln / 2.0 if major else 0.0305 - ln / 2.0
        wd = 0.00135 if major else 0.00085
        tk = box(f"M_Gauge_Tick_{k:02d}", (ln, 0.0005, wd),
                 (gx + rr * math.cos(th), yt, gz + rr * math.sin(th)), coll, mats["black_gloss"],
                 bevel=0.0002, seg=1, rot=(0, (90 * D2R - th), 0), smooth=False)
        P.append(tk)
    for bar, lbl in ((0, "0"), (3, "3"), (6, "6"), (9, "9"), (12, "12"), (15, "15")):
        th = gauge_angle_deg(bar) * D2R
        rr = 0.0195 if len(lbl) == 1 else 0.0190
        P.append(text_obj(f"M_Gauge_Num_{lbl}", lbl, 0.0046 if len(lbl) == 1 else 0.0040, coll, font,
                          mats["black_matte"], loc=(gx + rr * math.cos(th), yt - 0.0002, gz + rr * math.sin(th)),
                          rot=(90 * D2R, 0, 0), extrude=0.00015))
    P.append(text_obj("M_Gauge_Unit", "bar", 0.0036, coll, font, mats["black_matte"],
                      loc=(gx, yt - 0.0002, gz - 0.0135), rot=(90 * D2R, 0, 0), extrude=0.00015))
    # needle (separate object, rigged) — points along +X at rest, pivot at origin
    needle_pts = [(-0.0105, 0.0022), (-0.0045, 0.0026), (0.0080, 0.00175), (0.0272, 0.00055),
                  (0.0288, 0.0), (0.0272, -0.00055), (0.0080, -0.00175), (-0.0045, -0.0026),
                  (-0.0105, -0.0022)]
    needle = _extrude_polygon_y("M_Gauge_Needle", needle_pts, -0.00045, 0.0009, coll, mats["copper"])
    needle.location = (gx, gy - 0.0018, gz)
    P.append(needle)
    # centre cap
    P.append(revolve("M_Gauge_Cap", [(0, 0), (0.0038, 0), (0.0038, 0.0016), (0.0024, 0.0026), (0, 0.0026)], coll,
                     mats["chrome"], seg=32, loc=(gx, gy - 0.0020, gz), rot=(90 * D2R, 0, 0)))
    # ---- brew button + LED ring -------------------------------------------
    bx, by, bz = BREW_C
    ring_prof = [(0.0148, 0.0), (0.0218, 0.0), (0.0232, 0.0016), (0.0232, 0.0042), (0.0216, 0.0056),
                 (0.0148, 0.0056), (0.0148, 0.0)]
    P.append(revolve("M_Btn_Ring_Chrome", [(0.0228, 0.0), (0.0248, 0.0), (0.0256, 0.0012), (0.0256, 0.0044),
                                           (0.0244, 0.0056), (0.0228, 0.0056), (0.0228, 0.0)], coll, mats["chrome"],
                     seg=64, loc=(bx, by - 0.0002, bz), rot=(90 * D2R, 0, 0)))
    P.append(revolve("M_Btn_Ring_LED", ring_prof, coll, mats["led_brew"], seg=64,
                     loc=(bx, by - 0.0006, bz), rot=(90 * D2R, 0, 0)))
    btn = revolve("M_Btn_Brew_Cap", [(0, 0), (0.0146, 0), (0.0146, 0.0046), (0.0128, 0.0058), (0, 0.0058)],
                  coll, mats["black_gloss"], seg=48, loc=(bx, by - 0.0004, bz), rot=(90 * D2R, 0, 0))
    P.append(btn)
    # power LED dot
    P.append(revolve("M_LED_Power_Dot", [(0, 0), (0.0030, 0), (0.0030, 0.0012), (0.0016, 0.0022), (0, 0.0022)],
                     coll, mats["led_power"], seg=24, loc=(bx + 0.030, by - 0.0008, bz + 0.032),
                     rot=(90 * D2R, 0, 0)))
    # temperature readout
    P.append(text_obj("M_Screen_Temp", "93°C", 0.0088, coll, font, mats["screen"],
                      loc=(bx, by - 0.0012, bz - 0.0355), rot=(90 * D2R, 0, 0), extrude=0.00025, spacing=1.05))
    # ---- group head (chrome bell) -----------------------------------------
    gh_prof = [(0, 0), (0.050, 0), (0.050, 0.006), (0.0468, 0.0105), (0.0468, 0.026), (0.0436, 0.0305),
               (0.0436, 0.048), (0.0408, 0.052), (0.0408, 0.060), (0.0352, 0.060), (0.0352, 0.052),
               (0.0332, 0.048), (0.0332, 0.020), (0, 0.018)]
    P.append(revolve("M_GroupHead_Bell", gh_prof, coll, mats["steel"], seg=96,
                     loc=(GROUP_C.x, GROUP_C.y, GROUP_C.z), rot=(90 * D2R, 0, 0)))
    # group head collar ring (brass accent)
    P.append(revolve("M_GroupHead_Collar", [(0.0468, 0.0), (0.0512, 0.0), (0.0512, 0.0045), (0.0468, 0.0045), (0.0468, 0.0)],
                     coll, mats["brass"], seg=96, loc=(GROUP_C.x, GROUP_C.y - 0.0105, GROUP_C.z),
                     rot=(90 * D2R, 0, 0)))
    # two hex bolts on the group head front
    for sx in (-1, 1):
        P.append(revolve(f"M_GroupHead_Bolt_{'L' if sx < 0 else 'R'}",
                         [(0, 0), (0.0040, 0), (0.0040, 0.0022), (0.0022, 0.0032), (0, 0.0032)], coll, mats["chrome"], seg=6,
                         loc=(sx * 0.022, GROUP_C.y - 0.0585, GROUP_C.z + 0.010), rot=(90 * D2R, 0, 0), smooth=False))
    # ---- drip tray ---------------------------------------------------------
    P.append(box("M_DripTray_Body", (0.300, 0.160, 0.022), (0, -0.236, 0.021), coll, mats["steel"], bevel=0.005, seg=3))
    P.append(box("M_DripTray_Lip", (0.302, 0.007, 0.032), (0, -0.318, 0.026), coll, mats["steel"], bevel=0.002, seg=2))
    for i in range(13):
        x = -0.126 + i * 0.021
        P.append(box(f"M_Grille_Bar_{i:02d}", (0.0078, 0.142, 0.0050), (x, -0.236, 0.0348), coll, mats["chrome"],
                     bevel=0.0018, seg=2))
    P.append(box("M_Grille_Rim_F", (0.296, 0.006, 0.0048), (0, -0.309, 0.0345), coll, mats["chrome"], bevel=0.0015, seg=2))
    P.append(box("M_Grille_Rim_B", (0.296, 0.006, 0.0048), (0, -0.163, 0.0345), coll, mats["chrome"], bevel=0.0015, seg=2))
    # ---- steam wand --------------------------------------------------------
    wand_pts = [(0.132, -0.118, 0.286), (0.152, -0.152, 0.290), (0.158, -0.225, 0.246),
                (0.150, -0.263, 0.140), (0.141, -0.272, 0.074)]
    P.append(curve_tube("M_SteamWand", wand_pts, 0.0040, coll, mats["chrome"], res=24, bevel_res=8,
                        radii=[1.0, 1.0, 0.94, 0.86, 0.78]))
    P.append(strut("M_SteamWand_Grip", (0.137, -0.133, 0.288), (0.1535, -0.196, 0.286), 0.0062, 0.0062, coll,
                   mats["black_matte"], seg=32))
    P.append(revolve("M_SteamWand_Joint", [(0, 0), (0.0105, 0), (0.0105, 0.010), (0.0075, 0.014), (0, 0.014)],
                     coll, mats["chrome"], seg=32, loc=(0.122, -0.122, 0.279), rot=(0, 90 * D2R, 0)))
    P.append(strut("M_SteamWand_Tip", (0.1430, -0.2705, 0.086), (0.1398, -0.2728, 0.067), 0.0050, 0.0034, coll,
                   mats["chrome"], seg=24))
    P.append(revolve("M_SteamWand_TipRing", [(0.0042, 0), (0.0060, 0), (0.0060, 0.0035), (0.0042, 0.0035), (0.0042, 0)],
                     coll, mats["brass"], seg=24, loc=(0.1431, -0.2704, 0.0835)))
    # ---- steam knob on right side -----------------------------------------
    P.append(strut("M_SteamKnob_Shaft", (0.150, -0.045, 0.232), (0.170, -0.045, 0.232), 0.0055, 0.0055, coll,
                   mats["chrome"], seg=24))
    knob_prof = [(0, 0), (0.0155, 0), (0.0205, 0.0035), (0.0218, 0.0125), (0.0192, 0.0205), (0.012, 0.0235), (0, 0.0235)]
    P.append(revolve("M_SteamKnob_Walnut", knob_prof, coll, mats["walnut"], seg=48,
                     loc=(0.168, -0.045, 0.232), rot=(0, 90 * D2R, 0)))
    P.append(revolve("M_SteamKnob_Cap", [(0, 0), (0.0068, 0), (0.0068, 0.0016), (0.004, 0.0022), (0, 0.0022)],
                     coll, mats["brass"], seg=32, loc=(0.1912, -0.045, 0.232), rot=(0, 90 * D2R, 0)))
    # back vent slots (for silhouette) — small dark boxes on rear panel
    for k in range(7):
        P.append(box(f"M_BackVent_{k}", (0.012, 0.002, 0.11), (-0.06 + k * 0.02, 0.1778, 0.20), coll,
                     mats["black_matte"], bevel=0.001, seg=1, smooth=False))

    # ======================= PORTAFILTER (rigged) ===========================
    pf = []
    basket_prof = [(0.0, 0.0), (0.0355, 0.0), (0.0378, 0.0035), (0.0398, 0.022), (0.0418, 0.030),
                   (0.0418, 0.0325), (0.0396, 0.0325), (0.0394, 0.0295), (0.0372, 0.022), (0.0352, 0.0065),
                   (0.0, 0.0065)]
    pf.append(revolve("PF_Basket", basket_prof, coll, mats["chrome"], seg=72, loc=(0, -0.205, 0.150)))
    bed = revolve("PF_CoffeeBed", [(0, 0), (0.0352, 0), (0.0352, 0.0035), (0.031, 0.0062), (0.018, 0.0078), (0, 0.0082)],
                  coll, mats["coffee_bed"], seg=64, loc=(0, -0.205, 0.1570))
    pf.append(bed)
    for sx in (-1, 1):
        pf.append(box(f"PF_Lug_{'L' if sx < 0 else 'R'}", (0.012, 0.009, 0.006), (sx * 0.0435, -0.205, 0.1765), coll,
                      mats["chrome"], bevel=0.0018, seg=2))
    pf.append(revolve("PF_Boss", [(0, 0), (0.0095, 0), (0.0095, 0.004), (0.0165, 0.008), (0.0165, 0.014), (0, 0.014)],
                      coll, mats["chrome"], seg=48, loc=(0, -0.205, 0.136)))
    for sx, nm in ((-1, "L"), (1, "R")):
        pf.append(strut(f"PF_Spout_{nm}", (sx * 0.0065, -0.205, 0.141), (sx * 0.0125, -0.205, 0.1265),
                        0.0050, 0.0042, coll, mats["chrome"], seg=24))
        pf.append(revolve(f"PF_SpoutTip_{nm}", [(0.0030, 0), (0.0045, 0), (0.0045, 0.0045), (0.0030, 0.0045), (0.0030, 0)],
                          coll, mats["chrome"], seg=24, loc=(sx * 0.0125, -0.205, 0.1215)))
    # walnut handle
    pf.append(strut("PF_Ferrule", (0.036, -0.205, 0.1700), (0.058, -0.205, 0.1685), 0.0128, 0.0128, coll,
                    mats["chrome"], seg=40))
    pf.append(strut("PF_Handle", (0.056, -0.205, 0.1686), (0.156, -0.205, 0.1615), 0.0112, 0.0140, coll,
                    mats["walnut"], seg=40))
    pf.append(revolve("PF_HandleCap", [(0, 0), (0.0142, 0), (0.0142, 0.0022), (0.010, 0.0044), (0, 0.0044)], coll,
                      mats["brass"], seg=40, loc=(0.1555, -0.205, 0.1615), rot=(0, 90 * D2R, 0)))
    pf_obj = join(pf, "M_Portafilter")
    apply_transform(pf_obj)
    weight_all(pf_obj, "pf_handle")

    # ======================= STEAM WAND (rig mesh, optional bones) ==========
    # keep wand as curves (not deformed); armature still has a steam_wand bone for pose reference.

    return {"portafilter": pf_obj, "needle": needle, "brew_button": btn}


def build_cup(coll, mats):
    prof = [(0.0238, 0.0), (0.0262, 0.0), (0.0262, 0.0032), (0.0282, 0.0044), (0.0302, 0.0120),
            (0.0342, 0.0280), (0.0382, 0.0470), (0.0407, 0.0595), (0.0417, 0.0625), (0.0417, 0.0636),
            (0.0397, 0.0636), (0.0392, 0.0616), (0.0362, 0.0475), (0.0322, 0.0280), (0.0282, 0.0120),
            (0.0236, 0.0084), (0.0, 0.0074)]
    cup = revolve("M_Cup_Porcelain", prof, coll, mats["porcelain"], seg=96, loc=CUP_POS)
    # handle on +X side (kept as a curve object, material porcelain)
    pts = [(0.0402, CUP_Y, 0.0885), (0.0640, CUP_Y, 0.0915), (0.0735, CUP_Y, 0.0730),
           (0.0655, CUP_Y, 0.0555), (0.0418, CUP_Y, 0.0530)]
    handle = curve_tube("M_Cup_Handle", pts, 0.0042, coll, mats["porcelain"], res=32, bevel_res=8,
                        radii=[1.0, 1.05, 1.05, 1.05, 1.0])
    return cup, handle


def build_rig(coll, parts):
    arm_data = bpy.data.armatures.new("RIG_Machine_Data")
    arm = bpy.data.objects.new("RIG_Machine", arm_data)
    coll.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    def bone(name, head, tail, parent=None, roll=0.0):
        b = eb.new(name)
        b.head = Vector(head)
        b.tail = Vector(tail)
        b.roll = roll
        if parent:
            b.parent = eb[parent]
        return b

    bone("root", (0, 0, 0.02), (0, 0, 0.10))
    bone("pf_handle", PF_PIVOT, PF_PIVOT + Vector((0.10, 0, 0)), "root")
    bone("gauge_needle", GAUGE_C, GAUGE_C + Vector((0.05, 0, 0)), "root")
    bone("steam_wand", (0.132, -0.118, 0.286), (0.158, -0.225, 0.246), "root")
    bone("steam_wand_tip", (0.158, -0.225, 0.246), (0.141, -0.272, 0.074), "steam_wand")
    bpy.ops.object.mode_set(mode="OBJECT")

    # bind portafilter
    pf = parts["portafilter"]
    m = pf.modifiers.new("Armature", "ARMATURE")
    m.object = arm
    pf.parent = arm

    # bind needle
    needle = parts["needle"]
    weight_all(needle, "gauge_needle")
    m2 = needle.modifiers.new("Armature", "ARMATURE")
    m2.object = arm
    needle.parent = arm

    # bind button cap (so it can be pressed through the root bone? use own bone)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    b = arm_data.edit_bones.new("brew_button")
    b.head = BREW_C
    b.tail = BREW_C + Vector((0, 0, 0.04))
    b.parent = arm_data.edit_bones["root"]
    bpy.ops.object.mode_set(mode="OBJECT")
    btn = parts["brew_button"]
    weight_all(btn, "brew_button")
    m3 = btn.modifiers.new("Armature", "ARMATURE")
    m3.object = arm
    btn.parent = arm

    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"
    arm.show_in_front = True
    return arm


def build_set(coll, mats, font):
    random.seed(20261228)
    P = []
    # countertop
    P.append(box("SET_Counter", (2.8, 1.6, 0.055), (0.0, -0.30, -0.0275), coll, mats["counter"], bevel=0.008, seg=4))
    # wall
    P.append(box("SET_BackWall", (3.2, 0.02, 1.7), (0.0, 0.585, 0.60), coll, mats["wall"], bevel=0.002, seg=1))
    # vertical walnut slat panel behind machine
    k = 0
    x = -1.42
    while x <= 1.42:
        P.append(box(f"SET_Slat_{k:02d}", (0.030, 0.020, 1.55), (x, 0.558, 0.60), coll, mats["slat"], bevel=0.005, seg=2))
        x += 0.048
        k += 1
    # narrow brass inlay strip along the wall
    P.append(box("SET_WallBrass", (2.9, 0.012, 0.010), (0.0, 0.540, 0.365), coll, mats["brass"], bevel=0.002, seg=2))
    # floating shelf at the back-right
    P.append(box("SET_Shelf", (0.95, 0.16, 0.028), (0.62, 0.455, 0.50), coll, mats["walnut"], bevel=0.004, seg=3))

    # --- props --------------------------------------------------------------
    # ceramic pitcher (matte cream) behind-right
    pitcher = revolve("SET_Pitcher", [(0.0, 0.0), (0.046, 0.0), (0.048, 0.006), (0.056, 0.03), (0.063, 0.07),
                                      (0.058, 0.105), (0.047, 0.125), (0.050, 0.140), (0.047, 0.143),
                                      (0.043, 0.127), (0.054, 0.104), (0.0585, 0.069), (0.0515, 0.031),
                                      (0.043, 0.009), (0.0, 0.008)],
                     coll, mats["porcelain"], seg=64, loc=(0.375, 0.20, 0.0))
    P.append(pitcher)
    P.append(curve_tube("SET_Pitcher_Handle", [(0.425, 0.20, 0.125), (0.479, 0.20, 0.117), (0.482, 0.20, 0.070),
                                               (0.448, 0.20, 0.040), (0.418, 0.20, 0.038)], 0.0058, coll,
                        mats["porcelain"], radii=[1.0, 1.0, 1.0, 1.0, 1.0]))
    # black canister with brass lid, back-left
    P.append(revolve("SET_Canister", [(0, 0), (0.050, 0), (0.052, 0.005), (0.052, 0.115), (0.048, 0.118), (0, 0.118)],
                     coll, mats["black_matte"], seg=64, loc=(-0.400, 0.225, 0)))
    P.append(revolve("SET_Canister_Lid", [(0, 0), (0.050, 0), (0.053, 0.004), (0.050, 0.012), (0.018, 0.016), (0, 0.016)],
                     coll, mats["brass"], seg=64, loc=(-0.400, 0.225, 0.118)))
    # stack of saucers at left mid-ground
    for i in range(3):
        P.append(revolve(f"SET_Saucer_{i}", [(0, 0), (0.040, 0), (0.048, 0.004), (0.074, 0.012), (0.076, 0.015),
                                             (0.072, 0.015), (0.046, 0.008), (0.036, 0.004), (0, 0.004)],
                         coll, mats["porcelain"], seg=72, loc=(-0.315, -0.005, 0.001 + i * 0.0065)))
    # folded linen napkin front-right
    P.append(box("SET_Linen", (0.145, 0.105, 0.010), (0.265, -0.165, 0.005), coll, _linen_material(),
                 bevel=0.004, seg=2, rot=(0, 0, -0.25)))
    # coffee beans scattered on the counter (bokeh foreground / hero)
    bean_mesh = None
    bean_positions = [
        (-0.205, -0.305), (-0.170, -0.342), (-0.245, -0.352), (-0.300, -0.305), (-0.135, -0.372),
        (0.150, -0.365), (0.205, -0.340), (0.255, -0.385), (0.315, -0.330), (0.105, -0.398),
        (0.360, -0.395), (-0.335, -0.375), (-0.075, -0.405), (0.420, -0.300), (-0.420, -0.310),
        (0.185, -0.295), (0.230, -0.250), (-0.265, -0.255), (0.330, -0.235), (-0.360, -0.240),
    ]
    for i, (bx_, by_) in enumerate(bean_positions):
        b = revolve(f"SET_Bean_{i:02d}", [(0, 0), (0.0044, 0.0), (0.0060, 0.0020), (0.0062, 0.0044), (0.0046, 0.0064),
                                          (0, 0.0070)], coll, mats["bean"], seg=20, loc=(bx_, by_, 0.0),
                    rot=(0.0, 0.0, 0.0))
        b.scale = (1.45, 0.98, 0.62)
        b.rotation_euler = (random.uniform(-0.25, 0.25), random.uniform(-0.25, 0.25), random.uniform(0, 6.28))
        b.location.z = 0.0044
        P.append(b)

    # small cup stack on top of the machine (two upside-down porcelain cups, back-left)
    top_cup_prof = [(0.0, 0.0074), (0.0236, 0.0084), (0.0282, 0.0120), (0.0322, 0.0280), (0.0362, 0.0475),
                    (0.0392, 0.0616), (0.0397, 0.0636), (0.0417, 0.0636), (0.0417, 0.0625), (0.0407, 0.0595),
                    (0.0382, 0.0470), (0.0342, 0.0280), (0.0302, 0.0120), (0.0282, 0.0044), (0.0262, 0.0032),
                    (0.0262, 0.0), (0.0, 0.0)]
    # top-of-machine cups removed in look pass 2 (kept silhouette clean for hero end frame)
    return P