r"""Blazing-Fast Elevated-2.5D Cycles Scene for `infect_2d`
("1 red vs 60 blue — can one survive?", 35.0s @ 60fps, `travertine_studio`).

CLI (exact studio standard):
    blender.exe -b --factory-startup --python-exit-code 1 \
      -P scene.py -- <sim.npz> <out_dir> <mode:still|rough|final> <frame_spec:0-N|csv|hero> [samples]

Architecture & Performance (< 0.9 s/frame @ 40 spp OIDN GPU, 1080x1920):
  - Sunlit Roman travertine plaster stage (`e2d.setup_2d_stage(..., theme_name="travertine_studio")`)
    + machined recessed circular shadow groove (`arena_radius=1.04`) + 95mm straight-on telephoto
    camera (`cam_lens=95.0, cam_dist=12.0, shift_y=0.030`).
  - Full 360° sleek matte-obsidian chamfered arena ring (`e2d.make_chamfered_c_ring`, `gap_deg=0.0`,
    `r_in=1.000, r_out=1.080`) with F82 Gabor-brushed anodized dark-obsidian shader + subtle
    additive terracotta impact rim glow.
  - 61 glossy lacquered ceramic marbles (60 cobalt `#34609E` + Patient Zero terracotta-crimson
    `#D64531`) sharing ONE smooth icosphere mesh + ONE `ShaderNodeObjectInfo` ceramic glaze
    material for seamless real-time Cobalt -> Terracotta-Crimson conversion with a juicy ignition
    pop & ZERO per-frame geometry rebuilds!
  - Daylight-safe Transparent-to-Emission halos (NEVER darken on sunlit travertine!):
      * Patient Zero subtle crimson halo ring
      * Crisp dual-ring cobalt survival halo around the Last Remaining Cobalt Marble (`blue == 1`),
        pulsing tightly during hair-raising near-misses!
      * Pre-allocated 16-ring shockwave pool (brief 0.25s crimson conversion ripples + grand
        concentric terracotta-gold shockwave at 100% INFECTED) + 64-droplet ceramic spark pool.
  - STRICTLY ZERO ShaderNodeBevel, ZERO VolumeScatter, ZERO Random-Walk SSS.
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
            "Usage: blender -b --factory-startup --python-exit-code 1 -P scene.py -- "
            "<sim.npz> <out_dir> <mode:still|rough|final> <frame_spec:0-N|csv|hero> [samples]"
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
    frame_spec = argv[3]
    spp = int(argv[4]) if len(argv) > 4 else None
    return sim_path, out_dir, mode, frame_spec, spp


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
# 2. Fast Tactile Daylight-Safe Materials (ZERO Bevel / Volume / SSS!)
# ---------------------------------------------------------------------------

def mat_instanced_ceramic(name: str = "InfectCeramicInst") -> bpy.types.Material:
    """Single ultra-fast lacquered kiln-ceramic shader shared by all 61 marbles.

    Driven per-object via `ob.color = (R_lin, G_lin, B_lin, glow_alpha)`:
      - `ObjectInfo.Color` -> Base Color + subtle Emission Color (switches cleanly Cobalt -> Terracotta!)
      - `ObjectInfo.Alpha` -> Conversion ignition pulse / Patient Zero warmth / Last Survivor sheen
      - `ObjectInfo.Random` -> Subtle per-marble kiln-glaze roughness micro-variation (0.055..0.105).
    """
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    bs = N["Principled BSDF"]
    bs.inputs["Metallic"].default_value = 0.0
    bs.inputs["IOR"].default_value = 1.50
    bs.inputs["Coat Weight"].default_value = 0.94
    bs.inputs["Coat Roughness"].default_value = 0.022
    bs.inputs["Specular IOR Level"].default_value = 0.56
    if "Diffuse Roughness" in bs.inputs:
        bs.inputs["Diffuse Roughness"].default_value = 0.22

    oi = N.new("ShaderNodeObjectInfo")
    L.new(oi.outputs["Color"], bs.inputs["Base Color"])
    L.new(oi.outputs["Color"], bs.inputs["Emission Color"])

    # Subtle per-marble kiln-glaze micro-roughness (replicates e2d.mat_ceramic look at 61x speed!)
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
    ns.inputs["Scale"].default_value = 6.0
    ns.inputs["Detail"].default_value = 4.0
    L.new(add_v.outputs["Vector"], ns.inputs["Vector"])

    mr = N.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs["From Min"].default_value = 0.25
    mr.inputs["From Max"].default_value = 0.75
    mr.inputs["To Min"].default_value = 0.055
    mr.inputs["To Max"].default_value = 0.105
    L.new(ns.outputs["Fac"], mr.inputs["Value"])
    L.new(mr.outputs["Result"], bs.inputs["Roughness"])

    # Crisp Fresnel-weighted subtle emission driven by ObjectInfo.Alpha
    lw = N.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.28
    pw = N.new("ShaderNodeMath")
    pw.operation = "POWER"
    pw.inputs[1].default_value = 1.75
    L.new(lw.outputs["Facing"], pw.inputs[0])

    add_rim = N.new("ShaderNodeMath")
    add_rim.operation = "ADD"
    add_rim.inputs[1].default_value = 0.45
    L.new(pw.outputs["Value"], add_rim.inputs[0])

    mul_em = N.new("ShaderNodeMath")
    mul_em.operation = "MULTIPLY"
    L.new(add_rim.outputs["Value"], mul_em.inputs[0])
    L.new(oi.outputs["Alpha"], mul_em.inputs[1])

    mul_gain = N.new("ShaderNodeMath")
    mul_gain.operation = "MULTIPLY"
    mul_gain.inputs[1].default_value = 1.35
    L.new(mul_em.outputs["Value"], mul_gain.inputs[0])
    L.new(mul_gain.outputs["Value"], bs.inputs["Emission Strength"])
    return mat


def mat_transparent_luminous_ring(name: str, emission_strength: float = 2.4) -> bpy.types.Material:
    """Daylight-safe transparent-mixed emissive shader for shockwaves & halos on sunlit travertine.

    Unlike raw Emission (which turns black at low strength on cream travertine!), blending
    Transparent BSDF <-> Emission by `ObjectInfo.Alpha` makes rings dissolve seamlessly into
    sunlit plaster while bypassing shadow rays completely!
    """
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    N.clear()

    out = N.new("ShaderNodeOutputMaterial")
    oi = N.new("ShaderNodeObjectInfo")
    tr = N.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)

    em = N.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = float(emission_strength)
    L.new(oi.outputs["Color"], em.inputs["Color"])

    cl_a = N.new("ShaderNodeClamp")
    cl_a.inputs["Min"].default_value = 0.0
    cl_a.inputs["Max"].default_value = 1.0
    L.new(oi.outputs["Alpha"], cl_a.inputs["Value"])

    mx_vis = N.new("ShaderNodeMixShader")
    L.new(cl_a.outputs["Result"], mx_vis.inputs["Fac"])
    L.new(tr.outputs["BSDF"], mx_vis.inputs[1])
    L.new(em.outputs["Emission"], mx_vis.inputs[2])

    lp = N.new("ShaderNodeLightPath")
    mx_sh = N.new("ShaderNodeMixShader")
    L.new(lp.outputs["Is Shadow Ray"], mx_sh.inputs["Fac"])
    L.new(mx_vis.outputs["Shader"], mx_sh.inputs[1])
    L.new(tr.outputs["BSDF"], mx_sh.inputs[2])
    L.new(mx_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def mat_obsidian_ring_with_flash(spec: e2d.Theme2DSpec) -> tuple[bpy.types.Material, bpy.types.Node]:
    """Sleek matte-obsidian F82 Gabor-brushed metal ring with subtle terracotta impact flash."""
    mat = e2d.mat_anodized_metal_fast(
        "ObsidianArenaRingMat",
        base_hex="#23272F",
        edge_hex="#545D6D",
        r_range=(0.20, 0.28),
        anisotropy=0.62,
        gabor_scale=95.0,
        bump_s=0.014,
        radial=True,
    )
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    out = next(n for n in N if n.type == "OUTPUT_MATERIAL")
    old_link = out.inputs["Surface"].links[0]
    bsdf_sock = old_link.from_socket
    L.remove(old_link)

    em = N.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = sk.rgba(sk.hex_lin("#E05A3E"))
    em.inputs["Strength"].default_value = 0.0

    add_sh = N.new("ShaderNodeAddShader")
    L.new(bsdf_sock, add_sh.inputs[0])
    L.new(em.outputs["Emission"], add_sh.inputs[1])
    L.new(add_sh.outputs["Shader"], out.inputs["Surface"])
    return mat, em


# ---------------------------------------------------------------------------
# 3. Main Scene Construction & Persistent-Data Render Loop
# ---------------------------------------------------------------------------

def main() -> None:
    sim_path, out_dir, mode, frame_spec, spp_arg = parse_cli()
    os.makedirs(out_dir, exist_ok=True)

    d = np.load(sim_path)
    fps = int(d["fps"])
    n_frames = int(d["n_frames"])
    n_balls = int(d["n_balls"])
    r_arena = float(d["r_arena"])
    radii = d["radii"]
    pos_all = d["pos"]
    is_red_all = d["is_red"]
    t_infect = d["t_infect"]
    blue_count_all = d["blue_count"]
    survivor_id_all = d["survivor_id"]
    survivor_clear_all = d["survivor_clearance"]
    ring_flash_all = d["ring_flash"]
    t_all_red = float(d["t_all_red"])
    hero_stills = d["hero_stills"]

    wave_t = d["wave_t"]
    wave_x = d["wave_x"]
    wave_z = d["wave_z"]
    wave_max_r = d["wave_max_r"]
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

    # Color constants (linear RGB for Blender ObjectInfo)
    col_blue = sk.hex_lin("#34609E")       # Crisp gallery cobalt ceramic
    col_red = sk.hex_lin("#D64531")        # Vibrant terracotta-crimson ceramic
    col_zero = sk.hex_lin("#DF3D2A")       # Patient Zero signature crimson
    col_flash = sk.hex_lin("#FF8B5E")      # Brief warm terracotta conversion flash
    col_surv_out = sk.hex_lin("#2B78E4")   # Crisp cobalt survival halo outer
    col_surv_in = sk.hex_lin("#7EC2FF")    # Crisp sky-cobalt survival halo inner
    col_gold = sk.hex_lin("#DDA026")       # Rich burnished gold concentric wave
    col_terra_hi = sk.hex_lin("#E05436")   # Grand terracotta concentric ring

    wave_cols = {
        0: sk.hex_lin("#E04632"),          # KIND_CONVERT (crimson shockwave)
        1: sk.hex_lin("#D64531"),          # KIND_GRAND_1 (capture burst)
        2: col_terra_hi,                   # KIND_GRAND_2 (grand terracotta ring)
        3: col_gold,                       # KIND_GRAND_3 (grand gold ring)
    }

    # Exact shallow-relief 2.5D Y layering (ZERO clipping with travertine backplate!)
    STAGE_Y = 0.145
    RING_THICK = 0.124
    RING_Y_CENTER = 0.070                  # front y=0.008 .. back y=0.132 (nested in groove @ 0.130!)
    HALO_Y = 0.044
    WAVE_Y = 0.036
    SPARK_Y = 0.028
    HIDE_LOC = Vector((0.0, -25.0, 0.0))

    # -----------------------------------------------------------------------
    # A) Stage, Lighting & Camera (`travertine_studio`)
    # -----------------------------------------------------------------------
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    spec = e2d.configure_fast_2d_render(
        sc,
        theme_name="travertine_studio",
        mode=mode,
        spp=spp_arg,
        res=(1080, 1920),
        fps=fps,
    )
    e2d.setup_2d_stage(
        sc,
        theme_name="travertine_studio",
        arena_shape="circle",
        arena_radius=r_arena + 0.040,
        stage_y=STAGE_Y,
        groove_depth=0.018,
        cam_lens=95.0,
        cam_dist=12.0,
        shift_y=0.030,
    )

    # -----------------------------------------------------------------------
    # B) Full 360° Sleek Matte-Obsidian Chamfered Arena Ring (`R_arena=1.00`)
    # -----------------------------------------------------------------------
    m_ring, ring_em = mat_obsidian_ring_with_flash(spec)
    e2d.make_chamfered_c_ring(
        sc,
        "ObsidianArenaRing",
        r_in=r_arena,
        r_out=r_arena + 0.080,
        thick=RING_THICK,
        gap_deg=0.0,
        mat=m_ring,
        y_center=RING_Y_CENTER,
        segs=128,
        bevel_w=0.008,
    )

    # -----------------------------------------------------------------------
    # C) 61 Glossy Ceramic Marbles (Shared Smooth Icosphere + ObjectInfo!)
    # -----------------------------------------------------------------------
    bm_m = bmesh.new()
    bmesh.ops.create_icosphere(bm_m, subdivisions=4, radius=1.0)
    me_marble = bpy.data.meshes.new("CeramicMarbleInst_M")
    bm_m.to_mesh(me_marble)
    bm_m.free()
    me_marble.polygons.foreach_set("use_smooth", [True] * len(me_marble.polygons))

    m_ceramic = mat_instanced_ceramic("InfectCeramicInst_Mat")
    me_marble.materials.append(m_ceramic)

    marble_obs: list[bpy.types.Object] = []
    for i in range(n_balls):
        mob = bpy.data.objects.new(f"Marble_{i:02d}", me_marble)
        sc.collection.objects.link(mob)
        ri = float(radii[i])
        mob.scale = (ri, ri, ri)
        mob.location = Vector((0.0, STAGE_Y - ri - 0.002, 0.0))
        c0 = col_zero if i == 0 else col_blue
        mob.color = (c0[0], c0[1], c0[2], 0.16 if i == 0 else 0.0)
        marble_obs.append(mob)

    # -----------------------------------------------------------------------
    # D) Patient Zero Crimson Halo + Last Survivor Crisp Cobalt Survival Halo
    # -----------------------------------------------------------------------
    m_halo = mat_transparent_luminous_ring("LuminousHalo_Mat", emission_strength=2.3)

    # Build unit shockwave torus template via elevated_2d_kit.make_shockwave_ring, then share mesh!
    pz_halo = e2d.make_shockwave_ring(
        sc, "PatientZeroHalo", radius=1.0, tube_r=0.055,
        loc=(0.0, HALO_Y, 0.0), hex_col="#DF3D2A", strength=2.2,
    )
    pz_halo.data.materials.clear()
    pz_halo.data.materials.append(m_halo)
    pz_halo.color = (col_zero[0], col_zero[1], col_zero[2], 0.52)

    surv_outer = e2d.make_shockwave_ring(
        sc, "SurvivorHaloOuter", radius=1.0, tube_r=0.052,
        loc=(0.0, -25.0, 0.0), hex_col="#2B78E4", strength=2.4,
    )
    surv_outer.data.materials.clear()
    surv_outer.data.materials.append(m_halo)
    surv_outer.hide_render = True

    surv_inner = e2d.make_shockwave_ring(
        sc, "SurvivorHaloInner", radius=1.0, tube_r=0.042,
        loc=(0.0, -25.0, 0.0), hex_col="#7EC2FF", strength=2.6,
    )
    surv_inner.data.materials.clear()
    surv_inner.data.materials.append(m_halo)
    surv_inner.hide_render = True

    # -----------------------------------------------------------------------
    # E) Pre-Allocated Shockwave Pool (16 Rings) & Micro-Spark Pool (64 Dots)
    # -----------------------------------------------------------------------
    m_wave = mat_transparent_luminous_ring("ShockwaveInst_Mat", emission_strength=2.5)
    wave_proto = e2d.make_shockwave_ring(
        sc, "ShockwaveProto", radius=1.0, tube_r=0.022,
        loc=(0.0, -25.0, 0.0), hex_col="#E04632", strength=2.5,
    )
    me_wave = wave_proto.data
    me_wave.materials.clear()
    me_wave.materials.append(m_wave)
    bpy.data.objects.remove(wave_proto, do_unlink=True)

    POOL_SW = 16
    sw_pool: list[bpy.types.Object] = []
    for wi in range(POOL_SW):
        wob = bpy.data.objects.new(f"Shock_{wi:02d}", me_wave)
        sc.collection.objects.link(wob)
        wob.location = HIDE_LOC.copy()
        wob.visible_shadow = False
        wob.hide_render = True
        sw_pool.append(wob)

    bm_sp = bmesh.new()
    bmesh.ops.create_icosphere(bm_sp, subdivisions=2, radius=1.0)
    me_sp = bpy.data.meshes.new("SparkDotInst_M")
    bm_sp.to_mesh(me_sp)
    bm_sp.free()
    me_sp.polygons.foreach_set("use_smooth", [True] * len(me_sp.polygons))
    m_sp = mat_transparent_luminous_ring("SparkDotInst_Mat", emission_strength=2.2)
    me_sp.materials.append(m_sp)

    POOL_SP = 64
    sp_pool: list[bpy.types.Object] = []
    for si in range(POOL_SP):
        sob = bpy.data.objects.new(f"Spark_{si:02d}", me_sp)
        sc.collection.objects.link(sob)
        sob.location = HIDE_LOC.copy()
        sob.visible_shadow = False
        sob.hide_render = True
        sp_pool.append(sob)

    # -----------------------------------------------------------------------
    # F) Per-Frame Update Callback (Zero Geometry Rebuild!)
    # -----------------------------------------------------------------------
    def update_frame(fr: int) -> None:
        tv = fr / float(fps)
        bc = int(blue_count_all[fr])
        sid = int(survivor_id_all[fr])
        s_clr = float(survivor_clear_all[fr])

        # 1) Matte-Obsidian Arena Ring impact rim whisper
        r_fl = float(ring_flash_all[fr])
        ring_em.inputs["Strength"].default_value = float(r_fl * 0.55)

        # 2) 61 Glossy Ceramic Marbles (Cobalt -> Terracotta-Crimson conversion!)
        for i in range(n_balls):
            mob = marble_obs[i]
            px = float(pos_all[fr, i, 0])
            pz = float(pos_all[fr, i, 1])
            ri = float(radii[i])
            red_now = bool(is_red_all[fr, i])
            y_ball = STAGE_Y - ri - 0.002

            # Tactile elastic conversion pop over 0.18s + subtle survivor hero lift
            sc_mul = 1.0
            if i == 0:
                # Patient Zero subtle crimson warmth
                c_lin = col_zero
                glow_a = 0.20 + 0.06 * math.sin(2.0 * math.pi * 1.4 * tv)
                if t_all_red > 0.0 and tv > t_all_red:
                    glow_a *= math.exp(-(tv - t_all_red) * 0.45)
            elif red_now:
                age_inf = max(0.0, tv - float(t_infect[i]))
                if age_inf < 0.16:
                    u_f = age_inf / 0.16
                    # Smooth brief ember peak -> rich terracotta-crimson ceramic
                    flash_w = math.sin(math.pi * u_f) ** 1.4
                    c_lin = tuple(col_red[k] * (1.0 - 0.42 * flash_w) + col_flash[k] * (0.42 * flash_w) for k in range(3))
                    glow_a = 0.03 + 0.62 * flash_w
                    sc_mul = 1.0 + 0.12 * math.sin(math.pi * u_f) * math.exp(-1.8 * u_f)
                else:
                    c_lin = col_red
                    glow_a = 0.025
            else:
                c_lin = col_blue
                if bc == 1 and i == sid:
                    # Last Survivor subtle luminous cobalt presence + danger pulse on near-miss!
                    danger = max(0.0, min(1.0, (0.075 - s_clr) / 0.055))
                    glow_a = 0.14 + 0.24 * danger
                    sc_mul = 1.06 + 0.04 * danger
                else:
                    glow_a = 0.0

            mob.location = Vector((px, y_ball, pz))
            r_eff = ri * sc_mul
            mob.scale = (r_eff, r_eff, r_eff)
            mob.color = (c_lin[0], c_lin[1], c_lin[2], float(glow_a))

        # 3) Patient Zero Subtle Crimson Halo Ring
        pz_x, pz_z = float(pos_all[fr, 0, 0]), float(pos_all[fr, 0, 1])
        pz_fade = 1.0 if (t_all_red < 0.0 or tv < t_all_red) else max(0.0, math.exp(-(tv - t_all_red) * 0.65))
        if pz_fade > 0.03:
            pz_halo.hide_render = False
            breath = 1.0 + 0.065 * math.sin(2.0 * math.pi * 1.35 * tv)
            r_pz = 0.071 * breath
            pz_halo.location = Vector((pz_x, HALO_Y, pz_z))
            pz_halo.scale = (r_pz, 0.35, r_pz)
            pz_halo.color = (col_zero[0], col_zero[1], col_zero[2], float(0.46 * pz_fade))
        else:
            pz_halo.hide_render = True

        # 4) Crisp Glowing Cobalt Survival Halo around Last Remaining Cobalt Marble (`blue == 1`)
        if bc == 1 and sid >= 0:
            sx, sz = float(pos_all[fr, sid, 0]), float(pos_all[fr, sid, 1])
            danger = max(0.0, min(1.0, (0.075 - s_clr) / 0.055))
            pulse_hz = 2.4 + 2.8 * danger
            breath_s = 1.0 + (0.07 + 0.05 * danger) * math.sin(2.0 * math.pi * pulse_hz * tv)

            r_so = (0.076 + 0.010 * danger) * breath_s
            r_si = (0.058 + 0.004 * danger) * (2.0 - breath_s)
            surv_outer.hide_render = False
            surv_inner.hide_render = False
            surv_outer.location = Vector((sx, HALO_Y, sz))
            surv_outer.scale = (r_so, 0.35, r_so)
            surv_outer.color = (col_surv_out[0], col_surv_out[1], col_surv_out[2], float(0.68 + 0.26 * danger))

            surv_inner.location = Vector((sx, HALO_Y - 0.002, sz))
            surv_inner.scale = (r_si, 0.35, r_si)
            surv_inner.color = (col_surv_in[0], col_surv_in[1], col_surv_in[2], float(0.75 + 0.22 * danger))
        else:
            surv_outer.hide_render = True
            surv_inner.hide_render = True

        # 5) Active Infection & Grand Capture Shockwave Rings (up to 16 simultaneously!)
        if len(wave_t) > 0:
            dt_w = tv - wave_t
            act_w = np.where((dt_w >= 0.0) & (dt_w < wave_dur))[0]
            if len(act_w) > POOL_SW:
                act_w = act_w[-POOL_SW:]
        else:
            act_w = np.zeros(0, dtype=np.int64)

        for slot in range(POOL_SW):
            wob = sw_pool[slot]
            if slot < len(act_w):
                idx_w = int(act_w[slot])
                u = float((tv - float(wave_t[idx_w])) / max(1e-4, float(wave_dur[idx_w])))
                ease = 1.0 - (1.0 - u) ** 2.3
                w_kind = int(wave_kind[idx_w])
                r_start_w = 0.046 if w_kind == 0 else 0.060
                r_now = r_start_w + (float(wave_max_r[idx_w]) - r_start_w) * ease
                alpha_w = ((1.0 - u) ** 1.65) * (0.92 if w_kind > 0 else 0.78)
                # Keep visual ring stroke crisp as grand waves expand across the full arena
                y_sc = max(0.28, min(0.85, 0.36 / max(0.35, r_now))) if w_kind > 0 else max(0.32, 0.90 - 0.55 * u)
                c_w = wave_cols.get(w_kind, col_red)
                wob.hide_render = False
                wob.location = Vector((float(wave_x[idx_w]), WAVE_Y - 0.001 * w_kind, float(wave_z[idx_w])))
                wob.scale = (r_now, y_sc, r_now)
                wob.color = (c_w[0], c_w[1], c_w[2], float(alpha_w))
            else:
                wob.hide_render = True

        # 6) Active Conversion & Grand Capture Micro-Sparks
        if len(sp_t) > 0:
            dt_sp = tv - sp_t
            act_sp = np.where((dt_sp >= 0.0) & (dt_sp < sp_life))[0]
            if len(act_sp) > POOL_SP:
                act_sp = act_sp[-POOL_SP:]
        else:
            act_sp = np.zeros(0, dtype=np.int64)

        for slot in range(POOL_SP):
            sob = sp_pool[slot]
            if slot < len(act_sp):
                idx_s = int(act_sp[slot])
                age = float(tv - float(sp_t[idx_s]))
                u = age / max(1e-4, float(sp_life[idx_s]))
                drag = (1.0 - math.exp(-3.2 * age)) / 3.2
                sx_p = float(sp_x[idx_s]) + float(sp_vx[idx_s]) * drag
                sz_p = float(sp_z[idx_s]) + float(sp_vz[idx_s]) * drag
                sr_p = float(sp_r[idx_s]) * max(0.10, 1.0 - u * 0.85)
                c_s = wave_cols.get(int(sp_kind[idx_s]), col_red)
                sob.hide_render = False
                sob.location = Vector((sx_p, SPARK_Y, sz_p))
                sob.scale = (sr_p, sr_p, sr_p)
                sob.color = (c_s[0], c_s[1], c_s[2], float((1.0 - u) ** 1.4 * 0.90))
            else:
                sob.hide_render = True

    # -----------------------------------------------------------------------
    # G) Resumable Persistent-Data Render Loop
    # -----------------------------------------------------------------------
    frames_to_render = parse_frames(frame_spec, mode, n_frames, hero_stills)
    print(
        f"[infect_2d/scene] theme=travertine_studio mode={mode} spp={sc.cycles.samples} "
        f"res={sc.render.resolution_x}x{sc.render.resolution_y} ({sc.render.resolution_percentage}%) "
        f"rendering {len(frames_to_render)} frames...",
        flush=True,
    )

    t_loop0 = time.time()
    rendered = 0
    for idx, fr in enumerate(frames_to_render):
        fname = f"still_{idx+1:02d}_f{fr:04d}.png" if mode == "still" else f"f_{fr:04d}.png"
        out_png = os.path.join(out_dir, fname)
        if os.path.exists(out_png) and os.path.getsize(out_png) > 1024:
            print(f"skip existing {fname}", flush=True)
            continue
        t0 = time.time()
        update_frame(fr)
        sc.frame_set(fr)
        sc.render.filepath = out_png
        bpy.ops.render.render(write_still=True)
        rendered += 1
        dt = time.time() - t0
        print(f"rendered {fname} (t={fr/fps:.2f}s, blue={int(blue_count_all[fr])}) in {dt:.2f}s", flush=True)

    tot = time.time() - t_loop0
    print(f"[infect_2d/scene] done: rendered {rendered} frames in {tot:.1f}s (avg {tot/max(1,rendered):.2f}s/f)", flush=True)


if __name__ == "__main__":
    main()
