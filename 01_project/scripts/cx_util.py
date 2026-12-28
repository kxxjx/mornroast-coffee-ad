# -*- coding: utf-8 -*-
"""cx_util.py — geometry / scene helpers for the MORNROAST coffee ad (Blender 5.3)."""
import bpy, bmesh, math, os, random
from mathutils import Vector, Matrix, Quaternion, Euler

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
FONT_PATH = os.path.join(ROOT, "02_assets", "fonts", "NotoSerifSC-SemiBold.otf")


# ----------------------------------------------------------------------------- collections
def get_coll(name, parent=None):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        (parent if parent is not None else bpy.context.scene.collection).children.link(c)
    return c


def link(ob, coll):
    coll.objects.link(ob)
    return ob


# ----------------------------------------------------------------------------- transforms
def look_at_quat(loc, target, track="-Z", up="Y"):
    d = Vector(target) - Vector(loc)
    return d.to_track_quat(track, up)


def look_at(ob, target, track="-Z", up="Y"):
    ob.rotation_euler = look_at_quat(ob.location, target, track, up).to_euler()


# ----------------------------------------------------------------------------- meshes
def add_mesh(name, verts, faces, coll, mat=None, smooth=True, recalc=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.validate()
    if recalc:
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
    me.update()
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    if mat is not None:
        me.materials.append(mat)
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    return ob


_BOX_FACES = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]


def box(name, size, loc, coll, mat=None, bevel=0.0, seg=3, rot=(0, 0, 0), smooth=True, angle=40):
    sx, sy, sz = size
    hx, hy, hz = sx / 2.0, sy / 2.0, sz / 2.0
    verts = [(x, y, z) for z in (-hz, hz) for y in (-hy, hy) for x in (-hx, hx)]
    ob = add_mesh(name, verts, _BOX_FACES, coll, mat, smooth)
    ob.location = loc
    ob.rotation_euler = rot
    if bevel > 0:
        b = ob.modifiers.new("Bevel", "BEVEL")
        b.width = bevel
        b.segments = seg
        b.limit_method = "ANGLE"
        b.angle_limit = math.radians(angle)
        b.harden_normals = False
        if smooth:
            wn = ob.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
            wn.keep_sharp = True
            wn.weight = 60
    return ob


def revolve(name, profile, coll, mat=None, seg=96, loc=(0, 0, 0), rot=(0, 0, 0), smooth=True):
    """Lathe a (r,z) profile around +Z, ordered bottom -> top (both ends may be poles r=0)."""
    verts, faces, rings = [], [], []
    for (r, z) in profile:
        if r <= 1e-9:
            idx = len(verts)
            verts.append((0.0, 0.0, z))
            rings.append((idx, 0))
        else:
            start = len(verts)
            for i in range(seg):
                a = 2.0 * math.pi * i / seg
                verts.append((r * math.cos(a), r * math.sin(a), z))
            rings.append((start, seg))
    for k in range(len(rings) - 1):
        a0, n0 = rings[k]
        a1, n1 = rings[k + 1]
        if n0 == 0 and n1 == 0:
            continue
        for i in range(seg):
            j = (i + 1) % seg
            if n0 == 0:
                faces.append((a0, a1 + i, a1 + j))
            elif n1 == 0:
                faces.append((a0 + i, a0 + j, a1))
            else:
                faces.append((a0 + i, a0 + j, a1 + j, a1 + i))
    ob = add_mesh(name, verts, faces, coll, mat, smooth, recalc=True)
    ob.location = loc
    ob.rotation_euler = rot
    return ob


def strut(name, p0, p1, r0, r1, coll, mat=None, seg=32):
    """Truncated cone between two points (local +Z)."""
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    L = d.length
    if L < 1e-9:
        return None
    prof = [(0, 0), (r0, 0)]
    if abs(r1 - r0) > 1e-6:
        prof.append((r1, L))
    else:
        prof[1] = (r0, 0)
        prof.append((r0, L))
    prof.append((0, L))
    ob = revolve(name, prof, coll, mat, seg=seg)
    ob.location = p0
    ob.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    return ob


def curve_tube(name, pts, radius, coll, mat=None, res=24, bevel_res=6, radii=None, handle="AUTO", caps=True):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.resolution_u = res
    cu.bevel_depth = radius
    cu.bevel_resolution = bevel_res
    cu.use_fill_caps = caps
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(len(pts) - 1)
    for i, (bp, p) in enumerate(zip(sp.bezier_points, pts)):
        bp.co = Vector(p)
        bp.handle_left_type = handle
        bp.handle_right_type = handle
        if radii is not None:
            bp.radius = radii[i]
    ob = bpy.data.objects.new(name, cu)
    coll.objects.link(ob)
    if mat is not None:
        cu.materials.append(mat)
    return ob


def text_obj(name, body, size, coll, font, mat, loc=(0, 0, 0), rot=(0, 0, 0), extrude=0.0008,
             align_x="CENTER", align_y="CENTER", bevel=0.0, spacing=1.0, offset=0.0):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = body
    cu.font = font
    cu.size = size
    cu.extrude = extrude
    cu.align_x = align_x
    cu.align_y = align_y
    if bevel > 0:
        cu.bevel_depth = bevel
        cu.bevel_resolution = 2
    if spacing != 1.0:
        cu.space_character = spacing
    if offset != 0.0:
        cu.offset = offset
    ob = bpy.data.objects.new(name, cu)
    coll.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = rot
    if mat is not None:
        cu.materials.append(mat)
    return ob


def join(objs, name):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = name
    ob.data.name = name
    return ob


def apply_transform(ob, location=True, rotation=True, scale=True):
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.transform_apply(location=location, rotation=rotation, scale=scale)


def weight_all(ob, group_name):
    vg = ob.vertex_groups.get(group_name) or ob.vertex_groups.new(name=group_name)
    vg.add(list(range(len(ob.data.vertices))), 1.0, "REPLACE")
    return vg


# ----------------------------------------------------------------------------- animation helpers
def set_key(obj, data_path, value, frame, index=-1):
    if index >= 0:
        getattr(obj, data_path)[index] = value
    else:
        setattr(obj, data_path, value)
    obj.keyframe_insert(data_path=data_path, frame=frame, index=index)


def all_fcurves(ob):
    ad = ob.animation_data
    if not ad or not ad.action:
        return []
    act = ad.action
    if hasattr(act, "fcurves") and len(getattr(act, "fcurves", [])) > 0:
        return list(act.fcurves)
    # layered actions (Blender 4.4+)
    out = []
    try:
        for layer in act.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    out.extend(bag.fcurves)
    except Exception:
        pass
    return out


def smooth_action(ob, mode="BEZIER", handle="AUTO_CLAMPED", linear_paths=None):
    for fc in all_fcurves(ob):
        for kp in fc.keyframe_points:
            kp.interpolation = mode
            if mode == "BEZIER":
                kp.handle_left_type = handle
                kp.handle_right_type = handle
        fc.update()


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def lerp(a, b, t):
    return a + (b - a) * t


def map_range(x, a, b, c, d, clamp_=True):
    if b == a:
        return c
    t = (x - a) / (b - a)
    if clamp_:
        t = clamp(t)
    return c + (d - c) * t