# -*- coding: utf-8 -*-
"""cx_stage.py — world environment, lights, softboxes, cameras, end-card title, render settings."""
import bpy
import math
from mathutils import Vector
from cx_util import look_at, look_at_quat, box, text_obj

D2R = math.pi / 180.0
FPS = 24
F_END = 432


def build_world():
    w = bpy.data.worlds.get("WORLD_Mornroast") or bpy.data.worlds.new("WORLD_Mornroast")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputWorld")
    out.location = (900, 0)
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.location = (680, 0)
    nt.links.new(bg.outputs[0], out.inputs[0])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-900, 0)
    nor = nt.nodes.new("ShaderNodeVectorMath")
    nor.operation = "NORMALIZE"
    nor.location = (-700, 0)
    nt.links.new(tc.outputs["Generated"], nor.inputs[0])

    def dot_strength(dir_vec, lo, hi, color, strength, y):
        d = nt.nodes.new("ShaderNodeVectorMath")
        d.operation = "DOT_PRODUCT"
        d.location = (-480, y)
        d.inputs[1].default_value = Vector(dir_vec).normalized()
        nt.links.new(nor.outputs["Vector"], d.inputs[0])
        r = nt.nodes.new("ShaderNodeValToRGB")
        r.location = (-280, y)
        r.color_ramp.interpolation = "EASE"
        r.color_ramp.elements[0].position = lo
        r.color_ramp.elements[0].color = (0, 0, 0, 1)
        r.color_ramp.elements[1].position = hi
        r.color_ramp.elements[1].color = (color[0], color[1], color[2], 1)
        nt.links.new(d.outputs["Value"], r.inputs["Fac"])
        m = nt.nodes.new("ShaderNodeMixRGB")
        m.blend_type = "ADD"
        m.location = (-40, y)
        m.inputs[0].default_value = 1.0
        nt.links.new(r.outputs["Color"], m.inputs[2])
        m.inputs[1].default_value = (0, 0, 0, 1)
        # scale highlight by strength using a multiply mix
        mm = nt.nodes.new("ShaderNodeMixRGB")
        mm.blend_type = "MULTIPLY"
        mm.location = (120, y)
        mm.inputs[0].default_value = 1.0
        nt.links.new(r.outputs["Color"], mm.inputs[1])
        mm.inputs[2].default_value = (strength, strength, strength, 1)
        return mm

    # base gradient (by height Z)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-480, 260)
    nt.links.new(nor.outputs["Vector"], sep.inputs[0])
    base = nt.nodes.new("ShaderNodeValToRGB")
    base.location = (-280, 260)
    els = base.color_ramp.elements
    els[0].position = 0.0
    els[0].color = (0.004, 0.0035, 0.0032, 1)
    els[1].position = 1.0
    els[1].color = (0.016, 0.013, 0.010, 1)
    e2 = els.new(0.52)
    e2.color = (0.035, 0.025, 0.016, 1)
    nt.links.new(sep.outputs["Z"], base.inputs["Fac"])
    bmul = nt.nodes.new("ShaderNodeMixRGB")
    bmul.blend_type = "MULTIPLY"
    bmul.location = (120, 260)
    bmul.inputs[0].default_value = 1.0
    bmul.inputs[2].default_value = (1.0, 1.0, 1.0, 1)
    nt.links.new(base.outputs["Color"], bmul.inputs[1])

    key = dot_strength((-0.52, -0.50, 0.69), 0.80, 0.985, (1.0, 0.80, 0.58), 7.5, 40)
    rim = dot_strength((0.72, 0.35, 0.52), 0.86, 0.99, (0.55, 0.74, 1.0), 5.0, -180)
    strip = dot_strength((0.25, -0.85, 0.30), 0.92, 0.995, (1.0, 0.88, 0.70), 5.0, -400)

    # sum everything with ADD mixes
    def add(a, b, loc):
        m = nt.nodes.new("ShaderNodeMixRGB")
        m.blend_type = "ADD"
        m.location = loc
        m.inputs[0].default_value = 1.0
        nt.links.new(a.outputs["Color"], m.inputs[1])
        nt.links.new(b.outputs["Color"], m.inputs[2])
        return m

    s1 = add(bmul, key, (300, 160))
    s2 = add(s1, rim, (440, 60))
    s3 = add(s2, strip, (540, -40))
    nt.links.new(s3.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 1.0
    return w


def _area(name, loc, target, power, color, size, size_y=None, coll=None, spread=None):
    ld = bpy.data.lights.new(name, "AREA")
    ld.shape = "RECTANGLE" if size_y else "SQUARE"
    ld.size = size
    if size_y:
        ld.size_y = size_y
    ld.energy = power
    ld.color = color
    if spread is not None:
        ld.spread = spread
    ob = bpy.data.objects.new(name, ld)
    ob.location = loc
    look_at(ob, target)
    coll.objects.link(ob)
    return ob


def _emitter_plane(name, loc, target, width, height, mat, coll):
    # plane lying in XY (normal +Z) then oriented so normal faces target
    verts = [(-width / 2, -height / 2, 0), (width / 2, -height / 2, 0), (width / 2, height / 2, 0), (-width / 2, height / 2, 0)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], [(0, 1, 2, 3)])
    me.update()
    ob = bpy.data.objects.new(name, me)
    ob.location = loc
    d = Vector(target) - Vector(loc)
    ob.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    coll.objects.link(ob)
    me.materials.append(mat)
    return ob


def build_lights(coll, mats):
    out = {}
    # main warm key softbox (upper-front-left)
    out["key"] = _area("LGT_Key_Warm", (-0.82, -0.74, 0.94), (0.0, -0.10, 0.21), 46.0, (1.0, 0.82, 0.62),
                       0.75, 0.55, coll)
    # cool back rim
    out["rim"] = _area("LGT_Rim_Cool", (0.70, 0.50, 0.62), (0.0, -0.14, 0.22), 40.0, (0.60, 0.78, 1.0),
                       0.20, 0.85, coll)
    # soft warm fill from camera-right
    out["fill"] = _area("LGT_Fill_Warm", (0.55, -0.85, 0.42), (0.0, -0.19, 0.14), 6.5, (1.0, 0.90, 0.78),
                        0.85, 0.65, coll)
    # small practical spot kissing the cup / crema
    sd = bpy.data.lights.new("LGT_Spot_Cup", "SPOT")
    sd.energy = 4.5
    sd.color = (1.0, 0.86, 0.68)
    sd.spot_size = 28 * D2R
    sd.spot_blend = 0.65
    sd.shadow_soft_size = 0.03
    spot = bpy.data.objects.new("LGT_Spot_Cup", sd)
    spot.location = (0.10, -0.05, 0.56)
    look_at(spot, (0.0, -0.205, 0.085))
    coll.objects.link(spot)
    out["spot_cup"] = spot
    # morning sun accent (low warm)
    sun_d = bpy.data.lights.new("LGT_Sun_Morning", "SUN")
    sun_d.energy = 0.55
    sun_d.color = (1.0, 0.72, 0.46)
    sun_d.angle = 0.10
    sun = bpy.data.objects.new("LGT_Sun_Morning", sun_d)
    sun.rotation_euler = Vector((0.62, -0.52, -0.60)).to_track_quat("-Z", "Y").to_euler()
    coll.objects.link(sun)
    out["sun"] = sun
    # pendant bulbs in background
    bulbs = [(-0.54, 0.40, 0.78), (0.46, 0.43, 0.90), (0.06, 0.47, 1.02)]
    for i, (bx, by, bz) in enumerate(bulbs):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.022, location=(bx, by, bz), segments=16, ring_count=8)
        b = bpy.context.object
        b.name = f"SET_PendantBulb_{i}"
        b.data.materials.append(mats["bulb"])
        for c in list(b.users_collection):
            c.objects.unlink(b)
        coll.objects.link(b)
        # cord
        from cx_util import strut
        strut(f"SET_PendantCord_{i}", (bx, by, bz + 0.02), (bx, by, 1.5), 0.0016, 0.0016, coll, mats["black_matte"], seg=8)
        pd = bpy.data.lights.new(f"LGT_Pendant_{i}", "POINT")
        pd.energy = 5.5
        pd.color = (1.0, 0.60, 0.28)
        pd.shadow_soft_size = 0.03
        pl = bpy.data.objects.new(f"LGT_Pendant_{i}", pd)
        pl.location = (bx, by, bz - 0.02)
        coll.objects.link(pl)
    # visible-to-reflection softbox planes (kept far outside every camera frustum)
    out["sb_warm"] = _emitter_plane("LGT_Softbox_Warm", (-1.50, -1.20, 1.25), (0.0, -0.10, 0.20), 1.10, 0.70,
                                    mats["softbox_warm"], coll)
    out["sb_cool"] = _emitter_plane("LGT_Softbox_Cool", (1.15, 0.95, 0.60), (0.0, -0.10, 0.22), 0.24, 1.15,
                                    mats["softbox_cool"], coll)
    out["sb_strip"] = _emitter_plane("LGT_Softbox_Strip", (0.44, -1.30, 0.42), (0.0, -0.10, 0.22), 0.055, 0.85,
                                     mats["softbox_strip"], coll)
    return out


def _camera(name, lens, coll):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.sensor_width = 36.0
    cd.clip_start = 0.01
    cd.clip_end = 40.0
    cd.dof.use_dof = True
    cd.dof.aperture_blades = 7
    cd.dof.aperture_ratio = 1.0
    ob = bpy.data.objects.new(name, cd)
    coll.objects.link(ob)
    return ob


def build_cameras(coll, font, mats):
    cams = {}
    # --- S01: 50 mm push-in, wide 3/4 to group-head close -------------------
    c1 = _camera("CAM_S01", 50.0, coll)
    c1.data.dof.aperture_fstop = 4.0
    cams["S01"] = c1
    # --- S02: 85 mm macro side-front, drifts into the cup -------------------
    c2 = _camera("CAM_S02", 85.0, coll)
    c2.data.dof.aperture_fstop = 2.8
    cams["S02"] = c2
    # --- S03: 50 mm pull-back hero + end card --------------------------------
    c3 = _camera("CAM_S03", 50.0, coll)
    c3.data.dof.aperture_fstop = 2.8
    cams["S03"] = c3

    # timeline markers bound to cameras
    sc = bpy.context.scene
    while sc.timeline_markers:
        sc.timeline_markers.remove(sc.timeline_markers[0])
    for name, fr, cam in (("S01", 1, c1), ("S02", 121, c2), ("S03", 289, c3)):
        mk = sc.timeline_markers.new(name, frame=fr)
        mk.camera = cam
    sc.camera = c1

    # ---- end-card title, parented to CAM_S03 (screen-right block) ---------
    tcoll = bpy.data.collections.get("06_TITLE") or bpy.data.collections.new("06_TITLE")
    sc.collection.children.link(tcoll) if tcoll.name not in [c.name for c in sc.collection.children] else None
    root = bpy.data.objects.new("Title_Root", None)
    root.empty_display_size = 0.05
    tcoll.objects.link(root)
    root.parent = c3
    root.location = (0.200, 0.010, -1.0)
    # NOTE: camera looks down -Z; local +X right, +Y up.
    parts = []
    cn = text_obj("Title_CN", "晨焙", 0.092, tcoll, font, mats["title_main"], loc=(0, 0.046, 0.0),
                  extrude=0.0008, spacing=1.06)
    wm = text_obj("Title_Wordmark", "MORNROAST", 0.0250, tcoll, font, mats["title_main"], loc=(0, -0.014, 0.0),
                  extrude=0.0006, spacing=1.42)
    # divider line
    me = bpy.data.meshes.new("Title_Line")
    me.from_pydata([(-0.088, -0.033, 0), (0.088, -0.033, 0), (0.088, -0.0336, 0), (-0.088, -0.0336, 0)], [], [(0, 1, 2, 3)])
    line = bpy.data.objects.new("Title_Line", me)
    tcoll.objects.link(line)
    me.materials.append(mats["title_sub"])
    tag = text_obj("Title_Tagline", "ESPRESSO  ·  9 BAR  ·  25 SEC", 0.0118, tcoll, font, mats["title_sub"],
                   loc=(0, -0.050, 0.0), extrude=0.0004, spacing=1.22)
    for ob in (cn, wm, line, tag):
        ob.parent = root
        parts.append(ob)
    cams["title_root"] = root
    cams["title_parts"] = parts
    return cams


def build_steam(coll, mats):
    """Closed cone-shaped volume mesh above the cup carrying MAT_Vol_Steam (procedural drifting wisps)."""
    import math as _m
    seg = 48
    # v1.3: taller/wider bounds so the warped, curling wisps have room to rise and dissolve
    zs = [0.0, 0.030, 0.070, 0.120, 0.180, 0.245]
    rs = [0.022, 0.036, 0.054, 0.074, 0.094, 0.115]
    verts = []
    faces = []
    for z, r in zip(zs, rs):
        for k in range(seg):
            a = 2 * _m.pi * k / seg
            verts.append((r * _m.cos(a), r * _m.sin(a), z))
    for j in range(len(zs) - 1):
        for k in range(seg):
            a = j * seg + k
            b = j * seg + (k + 1) % seg
            c = (j + 1) * seg + (k + 1) % seg
            d = (j + 1) * seg + k
            faces.append((a, b, c, d))
    # caps
    bot_c = len(verts)
    verts.append((0, 0, zs[0]))
    top_c = len(verts)
    verts.append((0, 0, zs[-1]))
    for k in range(seg):
        faces.append((bot_c, (k + 1) % seg, k))
        faces.append((top_c, (len(zs) - 1) * seg + k, (len(zs) - 1) * seg + (k + 1) % seg))
    me = bpy.data.meshes.new("FX_Steam_Plume")
    me.from_pydata(verts, [], faces)
    me.update()
    ob = bpy.data.objects.new("FX_Steam_Plume", me)
    ob.location = (0.0, -0.205, 0.1015)
    coll.objects.link(ob)
    me.materials.append(mats["steam"])
    return ob


def setup_render(width=1920, height=1080, samples=64):
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.fps = FPS
    sc.render.fps_base = 1.0
    sc.frame_start = 1
    sc.frame_end = F_END
    sc.render.resolution_x = width
    sc.render.resolution_y = height
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.image_settings.color_depth = "16"
    sc.render.image_settings.compression = 30
    sc.render.film_transparent = False
    sc.render.use_motion_blur = False
    sc.render.use_file_extension = True
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    sc.view_settings.exposure = -0.30
    sc.view_settings.gamma = 1.0
    sc.display_settings.display_device = "sRGB"

    ee = sc.eevee
    ee.taa_render_samples = samples
    ee.use_raytracing = True
    try:
        ee.ray_tracing_options.resolution_scale = "1"
        ee.ray_tracing_options.trace_max_roughness = 0.55
        ee.ray_tracing_options.screen_trace_quality = 0.85
        ee.ray_tracing_options.screen_trace_thickness = 0.06
        ee.ray_tracing_options.use_denoise = True
    except Exception as e:
        print("EEVEE RT opts:", e)
    ee.use_shadows = True
    ee.shadow_ray_count = 2
    ee.shadow_step_count = 8
    ee.use_volumetric_shadows = True
    ee.volumetric_samples = 96
    ee.volumetric_tile_size = "4"
    ee.volumetric_start = 0.05
    ee.volumetric_end = 3.0
    ee.use_bokeh_jittered = True
    ee.bokeh_max_size = 80.0
    ee.use_overscan = True
    ee.overscan_size = 6.0
    ee.use_fast_gi = True
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = 0.35
    try:
        ee.motion_blur_steps = 6
        ee.motion_blur_max = 48
    except Exception as e:
        print("MB opts:", e)
    return sc
