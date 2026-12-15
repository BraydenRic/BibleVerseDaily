r"""Fast Elevated-2.5D Cycles Scene Builder & Frame Renderer for `weapon_duel_2d`.

Theme: `midnight_jewel` (Deep Midnight Slate + Chamfered Brushed Platinum + Dual-Shell Gold/Cyan Jewel Orbs)
Performance: ZERO ShaderNodeBevel, ZERO VolumeScatter, ZERO SSS -> renders at <1.2 s/frame @ 40 spp
             (1080x1920 Cycles OptiX + OIDN GPU with persistent data).

CLI:
    blender.exe -b --factory-startup --python-exit-code 1 -P scene.py -- \
        <sim.npz> <out_dir> <mode:still|rough|final> <frames:0-N|csv|hero> [spp]

Note: Renders in a resumable loop skipping existing non-empty PNGs (`f_0000.png` .. `f_2159.png`).
"""
from __future__ import annotations

import math
import os
import sys
import time
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector

# Ensure parent `88chimes/lab` (or co-located Windows Temp kit dir) is importable
SCRIPT_DIR = Path(__file__).resolve().parent
for cand in (SCRIPT_DIR, SCRIPT_DIR.parent):
    s = str(cand)
    if s not in sys.path:
        sys.path.insert(0, s)

import elevated_2d_kit as e2d  # noqa: E402
import studio_kit as sk  # noqa: E402

THEME_NAME = "midnight_jewel"
SWORD_HEX = "#FFB64D"
SWORD_HOT_HEX = "#FFF2C8"
SPEAR_HEX = "#36D6EA"
SPEAR_HOT_HEX = "#D8FAFF"
PLAT_HEX = "#E4ECFA"


# ---------------------------------------------------------------------------
# CLI Argument & Frame-List Parsing
# ---------------------------------------------------------------------------

def parse_frames_spec(spec: str, n_frames: int, hero_stills: np.ndarray) -> list[int]:
    """Parse `0-2159`, `0,48,300`, `hero`, or mixed `0-10,500,900` into sorted unique indices."""
    s = spec.strip().lower()
    if s == "hero":
        return sorted({int(x) for x in hero_stills if 0 <= int(x) < n_frames})
    out: set[int] = set()
    for part in s.split(","):
        p = part.strip()
        if not p:
            continue
        if "-" in p:
            a_s, b_s = p.split("-", 1)
            a, b = int(a_s), int(b_s)
            lo, hi = max(0, min(a, b)), min(n_frames - 1, max(a, b))
            for fr in range(lo, hi + 1):
                out.add(fr)
        else:
            fr = int(p)
            if 0 <= fr < n_frames:
                out.add(fr)
    return sorted(out)


# ---------------------------------------------------------------------------
# Fast Shared Materials (ZERO ShaderNodeBevel, ZERO Volume, ZERO SSS)
# ---------------------------------------------------------------------------

def mat_object_color_emissive(name: str, strength_mult: float = 6.0) -> bpy.types.Material:
    """Single shared emissive material reading per-object `ob.color` (RGB=color, A*mult=strength)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    N.clear()

    out = N.new("ShaderNodeOutputMaterial")
    em = N.new("ShaderNodeEmission")
    oi = N.new("ShaderNodeObjectInfo")
    mul = N.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = float(strength_mult)

    L.new(oi.outputs["Color"], em.inputs["Color"])
    L.new(oi.outputs["Alpha"], mul.inputs[0])
    L.new(mul.outputs["Value"], em.inputs["Strength"])
    L.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def mat_trail_ribbon(name: str, hex_col: str, strength: float = 2.4) -> bpy.types.Material:
    """Silky tapered weapon-sweep trail shader fading cleanly from tail (u=0) to blade tip (u=1)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    N.clear()

    out = N.new("ShaderNodeOutputMaterial")
    tr = N.new("ShaderNodeBsdfTransparent")
    em = N.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = sk.rgba(sk.hex_lin(hex_col))
    em.inputs["Strength"].default_value = float(strength)

    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ")
    pw = N.new("ShaderNodeMath")
    pw.operation = "POWER"
    pw.inputs[1].default_value = 2.4
    cap = N.new("ShaderNodeMath")
    cap.operation = "MULTIPLY"
    cap.inputs[1].default_value = 0.72

    mx = N.new("ShaderNodeMixShader")
    L.new(tc.outputs["UV"], sep.inputs["Vector"])
    L.new(sep.outputs["X"], pw.inputs[0])
    L.new(pw.outputs["Value"], cap.inputs[0])
    L.new(cap.outputs["Value"], mx.inputs["Fac"])
    L.new(tr.outputs["BSDF"], mx.inputs[1])
    L.new(em.outputs["Emission"], mx.inputs[2])
    L.new(mx.outputs["Shader"], out.inputs["Surface"])
    return mat


def get_emission_node(mat: bpy.types.Material) -> bpy.types.ShaderNodeEmission:
    for node in mat.node_tree.nodes:
        if node.type == "EMISSION":
            return node
    raise RuntimeError(f"Material {mat.name!r} has no Emission node")


def _shade_auto_smooth(ob: bpy.types.Object, angle_deg: float = 35.0) -> None:
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    try:
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angle_deg), keep_sharp_edges=True)
    except Exception:
        pass
    ob.select_set(False)


# ---------------------------------------------------------------------------
# Machined Chamfered 2.5D Weapon & Stage Detail Builders (Pure bmesh)
# ---------------------------------------------------------------------------

def make_stage_inlay_details(sc: bpy.types.Scene, arena_half: float, stage_y: float) -> bpy.types.Object:
    """Subtle dark-platinum Swiss-dial center ring & corner ticks recessed flush on the backplate."""
    mat = e2d.mat_anodized_metal_fast(
        "StageInlayMat", "#252F45", "#435375", r_range=(0.24, 0.34), anisotropy=0.5, gabor_scale=120.0, bump_s=0.008
    )
    bm = bmesh.new()
    y0 = stage_y - 0.003
    hy = 0.003

    # Delicate center crosshair medallion ring (r = 0.24..0.252)
    segs = 64
    r_in, r_out = 0.242, 0.254
    rings = []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        ca, sa = math.cos(a), math.sin(a)
        rings.append((
            bm.verts.new((r_in * ca, y0 - hy, r_in * sa)),
            bm.verts.new((r_out * ca, y0 - hy, r_out * sa)),
            bm.verts.new((r_out * ca, y0 + hy, r_out * sa)),
            bm.verts.new((r_in * ca, y0 + hy, r_in * sa)),
        ))
    for i in range(segs):
        a, b = rings[i], rings[(i + 1) % segs]
        for j in range(4):
            jn = (j + 1) % 4
            bm.faces.new((a[j], a[jn], b[jn], b[j]))

    # Subtle 4 cardinal hairline tick marks along inner arena perimeter
    tick_len, tick_w = 0.11, 0.009
    tick_specs = [
        ((0.0, y0, arena_half - 0.075), (tick_w, hy * 2.0, tick_len)),
        ((0.0, y0, -arena_half + 0.075), (tick_w, hy * 2.0, tick_len)),
        ((arena_half - 0.075, y0, 0.0), (tick_len, hy * 2.0, tick_w)),
        ((-arena_half + 0.075, y0, 0.0), (tick_len, hy * 2.0, tick_w)),
    ]
    for loc, sz in tick_specs:
        g = bmesh.ops.create_cube(bm, size=1.0)
        for v in g["verts"]:
            v.co.x = v.co.x * sz[0] + loc[0]
            v.co.y = v.co.y * sz[1] + loc[1]
            v.co.z = v.co.z * sz[2] + loc[2]

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("StageInlay_M")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("StageInlay", me)
    sc.collection.objects.link(ob)
    ob.data.materials.append(mat)
    ob.visible_shadow = False
    return ob


def make_sword_rig(
    sc: bpy.types.Scene,
    parent_orb: bpy.types.Object,
    ball_r: float,
    sword_reach: float,
    m_plat: bpy.types.Material,
) -> dict[str, object]:
    """Build unmistakable sculpted medieval knight's broadsword rig in XZ plane (+X local axis).

    Anatomy along +X from orb perimeter (`ball_r`):
      - Equatorial gimbal collar
      - Faceted octagonal wheel pommel
      - Dark wrapped cylindrical grip with raised metallic wrap rings
      - Bold perpendicular medieval crossguard (`0.164 m` wide with chamfered quillon tips)
      - Pointed tapered double-edged diamond-cross-section broadsword blade + luminous fuller spine
    """
    pivot = bpy.data.objects.new("SwordPivot", None)
    pivot.parent = parent_orb
    pivot.location = Vector((0.0, -0.032, 0.0))
    sc.collection.objects.link(pivot)

    # Precision equatorial gimbal collar around the jewel orb
    collar = e2d.make_chamfered_c_ring(
        sc, "SwordCollar",
        r_in=ball_r * 0.96, r_out=ball_r * 1.07, thick=0.028,
        gap_deg=0.0, mat=m_plat, y_center=0.030, segs=64, bevel_w=0.0035,
    )
    collar.parent = pivot

    m_blade = e2d.mat_anodized_metal_fast(
        "SwordBladeMetal", "#F0D084", "#FFF9E8", r_range=(0.08, 0.15), anisotropy=0.76, gabor_scale=125.0, bump_s=0.010
    )
    m_guard = e2d.mat_anodized_metal_fast(
        "SwordGuardMetal", "#DFCFA8", "#FFF7E2", r_range=(0.11, 0.18), anisotropy=0.64, gabor_scale=110.0, bump_s=0.010
    )
    m_grip = e2d.mat_anodized_metal_fast(
        "SwordGripMetal", "#242A3A", "#49546E", r_range=(0.38, 0.50), anisotropy=0.30, gabor_scale=140.0, bump_s=0.022
    )
    m_fuller = sk.mat_emissive_filament("SwordFullerEmissive", sk.hex_lin(SWORD_HEX), strength=2.2)

    # 1) Faceted Octagonal Wheel Pommel (protruding cleanly from collar at x = ball_r .. ball_r + 0.030)
    pom_cx = ball_r + 0.012
    bm = bmesh.new()
    segs_p = 8
    r_px_o, r_pz_o = 0.018, 0.024
    r_px_i, r_pz_i = 0.0105, 0.014
    hy_o, hy_i = 0.009, 0.0185
    ring_f_o, ring_f_i, ring_b_o, ring_b_i = [], [], [], []
    for i in range(segs_p):
        a = 2.0 * math.pi * (i + 0.5) / segs_p
        ca, sa = math.cos(a), math.sin(a)
        ring_f_o.append(bm.verts.new((pom_cx + r_px_o * ca, -hy_o, r_pz_o * sa)))
        ring_f_i.append(bm.verts.new((pom_cx + r_px_i * ca, -hy_i, r_pz_i * sa)))
        ring_b_o.append(bm.verts.new((pom_cx + r_px_o * ca, +hy_o, r_pz_o * sa)))
        ring_b_i.append(bm.verts.new((pom_cx + r_px_i * ca, +hy_i, r_pz_i * sa)))
    for i in range(segs_p):
        inext = (i + 1) % segs_p
        bm.faces.new((ring_f_o[i], ring_f_o[inext], ring_b_o[inext], ring_b_o[i]))
        bm.faces.new((ring_f_i[i], ring_f_i[inext], ring_f_o[inext], ring_f_o[i]))
        bm.faces.new((ring_b_o[i], ring_b_o[inext], ring_b_i[inext], ring_b_i[i]))
    bm.faces.new(list(reversed(ring_f_i)))
    bm.faces.new(ring_b_i)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me_p = bpy.data.meshes.new("SwordPommel_M")
    bm.to_mesh(me_p)
    bm.free()
    pommel_ob = bpy.data.objects.new("SwordPommel", me_p)
    sc.collection.objects.link(pommel_ob)
    pommel_ob.data.materials.append(m_guard)
    pommel_ob.parent = pivot
    _shade_auto_smooth(pommel_ob, angle_deg=24.0)

    # 2) Wrapped Cylindrical Grip (dark ribbed hilt core + 3 raised bright metallic grip rings)
    x_grip0 = pom_cx + 0.012
    x_grip1 = x_grip0 + 0.056
    bm = bmesh.new()
    segs_g = 12
    r_grip = 0.0130
    g0_v, g1_v = [], []
    for i in range(segs_g):
        a = 2.0 * math.pi * i / segs_g
        cy, cz = math.cos(a) * r_grip, math.sin(a) * r_grip
        g0_v.append(bm.verts.new((x_grip0, cy, cz)))
        g1_v.append(bm.verts.new((x_grip1, cy, cz)))
    for i in range(segs_g):
        inext = (i + 1) % segs_g
        bm.faces.new((g0_v[i], g0_v[inext], g1_v[inext], g1_v[i]))
    bm.faces.new(list(reversed(g0_v)))
    bm.faces.new(g1_v)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me_gr = bpy.data.meshes.new("SwordGrip_M")
    bm.to_mesh(me_gr)
    bm.free()
    grip_ob = bpy.data.objects.new("SwordGrip", me_gr)
    sc.collection.objects.link(grip_ob)
    grip_ob.data.materials.append(m_grip)
    grip_ob.parent = pivot
    _shade_auto_smooth(grip_ob, angle_deg=35.0)

    # 4 Machined Metallic Wrap Rings on the Grip
    bm = bmesh.new()
    for frac in (0.18, 0.40, 0.62, 0.84):
        rx_c = x_grip0 + frac * (x_grip1 - x_grip0)
        hx_r = 0.0032
        r_ring = 0.0165
        v_a, v_b = [], []
        for i in range(segs_g):
            a = 2.0 * math.pi * i / segs_g
            cy, cz = math.cos(a) * r_ring, math.sin(a) * r_ring
            v_a.append(bm.verts.new((rx_c - hx_r, cy, cz)))
            v_b.append(bm.verts.new((rx_c + hx_r, cy, cz)))
        for i in range(segs_g):
            inext = (i + 1) % segs_g
            bm.faces.new((v_a[i], v_a[inext], v_b[inext], v_b[i]))
        bm.faces.new(list(reversed(v_a)))
        bm.faces.new(v_b)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me_wr = bpy.data.meshes.new("SwordGripWraps_M")
    bm.to_mesh(me_wr)
    bm.free()
    wraps_ob = bpy.data.objects.new("SwordGripWraps", me_wr)
    sc.collection.objects.link(wraps_ob)
    wraps_ob.data.materials.append(m_guard)
    wraps_ob.parent = pivot
    _shade_auto_smooth(wraps_ob, angle_deg=30.0)

    # 3) Bold Sculpted Perpendicular Medieval Crossguard (0.164 m wide with chamfered quillon tips!)
    guard_cx = x_grip1 + 0.014
    bm = bmesh.new()
    # Symmetric Z-stations: (z, hx, hy) — central block -> sleek waist -> flared chamfered quillon tips!
    guard_stations = [
        (-0.082, 0.0095, 0.0105),
        (-0.070, 0.0145, 0.0165),
        (-0.038, 0.0115, 0.0145),
        (0.000,  0.0170, 0.0200),
        (+0.038, 0.0115, 0.0145),
        (+0.070, 0.0145, 0.0165),
        (+0.082, 0.0095, 0.0105),
    ]
    g_rings = []
    for zz, hx, hy in guard_stations:
        g_rings.append((
            bm.verts.new((guard_cx - hx, -hy, zz)),
            bm.verts.new((guard_cx + hx, -hy, zz)),
            bm.verts.new((guard_cx + hx, +hy, zz)),
            bm.verts.new((guard_cx - hx, +hy, zz)),
        ))
    for k in range(len(g_rings) - 1):
        a, b = g_rings[k], g_rings[k + 1]
        for j in range(4):
            jn = (j + 1) % 4
            bm.faces.new((a[j], a[jn], b[jn], b[j]))
    bm.faces.new(list(reversed(g_rings[0])))
    bm.faces.new(g_rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    sharp_g = [e for e in bm.edges if e.calc_face_angle(0.0) > math.radians(28.0)]
    if sharp_g:
        bmesh.ops.bevel(bm, geom=sharp_g, offset=0.0022, segments=2, profile=0.58, affect="EDGES", clamp_overlap=True)
    me_g = bpy.data.meshes.new("SwordGuard_M")
    bm.to_mesh(me_g)
    bm.free()
    guard_ob = bpy.data.objects.new("SwordGuard", me_g)
    sc.collection.objects.link(guard_ob)
    guard_ob.data.materials.append(m_guard)
    guard_ob.parent = pivot
    _shade_auto_smooth(guard_ob, angle_deg=26.0)

    # 4) Pointed Tapered Double-Edged Diamond-Cross-Section Broadsword Blade
    #    Origin anchored cleanly at crossguard front (`x_blade_base`) so scaling grows smoothly forward!
    x_blade_base = guard_cx + 0.014
    x_tip_world = ball_r + sword_reach + 0.078
    blade_len = max(0.32, x_tip_world - x_blade_base)

    bm = bmesh.new()
    # Tapered medieval broadsword stations: (local_x, half_width_z, half_thick_y)
    sections = [
        (0.000,            0.0275, 0.0150),
        (blade_len * 0.28, 0.0255, 0.0140),
        (blade_len * 0.56, 0.0225, 0.0125),
        (blade_len * 0.78, 0.0180, 0.0100),
    ]
    rings = []
    for xx, hz, hy in sections:
        v_top = bm.verts.new((xx, 0.0, hz))
        v_frt = bm.verts.new((xx, -hy, 0.0))
        v_bot = bm.verts.new((xx, 0.0, -hz))
        v_bck = bm.verts.new((xx, hy, 0.0))
        rings.append((v_top, v_frt, v_bot, v_bck))

    for k in range(len(rings) - 1):
        a, b = rings[k], rings[k + 1]
        for j in range(4):
            jn = (j + 1) % 4
            bm.faces.new((a[j], a[jn], b[jn], b[j]))

    # Cap ricasso base cleanly
    bm.faces.new((rings[0][0], rings[0][3], rings[0][2], rings[0][1]))
    # Tapered razor-sharp diamond point
    v_tip = bm.verts.new((blade_len, 0.0, 0.0))
    last = rings[-1]
    for j in range(4):
        jn = (j + 1) % 4
        bm.faces.new((last[j], last[jn], v_tip))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    sharp = [e for e in bm.edges if e.calc_face_angle(0.0) > math.radians(34.0)]
    if sharp:
        bmesh.ops.bevel(bm, geom=sharp, offset=0.0012, segments=1, profile=0.55, affect="EDGES", clamp_overlap=True)
    me_b = bpy.data.meshes.new("SwordBlade_M")
    bm.to_mesh(me_b)
    bm.free()
    blade_ob = bpy.data.objects.new("SwordBlade", me_b)
    sc.collection.objects.link(blade_ob)
    blade_ob.data.materials.append(m_blade)
    blade_ob.parent = pivot
    blade_ob.location = Vector((x_blade_base, 0.0, 0.0))
    _shade_auto_smooth(blade_ob, angle_deg=22.0)

    # 5) Tapered Luminous Amber Central Fuller Ridge along the blade centerline (glows hotter with +DMG!)
    bm = bmesh.new()
    f_sections = [
        (0.010,            0.0050, 0.0168),
        (blade_len * 0.36, 0.0044, 0.0156),
        (blade_len * 0.66, 0.0026, 0.0132),
    ]
    f_rings = []
    for xx, hz, hy in f_sections:
        f_rings.append((
            bm.verts.new((xx, 0.0, hz)),
            bm.verts.new((xx, -hy, 0.0)),
            bm.verts.new((xx, 0.0, -hz)),
            bm.verts.new((xx, hy, 0.0)),
        ))
    for k in range(len(f_rings) - 1):
        a, b = f_rings[k], f_rings[k + 1]
        for j in range(4):
            jn = (j + 1) % 4
            bm.faces.new((a[j], a[jn], b[jn], b[j]))
    bm.faces.new((f_rings[0][0], f_rings[0][3], f_rings[0][2], f_rings[0][1]))
    f_tip = bm.verts.new((blade_len * 0.76, 0.0, 0.0))
    for j in range(4):
        jn = (j + 1) % 4
        bm.faces.new((f_rings[-1][j], f_rings[-1][jn], f_tip))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me_f = bpy.data.meshes.new("SwordFuller_M")
    bm.to_mesh(me_f)
    bm.free()
    fuller_ob = bpy.data.objects.new("SwordFuller", me_f)
    sc.collection.objects.link(fuller_ob)
    fuller_ob.data.materials.append(m_fuller)
    fuller_ob.parent = blade_ob
    fuller_ob.visible_shadow = False

    return {
        "pivot": pivot,
        "blade": blade_ob,
        "hilt_parts": [pommel_ob, grip_ob, wraps_ob, guard_ob],
        "x_blade_base": x_blade_base,
        "blade_len": blade_len,
        "fuller_em": get_emission_node(m_fuller),
    }


def make_spear_rig(
    sc: bpy.types.Scene,
    parent_orb: bpy.types.Object,
    ball_r: float,
    m_plat: bpy.types.Material,
) -> dict[str, object]:
    """Build unmistakable Greek/medieval barbed leaf-blade spear rig (+X local axis).

    Components:
      - Equatorial gimbal collar
      - Sturdy brushed-platinum 12-sided shaft (`r = 0.0185 m`) + sleek cyan flute
      - Stepped metallic ferrule collar rigidly attached to spearhead base
      - Bold barbed faceted leaf-blade spearhead (`0.140 m` long x `0.068 m` wide) + cyan spine crystal
    """
    pivot = bpy.data.objects.new("SpearPivot", None)
    pivot.parent = parent_orb
    pivot.location = Vector((0.0, -0.032, 0.0))
    sc.collection.objects.link(pivot)

    collar = e2d.make_chamfered_c_ring(
        sc, "SpearCollar",
        r_in=ball_r * 0.96, r_out=ball_r * 1.07, thick=0.028,
        gap_deg=0.0, mat=m_plat, y_center=0.030, segs=64, bevel_w=0.0035,
    )
    collar.parent = pivot

    m_head = e2d.mat_anodized_metal_fast(
        "SpearHeadMetal", "#8AE8F8", "#EEFEFF", r_range=(0.08, 0.15), anisotropy=0.74, gabor_scale=120.0, bump_s=0.010
    )
    m_ferrule = e2d.mat_anodized_metal_fast(
        "SpearFerruleMetal", "#C6D3EA", "#F4F8FF", r_range=(0.12, 0.20), anisotropy=0.62, gabor_scale=110.0, bump_s=0.012
    )
    m_inlay = sk.mat_emissive_filament("SpearInlayEmissive", sk.hex_lin(SPEAR_HEX), strength=2.6)

    # 1) Sturdy Brushed-Platinum 12-Sided Shaft (local x in [0 -> 1], placed at ball_r + 0.002, scaled along X)
    bm = bmesh.new()
    segs = 12
    r_sh = 0.0185
    r0_v, r1_v = [], []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        cy, cz = math.cos(a) * r_sh, math.sin(a) * r_sh
        r0_v.append(bm.verts.new((0.0, cy, cz)))
        r1_v.append(bm.verts.new((1.0, cy, cz)))
    for i in range(segs):
        inext = (i + 1) % segs
        bm.faces.new((r0_v[i], r0_v[inext], r1_v[inext], r1_v[i]))
    bm.faces.new(list(reversed(r0_v)))
    bm.faces.new(r1_v)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me_s = bpy.data.meshes.new("SpearShaft_M")
    bm.to_mesh(me_s)
    bm.free()
    shaft_ob = bpy.data.objects.new("SpearShaft", me_s)
    sc.collection.objects.link(shaft_ob)
    shaft_ob.data.materials.append(m_plat)
    shaft_ob.parent = pivot
    shaft_ob.location = Vector((ball_r + 0.002, 0.0, 0.0))
    _shade_auto_smooth(shaft_ob, angle_deg=35.0)

    # Recessed hairline cyan energy flute along the sturdy shaft
    bm = bmesh.new()
    g = bmesh.ops.create_cube(bm, size=1.0)
    for v in g["verts"]:
        v.co.x = (v.co.x + 0.5) * 0.94 + 0.03
        v.co.y = v.co.y * 0.039
        v.co.z = v.co.z * 0.0068
    me_fl = bpy.data.meshes.new("SpearFlute_M")
    bm.to_mesh(me_fl)
    bm.free()
    flute_ob = bpy.data.objects.new("SpearFlute", me_fl)
    sc.collection.objects.link(flute_ob)
    flute_ob.data.materials.append(m_inlay)
    flute_ob.parent = shaft_ob
    flute_ob.visible_shadow = False

    # 2) Bold Greek/Medieval Barbed Faceted Leaf-Blade Spearhead (exact 0.140 m long x 0.068 m wide!)
    head_len = 0.140
    bm = bmesh.new()

    # Central spine stations: (x, hy) -> crisp diamond ridge facing camera (-Y) and back (+Y)
    spine_pts = [
        (0.000, 0.0155),
        (0.030, 0.0175),
        (0.066, 0.0150),
        (0.104, 0.0100),
    ]
    sf = [bm.verts.new((xx, -hy, 0.0)) for xx, hy in spine_pts]
    sb = [bm.verts.new((xx, +hy, 0.0)) for xx, hy in spine_pts]
    v_tip = bm.verts.new((head_len, 0.0, 0.0))

    # Symmetric barbed leaf edges on +Z and -Z (full width = 2 * 0.034 = 0.068 m!)
    # Every edge has exact degree 2 (100% closed watertight 2-manifold, zero duplicate faces!)
    root_verts = []
    for sgn in (+1.0, -1.0):
        v_root = bm.verts.new((0.000, 0.0, sgn * 0.0140))
        v_notch = bm.verts.new((0.008, 0.0, sgn * 0.0135))   # barb undercut throat
        v_barb = bm.verts.new((-0.012, 0.0, sgn * 0.0340))   # swept-back sharp barb (0.068m span!)
        v_belly = bm.verts.new((0.032, 0.0, sgn * 0.0340))   # broad Greek leaf belly
        v_mid = bm.verts.new((0.068, 0.0, sgn * 0.0270))
        v_fore = bm.verts.new((0.104, 0.0, sgn * 0.0160))
        root_verts.append(v_root)

        # Front (-Y) and Back (+Y) 3D faceted bevel faces (unified outward normals via recalc below)
        for sp in (sf, sb):
            bm.faces.new((sp[0], v_root, v_notch))
            bm.faces.new((sp[0], v_notch, sp[1]))
            bm.faces.new((sp[1], v_notch, v_barb))
            bm.faces.new((sp[1], v_barb, v_belly))
            bm.faces.new((sp[1], v_belly, v_mid, sp[2]))
            bm.faces.new((sp[2], v_mid, v_fore, sp[3]))
            bm.faces.new((sp[3], v_fore, v_tip))

    # Clean manifold root socket cap at x = 0.000
    bm.faces.new((sf[0], root_verts[0], sb[0], root_verts[1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me_h = bpy.data.meshes.new("SpearHead_M")
    bm.to_mesh(me_h)
    bm.free()
    head_ob = bpy.data.objects.new("SpearHead", me_h)
    sc.collection.objects.link(head_ob)
    head_ob.data.materials.append(m_head)
    head_ob.parent = pivot
    _shade_auto_smooth(head_ob, angle_deg=22.0)

    # 3) Sculpted Metallic Ferrule Collar (parented to SpearHead at local x = -0.048 .. +0.010)
    bm = bmesh.new()
    f_segs = 16
    ferrule_profile = [
        (-0.048, 0.0195),
        (-0.044, 0.0260),
        (-0.036, 0.0260),
        (-0.033, 0.0215),
        (-0.016, 0.0215),
        (-0.013, 0.0275),
        (-0.002, 0.0265),
        (+0.010, 0.0160),
    ]
    f_rings = []
    for xx, rr in ferrule_profile:
        ring = []
        for i in range(f_segs):
            a = 2.0 * math.pi * i / f_segs
            ring.append(bm.verts.new((xx, math.cos(a) * rr, math.sin(a) * rr)))
        f_rings.append(ring)
    for k in range(len(f_rings) - 1):
        a, b = f_rings[k], f_rings[k + 1]
        for i in range(f_segs):
            inext = (i + 1) % f_segs
            bm.faces.new((a[i], a[inext], b[inext], b[i]))
    bm.faces.new(list(reversed(f_rings[0])))
    bm.faces.new(f_rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me_fer = bpy.data.meshes.new("SpearFerrule_M")
    bm.to_mesh(me_fer)
    bm.free()
    ferrule_ob = bpy.data.objects.new("SpearFerrule", me_fer)
    sc.collection.objects.link(ferrule_ob)
    ferrule_ob.data.materials.append(m_ferrule)
    ferrule_ob.parent = head_ob
    _shade_auto_smooth(ferrule_ob, angle_deg=28.0)

    # Glowing glacier-cyan crystal diamond ridge inset on the leaf spearhead + ferrule ring band
    bm = bmesh.new()
    hc_sections = [
        (0.018, 0.0065, 0.0185),
        (0.048, 0.0085, 0.0176),
        (0.084, 0.0040, 0.0132),
    ]
    hc_rings = []
    for xx, hz, hy in hc_sections:
        hc_rings.append((
            bm.verts.new((xx, 0.0, hz)),
            bm.verts.new((xx, -hy, 0.0)),
            bm.verts.new((xx, 0.0, -hz)),
            bm.verts.new((xx, hy, 0.0)),
        ))
    for k in range(len(hc_rings) - 1):
        a, b = hc_rings[k], hc_rings[k + 1]
        for j in range(4):
            jn = (j + 1) % 4
            bm.faces.new((a[j], a[jn], b[jn], b[j]))
    bm.faces.new((hc_rings[0][0], hc_rings[0][3], hc_rings[0][2], hc_rings[0][1]))
    v_hc_tip = bm.verts.new((0.104, 0.0, 0.0))
    for j in range(4):
        jn = (j + 1) % 4
        bm.faces.new((hc_rings[-1][j], hc_rings[-1][jn], v_hc_tip))
    # Subtle glowing cyan collar band inside the ferrule groove (x = -0.029 .. -0.020)
    r_cb = 0.0232
    cb0, cb1 = [], []
    for i in range(f_segs):
        a = 2.0 * math.pi * i / f_segs
        cb0.append(bm.verts.new((-0.029, math.cos(a) * r_cb, math.sin(a) * r_cb)))
        cb1.append(bm.verts.new((-0.020, math.cos(a) * r_cb, math.sin(a) * r_cb)))
    for i in range(f_segs):
        inext = (i + 1) % f_segs
        bm.faces.new((cb0[i], cb0[inext], cb1[inext], cb1[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me_hc = bpy.data.meshes.new("SpearHeadCore_M")
    bm.to_mesh(me_hc)
    bm.free()
    hcore_ob = bpy.data.objects.new("SpearHeadCore", me_hc)
    sc.collection.objects.link(hcore_ob)
    hcore_ob.data.materials.append(m_inlay)
    hcore_ob.parent = head_ob
    hcore_ob.visible_shadow = False

    return {
        "pivot": pivot,
        "shaft": shaft_ob,
        "head": head_ob,
        "ferrule": ferrule_ob,
        "head_len": head_len,
        "inlay_em": get_emission_node(m_inlay),
    }


def _ray_box_max_dist(ox: float, oz: float, dx: float, dz: float, lim: float) -> float:
    """Distance from (ox, oz) along unit ray (dx, dz) to inner square arena border [-lim, +lim]^2."""
    t_max = 10.0
    if abs(dx) > 1e-6:
        tx = ((lim if dx > 0.0 else -lim) - ox) / dx
        if tx > 0.0:
            t_max = min(t_max, tx)
    if abs(dz) > 1e-6:
        tz = ((lim if dz > 0.0 else -lim) - oz) / dz
        if tz > 0.0:
            t_max = min(t_max, tz)
    return t_max


def _smooth_min(a: float, b: float, k: float = 0.045) -> float:
    """C1 polynomial smooth-min that never exceeds min(a, b) (smooth telescoping without wall pop!)."""
    if k <= 1e-6:
        return min(a, b)
    h = max(k - abs(a - b), 0.0) / k
    return min(a, b) - h * h * k * 0.25


def make_trail_ribbon_mesh(sc: bpy.types.Scene, name: str, n_pts: int, mat: bpy.types.Material) -> bpy.types.Object:
    """Create a pre-allocated tapered ribbon mesh (2*n_pts verts, n_pts-1 quads) in XZ plane."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    v_pairs = []
    for k in range(n_pts):
        v0 = bm.verts.new((0.0, -0.065, 0.0))
        v1 = bm.verts.new((0.0, -0.065, 0.001))
        v_pairs.append((v0, v1))
    for k in range(n_pts - 1):
        f = bm.faces.new((v_pairs[k][0], v_pairs[k + 1][0], v_pairs[k + 1][1], v_pairs[k][1]))
        u0 = k / float(n_pts - 1)
        u1 = (k + 1) / float(n_pts - 1)
        uvs = ((u0, 0.0), (u1, 0.0), (u1, 1.0), (u0, 1.0))
        for loop, uv in zip(f.loops, uvs):
            loop[uv_layer].uv = uv

    me = bpy.data.meshes.new(name + "_M")
    bm.to_mesh(me)
    bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    ob.data.materials.append(mat)
    ob.visible_shadow = False
    ob.visible_diffuse = False
    return ob


def update_trail_ribbon(
    ob: bpy.types.Object,
    pts_xz: np.ndarray,
    max_half_w: float,
    alive_s: float,
    arena_lim: float = 0.908,
) -> None:
    """Update the 2*N ribbon vertices in-place cleanly, clamped inside the inner arena border."""
    n = pts_xz.shape[0]
    clamped = np.clip(pts_xz.astype(np.float64), -arena_lim, arena_lim)
    coords = np.empty((2 * n, 3), dtype=np.float32)
    y_val = -0.065
    for k in range(n):
        px, pz = float(clamped[k, 0]), float(clamped[k, 1])
        if k == 0:
            tx, tz = float(clamped[1, 0]) - px, float(clamped[1, 1]) - pz
        elif k == n - 1:
            tx, tz = px - float(clamped[n - 2, 0]), pz - float(clamped[n - 2, 1])
        else:
            tx = float(clamped[k + 1, 0]) - float(clamped[k - 1, 0])
            tz = float(clamped[k + 1, 1]) - float(clamped[k - 1, 1])
        tl = math.hypot(tx, tz)
        if tl < 1e-6:
            nx, nz = 0.0, 1.0
        else:
            nx, nz = -tz / tl, tx / tl
        u = k / float(n - 1)
        # Soft feather right at tip (u > 0.88) prevents sharp triangular spike artifacts on tight spins
        tip_taper = 1.0 if u <= 0.88 else max(0.25, 1.0 - 0.75 * ((u - 0.88) / 0.12))
        hw = max_half_w * (u ** 1.45) * tip_taper * alive_s
        coords[2 * k] = (
            max(-arena_lim, min(arena_lim, px - nx * hw)),
            y_val,
            max(-arena_lim, min(arena_lim, pz - nz * hw)),
        )
        coords[2 * k + 1] = (
            max(-arena_lim, min(arena_lim, px + nx * hw)),
            y_val,
            max(-arena_lim, min(arena_lim, pz + nz * hw)),
        )
    ob.data.vertices.foreach_set("co", coords.ravel())
    ob.data.update()


# ---------------------------------------------------------------------------
# Main Scene Construction & Resumable Frame Render Loop
# ---------------------------------------------------------------------------

def main() -> None:
    if "--" not in sys.argv:
        raise SystemExit("Usage: blender -b -P scene.py -- <sim.npz> <out_dir> <mode> <frames> [spp]")
    argv = sys.argv[sys.argv.index("--") + 1:]
    if len(argv) < 4:
        raise SystemExit("Expected: <sim.npz> <out_dir> <mode:still|rough|final> <frames:0-N|csv|hero> [spp]")

    sim_path = Path(argv[0])
    out_dir = Path(argv[1])
    mode = argv[2].strip().lower()
    frames_spec = argv[3].strip()
    spp = int(argv[4]) if len(argv) > 4 and argv[4].strip() else None

    out_dir.mkdir(parents=True, exist_ok=True)
    d = np.load(sim_path)

    fps = int(d["fps"])
    n_frames = int(d["n_frames"])
    arena_half = float(d["arena_half"])
    ball_r = float(d["ball_r"])
    sword_base_dmg = int(d["sword_base_dmg"])
    sword_reach = float(d["sword_reach"])
    spear_base_reach = float(d["spear_base_reach"])
    hero_stills = d["hero_stills"]

    pos = d["pos"]
    angle = d["angle"]
    sword_dmg = d["sword_dmg"]
    spear_reach = d["spear_reach"]
    alive_scale = d["alive_scale"]
    hit_flash = d["hit_flash"]
    parry_flash = d["parry_flash"]
    cam_shake = d["cam_shake"]
    trail_pts = d["trail_pts"]

    ring_active = d["ring_active"]
    ring_pos = d["ring_pos"]
    ring_radius = d["ring_radius"]
    ring_strength = d["ring_strength"]
    ring_color_id = d["ring_color_id"]

    spark_pos = d["spark_pos"]
    spark_scale = d["spark_scale"]
    spark_color_id = d["spark_color_id"]

    frames_to_render = parse_frames_spec(frames_spec, n_frames, hero_stills)
    if not frames_to_render:
        print("[weapon_duel_2d/scene] No valid frames to render.", flush=True)
        return

    # 1) Reset Blender & Configure Blazing-Fast Elevated-2.5D Cycles (`midnight_jewel`)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    spec = e2d.configure_fast_2d_render(
        sc, theme_name=THEME_NAME, mode=mode, spp=spp, res=(1080, 1920), fps=fps
    )
    stage_objs = e2d.setup_2d_stage(
        sc,
        theme_name=THEME_NAME,
        arena_shape="square",
        arena_radius=arena_half,
        stage_y=0.080,
        groove_depth=0.018,
        cam_lens=95.0,
        cam_dist=12.0,
        shift_y=0.030,
    )
    cam = stage_objs["camera"]
    cam_base_loc = Vector((0.0, -12.0, 0.0))

    # 2) Machined Chamfered Brushed-Platinum Outer Arena Frame + Precision Dial Inlay
    m_plat = e2d.mat_anodized_metal_fast(
        "PlatinumFrameMat",
        spec.metal_base_hex,
        spec.metal_edge_hex,
        r_range=spec.metal_rough,
        anisotropy=0.68,
        gabor_scale=110.0,
        bump_s=0.014,
        radial=False,
    )
    e2d.make_chamfered_frame(
        sc, "ArenaFrame",
        width=arena_half * 2.0,
        height=arena_half * 2.0,
        border=0.066,
        thick=0.076,
        mat=m_plat,
        y_center=0.022,
        bevel_w=0.009,
    )
    make_stage_inlay_details(sc, arena_half, stage_y=0.080)

    # 3) Two Luxury Dual-Shell Jewel Spheres + Machined Scaling Weapon Rigs
    orb_y = -0.015
    sword_root = e2d.make_dual_shell_orb(
        sc, "Fighter_Sword", radius=ball_r, loc=(-0.46, orb_y, 0.0),
        core_hex=SWORD_HEX, core_emission=2.2, shell_rough=0.085, ior=1.52, thin_film_nm=320.0,
    )
    spear_root = e2d.make_dual_shell_orb(
        sc, "Fighter_Spear", radius=ball_r, loc=(0.46, orb_y, 0.0),
        core_hex=SPEAR_HEX, core_emission=2.2, shell_rough=0.095, ior=1.52, thin_film_nm=340.0,
    )
    sword_core_em = get_emission_node(bpy.data.materials["Fighter_Sword_CoreMat"])
    spear_core_em = get_emission_node(bpy.data.materials["Fighter_Spear_CoreMat"])

    sword_rig = make_sword_rig(sc, sword_root, ball_r, sword_reach, m_plat)
    spear_rig = make_spear_rig(sc, spear_root, ball_r, m_plat)

    # 4) Pre-Allocated Shockwave Ring Pool (`make_shockwave_ring` + shared ObjectInfo material)
    max_rings = ring_active.shape[1]
    m_ring_shared = mat_object_color_emissive("ShockwavePoolMat", strength_mult=6.0)
    ring_objs: list[bpy.types.Object] = []
    for k in range(max_rings):
        rg = e2d.make_shockwave_ring(
            sc, f"ShockRing_{k:02d}", radius=1.0, tube_r=0.015,
            loc=(0.0, -0.068, 0.0), hex_col=PLAT_HEX, strength=2.6,
        )
        rg.data.materials[0] = m_ring_shared
        rg.hide_render = True
        ring_objs.append(rg)

    # 5) Pre-Allocated Micro-Spark Icosphere Pool (shared ObjectInfo emissive material)
    max_sparks = spark_scale.shape[1]
    m_spark_shared = mat_object_color_emissive("SparkPoolMat", strength_mult=5.0)
    bm_sp = bmesh.new()
    bmesh.ops.create_icosphere(bm_sp, subdivisions=1, radius=0.013)
    me_sp = bpy.data.meshes.new("SparkShared_M")
    bm_sp.to_mesh(me_sp)
    bm_sp.free()
    me_sp.polygons.foreach_set("use_smooth", [True] * len(me_sp.polygons))
    me_sp.materials.append(m_spark_shared)

    spark_objs: list[bpy.types.Object] = []
    for k in range(max_sparks):
        sp = bpy.data.objects.new(f"Spark_{k:02d}", me_sp)
        sc.collection.objects.link(sp)
        sp.visible_shadow = False
        sp.hide_render = True
        spark_objs.append(sp)

    # 6) Two Sleek Glowing Weapon Motion-Trail Arcs
    n_trail = trail_pts.shape[2]
    m_trail_sw = mat_trail_ribbon("TrailSwordMat", SWORD_HEX, strength=2.3)
    m_trail_sp = mat_trail_ribbon("TrailSpearMat", SPEAR_HEX, strength=2.3)
    trail_sw = make_trail_ribbon_mesh(sc, "TrailSword", n_trail, m_trail_sw)
    trail_sp = make_trail_ribbon_mesh(sc, "TrailSpear", n_trail, m_trail_sp)

    # Linear RGB LUTs for rapid per-frame emission & color updates
    gold_lin = sk.hex_lin(SWORD_HEX)
    gold_hot_lin = sk.hex_lin(SWORD_HOT_HEX)
    cyan_lin = sk.hex_lin(SPEAR_HEX)
    cyan_hot_lin = sk.hex_lin(SPEAR_HOT_HEX)
    plat_lin = sk.hex_lin(PLAT_HEX)
    vfx_palette = (gold_lin, cyan_lin, plat_lin)

    def mix_rgb(c0: tuple[float, float, float], c1: tuple[float, float, float], f: float) -> tuple[float, float, float, float]:
        f = max(0.0, min(1.0, float(f)))
        return (
            c0[0] + (c1[0] - c0[0]) * f,
            c0[1] + (c1[1] - c0[1]) * f,
            c0[2] + (c1[2] - c0[2]) * f,
            1.0,
        )

    # -----------------------------------------------------------------------
    # Resumable Per-Frame Update + Render Loop
    # -----------------------------------------------------------------------
    rendered = 0
    skipped = 0
    t_loop0 = time.time()

    for idx_i, fr in enumerate(frames_to_render):
        out_png = out_dir / f"f_{fr:04d}.png"
        if out_png.exists() and out_png.stat().st_size > 0:
            skipped += 1
            continue

        sc.frame_set(fr)

        # Camera subtle impact micro-shake
        cam.location = Vector((
            cam_base_loc.x + float(cam_shake[fr, 0]),
            cam_base_loc.y,
            cam_base_loc.z + float(cam_shake[fr, 1]),
        ))

        # Update Fighter 0 (SWORD) — keep sculpted broadsword sleek & clamped cleanly inside arena border
        arena_lim = arena_half - 0.022
        s0 = float(alive_scale[fr, 0])
        sw_x, sw_z = float(pos[fr, 0, 0]), float(pos[fr, 0, 1])
        sw_th = float(angle[fr, 0])
        sword_root.hide_render = (s0 <= 0.01)
        sword_root.location = Vector((sw_x, orb_y, sw_z))
        sword_root.scale = Vector((s0, s0, s0))
        # Rotate around +Y by -theta so local +X points at (cos(theta), 0, sin(theta))
        sword_rig["pivot"].rotation_euler = (0.0, -sw_th, 0.0)

        dmg_now = int(sword_dmg[fr])
        dmg_boost = max(0, dmg_now - sword_base_dmg)
        blade_w_scale = 1.0 + 0.016 * dmg_boost
        blade_l_target = 1.0 + 0.014 * dmg_boost
        x_bbase = float(sword_rig["x_blade_base"])
        b_len = float(sword_rig["blade_len"])
        sw_wall_d = _ray_box_max_dist(sw_x, sw_z, math.cos(sw_th), math.sin(sw_th), arena_lim) / max(0.05, s0)
        sw_tip_target = x_bbase + b_len * blade_l_target
        sw_tip_clamped = _smooth_min(sw_tip_target, sw_wall_d, k=0.040)
        blade_l_scale = max(0.35, min(blade_l_target, (sw_tip_clamped - x_bbase) / max(1e-4, b_len)))
        sword_rig["blade"].scale = Vector((blade_l_scale, 1.0, blade_w_scale))
        sword_rig["blade"].hide_render = (s0 <= 0.01)
        for hp_ob in sword_rig["hilt_parts"]:
            hp_ob.hide_render = (s0 <= 0.01)

        f0 = float(hit_flash[fr, 0])
        p_fl = float(parry_flash[fr])
        heat0 = min(1.0, dmg_boost / 12.0)
        sword_core_em.inputs["Color"].default_value = mix_rgb(gold_lin, gold_hot_lin, min(1.0, heat0 * 0.45 + f0 * 0.85))
        sword_core_em.inputs["Strength"].default_value = 2.1 + 1.8 * heat0 + 4.2 * f0
        sword_rig["fuller_em"].inputs["Color"].default_value = mix_rgb(gold_lin, gold_hot_lin, min(1.0, heat0 * 0.5 + p_fl * 0.6))
        sword_rig["fuller_em"].inputs["Strength"].default_value = 2.0 + 2.8 * heat0 + 2.2 * p_fl

        # Update Fighter 1 (SPEAR) — smooth visual shaft clamp so barbed spearhead NEVER pokes outside arena!
        s1 = float(alive_scale[fr, 1])
        sp_x, sp_z = float(pos[fr, 1, 0]), float(pos[fr, 1, 1])
        sp_th = float(angle[fr, 1])
        spear_root.hide_render = (s1 <= 0.01)
        spear_root.location = Vector((sp_x, orb_y, sp_z))
        spear_root.scale = Vector((s1, s1, s1))
        spear_rig["pivot"].rotation_euler = (0.0, -sp_th, 0.0)

        reach_now = float(spear_reach[fr])
        head_len = float(spear_rig["head_len"])
        sp_wall_d = _ray_box_max_dist(sp_x, sp_z, math.cos(sp_th), math.sin(sp_th), arena_lim) / max(0.05, s1)
        tip_dist = min(_smooth_min(ball_r + reach_now, sp_wall_d, k=0.045), sp_wall_d)
        vis_reach = max(0.0, tip_dist - ball_r)

        # Keep full-size leaf spearhead whenever space permits; smoothly tuck only if pinned flush to wall
        sp_hidden = (s1 <= 0.01) or (vis_reach < 0.012)
        if not sp_hidden:
            head_sc = max(0.08, min(1.0, vis_reach / (head_len + 0.048)))
            eff_head_len = head_len * head_sc
            head_x = ball_r + vis_reach - eff_head_len
            shaft_len = max(0.002, head_x - (ball_r + 0.002) - 0.010 * head_sc)
            spear_rig["shaft"].scale = Vector((shaft_len, 1.0, 1.0))
            spear_rig["head"].location = Vector((head_x, 0.0, 0.0))
            spear_rig["head"].scale = Vector((head_sc, head_sc, head_sc))
        spear_rig["shaft"].hide_render = sp_hidden or (vis_reach < 0.035)
        spear_rig["head"].hide_render = sp_hidden
        spear_rig["ferrule"].hide_render = sp_hidden

        f1 = float(hit_flash[fr, 1])
        reach_prog = min(1.0, max(0.0, (reach_now - spear_base_reach) / 0.52))
        spear_core_em.inputs["Color"].default_value = mix_rgb(cyan_lin, cyan_hot_lin, min(1.0, reach_prog * 0.35 + f1 * 0.85))
        spear_core_em.inputs["Strength"].default_value = 2.1 + 1.5 * reach_prog + 4.2 * f1
        spear_rig["inlay_em"].inputs["Color"].default_value = mix_rgb(cyan_lin, cyan_hot_lin, min(1.0, reach_prog * 0.4 + p_fl * 0.6))
        spear_rig["inlay_em"].inputs["Strength"].default_value = 2.3 + 2.2 * reach_prog + 2.2 * p_fl

        # Update Motion-Trail Ribbons (clamped strictly inside arena border!)
        trail_sw.hide_render = (s0 <= 0.05)
        if not trail_sw.hide_render:
            update_trail_ribbon(trail_sw, trail_pts[fr, 0], max_half_w=0.015 * blade_w_scale, alive_s=s0, arena_lim=arena_lim)
        trail_sp.hide_render = (s1 <= 0.05)
        if not trail_sp.hide_render:
            update_trail_ribbon(trail_sp, trail_pts[fr, 1], max_half_w=0.016, alive_s=s1, arena_lim=arena_lim)

        # Update Shockwave Ring Pool
        for k in range(max_rings):
            rg = ring_objs[k]
            if int(ring_active[fr, k]) == 1 and float(ring_strength[fr, k]) > 0.08:
                r = float(ring_radius[fr, k])
                cid = int(ring_color_id[fr, k]) % 3
                c = vfx_palette[cid]
                rg.hide_render = False
                rg.location = Vector((float(ring_pos[fr, k, 0]), -0.068, float(ring_pos[fr, k, 1])))
                rg.scale = Vector((r, 1.0, r))
                rg.color = (c[0], c[1], c[2], min(1.0, float(ring_strength[fr, k]) / 6.0))
            else:
                rg.hide_render = True

        # Update Micro-Spark Pool
        for k in range(max_sparks):
            sp = spark_objs[k]
            sc_s = float(spark_scale[fr, k])
            if sc_s > 0.03:
                cid = int(spark_color_id[fr, k]) % 3
                c = vfx_palette[cid]
                sp.hide_render = False
                sp.location = Vector((
                    float(spark_pos[fr, k, 0]),
                    float(spark_pos[fr, k, 1]) - 0.030,
                    float(spark_pos[fr, k, 2]),
                ))
                sp.scale = Vector((sc_s, sc_s, sc_s))
                sp.color = (c[0], c[1], c[2], min(1.0, 0.55 + 0.45 * sc_s))
            else:
                sp.hide_render = True

        t_f0 = time.time()
        sc.render.filepath = str(out_png)
        bpy.ops.render.render(write_still=True)
        dt_f = time.time() - t_f0
        rendered += 1
        if rendered <= 6 or rendered % 30 == 0 or idx_i == len(frames_to_render) - 1:
            avg = (time.time() - t_loop0) / max(1, rendered)
            print(
                f"[weapon_duel_2d/scene] f_{fr:04d}.png ({rendered}/{len(frames_to_render) - skipped}) "
                f"frame={dt_f:.2f}s avg={avg:.2f}s/f",
                flush=True,
            )

    print(
        f"[weapon_duel_2d/scene] Done: rendered={rendered}, skipped={skipped}, "
        f"total={time.time() - t_loop0:.1f}s",
        flush=True,
    )


if __name__ == "__main__":
    main()
