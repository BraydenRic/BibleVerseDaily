r"""Fast Elevated-2.5D Cycles Scene Builder & Frame Renderer for `laser_2d`.

Theme: `obsidian_gold` (Honed Obsidian + 18k Champagne Gold + Faceted Crystal Prisms + Ruby Core)
Performance: ZERO ShaderNodeBevel, ZERO VolumeScatter, ZERO SSS, <= 64 luminous beam cylinders ->
             renders at ~0.9-1.1 s/frame @ 40 spp (1080x1920 Cycles OptiX + OIDN GPU).

CLI:
    blender.exe -b --factory-startup --python-exit-code 1 -P scene.py -- \
        <sim.npz> <out_dir> <mode:still|rough|final> <frame_spec> [samples]

Note: Resumable loop skipping existing non-empty PNGs (`f_0000.png` .. `f_2099.png`).
"""
from __future__ import annotations

import math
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

GOLD_HEX = "#DFBA6E"
GOLD_EDGE_HEX = "#F6E4BE"
GOLD_HOT_HEX = "#FFF2C8"
RUBY_HEX = "#FF2A54"
RUBY_HOT_HEX = "#FF8CA4"
OBSIDIAN_TRIM_HEX = "#161B26"
OBSIDIAN_EDGE_HEX = "#3A445C"


# ---------------------------------------------------------------------------
# CLI Argument & Frame-List Parsing
# ---------------------------------------------------------------------------

def parse_frames_spec(spec: str, n_frames: int, hero_stills: np.ndarray) -> list[int]:
    """Parse `0-2099`, `0,144,1800`, `hero`, or mixed `0-10,912,1800` into sorted unique indices."""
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
# Fast Shared Materials & Utility Helpers (ZERO ShaderNodeBevel, ZERO SSS)
# ---------------------------------------------------------------------------

def mat_object_color_emissive(name: str, strength_mult: float = 12.0) -> bpy.types.Material:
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


def get_emission_node(mat: bpy.types.Material) -> bpy.types.ShaderNodeEmission:
    for node in mat.node_tree.nodes:
        if node.type == "EMISSION":
            return node
    raise RuntimeError(f"Material {mat.name!r} has no Emission node")


def _shade_auto_smooth(ob: bpy.types.Object, angle_deg: float = 32.0) -> None:
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    try:
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angle_deg), keep_sharp_edges=True)
    except Exception:
        pass
    ob.select_set(False)


def _lin_to_hex(lin_rgb: tuple[float, float, float]) -> str:
    vals = []
    for c in lin_rgb:
        c = max(0.0, min(1.0, float(c)))
        s = 12.92 * c if c <= 0.0031308 else 1.055 * (c ** (1.0 / 2.4)) - 0.055
        vals.append(int(round(max(0.0, min(1.0, s)) * 255.0)))
    return "#{:02X}{:02X}{:02X}".format(*vals)


def _mix_rgba(
    c0: tuple[float, float, float], c1: tuple[float, float, float], fac: float
) -> tuple[float, float, float, float]:
    f = max(0.0, min(1.0, float(fac)))
    return (
        c0[0] + (c1[0] - c0[0]) * f,
        c0[1] + (c1[1] - c0[1]) * f,
        c0[2] + (c1[2] - c0[2]) * f,
        1.0,
    )


# ---------------------------------------------------------------------------
# Architectural Optical Bench Inlay, Emitter, Prisms, Core & Shatter Shards
# ---------------------------------------------------------------------------

def make_optical_stage_inlay(
    sc: bpy.types.Scene,
    arena_half: float,
    shield_r: float,
    prism_pos: np.ndarray,
    stage_y: float = 0.080,
) -> bpy.types.Object:
    """Delicate dark-champagne recessed optical bench hairlines on the obsidian backplate."""
    mat = e2d.mat_anodized_metal_fast(
        "OpticalInlayMat", "#4D3F26", "#9E844E",
        r_range=(0.24, 0.34), anisotropy=0.55, gabor_scale=130.0, bump_s=0.006,
    )
    bm = bmesh.new()
    y0 = stage_y - 0.0028
    hy = 0.0026

    def add_ring(r_in: float, r_out: float, segs: int = 72) -> None:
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

    def add_bar(p0: tuple[float, float], p1: tuple[float, float], half_w: float) -> None:
        dx, dz = p1[0] - p0[0], p1[1] - p0[1]
        ln = math.hypot(dx, dz)
        if ln < 1e-5:
            return
        nx, nz = -dz / ln * half_w, dx / ln * half_w
        v0 = bm.verts.new((p0[0] - nx, y0 - hy, p0[1] - nz))
        v1 = bm.verts.new((p0[0] + nx, y0 - hy, p0[1] + nz))
        v2 = bm.verts.new((p1[0] + nx, y0 - hy, p1[1] + nz))
        v3 = bm.verts.new((p1[0] - nx, y0 - hy, p1[1] - nz))
        v4 = bm.verts.new((p0[0] - nx, y0 + hy, p0[1] - nz))
        v5 = bm.verts.new((p0[0] + nx, y0 + hy, p0[1] + nz))
        v6 = bm.verts.new((p1[0] + nx, y0 + hy, p1[1] + nz))
        v7 = bm.verts.new((p1[0] - nx, y0 + hy, p1[1] - nz))
        bm.faces.new((v0, v1, v2, v3))
        bm.faces.new((v7, v6, v5, v4))
        bm.faces.new((v0, v3, v7, v4))
        bm.faces.new((v1, v5, v6, v2))
        bm.faces.new((v0, v4, v5, v1))
        bm.faces.new((v3, v2, v6, v7))

    # 1) Concentric target core & hexagonal constellation reference circles
    add_ring(shield_r - 0.004, shield_r + 0.004, segs=72)
    add_ring(0.555, 0.563, segs=96)

    # 2) Subtle hairline hexagon connecting the 6 crystal prism pedestals
    hex_order = [3, 1, 4, 5, 2, 0]
    for i in range(6):
        pa = prism_pos[hex_order[i]]
        pb = prism_pos[hex_order[(i + 1) % 6]]
        add_bar((float(pa[0]), float(pa[1])), (float(pb[0]), float(pb[1])), half_w=0.0028)

    # 3) Cardinal precision calibration ticks along inner reflective chamber perimeter
    t_in, t_out = arena_half - 0.11, arena_half - 0.028
    add_bar((0.0, t_in), (0.0, t_out), 0.0038)
    add_bar((0.0, -t_in), (0.0, -t_out), 0.0038)
    add_bar((t_in, 0.0), (t_out, 0.0), 0.0038)
    add_bar((-t_in, 0.0), (-t_out, 0.0), 0.0038)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("OpticalInlay_M")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("OpticalInlay", me)
    sc.collection.objects.link(ob)
    ob.data.materials.append(mat)
    ob.visible_shadow = False
    return ob


def make_emitter_assembly(
    sc: bpy.types.Scene,
    pos_xz: tuple[float, float],
    angle_rad: float,
    m_gold: bpy.types.Material,
) -> dict[str, object]:
    """Sleek brushed-gold optical laser emitter prism mounted flush on the bottom-left wall."""
    root = bpy.data.objects.new("EmitterRoot", None)
    root.location = Vector((pos_xz[0], 0.002, pos_xz[1]))
    root.rotation_euler = (0.0, -angle_rad, 0.0)
    sc.collection.objects.link(root)

    # 1) Chamfered brushed-gold housing nozzle extending cleanly into chamber along +X
    bm = bmesh.new()
    stations = [
        (-0.042, 0.036, 0.044),
        (-0.008, 0.036, 0.044),
        (+0.022, 0.028, 0.034),
        (+0.046, 0.018, 0.024),
    ]
    rings = []
    for xx, hy, hz in stations:
        rings.append((
            bm.verts.new((xx, -hy, -hz)),
            bm.verts.new((xx, -hy, +hz)),
            bm.verts.new((xx, +hy, +hz)),
            bm.verts.new((xx, +hy, -hz)),
        ))
    for k in range(len(rings) - 1):
        a, b = rings[k], rings[k + 1]
        for j in range(4):
            jn = (j + 1) % 4
            bm.faces.new((a[j], a[jn], b[jn], b[j]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    sharp = [e for e in bm.edges if e.calc_face_angle(0.0) > math.radians(30.0)]
    if sharp:
        bmesh.ops.bevel(bm, geom=sharp, offset=0.0035, segments=2, profile=0.58, affect="EDGES", clamp_overlap=True)
    me_h = bpy.data.meshes.new("EmitterHousing_M")
    bm.to_mesh(me_h)
    bm.free()
    housing = bpy.data.objects.new("EmitterHousing", me_h)
    sc.collection.objects.link(housing)
    housing.data.materials.append(m_gold)
    housing.parent = root
    _shade_auto_smooth(housing, angle_deg=30.0)

    # 2) Luminous golden-white optical emitter crystal aperture
    m_em = sk.mat_emissive_filament("EmitterApertureMat", sk.hex_lin(GOLD_HOT_HEX), strength=3.5)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.016)
    for v in bm.verts:
        v.co.x = v.co.x * 0.9 + 0.044
        v.co.y *= 1.15
        v.co.z *= 1.15
    me_a = bpy.data.meshes.new("EmitterAperture_M")
    bm.to_mesh(me_a)
    bm.free()
    me_a.polygons.foreach_set("use_smooth", [True] * len(me_a.polygons))
    aperture = bpy.data.objects.new("EmitterAperture", me_a)
    sc.collection.objects.link(aperture)
    aperture.data.materials.append(m_em)
    aperture.parent = root
    aperture.visible_shadow = False

    return {"root": root, "aperture_em": get_emission_node(m_em)}


def make_faceted_triangular_prism(
    sc: bpy.types.Scene,
    idx: int,
    pos_xz: tuple[float, float],
    rot_rad: float,
    radius: float,
    lin_rgb: tuple[float, float, float],
    m_gold: bpy.types.Material,
) -> dict[str, object]:
    """Build a 3-layer museum-grade faceted triangular crystal beam-splitter prism:
      1) Machined chamfered brushed-gold triangular mounting pedestal on the obsidian stage
      2) Faceted jewel-cut triangular optical glass prism body (fast shadow-ray bypass!)
      3) Inner faceted luminous crystal core that ignites radiantly when beams split!
    """
    root = bpy.data.objects.new(f"Prism_{idx:02d}", None)
    root.location = Vector((pos_xz[0], 0.0, pos_xz[1]))
    root.rotation_euler = (0.0, -rot_rad, 0.0)
    sc.collection.objects.link(root)

    def build_tri_prism_mesh(name: str, r_outer: float, y_front: float, y_back: float, crown_inset: float, bevel_w: float) -> bpy.types.Mesh:
        bm = bmesh.new()
        angs = [0.0, 2.0 * math.pi / 3.0, 4.0 * math.pi / 3.0]
        # Back ring (at y_back), Mid shoulder (at y_front + 0.014), Front crown table (at y_front, inset for jewel facets!)
        r_mid = r_outer
        r_top = r_outer * (1.0 - crown_inset)
        y_mid = y_front + 0.016
        back_v = [bm.verts.new((r_mid * math.cos(a), y_back, r_mid * math.sin(a))) for a in angs]
        mid_v = [bm.verts.new((r_mid * math.cos(a), y_mid, r_mid * math.sin(a))) for a in angs]
        top_v = [bm.verts.new((r_top * math.cos(a), y_front, r_top * math.sin(a))) for a in angs]

        for k in range(3):
            kn = (k + 1) % 3
            bm.faces.new((back_v[k], back_v[kn], mid_v[kn], mid_v[k]))
            bm.faces.new((mid_v[k], mid_v[kn], top_v[kn], top_v[k]))
        bm.faces.new(list(reversed(back_v)))
        bm.faces.new(top_v)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        if bevel_w > 0.0:
            sharp = [e for e in bm.edges if e.calc_face_angle(0.0) > math.radians(24.0)]
            if sharp:
                bmesh.ops.bevel(
                    bm, geom=sharp, offset=bevel_w, segments=2,
                    profile=0.58, affect="EDGES", clamp_overlap=True,
                )
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        return me

    # 1) Brushed-gold recessed triangular pedestal bezel (seats flush onto stage at y=0.078!)
    me_base = build_tri_prism_mesh(
        f"PrismBase_{idx:02d}_M", r_outer=radius * 1.15,
        y_front=0.036, y_back=0.078, crown_inset=0.08, bevel_w=0.0045,
    )
    base_ob = bpy.data.objects.new(f"PrismBase_{idx:02d}", me_base)
    sc.collection.objects.link(base_ob)
    base_ob.data.materials.append(m_gold)
    base_ob.parent = root
    _shade_auto_smooth(base_ob, angle_deg=28.0)

    # 2) Jewel-cut optical crystal triangular shell
    hex_tint = _lin_to_hex(lin_rgb)
    m_glass = e2d.mat_jewel_glass_shell(
        f"PrismGlass_{idx:02d}", tint_hex=hex_tint, roughness=0.022, ior=1.56, thin_film_nm=340.0
    )
    me_body = build_tri_prism_mesh(
        f"PrismCrystal_{idx:02d}_M", r_outer=radius,
        y_front=-0.032, y_back=0.044, crown_inset=0.22, bevel_w=0.0040,
    )
    body_ob = bpy.data.objects.new(f"PrismCrystal_{idx:02d}", me_body)
    sc.collection.objects.link(body_ob)
    body_ob.data.materials.append(m_glass)
    body_ob.parent = root
    _shade_auto_smooth(body_ob, angle_deg=22.0)

    # 3) Inner faceted emissive optical core (dormant subtle glint -> blazing split flash!)
    m_core = sk.mat_emissive_filament(f"PrismCore_{idx:02d}_Mat", lin_rgb, strength=0.35)
    me_core = build_tri_prism_mesh(
        f"PrismCore_{idx:02d}_M", r_outer=radius * 0.44,
        y_front=-0.012, y_back=0.024, crown_inset=0.28, bevel_w=0.0015,
    )
    core_ob = bpy.data.objects.new(f"PrismCore_{idx:02d}", me_core)
    sc.collection.objects.link(core_ob)
    core_ob.data.materials.append(m_core)
    core_ob.parent = root
    core_ob.visible_shadow = False

    return {
        "root": root,
        "core_em": get_emission_node(m_core),
        "base_rgb": lin_rgb,
    }


def make_central_core_rig(
    sc: bpy.types.Scene,
    core_r: float,
    shield_r: float,
    m_gold: bpy.types.Material,
) -> dict[str, object]:
    """Build the faceted Obsidian-and-Ruby Central Target Core + Glowing Energy Shield + Crack Veins."""
    root = bpy.data.objects.new("CoreRoot", None)
    root.location = Vector((0.0, 0.0, 0.0))
    sc.collection.objects.link(root)

    # 1) Outer machined brushed-gold circular gimbal collar
    collar = e2d.make_chamfered_c_ring(
        sc, "CoreGoldCollar",
        r_in=core_r * 0.87, r_out=core_r * 1.02, thick=0.058,
        gap_deg=0.0, mat=m_gold, y_center=0.022, segs=64, bevel_w=0.006,
    )
    collar.parent = root

    # 2) Dark honed obsidian 12-faceted architectural bezel framing the ruby heart
    m_obs = e2d.mat_anodized_metal_fast(
        "CoreObsidianMat", OBSIDIAN_TRIM_HEX, OBSIDIAN_EDGE_HEX,
        r_range=(0.14, 0.22), anisotropy=0.45, gabor_scale=110.0, bump_s=0.010,
    )
    obs_ring = e2d.make_chamfered_c_ring(
        sc, "CoreObsidianRing",
        r_in=core_r * 0.68, r_out=core_r * 0.90, thick=0.066,
        gap_deg=0.0, mat=m_obs, y_center=0.014, segs=12, bevel_w=0.0045,
    )
    obs_ring.parent = root

    # 3) Faceted 12-sided Jewel-Cut Ruby Outer Crystal Shell
    m_ruby_glass = e2d.mat_jewel_glass_shell(
        "CoreRubyShellMat", tint_hex=RUBY_HEX, roughness=0.020, ior=1.76, thin_film_nm=290.0
    )
    bm = bmesh.new()
    segs = 12
    r_girdle = core_r * 0.72
    r_table = core_r * 0.44
    y_back = 0.044
    y_girdle = 0.002
    y_table = -0.044
    v_back = [bm.verts.new((r_girdle * 0.86 * math.cos(2 * math.pi * i / segs), y_back, r_girdle * 0.86 * math.sin(2 * math.pi * i / segs))) for i in range(segs)]
    v_gird = [bm.verts.new((r_girdle * math.cos(2 * math.pi * i / segs), y_girdle, r_girdle * math.sin(2 * math.pi * i / segs))) for i in range(segs)]
    v_tabl = [bm.verts.new((r_table * math.cos(2 * math.pi * (i + 0.5) / segs), y_table, r_table * math.sin(2 * math.pi * (i + 0.5) / segs))) for i in range(segs)]
    for i in range(segs):
        inext = (i + 1) % segs
        bm.faces.new((v_back[i], v_back[inext], v_gird[inext], v_gird[i]))
        # Crisp alternating triangular brilliant-cut crown facets!
        bm.faces.new((v_gird[i], v_gird[inext], v_tabl[i]))
        bm.faces.new((v_gird[inext], v_tabl[inext], v_tabl[i]))
    bm.faces.new(list(reversed(v_back)))
    bm.faces.new(v_tabl)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me_rg = bpy.data.meshes.new("CoreRubyGem_M")
    bm.to_mesh(me_rg)
    bm.free()
    ruby_gem = bpy.data.objects.new("CoreRubyGem", me_rg)
    sc.collection.objects.link(ruby_gem)
    ruby_gem.data.materials.append(m_ruby_glass)
    ruby_gem.parent = root
    _shade_auto_smooth(ruby_gem, angle_deg=18.0)

    # 4) Inner Radiant Ruby Heart Filament (pulses hotter as integrity drops!)
    m_heart = sk.mat_emissive_filament("CoreRubyHeartMat", sk.hex_lin(RUBY_HEX), strength=3.0)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=core_r * 0.38)
    me_ht = bpy.data.meshes.new("CoreRubyHeart_M")
    bm.to_mesh(me_ht)
    bm.free()
    heart_ob = bpy.data.objects.new("CoreRubyHeart", me_ht)
    sc.collection.objects.link(heart_ob)
    heart_ob.data.materials.append(m_heart)
    heart_ob.parent = root
    heart_ob.location = Vector((0.0, 0.002, 0.0))
    heart_ob.visible_shadow = False

    # 5) 6 Glowing Fracture Seam Lines across the core face (brighten as core drops 75% -> 0%!)
    m_crack = sk.mat_emissive_filament("CoreCrackMat", sk.hex_lin(GOLD_HOT_HEX), strength=0.0)
    bm = bmesh.new()
    for k in range(6):
        ang = math.radians(k * 60.0 + 18.0)
        ca, sa = math.cos(ang), math.sin(ang)
        nx, nz = -sa * 0.0042, ca * 0.0042
        r0, r1 = core_r * 0.14, core_r * 0.94
        y_f, y_b = -0.048, -0.036
        p0 = (r0 * ca, r0 * sa)
        p1 = (r1 * ca, r1 * sa)
        v0 = bm.verts.new((p0[0] - nx, y_f, p0[1] - nz))
        v1 = bm.verts.new((p0[0] + nx, y_f, p0[1] + nz))
        v2 = bm.verts.new((p1[0] + nx, y_f, p1[1] + nz))
        v3 = bm.verts.new((p1[0] - nx, y_f, p1[1] - nz))
        v4 = bm.verts.new((p0[0] - nx, y_b, p0[1] - nz))
        v5 = bm.verts.new((p0[0] + nx, y_b, p0[1] + nz))
        v6 = bm.verts.new((p1[0] + nx, y_b, p1[1] + nz))
        v7 = bm.verts.new((p1[0] - nx, y_b, p1[1] - nz))
        bm.faces.new((v0, v1, v2, v3))
        bm.faces.new((v7, v6, v5, v4))
        bm.faces.new((v0, v3, v7, v4))
        bm.faces.new((v1, v5, v6, v2))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me_cr = bpy.data.meshes.new("CoreCracks_M")
    bm.to_mesh(me_cr)
    bm.free()
    cracks_ob = bpy.data.objects.new("CoreCracks", me_cr)
    sc.collection.objects.link(cracks_ob)
    cracks_ob.data.materials.append(m_crack)
    cracks_ob.parent = root
    cracks_ob.visible_shadow = False

    # 6) Concentric Glowing Energy Shield Ring around the core (independent of core jitter)
    shield_ob = e2d.make_shockwave_ring(
        sc, "CoreShieldRing",
        radius=shield_r, tube_r=0.0072,
        loc=(0.0, -0.028, 0.0), hex_col=RUBY_HEX, strength=2.6,
    )
    shield_em = get_emission_node(shield_ob.data.materials[0])

    return {
        "root": root,
        "parts": [collar, obs_ring, ruby_gem, heart_ob, cracks_ob],
        "cracks_ob": cracks_ob,
        "heart_em": get_emission_node(m_heart),
        "crack_em": get_emission_node(m_crack),
        "shield_ob": shield_ob,
        "shield_em": shield_em,
    }


def make_shatter_shards(
    sc: bpy.types.Scene,
    n_shards: int,
    shard_is_gold: np.ndarray,
    m_gold: bpy.types.Material,
) -> list[bpy.types.Object]:
    """Pre-allocate 18 unique faceted 3D Ruby Crystal & Brushed-Gold Shatter Shards."""
    # Glossy luminous cut-ruby ceramic-gem material (crisp mineral facets, zero Cycles glass noise!)
    m_ruby_shard = e2d.mat_ceramic(
        "RubyShardMat", RUBY_HEX, r_range=(0.04, 0.08), coat=0.98, emission_strength=0.95
    )
    rng = np.random.default_rng(42088)
    objs: list[bpy.types.Object] = []

    for k in range(n_shards):
        is_gold = bool(shard_is_gold[k])
        bm = bmesh.new()
        # Sharp 3D crystal wedge / faceted mineral shard (radius ~ 0.032 - 0.062 m)
        n_v = 4 if is_gold else 5
        rad_base = float(rng.uniform(0.034, 0.058))
        thick = float(rng.uniform(0.016, 0.028))
        elong = float(rng.uniform(1.15, 1.85))
        ring = []
        for i in range(n_v):
            a = (2.0 * math.pi * i / n_v) + float(rng.uniform(-0.28, 0.28))
            rr = rad_base * float(rng.uniform(0.72, 1.15))
            ring.append(bm.verts.new((rr * math.cos(a) * elong, 0.0, rr * math.sin(a))))
        v_top = bm.verts.new((float(rng.uniform(-0.01, 0.01)), -thick, float(rng.uniform(-0.01, 0.01))))
        v_bot = bm.verts.new((float(rng.uniform(-0.01, 0.01)), +thick, float(rng.uniform(-0.01, 0.01))))
        for i in range(n_v):
            inext = (i + 1) % n_v
            bm.faces.new((ring[i], ring[inext], v_top))
            bm.faces.new((ring[inext], ring[i], v_bot))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new(f"CoreShard_{k:02d}_M")
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new(f"CoreShard_{k:02d}", me)
        sc.collection.objects.link(ob)
        ob.data.materials.append(m_gold if is_gold else m_ruby_shard)
        ob.hide_render = True
        objs.append(ob)
    return objs


def make_unit_beam_mesh(name: str, mat: bpy.types.Material, segs: int = 8) -> bpy.types.Mesh:
    """Shared ultra-low-poly unit cylinder along local +X (x in [0, 1], radius 1 in YZ)."""
    bm = bmesh.new()
    r0_v, r1_v = [], []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        cy, cz = math.cos(a), math.sin(a)
        r0_v.append(bm.verts.new((0.0, cy, cz)))
        r1_v.append(bm.verts.new((1.0, cy, cz)))
    for i in range(segs):
        inext = (i + 1) % segs
        bm.faces.new((r0_v[i], r0_v[inext], r1_v[inext], r1_v[i]))
    bm.faces.new(list(reversed(r0_v)))
    bm.faces.new(r1_v)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.materials.append(mat)
    return me


# ---------------------------------------------------------------------------
# Main Scene Construction & Resumable Per-Frame Render Loop
# ---------------------------------------------------------------------------

def main() -> None:
    if "--" not in sys.argv:
        raise SystemExit("Usage: blender -b -P scene.py -- <sim.npz> <out_dir> <mode> <frame_spec> [samples]")
    argv = sys.argv[sys.argv.index("--") + 1:]
    if len(argv) < 4:
        raise SystemExit("Expected: <sim.npz> <out_dir> <mode:still|rough|final> <frame_spec> [samples]")

    sim_path = Path(argv[0])
    out_dir = Path(argv[1])
    mode = argv[2].strip().lower()
    frames_spec = argv[3].strip()
    spp = int(argv[4]) if len(argv) > 4 and argv[4].strip() else None

    out_dir.mkdir(parents=True, exist_ok=True)
    d = np.load(str(sim_path))

    fps = int(d["fps"])
    n_frames = int(d["n_frames"])
    arena_half = float(d["arena_half"])
    ray_lim = float(d["ray_lim"])
    core_radius = float(d["core_radius"])
    shield_radius = float(d["shield_radius"])
    prism_radius = float(d["prism_radius"])
    emitter_pos = d["emitter_pos"]
    emitter_angle = float(d["emitter_angle"])
    emitter_glow = d["emitter_glow"]
    prism_pos = d["prism_pos"]
    prism_rot = d["prism_rot"]
    prism_color = d["prism_color"]
    prism_active = d["prism_active"]

    core_hp = d["core_hp"]
    core_flash = d["core_flash"]
    core_jitter = d["core_jitter"]
    core_rot = d["core_rot"]
    core_shattered = d["core_shattered"]
    t_mandala_start = float(d["t_mandala_start"])
    hero_stills = d["hero_stills"]

    seg_active = d["seg_active"]
    seg_p0 = d["seg_p0"]
    seg_p1 = d["seg_p1"]
    seg_color = d["seg_color"]
    seg_strength = d["seg_strength"]
    seg_radius = d["seg_radius"]

    tip_active = d["tip_active"]
    tip_pos = d["tip_pos"]
    tip_color = d["tip_color"]
    tip_strength = d["tip_strength"]
    tip_radius = d["tip_radius"]

    shard_pos = d["shard_pos"]
    shard_rot = d["shard_rot"]
    shard_scale = d["shard_scale"]
    shard_is_gold = d["shard_is_gold"]

    ring_active = d["ring_active"]
    ring_pos = d["ring_pos"]
    ring_radius = d["ring_radius"]
    ring_strength = d["ring_strength"]
    ring_color = d["ring_color"]

    spark_pos = d["spark_pos"]
    spark_scale = d["spark_scale"]
    spark_color = d["spark_color"]
    cam_shake = d["cam_shake"]

    frames_to_render = parse_frames_spec(frames_spec, n_frames, hero_stills)
    if not frames_to_render:
        print("[laser_2d/scene] No valid frames to render.", flush=True)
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

    # 2) Brushed-Gold Chamfered Optical Chamber + Mirror-Polished Inner Bezel + Stage Inlay
    m_gold = e2d.mat_anodized_metal_fast(
        "ChamberGoldMat",
        spec.metal_base_hex,
        spec.metal_edge_hex,
        r_range=spec.metal_rough,
        anisotropy=0.68,
        gabor_scale=110.0,
        bump_s=0.014,
        radial=False,
    )
    m_gold_mirror = e2d.mat_anodized_metal_fast(
        "ChamberMirrorGoldMat",
        "#F0CF82",
        "#FFF6DD",
        r_range=(0.03, 0.06),
        anisotropy=0.35,
        gabor_scale=160.0,
        bump_s=0.003,
        radial=False,
    )
    e2d.make_chamfered_frame(
        sc, "ChamberOuterFrame",
        width=arena_half * 2.0,
        height=arena_half * 2.0,
        border=0.068,
        thick=0.082,
        mat=m_gold,
        y_center=0.020,
        bevel_w=0.010,
    )
    # Razor-crisp reflective mirror trim lining [-0.90, +0.90] -> [-0.92, +0.92]
    e2d.make_chamfered_frame(
        sc, "ChamberMirrorLiner",
        width=ray_lim * 2.0,
        height=ray_lim * 2.0,
        border=max(0.018, arena_half - ray_lim),
        thick=0.064,
        mat=m_gold_mirror,
        y_center=0.018,
        bevel_w=0.0035,
    )
    make_optical_stage_inlay(sc, arena_half, shield_radius, prism_pos, stage_y=0.080)

    # 3) Emitter Prism Housing on Bottom-Left Reflective Wall
    emitter_rig = make_emitter_assembly(
        sc, (float(emitter_pos[0]), float(emitter_pos[1])), emitter_angle, m_gold
    )

    # 4) 6 Precision-Faceted Crystal Beam-Splitter Prisms in Hexagonal Constellation
    prism_rigs: list[dict[str, object]] = []
    for pid in range(6):
        pr = make_faceted_triangular_prism(
            sc,
            idx=pid,
            pos_xz=(float(prism_pos[pid, 0]), float(prism_pos[pid, 1])),
            rot_rad=float(prism_rot[pid]),
            radius=prism_radius,
            lin_rgb=(float(prism_color[pid, 0]), float(prism_color[pid, 1]), float(prism_color[pid, 2])),
            m_gold=m_gold,
        )
        prism_rigs.append(pr)

    # 5) Central Obsidian-and-Ruby Target Core + Shield Ring + 18 Shatter Shards
    core_rig = make_central_core_rig(sc, core_radius, shield_radius, m_gold)
    shard_objs = make_shatter_shards(sc, shard_scale.shape[1], shard_is_gold, m_gold)

    # 6) Pre-Allocated Luminous Optical Laser Beam Pool (MAX_SEGS = 64)
    max_segs = seg_active.shape[1]
    beam_strength_mult = 12.0
    m_beam_shared = mat_object_color_emissive("LaserBeamPoolMat", strength_mult=beam_strength_mult)
    me_beam = make_unit_beam_mesh("LaserBeamShared_M", m_beam_shared, segs=8)
    beam_objs: list[bpy.types.Object] = []
    for k in range(max_segs):
        ob = bpy.data.objects.new(f"LaserSeg_{k:02d}", me_beam)
        sc.collection.objects.link(ob)
        ob.visible_shadow = False
        ob.hide_render = True
        beam_objs.append(ob)

    # 7) Pre-Allocated Leading Photon Tip Pool (MAX_TIPS = 28)
    max_tips = tip_active.shape[1]
    tip_strength_mult = 14.0
    m_tip_shared = mat_object_color_emissive("PhotonTipPoolMat", strength_mult=tip_strength_mult)
    bm_t = bmesh.new()
    bmesh.ops.create_icosphere(bm_t, subdivisions=2, radius=1.0)
    me_tip = bpy.data.meshes.new("PhotonTipShared_M")
    bm_t.to_mesh(me_tip)
    bm_t.free()
    me_tip.polygons.foreach_set("use_smooth", [True] * len(me_tip.polygons))
    me_tip.materials.append(m_tip_shared)
    tip_objs: list[bpy.types.Object] = []
    for k in range(max_tips):
        ob = bpy.data.objects.new(f"PhotonTip_{k:02d}", me_tip)
        sc.collection.objects.link(ob)
        ob.visible_shadow = False
        ob.hide_render = True
        tip_objs.append(ob)

    # 8) Pre-Allocated Shockwave Ring Pool (`make_shockwave_ring` + shared ObjectInfo material)
    max_rings = ring_active.shape[1]
    ring_strength_mult = 7.0
    m_ring_shared = mat_object_color_emissive("ShockwavePoolMat", strength_mult=ring_strength_mult)
    ring_objs: list[bpy.types.Object] = []
    for k in range(max_rings):
        rg = e2d.make_shockwave_ring(
            sc, f"ShockRing_{k:02d}", radius=1.0, tube_r=0.014,
            loc=(0.0, -0.056, 0.0), hex_col=GOLD_HOT_HEX, strength=3.0,
        )
        rg.data.materials[0] = m_ring_shared
        rg.hide_render = True
        ring_objs.append(rg)

    # 9) Pre-Allocated Optical Spark / Wall-Glint Pool (MAX_SPARKS = 40)
    max_sparks = spark_scale.shape[1]
    m_spark_shared = mat_object_color_emissive("SparkPoolMat", strength_mult=8.0)
    bm_sp = bmesh.new()
    bmesh.ops.create_icosphere(bm_sp, subdivisions=1, radius=0.011)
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

    # Cached linear colors for per-frame interpolation
    gold_hot_lin = sk.hex_lin(GOLD_HOT_HEX)
    gold_lin = sk.hex_lin(GOLD_HEX)
    ruby_lin = sk.hex_lin(RUBY_HEX)
    ruby_hot_lin = sk.hex_lin(RUBY_HOT_HEX)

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
        t = fr / float(fps)

        # 1) Camera subtle impact micro-shake
        cam.location = Vector((
            cam_base_loc.x + float(cam_shake[fr, 0]),
            cam_base_loc.y,
            cam_base_loc.z + float(cam_shake[fr, 1]),
        ))

        # 2) Emitter aperture glow
        emitter_rig["aperture_em"].inputs["Strength"].default_value = float(emitter_glow[fr])

        # 3) 6 Faceted Crystal Prisms glow & mandala champagne-gold shift
        mandala_blend = max(0.0, min(1.0, (t - t_mandala_start) / 0.85))
        for pid in range(6):
            act = float(prism_active[fr, pid])
            base_c = prism_rigs[pid]["base_rgb"]
            hot_f = min(1.0, max(0.0, (act - 1.0) * 0.42))
            c_mix = _mix_rgba(base_c, gold_lin, mandala_blend * 0.72)
            c_final = _mix_rgba(c_mix[:3], gold_hot_lin, hot_f)
            em_node = prism_rigs[pid]["core_em"]
            em_node.inputs["Color"].default_value = c_final
            em_node.inputs["Strength"].default_value = 0.25 + act * 3.1

        # 4) Central Obsidian-and-Ruby Core OR 18 Shatter Shards
        is_shat = (int(core_shattered[fr]) == 1)
        hp_now = float(core_hp[fr])
        dmg_frac = max(0.0, min(1.0, (100.0 - hp_now) / 100.0))
        c_fl = float(core_flash[fr])

        core_rig["root"].hide_render = is_shat
        for p_ob in core_rig["parts"]:
            p_ob.hide_render = is_shat
        core_rig["shield_ob"].hide_render = is_shat

        if not is_shat:
            core_rig["root"].location = Vector((
                float(core_jitter[fr, 0]), 0.0, float(core_jitter[fr, 1])
            ))
            core_rig["root"].rotation_euler = (0.0, float(core_rot[fr]), 0.0)

            core_rig["heart_em"].inputs["Color"].default_value = _mix_rgba(
                ruby_lin, gold_hot_lin, min(1.0, 0.25 * dmg_frac + 0.65 * c_fl)
            )
            core_rig["heart_em"].inputs["Strength"].default_value = 2.4 + 3.2 * dmg_frac + 5.8 * c_fl

            # Fracture veins appear below 78% and blaze fiercely as integrity nears 0%
            crack_u = max(0.0, (78.0 - hp_now) / 78.0)
            core_rig["cracks_ob"].hide_render = (crack_u <= 0.01)
            if crack_u > 0.01:
                core_rig["crack_em"].inputs["Color"].default_value = _mix_rgba(ruby_hot_lin, gold_hot_lin, crack_u)
                core_rig["crack_em"].inputs["Strength"].default_value = (crack_u ** 1.4) * (5.2 + 4.5 * c_fl)

            # Shield pulses subtly in scale & glows brighter under bombardment
            sh_pulse = 1.0 + 0.032 * c_fl + 0.012 * dmg_frac * math.sin(t * 18.0)
            core_rig["shield_ob"].scale = Vector((sh_pulse, 1.0, sh_pulse))
            core_rig["shield_em"].inputs["Color"].default_value = _mix_rgba(
                ruby_lin, gold_hot_lin, min(1.0, 0.45 * dmg_frac + 0.55 * c_fl)
            )
            core_rig["shield_em"].inputs["Strength"].default_value = 2.0 + 1.8 * dmg_frac + 4.8 * c_fl

        # Shatter shards
        for k, sh_ob in enumerate(shard_objs):
            sc_sh = float(shard_scale[fr, k])
            if is_shat and sc_sh > 0.02:
                sh_ob.hide_render = False
                sh_ob.location = Vector((
                    float(shard_pos[fr, k, 0]),
                    float(shard_pos[fr, k, 1]),
                    float(shard_pos[fr, k, 2]),
                ))
                sh_ob.rotation_euler = (
                    float(shard_rot[fr, k, 0]),
                    float(shard_rot[fr, k, 1]),
                    float(shard_rot[fr, k, 2]),
                )
                sh_ob.scale = Vector((sc_sh, sc_sh, sc_sh))
            else:
                sh_ob.hide_render = True

        # 5) Luminous Laser Beam Segments Pool (<= 64 active segments!)
        beam_y = -0.020
        for k in range(max_segs):
            ob = beam_objs[k]
            if int(seg_active[fr, k]) == 1 and float(seg_strength[fr, k]) > 0.08:
                x0, z0 = float(seg_p0[fr, k, 0]), float(seg_p0[fr, k, 1])
                x1, z1 = float(seg_p1[fr, k, 0]), float(seg_p1[fr, k, 1])
                dx, dz = x1 - x0, z1 - z0
                seg_len = math.hypot(dx, dz)
                if seg_len < 0.004:
                    ob.hide_render = True
                    continue
                ang = math.atan2(dz, dx)
                rad = float(seg_radius[fr, k])
                stren = float(seg_strength[fr, k])
                c = seg_color[fr, k]
                ob.hide_render = False
                ob.location = Vector((x0, beam_y, z0))
                ob.rotation_euler = (0.0, -ang, 0.0)
                ob.scale = Vector((seg_len, rad, rad))
                ob.color = (
                    float(c[0]),
                    float(c[1]),
                    float(c[2]),
                    min(1.0, stren / beam_strength_mult),
                )
            else:
                ob.hide_render = True

        # 6) Leading Photon Spearheads Pool
        tip_y = -0.026
        for k in range(max_tips):
            ob = tip_objs[k]
            if int(tip_active[fr, k]) == 1 and float(tip_strength[fr, k]) > 0.1:
                rad = float(tip_radius[fr, k])
                stren = float(tip_strength[fr, k])
                c = tip_color[fr, k]
                # Blend toward pearl-white for razor-bright photon head contrast
                ob.hide_render = False
                ob.location = Vector((float(tip_pos[fr, k, 0]), tip_y, float(tip_pos[fr, k, 1])))
                ob.scale = Vector((rad, rad, rad))
                ob.color = (
                    0.55 + 0.45 * float(c[0]),
                    0.55 + 0.45 * float(c[1]),
                    0.55 + 0.45 * float(c[2]),
                    min(1.0, stren / tip_strength_mult),
                )
            else:
                ob.hide_render = True

        # 7) Expanding Shockwave Ring Pool
        for k in range(max_rings):
            rg = ring_objs[k]
            if int(ring_active[fr, k]) == 1 and float(ring_strength[fr, k]) > 0.08:
                r = float(ring_radius[fr, k])
                c = ring_color[fr, k]
                rg.hide_render = False
                rg.location = Vector((float(ring_pos[fr, k, 0]), -0.056, float(ring_pos[fr, k, 1])))
                rg.scale = Vector((r, 1.0, r))
                rg.color = (
                    float(c[0]),
                    float(c[1]),
                    float(c[2]),
                    min(1.0, float(ring_strength[fr, k]) / ring_strength_mult),
                )
            else:
                rg.hide_render = True

        # 8) Optical Micro-Sparks & Wall-Glint Flares Pool
        for k in range(max_sparks):
            sp = spark_objs[k]
            sc_s = float(spark_scale[fr, k])
            if sc_s > 0.03:
                c = spark_color[fr, k]
                sp.hide_render = False
                sp.location = Vector((
                    float(spark_pos[fr, k, 0]),
                    float(spark_pos[fr, k, 1]) - 0.032,
                    float(spark_pos[fr, k, 2]),
                ))
                sp.scale = Vector((sc_s, sc_s, sc_s))
                sp.color = (
                    0.35 + 0.65 * float(c[0]),
                    0.35 + 0.65 * float(c[1]),
                    0.35 + 0.65 * float(c[2]),
                    min(1.0, 0.50 + 0.50 * sc_s),
                )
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
                f"[laser_2d/scene] f_{fr:04d}.png ({rendered}/{len(frames_to_render) - skipped}) "
                f"frame={dt_f:.2f}s avg={avg:.2f}s/f",
                flush=True,
            )

    print(
        f"[laser_2d/scene] Done: rendered={rendered}, skipped={skipped}, "
        f"total={time.time() - t_loop0:.1f}s",
        flush=True,
    )


if __name__ == "__main__":
    main()
