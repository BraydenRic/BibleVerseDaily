"""Blazing-fast Elevated-2.5D Blender 4.5.5 LTS Cycles scene for `survive_2d`.

"100 marbles enter — only 1 survives" (36.00s @ 60fps = 2,160 frames, `midnight_jewel` theme).

CLI:
    blender.exe -b --factory-startup --python-exit-code 1 -P scene.py -- \
        <sim.npz> <out_dir> <mode:still|rough|final> <frames:0-N|csv|hero> [spp]

Architecture & Performance (< 0.9 s/frame @ 1080x1920, 40 spp OIDN GPU, persistent data):
  - `elevated_2d_kit.py` (`midnight_jewel`, `arena_shape="circle"`, `arena_radius=1.03`,
    `cam_lens=95.0, cam_dist=12.0, shift_y=0.030`): deep midnight-sapphire matte stage +
    recessed architectural circular shadow groove (stays fixed at r=1.03 so the Act 2 ring
    shrink from 1.02 -> 0.72 reads dramatically against the floor groove!).
  - FAST 100-BALL INSTANCING: 100 glossy tactile ceramic/jewel marble objects sharing ONE
    single smooth icosphere mesh data-block + ONE shared `ShaderNodeObjectInfo -> Color`
    ceramic material (with Fresnel jewel rim glow via `ObjectInfo.Alpha` and subtle glaze
    variation via `ObjectInfo.Random`) -> ZERO geometry rebuilds across all 2,160 frames!
  - 2 chamfered brushed-platinum half-arcs (154° each) + 2 precision-inset gate-shutter arcs
    (26° each) parented to `RingRoot`: smoothly scale `1.02 -> 0.72` during shrink, glide open
    at 1.50s, and snap shut cleanly for Final 5!
  - Central brushed-platinum laser emitter hub rising smoothly for Final 5 + gleaming
    crimson-rose rotating laser beam (white-hot filament core + Fresnel crimson energy sheath +
    rim contact hotspot — ZERO VolumeScatter!).
  - Warm champagne-gold + tribe victory halo + pre-allocated instanced shockwave pool (10) and
    micro-spark droplet pool (72) using `ShaderNodeObjectInfo` -> ZERO per-frame BVH rebuilds!
  - Strictly ZERO `ShaderNodeBevel`, ZERO `VolumeScatter`, ZERO `SSS`.
"""
from __future__ import annotations

import math
import os
import sys
import time

import bmesh
import bpy
import numpy as np
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
LAB_DIR = os.path.dirname(SCRIPT_DIR)
for p in (SCRIPT_DIR, LAB_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

import elevated_2d_kit as e2d  # noqa: E402
import studio_kit as sk  # noqa: E402


# ---------------------------------------------------------------------------
# 1. CLI Parsing & Frame Selection
# ---------------------------------------------------------------------------

def parse_cli() -> tuple[str, str, str, str, int | None]:
    if "--" not in sys.argv:
        raise SystemExit(
            "Usage: blender -b --factory-startup -P scene.py -- "
            "<sim.npz> <out_dir> <mode:still|rough|final> <frames:0-N|csv|hero> [spp]"
        )
    argv = sys.argv[sys.argv.index("--") + 1 :]
    if len(argv) < 4:
        raise SystemExit(f"Expected >= 4 args after '--', got {len(argv)}: {argv}")
    sim_path = argv[0]
    out_dir = argv[1]
    raw_mode = argv[2].lower()
    mode = "still" if raw_mode in ("still", "stills") else raw_mode
    if mode not in ("still", "rough", "final"):
        raise ValueError(f"Unknown mode {raw_mode!r}; expected still|rough|final")
    frames_spec = argv[3]
    spp = int(argv[4]) if len(argv) > 4 else None
    return sim_path, out_dir, mode, frames_spec, spp


def parse_frames(spec: str, mode: str, n_frames: int, hero_stills: np.ndarray) -> list[int]:
    s = spec.strip().lower()
    if s in ("hero", "stills") or (s == "auto" and mode == "still"):
        return [int(f) for f in hero_stills if 0 <= int(f) < n_frames]
    if s == "auto" and mode == "rough":
        return list(range(0, n_frames, 2))
    if s in ("all", "auto"):
        return list(range(n_frames))
    out: list[int] = []
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            a, b = part.split("-", 1)
            out.extend(range(int(a), int(b) + 1))
        else:
            out.append(int(part))
    seen: set[int] = set()
    uniq: list[int] = []
    for f in out:
        if 0 <= f < n_frames and f not in seen:
            seen.add(f)
            uniq.append(f)
    return uniq


# ---------------------------------------------------------------------------
# 2. Fast Tactile Materials (ZERO ShaderNodeBevel, ZERO Volume, ZERO SSS!)
# ---------------------------------------------------------------------------

def mat_instanced_jewel_marble(name: str = "JewelMarbleInst") -> bpy.types.Material:
    """Single ultra-fast glossy lacquered-ceramic jewel material shared by all 100 marbles.

    Driven per-instance via `ob.color = (R_lin, G_lin, B_lin, glow_alpha)`:
      - `ObjectInfo.Color` -> Base Color + Emission Color
      - `ObjectInfo.Alpha` * Fresnel jewel rim -> crisp mobile-readable ceramic luster!
      - `ObjectInfo.Random` -> subtle per-marble artisan glaze micro-roughness (0.055..0.095).
    """
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    bs = N["Principled BSDF"]
    bs.inputs["Metallic"].default_value = 0.03
    bs.inputs["IOR"].default_value = 1.52
    bs.inputs["Coat Weight"].default_value = 0.96
    bs.inputs["Coat Roughness"].default_value = 0.020
    if "Thin Film Thickness" in bs.inputs:
        bs.inputs["Thin Film Thickness"].default_value = 260.0
        bs.inputs["Thin Film IOR"].default_value = 1.38
    if "Diffuse Roughness" in bs.inputs:
        bs.inputs["Diffuse Roughness"].default_value = 0.20

    oi = N.new("ShaderNodeObjectInfo")
    L.new(oi.outputs["Color"], bs.inputs["Base Color"])
    L.new(oi.outputs["Color"], bs.inputs["Emission Color"])

    # Subtle per-marble glaze roughness variation
    tc = N.new("ShaderNodeTexCoord")
    sc_r = N.new("ShaderNodeVectorMath")
    sc_r.operation = "SCALE"
    sc_r.inputs[0].default_value = (13.7, 19.3, 11.1)
    L.new(oi.outputs["Random"], sc_r.inputs["Scale"])

    add_v = N.new("ShaderNodeVectorMath")
    add_v.operation = "ADD"
    L.new(tc.outputs["Object"], add_v.inputs[0])
    L.new(sc_r.outputs["Vector"], add_v.inputs[1])

    ns = N.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 6.5
    ns.inputs["Detail"].default_value = 4.0
    L.new(add_v.outputs["Vector"], ns.inputs["Vector"])

    mr = N.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs["From Min"].default_value = 0.25
    mr.inputs["From Max"].default_value = 0.75
    mr.inputs["To Min"].default_value = 0.055
    mr.inputs["To Max"].default_value = 0.095
    L.new(ns.outputs["Fac"], mr.inputs["Value"])
    L.new(mr.outputs["Result"], bs.inputs["Roughness"])

    # Luminous Fresnel jewel rim scaled cleanly by per-object Alpha (0.04 falling -> 0.19 alive -> 0.62 champion!)
    lw = N.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.30
    pw = N.new("ShaderNodeMath")
    pw.operation = "POWER"
    pw.inputs[1].default_value = 1.85
    L.new(lw.outputs["Facing"], pw.inputs[0])

    mul_rim = N.new("ShaderNodeMath")
    mul_rim.operation = "MULTIPLY"
    mul_rim.inputs[1].default_value = 1.65
    L.new(pw.outputs["Value"], mul_rim.inputs[0])

    add_base = N.new("ShaderNodeMath")
    add_base.operation = "ADD"
    add_base.inputs[1].default_value = 0.42
    L.new(mul_rim.outputs["Value"], add_base.inputs[0])

    mul_em = N.new("ShaderNodeMath")
    mul_em.operation = "MULTIPLY"
    L.new(add_base.outputs["Value"], mul_em.inputs[0])
    L.new(oi.outputs["Alpha"], mul_em.inputs[1])

    mul_gain = N.new("ShaderNodeMath")
    mul_gain.operation = "MULTIPLY"
    mul_gain.inputs[1].default_value = 1.45
    L.new(mul_em.outputs["Value"], mul_gain.inputs[0])
    L.new(mul_gain.outputs["Value"], bs.inputs["Emission Strength"])
    return mat


def mat_platinum_flash(
    name: str,
    base_hex: str,
    edge_hex: str,
    r_range: tuple[float, float],
    radial: bool = True,
) -> tuple[bpy.types.Material, bpy.types.Node]:
    """F82 Gabor-brushed platinum with lightweight additive emission flash socket."""
    mat = e2d.mat_anodized_metal_fast(
        name, base_hex, edge_hex, r_range=r_range,
        anisotropy=0.68, gabor_scale=95.0, bump_s=0.014, radial=radial,
    )
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    out = next(n for n in N if n.type == "OUTPUT_MATERIAL")
    met = next(n for n in N if n.type == "BSDF_METALLIC")

    em = N.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = sk.rgba(sk.hex_lin("#CFE6FF"))
    em.inputs["Strength"].default_value = 0.0

    add_s = N.new("ShaderNodeAddShader")
    for lk in list(out.inputs["Surface"].links):
        L.remove(lk)
    L.new(met.outputs["BSDF"], add_s.inputs[0])
    L.new(em.outputs["Emission"], add_s.inputs[1])
    L.new(add_s.outputs["Shader"], out.inputs["Surface"])
    return mat, em


def mat_laser_sheath(name: str = "LaserCrimsonSheath") -> tuple[bpy.types.Material, bpy.types.Node]:
    """Sleek Fresnel-faded crimson-rose outer laser aura (ZERO VolumeScatter, ZERO shadow rays!)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    N.clear()

    out = N.new("ShaderNodeOutputMaterial")
    tr = N.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)

    em = N.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = sk.rgba(sk.hex_lin("#FF1E4A"))
    em.inputs["Strength"].default_value = 6.5

    # Soft center-opaque / edge-transparent cylindrical halo via LayerWeight (1 - Facing)^1.6
    lw = N.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.50
    inv = N.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    L.new(lw.outputs["Facing"], inv.inputs[1])
    pw = N.new("ShaderNodeMath")
    pw.operation = "POWER"
    pw.inputs[1].default_value = 1.7
    L.new(inv.outputs["Value"], pw.inputs[0])
    opac = N.new("ShaderNodeMath")
    opac.operation = "MULTIPLY"
    opac.inputs[1].default_value = 0.72
    L.new(pw.outputs["Value"], opac.inputs[0])

    mx_aura = N.new("ShaderNodeMixShader")
    L.new(opac.outputs["Value"], mx_aura.inputs["Fac"])
    L.new(tr.outputs["BSDF"], mx_aura.inputs[1])
    L.new(em.outputs["Emission"], mx_aura.inputs[2])

    # Bypass shadow rays completely
    lp = N.new("ShaderNodeLightPath")
    mx_sh = N.new("ShaderNodeMixShader")
    L.new(lp.outputs["Is Shadow Ray"], mx_sh.inputs["Fac"])
    L.new(mx_aura.outputs["Shader"], mx_sh.inputs[1])
    L.new(tr.outputs["BSDF"], mx_sh.inputs[2])
    L.new(mx_sh.outputs["Shader"], out.inputs["Surface"])
    return mat, em


def mat_instanced_emissive(name: str, max_strength: float = 3.8) -> bpy.types.Material:
    """Single ultra-fast `ObjectInfo` emissive material shared by all shockwaves or all sparks."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    N.clear()

    out = N.new("ShaderNodeOutputMaterial")
    oi = N.new("ShaderNodeObjectInfo")
    em = N.new("ShaderNodeEmission")
    mul = N.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = float(max_strength)
    L.new(oi.outputs["Alpha"], mul.inputs[0])
    L.new(oi.outputs["Color"], em.inputs["Color"])
    L.new(mul.outputs["Value"], em.inputs["Strength"])
    L.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


# ---------------------------------------------------------------------------
# 3. Chamfered Machined Primitives (Arc Segments, Hub, Laser Cylinders)
# ---------------------------------------------------------------------------

def make_chamfered_arc(
    sc: bpy.types.Scene,
    name: str,
    r_in: float,
    r_out: float,
    thick: float,
    a0_deg: float,
    a1_deg: float,
    mat: bpy.types.Material,
    segs: int = 56,
    bevel_w: float = 0.0055,
) -> bpy.types.Object:
    """Machined 2.5D chamfered platinum arc segment in XZ plane (local y centered at 0)."""
    a0 = math.radians(float(a0_deg))
    a1 = math.radians(float(a1_deg))
    hy = 0.5 * float(thick)

    bm = bmesh.new()
    rings = []
    for i in range(segs + 1):
        ang = a0 + (a1 - a0) * (i / segs)
        ca, sa = math.cos(ang), math.sin(ang)
        v0 = bm.verts.new((r_in * ca, -hy, r_in * sa))
        v1 = bm.verts.new((r_out * ca, -hy, r_out * sa))
        v2 = bm.verts.new((r_out * ca, +hy, r_out * sa))
        v3 = bm.verts.new((r_in * ca, +hy, r_in * sa))
        rings.append((v0, v1, v2, v3))

    for i in range(segs):
        a, b = rings[i], rings[i + 1]
        for j in range(4):
            jn = (j + 1) % 4
            bm.faces.new((a[j], a[jn], b[jn], b[j]))

    # End caps
    bm.faces.new((rings[0][0], rings[0][3], rings[0][2], rings[0][1]))
    bm.faces.new((rings[-1][0], rings[-1][1], rings[-1][2], rings[-1][3]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel_w > 0.0:
        sharp = [e for e in bm.edges if e.calc_face_angle(0.0) > math.radians(40.0)]
        if sharp:
            bmesh.ops.bevel(
                bm, geom=sharp, offset=float(bevel_w), segments=2,
                profile=0.58, affect="EDGES", clamp_overlap=True,
            )

    me = bpy.data.meshes.new(name + "_M")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    ob.data.materials.append(mat)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    try:
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35.0), keep_sharp_edges=True)
    except Exception:
        pass
    ob.select_set(False)
    return ob


def make_chamfered_hub_disk(
    sc: bpy.types.Scene,
    name: str,
    radius: float,
    thick: float,
    mat: bpy.types.Material,
    segs: int = 48,
    bevel_w: float = 0.0045,
) -> bpy.types.Object:
    """Machined circular medallion centered at origin facing -Y with 2-seg geometric bevel."""
    hy = 0.5 * float(thick)
    bm = bmesh.new()
    front = []
    back = []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        ca, sa = math.cos(a), math.sin(a)
        front.append(bm.verts.new((radius * ca, -hy, radius * sa)))
        back.append(bm.verts.new((radius * ca, +hy, radius * sa)))
    for i in range(segs):
        inext = (i + 1) % segs
        bm.faces.new((front[i], back[i], back[inext], front[inext]))
    bm.faces.new(front[::-1])
    bm.faces.new(back)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel_w > 0.0:
        sharp = [e for e in bm.edges if e.calc_face_angle(0.0) > math.radians(40.0)]
        if sharp:
            bmesh.ops.bevel(
                bm, geom=sharp, offset=float(bevel_w), segments=2,
                profile=0.58, affect="EDGES", clamp_overlap=True,
            )
    me = bpy.data.meshes.new(name + "_M")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    ob.data.materials.append(mat)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    try:
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35.0), keep_sharp_edges=True)
    except Exception:
        pass
    ob.select_set(False)
    return ob


def make_unit_x_cylinder(
    sc: bpy.types.Scene,
    name: str,
    radius: float,
    mat: bpy.types.Material,
    segs: int = 20,
) -> bpy.types.Object:
    """Smooth open-ended cylinder spanning x in [0.0, 1.0] with radius in YZ plane."""
    bm = bmesh.new()
    r0 = []
    r1 = []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        cy, cz = radius * math.cos(a), radius * math.sin(a)
        r0.append(bm.verts.new((0.0, cy, cz)))
        r1.append(bm.verts.new((1.0, cy, cz)))
    for i in range(segs):
        inext = (i + 1) % segs
        bm.faces.new((r0[i], r1[i], r1[inext], r0[inext]))
    bm.faces.new(r0[::-1])
    bm.faces.new(r1)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name + "_M")
    bm.to_mesh(me)
    bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    ob.data.materials.append(mat)
    ob.visible_shadow = False
    return ob


# ---------------------------------------------------------------------------
# 4. Main Scene Build & Persistent-Data Resumable Render Loop
# ---------------------------------------------------------------------------

def main() -> None:
    sim_path, out_dir, mode, frames_spec, spp = parse_cli()
    os.makedirs(out_dir, exist_ok=True)

    d = np.load(sim_path)
    fps = int(d["fps"])
    n_frames = int(d["n_frames"])
    n_balls = int(d["n_balls"])
    r_start = float(d["r_start"])
    ring_wall = float(d["ring_wall"])
    gate_deg = float(d["gate_deg"])
    ball_r = float(d["ball_r"])
    hub_r = float(d["hub_r"])
    winner_id = int(d["winner_id"])
    winner_tribe = int(d["winner_tribe"])
    hero_stills = d["hero_stills"]

    tribe_hex = [str(h) for h in d["tribe_hex"]]
    ball_tribe = d["ball_tribe"]
    video_t = d["video_t"]

    ball_pos = d["ball_pos"]
    ball_alive = d["ball_alive"]
    ball_falling = d["ball_falling"]
    ball_glow = d["ball_glow"]
    alive_count = d["alive_count"]

    ring_rad = d["ring_rad"]
    ring_ang = d["ring_ang"]
    ring_flash = d["ring_flash"]
    shutter_close = d["shutter_close"]
    hub_rise = d["hub_rise"]
    hub_charge = d["hub_charge"]
    laser_active = d["laser_active"]
    laser_ang = d["laser_ang"]
    laser_flash = d["laser_flash"]
    vic_halo_alpha = d["victory_halo_alpha"]

    sw_t = d["sw_t"]
    sw_x = d["sw_x"]
    sw_z = d["sw_z"]
    sw_r0 = d["sw_r0"]
    sw_r1 = d["sw_r1"]
    sw_life = d["sw_life"]
    sw_col = d["sw_col"]

    sp_t = d["sp_t"]
    sp_x = d["sp_x"]
    sp_z = d["sp_z"]
    sp_vx = d["sp_vx"]
    sp_vz = d["sp_vz"]
    sp_r = d["sp_r"]
    sp_life = d["sp_life"]
    sp_col = d["sp_col"]

    frames_to_render = parse_frames(frames_spec, mode, n_frames, hero_stills)
    if not frames_to_render:
        print("[survive_2d/scene] No frames selected; exiting.", flush=True)
        return

    # Linear RGB palette: 0..4 = 5 jewel tribes, 5 = crimson laser, 6 = champagne victory gold, 7 = icy platinum
    pal_hex = tribe_hex + ["#FF2248", "#FFE296", "#C8E4FF"]
    pal_lin = [sk.hex_lin(h) for h in pal_hex]
    ball_col_lin = [pal_lin[int(ball_tribe[i])] for i in range(n_balls)]

    # Exact non-clipping shallow-relief Y-layering (camera at y = -12.0 looking toward +Y):
    STAGE_Y = 0.095        # Groove front at +0.0797
    RING_Y = 0.036         # Thick 0.078 -> [-0.003, +0.075]
    RING_THICK = 0.078
    BALL_Y = 0.032         # R=0.044 -> [-0.012, +0.076] (clear of stage & groove!)
    LASER_Y = 0.008        # Crisp foreground crimson beam
    HALO_Y = -0.014
    WAVE_Y = -0.016
    SPARK_Y = -0.018
    HIDE_LOC = Vector((0.0, -25.0, 0.0))

    # 1) Fresh Scene + Elevated-2.5D Fast Cycles OptiX + OIDN GPU (`midnight_jewel`)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    spec = e2d.configure_fast_2d_render(
        sc,
        theme_name="midnight_jewel",
        mode=mode,
        spp=spp,
        res=(1080, 1920),
        fps=fps,
    )
    sc.render.use_overwrite = True
    sc.render.use_placeholder = False

    # 2) Grounded Midnight-Sapphire Backplate + Fixed Circular Groove (r=1.03) + 95mm Telephoto Cam
    e2d.setup_2d_stage(
        sc,
        theme_name="midnight_jewel",
        arena_shape="circle",
        arena_radius=1.03,
        stage_y=STAGE_Y,
        groove_depth=0.018,
        cam_lens=95.0,
        cam_dist=12.0,
        shift_y=0.030,
        local_dir=SCRIPT_DIR,
    )

    # 3) Dual-Gate Machined Brushed-Platinum Ring (2 Half-Arcs + 2 Watchmaking Vault Shutters!)
    ring_root = bpy.data.objects.new("RingRoot", None)
    ring_root.location = Vector((0.0, RING_Y, 0.0))
    sc.collection.objects.link(ring_root)

    m_plat, ring_em = mat_platinum_flash(
        "PlatinumArenaRing",
        spec.metal_base_hex,
        spec.metal_edge_hex,
        spec.metal_rough,
        radial=True,
    )
    m_shutter, shut_em = mat_platinum_flash(
        "PlatinumGateShutter",
        "#C8D4EA",
        "#F5F9FF",
        (0.13, 0.20),
        radial=True,
    )
    plat_flash_rgba = sk.rgba(sk.hex_lin("#C4E6FF"))
    crimson_flash_rgba = sk.rgba(sk.hex_lin("#FF3860"))

    half_g = 0.5 * gate_deg
    r_out = r_start + ring_wall
    arc_top = make_chamfered_arc(
        sc, "PlatinumHalfArc_Top", r_start, r_out, RING_THICK,
        half_g, 180.0 - half_g, m_plat, segs=60, bevel_w=0.0055,
    )
    arc_bot = make_chamfered_arc(
        sc, "PlatinumHalfArc_Bot", r_start, r_out, RING_THICK,
        180.0 + half_g, 360.0 - half_g, m_plat, segs=60, bevel_w=0.0055,
    )
    arc_top.parent = ring_root
    arc_bot.parent = ring_root

    # 2 slightly-inset vault gate shutters sliding cleanly out from inside the platinum half-arcs!
    shutter_r = make_chamfered_arc(
        sc, "GateShutter_R", r_start + 0.004, r_out - 0.004, RING_THICK * 0.84,
        -half_g - 0.5, +half_g + 0.5, m_shutter, segs=16, bevel_w=0.0035,
    )
    shutter_l = make_chamfered_arc(
        sc, "GateShutter_L", r_start + 0.004, r_out - 0.004, RING_THICK * 0.84,
        180.0 - half_g - 0.5, 180.0 + half_g + 0.5, m_shutter, segs=16, bevel_w=0.0035,
    )
    shutter_r.parent = ring_root
    shutter_l.parent = ring_root

    # 4) Central Platinum Emitter Hub + Sleek Crimson-Rose Rotating Laser Beam
    hub_root = bpy.data.objects.new("LaserHubRoot", None)
    hub_root.location = Vector((0.0, STAGE_Y - 0.014, 0.0))
    sc.collection.objects.link(hub_root)

    m_hub_metal, hub_metal_em = mat_platinum_flash(
        "HubPlatinum", "#9EAAC2", "#E6EEFA", (0.14, 0.21), radial=True,
    )
    m_hub_collar = e2d.mat_matte_stage("HubObsidianCollar", "#070B14", (0.28, 0.36), 0.50, 0.008)
    m_hub_core = sk.mat_emissive_filament("HubCrimsonCore", sk.hex_lin("#FF1E48"), strength=0.0)
    hub_core_em = next(n for n in m_hub_core.node_tree.nodes if n.type == "EMISSION")

    hub_body = make_chamfered_hub_disk(sc, "HubBody", hub_r, 0.066, m_hub_metal, segs=48, bevel_w=0.0048)
    hub_collar = make_chamfered_hub_disk(sc, "HubCollar", hub_r * 0.68, 0.070, m_hub_collar, segs=36, bevel_w=0.0025)
    hub_body.parent = hub_root
    hub_collar.parent = hub_root

    bm_hc = bmesh.new()
    bmesh.ops.create_icosphere(bm_hc, subdivisions=3, radius=hub_r * 0.44)
    me_hc = bpy.data.meshes.new("HubCore_M")
    bm_hc.to_mesh(me_hc)
    bm_hc.free()
    me_hc.polygons.foreach_set("use_smooth", [True] * len(me_hc.polygons))
    hub_core_ob = bpy.data.objects.new("HubCrimsonCore", me_hc)
    sc.collection.objects.link(hub_core_ob)
    hub_core_ob.data.materials.append(m_hub_core)
    hub_core_ob.location = Vector((0.0, -0.022, 0.0))
    hub_core_ob.scale = (1.0, 0.65, 1.0)
    hub_core_ob.visible_shadow = False
    hub_core_ob.parent = hub_root

    # Rotating Laser Beam Assembly (white-hot filament + crimson-rose Fresnel sheath + rim contact hotspot!)
    laser_root = bpy.data.objects.new("LaserBeamRoot", None)
    laser_root.location = Vector((0.0, LASER_Y, 0.0))
    sc.collection.objects.link(laser_root)

    m_beam_core = sk.mat_emissive_filament("LaserWhiteCore", sk.hex_lin("#FFE6EC"), strength=12.0)
    beam_core_em = next(n for n in m_beam_core.node_tree.nodes if n.type == "EMISSION")
    m_beam_sheath, beam_sheath_em = mat_laser_sheath("LaserCrimsonSheath")

    beam_core_ob = make_unit_x_cylinder(sc, "LaserCoreCyl", radius=0.0058, mat=m_beam_core, segs=18)
    beam_sheath_ob = make_unit_x_cylinder(sc, "LaserSheathCyl", radius=0.0175, mat=m_beam_sheath, segs=22)
    beam_core_ob.parent = laser_root
    beam_sheath_ob.parent = laser_root

    bm_tip = bmesh.new()
    bmesh.ops.create_icosphere(bm_tip, subdivisions=2, radius=0.019)
    me_tip = bpy.data.meshes.new("LaserTipHotspot_M")
    bm_tip.to_mesh(me_tip)
    bm_tip.free()
    me_tip.polygons.foreach_set("use_smooth", [True] * len(me_tip.polygons))
    beam_tip_ob = bpy.data.objects.new("LaserTipHotspot", me_tip)
    sc.collection.objects.link(beam_tip_ob)
    beam_tip_ob.data.materials.append(m_beam_core)
    beam_tip_ob.visible_shadow = False
    beam_tip_ob.parent = laser_root

    # 5) FAST 100-BALL INSTANCING (1 Shared Icosphere Mesh + 1 Shared ObjectInfo Ceramic Material!)
    bm_mb = bmesh.new()
    bmesh.ops.create_icosphere(bm_mb, subdivisions=3, radius=ball_r)
    me_marble = bpy.data.meshes.new("SharedJewelMarble_M")
    bm_mb.to_mesh(me_marble)
    bm_mb.free()
    me_marble.polygons.foreach_set("use_smooth", [True] * len(me_marble.polygons))
    m_marble = mat_instanced_jewel_marble("SharedJewelMarble_Mat")
    me_marble.materials.append(m_marble)

    marble_obs: list[bpy.types.Object] = []
    for i in range(n_balls):
        mob = bpy.data.objects.new(f"Marble_{i:03d}", me_marble)
        sc.collection.objects.link(mob)
        mob.location = Vector((0.0, BALL_Y, 0.0))
        c_lin = ball_col_lin[i]
        mob.color = (c_lin[0], c_lin[1], c_lin[2], 0.19)
        marble_obs.append(mob)

    # 6) Warm Victory Halo (Dual concentric glowing rings crowning the lone Champion!)
    vic_outer = e2d.make_shockwave_ring(
        sc, "VictoryHaloOuter", radius=1.0, tube_r=0.052,
        loc=(0.0, HALO_Y, 0.0), hex_col="#FFE49E", strength=0.0,
    )
    vic_inner = e2d.make_shockwave_ring(
        sc, "VictoryHaloInner", radius=1.0, tube_r=0.042,
        loc=(0.0, HALO_Y + 0.002, 0.0), hex_col=tribe_hex[winner_tribe], strength=0.0,
    )
    vic_outer_em = next(n for n in vic_outer.data.materials[0].node_tree.nodes if n.type == "EMISSION")
    vic_inner_em = next(n for n in vic_inner.data.materials[0].node_tree.nodes if n.type == "EMISSION")
    vic_outer.hide_render = True
    vic_inner.hide_render = True

    # 7) Pre-Allocated Shockwave Pool (10 Instanced Rings, 1 Shared ObjectInfo Emissive Mat!)
    POOL_SW = 10
    sw_proto = e2d.make_shockwave_ring(
        sc, "Shockwave_00", radius=1.0, tube_r=0.011,
        loc=(0.0, WAVE_Y, 0.0), hex_col="#FFE49E", strength=1.0,
    )
    me_sw = sw_proto.data
    m_sw_inst = mat_instanced_emissive("ShockwaveInst_Mat", max_strength=3.6)
    me_sw.materials.clear()
    me_sw.materials.append(m_sw_inst)
    sw_proto.hide_render = True
    sw_pool: list[bpy.types.Object] = [sw_proto]
    for s_i in range(1, POOL_SW):
        sob = bpy.data.objects.new(f"Shockwave_{s_i:02d}", me_sw)
        sc.collection.objects.link(sob)
        sob.visible_shadow = False
        sob.hide_render = True
        sw_pool.append(sob)

    # 8) Pre-Allocated Micro-Spark Pool (72 Instanced Icospheres, 1 Shared Mesh + 1 ObjectInfo Mat!)
    POOL_SP = 72
    bm_sp = bmesh.new()
    bmesh.ops.create_icosphere(bm_sp, subdivisions=1, radius=1.0)
    me_sp = bpy.data.meshes.new("MicroSparkInst_M")
    bm_sp.to_mesh(me_sp)
    bm_sp.free()
    me_sp.polygons.foreach_set("use_smooth", [True] * len(me_sp.polygons))
    m_sp_inst = mat_instanced_emissive("MicroSparkInst_Mat", max_strength=4.5)
    me_sp.materials.append(m_sp_inst)

    sp_pool: list[bpy.types.Object] = []
    for p_i in range(POOL_SP):
        pob = bpy.data.objects.new(f"Spark_{p_i:02d}", me_sp)
        sc.collection.objects.link(pob)
        pob.location = HIDE_LOC.copy()
        pob.visible_shadow = False
        pob.hide_render = True
        sp_pool.append(pob)

    # -----------------------------------------------------------------------
    # 5. Per-Frame Transform & ObjectInfo Update + Resumable Render Loop
    # -----------------------------------------------------------------------
    t_loop0 = time.time()
    rendered_cnt = 0

    for fr in frames_to_render:
        out_png = os.path.join(out_dir, f"f_{fr:04d}.png")
        if os.path.exists(out_png) and os.path.getsize(out_png) > 1024:
            continue

        t0_f = time.time()
        tv = float(video_t[fr])
        al_cnt = int(alive_count[fr])

        # --- A) Dual-Gate Brushed-Platinum Ring (dynamic shrink + spin + watchmaking shutters!) ---
        r_cur = float(ring_rad[fr])
        s_ring = r_cur / r_start
        ring_root.scale = (s_ring, 1.0, s_ring)
        ring_root.rotation_euler = (0.0, -float(ring_ang[fr]), 0.0)

        r_fl = float(ring_flash[fr])
        in_act3 = float(hub_rise[fr]) > 0.05
        ring_em.inputs["Color"].default_value = crimson_flash_rgba if in_act3 else plat_flash_rgba
        ring_em.inputs["Strength"].default_value = float(r_fl * 1.45)

        sh_cl = float(shutter_close[fr])
        if sh_cl < 0.025:
            shutter_r.hide_render = True
            shutter_l.hide_render = True
        else:
            shutter_r.hide_render = False
            shutter_l.hide_render = False
            # Rigid watchmaking rotation sliding cleanly out from inside the adjacent platinum half-arc!
            slide_rad = (1.0 - sh_cl) * math.radians(27.0)
            shutter_r.rotation_euler = (0.0, -slide_rad, 0.0)
            shutter_l.rotation_euler = (0.0, -slide_rad, 0.0)
            shut_em.inputs["Color"].default_value = crimson_flash_rgba if in_act3 else plat_flash_rgba
            shut_em.inputs["Strength"].default_value = float(0.16 + r_fl * 1.8) if in_act3 else float(0.22 * sh_cl)

        # --- B) Central Platinum Emitter Hub & Rotating Crimson-Rose Laser Beam ---
        hr = float(hub_rise[fr])
        hc = float(hub_charge[fr])
        l_act = float(laser_active[fr])
        l_fl = float(laser_flash[fr])
        vh = float(vic_halo_alpha[fr])

        # Gently retract hub flush into the backplate on victory so the lone Champion + halo own the stage!
        hr_vis = hr * max(0.0, 1.0 - 0.85 * vh)
        hub_y = (STAGE_Y - 0.014) * (1.0 - hr_vis) + (RING_Y - 0.004) * hr_vis
        hub_root.location = Vector((0.0, hub_y, 0.0))
        hub_scale = 0.64 + 0.36 * hr_vis
        hub_root.scale = (hub_scale, 1.0, hub_scale)
        hub_core_em.inputs["Strength"].default_value = float(hc * 5.8 + l_fl * 4.5)
        hub_metal_em.inputs["Color"].default_value = crimson_flash_rgba
        hub_metal_em.inputs["Strength"].default_value = float(l_fl * 0.95)

        if l_act <= 0.015:
            beam_core_ob.hide_render = True
            beam_sheath_ob.hide_render = True
            beam_tip_ob.hide_render = True
        else:
            beam_core_ob.hide_render = False
            beam_sheath_ob.hide_render = False
            laser_root.rotation_euler = (0.0, -float(laser_ang[fr]), 0.0)
            x0 = hub_r * 0.62
            b_len = max(0.02, (r_cur - x0) * l_act)
            beam_core_ob.location = Vector((x0, 0.0, 0.0))
            beam_core_ob.scale = (b_len, 1.0 + 0.25 * l_fl, 1.0 + 0.25 * l_fl)
            beam_sheath_ob.location = Vector((x0, 0.0, 0.0))
            beam_sheath_ob.scale = (b_len, 1.0 + 0.35 * l_fl, 1.0 + 0.35 * l_fl)
            beam_core_em.inputs["Strength"].default_value = float(11.5 + 5.5 * l_fl)
            beam_sheath_em.inputs["Strength"].default_value = float(6.0 + 4.0 * l_fl)
            if l_act > 0.86:
                beam_tip_ob.hide_render = False
                beam_tip_ob.location = Vector((x0 + b_len, 0.0, 0.0))
                ts = 0.85 + 0.35 * l_fl + 0.12 * math.sin(tv * 42.0)
                beam_tip_ob.scale = (ts, ts, ts)
            else:
                beam_tip_ob.hide_render = True

        # --- C) 100 Instanced Jewel Marbles (Zero Mesh Rebuild — Transforms + ObjectInfo RGBA Only!) ---
        is_final5_phase = al_cnt <= 5 and in_act3
        for i in range(n_balls):
            is_al = bool(ball_alive[fr, i])
            is_fal = bool(ball_falling[fr, i])
            mob = marble_obs[i]
            if not is_al and not is_fal:
                mob.hide_render = True
                continue
            mob.hide_render = False
            px = float(ball_pos[fr, i, 0])
            pz = float(ball_pos[fr, i, 1])
            mob.location = (px, BALL_Y, pz)
            # Subtle graceful hero presence for Final 5 (1.06x) and Champion (1.18x)
            if al_cnt == 1 and i == winner_id:
                vh = float(vic_halo_alpha[fr])
                sc_m = 1.06 + 0.14 * vh
            elif is_al and is_final5_phase:
                sc_m = 1.06
            else:
                sc_m = 1.0
            mob.scale = (sc_m, sc_m, sc_m)
            c_lin = ball_col_lin[i]
            mob.color = (c_lin[0], c_lin[1], c_lin[2], float(ball_glow[fr, i]))

        # --- D) Warm Victory Halo Around Lone Champion ---
        if vh <= 0.01:
            vic_outer.hide_render = True
            vic_inner.hide_render = True
        else:
            vic_outer.hide_render = False
            vic_inner.hide_render = False
            wx = float(ball_pos[fr, winner_id, 0])
            wz = float(ball_pos[fr, winner_id, 1])
            breath = 1.0 + 0.050 * math.sin(2.0 * math.pi * 1.15 * tv)
            r_o = (0.088 + 0.024 * vh) * breath
            r_i = (0.068 + 0.014 * vh) * (2.0 - breath)
            vic_outer.location = (wx, HALO_Y, wz)
            vic_outer.scale = (r_o, 0.35, r_o)
            vic_outer_em.inputs["Strength"].default_value = float(2.8 * vh)
            vic_inner.location = (wx, HALO_Y + 0.002, wz)
            vic_inner.scale = (r_i, 0.35, r_i)
            vic_inner_em.inputs["Strength"].default_value = float(2.2 * vh)

        # --- E) Pre-Allocated Shockwave Ring Pool ---
        sw_dt = tv - sw_t
        active_sw = np.where((sw_dt >= 0.0) & (sw_dt < sw_life))[0]
        if len(active_sw) > POOL_SW:
            active_sw = active_sw[-POOL_SW:]
        for slot in range(POOL_SW):
            sob = sw_pool[slot]
            if slot < len(active_sw):
                idx_s = int(active_sw[slot])
                u = float(sw_dt[idx_s] / max(1e-4, sw_life[idx_s]))
                ease = 1.0 - (1.0 - u) ** 2.4
                r_s = float(sw_r0[idx_s]) + (float(sw_r1[idx_s]) - float(sw_r0[idx_s])) * ease
                sob.hide_render = False
                sob.location = (float(sw_x[idx_s]), WAVE_Y, float(sw_z[idx_s]))
                sob.scale = (r_s, min(0.85, max(0.28, r_s * 0.7)), r_s)
                c_idx = int(sw_col[idx_s])
                cl = pal_lin[c_idx] if 0 <= c_idx < len(pal_lin) else pal_lin[6]
                sob.color = (cl[0], cl[1], cl[2], float((1.0 - u) ** 1.9))
            else:
                sob.hide_render = True

        # --- F) Pre-Allocated Instanced Micro-Spark Pool (Zero Geometry Rebuilds!) ---
        sp_dt = tv - sp_t
        active_sp = np.where((sp_dt >= 0.0) & (sp_dt < sp_life))[0]
        if len(active_sp) > POOL_SP:
            active_sp = active_sp[-POOL_SP:]
        for slot in range(POOL_SP):
            pob = sp_pool[slot]
            if slot < len(active_sp):
                idx_p = int(active_sp[slot])
                dm = float(sp_dt[idx_p])
                u = dm / max(1e-4, float(sp_life[idx_p]))
                drag = (1.0 - math.exp(-2.4 * dm)) / 2.4
                sx = float(sp_x[idx_p]) + float(sp_vx[idx_p]) * drag
                sz = float(sp_z[idx_p]) + float(sp_vz[idx_p]) * drag - 0.5 * 1.10 * dm * dm
                sr = float(sp_r[idx_p]) * max(0.08, 1.0 - u * u)
                c_idx = int(sp_col[idx_p])
                cl = pal_lin[c_idx] if 0 <= c_idx < len(pal_lin) else pal_lin[6]
                pob.hide_render = False
                pob.location = (sx, SPARK_Y, sz)
                pob.scale = (sr, sr, sr)
                pob.color = (cl[0], cl[1], cl[2], float(max(0.05, 1.0 - 0.72 * u)))
            else:
                pob.hide_render = True

        # --- G) Render Frame ---
        sc.frame_set(fr)
        sc.render.filepath = out_png
        bpy.ops.render.render(write_still=True)
        rendered_cnt += 1
        dt_f = time.time() - t0_f
        print(f"[survive_2d/scene] frame {fr:04d}/{n_frames - 1:04d} (t={tv:.2f}s) in {dt_f:.2f}s", flush=True)

    tot_dt = time.time() - t_loop0
    avg_dt = tot_dt / max(1, rendered_cnt)
    print(f"[survive_2d/scene] done: rendered {rendered_cnt} frames in {tot_dt:.1f}s (avg {avg_dt:.2f}s/f)", flush=True)


if __name__ == "__main__":
    main()
