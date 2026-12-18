r"""Blazing-Fast Elevated-2.5D Cycles Scene for `double_rings_2d`
("Every bounce, it doubles · 3 Platinum Rings", 38.00s @ 60fps = 2,280 frames, `midnight_jewel`).

CLI:
    blender.exe -b --factory-startup --python-exit-code 1 \
      -P scene.py -- <sim.npz> <out_dir> <mode:still|final> <frames:all|auto|0-N> [spp]
"""
from __future__ import annotations

import math
import os
import sys
import time

import bmesh
import bpy
import numpy as np

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
LAB_DIR = os.path.dirname(SCRIPT_DIR)
for p in (LAB_DIR, SCRIPT_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

import elevated_2d_kit as e2d  # noqa: E402
import studio_kit as sk  # noqa: E402

THEME = "midnight_jewel"
RING_CRACK_HEX = ("#5BEBFF", "#C96EFF", "#F0F8FF")
RING_Y_CENTER = 0.076
STAGE_Y = 0.165


def parse_cli():
    argv = sys.argv[sys.argv.index("--") + 1:]
    sim_path = argv[0]
    out_dir = argv[1]
    mode = argv[2].lower() if len(argv) > 2 else "final"
    frames_spec = argv[3] if len(argv) > 3 else "auto"
    spp = int(argv[4]) if len(argv) > 4 else None
    return sim_path, out_dir, mode, frames_spec, spp


def parse_frames(spec_str: str, mode: str, n_frames: int, hero_stills: np.ndarray) -> list[int]:
    s = spec_str.strip().lower()
    if s in ("hero", "stills") or (s == "auto" and mode == "still"):
        return [int(f) for f in hero_stills if 0 <= int(f) < n_frames]
    if s in ("all", "auto"):
        return list(range(n_frames))
    out = []
    for part in spec_str.split(","):
        if "-" in part:
            a, b = part.split("-", 1)
            out.extend(range(int(a), int(b) + 1))
        else:
            out.append(int(part))
    return [f for f in out if 0 <= f < n_frames]


def wire_crack_glow(mat: bpy.types.Material, glow_hex: str, crack_scale: float = 12.0, crack_w: float = 0.055):
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    out = next(n for n in N if n.type == "OUTPUT_MATERIAL")
    old_link = out.inputs["Surface"].links[0]
    bsdf_sock = old_link.from_socket
    L.remove(old_link)

    stress_v = N.new("ShaderNodeValue"); stress_v.outputs[0].default_value = 0.0
    flash_v = N.new("ShaderNodeValue"); flash_v.outputs[0].default_value = 0.0
    em = N.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = sk.rgba(sk.hex_lin(glow_hex))

    tc = N.new("ShaderNodeTexCoord")
    vor = N.new("ShaderNodeTexVoronoi"); vor.feature = "DISTANCE_TO_EDGE"
    vor.inputs["Scale"].default_value = float(crack_scale)
    L.new(tc.outputs["Object"], vor.inputs["Vector"])

    mr = N.new("ShaderNodeMapRange"); mr.clamp = True
    mr.inputs["From Min"].default_value = 0.0
    mr.inputs["From Max"].default_value = float(crack_w)
    mr.inputs["To Min"].default_value = 1.0
    mr.inputs["To Max"].default_value = 0.0
    L.new(vor.outputs["Distance"], mr.inputs["Value"])

    mul_c = N.new("ShaderNodeMath"); mul_c.operation = "MULTIPLY"
    L.new(mr.outputs["Result"], mul_c.inputs[0]); L.new(stress_v.outputs[0], mul_c.inputs[1])

    lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.30
    mul_f = N.new("ShaderNodeMath"); mul_f.operation = "MULTIPLY"
    L.new(lw.outputs["Facing"], mul_f.inputs[0]); L.new(flash_v.outputs[0], mul_f.inputs[1])

    add_s = N.new("ShaderNodeMath"); add_s.operation = "ADD"
    L.new(mul_c.outputs["Value"], add_s.inputs[0]); L.new(mul_f.outputs["Value"], add_s.inputs[1])
    L.new(add_s.outputs["Value"], em.inputs["Strength"])

    add_sh = N.new("ShaderNodeAddShader")
    L.new(bsdf_sock, add_sh.inputs[0]); L.new(em.outputs["Emission"], add_sh.inputs[1])
    L.new(add_sh.outputs["Shader"], out.inputs["Surface"])
    return stress_v, flash_v


def mat_jewel_marble_inst(name: str = "JewelMarbleInst") -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree; N, L = nt.nodes, nt.links
    bs = N["Principled BSDF"]
    bs.inputs["Metallic"].default_value = 0.14
    bs.inputs["IOR"].default_value = 1.56
    bs.inputs["Roughness"].default_value = 0.065
    bs.inputs["Coat Weight"].default_value = 1.0
    bs.inputs["Coat Roughness"].default_value = 0.015
    if "Thin Film Thickness" in bs.inputs:
        bs.inputs["Thin Film Thickness"].default_value = 340.0
        bs.inputs["Thin Film IOR"].default_value = 1.40

    oi = N.new("ShaderNodeObjectInfo")
    L.new(oi.outputs["Color"], bs.inputs["Base Color"])
    L.new(oi.outputs["Color"], bs.inputs["Emission Color"])

    lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.34
    pw = N.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 1.65
    L.new(lw.outputs["Facing"], pw.inputs[0])
    mul_r = N.new("ShaderNodeMath"); mul_r.operation = "MULTIPLY"; mul_r.inputs[1].default_value = 1.85
    L.new(pw.outputs["Value"], mul_r.inputs[0])
    add_b = N.new("ShaderNodeMath"); add_b.operation = "ADD"; add_b.inputs[1].default_value = 0.52
    L.new(mul_r.outputs["Value"], add_b.inputs[0])
    mul_a = N.new("ShaderNodeMath"); mul_a.operation = "MULTIPLY"
    L.new(add_b.outputs["Value"], mul_a.inputs[0]); L.new(oi.outputs["Alpha"], mul_a.inputs[1])
    mul_g = N.new("ShaderNodeMath"); mul_g.operation = "MULTIPLY"; mul_g.inputs[1].default_value = 1.75
    L.new(mul_a.outputs["Value"], mul_g.inputs[0])
    L.new(mul_g.outputs["Value"], bs.inputs["Emission Strength"])
    return mat


def mat_inst_emissive(name: str, strength: float = 4.2) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree; N, L = nt.nodes, nt.links
    N.clear()
    out = N.new("ShaderNodeOutputMaterial")
    oi = N.new("ShaderNodeObjectInfo")
    em = N.new("ShaderNodeEmission")
    mul = N.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = float(strength)
    L.new(oi.outputs["Alpha"], mul.inputs[0])
    L.new(oi.outputs["Color"], em.inputs["Color"])
    L.new(mul.outputs["Value"], em.inputs["Strength"])
    L.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def make_arc_shard(sc, name, r_in, r_out, thick, a0_deg, a1_deg, cx, cz, mat, bevel_w=0.006):
    a0, a1 = math.radians(a0_deg), math.radians(a1_deg)
    n_steps = max(6, int(round((a1_deg - a0_deg) / 3.5)))
    hy = 0.5 * thick
    bm = bmesh.new()
    rings = []
    for i in range(n_steps + 1):
        ang = a0 + (a1 - a0) * (i / n_steps)
        ca, sa = math.cos(ang), math.sin(ang)
        v0 = bm.verts.new((r_in * ca - cx, -hy, r_in * sa - cz))
        v1 = bm.verts.new((r_out * ca - cx, -hy, r_out * sa - cz))
        v2 = bm.verts.new((r_out * ca - cx, +hy, r_out * sa - cz))
        v3 = bm.verts.new((r_in * ca - cx, +hy, r_in * sa - cz))
        rings.append((v0, v1, v2, v3))
    for i in range(n_steps):
        a, b = rings[i], rings[i + 1]
        for j in range(4):
            jn = (j + 1) % 4
            bm.faces.new((a[j], a[jn], b[jn], b[j]))
    bm.faces.new((rings[0][0], rings[0][3], rings[0][2], rings[0][1]))
    bm.faces.new((rings[-1][0], rings[-1][1], rings[-1][2], rings[-1][3]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    sharp = [e for e in bm.edges if e.calc_face_angle(0.0) > math.radians(40.0)]
    if sharp:
        bmesh.ops.bevel(bm, geom=sharp, offset=bevel_w, segments=2, profile=0.58, affect="EDGES", clamp_overlap=True)
    me = bpy.data.meshes.new(name + "_M")
    bm.to_mesh(me); bm.free()
    me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    ob.location = (cx, RING_Y_CENTER, cz)
    sc.collection.objects.link(ob)
    return ob


def main():
    sim_path, out_dir, mode, frames_spec, spp_arg = parse_cli()
    os.makedirs(out_dir, exist_ok=True)
    sim = np.load(sim_path)
    fps = int(sim["fps"])
    n_frames = int(sim["n_frames"])
    r_in_arr = sim["ring_r_in"]
    r_out_arr = sim["ring_r_out"]
    ball_pos = sim["ball_pos"]
    ball_rad = sim["ball_rad"]
    ball_gen = sim["ball_gen"]
    ball_flash = sim["ball_flash"]
    ring_jitter = sim["ring_jitter"]
    ring_stress = sim["ring_stress"]
    ring_flash = sim["ring_flash"]
    ring_alive = sim["ring_alive"]
    shard_a0 = sim["shard_a0"]
    shard_a1 = sim["shard_a1"]
    shard_ring_id = sim["shard_ring_id"]
    shard_centroids = sim["shard_centroids"]
    shard_pos = sim["shard_pos"]
    shard_rot = sim["shard_rot"]
    shard_alive = sim["shard_alive"]
    shard_ember = sim["shard_ember"]
    hero_stills = sim["hero_stills"]
    gen_hex = [str(x) for x in sim["gen_palette_hex"]]
    gen_lin = [sk.hex_lin(h) for h in gen_hex]
    wave_t, wave_x, wave_z, wave_r0, wave_r1, wave_dur, wave_kind = (
        sim["wave_t"], sim["wave_x"], sim["wave_z"], sim["wave_r0"], sim["wave_r1"], sim["wave_dur"], sim["wave_kind"]
    )
    sp_t, sp_x, sp_z, sp_vx, sp_vz, sp_r, sp_life, sp_kind = (
        sim["sp_t"], sim["sp_x"], sim["sp_z"], sim["sp_vx"], sim["sp_vz"], sim["sp_r"], sim["sp_life"], sim["sp_kind"]
    )

    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    spp = spp_arg if spp_arg is not None else (48 if mode == "still" else 40)
    spec = e2d.configure_fast_2d_render(sc, theme_name=THEME, mode="final", spp=spp, res=(1080, 1920), fps=fps)
    e2d.setup_2d_stage(
        sc, theme_name=THEME, arena_shape="circle", arena_radius=1.10,
        stage_y=STAGE_Y, groove_depth=0.018, cam_lens=95.0, cam_dist=12.6, shift_y=0.032,
    )

    # 3 concentric brushed platinum chamfered rings with unique glowing crystal crack shaders
    ring_objs = []
    ring_stress_nodes = []
    ring_flash_nodes = []
    shard_mats = []
    shard_ember_nodes = []
    for rk in range(3):
        m_ring = e2d.mat_anodized_metal_fast(
            f"PlatRing_{rk}", spec.metal_base_hex, spec.metal_edge_hex,
            r_range=spec.metal_rough, anisotropy=0.68, radial=True,
        )
        sv, fv = wire_crack_glow(m_ring, RING_CRACK_HEX[rk], crack_scale=11.0 + 2.0 * rk, crack_w=0.056)
        ring_stress_nodes.append(sv); ring_flash_nodes.append(fv)
        ob = e2d.make_chamfered_c_ring(
            sc, f"Ring_{rk}", float(r_in_arr[rk]), float(r_out_arr[rk]),
            0.072 + 0.008 * rk, gap_deg=0.0, mat=m_ring, y_center=RING_Y_CENTER, segs=112, bevel_w=0.008,
        )
        ring_objs.append(ob)

        m_sh = e2d.mat_anodized_metal_fast(
            f"PlatShard_{rk}", spec.metal_base_hex, spec.metal_edge_hex,
            r_range=spec.metal_rough, anisotropy=0.62, radial=False,
        )
        esv, _ = wire_crack_glow(m_sh, RING_CRACK_HEX[rk], crack_scale=10.0, crack_w=0.070)
        shard_mats.append(m_sh); shard_ember_nodes.append(esv)

    # Pre-built 42 platinum arc shards across all 3 rings
    shard_objs = []
    for si in range(len(shard_a0)):
        rk = int(shard_ring_id[si])
        ob = make_arc_shard(
            sc, f"Shard_{si:02d}", float(r_in_arr[rk]), float(r_out_arr[rk]),
            0.072 + 0.008 * rk, float(shard_a0[si]), float(shard_a1[si]),
            float(shard_centroids[si, 0]), float(shard_centroids[si, 1]), shard_mats[rk], bevel_w=0.007,
        )
        ob.hide_render = True
        shard_objs.append(ob)

    # Pooled 128 jewel marbles sharing ONE icosphere mesh & ONE ObjectInfo material
    mat_ball = mat_jewel_marble_inst()
    bm_b = bmesh.new()
    bmesh.ops.create_icosphere(bm_b, subdivisions=3, radius=1.0)
    me_ball = bpy.data.meshes.new("UnitJewelBall")
    bm_b.to_mesh(me_ball); bm_b.free()
    me_ball.materials.append(mat_ball)
    for p in me_ball.polygons:
        p.use_smooth = True

    ball_objs = []
    for bi in range(128):
        ob = bpy.data.objects.new(f"Ball_{bi:03d}", me_ball)
        ob.location = (0.0, RING_Y_CENTER, 0.0)
        ob.scale = (0.0, 0.0, 0.0)
        ob.hide_render = True
        sc.collection.objects.link(ob)
        ball_objs.append(ob)

    # Pooled shockwaves (16 torus rings)
    mat_wave = mat_inst_emissive("WaveEmissive", strength=4.5)
    bm_w = bmesh.new()
    n_seg_w = 64
    r_tube = 0.010
    for i in range(n_seg_w):
        ang = 2.0 * math.pi * i / n_seg_w
        ca, sa = math.cos(ang), math.sin(ang)
        for j in range(6):
            th = 2.0 * math.pi * j / 6
            rr = 1.0 + r_tube * math.cos(th)
            bm_w.verts.new((rr * ca, r_tube * math.sin(th), rr * sa))
    bm_w.verts.ensure_lookup_table()
    for i in range(n_seg_w):
        ni = (i + 1) % n_seg_w
        for j in range(6):
            nj = (j + 1) % 6
            bm_w.faces.new((bm_w.verts[i * 6 + j], bm_w.verts[i * 6 + nj], bm_w.verts[ni * 6 + nj], bm_w.verts[ni * 6 + j]))
    me_wave = bpy.data.meshes.new("UnitWave")
    bm_w.to_mesh(me_wave); bm_w.free()
    me_wave.materials.append(mat_wave)
    wave_objs = []
    for wi in range(16):
        ob = bpy.data.objects.new(f"Wave_{wi:02d}", me_wave)
        ob.hide_render = True
        sc.collection.objects.link(ob)
        wave_objs.append(ob)

    # Pooled sparks (64 micro-orbs)
    mat_sp = mat_inst_emissive("SparkEmissive", strength=5.5)
    bm_s = bmesh.new()
    bmesh.ops.create_icosphere(bm_s, subdivisions=1, radius=1.0)
    me_sp = bpy.data.meshes.new("UnitSpark")
    bm_s.to_mesh(me_sp); bm_s.free()
    me_sp.materials.append(mat_sp)
    sp_objs = []
    for si in range(64):
        ob = bpy.data.objects.new(f"Spark_{si:02d}", me_sp)
        ob.hide_render = True
        sc.collection.objects.link(ob)
        sp_objs.append(ob)

    wave_cols = [sk.hex_lin("#6CEEFF"), sk.hex_lin("#C47EFF"), sk.hex_lin("#7CEEFF"), sk.hex_lin("#E082FF"), sk.hex_lin("#F4FBFF")]
    sp_cols = [sk.hex_lin("#7CEEFF"), sk.hex_lin("#D87EFF"), sk.hex_lin("#F2FAFF")]

    frames = parse_frames(frames_spec, mode, n_frames, hero_stills)
    t_start_all = time.time()
    for idx_f, fr in enumerate(frames):
        fname = f"still_{idx_f+1:02d}_f{fr:04d}.png" if mode == "still" else f"f_{fr:04d}.png"
        out_p = os.path.join(out_dir, fname)
        if mode != "still" and os.path.exists(out_p) and os.path.getsize(out_p) > 20000:
            continue
        t_fr = fr / float(fps)

        # Update 3 concentric rings
        for rk in range(3):
            alive = bool(ring_alive[fr, rk])
            ring_objs[rk].hide_render = not alive
            if alive:
                jx, jz = float(ring_jitter[fr, rk, 0]), float(ring_jitter[fr, rk, 1])
                ring_objs[rk].location = (jx, RING_Y_CENTER, jz)
                ring_stress_nodes[rk].outputs[0].default_value = float(ring_stress[fr, rk]) * 7.5
                ring_flash_nodes[rk].outputs[0].default_value = float(ring_flash[fr, rk]) * 1.4
            else:
                shard_ember_nodes[rk].outputs[0].default_value = float(shard_ember[fr, rk]) * 6.0

        # Update 42 shards
        for si in range(len(shard_objs)):
            on = bool(shard_alive[fr, si])
            shard_objs[si].hide_render = not on
            if on:
                shard_objs[si].location = tuple(float(v) for v in shard_pos[fr, si])
                shard_objs[si].rotation_euler = tuple(float(v) for v in shard_rot[fr, si])

        # Update 128 jewel marbles
        for bi in range(128):
            rad = float(ball_rad[fr, bi])
            if rad <= 1e-4:
                ball_objs[bi].hide_render = True
            else:
                ball_objs[bi].hide_render = False
                ball_objs[bi].location = (float(ball_pos[fr, bi, 0]), RING_Y_CENTER - 0.005, float(ball_pos[fr, bi, 1]))
                ball_objs[bi].scale = (rad, rad, rad)
                c = gen_lin[min(7, int(ball_gen[fr, bi]))]
                fl = float(ball_flash[fr, bi])
                ball_objs[bi].color = (c[0], c[1], c[2], 0.24 + 0.95 * fl)

        # Update shockwaves
        active_w = np.where((wave_t <= t_fr) & (t_fr < wave_t + wave_dur))[0]
        if len(active_w) > 16:
            active_w = active_w[-16:]
        for wi in range(16):
            if wi < len(active_w):
                k = int(active_w[wi])
                u = (t_fr - float(wave_t[k])) / max(1e-4, float(wave_dur[k]))
                rad_w = float(wave_r0[k]) + (float(wave_r1[k]) - float(wave_r0[k])) * (1.0 - (1.0 - u) ** 2.2)
                ob = wave_objs[wi]
                ob.hide_render = False
                ob.location = (float(wave_x[k]), RING_Y_CENTER - 0.045, float(wave_z[k]))
                ob.scale = (rad_w, 1.0, rad_w)
                col = wave_cols[min(len(wave_cols) - 1, int(wave_kind[k]))]
                ob.color = (col[0], col[1], col[2], (1.0 - u) ** 1.8)
            else:
                wave_objs[wi].hide_render = True

        # Update sparks
        active_s = np.where((sp_t <= t_fr) & (t_fr < sp_t + sp_life))[0]
        if len(active_s) > 64:
            active_s = active_s[-64:]
        for si in range(64):
            if si < len(active_s):
                k = int(active_s[si])
                dt_s = t_fr - float(sp_t[k])
                u = dt_s / max(1e-4, float(sp_life[k]))
                px = float(sp_x[k]) + float(sp_vx[k]) * dt_s
                pz = float(sp_z[k]) + float(sp_vz[k]) * dt_s - 0.85 * dt_s * dt_s
                rs = float(sp_r[k]) * (1.0 - 0.7 * u)
                ob = sp_objs[si]
                ob.hide_render = False
                ob.location = (px, RING_Y_CENTER - 0.048, pz)
                ob.scale = (rs, rs, rs)
                col = sp_cols[min(len(sp_cols) - 1, int(sp_kind[k]))]
                ob.color = (col[0], col[1], col[2], (1.0 - u) ** 1.6)
            else:
                sp_objs[si].hide_render = True

        t0 = time.time()
        sc.render.filepath = out_p
        bpy.ops.render.render(write_still=True)
        print(f"rendered {fname} (t={t_fr:.2f}s, balls={int(sim['ball_count'][fr])}) in {time.time()-t0:.2f}s", flush=True)

    print(f"DONE {len(frames)} frames in {time.time()-t_start_all:.1f}s", flush=True)


if __name__ == "__main__":
    main()
