# -*- coding: utf-8 -*-
"""cx_materials.py — procedural PBR material library (no external textures except bundled OFL font)."""
import bpy
import math


def _new(name):
    m = bpy.data.materials.get(name)
    if m is not None:
        bpy.data.materials.remove(m)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (600, 0)
    return m, nt, out


def _add(nt, t, loc=(0, 0), **kw):
    n = nt.nodes.new(t)
    n.location = loc
    for k, v in kw.items():
        if k.startswith("in_"):
            key = k[3:].replace("_", " ")
            n.inputs[key].default_value = v
        elif hasattr(n, k):
            setattr(n, k, v)
    return n


def _ramp(nt, stops, loc=(0, 0), interp="LINEAR"):
    n = nt.nodes.new("ShaderNodeValToRGB")
    n.location = loc
    n.color_ramp.interpolation = interp
    els = n.color_ramp.elements
    while len(els) < len(stops):
        els.new(0.5)
    for i, (pos, col) in enumerate(stops):
        e = els[i]
        e.position = pos
        if len(col) == 3:
            col = (col[0], col[1], col[2], 1.0)
        e.color = col
    return n


def _mixrgb(nt, blend="MIX", fac=0.5, loc=(0, 0)):
    n = nt.nodes.new("ShaderNodeMixRGB")
    n.location = loc
    n.blend_type = blend
    n.inputs[0].default_value = fac
    return n


def _principled(nt, out, loc=(250, 0)):
    b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    b.location = loc
    nt.links.new(b.outputs[0], out.inputs[0])
    return b


def _texco(nt, loc=(-900, 0), obj=None):
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = loc
    if obj is not None:
        tc.object = obj
    return tc


def _mapping(nt, loc=(-650, 0), scale=(1, 1, 1), rot=(0, 0, 0), loc_v=(0, 0, 0)):
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.location = loc
    mp.inputs["Scale"].default_value = scale
    mp.inputs["Rotation"].default_value = rot
    mp.inputs["Location"].default_value = loc_v
    return mp


def _bump(nt, bsdf, height_socket, strength, distance, loc=(100, -280), invert=False):
    bp = nt.nodes.new("ShaderNodeBump")
    bp.location = loc
    bp.inputs["Strength"].default_value = strength
    bp.inputs["Distance"].default_value = distance
    bp.invert = invert
    nt.links.new(height_socket, bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    return bp


# ============================================================================= metals
def mat_steel_brushed():
    m, nt, out = _new("MAT_Steel_Brushed")
    b = _principled(nt, out)
    b.inputs["Base Color"].default_value = (0.50, 0.515, 0.535, 1)
    b.inputs["Metallic"].default_value = 1.0
    tc = _texco(nt, (-950, 0))
    mp = _mapping(nt, (-720, 0), scale=(2.0, 2.0, 90.0))
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nz = _add(nt, "ShaderNodeTexNoise", (-480, 0), in_Scale=1.0, in_Detail=4.0, in_Roughness=0.6, in_Distortion=0.6)
    nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
    rp = _ramp(nt, [(0.30, (0.16, 0.16, 0.16)), (0.72, (0.36, 0.36, 0.36))], loc=(-220, 60))
    nt.links.new(nz.outputs["Fac"], rp.inputs["Fac"])
    nt.links.new(rp.outputs["Color"], b.inputs["Roughness"])
    nt.links.new(nz.outputs["Fac"], b.inputs["Coat Weight"])
    # subtle micro bump
    bp = nt.nodes.new("ShaderNodeBump")
    bp.location = (0, -260)
    bp.inputs["Strength"].default_value = 0.035
    bp.inputs["Distance"].default_value = 0.0004
    nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def mat_chrome():
    m, nt, out = _new("MAT_Chrome")
    b = _principled(nt, out)
    b.inputs["Base Color"].default_value = (0.86, 0.88, 0.90, 1)
    b.inputs["Metallic"].default_value = 1.0
    tc = _texco(nt, (-900, 0))
    mp = _mapping(nt, (-660, 0), scale=(26, 26, 26))
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nz = _add(nt, "ShaderNodeTexNoise", (-420, 0), in_Scale=1.0, in_Detail=5.0, in_Roughness=0.55)
    nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
    rp = _ramp(nt, [(0.25, (0.035, 0.035, 0.035)), (0.80, (0.10, 0.10, 0.10))], loc=(-170, 0))
    nt.links.new(nz.outputs["Fac"], rp.inputs["Fac"])
    nt.links.new(rp.outputs["Color"], b.inputs["Roughness"])
    return m


def mat_black_matte():
    m, nt, out = _new("MAT_Black_Matte")
    b = _principled(nt, out)
    b.inputs["Base Color"].default_value = (0.012, 0.012, 0.013, 1)
    b.inputs["Roughness"].default_value = 0.46
    b.inputs["Specular IOR Level"].default_value = 0.5
    tc = _texco(nt, (-900, 0))
    mp = _mapping(nt, (-660, 0), scale=(90, 90, 90))
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nz = _add(nt, "ShaderNodeTexNoise", (-420, 0), in_Scale=1.0, in_Detail=3.0, in_Roughness=0.6)
    nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
    bp = nt.nodes.new("ShaderNodeBump")
    bp.location = (60, -260)
    bp.inputs["Strength"].default_value = 0.10
    bp.inputs["Distance"].default_value = 0.0004
    nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def mat_black_gloss():
    m, nt, out = _new("MAT_Black_Gloss")
    b = _principled(nt, out)
    b.inputs["Base Color"].default_value = (0.006, 0.006, 0.007, 1)
    b.inputs["Roughness"].default_value = 0.14
    b.inputs["Coat Weight"].default_value = 0.5
    b.inputs["Coat Roughness"].default_value = 0.06
    return m


def mat_brass():
    m, nt, out = _new("MAT_Brass")
    b = _principled(nt, out)
    b.inputs["Base Color"].default_value = (0.80, 0.57, 0.27, 1)
    b.inputs["Metallic"].default_value = 1.0
    b.inputs["Roughness"].default_value = 0.20
    return m


def mat_copper_accent():
    m, nt, out = _new("MAT_Copper_Accent")
    b = _principled(nt, out)
    b.inputs["Base Color"].default_value = (0.74, 0.36, 0.16, 1)
    b.inputs["Metallic"].default_value = 1.0
    b.inputs["Roughness"].default_value = 0.24
    return m


# ============================================================================= woods
def _wood(name, dark, mid, light, scale=2.4, rough=(0.28, 0.42), coat=0.25, bump=0.12):
    m, nt, out = _new(name)
    b = _principled(nt, out)
    tc = _texco(nt, (-1100, 0))
    mp = _mapping(nt, (-880, 0), scale=(scale * 3.2, scale * 1.0, scale * 3.2), rot=(0.25, 0.15, 0.6))
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    # large flowing grain
    nz = _add(nt, "ShaderNodeTexNoise", (-620, 120), in_Scale=1.0, in_Detail=9.0, in_Roughness=0.62, in_Distortion=1.9)
    nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
    # thin stretched fibres
    mp2 = _mapping(nt, (-880, -260), scale=(scale * 26.0, scale * 1.8, scale * 26.0), rot=(0.25, 0.15, 0.6))
    nt.links.new(tc.outputs["Object"], mp2.inputs["Vector"])
    nz2 = _add(nt, "ShaderNodeTexNoise", (-620, -260), in_Scale=1.0, in_Detail=6.0, in_Roughness=0.55, in_Distortion=3.2)
    nt.links.new(mp2.outputs["Vector"], nz2.inputs["Vector"])
    rp = _ramp(nt, [(0.28, dark), (0.52, mid), (0.78, light)], loc=(-360, 140))
    nt.links.new(nz.outputs["Fac"], rp.inputs["Fac"])
    mix = _mixrgb(nt, "MULTIPLY", 0.55, loc=(-100, 60))
    nt.links.new(rp.outputs["Color"], mix.inputs[1])
    rp2 = _ramp(nt, [(0.25, (0.55, 0.55, 0.55)), (0.75, (1.0, 1.0, 1.0))], loc=(-360, -240))
    nt.links.new(nz2.outputs["Fac"], rp2.inputs["Fac"])
    nt.links.new(rp2.outputs["Color"], mix.inputs[2])
    nt.links.new(mix.outputs["Color"], b.inputs["Base Color"])
    rp3 = _ramp(nt, [(0.2, (rough[0], rough[0], rough[0])), (0.8, (rough[1], rough[1], rough[1]))], loc=(-100, -140))
    nt.links.new(nz2.outputs["Fac"], rp3.inputs["Fac"])
    nt.links.new(rp3.outputs["Color"], b.inputs["Roughness"])
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Coat Roughness"].default_value = 0.12
    hp = _mixrgb(nt, "ADD", 0.35, loc=(-360, -420))
    nt.links.new(nz.outputs["Fac"], hp.inputs[1])
    nt.links.new(nz2.outputs["Fac"], hp.inputs[2])
    bp = nt.nodes.new("ShaderNodeBump")
    bp.location = (40, -320)
    bp.inputs["Strength"].default_value = bump
    bp.inputs["Distance"].default_value = 0.0012
    nt.links.new(hp.outputs["Color"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def mat_walnut():
    return _wood("MAT_Walnut", (0.028, 0.013, 0.005), (0.135, 0.062, 0.026), (0.26, 0.13, 0.055), scale=2.6, rough=(0.26, 0.40), coat=0.3, bump=0.10)


def mat_walnut_counter():
    return _wood("MAT_Counter_Walnut", (0.030, 0.015, 0.006), (0.165, 0.082, 0.036), (0.34, 0.19, 0.085), scale=1.1, rough=(0.20, 0.34), coat=0.35, bump=0.08)


def mat_slat_wood():
    return _wood("MAT_Slat_Wood", (0.022, 0.011, 0.005), (0.090, 0.044, 0.020), (0.16, 0.080, 0.035), scale=1.8, rough=(0.42, 0.55), coat=0.0, bump=0.15)


# ============================================================================= ceramic / coffee
def mat_porcelain():
    m, nt, out = _new("MAT_Porcelain")
    b = _principled(nt, out)
    b.inputs["Base Color"].default_value = (0.93, 0.905, 0.86, 1)
    b.inputs["Roughness"].default_value = 0.09
    b.inputs["IOR"].default_value = 1.52
    b.inputs["Coat Weight"].default_value = 0.55
    b.inputs["Coat Roughness"].default_value = 0.03
    b.inputs["Subsurface Weight"].default_value = 0.07
    b.inputs["Subsurface Radius"].default_value = (0.6, 0.4, 0.25)
    b.inputs["Subsurface Scale"].default_value = 0.004
    tc = _texco(nt, (-900, 0))
    mp = _mapping(nt, (-660, 0), scale=(55, 55, 55))
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nz = _add(nt, "ShaderNodeTexNoise", (-420, 0), in_Scale=1.0, in_Detail=2.0, in_Roughness=0.5)
    nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
    bp = nt.nodes.new("ShaderNodeBump")
    bp.location = (0, -280)
    bp.inputs["Strength"].default_value = 0.025
    bp.inputs["Distance"].default_value = 0.0003
    nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def mat_coffee_liquid():
    m, nt, out = _new("MAT_Coffee_Liquid")
    b = _principled(nt, out)
    b.inputs["Base Color"].default_value = (0.115, 0.040, 0.010, 1)
    b.inputs["Roughness"].default_value = 0.035
    b.inputs["IOR"].default_value = 1.34
    b.inputs["Coat Weight"].default_value = 0.8
    b.inputs["Coat Roughness"].default_value = 0.02
    b.inputs["Subsurface Weight"].default_value = 0.22
    b.inputs["Subsurface Radius"].default_value = (0.30, 0.09, 0.02)
    b.inputs["Subsurface Scale"].default_value = 0.004
    tc = _texco(nt, (-900, 0))
    mp = _mapping(nt, (-660, 0), scale=(24, 24, 10))
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nz = _add(nt, "ShaderNodeTexNoise", (-420, 0), in_Scale=1.0, in_Detail=4.0, in_Roughness=0.5)
    nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
    bp = nt.nodes.new("ShaderNodeBump")
    bp.location = (0, -280)
    bp.inputs["Strength"].default_value = 0.04
    bp.inputs["Distance"].default_value = 0.0004
    nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def mat_coffee_stream():
    """Stream material with flow bump whose Mapping Z offset is keyframed."""
    m, nt, out = _new("MAT_Coffee_Stream")
    b = _principled(nt, out)
    b.inputs["Base Color"].default_value = (0.135, 0.048, 0.012, 1)
    b.inputs["Roughness"].default_value = 0.03
    b.inputs["IOR"].default_value = 1.34
    b.inputs["Coat Weight"].default_value = 0.85
    b.inputs["Coat Roughness"].default_value = 0.02
    b.inputs["Subsurface Weight"].default_value = 0.25
    b.inputs["Subsurface Radius"].default_value = (0.35, 0.10, 0.025)
    b.inputs["Subsurface Scale"].default_value = 0.004
    tc = _texco(nt, (-900, 0))
    mp = _mapping(nt, (-660, 0), scale=(14, 14, 55))
    mp.name = "FlowMapping"
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nz = _add(nt, "ShaderNodeTexNoise", (-420, 0), in_Scale=1.0, in_Detail=3.0, in_Roughness=0.5, in_Distortion=0.4)
    nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
    bp = nt.nodes.new("ShaderNodeBump")
    bp.location = (0, -280)
    bp.inputs["Strength"].default_value = 0.22
    bp.inputs["Distance"].default_value = 0.0006
    nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def mat_crema(swirl_empty):
    m, nt, out = _new("MAT_Crema")
    b = _principled(nt, out)
    tc = _texco(nt, (-1150, 0), obj=swirl_empty)
    mp = _mapping(nt, (-940, 0), scale=(1.0, 1.0, 1.0))
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    # broad tiger-stripe swirl
    wave = _add(nt, "ShaderNodeTexWave", (-700, 160), wave_type="RINGS", rings_direction="SPHERICAL",
                in_Scale=30.0, in_Distortion=10.5, in_Detail=3.5, in_Detail_Scale=1.6)
    nt.links.new(mp.outputs["Vector"], wave.inputs["Vector"])
    rp = _ramp(nt, [(0.18, (0.215, 0.090, 0.027)), (0.50, (0.360, 0.162, 0.048)), (0.82, (0.520, 0.272, 0.090))], loc=(-450, 200))
    nt.links.new(wave.outputs["Fac"], rp.inputs["Fac"])
    # fine bubble speckle
    vor = _add(nt, "ShaderNodeTexVoronoi", (-700, -140), feature="F1", in_Scale=260.0, in_Randomness=1.0)
    nt.links.new(mp.outputs["Vector"], vor.inputs["Vector"])
    rp2 = _ramp(nt, [(0.0, (0.35, 0.15, 0.045)), (0.35, (0.74, 0.43, 0.16)), (1.0, (0.98, 0.90, 0.72))], loc=(-450, -140))
    nt.links.new(vor.outputs["Distance"], rp2.inputs["Fac"])
    mix = _mixrgb(nt, "MULTIPLY", 0.40, loc=(-180, 80))
    nt.links.new(rp.outputs["Color"], mix.inputs[1])
    nt.links.new(rp2.outputs["Color"], mix.inputs[2])
    nt.links.new(mix.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.32
    b.inputs["Coat Weight"].default_value = 0.22
    b.inputs["Coat Roughness"].default_value = 0.08
    b.inputs["Subsurface Weight"].default_value = 0.12
    b.inputs["Subsurface Radius"].default_value = (0.4, 0.2, 0.08)
    b.inputs["Subsurface Scale"].default_value = 0.003
    # bubbles bump
    bp = nt.nodes.new("ShaderNodeBump")
    bp.location = (20, -280)
    bp.inputs["Strength"].default_value = 0.14
    bp.inputs["Distance"].default_value = 0.0005
    nt.links.new(vor.outputs["Distance"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def mat_coffee_bed():
    m, nt, out = _new("MAT_Coffee_Bed")
    b = _principled(nt, out)
    b.inputs["Base Color"].default_value = (0.075, 0.036, 0.016, 1)
    b.inputs["Roughness"].default_value = 0.82
    tc = _texco(nt, (-900, 0))
    mp = _mapping(nt, (-660, 0), scale=(120, 120, 120))
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nz = _add(nt, "ShaderNodeTexNoise", (-420, 0), in_Scale=1.0, in_Detail=5.0, in_Roughness=0.7)
    nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
    bp = nt.nodes.new("ShaderNodeBump")
    bp.location = (0, -280)
    bp.inputs["Strength"].default_value = 0.55
    bp.inputs["Distance"].default_value = 0.0016
    nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def mat_bean():
    m, nt, out = _new("MAT_Bean")
    b = _principled(nt, out)
    b.inputs["Base Color"].default_value = (0.045, 0.022, 0.010, 1)
    b.inputs["Roughness"].default_value = 0.26
    b.inputs["Coat Weight"].default_value = 0.35
    b.inputs["Coat Roughness"].default_value = 0.10
    return m


# ============================================================================= set / light / emissive
def mat_plaster_wall():
    m, nt, out = _new("MAT_Wall_Plaster")
    b = _principled(nt, out)
    b.inputs["Base Color"].default_value = (0.032, 0.025, 0.019, 1)
    b.inputs["Roughness"].default_value = 0.92
    tc = _texco(nt, (-900, 0))
    mp = _mapping(nt, (-660, 0), scale=(3.0, 3.0, 3.0))
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nz = _add(nt, "ShaderNodeTexNoise", (-420, 0), in_Scale=1.0, in_Detail=6.0, in_Roughness=0.6)
    nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
    bp = nt.nodes.new("ShaderNodeBump")
    bp.location = (0, -280)
    bp.inputs["Strength"].default_value = 0.25
    bp.inputs["Distance"].default_value = 0.004
    nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def mat_emission(name, color, strength):
    m, nt, out = _new(name)
    em = nt.nodes.new("ShaderNodeEmission")
    em.name = "Emission"
    em.location = (200, 0)
    em.inputs["Color"].default_value = (color[0], color[1], color[2], 1)
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs[0], out.inputs[0])
    return m


def mat_softbox(name, color, strength):
    return mat_emission(name, color, strength)


def mat_volume_steam():
    """Procedural steam plume: drifting noise inside a cone volume, radial + height masks, master DensityScale."""
    m, nt, out = _new("MAT_Vol_Steam")
    pv = nt.nodes.new("ShaderNodeVolumePrincipled")
    pv.location = (420, 0)
    pv.inputs["Color"].default_value = (1.0, 0.975, 0.935, 1)
    pv.inputs["Anisotropy"].default_value = 0.30
    # v1.1: a whisper of self-illumination so the steam reads as luminous back-lit vapour, not grey smoke
    try:
        pv.inputs["Emission Color"].default_value = (1.0, 0.94, 0.86, 1.0)
        pv.inputs["Emission Strength"].default_value = 0.10
    except Exception:
        pass
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-1250, 0)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-1050, 120)
    nt.links.new(tc.outputs["Object"], sep.inputs[0])

    def math(op, loc, a=None, b=None, clampv=False):
        n = nt.nodes.new("ShaderNodeMath")
        n.operation = op
        n.location = loc
        n.use_clamp = clampv
        if a is not None:
            n.inputs[0].default_value = a
        if b is not None:
            n.inputs[1].default_value = b
        return n

    # radial distance r = sqrt(x^2 + y^2)
    x2 = math("POWER", (-850, 260))
    nt.links.new(sep.outputs["X"], x2.inputs[0])
    x2.inputs[1].default_value = 2.0
    y2 = math("POWER", (-850, 120))
    nt.links.new(sep.outputs["Y"], y2.inputs[0])
    y2.inputs[1].default_value = 2.0
    r2 = math("ADD", (-680, 200))
    nt.links.new(x2.outputs[0], r2.inputs[0])
    nt.links.new(y2.outputs[0], r2.inputs[1])
    rr = math("SQRT", (-520, 200))
    nt.links.new(r2.outputs[0], rr.inputs[0])

    # growing radius rmax(z) = 0.020 + 0.30 * z
    rmax = math("MULTIPLY_ADD", (-680, -20))
    rmax.operation = "MULTIPLY_ADD"
    nt.links.new(sep.outputs["Z"], rmax.inputs[0])
    rmax.inputs[1].default_value = 0.30
    rmax.inputs[2].default_value = 0.022
    norm = math("DIVIDE", (-360, 200))
    nt.links.new(rr.outputs[0], norm.inputs[0])
    nt.links.new(rmax.outputs[0], norm.inputs[1])
    rad = math("SUBTRACT", (-200, 200), a=1.0)
    nt.links.new(norm.outputs[0], rad.inputs[1])
    rad.use_clamp = True

    # height mask: 0 at rim, full by 2 cm, gentle falloff to 0 at top of cone (z=0.20)
    hz = nt.nodes.new("ShaderNodeValToRGB")
    hz.location = (-680, -220)
    hz.color_ramp.interpolation = "EASE"
    e = hz.color_ramp.elements
    e[0].position = 0.0
    e[0].color = (0, 0, 0, 1)
    e[1].position = 0.205
    e[1].color = (0, 0, 0, 1)
    em = e.new(0.032)
    em.color = (1, 1, 1, 1)
    e2 = e.new(0.130)
    e2.color = (0.78, 0.78, 0.78, 1)
    nt.links.new(sep.outputs["Z"], hz.inputs["Fac"])

    # drifting wisps
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.name = "SteamDrift"
    mp.location = (-1000, -520)
    mp.inputs["Scale"].default_value = (26.0, 26.0, 8.5)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nz = _add(nt, "ShaderNodeTexNoise", (-780, -520), in_Scale=3.0, in_Detail=7.0, in_Roughness=0.68, in_Distortion=2.8)
    nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
    nr = nt.nodes.new("ShaderNodeValToRGB")
    nr.location = (-560, -520)
    nr.color_ramp.interpolation = "EASE"
    en = nr.color_ramp.elements
    en[0].position = 0.53
    en[0].color = (0, 0, 0, 1)
    en[1].position = 0.69
    en[1].color = (1, 1, 1, 1)
    nt.links.new(nz.outputs["Fac"], nr.inputs["Fac"])

    m1 = math("MULTIPLY", (-20, 0))
    nt.links.new(rad.outputs[0], m1.inputs[0])
    nt.links.new(hz.outputs["Color"], m1.inputs[1])
    m2 = math("MULTIPLY", (120, 0))
    nt.links.new(m1.outputs[0], m2.inputs[0])
    nt.links.new(nr.outputs["Color"], m2.inputs[1])
    # master density value (keyframed)
    val = nt.nodes.new("ShaderNodeValue")
    val.name = "DensityScale"
    val.label = "DensityScale"
    val.location = (120, -160)
    val.outputs[0].default_value = 0.0
    m3 = math("MULTIPLY", (280, 0))
    nt.links.new(m2.outputs[0], m3.inputs[0])
    nt.links.new(val.outputs[0], m3.inputs[1])
    nt.links.new(m3.outputs[0], pv.inputs["Density"])
    nt.links.new(pv.outputs[0], out.inputs["Volume"])
    return m


def mat_water():
    m, nt, out = _new("MAT_Water")
    b = _principled(nt, out)
    b.inputs["Base Color"].default_value = (0.75, 0.85, 0.9, 1)
    b.inputs["Roughness"].default_value = 0.05
    b.inputs["Transmission Weight"].default_value = 0.75
    b.inputs["IOR"].default_value = 1.33
    m.use_raytrace_refraction = True
    return m


def build_all(swirl_empty):
    mats = {}
    mats["steel"] = mat_steel_brushed()
    mats["chrome"] = mat_chrome()
    mats["black_matte"] = mat_black_matte()
    mats["black_gloss"] = mat_black_gloss()
    mats["brass"] = mat_brass()
    mats["copper"] = mat_copper_accent()
    mats["walnut"] = mat_walnut()
    mats["counter"] = mat_walnut_counter()
    mats["slat"] = mat_slat_wood()
    mats["porcelain"] = mat_porcelain()
    mats["liquid"] = mat_coffee_liquid()
    mats["stream"] = mat_coffee_stream()
    mats["crema"] = mat_crema(swirl_empty)
    mats["coffee_bed"] = mat_coffee_bed()
    mats["bean"] = mat_bean()
    mats["wall"] = mat_plaster_wall()
    mats["steam"] = mat_volume_steam()
    mats["led_brew"] = mat_emission("MAT_LED_Brew", (1.0, 0.80, 0.52), 0.5)
    mats["led_power"] = mat_emission("MAT_LED_Power", (1.0, 0.56, 0.22), 0.0)
    mats["screen"] = mat_emission("MAT_Screen_Text", (1.0, 0.66, 0.34), 1.6)
    mats["title_main"] = mat_emission("MAT_Title_Main", (1.0, 0.90, 0.74), 0.0)
    mats["title_sub"] = mat_emission("MAT_Title_Sub", (0.92, 0.74, 0.46), 0.0)
    mats["softbox_warm"] = mat_softbox("MAT_Softbox_Warm", (1.0, 0.80, 0.58), 8.0)
    mats["softbox_cool"] = mat_softbox("MAT_Softbox_Cool", (0.62, 0.80, 1.0), 5.0)
    mats["softbox_strip"] = mat_softbox("MAT_Softbox_Strip", (1.0, 0.90, 0.75), 5.0)
    mats["bulb"] = mat_emission("MAT_Pendant_Bulb", (1.0, 0.62, 0.30), 9.0)
    mats["water"] = mat_water()
    return mats
