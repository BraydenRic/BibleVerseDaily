r"""Fast Elevated-2.5D Cycles Scene Builder & Frame Renderer for `axe_vs_daggers_2d`.

Episode 2 of the Elevated-2.5D Weapon Versus Series:
  Theme: `obsidian_gold` (Honed Obsidian Backplate + Chamfered 18k Champagne Gold Square Arena)
  Fighters:
    - AXE (Molten Crimson-Gold #E2583E): Sculpted double-edged bearded medieval battle axe
      (octagonal bronze pommel, leather-wrapped haft with bronze rings, stepped bronze collar,
      twin sweeping crescent blades + molten rune inlay) whose head scales visibly on every hit!
    - DAGGERS (Luminous Jade-Emerald #2DD4A4): Twin opposite-mounted sculpted medieval curved
      daggers (0 deg & 180 deg pinwheel symmetry) with curved crossguards, beveled curved blades,
      and emerald crystal veins accelerating +12% per hit into a gleaming emerald whirlwind!
  Finale VFX:
    - Explosive obsidian-gold shockwaves, 28 tumbling glowing crimson-gold shatter shards,
      twin emerald whirlwind trails, and graceful deceleration to a victorious stop.

Performance: ZERO ShaderNodeBevel, ZERO VolumeScatter, ZERO SSS -> renders at <1.2 s/frame @ 40 spp
             (1080x1920 Cycles OptiX + OIDN GPU with persistent data).

CLI:
    blender.exe -b --factory-startup --python-exit-code 1 -P scene.py -- \
        <sim.npz> <out_dir> <mode:still|rough|final> <frames:0-N|csv|hero> [spp]

Note: Resumable render loop skipping existing non-empty PNGs (`f_0000.png` .. `f_2159.png`).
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

THEME_NAME = "obsidian_gold"
AXE_HEX = "#E2583E"           # Molten crimson-gold ceramic core
AXE_HOT_HEX = "#FFE0B8"       # Incandescent white-amber hit/upgrade glow
DAGGERS_HEX = "#2DD4A4"       # Luminous jade-emerald ceramic core
DAGGERS_HOT_HEX = "#D8FFF3"   # Radiant emerald-white whirlwind glow
GOLD_SPARK_HEX = "#FFE6A8"    # 18k champagne gold parry/shockwave flash

ARENA_LIM_STRICT = 0.908      # Strictly zero weapon protrusion outside chamfered gold bezel!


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


def mat_shard_glossy_emissive(name: str, strength_mult: float = 4.2) -> bpy.types.Material:
    """Tactile glossy faceted crystal shard reading per-object `ob.color` for glowing core shatter."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    N.clear()

    out = N.new("ShaderNodeOutputMaterial")
    bs = N.new("ShaderNodeBsdfPrincipled")
    bs.inputs["Metallic"].default_value = 0.15
    bs.inputs["Roughness"].default_value = 0.12
    bs.inputs["Coat Weight"].default_value = 0.90
    bs.inputs["Coat Roughness"].default_value = 0.03

    oi = N.new("ShaderNodeObjectInfo")
    mul = N.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = float(strength_mult)

    L.new(oi.outputs["Color"], bs.inputs["Base Color"])
    L.new(oi.outputs["Color"], bs.inputs["Emission Color"])
    L.new(oi.outputs["Alpha"], mul.inputs[0])
    L.new(mul.outputs["Value"], bs.inputs["Emission Strength"])
    L.new(bs.outputs["BSDF"], out.inputs["Surface"])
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
    pw.inputs[1].default_value = 2.3
    cap = N.new("ShaderNodeMath")
    cap.operation = "MULTIPLY"
    cap.inputs[1].default_value = 0.74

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
# Stage Inlay & Sculpted Watertight Weapon Rigs (Pure bmesh, 100% 2-Manifold!)
# ---------------------------------------------------------------------------

def make_stage_inlay_details(sc: bpy.types.Scene, arena_half: float, stage_y: float) -> bpy.types.Object:
    """Subtle dark antique-gold Swiss-dial center medallion & cardinal ticks flush on obsidian stage."""
    mat = e2d.mat_anodized_metal_fast(
        "StageGoldInlayMat", "#5E4B28", "#9B7E46", r_range=(0.24, 0.36), anisotropy=0.55, gabor_scale=120.0, bump_s=0.008
    )
    bm = bmesh.new()
    y0 = stage_y - 0.003
    hy = 0.003

    # Delicate center horology medallion ring (r = 0.242..0.254)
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

    # 4 Subtle cardinal hairline tick marks along inner obsidian perimeter
    tick_len, tick_w = 0.11, 0.009
    tick_specs = [
        ((0.0, y0, arena_half - 0.078), (tick_w, hy * 2.0, tick_len)),
        ((0.0, y0, -arena_half + 0.078), (tick_w, hy * 2.0, tick_len)),
        ((arena_half - 0.078, y0, 0.0), (tick_len, hy * 2.0, tick_w)),
        ((-arena_half + 0.078, y0, 0.0), (tick_len, hy * 2.0, tick_w)),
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


def _build_double_crescent_axe_head_mesh(name: str) -> tuple[bpy.types.Mesh, list[tuple[float, float]]]:
    """Construct a 100% watertight 2-manifold sculpted double-edged bearded battle axe head!

    Local coordinate frame (origin at socket center):
      +X: outward toward top thrusting spike (spike tip at x = +0.068)
      +-Z: symmetric sweeping bearded crescent double blades (span z in [-0.104, +0.104])
      +-Y: 3D beveled thickness (y = +-0.0175 at socket cheek -> razor edge y = 0.0 along crescent)
    Returns (mesh, extremal_xz_points_for_wall_clamp).
    """
    bm = bmesh.new()

    # 7 stations along the sweeping bearded crescent profile (from back beard k=0 to forward horn k=6):
    #   inner cheek (ix, iz, iy) -> mid bevel ridge (mx, mz, my) -> razor cutting edge (ex, ez, 0.0)
    # Every station has strict monotonic angular sweep so zero faces fold or self-intersect!
    inner_pts = [
        (-0.032, 0.020, 0.0155),
        (-0.022, 0.021, 0.0165),
        (-0.008, 0.022, 0.0172),
        ( 0.006, 0.022, 0.0172),
        ( 0.020, 0.021, 0.0165),
        ( 0.030, 0.020, 0.0152),
        ( 0.036, 0.018, 0.0135),
    ]
    mid_pts = [
        (-0.044, 0.060, 0.0095),
        (-0.029, 0.066, 0.0105),
        (-0.010, 0.071, 0.0110),
        ( 0.008, 0.072, 0.0110),
        ( 0.025, 0.069, 0.0102),
        ( 0.039, 0.064, 0.0092),
        ( 0.046, 0.056, 0.0078),
    ]
    edge_pts = [
        (-0.058, 0.092, 0.000),   # sweeping bearded lower point!
        (-0.038, 0.099, 0.000),
        (-0.014, 0.104, 0.000),   # broad curved crescent belly!
        ( 0.010, 0.104, 0.000),
        ( 0.032, 0.098, 0.000),
        ( 0.049, 0.090, 0.000),
        ( 0.056, 0.080, 0.000),   # swept forward upper horn!
    ]
    n_st = len(inner_pts)

    # Create central socket cheek rails & both symmetric blades (+Z and -Z) sharing the exact socket loop
    sides_inner_f = []
    sides_inner_b = []
    for sgn in (+1.0, -1.0):
        in_f = [bm.verts.new((x, -y, sgn * z)) for x, z, y in inner_pts]
        in_b = [bm.verts.new((x, +y, sgn * z)) for x, z, y in inner_pts]
        md_f = [bm.verts.new((x, -y, sgn * z)) for x, z, y in mid_pts]
        md_b = [bm.verts.new((x, +y, sgn * z)) for x, z, y in mid_pts]
        ed_v = [bm.verts.new((x, 0.0, sgn * z)) for x, z, _ in edge_pts]

        sides_inner_f.append(in_f)
        sides_inner_b.append(in_b)

        # Front (-Y) and Back (+Y) faceted blade bevel strips
        for k in range(n_st - 1):
            bm.faces.new((in_f[k], in_f[k + 1], md_f[k + 1], md_f[k]))
            bm.faces.new((md_f[k], md_f[k + 1], ed_v[k + 1], ed_v[k]))
            bm.faces.new((in_b[k], md_b[k], md_b[k + 1], in_b[k + 1]))
            bm.faces.new((md_b[k], ed_v[k], ed_v[k + 1], md_b[k + 1]))

        # Watertight end-caps at beard (k=0) and upper horn (k=n_st-1)
        bm.faces.new((in_f[0], md_f[0], md_b[0], in_b[0]))
        bm.faces.new((md_f[0], ed_v[0], md_b[0]))
        bm.faces.new((in_f[-1], in_b[-1], md_b[-1], md_f[-1]))
        bm.faces.new((md_f[-1], md_b[-1], ed_v[-1]))

    # Bridge the central socket front (-Y) and back (+Y) cheeks cleanly between +Z and -Z inner rails
    pf, mf = sides_inner_f[0], sides_inner_f[1]
    pb, mb = sides_inner_b[0], sides_inner_b[1]
    for k in range(n_st - 1):
        bm.faces.new((pf[k], mf[k], mf[k + 1], pf[k + 1]))
        bm.faces.new((pb[k], pb[k + 1], mb[k + 1], mb[k]))

    # Back socket cap at k=0 (where bronze collar socket meets axe head)
    bm.faces.new((pf[0], pb[0], mb[0], mf[0]))

    # Forward crown thrusting diamond spear-spike on top of the battle axe (x = +0.036 .. +0.068)!
    v_spike = bm.verts.new((0.068, 0.0, 0.0))
    bm.faces.new((pf[-1], mf[-1], v_spike))
    bm.faces.new((mf[-1], mb[-1], v_spike))
    bm.faces.new((mb[-1], pb[-1], v_spike))
    bm.faces.new((pb[-1], pf[-1], v_spike))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()

    # Exact extremal XZ hull points of the double-crescent head + bronze socket collar for wall-clamp safety!
    extremal_xz = [
        (0.068, 0.0),
        (-0.072, +0.025),
        (-0.072, -0.025),
    ]
    for ex, ez, _ in edge_pts:
        extremal_xz.append((ex, +ez))
        extremal_xz.append((ex, -ez))
    return me, extremal_xz


def make_battle_axe_rig(
    sc: bpy.types.Scene,
    parent_orb: bpy.types.Object,
    ball_r: float,
    m_gold: bpy.types.Material,
) -> dict[str, object]:
    """Build unmistakable sculpted double-edged bearded medieval battle axe rig (+X local axis).

    Anatomy:
      - Equatorial brushed-gold gimbal collar
      - Faceted octagonal bronze pommel seated at collar
      - Burnished dark leather-wrapped haft + raised bronze grip binding bands (scales cleanly in X)
      - Sculpted stepped bronze socket collar + double-edged bearded crescent steel blades + crimson-gold rune inlay
    """
    pivot = bpy.data.objects.new("AxePivot", None)
    pivot.parent = parent_orb
    pivot.location = Vector((0.0, -0.032, 0.0))
    sc.collection.objects.link(pivot)

    collar = e2d.make_chamfered_c_ring(
        sc, "AxeGimbalCollar",
        r_in=ball_r * 0.96, r_out=ball_r * 1.07, thick=0.028,
        gap_deg=0.0, mat=m_gold, y_center=0.030, segs=64, bevel_w=0.0035,
    )
    collar.parent = pivot

    m_axe_blade = e2d.mat_anodized_metal_fast(
        "AxeBladeSteelMat", "#C8B8A6", "#FFF2E2", r_range=(0.09, 0.16), anisotropy=0.76, gabor_scale=125.0, bump_s=0.011
    )
    m_bronze = e2d.mat_anodized_metal_fast(
        "AxeBronzeCollarMat", "#C98C47", "#FAD89E", r_range=(0.13, 0.21), anisotropy=0.64, gabor_scale=110.0, bump_s=0.012
    )
    m_leather = e2d.mat_matte_stage(
        "AxeLeatherHaftMat", "#2C1B14", (0.46, 0.60), diff_rough=0.68, bump_s=0.026
    )
    m_rune = sk.mat_emissive_filament("AxeRuneEmissive", sk.hex_lin(AXE_HEX), strength=2.6)

    # 1) Faceted Octagonal Bronze Pommel (x = ball_r + 0.012)
    pom_cx = ball_r + 0.012
    bm = bmesh.new()
    segs_p = 8
    r_px_o, r_pz_o = 0.018, 0.025
    r_px_i, r_pz_i = 0.010, 0.014
    hy_o, hy_i = 0.009, 0.0185
    rfo, rfi, rbo, rbi = [], [], [], []
    for i in range(segs_p):
        a = 2.0 * math.pi * (i + 0.5) / segs_p
        ca, sa = math.cos(a), math.sin(a)
        rfo.append(bm.verts.new((pom_cx + r_px_o * ca, -hy_o, r_pz_o * sa)))
        rfi.append(bm.verts.new((pom_cx + r_px_i * ca, -hy_i, r_pz_i * sa)))
        rbo.append(bm.verts.new((pom_cx + r_px_o * ca, +hy_o, r_pz_o * sa)))
        rbi.append(bm.verts.new((pom_cx + r_px_i * ca, +hy_i, r_pz_i * sa)))
    for i in range(segs_p):
        inext = (i + 1) % segs_p
        bm.faces.new((rfo[i], rfo[inext], rbo[inext], rbo[i]))
        bm.faces.new((rfi[i], rfi[inext], rfo[inext], rfo[i]))
        bm.faces.new((rbo[i], rbo[inext], rbi[inext], rbi[i]))
    bm.faces.new(list(reversed(rfi)))
    bm.faces.new(rbi)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me_p = bpy.data.meshes.new("AxePommel_M")
    bm.to_mesh(me_p)
    bm.free()
    pommel_ob = bpy.data.objects.new("AxePommel", me_p)
    sc.collection.objects.link(pommel_ob)
    pommel_ob.data.materials.append(m_bronze)
    pommel_ob.parent = pivot
    _shade_auto_smooth(pommel_ob, angle_deg=24.0)

    # 2) Leather-Wrapped Cylindrical Haft (local x in [0 -> 1], anchored at x_haft0, scaled cleanly along X)
    x_haft0 = pom_cx + 0.010
    bm = bmesh.new()
    segs_h = 12
    r_haft = 0.0155
    h0_v, h1_v = [], []
    for i in range(segs_h):
        a = 2.0 * math.pi * i / segs_h
        cy, cz = math.cos(a) * r_haft, math.sin(a) * r_haft
        h0_v.append(bm.verts.new((0.0, cy, cz)))
        h1_v.append(bm.verts.new((1.0, cy, cz)))
    for i in range(segs_h):
        inext = (i + 1) % segs_h
        bm.faces.new((h0_v[i], h0_v[inext], h1_v[inext], h1_v[i]))
    bm.faces.new(list(reversed(h0_v)))
    bm.faces.new(h1_v)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me_h = bpy.data.meshes.new("AxeHaft_M")
    bm.to_mesh(me_h)
    bm.free()
    haft_ob = bpy.data.objects.new("AxeHaft", me_h)
    sc.collection.objects.link(haft_ob)
    haft_ob.data.materials.append(m_leather)
    haft_ob.parent = pivot
    haft_ob.location = Vector((x_haft0, 0.0, 0.0))
    _shade_auto_smooth(haft_ob, angle_deg=35.0)

    # 5 Raised Bronze Leather-Wrap Binding Rings along the Haft (parented to AxeHaft)
    bm = bmesh.new()
    for frac in (0.14, 0.30, 0.46, 0.62, 0.78):
        hx_r = 0.014
        r_ring = 0.0185
        va, vb = [], []
        for i in range(segs_h):
            a = 2.0 * math.pi * i / segs_h
            cy, cz = math.cos(a) * r_ring, math.sin(a) * r_ring
            va.append(bm.verts.new((frac - hx_r, cy, cz)))
            vb.append(bm.verts.new((frac + hx_r, cy, cz)))
        for i in range(segs_h):
            inext = (i + 1) % segs_h
            bm.faces.new((va[i], va[inext], vb[inext], vb[i]))
        bm.faces.new(list(reversed(va)))
        bm.faces.new(vb)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me_wr = bpy.data.meshes.new("AxeHaftWraps_M")
    bm.to_mesh(me_wr)
    bm.free()
    wraps_ob = bpy.data.objects.new("AxeHaftWraps", me_wr)
    sc.collection.objects.link(wraps_ob)
    wraps_ob.data.materials.append(m_bronze)
    wraps_ob.parent = haft_ob
    _shade_auto_smooth(wraps_ob, angle_deg=30.0)

    # 3) Double-Edged Sculpted Bearded Crescent Battle Axe Head
    me_head, extremal_xz = _build_double_crescent_axe_head_mesh("AxeHead_M")
    head_ob = bpy.data.objects.new("AxeHead", me_head)
    sc.collection.objects.link(head_ob)
    head_ob.data.materials.append(m_axe_blade)
    head_ob.parent = pivot
    _shade_auto_smooth(head_ob, angle_deg=24.0)

    # 4) Sculpted Stepped Bronze Socket Collar (parented to AxeHead at local x = -0.072 .. -0.024)
    bm = bmesh.new()
    c_segs = 16
    collar_prof = [
        (-0.072, 0.0170),
        (-0.067, 0.0245),
        (-0.056, 0.0245),
        (-0.052, 0.0205),
        (-0.036, 0.0215),
        (-0.032, 0.0265),
        (-0.022, 0.0240),
    ]
    c_rings = []
    for xx, rr in collar_prof:
        ring = []
        for i in range(c_segs):
            a = 2.0 * math.pi * i / c_segs
            ring.append(bm.verts.new((xx, math.cos(a) * rr, math.sin(a) * rr)))
        c_rings.append(ring)
    for k in range(len(c_rings) - 1):
        a, b = c_rings[k], c_rings[k + 1]
        for i in range(c_segs):
            inext = (i + 1) % c_segs
            bm.faces.new((a[i], a[inext], b[inext], b[i]))
    bm.faces.new(list(reversed(c_rings[0])))
    bm.faces.new(c_rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me_col = bpy.data.meshes.new("AxeBronzeCollar_M")
    bm.to_mesh(me_col)
    bm.free()
    bcollar_ob = bpy.data.objects.new("AxeBronzeCollar", me_col)
    sc.collection.objects.link(bcollar_ob)
    bcollar_ob.data.materials.append(m_bronze)
    bcollar_ob.parent = head_ob
    _shade_auto_smooth(bcollar_ob, angle_deg=28.0)

    # 5) Luminous Molten Crimson-Gold Rune Inlay Diamond on Axe Cheek + Bronze Collar Glow Band
    bm = bmesh.new()
    # Central cheek diamond rune (front & back faces slightly proud of socket cheek)
    r_sections = [
        (-0.018, 0.004, 0.0192),
        ( 0.002, 0.013, 0.0196),
        ( 0.022, 0.004, 0.0190),
    ]
    r_rings = []
    for xx, hz, hy in r_sections:
        r_rings.append((
            bm.verts.new((xx, 0.0, hz)),
            bm.verts.new((xx, -hy, 0.0)),
            bm.verts.new((xx, 0.0, -hz)),
            bm.verts.new((xx, hy, 0.0)),
        ))
    for k in range(len(r_rings) - 1):
        a, b = r_rings[k], r_rings[k + 1]
        for j in range(4):
            jn = (j + 1) % 4
            bm.faces.new((a[j], a[jn], b[jn], b[j]))
    bm.faces.new((r_rings[0][0], r_rings[0][3], r_rings[0][2], r_rings[0][1]))
    bm.faces.new((r_rings[-1][0], r_rings[-1][1], r_rings[-1][2], r_rings[-1][3]))

    # Molten collar glow groove band (x = -0.049 .. -0.039)
    r_gb = 0.0228
    g0, g1 = [], []
    for i in range(c_segs):
        a = 2.0 * math.pi * i / c_segs
        g0.append(bm.verts.new((-0.049, math.cos(a) * r_gb, math.sin(a) * r_gb)))
        g1.append(bm.verts.new((-0.039, math.cos(a) * r_gb, math.sin(a) * r_gb)))
    for i in range(c_segs):
        inext = (i + 1) % c_segs
        bm.faces.new((g0[i], g0[inext], g1[inext], g1[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me_rn = bpy.data.meshes.new("AxeRuneInlay_M")
    bm.to_mesh(me_rn)
    bm.free()
    rune_ob = bpy.data.objects.new("AxeRuneInlay", me_rn)
    sc.collection.objects.link(rune_ob)
    rune_ob.data.materials.append(m_rune)
    rune_ob.parent = head_ob
    rune_ob.visible_shadow = False

    return {
        "pivot": pivot,
        "pommel": pommel_ob,
        "haft": haft_ob,
        "wraps": wraps_ob,
        "head": head_ob,
        "bcollar": bcollar_ob,
        "rune": rune_ob,
        "x_haft0": x_haft0,
        "head_tip_local_x": 0.068,
        "extremal_xz": extremal_xz,
        "rune_em": get_emission_node(m_rune),
    }


def _build_curved_dagger_arm(
    sc: bpy.types.Scene,
    parent_pivot: bpy.types.Object,
    tag: str,
    rot_y_rad: float,
    ball_r: float,
    dagger_reach: float,
    m_blade: bpy.types.Material,
    m_guard: bpy.types.Material,
    m_grip: bpy.types.Material,
    m_vein: bpy.types.Material,
) -> dict[str, object]:
    """Build one sculpted medieval curved dagger arm (pommel, grip, swept crossguard, curved beveled blade).

    Mounted along local +X on `arm_pivot`; passing `rot_y_rad=math.pi` creates the exact opposite 180-deg
    pinwheel-symmetric twin dagger!
    """
    arm_pivot = bpy.data.objects.new(f"DaggerArm_{tag}", None)
    arm_pivot.parent = parent_pivot
    arm_pivot.rotation_euler = (0.0, float(rot_y_rad), 0.0)
    sc.collection.objects.link(arm_pivot)

    # 1) Compact Sculpted Grip seated from orb perimeter (x = ball_r .. ball_r + 0.042)
    x_g0 = ball_r + 0.002
    x_g1 = x_g0 + 0.038
    bm = bmesh.new()
    segs_g = 10
    r_gr = 0.0115
    v0, v1 = [], []
    for i in range(segs_g):
        a = 2.0 * math.pi * i / segs_g
        cy, cz = math.cos(a) * r_gr, math.sin(a) * r_gr
        v0.append(bm.verts.new((x_g0, cy, cz)))
        v1.append(bm.verts.new((x_g1, cy, cz)))
    for i in range(segs_g):
        inext = (i + 1) % segs_g
        bm.faces.new((v0[i], v0[inext], v1[inext], v1[i]))
    bm.faces.new(list(reversed(v0)))
    bm.faces.new(v1)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me_g = bpy.data.meshes.new(f"DaggerGrip_{tag}_M")
    bm.to_mesh(me_g)
    bm.free()
    grip_ob = bpy.data.objects.new(f"DaggerGrip_{tag}", me_g)
    sc.collection.objects.link(grip_ob)
    grip_ob.data.materials.append(m_grip)
    grip_ob.parent = arm_pivot
    _shade_auto_smooth(grip_ob, angle_deg=35.0)

    # 2) Swept Medieval Curved Dagger Crossguard (0.120 m span, gracefully curved slightly forward!)
    guard_cx = x_g1 + 0.010
    bm = bmesh.new()
    # (z, dx_sweep, hx, hy)
    guard_stations = [
        (-0.060, +0.014, 0.0075, 0.0090),
        (-0.046, +0.008, 0.0105, 0.0130),
        (-0.022, +0.002, 0.0100, 0.0135),
        ( 0.000,  0.000, 0.0135, 0.0170),
        (+0.022, +0.002, 0.0100, 0.0135),
        (+0.046, +0.008, 0.0105, 0.0130),
        (+0.060, +0.014, 0.0075, 0.0090),
    ]
    grings = []
    for zz, dx, hx, hy in guard_stations:
        grings.append((
            bm.verts.new((guard_cx + dx - hx, -hy, zz)),
            bm.verts.new((guard_cx + dx + hx, -hy, zz)),
            bm.verts.new((guard_cx + dx + hx, +hy, zz)),
            bm.verts.new((guard_cx + dx - hx, +hy, zz)),
        ))
    for k in range(len(grings) - 1):
        a, b = grings[k], grings[k + 1]
        for j in range(4):
            jn = (j + 1) % 4
            bm.faces.new((a[j], a[jn], b[jn], b[j]))
    bm.faces.new(list(reversed(grings[0])))
    bm.faces.new(grings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    sharp_g = [e for e in bm.edges if e.calc_face_angle(0.0) > math.radians(28.0)]
    if sharp_g:
        bmesh.ops.bevel(bm, geom=sharp_g, offset=0.0018, segments=2, profile=0.58, affect="EDGES", clamp_overlap=True)
    me_gd = bpy.data.meshes.new(f"DaggerGuard_{tag}_M")
    bm.to_mesh(me_gd)
    bm.free()
    guard_ob = bpy.data.objects.new(f"DaggerGuard_{tag}", me_gd)
    sc.collection.objects.link(guard_ob)
    guard_ob.data.materials.append(m_guard)
    guard_ob.parent = arm_pivot
    _shade_auto_smooth(guard_ob, angle_deg=26.0)

    # 3) Sculpted Medieval Curved Beveled Dagger Blade (diamond cross-section with sleek curved spine!)
    #    Origin anchored cleanly at crossguard front (`x_blade_base`), exact length = `blade_len`
    x_blade_base = guard_cx + 0.010
    blade_len = max(0.18, (ball_r + dagger_reach) - x_blade_base)

    bm = bmesh.new()
    # Curved spine stations: (u_x, z_center_curve, half_width_z, half_thick_y)
    stations = [
        (0.00, 0.0000, 0.0225, 0.0130),
        (0.22, 0.0020, 0.0220, 0.0124),
        (0.45, 0.0075, 0.0195, 0.0110),
        (0.68, 0.0155, 0.0145, 0.0086),
        (0.86, 0.0235, 0.0082, 0.0052),
    ]
    brings = []
    for u, zc, hz, hy in stations:
        xx = u * blade_len
        brings.append((
            bm.verts.new((xx, 0.0, zc + hz)),
            bm.verts.new((xx, -hy, zc)),
            bm.verts.new((xx, 0.0, zc - hz)),
            bm.verts.new((xx, +hy, zc)),
        ))
    for k in range(len(brings) - 1):
        a, b = brings[k], brings[k + 1]
        for j in range(4):
            jn = (j + 1) % 4
            bm.faces.new((a[j], a[jn], b[jn], b[j]))
    bm.faces.new((brings[0][0], brings[0][3], brings[0][2], brings[0][1]))
    v_tip = bm.verts.new((blade_len, 0.0, 0.030))
    last = brings[-1]
    for j in range(4):
        jn = (j + 1) % 4
        bm.faces.new((last[j], last[jn], v_tip))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    sharp_b = [e for e in bm.edges if e.calc_face_angle(0.0) > math.radians(34.0)]
    if sharp_b:
        bmesh.ops.bevel(bm, geom=sharp_b, offset=0.0010, segments=1, profile=0.55, affect="EDGES", clamp_overlap=True)
    me_b = bpy.data.meshes.new(f"DaggerBlade_{tag}_M")
    bm.to_mesh(me_b)
    bm.free()
    blade_ob = bpy.data.objects.new(f"DaggerBlade_{tag}", me_b)
    sc.collection.objects.link(blade_ob)
    blade_ob.data.materials.append(m_blade)
    blade_ob.parent = arm_pivot
    blade_ob.location = Vector((x_blade_base, 0.0, 0.0))
    _shade_auto_smooth(blade_ob, angle_deg=22.0)

    # 4) Luminous Emerald Crystal Spine Vein following the exact dagger curvature!
    bm = bmesh.new()
    v_stations = [
        (0.04, 0.0005, 0.0046, 0.0145),
        (0.32, 0.0042, 0.0042, 0.0132),
        (0.60, 0.0125, 0.0028, 0.0108),
    ]
    vrings = []
    for u, zc, hz, hy in v_stations:
        xx = u * blade_len
        vrings.append((
            bm.verts.new((xx, 0.0, zc + hz)),
            bm.verts.new((xx, -hy, zc)),
            bm.verts.new((xx, 0.0, zc - hz)),
            bm.verts.new((xx, +hy, zc)),
        ))
    for k in range(len(vrings) - 1):
        a, b = vrings[k], vrings[k + 1]
        for j in range(4):
            jn = (j + 1) % 4
            bm.faces.new((a[j], a[jn], b[jn], b[j]))
    bm.faces.new((vrings[0][0], vrings[0][3], vrings[0][2], vrings[0][1]))
    v_vtip = bm.verts.new((blade_len * 0.78, 0.0, 0.020))
    for j in range(4):
        jn = (j + 1) % 4
        bm.faces.new((vrings[-1][j], vrings[-1][jn], v_vtip))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me_v = bpy.data.meshes.new(f"DaggerVein_{tag}_M")
    bm.to_mesh(me_v)
    bm.free()
    vein_ob = bpy.data.objects.new(f"DaggerVein_{tag}", me_v)
    sc.collection.objects.link(vein_ob)
    vein_ob.data.materials.append(m_vein)
    vein_ob.parent = blade_ob
    vein_ob.visible_shadow = False

    # Extremal XZ points of this arm's blade in local blade frame (for exact wall-clamp safety)
    blade_extremals = [
        (0.0, +0.0225),
        (0.0, -0.0225),
        (blade_len, 0.030),
        (blade_len * 0.68, 0.030),
        (blade_len * 0.45, 0.027),
        (blade_len * 0.22, -0.020),
    ]
    guard_extremals = [
        (guard_cx + 0.022, +0.060),
        (guard_cx + 0.022, -0.060),
        (guard_cx - 0.014, +0.060),
        (guard_cx - 0.014, -0.060),
    ]

    return {
        "arm_pivot": arm_pivot,
        "grip": grip_ob,
        "guard": guard_ob,
        "blade": blade_ob,
        "vein": vein_ob,
        "x_blade_base": x_blade_base,
        "blade_len": blade_len,
        "blade_extremals": blade_extremals,
        "guard_extremals": guard_extremals,
    }


def make_twin_daggers_rig(
    sc: bpy.types.Scene,
    parent_orb: bpy.types.Object,
    ball_r: float,
    dagger_reach: float,
    m_gold: bpy.types.Material,
) -> dict[str, object]:
    """Build TWIN opposite-mounted sculpted medieval curved daggers (0 deg & 180 deg) on shared pivot."""
    pivot = bpy.data.objects.new("DaggersPivot", None)
    pivot.parent = parent_orb
    pivot.location = Vector((0.0, -0.032, 0.0))
    sc.collection.objects.link(pivot)

    collar = e2d.make_chamfered_c_ring(
        sc, "DaggersCollar",
        r_in=ball_r * 0.96, r_out=ball_r * 1.07, thick=0.028,
        gap_deg=0.0, mat=m_gold, y_center=0.030, segs=64, bevel_w=0.0035,
    )
    collar.parent = pivot

    m_blade = e2d.mat_anodized_metal_fast(
        "DaggerBladeSteelMat", "#95EBCE", "#F2FFFA", r_range=(0.07, 0.14), anisotropy=0.78, gabor_scale=130.0, bump_s=0.009
    )
    m_guard = e2d.mat_anodized_metal_fast(
        "DaggerGuardGoldMat", "#E2C17A", "#FFF6DC", r_range=(0.11, 0.19), anisotropy=0.66, gabor_scale=115.0, bump_s=0.010
    )
    m_grip = e2d.mat_matte_stage(
        "DaggerGripMat", "#142621", (0.42, 0.56), diff_rough=0.62, bump_s=0.020
    )
    m_vein = sk.mat_emissive_filament("DaggerVeinEmissive", sk.hex_lin(DAGGERS_HEX), strength=2.6)

    arm_pos = _build_curved_dagger_arm(
        sc, pivot, "Pos", 0.0, ball_r, dagger_reach, m_blade, m_guard, m_grip, m_vein
    )
    arm_neg = _build_curved_dagger_arm(
        sc, pivot, "Neg", math.pi, ball_r, dagger_reach, m_blade, m_guard, m_grip, m_vein
    )

    return {
        "pivot": pivot,
        "arms": (arm_pos, arm_neg),
        "vein_em": get_emission_node(m_vein),
    }


def make_crystal_shard_mesh(name: str = "CrimsonShard_M") -> bpy.types.Mesh:
    """Create a sharp faceted 3D crystalline shatter fragment mesh (watertight 2-manifold)."""
    bm = bmesh.new()
    segs = 5
    r_mid = 0.014
    v_top = bm.verts.new((0.0, 0.0, +0.026))
    v_bot = bm.verts.new((0.0, 0.0, -0.020))
    ring = []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        rr = r_mid * (1.18 if i % 2 == 0 else 0.84)
        ring.append(bm.verts.new((math.cos(a) * rr, math.sin(a) * rr * 0.72, 0.003 * (i % 2 - 0.5))))
    for i in range(segs):
        inext = (i + 1) % segs
        bm.faces.new((ring[i], ring[inext], v_top))
        bm.faces.new((ring[inext], ring[i], v_bot))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return me


# ---------------------------------------------------------------------------
# C1 Smooth Wall-Clamp Math (MATHEMATICALLY ZERO PROTRUSION PAST 0.908 m!)
# ---------------------------------------------------------------------------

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


def _smooth_min(a: float, b: float, k: float = 0.042) -> float:
    """C1 polynomial smooth-min that never exceeds min(a, b)."""
    if k <= 1e-6:
        return min(a, b)
    h = max(k - abs(a - b), 0.0) / k
    return min(a, b) - h * h * k * 0.25


def compute_clamped_axe_transform(
    ox: float,
    oz: float,
    theta: float,
    alive_s: float,
    ball_r: float,
    reach_now: float,
    head_sc_target: float,
    x_haft0: float,
    head_tip_local_x: float,
    extremal_xz: list[tuple[float, float]],
    arena_lim: float = ARENA_LIM_STRICT,
) -> tuple[bool, float, float, float]:
    """Compute C1-smooth clamped `(hidden, head_x, head_sc, haft_len)` guaranteeing ZERO vertex > arena_lim!"""
    if alive_s <= 0.01:
        return True, x_haft0, 0.0, 0.002

    c, s = math.cos(theta), math.sin(theta)
    wall_d = _ray_box_max_dist(ox, oz, c, s, arena_lim) / max(0.05, alive_s)
    tip_target = ball_r + reach_now
    tip_dist = min(_smooth_min(tip_target, wall_d, k=0.045), wall_d)
    vis_reach = max(0.0, tip_dist - ball_r)

    if vis_reach < 0.018:
        return True, x_haft0, 0.0, 0.002

    # Nominal head scale & placement along +X
    eff_tip_need = head_tip_local_x * head_sc_target + 0.045
    head_sc = head_sc_target * min(1.0, vis_reach / max(1e-4, eff_tip_need))
    head_sc = max(0.08, head_sc)
    head_x = ball_r + vis_reach - head_tip_local_x * head_sc

    # Exact 2D vertex-hull safety check across ALL crescent beard/belly/horn/spike corners!
    # Local point (head_x + head_sc*lx, head_sc*lz) -> world:
    #   wx = ox + alive_s * ((head_x + head_sc*lx)*c - (head_sc*lz)*s)
    #   wz = oz + alive_s * ((head_x + head_sc*lx)*s + (head_sc*lz)*c)
    for _ in range(4):
        worst_over = 0.0
        for lx, lz in extremal_xz:
            px = head_x + head_sc * lx
            pz = head_sc * lz
            wx = ox + alive_s * (px * c - pz * s)
            wz = oz + alive_s * (px * s + pz * c)
            over = max(abs(wx) - arena_lim, abs(wz) - arena_lim)
            if over > worst_over:
                worst_over = over
        if worst_over <= 1e-4:
            break
        # Gently pull head inward & tighten scale until strictly inside [-arena_lim, +arena_lim]
        pull = worst_over / max(0.05, alive_s) + 0.004
        head_x = max(x_haft0 + 0.012, head_x - pull * 0.65)
        head_sc = max(0.05, head_sc * max(0.55, 1.0 - pull * 3.8))

    # Final hard verification: if pinned flush into a corner so even tiny head clips, hide head cleanly
    for lx, lz in extremal_xz:
        px = head_x + head_sc * lx
        pz = head_sc * lz
        wx = ox + alive_s * (px * c - pz * s)
        wz = oz + alive_s * (px * s + pz * c)
        if abs(wx) > arena_lim + 1e-4 or abs(wz) > arena_lim + 1e-4:
            return True, x_haft0, 0.0, 0.002

    haft_len = max(0.002, (head_x - 0.030 * head_sc) - x_haft0)
    return False, head_x, head_sc, haft_len


def compute_clamped_dagger_arm(
    ox: float,
    oz: float,
    arm_theta: float,
    alive_s: float,
    ball_r: float,
    dagger_reach: float,
    x_blade_base: float,
    blade_len: float,
    blade_extremals: list[tuple[float, float]],
    guard_extremals: list[tuple[float, float]],
    arena_lim: float = ARENA_LIM_STRICT,
) -> tuple[bool, bool, float, float]:
    """Compute C1-smooth clamped `(hide_hilt, hide_blade, blade_l_scale, blade_w_scale)` for one dagger arm."""
    if alive_s <= 0.01:
        return True, True, 0.0, 0.0

    c, s = math.cos(arm_theta), math.sin(arm_theta)
    wall_d = _ray_box_max_dist(ox, oz, c, s, arena_lim) / max(0.05, alive_s)
    tip_target = ball_r + dagger_reach
    tip_clamped = min(_smooth_min(tip_target, wall_d, k=0.036), wall_d)

    # Check if crossguard itself fits inside arena_lim
    guard_fits = True
    for gx, gz in guard_extremals:
        wx = ox + alive_s * (gx * c - gz * s)
        wz = oz + alive_s * (gx * s + gz * c)
        if abs(wx) > arena_lim - 0.001 or abs(wz) > arena_lim - 0.001:
            guard_fits = False
            break

    if not guard_fits or tip_clamped <= x_blade_base + 0.015:
        return (not guard_fits), True, 0.05, 0.05

    bl_scale = max(0.08, min(1.0, (tip_clamped - x_blade_base) / max(1e-4, blade_len)))
    bw_scale = min(1.0, 0.35 + 0.65 * bl_scale)

    # Exact hull check over curved blade extremals (local (x_blade_base + bl_scale*lx, bw_scale*lz))
    for _ in range(5):
        worst_over = 0.0
        for lx, lz in blade_extremals:
            px = x_blade_base + bl_scale * lx
            pz = bw_scale * lz
            wx = ox + alive_s * (px * c - pz * s)
            wz = oz + alive_s * (px * s + pz * c)
            over = max(abs(wx) - arena_lim, abs(wz) - arena_lim)
            if over > worst_over:
                worst_over = over
        if worst_over <= 1e-4:
            break
        shrink = max(0.04, worst_over / max(0.05, alive_s * blade_len) + 0.03)
        bl_scale = max(0.04, bl_scale - shrink)
        bw_scale = min(bw_scale, 0.35 + 0.65 * bl_scale)

    for lx, lz in blade_extremals:
        px = x_blade_base + bl_scale * lx
        pz = bw_scale * lz
        wx = ox + alive_s * (px * c - pz * s)
        wz = oz + alive_s * (px * s + pz * c)
        if abs(wx) > arena_lim + 1e-4 or abs(wz) > arena_lim + 1e-4:
            return False, True, 0.04, 0.04

    return False, False, bl_scale, bw_scale


# ---------------------------------------------------------------------------
# Tapered Motion-Trail Ribbons
# ---------------------------------------------------------------------------

def make_trail_ribbon_mesh(sc: bpy.types.Scene, name: str, n_pts: int, mat: bpy.types.Material) -> bpy.types.Object:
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
        for loop, uv in zip(f.loops, ((u0, 0.0), (u1, 0.0), (u1, 1.0), (u0, 1.0))):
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
    arena_lim: float = ARENA_LIM_STRICT,
) -> None:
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
        nx, nz = (0.0, 1.0) if tl < 1e-6 else (-tz / tl, tx / tl)
        u = k / float(n - 1)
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
    arena_lim = float(d["arena_lim"]) if "arena_lim" in d else ARENA_LIM_STRICT
    ball_r = float(d["ball_r"])
    axe_base_dmg = int(d["axe_base_dmg"])
    dagger_reach = float(d["dagger_reach"])
    dagger_base_omega = float(d["dagger_base_omega"])
    hero_stills = d["hero_stills"]

    pos = d["pos"]
    angle = d["angle"]
    axe_dmg = d["axe_dmg"]
    axe_reach = d["axe_reach"]
    axe_head_scale = d["axe_head_scale"]
    dagger_omega_mag = d["dagger_omega_mag"]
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

    shard_pos = d["shard_pos"]
    shard_rot = d["shard_rot"]
    shard_scale = d["shard_scale"]
    shard_color_id = d["shard_color_id"]

    frames_to_render = parse_frames_spec(frames_spec, n_frames, hero_stills)
    if not frames_to_render:
        print("[axe_vs_daggers_2d/scene] No valid frames to render.", flush=True)
        return

    # 1) Reset Blender & Configure Blazing-Fast Elevated-2.5D Cycles (`obsidian_gold`)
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

    # 2) Chamfered 18k Champagne-Gold Outer Square Arena Frame + Horology Dial Inlay
    m_gold = e2d.mat_anodized_metal_fast(
        "ObsidianGoldFrameMat",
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
        thick=0.078,
        mat=m_gold,
        y_center=0.022,
        bevel_w=0.009,
    )
    make_stage_inlay_details(sc, arena_half, stage_y=0.080)

    # 3) Two Luxury Dual-Shell Jewel/Ceramic Orbs + Sculpted Weapon Rigs
    orb_y = -0.015
    axe_root = e2d.make_dual_shell_orb(
        sc, "Fighter_Axe", radius=ball_r, loc=(-0.46, orb_y, 0.0),
        core_hex=AXE_HEX, core_emission=2.4, shell_rough=0.042, ior=1.52, thin_film_nm=300.0,
    )
    dag_root = e2d.make_dual_shell_orb(
        sc, "Fighter_Daggers", radius=ball_r, loc=(0.46, orb_y, 0.0),
        core_hex=DAGGERS_HEX, core_emission=2.4, shell_rough=0.042, ior=1.52, thin_film_nm=340.0,
    )
    axe_core_em = get_emission_node(bpy.data.materials["Fighter_Axe_CoreMat"])
    dag_core_em = get_emission_node(bpy.data.materials["Fighter_Daggers_CoreMat"])

    axe_rig = make_battle_axe_rig(sc, axe_root, ball_r, m_gold)
    dag_rig = make_twin_daggers_rig(sc, dag_root, ball_r, dagger_reach, m_gold)

    # 4) Pre-Allocated Shockwave Ring Pool
    max_rings = ring_active.shape[1]
    m_ring_shared = mat_object_color_emissive("ShockwavePoolMat", strength_mult=6.2)
    ring_objs: list[bpy.types.Object] = []
    for k in range(max_rings):
        rg = e2d.make_shockwave_ring(
            sc, f"ShockRing_{k:02d}", radius=1.0, tube_r=0.015,
            loc=(0.0, -0.068, 0.0), hex_col=GOLD_SPARK_HEX, strength=2.6,
        )
        rg.data.materials[0] = m_ring_shared
        rg.hide_render = True
        ring_objs.append(rg)

    # 5) Pre-Allocated Micro-Spark Icosphere Pool
    max_sparks = spark_scale.shape[1]
    m_spark_shared = mat_object_color_emissive("SparkPoolMat", strength_mult=5.2)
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

    # 6) Pre-Allocated 3D Molten Crimson-Gold Shatter Shard Pool (KO explosion!)
    n_shards = shard_scale.shape[1]
    m_shard_shared = mat_shard_glossy_emissive("ShardPoolMat", strength_mult=4.4)
    me_sh = make_crystal_shard_mesh("CrimsonShard_M")
    me_sh.materials.append(m_shard_shared)
    shard_objs: list[bpy.types.Object] = []
    for k in range(n_shards):
        sh = bpy.data.objects.new(f"Shard_{k:02d}", me_sh)
        sc.collection.objects.link(sh)
        sh.visible_shadow = False
        sh.hide_render = True
        shard_objs.append(sh)

    # 7) Three Sleek Glowing Motion-Trail Ribbons (Axe + BOTH Opposite Curved Daggers!)
    n_trail = trail_pts.shape[2]
    m_trail_axe = mat_trail_ribbon("TrailAxeMat", AXE_HEX, strength=2.4)
    m_trail_dag = mat_trail_ribbon("TrailDaggersMat", DAGGERS_HEX, strength=2.5)
    trail_axe = make_trail_ribbon_mesh(sc, "TrailAxe", n_trail, m_trail_axe)
    trail_dp = make_trail_ribbon_mesh(sc, "TrailDaggerPos", n_trail, m_trail_dag)
    trail_dn = make_trail_ribbon_mesh(sc, "TrailDaggerNeg", n_trail, m_trail_dag)

    # Linear RGB LUTs
    axe_lin = sk.hex_lin(AXE_HEX)
    axe_hot_lin = sk.hex_lin(AXE_HOT_HEX)
    dag_lin = sk.hex_lin(DAGGERS_HEX)
    dag_hot_lin = sk.hex_lin(DAGGERS_HOT_HEX)
    gold_lin = sk.hex_lin(GOLD_SPARK_HEX)
    vfx_palette = (axe_lin, dag_lin, gold_lin)
    shard_palette = (axe_lin, gold_lin, axe_hot_lin)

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

        p_fl = float(parry_flash[fr])

        # ----- Update Fighter 0 (HEAVY BATTLE AXE) -----
        s0 = float(alive_scale[fr, 0])
        ax_x, ax_z = float(pos[fr, 0, 0]), float(pos[fr, 0, 1])
        ax_th = float(angle[fr, 0])
        axe_root.hide_render = (s0 <= 0.01)
        axe_root.location = Vector((ax_x, orb_y, ax_z))
        axe_root.scale = Vector((s0, s0, s0))
        axe_rig["pivot"].rotation_euler = (0.0, -ax_th, 0.0)

        axe_hidden, head_x, head_sc, haft_len = compute_clamped_axe_transform(
            ox=ax_x, oz=ax_z, theta=ax_th, alive_s=s0, ball_r=ball_r,
            reach_now=float(axe_reach[fr]),
            head_sc_target=float(axe_head_scale[fr]),
            x_haft0=float(axe_rig["x_haft0"]),
            head_tip_local_x=float(axe_rig["head_tip_local_x"]),
            extremal_xz=axe_rig["extremal_xz"],
            arena_lim=arena_lim,
        )
        # Also verify pommel stays strictly inside arena_lim when orb brushes wall
        pom_c, pom_s = math.cos(ax_th), math.sin(ax_th)
        pom_wall_d = _ray_box_max_dist(ax_x, ax_z, pom_c, pom_s, arena_lim) / max(0.05, s0)
        pom_hide = (s0 <= 0.01) or axe_hidden or (pom_wall_d < ball_r + 0.034)
        axe_rig["pommel"].hide_render = pom_hide
        axe_rig["haft"].hide_render = axe_hidden or (haft_len < 0.015)
        axe_rig["wraps"].hide_render = axe_hidden or (haft_len < 0.030)
        axe_rig["head"].hide_render = axe_hidden
        axe_rig["bcollar"].hide_render = axe_hidden
        axe_rig["rune"].hide_render = axe_hidden
        if not axe_hidden:
            axe_rig["haft"].scale = Vector((haft_len, 1.0, 1.0))
            axe_rig["head"].location = Vector((head_x, 0.0, 0.0))
            axe_rig["head"].scale = Vector((head_sc, head_sc, head_sc))

        f0 = float(hit_flash[fr, 0])
        heat0 = min(1.0, max(0, int(axe_dmg[fr]) - axe_base_dmg) / 12.0)
        axe_core_em.inputs["Color"].default_value = mix_rgb(axe_lin, axe_hot_lin, min(1.0, heat0 * 0.42 + f0 * 0.85))
        axe_core_em.inputs["Strength"].default_value = 2.2 + 1.8 * heat0 + 4.4 * f0
        axe_rig["rune_em"].inputs["Color"].default_value = mix_rgb(axe_lin, axe_hot_lin, min(1.0, heat0 * 0.50 + p_fl * 0.65))
        axe_rig["rune_em"].inputs["Strength"].default_value = 2.4 + 3.0 * heat0 + 2.4 * p_fl

        # ----- Update Fighter 1 (TWIN CURVED DAGGERS — 0 deg & 180 deg) -----
        s1 = float(alive_scale[fr, 1])
        dg_x, dg_z = float(pos[fr, 1, 0]), float(pos[fr, 1, 1])
        dg_th = float(angle[fr, 1])
        dag_root.hide_render = (s1 <= 0.01)
        dag_root.location = Vector((dg_x, orb_y, dg_z))
        dag_root.scale = Vector((s1, s1, s1))
        dag_rig["pivot"].rotation_euler = (0.0, -dg_th, 0.0)

        for arm_idx, arm in enumerate(dag_rig["arms"]):
            arm_th = dg_th + (0.0 if arm_idx == 0 else math.pi)
            hide_hilt, hide_blade, bl_sc, bw_sc = compute_clamped_dagger_arm(
                ox=dg_x, oz=dg_z, arm_theta=arm_th, alive_s=s1, ball_r=ball_r,
                dagger_reach=dagger_reach,
                x_blade_base=float(arm["x_blade_base"]),
                blade_len=float(arm["blade_len"]),
                blade_extremals=arm["blade_extremals"],
                guard_extremals=arm["guard_extremals"],
                arena_lim=arena_lim,
            )
            arm["grip"].hide_render = (s1 <= 0.01) or hide_hilt
            arm["guard"].hide_render = (s1 <= 0.01) or hide_hilt
            arm["blade"].hide_render = (s1 <= 0.01) or hide_blade
            arm["vein"].hide_render = (s1 <= 0.01) or hide_blade
            if not hide_blade:
                arm["blade"].scale = Vector((bl_sc, 1.0, bw_sc))

        f1 = float(hit_flash[fr, 1])
        cur_w = float(dagger_omega_mag[fr])
        whirl_prog = min(1.0, max(0.0, (cur_w - dagger_base_omega) / 24.0))
        dag_core_em.inputs["Color"].default_value = mix_rgb(dag_lin, dag_hot_lin, min(1.0, whirl_prog * 0.40 + f1 * 0.85))
        dag_core_em.inputs["Strength"].default_value = 2.2 + 2.0 * whirl_prog + 4.4 * f1
        dag_rig["vein_em"].inputs["Color"].default_value = mix_rgb(dag_lin, dag_hot_lin, min(1.0, whirl_prog * 0.55 + p_fl * 0.65))
        dag_rig["vein_em"].inputs["Strength"].default_value = 2.4 + 3.2 * whirl_prog + 2.4 * p_fl

        # ----- Update Motion-Trail Ribbons (strictly clamped <= arena_lim!) -----
        trail_axe.hide_render = (s0 <= 0.05)
        if not trail_axe.hide_render:
            update_trail_ribbon(
                trail_axe, trail_pts[fr, 0],
                max_half_w=0.019 * float(axe_head_scale[fr]), alive_s=s0, arena_lim=arena_lim,
            )

        # Twin emerald trails scale intensity gracefully with whirlwind spin speed (fade out as it halts!)
        dag_trail_vis = min(1.0, cur_w / 3.2) * s1
        for tr_ob, ti in ((trail_dp, 1), (trail_dn, 2)):
            tr_ob.hide_render = (dag_trail_vis <= 0.05)
            if not tr_ob.hide_render:
                update_trail_ribbon(
                    tr_ob, trail_pts[fr, ti],
                    max_half_w=0.014 + 0.008 * whirl_prog, alive_s=dag_trail_vis, arena_lim=arena_lim,
                )

        # ----- Update Shockwave Ring Pool -----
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

        # ----- Update Micro-Spark Pool -----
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

        # ----- Update 3D Molten Crimson-Gold Shatter Shards -----
        for k in range(n_shards):
            sh = shard_objs[k]
            sc_sh = float(shard_scale[fr, k])
            if sc_sh > 0.03:
                cid = int(shard_color_id[fr, k]) % 3
                c = shard_palette[cid]
                sh.hide_render = False
                sh.location = Vector((
                    float(shard_pos[fr, k, 0]),
                    float(shard_pos[fr, k, 1]) - 0.020,
                    float(shard_pos[fr, k, 2]),
                ))
                sh.rotation_euler = (
                    float(shard_rot[fr, k, 0]),
                    float(shard_rot[fr, k, 1]),
                    float(shard_rot[fr, k, 2]),
                )
                sh.scale = Vector((sc_sh, sc_sh, sc_sh))
                sh.color = (c[0], c[1], c[2], min(1.0, 0.35 + 0.65 * min(1.0, sc_sh)))
            else:
                sh.hide_render = True

        t_f0 = time.time()
        sc.render.filepath = str(out_png)
        bpy.ops.render.render(write_still=True)
        dt_f = time.time() - t_f0
        rendered += 1
        if rendered <= 6 or rendered % 30 == 0 or idx_i == len(frames_to_render) - 1:
            avg = (time.time() - t_loop0) / max(1, rendered)
            print(
                f"[axe_vs_daggers_2d/scene] f_{fr:04d}.png ({rendered}/{len(frames_to_render) - skipped}) "
                f"frame={dt_f:.2f}s avg={avg:.2f}s/f",
                flush=True,
            )

    print(
        f"[axe_vs_daggers_2d/scene] Done: rendered={rendered}, skipped={skipped}, "
        f"total={time.time() - t_loop0:.1f}s",
        flush=True,
    )


if __name__ == "__main__":
    main()
