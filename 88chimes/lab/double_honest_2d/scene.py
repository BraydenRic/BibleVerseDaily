r"""Blazing-Fast Elevated-2.5D Cycles Scene for `double_honest_2d`
("Every bounce, it doubles" — 100% HONEST ZERO-COOLDOWN SPLITTING, NO FORCED SHATTER, `obsidian_gold`).

CLI:
    blender.exe -b --factory-startup --python-exit-code 1 \
      -P scene.py -- <sim.npz> <out_dir> <mode:still|rough|final> <frames:0-N|csv|auto|hero> [spp]

Design (~0.55s/frame @ 40 spp OIDN GPU, 1080x1920):
  - Honed Obsidian architectural backplate + machined circular groove + 95mm telephoto camera.
  - Intact two-tone chamfered **18k Champagne-Gold + Forged Obsidian** arena ring (ZERO fake cracks,
    ZERO shatter explosion — clean timeless studio luxury!).
  - 256 pooled glossy lacquered ceramic-glass marbles sharing ONE smooth unit icosphere mesh +
    ONE `ShaderNodeObjectInfo` material (warm gold -> coral -> rose -> violet -> sapphire -> ice pearl).
  - Subtle crisp impact halo pulse on the ring & freshly split marbles.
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


def parse_cli() -> tuple[str, str, str, str, int | None]:
    if "--" not in sys.argv:
        raise SystemExit("Usage: blender -b --factory-startup -P scene.py -- <sim.npz> <out_dir> <mode> <frames> [spp]")
    argv = sys.argv[sys.argv.index("--") + 1 :]
    sim_path = argv[0]
    out_dir = argv[1]
    raw_mode = argv[2].lower() if len(argv) > 2 else "final"
    mode = "still" if raw_mode in ("still", "stills") else raw_mode
    frames_spec = argv[3] if len(argv) > 3 else "auto"
    spp = int(argv[4]) if len(argv) > 4 else None
    return sim_path, out_dir, mode, frames_spec, spp


def parse_frames(spec_str: str, mode: str, n_frames: int) -> list[int]:
    s = spec_str.strip().lower()
    if s in ("hero", "stills") or (s == "auto" and mode == "still"):
        return [int(round(n_frames * f)) for f in (0.04, 0.45, 0.78, 0.94)]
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
    return sorted({f for f in out if 0 <= f < n_frames})


def _wire_ring_flash(mat: bpy.types.Material, glow_hex: str = "#FFD078") -> bpy.types.ShaderNodeValue:
    """Subtle edge-weighted champagne gleam whenever a marble splits on the ring."""
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    out = next(n for n in N if n.type == "OUTPUT_MATERIAL")
    old_link = out.inputs["Surface"].links[0]
    bsdf_sock = old_link.from_socket
    L.remove(old_link)

    flash_val = N.new("ShaderNodeValue")
    flash_val.outputs[0].default_value = 0.0

    em = N.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*sk.hex_lin(glow_hex), 1.0)

    lw = N.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.28
    mul = N.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    L.new(lw.outputs["Facing"], mul.inputs[0])
    L.new(flash_val.outputs[0], mul.inputs[1])
    L.new(mul.outputs["Value"], em.inputs["Strength"])

    add_sh = N.new("ShaderNodeAddShader")
    L.new(bsdf_sock, add_sh.inputs[0])
    L.new(em.outputs["Emission"], add_sh.inputs[1])
    L.new(add_sh.outputs["Shader"], out.inputs["Surface"])
    return flash_val


def mat_instanced_marble(name: str = "HonestCeramicMarble") -> bpy.types.Material:
    """Single fast glossy ceramic-glass marble material shared by all 256 marbles."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    bs = N["Principled BSDF"]
    bs.inputs["Metallic"].default_value = 0.14
    bs.inputs["Roughness"].default_value = 0.068
    bs.inputs["IOR"].default_value = 1.54
    bs.inputs["Coat Weight"].default_value = 0.96
    bs.inputs["Coat Roughness"].default_value = 0.018
    if "Thin Film Thickness" in bs.inputs:
        bs.inputs["Thin Film Thickness"].default_value = 260.0
        bs.inputs["Thin Film IOR"].default_value = 1.38

    oi = N.new("ShaderNodeObjectInfo")
    L.new(oi.outputs["Color"], bs.inputs["Base Color"])
    L.new(oi.outputs["Color"], bs.inputs["Emission Color"])

    # Clean Fresnel rim sheen + brief split pop brightness via ObjectInfo.Alpha
    lw = N.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.28
    pw = N.new("ShaderNodeMath")
    pw.operation = "POWER"
    pw.inputs[1].default_value = 1.75
    L.new(lw.outputs["Facing"], pw.inputs[0])

    mul_rim = N.new("ShaderNodeMath")
    mul_rim.operation = "MULTIPLY"
    mul_rim.inputs[1].default_value = 1.30
    L.new(pw.outputs["Value"], mul_rim.inputs[0])

    add_base = N.new("ShaderNodeMath")
    add_base.operation = "ADD"
    add_base.inputs[1].default_value = 0.35
    L.new(mul_rim.outputs["Value"], add_base.inputs[0])

    mul_em = N.new("ShaderNodeMath")
    mul_em.operation = "MULTIPLY"
    L.new(add_base.outputs["Value"], mul_em.inputs[0])
    L.new(oi.outputs["Alpha"], mul_em.inputs[1])
    L.new(mul_em.outputs["Value"], bs.inputs["Emission Strength"])
    return mat


def mat_instanced_halo(name: str = "SplitHaloMat") -> bpy.types.Material:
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
    mul.inputs[1].default_value = 2.6
    L.new(oi.outputs["Alpha"], mul.inputs[0])
    L.new(oi.outputs["Color"], em.inputs["Color"])
    L.new(mul.outputs["Value"], em.inputs["Strength"])
    L.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def main() -> None:
    sim_path, out_dir, mode, frames_spec, spp = parse_cli()
    os.makedirs(out_dir, exist_ok=True)
    d = np.load(sim_path, allow_pickle=True)

    fps = int(d["fps"])
    n_frames = int(d["n_frames"])
    max_balls = int(d["max_balls"])
    r_in = float(d["r_in"])
    r_out = float(d["r_out"])

    pos = d["pos"]
    rad = d["rad"]
    gen = d["gen"]
    flash = d["flash"]
    ring_flash = d["ring_flash"]
    # Rich luxury jewel-marble palette (gold -> amber -> coral -> rose -> orchid -> sapphire -> aqua -> emerald)
    jewel_hex = (
        "#F7D888", "#F6B558", "#F28064", "#E6689E",
        "#B972F5", "#6E8FFF", "#44CEFF", "#50E3B8", "#FFE19C",
    )
    palette_lin = [sk.hex_lin(h) for h in jewel_hex]

    sw_t = d["sw_t"]
    sw_x = d["sw_x"]
    sw_z = d["sw_z"]

    frames_to_render = parse_frames(frames_spec, mode, n_frames)
    if not frames_to_render:
        return

    stage_y = 0.165
    ring_y_center = 0.076
    RING_THICK_GOLD = 0.136
    RING_THICK_OBS = 0.120
    R_MID_SPLIT = r_in + (r_out - r_in) * 0.68
    HALO_Y = -0.020
    HIDE_LOC = Vector((0.0, -25.0, 0.0))

    # 1) Fresh Scene + Fast Cycles OptiX + OIDN GPU (`obsidian_gold`)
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

    # 2) Honed Obsidian Stage + Machined Groove + 4-Piece Raking Softbox + 95mm Camera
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

    # 3) Clean Intact Two-Tone Chamfered 18k Gold + Forged Obsidian Ring
    m_ring_gold = e2d.mat_anodized_metal_fast(
        "GoldRingHonest", spec.metal_base_hex, spec.metal_edge_hex,
        r_range=spec.metal_rough, anisotropy=0.68, radial=True,
    )
    gold_flash_node = _wire_ring_flash(m_ring_gold, "#FFD47E")

    m_ring_obs = e2d.mat_anodized_metal_fast(
        "ObsidianCollarHonest", "#1B202B", "#48546B",
        r_range=(0.20, 0.29), anisotropy=0.60, radial=True,
    )
    obs_flash_node = _wire_ring_flash(m_ring_obs, "#FFC564")

    e2d.make_chamfered_c_ring(
        sc, "MainRing_Gold", r_in=r_in, r_out=R_MID_SPLIT,
        thick=RING_THICK_GOLD, gap_deg=0.0, mat=m_ring_gold,
        y_center=ring_y_center, segs=128, bevel_w=0.0065,
    )
    e2d.make_chamfered_c_ring(
        sc, "MainRing_Obsidian", r_in=R_MID_SPLIT - 0.002, r_out=r_out,
        thick=RING_THICK_OBS, gap_deg=0.0, mat=m_ring_obs,
        y_center=ring_y_center, segs=128, bevel_w=0.0050,
    )

    # 4) 256-Marble Shared Smooth Icosphere Pool (ZERO per-frame BVH rebuild!)
    bm_mb = bmesh.new()
    bmesh.ops.create_icosphere(bm_mb, subdivisions=3, radius=1.0)
    me_marble = bpy.data.meshes.new("HonestMarble_M")
    bm_mb.to_mesh(me_marble)
    bm_mb.free()
    me_marble.polygons.foreach_set("use_smooth", [True] * len(me_marble.polygons))
    m_marble = mat_instanced_marble("HonestMarble_Mat")
    me_marble.materials.append(m_marble)

    marble_obs: list[bpy.types.Object] = []
    for i in range(max_balls):
        mob = bpy.data.objects.new(f"Marble_{i:03d}", me_marble)
        sc.collection.objects.link(mob)
        mob.location = HIDE_LOC.copy()
        mob.scale = (0.0001, 0.0001, 0.0001)
        mob.hide_render = True
        marble_obs.append(mob)

    # 5) Subtle Split-Ripple Halo Pool (10 thin crisp gold rings on impact)
    bm_h = bmesh.new()
    segs_h = 48
    r0_h, r1_h = 0.94, 1.00
    v_in = [bm_h.verts.new((r0_h * math.cos(2 * math.pi * k / segs_h), 0.0, r0_h * math.sin(2 * math.pi * k / segs_h))) for k in range(segs_h)]
    v_out = [bm_h.verts.new((r1_h * math.cos(2 * math.pi * k / segs_h), 0.0, r1_h * math.sin(2 * math.pi * k / segs_h))) for k in range(segs_h)]
    for k in range(segs_h):
        kn = (k + 1) % segs_h
        bm_h.faces.new((v_in[k], v_out[k], v_out[kn], v_in[kn]))
    me_halo = bpy.data.meshes.new("SplitHalo_M")
    bm_h.to_mesh(me_halo)
    bm_h.free()
    m_halo = mat_instanced_halo("SplitHalo_Mat")
    me_halo.materials.append(m_halo)

    HALO_POOL = 10
    halo_obs: list[bpy.types.Object] = []
    for k in range(HALO_POOL):
        hob = bpy.data.objects.new(f"Halo_{k:02d}", me_halo)
        sc.collection.objects.link(hob)
        hob.visible_shadow = False
        hob.location = HIDE_LOC.copy()
        hob.hide_render = True
        halo_obs.append(hob)

    halo_col_lin = sk.hex_lin("#FFE09A")
    t0 = time.time()

    for idx_i, fr in enumerate(frames_to_render):
        sc.frame_set(fr)
        t_now = fr / float(fps)

        # Zero ring border highlight/flash on hit (clean steady brushed 18k gold & obsidian!)
        gold_flash_node.outputs[0].default_value = 0.0
        obs_flash_node.outputs[0].default_value = 0.0

        # Update marbles
        p_fr = pos[fr]
        r_fr = rad[fr]
        g_fr = gen[fr]
        fl_fr = flash[fr]
        for i in range(max_balls):
            rr = float(r_fr[i])
            mob = marble_obs[i]
            if rr <= 1e-5:
                if not mob.hide_render:
                    mob.hide_render = True
                    mob.location = HIDE_LOC
                    mob.scale = (0.0001, 0.0001, 0.0001)
                continue
            mob.hide_render = False
            # Smooth cabochon Y tangent to backplane (0.146 - rr * 0.85)
            mob.location = (float(p_fr[i, 0]), 0.146 - rr * 0.82, float(p_fr[i, 1]))
            mob.scale = (rr, rr * 0.82, rr)
            # Rich varied jewel color per generation + subtle index spread on dense later gens
            g_idx = int(g_fr[i])
            c_idx = g_idx if g_idx < 7 else ((g_idx + i) % len(palette_lin))
            c = palette_lin[c_idx]
            glow = 0.20 + 0.95 * float(fl_fr[i])
            mob.color = (c[0], c[1], c[2], glow)

        # Wall-hit circle halos removed per user direction (clean minimalist ring + marbles only!)
        for k in range(HALO_POOL):
            hob = halo_obs[k]
            if not hob.hide_render:
                hob.hide_render = True
                hob.location = HIDE_LOC

        sc.render.filepath = os.path.join(out_dir, f"frame_{fr:04d}.png")
        bpy.ops.render.render(write_still=True)
        if (idx_i + 1) % 50 == 0 or idx_i == len(frames_to_render) - 1:
            dt_el = time.time() - t0
            print(f"[double_honest_2d/scene] {idx_i+1}/{len(frames_to_render)} (fr={fr}) | {dt_el/(idx_i+1):.2f}s/f", flush=True)


if __name__ == "__main__":
    main()
