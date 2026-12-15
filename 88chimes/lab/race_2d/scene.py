"""Elevated-2.5D Blender 4.5.5 LTS Cycles scene for 88chimes/lab/race_2d/.

    blender.exe -b --factory-startup --python-exit-code 1 -P scene.py -- \
        <sim.npz> <out_dir> <mode:still|rough|final> <frames:0-N|csv|hero> [spp]

Theme: `obsidian_gold` (Honed Obsidian architectural backplate + 10 concentric chamfered
18k Champagne Gold C-rings + 8 vivid lacquered-enamel jewel marbles with luminous Fresnel
rims + Ring 1 Gate Shutter + Ring 5 Elimination Shutter + velocity trails + pre-allocated
shockwave & spark pools).

Render performance rules strictly enforced (<1.2 s/frame @ 40 spp on RTX 4070 Ti SUPER):
  - Uses `elevated_2d_kit.py` (`configure_fast_2d_render`, `setup_2d_stage`, `make_chamfered_c_ring`,
    `mat_anodized_metal_fast`, `make_shockwave_ring`).
  - ZERO ShaderNodeBevel, ZERO VolumeScatter, ZERO Random-Walk SSS.
  - Resumable frame loop skipping existing non-empty `f_XXXX.png` frames.
"""
from __future__ import annotations

import math
import os
import sys
import time

import bmesh
import bpy
from mathutils import Vector
import numpy as np

# Ensure parent lab dir (elevated_2d_kit.py, studio_kit.py) and script dir are importable
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PARENT_DIR = os.path.dirname(SCRIPT_DIR)
for p in (SCRIPT_DIR, PARENT_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

import studio_kit as sk  # noqa: E402
import elevated_2d_kit as e2d  # noqa: E402


# ---------------------------------------------------------------------------
# CLI Argument Parsing
# ---------------------------------------------------------------------------
def parse_cli():
    if "--" not in sys.argv:
        raise SystemExit(
            "Usage: blender -b --factory-startup -P scene.py -- "
            "<sim.npz> <out_dir> <mode:still|rough|final> <frames:0-N|csv|hero> [spp]"
        )
    argv = sys.argv[sys.argv.index("--") + 1:]
    if len(argv) < 4:
        raise SystemExit(f"Expected >= 4 args after '--', got {len(argv)}: {argv}")
    sim_path = argv[0]
    out_dir = argv[1]
    mode = argv[2].lower()
    if mode not in ("still", "rough", "final"):
        raise ValueError(f"Unknown mode {mode!r}; expected still|rough|final")
    frames_spec = argv[3]
    spp = int(argv[4]) if len(argv) > 4 else None
    return sim_path, out_dir, mode, frames_spec, spp


def parse_frames(spec: str, n_frames: int, hero_stills: np.ndarray) -> list[int]:
    s = spec.strip().lower()
    if s in ("hero", "stills"):
        return [int(f) for f in hero_stills if 0 <= int(f) < n_frames]
    if s == "all":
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
# Custom Machined Primitives & Fast Tactile Materials
# ---------------------------------------------------------------------------
def make_ring_flash_material(
    name: str,
    base_hex: str,
    edge_hex: str,
    r_range: tuple[float, float],
) -> tuple[bpy.types.Material, bpy.types.Node]:
    """F82 Gabor-brushed champagne gold + additive emission flash node (zero extra bounces!)."""
    mat = e2d.mat_anodized_metal_fast(
        name, base_hex, edge_hex, r_range=r_range,
        anisotropy=0.65, gabor_scale=95.0, bump_s=0.014, radial=True,
    )
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    out = next(n for n in N if n.type == "OUTPUT_MATERIAL")
    met = next(n for n in N if n.type == "BSDF_METALLIC")

    em = N.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = sk.rgba(sk.hex_lin("#FFE5A0"))
    em.inputs["Strength"].default_value = 0.0

    add_s = N.new("ShaderNodeAddShader")
    for lk in list(out.inputs["Surface"].links):
        L.remove(lk)
    L.new(met.outputs["BSDF"], add_s.inputs[0])
    L.new(em.outputs["Emission"], add_s.inputs[1])
    L.new(add_s.outputs["Shader"], out.inputs["Surface"])
    return mat, em


def make_arc_shutter(
    sc: bpy.types.Scene,
    name: str,
    r_in: float,
    r_out: float,
    thick: float,
    gap_deg: float,
    mat: bpy.types.Material,
    y_center: float = 0.0,
    segs: int = 16,
    bevel_w: float = 0.003,
) -> bpy.types.Object:
    """Machined chamfered arc plug spanning [-gap_deg/2, +gap_deg/2] to lock/unlock a C-ring gap."""
    span = math.radians(gap_deg * 1.03)
    a0 = -0.5 * span
    hy = 0.5 * thick

    bm = bmesh.new()
    rings = []
    for i in range(segs + 1):
        ang = a0 + span * (i / segs)
        ca, sa = math.cos(ang), math.sin(ang)
        v0 = bm.verts.new((r_in * ca, y_center - hy, r_in * sa))
        v1 = bm.verts.new((r_out * ca, y_center - hy, r_out * sa))
        v2 = bm.verts.new((r_out * ca, y_center + hy, r_out * sa))
        v3 = bm.verts.new((r_in * ca, y_center + hy, r_in * sa))
        rings.append((v0, v1, v2, v3))

    for i in range(segs):
        a, b = rings[i], rings[i + 1]
        for j in range(4):
            jn = (j + 1) % 4
            bm.faces.new((a[j], a[jn], b[jn], b[j]))
    bm.faces.new((rings[0][0], rings[0][3], rings[0][2], rings[0][1]))
    bm.faces.new((rings[-1][0], rings[-1][1], rings[-1][2], rings[-1][3]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel_w > 0:
        sharp_edges = [e for e in bm.edges if e.calc_face_angle(0.0) > math.radians(40.0)]
        if sharp_edges:
            bmesh.ops.bevel(
                bm, geom=sharp_edges, offset=float(bevel_w), segments=2,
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


def make_jewel_ceramic_orb(
    sc: bpy.types.Scene,
    name: str,
    radius: float,
    loc: tuple[float, float, float],
    hex_col: str,
) -> tuple[bpy.types.Object, bpy.types.Node, bpy.types.Node]:
    """High-contrast lacquered ceramic marble with luminous Fresnel rim glow (blazing fast & vivid!).

    Returns (object, glow_value_node, desat_mix_node) for fast per-frame leader/elimination animation.
    """
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=4, radius=float(radius))
    me = bpy.data.meshes.new(name + "_M")
    bm.to_mesh(me)
    bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    ob.location = Vector(loc)

    mat = bpy.data.materials.new(name + "_Mat")
    mat.use_nodes = True
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    bs = N["Principled BSDF"]

    col_lin = sk.hex_lin(hex_col)
    dim_lin = tuple(c * 0.16 + 0.015 for c in col_lin)

    # Mix vibrant color -> muted obsidian ceramic when eliminated (RGBA sockets: 0=Factor, 6=A, 7=B, out 2=Result)
    mix_col = N.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    mix_col.inputs[0].default_value = 0.0  # 0 = vibrant alive, 1 = dimmed eliminated
    mix_col.inputs[6].default_value = sk.rgba(col_lin)
    mix_col.inputs[7].default_value = sk.rgba(dim_lin)
    L.new(mix_col.outputs[2], bs.inputs["Base Color"])

    bs.inputs["Metallic"].default_value = 0.04
    bs.inputs["Roughness"].default_value = 0.065
    bs.inputs["IOR"].default_value = 1.52
    bs.inputs["Coat Weight"].default_value = 1.0
    bs.inputs["Coat Roughness"].default_value = 0.02
    if "Thin Film Thickness" in bs.inputs:
        bs.inputs["Thin Film Thickness"].default_value = 260.0
        bs.inputs["Thin Film IOR"].default_value = 1.38
    if "Diffuse Roughness" in bs.inputs:
        bs.inputs["Diffuse Roughness"].default_value = 0.22

    # Crisp luminous core + Fresnel jewel rim so every 24px color reads in 0.1s on mobile!
    lw = N.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.32
    pow_n = N.new("ShaderNodeMath")
    pow_n.operation = "POWER"
    pow_n.inputs[1].default_value = 1.9
    L.new(lw.outputs["Facing"], pow_n.inputs[0])

    # Rim (0.45..1.05) scaled by per-frame glow value
    add_base = N.new("ShaderNodeMath")
    add_base.operation = "ADD"
    add_base.inputs[1].default_value = 0.38
    L.new(pow_n.outputs["Value"], add_base.inputs[0])

    glow_val = N.new("ShaderNodeValue")
    glow_val.outputs[0].default_value = 0.72

    mul_em = N.new("ShaderNodeMath")
    mul_em.operation = "MULTIPLY"
    L.new(add_base.outputs["Value"], mul_em.inputs[0])
    L.new(glow_val.outputs["Value"], mul_em.inputs[1])

    L.new(mix_col.outputs[2], bs.inputs["Emission Color"])
    L.new(mul_em.outputs["Value"], bs.inputs["Emission Strength"])

    ob.data.materials.append(mat)
    return ob, glow_val, mix_col


def make_emissive_point_cloud(sc: bpy.types.Scene, name: str, emit_strength: float = 2.4) -> bpy.types.Object:
    """Fast Geometry Nodes point cloud reading linear-RGB `pcol` and radius `prad` (no shadows)."""
    me = bpy.data.meshes.new(name + "_M")
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    ob.visible_shadow = False

    mat = bpy.data.materials.new(name + "_Mat")
    mat.use_nodes = True
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    N.clear()
    out = N.new("ShaderNodeOutputMaterial")
    em = N.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = float(emit_strength)
    attr = N.new("ShaderNodeAttribute")
    attr.attribute_name = "pcol"
    L.new(attr.outputs["Color"], em.inputs["Color"])
    L.new(em.outputs["Emission"], out.inputs["Surface"])

    mod = ob.modifiers.new("Pts", "NODES")
    ng = bpy.data.node_groups.new(name + "_GN", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    gn, gl = ng.nodes, ng.links
    gi = gn.new("NodeGroupInput")
    go = gn.new("NodeGroupOutput")
    m2p = gn.new("GeometryNodeMeshToPoints")
    pr = gn.new("GeometryNodeInputNamedAttribute")
    pr.data_type = "FLOAT"
    pr.inputs["Name"].default_value = "prad"
    sm = gn.new("GeometryNodeSetMaterial")
    sm.inputs["Material"].default_value = mat
    gl.new(gi.outputs["Geometry"], m2p.inputs["Mesh"])
    gl.new(pr.outputs["Attribute"], m2p.inputs["Radius"])
    gl.new(m2p.outputs["Points"], sm.inputs["Geometry"])
    gl.new(sm.outputs["Geometry"], go.inputs["Geometry"])
    mod.node_group = ng
    return ob


def update_point_cloud(ob: bpy.types.Object, pts: np.ndarray, rads: np.ndarray, cols_lin: np.ndarray) -> None:
    me = ob.data
    me.clear_geometry()
    n = len(pts)
    if n == 0:
        ob.hide_render = True
        return
    ob.hide_render = False
    me.from_pydata(pts.tolist(), [], [])
    a_r = me.attributes.new("prad", "FLOAT", "POINT")
    a_r.data.foreach_set("value", rads.astype(np.float32))
    a_c = me.attributes.new("pcol", "FLOAT_COLOR", "POINT")
    rgba_arr = np.ones((n, 4), dtype=np.float32)
    rgba_arr[:, :3] = cols_lin
    a_c.data.foreach_set("color", rgba_arr.ravel())
    me.update()


# ---------------------------------------------------------------------------
# Main Scene Construction & Resumable Render Loop
# ---------------------------------------------------------------------------
def main() -> None:
    sim_path, out_dir, mode, frames_spec, spp = parse_cli()
    os.makedirs(out_dir, exist_ok=True)

    d = np.load(sim_path)
    fps = int(d["fps"])
    n_frames = int(d["n_frames"])
    n_orbs = int(d["n_orbs"])
    n_rings = int(d["n_rings"])
    orb_hex = [str(h) for h in d["orb_hex"]]
    r_rings = d["r_rings"]
    ring_wall = float(d["ring_wall"])
    half_w = 0.5 * ring_wall
    gap_deg = d["gap_deg"]
    ball_r = float(d["ball_r"])
    elim_ring = int(d["elim_ring"])
    hero_stills = d["hero_stills"]

    video_t = d["video_t"]
    time_scale = d["time_scale"]
    pos = d["pos"]
    radii = d["radii"]
    alive = d["alive"]
    glow = d["glow"]
    phi = d["phi"]
    ring_flash = d["ring_flash"]
    ring_scale = d["ring_scale"]
    ring_locked = d["ring_locked"]
    gate_open = d["gate_open"]
    shutter_close = d["shutter_close"]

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
    sp_c = d["sp_c"]

    frames_to_render = parse_frames(frames_spec, n_frames, hero_stills)
    if not frames_to_render:
        print("[scene] No frames selected; exiting.", flush=True)
        return

    # Linear RGB palette for trails, sparks & shockwaves:
    # 0..7 = 8 marbles, 8 = radiant champagne gold, 9 = shutter crimson-gold
    pal_hex = orb_hex + ["#F6D98C", "#FF5468"]
    pal_lin = np.array([sk.hex_lin(h) for h in pal_hex], dtype=np.float32)

    # 1) Fresh Scene + Elevated-2.5D Fast Cycles OptiX + OIDN GPU Setup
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
    # Explicit resumable skip below handles already-rendered PNGs cleanly without placeholder files
    sc.render.use_overwrite = True
    sc.render.use_placeholder = False

    # 2) Grounded Honed-Obsidian 2.5D Stage + Recessed Circular Groove + Studio Rig + 95mm Telephoto Cam
    e2d.setup_2d_stage(
        sc,
        theme_name="obsidian_gold",
        arena_shape="circle",
        arena_radius=1.03,
        stage_y=0.075,
        groove_depth=0.018,
        cam_lens=95.0,
        cam_dist=12.0,
        shift_y=0.030,
        local_dir=SCRIPT_DIR,
    )

    # 3) 10 Concentric Chamfered 18k Champagne Gold C-Rings (seated flush at y=0.036 -> crisp contact shadows!)
    RING_Y = 0.036
    RING_THICK = 0.052
    ring_objs: list[bpy.types.Object] = []
    ring_em_nodes: list[bpy.types.Node] = []

    gold_flash_rgba = sk.rgba(sk.hex_lin("#FFE6A3"))
    lock_flash_rgba = sk.rgba(sk.hex_lin("#FF5A6E"))

    for ri in range(n_rings):
        rmat, em_node = make_ring_flash_material(
            f"RingGold_{ri:02d}",
            spec.metal_base_hex,
            spec.metal_edge_hex,
            spec.metal_rough,
        )
        rob = e2d.make_chamfered_c_ring(
            sc,
            name=f"CRing_{ri:02d}",
            r_in=float(r_rings[ri]) - half_w,
            r_out=float(r_rings[ri]) + half_w,
            thick=RING_THICK,
            gap_deg=float(gap_deg[ri]),
            mat=rmat,
            y_center=RING_Y,
            segs=68 + ri * 4,
            bevel_w=0.0032,
        )
        ring_objs.append(rob)
        ring_em_nodes.append(em_node)

    # Ring 0 Gate Shutter (locks gap during 0.0-2.0s Tribal Lock-In, retracts cleanly at t=2.0s!)
    gate_mat, gate_em = make_ring_flash_material(
        "GateShutter_Mat", "#F2CE7E", "#FFF1C7", (0.14, 0.20),
    )
    gate_ob = make_arc_shutter(
        sc, "GateShutter",
        r_in=float(r_rings[0]) - half_w * 0.92,
        r_out=float(r_rings[0]) + half_w * 0.92,
        thick=RING_THICK * 0.92,
        gap_deg=float(gap_deg[0]),
        mat=gate_mat,
        y_center=0.0,
        segs=16,
        bevel_w=0.0028,
    )
    gate_ob.location = Vector((0.0, RING_Y, 0.0))
    gate_ob.parent = ring_objs[0]

    # Ring 5 (elim_ring) Elimination Shutter (snaps closed at t_elim behind Final 4!)
    elim_mat, elim_em = make_ring_flash_material(
        "ElimShutter_Mat", "#B88450", "#FFD4A0", (0.16, 0.24),
    )
    elim_ob = make_arc_shutter(
        sc, "ElimShutter",
        r_in=float(r_rings[elim_ring]) - half_w * 0.94,
        r_out=float(r_rings[elim_ring]) + half_w * 0.94,
        thick=RING_THICK * 0.94,
        gap_deg=float(gap_deg[elim_ring]),
        mat=elim_mat,
        y_center=0.0,
        segs=14,
        bevel_w=0.0028,
    )
    elim_ob.location = Vector((0.0, RING_Y, 0.0))
    elim_ob.parent = ring_objs[elim_ring]
    elim_ob.hide_render = True

    # 4) 8 Vivid Lacquered-Ceramic Jewel Marbles (instant 8-color readability + crisp speculars!)
    ORB_Y = 0.035
    orb_objs: list[bpy.types.Object] = []
    orb_glow_nodes: list[bpy.types.Node] = []
    orb_dim_nodes: list[bpy.types.Node] = []
    for k in range(n_orbs):
        oob, g_node, dim_node = make_jewel_ceramic_orb(
            sc, f"Marble_{k}", ball_r, (0.0, ORB_Y, 0.0), orb_hex[k],
        )
        orb_objs.append(oob)
        orb_glow_nodes.append(g_node)
        orb_dim_nodes.append(dim_node)

    # 5) Subtle Velocity Trails & Pre-Allocated Micro-Sparks Point Clouds
    trail_ob = make_emissive_point_cloud(sc, "VelocityTrails", emit_strength=1.55)
    spark_ob = make_emissive_point_cloud(sc, "MicroSparks", emit_strength=3.20)

    # 6) Pre-Allocated Shockwave Ring Pool (14 unit rings — zero per-frame object creation!)
    POOL_SW = 14
    sw_pool: list[tuple[bpy.types.Object, bpy.types.Node]] = []
    for i_sw in range(POOL_SW):
        sw_ob = e2d.make_shockwave_ring(
            sc,
            name=f"Shockwave_{i_sw:02d}",
            radius=1.0,
            tube_r=0.0085,
            loc=(0.0, 0.004, 0.0),
            hex_col="#F6D98C",
            strength=0.0,
        )
        sw_ob.hide_render = True
        sw_em = next(n for n in sw_ob.data.materials[0].node_tree.nodes if n.type == "EMISSION")
        sw_pool.append((sw_ob, sw_em))

    # -----------------------------------------------------------------------
    # Resumable Per-Frame Update & Render Loop
    # -----------------------------------------------------------------------
    t_loop0 = time.time()
    rendered_cnt = 0

    for fr in frames_to_render:
        out_png = os.path.join(out_dir, f"f_{fr:04d}.png")
        if os.path.exists(out_png) and os.path.getsize(out_png) > 1024:
            continue

        t0_f = time.time()
        tv = float(video_t[fr])
        ts_cur = float(time_scale[fr])

        # --- Update 10 C-Rings (rot_y = -phi in XZ right-handed coords!) ---
        for ri in range(n_rings):
            rs = float(ring_scale[fr, ri])
            rob = ring_objs[ri]
            if rs < 0.015:
                rob.hide_render = True
            else:
                rob.hide_render = False
                rob.scale = (rs, 1.0, rs)
                rob.rotation_euler = (0.0, -float(phi[fr, ri]), 0.0)
                fl = float(ring_flash[fr, ri])
                em_n = ring_em_nodes[ri]
                if ri == elim_ring and bool(ring_locked[fr, ri]) and fl > 0.05:
                    em_n.inputs["Color"].default_value = lock_flash_rgba
                    em_n.inputs["Strength"].default_value = fl * 2.2
                else:
                    em_n.inputs["Color"].default_value = gold_flash_rgba
                    em_n.inputs["Strength"].default_value = fl * 1.65

        # --- Update Ring 0 Gate Shutter ---
        g_op = float(gate_open[fr])
        if g_op >= 0.98 or ring_objs[0].hide_render:
            gate_ob.hide_render = True
        else:
            gate_ob.hide_render = False
            s_g = max(0.02, 1.0 - g_op)
            gate_ob.scale = (1.0, 1.0, s_g)
            pulse_g = 0.28 + 0.22 * math.sin(2.0 * math.pi * 1.5 * tv)
            gate_em.inputs["Strength"].default_value = pulse_g * (1.0 - g_op)

        # --- Update Ring 5 Elimination Shutter ---
        sh_cl = float(shutter_close[fr])
        if sh_cl <= 0.01 or ring_objs[elim_ring].hide_render:
            elim_ob.hide_render = True
        else:
            elim_ob.hide_render = False
            elim_ob.scale = (1.0, 1.0, sh_cl)
            fl_e = float(ring_flash[fr, elim_ring])
            elim_em.inputs["Color"].default_value = lock_flash_rgba
            elim_em.inputs["Strength"].default_value = 0.18 + fl_e * 2.4

        # --- Update 8 Marbles ---
        for k in range(n_orbs):
            rk = float(radii[fr, k])
            oob = orb_objs[k]
            if rk < 0.0015:
                oob.hide_render = True
                continue
            oob.hide_render = False
            oob.location = (float(pos[fr, k, 0]), ORB_Y, float(pos[fr, k, 1]))
            sc_k = rk / ball_r
            oob.scale = (sc_k, sc_k, sc_k)
            is_al = bool(alive[fr, k])
            orb_dim_nodes[k].inputs[0].default_value = 0.0 if is_al else 0.92
            orb_glow_nodes[k].outputs[0].default_value = float(glow[fr, k]) * (0.68 if is_al else 0.12)

        # --- Update Subtle Velocity Trails (alive marbles only, clean behind marbles!) ---
        t_pts: list[tuple[float, float, float]] = []
        t_rads: list[float] = []
        t_cols: list[np.ndarray] = []
        if tv > 2.02:
            # Slightly longer frame-window during 0.28x slow-mo so trails stay sleek & smooth
            tlen = 18 if ts_cur < 0.55 else 10
            sub_s = 2
            for k in range(n_orbs):
                if not bool(alive[fr, k]) or float(radii[fr, k]) < 0.005:
                    continue
                col_k = pal_lin[k]
                for back in range(tlen):
                    f_hi = fr - back
                    f_lo = f_hi - 1
                    if f_lo < 0:
                        break
                    p1 = pos[f_hi, k]
                    p0 = pos[f_lo, k]
                    seg_d = math.hypot(float(p1[0] - p0[0]), float(p1[1] - p0[1]))
                    if seg_d < 0.0012:
                        continue
                    for s_i in range(sub_s):
                        frac = s_i / float(sub_s)
                        age = (back + frac) / float(tlen)
                        px = float(p1[0]) * (1.0 - frac) + float(p0[0]) * frac
                        pz = float(p1[1]) * (1.0 - frac) + float(p0[1]) * frac
                        t_pts.append((px, ORB_Y + 0.012 + 0.012 * age, pz))
                        t_rads.append(ball_r * 0.52 * ((1.0 - age) ** 1.45))
                        t_cols.append(col_k * ((1.0 - age) ** 1.25 * 0.72))
        if t_pts:
            update_point_cloud(
                trail_ob,
                np.array(t_pts, dtype=np.float32),
                np.array(t_rads, dtype=np.float32),
                np.array(t_cols, dtype=np.float32),
            )
        else:
            update_point_cloud(
                trail_ob,
                np.zeros((0, 3), dtype=np.float32),
                np.zeros(0, dtype=np.float32),
                np.zeros((0, 3), dtype=np.float32),
            )

        # --- Update Pre-Allocated Shockwave Pool ---
        sw_dt = tv - sw_t
        sw_mask = (sw_dt >= 0.0) & (sw_dt < sw_life)
        active_sw = np.where(sw_mask)[0]
        # Keep most recent POOL_SW shockwaves
        if len(active_sw) > POOL_SW:
            active_sw = active_sw[-POOL_SW:]
        for slot in range(POOL_SW):
            sw_ob, sw_em = sw_pool[slot]
            if slot < len(active_sw):
                idx_s = int(active_sw[slot])
                u = float(sw_dt[idx_s] / max(1e-4, sw_life[idx_s]))
                ease = 1.0 - (1.0 - u) ** 2.4
                r_cur = float(sw_r0[idx_s]) + (float(sw_r1[idx_s]) - float(sw_r0[idx_s])) * ease
                sw_ob.hide_render = False
                sw_ob.location = (float(sw_x[idx_s]), 0.005, float(sw_z[idx_s]))
                # Keep tube visually razor-crisp regardless of expansion radius
                sw_ob.scale = (r_cur, min(1.0, max(0.35, r_cur)), r_cur)
                c_idx = int(sw_col[idx_s])
                c_lin = pal_lin[c_idx] if 0 <= c_idx < len(pal_lin) else pal_lin[8]
                sw_em.inputs["Color"].default_value = sk.rgba(tuple(c_lin.tolist()))
                sw_em.inputs["Strength"].default_value = ((1.0 - u) ** 2.0) * 3.1
            else:
                sw_ob.hide_render = True

        # --- Update Pre-Allocated Micro-Sparks Cloud ---
        if len(sp_t) > 0:
            sp_dt = tv - sp_t
            sp_mask = (sp_dt >= 0.0) & (sp_dt < sp_life)
            if np.any(sp_mask):
                dm = sp_dt[sp_mask]
                u = dm / sp_life[sp_mask]
                drag = (1.0 - np.exp(-2.3 * dm)) / 2.3
                sx = sp_x[sp_mask] + sp_vx[sp_mask] * drag
                sz = sp_z[sp_mask] + sp_vz[sp_mask] * drag - 0.5 * 0.95 * dm * dm
                sy = 0.012 + np.sin(dm * 6.0 + sp_x[sp_mask] * 5.0) * 0.018 * u
                s_pts = np.stack([sx, sy, sz], axis=1).astype(np.float32)
                s_rads = (sp_r[sp_mask] * (1.0 - u * u)).astype(np.float32)
                s_cols = pal_lin[sp_c[sp_mask]] * ((1.0 - 0.45 * u)[:, None])
                update_point_cloud(spark_ob, s_pts, s_rads, s_cols)
            else:
                update_point_cloud(
                    spark_ob,
                    np.zeros((0, 3), dtype=np.float32),
                    np.zeros(0, dtype=np.float32),
                    np.zeros((0, 3), dtype=np.float32),
                )

        # --- Render Frame ---
        sc.frame_set(fr)
        sc.render.filepath = out_png
        bpy.ops.render.render(write_still=True)
        rendered_cnt += 1
        dt_f = time.time() - t0_f
        print(f"[scene] frame {fr:04d}/{n_frames - 1:04d} ({dt_f:.2f}s)", flush=True)

    tot_dt = time.time() - t_loop0
    avg_dt = tot_dt / max(1, rendered_cnt)
    print(f"[scene] done: rendered {rendered_cnt} frames in {tot_dt:.1f}s (avg {avg_dt:.2f}s/f)", flush=True)


if __name__ == "__main__":
    main()
