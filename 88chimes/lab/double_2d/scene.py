r"""Blazing-Fast Elevated-2.5D Cycles Scene for `double_2d`
("Every bounce, it doubles", 35.00s @ 60fps = 2,100 frames, `obsidian_gold` theme).

CLI:
    blender.exe -b --factory-startup --python-exit-code 1 \
      -P scene.py -- <sim.npz> <out_dir> <mode:still|rough|final> <frames:0-N|csv|auto|hero> [spp]

Design & Performance Architecture (~0.8-1.1 s/frame @ 40 spp OIDN GPU, 1080x1920):
  - Honed Obsidian architectural backplate (`y=+0.165m`) + machined circular shadow groove +
    straight-on 95mm telephoto camera (`cam_dist=12.0, shift_y=0.030`) via `elevated_2d_kit`.
  - Two-tone chamfered **18k Champagne-Gold + Forged Obsidian** arena ring (`r_in=1.00`,
    `r_out=1.06`, `ring_thickness=0.06`) with Voronoi molten-gold stress-crack shader + 16
    aligned glowing fracture seam filaments, swapping seamlessly at `shatter_frame` to 16
    pre-built matching two-tone chamfered obsidian-gold arc shards (ZERO mesh rebuilds!).
  - FAST 128-MARBLE INSTANCING: 128 pooled glossy lacquered gold/amber/ivory ceramic marble
    objects sharing ONE smooth unit icosphere mesh + ONE `ShaderNodeObjectInfo` ceramic
    material driven per-frame via `ob.color = (R_lin, G_lin, B_lin, glow_alpha)` for the
    subtle generation warmth gradient (`#F5D280` -> `#FA7E44` -> `#FFE0B4`). Inactive balls
    (`radius == 0`) are cleanly scaled to 0 and `hide_render = True`.
  - Pre-allocated instanced shockwave pool (12 rings) + micro-spark droplet pool (64 orbs)
    sharing single `ShaderNodeObjectInfo` emissive materials -> ZERO per-frame BVH rebuilds!
  - Strictly ZERO `ShaderNodeBevel`, ZERO `VolumeScatter`, ZERO `Random-Walk SSS`.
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
for p in (LAB_DIR, SCRIPT_DIR):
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
            "<sim.npz> <out_dir> <mode:still|rough|final> <frames:0-N|csv|auto|hero> [spp]"
        )
    argv = sys.argv[sys.argv.index("--") + 1 :]
    if len(argv) < 2:
        raise SystemExit(f"Expected >= 2 args after '--', got {len(argv)}: {argv}")
    sim_path = argv[0]
    out_dir = argv[1]
    raw_mode = argv[2].lower() if len(argv) > 2 else "final"
    mode = "still" if raw_mode in ("still", "stills") else raw_mode
    if mode not in ("still", "rough", "final"):
        raise ValueError(f"Unknown mode {raw_mode!r}; expected still|rough|final")
    frames_spec = argv[3] if len(argv) > 3 else "auto"
    spp = int(argv[4]) if len(argv) > 4 else None
    return sim_path, out_dir, mode, frames_spec, spp


def parse_frames(spec_str: str, mode: str, n_frames: int, hero_stills: np.ndarray) -> list[int]:
    s = spec_str.strip().lower()
    if s in ("hero", "stills") or (s == "auto" and mode == "still"):
        return [int(f) for f in hero_stills if 0 <= int(f) < n_frames]
    if s == "auto" and mode == "rough":
        return list(range(0, n_frames, 2))
    if s in ("all", "auto"):
        return list(range(n_frames))
    out: list[int] = []
    for part in spec_str.split(","):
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
# 2. Fast Tactile Materials (ZERO ShaderNodeBevel, ZERO SSS, ZERO Volume!)
# ---------------------------------------------------------------------------

def _wire_stress_and_flash(
    mat: bpy.types.Material,
    glow_hex: str = "#FFC04A",
    crack_scale: float = 11.5,
    crack_width: float = 0.052,
    uniform_ember: bool = False,
) -> tuple[bpy.types.ShaderNodeValue, bpy.types.ShaderNodeValue]:
    """Add zero-overhead Voronoi molten-gold stress cracks + subtle uniform impact flash to F82 metal."""
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    out = next(n for n in N if n.type == "OUTPUT_MATERIAL")
    old_link = out.inputs["Surface"].links[0]
    bsdf_sock = old_link.from_socket
    L.remove(old_link)

    stress_val = N.new("ShaderNodeValue")
    stress_val.outputs[0].default_value = 0.0
    flash_val = N.new("ShaderNodeValue")
    flash_val.outputs[0].default_value = 0.0

    em = N.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = sk.rgba(sk.hex_lin(glow_hex))

    if uniform_ember:
        lw = N.new("ShaderNodeLayerWeight")
        lw.inputs["Blend"].default_value = 0.36
        mul_e = N.new("ShaderNodeMath")
        mul_e.operation = "MULTIPLY"
        L.new(lw.outputs["Facing"], mul_e.inputs[0])
        L.new(stress_val.outputs[0], mul_e.inputs[1])
        L.new(mul_e.outputs["Value"], em.inputs["Strength"])
    else:
        tc = N.new("ShaderNodeTexCoord")
        vor = N.new("ShaderNodeTexVoronoi")
        vor.feature = "DISTANCE_TO_EDGE"
        vor.inputs["Scale"].default_value = float(crack_scale)
        L.new(tc.outputs["Object"], vor.inputs["Vector"])

        mr = N.new("ShaderNodeMapRange")
        mr.clamp = True
        mr.inputs["From Min"].default_value = 0.0
        mr.inputs["From Max"].default_value = float(crack_width)
        mr.inputs["To Min"].default_value = 1.0
        mr.inputs["To Max"].default_value = 0.0
        L.new(vor.outputs["Distance"], mr.inputs["Value"])

        mul_cr = N.new("ShaderNodeMath")
        mul_cr.operation = "MULTIPLY"
        L.new(mr.outputs["Result"], mul_cr.inputs[0])
        L.new(stress_val.outputs[0], mul_cr.inputs[1])

        # Add gentle edge-weighted gold impact gleam on bounces/doublings
        lw = N.new("ShaderNodeLayerWeight")
        lw.inputs["Blend"].default_value = 0.30
        mul_fl = N.new("ShaderNodeMath")
        mul_fl.operation = "MULTIPLY"
        L.new(lw.outputs["Facing"], mul_fl.inputs[0])
        L.new(flash_val.outputs[0], mul_fl.inputs[1])

        add_str = N.new("ShaderNodeMath")
        add_str.operation = "ADD"
        L.new(mul_cr.outputs["Value"], add_str.inputs[0])
        L.new(mul_fl.outputs["Value"], add_str.inputs[1])
        L.new(add_str.outputs["Value"], em.inputs["Strength"])

    add_sh = N.new("ShaderNodeAddShader")
    L.new(bsdf_sock, add_sh.inputs[0])
    L.new(em.outputs["Emission"], add_sh.inputs[1])
    L.new(add_sh.outputs["Shader"], out.inputs["Surface"])
    return stress_val, flash_val


def mat_instanced_gold_marble(name: str = "GoldCeramicMarbleInst") -> bpy.types.Material:
    """Single ultra-fast glossy lacquered gold-ceramic material shared by all 128 marbles.

    Per-instance control via `ob.color = (R_lin, G_lin, B_lin, glow_alpha)`:
      - `ObjectInfo.Color`  -> Base Color + luminous warm pearl Emission Color
      - `ObjectInfo.Alpha`  -> Fresnel rim + core luster glow (subtle base, brightens on split!)
      - `ObjectInfo.Random` -> per-marble hand-glazed micro-roughness variation (0.05..0.095).
    """
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    bs = N["Principled BSDF"]
    bs.inputs["Metallic"].default_value = 0.18
    bs.inputs["IOR"].default_value = 1.54
    bs.inputs["Coat Weight"].default_value = 0.96
    bs.inputs["Coat Roughness"].default_value = 0.020
    if "Thin Film Thickness" in bs.inputs:
        bs.inputs["Thin Film Thickness"].default_value = 285.0
        bs.inputs["Thin Film IOR"].default_value = 1.38
    if "Diffuse Roughness" in bs.inputs:
        bs.inputs["Diffuse Roughness"].default_value = 0.22

    oi = N.new("ShaderNodeObjectInfo")
    L.new(oi.outputs["Color"], bs.inputs["Base Color"])
    L.new(oi.outputs["Color"], bs.inputs["Emission Color"])

    # Per-marble artisan ceramic micro-roughness variation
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
    ns.inputs["Scale"].default_value = 6.2
    ns.inputs["Detail"].default_value = 4.0
    L.new(add_v.outputs["Vector"], ns.inputs["Vector"])

    mr = N.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs["From Min"].default_value = 0.25
    mr.inputs["From Max"].default_value = 0.75
    mr.inputs["To Min"].default_value = 0.052
    mr.inputs["To Max"].default_value = 0.095
    L.new(ns.outputs["Fac"], mr.inputs["Value"])
    L.new(mr.outputs["Result"], bs.inputs["Roughness"])

    # Warm luminous ceramic rim + subtle inner glow driven by ObjectInfo.Alpha
    lw = N.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.30
    pw = N.new("ShaderNodeMath")
    pw.operation = "POWER"
    pw.inputs[1].default_value = 1.80
    L.new(lw.outputs["Facing"], pw.inputs[0])

    mul_rim = N.new("ShaderNodeMath")
    mul_rim.operation = "MULTIPLY"
    mul_rim.inputs[1].default_value = 1.45
    L.new(pw.outputs["Value"], mul_rim.inputs[0])

    add_base = N.new("ShaderNodeMath")
    add_base.operation = "ADD"
    add_base.inputs[1].default_value = 0.48
    L.new(mul_rim.outputs["Value"], add_base.inputs[0])

    mul_em = N.new("ShaderNodeMath")
    mul_em.operation = "MULTIPLY"
    L.new(add_base.outputs["Value"], mul_em.inputs[0])
    L.new(oi.outputs["Alpha"], mul_em.inputs[1])

    mul_gain = N.new("ShaderNodeMath")
    mul_gain.operation = "MULTIPLY"
    mul_gain.inputs[1].default_value = 1.55
    L.new(mul_em.outputs["Value"], mul_gain.inputs[0])
    L.new(mul_gain.outputs["Value"], bs.inputs["Emission Strength"])
    return mat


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
# 3. Two-Tone Chamfered Obsidian-Gold Arc Shard Builder (Matches MainRing 1:1!)
# ---------------------------------------------------------------------------

def _append_chamfered_arc_to_bmesh(
    bm: bmesh.types.BMesh,
    r_in: float,
    r_out: float,
    thick: float,
    a0_rad: float,
    a1_rad: float,
    cx_l: float,
    cz_l: float,
    n_steps: int,
    mat_idx: int,
    bevel_w: float,
) -> None:
    """Append a single chamfered arc prism (inner gold or outer obsidian collar) with its material slot."""
    hy = 0.5 * thick
    bm_tmp = bmesh.new()
    rings = []
    for i in range(n_steps + 1):
        ang = a0_rad + (a1_rad - a0_rad) * (i / n_steps)
        ca, sa = math.cos(ang), math.sin(ang)
        v0 = bm_tmp.verts.new((r_in * ca - cx_l, -hy, r_in * sa - cz_l))
        v1 = bm_tmp.verts.new((r_out * ca - cx_l, -hy, r_out * sa - cz_l))
        v2 = bm_tmp.verts.new((r_out * ca - cx_l, +hy, r_out * sa - cz_l))
        v3 = bm_tmp.verts.new((r_in * ca - cx_l, +hy, r_in * sa - cz_l))
        rings.append((v0, v1, v2, v3))

    for i in range(n_steps):
        a, b = rings[i], rings[i + 1]
        for j in range(4):
            jn = (j + 1) % 4
            bm_tmp.faces.new((a[j], a[jn], b[jn], b[j]))

    # End caps at fracture faces
    bm_tmp.faces.new((rings[0][0], rings[0][3], rings[0][2], rings[0][1]))
    bm_tmp.faces.new((rings[-1][0], rings[-1][1], rings[-1][2], rings[-1][3]))

    bmesh.ops.recalc_face_normals(bm_tmp, faces=bm_tmp.faces)
    sharp = [e for e in bm_tmp.edges if e.calc_face_angle(0.0) > math.radians(40.0)]
    if sharp and bevel_w > 0.0:
        bmesh.ops.bevel(
            bm_tmp, geom=sharp, offset=float(bevel_w), segments=2,
            profile=0.58, affect="EDGES", clamp_overlap=True,
        )
    # Merge into target bmesh and assign material_index directly on newly added faces
    me_tmp = bpy.data.meshes.new("_tmp_arc")
    bm_tmp.to_mesh(me_tmp)
    bm_tmp.free()
    n_faces_before = len(bm.faces)
    bm.from_mesh(me_tmp)
    bpy.data.meshes.remove(me_tmp)
    bm.faces.ensure_lookup_table()
    for fi in range(n_faces_before, len(bm.faces)):
        bm.faces[fi].material_index = mat_idx


def make_two_tone_arc_shard(
    sc: bpy.types.Scene,
    name: str,
    r_in: float,
    r_mid_split: float,
    r_out: float,
    thick_gold: float,
    thick_obs: float,
    a0_deg: float,
    a1_deg: float,
    cx_l: float,
    cz_l: float,
    mat_gold: bpy.types.Material,
    mat_obs: bpy.types.Material,
    hide_loc: Vector,
) -> bpy.types.Object:
    """Build one two-tone chamfered 18k-gold + forged-obsidian arc shard matching MainRing 1:1."""
    a0 = math.radians(float(a0_deg))
    a1 = math.radians(float(a1_deg))
    n_steps = max(8, int(round((a1_deg - a0_deg) / 2.2)))

    bm = bmesh.new()
    # Slot 0: brushed 18k champagne-gold inner ring band
    _append_chamfered_arc_to_bmesh(
        bm, r_in, r_mid_split, thick_gold, a0, a1, cx_l, cz_l, n_steps, mat_idx=0, bevel_w=0.0068,
    )
    # Slot 1: forged brushed-obsidian outer architectural collar
    _append_chamfered_arc_to_bmesh(
        bm, r_mid_split - 0.002, r_out, thick_obs, a0, a1, cx_l, cz_l, n_steps, mat_idx=1, bevel_w=0.0052,
    )

    me = bpy.data.meshes.new(name + "_M")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    ob.data.materials.append(mat_gold)
    ob.data.materials.append(mat_obs)
    ob.location = hide_loc.copy()
    ob.hide_render = True
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    try:
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35.0), keep_sharp_edges=True)
    except Exception:
        pass
    ob.select_set(False)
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
    max_balls = int(d["max_balls"])
    r_in = float(d["r_in"])
    r_out = float(d["r_out"])
    ring_y_center = float(d["ring_y_center"])
    stage_y = float(d["stage_y"])
    n_shards = int(d["n_shards"])
    shatter_frame = int(d["shatter_frame"])
    hero_stills = d["hero_stills"]

    gen_palette_hex = [str(h) for h in d["gen_palette_hex"]]
    gen_col_lin = [sk.hex_lin(h) for h in gen_palette_hex]

    ball_pos = d["ball_pos"]
    ball_rad = d["ball_rad"]
    ball_gen = d["ball_gen"]
    ball_flash = d["ball_flash"]
    ball_count = d["ball_count"]

    ring_jitter = d["ring_jitter"]
    ring_stress = d["ring_stress"]
    ring_flash = d["ring_flash"]
    ring_rot = d["ring_rot"]

    shard_a0_deg = d["shard_a0_deg"]
    shard_a1_deg = d["shard_a1_deg"]
    shard_split_deg = d["shard_split_deg"]
    shard_centroid_local = d["shard_centroid_local"]
    shard_pos = d["shard_pos"]
    shard_rot = d["shard_rot"]
    shard_ember = d["shard_ember"]

    wave_t = d["wave_t"]
    wave_x = d["wave_x"]
    wave_z = d["wave_z"]
    wave_r0 = d["wave_r0"]
    wave_r1 = d["wave_r1"]
    wave_dur = d["wave_dur"]
    wave_kind = d["wave_kind"]

    sp_t = d["sp_t"]
    sp_x = d["sp_x"]
    sp_z = d["sp_z"]
    sp_vx = d["sp_vx"]
    sp_vz = d["sp_vz"]
    sp_r = d["sp_r"]
    sp_life = d["sp_life"]
    sp_kind = d["sp_kind"]

    frames_to_render = parse_frames(frames_spec, mode, n_frames, hero_stills)
    if not frames_to_render:
        print("[double_2d/scene] No frames selected; exiting.", flush=True)
        return

    # Clip-free Y-layering (camera at y=-12.0 looking toward +Y):
    #   StageBackplate y=+0.165, StageGroove front y=+0.1497
    #   MainRing y_center=+0.076, thick=0.142 -> [+0.005, +0.147]
    #   Marbles: smooth cabochon depth tangent to back plane y=+0.147 -> front >= -0.031
    #   Shockwaves y=-0.038, Sparks y=-0.044 -> 100% clear of all marbles, ring & stage!
    RING_THICK_GOLD = 0.142
    RING_THICK_OBS = 0.126
    R_MID_SPLIT = r_in + (r_out - r_in) * 0.68  # inner 41mm 18k gold + outer 19mm forged obsidian!
    WAVE_Y = -0.038
    SPARK_Y = -0.044
    HIDE_LOC = Vector((0.0, -25.0, 0.0))

    # 1) Fresh Scene + Elevated-2.5D Fast Cycles OptiX + OIDN GPU (`obsidian_gold`)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    spec = e2d.configure_fast_2d_render(
        sc,
        theme_name="obsidian_gold",
        mode=mode,
        spp=spp,
        res=(1080, 1920),
        fps=fps,
    )
    sc.render.use_overwrite = True
    sc.render.use_placeholder = False

    # 2) Honed Obsidian Stage + Machined Shadow Groove + 4-Piece Raking Softbox Rig + 95mm Camera
    e2d.setup_2d_stage(
        sc,
        theme_name="obsidian_gold",
        arena_shape="circle",
        arena_radius=1.03,
        stage_y=stage_y,
        groove_depth=0.018,
        cam_lens=95.0,
        cam_dist=12.0,
        shift_y=0.030,
        local_dir=LAB_DIR,
    )

    # 3) Materials: 18k Champagne Gold + Forged Brushed Obsidian + Hairline Fracture Glow
    m_ring_gold = e2d.mat_anodized_metal_fast(
        "GoldArenaRing",
        spec.metal_base_hex,
        spec.metal_edge_hex,
        r_range=spec.metal_rough,
        anisotropy=0.68,
        radial=True,
    )
    ring_stress_val, ring_flash_val = _wire_stress_and_flash(
        m_ring_gold, glow_hex="#FFBA42", crack_scale=11.5, crack_width=0.052, uniform_ember=False,
    )

    m_ring_obs = e2d.mat_anodized_metal_fast(
        "ObsidianArenaCollar",
        "#1B202B",
        "#48546B",
        r_range=(0.20, 0.29),
        anisotropy=0.60,
        radial=True,
    )
    obs_stress_val, obs_flash_val = _wire_stress_and_flash(
        m_ring_obs, glow_hex="#FFA83A", crack_scale=12.0, crack_width=0.048, uniform_ember=False,
    )

    m_shard_gold = e2d.mat_anodized_metal_fast(
        "GoldShard",
        spec.metal_base_hex,
        spec.metal_edge_hex,
        r_range=spec.metal_rough,
        anisotropy=0.65,
        radial=False,
    )
    shard_gold_ember, _ = _wire_stress_and_flash(m_shard_gold, glow_hex="#FFBC46", uniform_ember=True)

    m_shard_obs = e2d.mat_anodized_metal_fast(
        "ObsidianShard",
        "#1B202B",
        "#48546B",
        r_range=(0.20, 0.29),
        anisotropy=0.58,
        radial=False,
    )
    shard_obs_ember, _ = _wire_stress_and_flash(m_shard_obs, glow_hex="#FFA63A", uniform_ember=True)

    m_crack = sk.mat_emissive_filament("MoltenFractureSeam", sk.hex_lin("#FFD26E"), strength=0.0)
    crack_em_node = next(n for n in m_crack.node_tree.nodes if n.type == "EMISSION")

    # 4) Main Two-Tone Chamfered Obsidian-Gold Ring + 16 Aligned Hairline Fracture Seams
    ring_root = bpy.data.objects.new("MainRingRoot", None)
    ring_root.location = Vector((0.0, 0.0, 0.0))
    sc.collection.objects.link(ring_root)

    main_ring_gold = e2d.make_chamfered_c_ring(
        sc,
        "MainRing_Gold",
        r_in=r_in,
        r_out=R_MID_SPLIT,
        thick=RING_THICK_GOLD,
        gap_deg=0.0,
        mat=m_ring_gold,
        y_center=ring_y_center,
        segs=128,
        bevel_w=0.0068,
    )
    main_ring_gold.parent = ring_root

    main_ring_obs = e2d.make_chamfered_c_ring(
        sc,
        "MainRing_Obsidian",
        r_in=R_MID_SPLIT - 0.002,
        r_out=r_out,
        thick=RING_THICK_OBS,
        gap_deg=0.0,
        mat=m_ring_obs,
        y_center=ring_y_center,
        segs=128,
        bevel_w=0.0052,
    )
    main_ring_obs.parent = ring_root

    # 16 hairline molten-gold fracture seams aligned 1:1 with the 16 shard fracture boundaries!
    crack_obs: list[bpy.types.Object] = []
    crack_y = ring_y_center - RING_THICK_GOLD * 0.5 - 0.0008
    for idx, ang_deg in enumerate(shard_split_deg):
        a = math.radians(float(ang_deg))
        bm = bmesh.new()
        hw = 0.0028
        hy = 0.0020
        pts = [
            (r_in + 0.003, 0.0),
            (r_in + (r_out - r_in) * 0.35, 0.0036 if idx % 2 == 0 else -0.0036),
            (r_in + (r_out - r_in) * 0.70, -0.0032 if idx % 2 == 0 else 0.0032),
            (r_out - 0.003, 0.0),
        ]
        ca, sa = math.cos(a), math.sin(a)
        tx, tz = -sa, ca
        loops = []
        for rr, off in pts:
            px_c = rr * ca + off * tx
            pz_c = rr * sa + off * tz
            v0 = bm.verts.new((px_c - hw * tx, crack_y - hy, pz_c - hw * tz))
            v1 = bm.verts.new((px_c + hw * tx, crack_y - hy, pz_c + hw * tz))
            v2 = bm.verts.new((px_c + hw * tx, crack_y + hy, pz_c + hw * tz))
            v3 = bm.verts.new((px_c - hw * tx, crack_y + hy, pz_c - hw * tz))
            loops.append((v0, v1, v2, v3))
        for j in range(len(loops) - 1):
            p0, p1 = loops[j], loops[j + 1]
            for q in range(4):
                qn = (q + 1) % 4
                bm.faces.new((p0[q], p0[qn], p1[qn], p1[q]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me_c = bpy.data.meshes.new(f"Crack_{idx:02d}_M")
        bm.to_mesh(me_c)
        bm.free()
        c_ob = bpy.data.objects.new(f"Crack_{idx:02d}", me_c)
        sc.collection.objects.link(c_ob)
        c_ob.data.materials.append(m_crack)
        c_ob.parent = ring_root
        c_ob.visible_shadow = False
        c_ob.hide_render = True
        crack_obs.append(c_ob)

    # 5) Pre-Built 16 Matching Two-Tone Chamfered Obsidian-Gold Arc Shards (Zero Rebuild!)
    shard_obs: list[bpy.types.Object] = []
    for k in range(n_shards):
        sh = make_two_tone_arc_shard(
            sc,
            f"Shard_{k:02d}",
            r_in=r_in,
            r_mid_split=R_MID_SPLIT,
            r_out=r_out,
            thick_gold=RING_THICK_GOLD,
            thick_obs=RING_THICK_OBS,
            a0_deg=float(shard_a0_deg[k]),
            a1_deg=float(shard_a1_deg[k]),
            cx_l=float(shard_centroid_local[k, 0]),
            cz_l=float(shard_centroid_local[k, 1]),
            mat_gold=m_shard_gold,
            mat_obs=m_shard_obs,
            hide_loc=HIDE_LOC,
        )
        shard_obs.append(sh)

    # 6) FAST 128-MARBLE POOL (1 Shared Unit Smooth Icosphere + 1 Shared ObjectInfo Ceramic Mat!)
    bm_mb = bmesh.new()
    bmesh.ops.create_icosphere(bm_mb, subdivisions=3, radius=1.0)
    me_marble = bpy.data.meshes.new("SharedGoldMarble_M")
    bm_mb.to_mesh(me_marble)
    bm_mb.free()
    me_marble.polygons.foreach_set("use_smooth", [True] * len(me_marble.polygons))
    m_marble = mat_instanced_gold_marble("SharedGoldMarble_Mat")
    me_marble.materials.append(m_marble)

    marble_obs: list[bpy.types.Object] = []
    for i in range(max_balls):
        mob = bpy.data.objects.new(f"Marble_{i:03d}", me_marble)
        sc.collection.objects.link(mob)
        mob.location = HIDE_LOC.copy()
        mob.scale = (0.0001, 0.0001, 0.0001)
        mob.color = (gen_col_lin[0][0], gen_col_lin[0][1], gen_col_lin[0][2], 0.16)
        mob.hide_render = True
        marble_obs.append(mob)

    # 7) Pre-Allocated Shockwave Ring Pool (12 Instanced Rings, 1 Shared ObjectInfo Emissive Mat!)
    POOL_SW = 12
    sw_proto = e2d.make_shockwave_ring(
        sc, "Shockwave_00", radius=1.0, tube_r=0.014,
        loc=(0.0, WAVE_Y, 0.0), hex_col="#FFE298", strength=1.0,
    )
    me_sw = sw_proto.data
    m_sw_inst = mat_instanced_emissive("ShockwaveInst_Mat", max_strength=4.2)
    me_sw.materials.clear()
    me_sw.materials.append(m_sw_inst)
    sw_proto.location = HIDE_LOC.copy()
    sw_proto.hide_render = True
    sw_pool: list[bpy.types.Object] = [sw_proto]
    for si in range(1, POOL_SW):
        sob = bpy.data.objects.new(f"Shockwave_{si:02d}", me_sw)
        sc.collection.objects.link(sob)
        sob.location = HIDE_LOC.copy()
        sob.visible_shadow = False
        sob.hide_render = True
        sw_pool.append(sob)

    wave_cols = (
        sk.hex_lin("#FFD06A"),  # 0: split gold shockwave
        sk.hex_lin("#FFE59C"),  # 1: doubling milestone radiant gold
        sk.hex_lin("#FFF4D2"),  # 2: shatter supernova ivory-gold
    )

    # 8) Pre-Allocated Micro-Spark Pool (64 Instanced Icospheres, 1 Shared Mesh + 1 ObjectInfo Mat!)
    POOL_SP = 64
    bm_sp = bmesh.new()
    bmesh.ops.create_icosphere(bm_sp, subdivisions=1, radius=1.0)
    me_sp = bpy.data.meshes.new("MicroSparkInst_M")
    bm_sp.to_mesh(me_sp)
    bm_sp.free()
    me_sp.polygons.foreach_set("use_smooth", [True] * len(me_sp.polygons))
    m_sp_inst = mat_instanced_emissive("MicroSparkInst_Mat", max_strength=4.8)
    me_sp.materials.append(m_sp_inst)

    sp_pool: list[bpy.types.Object] = []
    for pi in range(POOL_SP):
        pob = bpy.data.objects.new(f"Spark_{pi:02d}", me_sp)
        sc.collection.objects.link(pob)
        pob.location = HIDE_LOC.copy()
        pob.scale = (0.005, 0.005, 0.005)
        pob.visible_shadow = False
        pob.hide_render = True
        sp_pool.append(pob)

    sp_cols = (
        sk.hex_lin("#FFC44D"),  # 0: burnished gold spark
        sk.hex_lin("#FFF2D2"),  # 1: bright ivory-pearl glint
        sk.hex_lin("#FF825C"),  # 2: luminous coral-amber ember
    )

    # -----------------------------------------------------------------------
    # 5. Per-Frame Transform & Material Update (Zero Geometry Rebuild!)
    # -----------------------------------------------------------------------

    def update_frame(fr: int) -> None:
        tv = fr / float(fps)
        stress = float(ring_stress[fr])
        r_fl = float(ring_flash[fr])

        # --- A) 128 Pooled Glossy Gold-Amber-Ivory Ceramic Marbles ---
        for i in range(max_balls):
            rad = float(ball_rad[fr, i])
            mob = marble_obs[i]
            if rad <= 1e-4:
                mob.hide_render = True
                mob.scale = (0.0001, 0.0001, 0.0001)
                mob.location = HIDE_LOC
                continue
            mob.hide_render = False
            px = float(ball_pos[fr, i, 0])
            pz = float(ball_pos[fr, i, 1])
            # Smooth cabochon Y-depth tangent to back-plane y = +0.147 -> identical crisp contact shadows!
            ry = rad / math.sqrt(1.0 + (rad / 0.125) ** 2)
            yb = (stage_y - 0.018) - ry
            mob.location = Vector((px, yb, pz))
            mob.scale = (rad, ry, rad)

            g_i = int(np.clip(ball_gen[fr, i], 0, len(gen_col_lin) - 1))
            fl_i = float(ball_flash[fr, i])
            c_lin = gen_col_lin[g_i]
            # Luminous ceramic sheen ramps subtly with generation, flashes brightly on split/shatter!
            glow_a = 0.14 + 0.07 * (g_i / 7.0) + 0.62 * fl_i + 0.22 * stress
            mob.color = (c_lin[0], c_lin[1], c_lin[2], float(min(1.35, glow_a)))

        # --- B) Main Two-Tone Obsidian-Gold Ring <-> 16 Shattered Arc Shards Swap! ---
        if fr < shatter_frame:
            jx = float(ring_jitter[fr, 0])
            jz = float(ring_jitter[fr, 1])
            r_ang = float(ring_rot[fr])
            main_ring_gold.hide_render = False
            main_ring_obs.hide_render = False
            ring_root.location = Vector((jx, 0.0, jz))
            ring_root.rotation_euler = (0.0, -r_ang, 0.0)

            ring_stress_val.outputs[0].default_value = float(stress * 4.4)
            ring_flash_val.outputs[0].default_value = float(r_fl * 1.15 + stress * 0.45)
            obs_stress_val.outputs[0].default_value = float(stress * 3.8)
            obs_flash_val.outputs[0].default_value = float(r_fl * 0.55 + stress * 0.30)

            crack_str = max(0.0, (stress - 0.10) / 0.90) ** 1.20 * 6.5
            crack_em_node.inputs["Strength"].default_value = float(crack_str)
            c_vis = crack_str > 0.05
            for cob in crack_obs:
                cob.hide_render = not c_vis

            for sh in shard_obs:
                sh.hide_render = True
                sh.location = HIDE_LOC
        else:
            main_ring_gold.hide_render = True
            main_ring_obs.hide_render = True
            ring_root.location = HIDE_LOC
            ring_stress_val.outputs[0].default_value = 0.0
            ring_flash_val.outputs[0].default_value = 0.0
            obs_stress_val.outputs[0].default_value = 0.0
            obs_flash_val.outputs[0].default_value = 0.0
            crack_em_node.inputs["Strength"].default_value = 0.0
            for cob in crack_obs:
                cob.hide_render = True

            emb = float(shard_ember[fr])
            shard_gold_ember.outputs[0].default_value = float(emb * 2.4)
            shard_obs_ember.outputs[0].default_value = float(emb * 1.8)
            for k, sh in enumerate(shard_obs):
                sh.hide_render = False
                sh.location = Vector((
                    float(shard_pos[fr, k, 0]),
                    float(shard_pos[fr, k, 1]),
                    float(shard_pos[fr, k, 2]),
                ))
                sh.rotation_euler = (
                    float(shard_rot[fr, k, 0]),
                    float(shard_rot[fr, k, 1]),
                    float(shard_rot[fr, k, 2]),
                )

        # --- C) Active Localized & Shatter Shockwave Rings (up to 12 simultaneously) ---
        active_sw: list[tuple[float, float, float, float, float, float, int]] = []
        idx_w = int(np.searchsorted(wave_t, tv, side="right")) - 1
        k_scan = idx_w
        while k_scan >= 0 and (tv - float(wave_t[k_scan])) < 0.85 and len(active_sw) < POOL_SW:
            age = tv - float(wave_t[k_scan])
            wdur = float(wave_dur[k_scan])
            if 0.0 <= age < wdur:
                active_sw.append((
                    age, wdur,
                    float(wave_x[k_scan]), float(wave_z[k_scan]),
                    float(wave_r0[k_scan]), float(wave_r1[k_scan]),
                    int(wave_kind[k_scan]),
                ))
            k_scan -= 1

        for slot_i, sob in enumerate(sw_pool):
            if slot_i < len(active_sw):
                age, wdur, wx, wz, wr0, wr1, wk = active_sw[slot_i]
                u = age / max(wdur, 1e-4)
                rad_now = wr0 + (wr1 - wr0) * (1.0 - (1.0 - u) ** 2.3)
                fade = (1.0 - u) ** 1.85
                c_w = wave_cols[min(len(wave_cols) - 1, wk)]
                amp = 1.00 if wk == 2 else (0.78 if wk == 1 else 0.52)
                sob.hide_render = False
                sob.location = Vector((wx, WAVE_Y, wz))
                sob.scale = (rad_now, max(0.22, 1.0 - 0.68 * u), rad_now)
                sob.color = (c_w[0], c_w[1], c_w[2], float(amp * fade))
            else:
                sob.hide_render = True
                sob.location = HIDE_LOC

        # --- D) Active Micro-Spark Droplets (up to 64 simultaneously, newest take priority!) ---
        alive_mask = (sp_t <= tv) & (tv < (sp_t + sp_life))
        alive_idx = np.nonzero(alive_mask)[0]
        used_sp = 0
        for s_id in alive_idx[::-1]:
            if used_sp >= POOL_SP:
                break
            age = tv - float(sp_t[s_id])
            life = float(sp_life[s_id])
            u = age / max(life, 1e-4)
            drag = (1.0 - math.exp(-age * 2.2)) / 2.2
            sx = float(sp_x[s_id]) + float(sp_vx[s_id]) * drag
            sz = float(sp_z[s_id]) + float(sp_vz[s_id]) * drag - 0.5 * 1.15 * (age * age)
            sr = float(sp_r[s_id]) * max(0.08, 1.0 - 0.85 * u)
            sk_i = int(np.clip(sp_kind[s_id], 0, len(sp_cols) - 1))
            c_sp = sp_cols[sk_i]
            fade = (1.0 - u) ** 1.45

            pob = sp_pool[used_sp]
            pob.hide_render = False
            pob.location = Vector((sx, SPARK_Y, sz))
            pob.scale = (sr, sr, sr)
            pob.color = (c_sp[0], c_sp[1], c_sp[2], float(0.92 * fade))
            used_sp += 1

        for j in range(used_sp, POOL_SP):
            sp_pool[j].hide_render = True
            sp_pool[j].location = HIDE_LOC

    # -----------------------------------------------------------------------
    # 6. Persistent-Data Resumable Render Loop
    # -----------------------------------------------------------------------
    print(
        f"[double_2d/scene] theme=obsidian_gold mode={mode} spp={sc.cycles.samples} "
        f"res={sc.render.resolution_x}x{sc.render.resolution_y} ({sc.render.resolution_percentage}%) "
        f"rendering {len(frames_to_render)} frames...",
        flush=True,
    )

    for idx, fr in enumerate(frames_to_render):
        fname = f"still_{idx + 1:02d}_f{fr:04d}.png" if mode == "still" else f"f_{fr:04d}.png"
        out_png = os.path.join(out_dir, fname)
        if os.path.exists(out_png) and os.path.getsize(out_png) > 1024:
            print(f"skip existing {fname}", flush=True)
            continue
        t0 = time.time()
        update_frame(fr)
        sc.render.filepath = out_png
        bpy.ops.render.render(write_still=True)
        dt = time.time() - t0
        print(f"rendered {fname} (t={fr / fps:.2f}s, balls={int(ball_count[fr])}) in {dt:.2f}s", flush=True)


if __name__ == "__main__":
    main()
