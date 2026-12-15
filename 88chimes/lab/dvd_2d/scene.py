r"""Blazing-Fast Elevated-2.5D Cycles Scene for `dvd_2d`
("Wait for the exact corner hit", 35.00s @ 60fps = 2,100 frames, `obsidian_gold`).

CLI:
    blender.exe -b --factory-startup --python-exit-code 1 -P scene.py -- \
        <sim.npz> <out_dir> <mode:still|rough|final> <frames:0-N|csv|hero> [spp]

Architecture & Performance Design (< 1.0 s/frame @ 1080x1920, 40 spp OIDN GPU):
  - Grounded `obsidian_gold` honed-obsidian backplate + custom recessed rectangular groove
    (`arena_shape="none"`) + 95mm telephoto camera (`cam_dist=12.0, shift_y=0.030`).
  - Machined 18k champagne-gold rectangular bezel (`1.84 x 1.32 BU`, 4 independent 45-deg
    mitered & 2-seg geometrically-chamfered F82 Gabor-brushed rails that ignite individually
    on wall impact and blaze simultaneously on both Right + Top rails at `t = 31.80s`!).
  - 4 precision watchmaking L-shaped gold corner-caliper target ticks + 4 luminous miter
    corner jewel pins (`BL, BR, TL, TR`) showing proximity lock-on and exact 0.00 mm hit.
  - Custom chamfered rounded-lozenge hero puck (`0.30 x 0.18 BU`): brushed dark-titanium
    anodized body + 18k gold inner bezel collar + dual-shell optical crystal lens over a
    luminous jewel core & center optical stripe that shifts hue smoothly on every bounce!
  - Pre-allocated instanced geometric trail ribbon pool (`127` segments), shockwave torus
    pool (`6`), and micro-spark pool (`88`) — ZERO per-frame mesh rebuilds or BVH churn!
  - Strictly ZERO `ShaderNodeBevel`, ZERO `VolumeScatter`, ZERO Random-Walk `SSS`.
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
# 1. CLI Arguments & Simulation Load
# ---------------------------------------------------------------------------
argv = sys.argv[sys.argv.index("--") + 1 :]
SIM_PATH = argv[0]
OUT_DIR = argv[1]
MODE_RAW = argv[2].lower() if len(argv) > 2 else "still"
MODE = "still" if MODE_RAW in ("still", "stills") else MODE_RAW
FRAMES_ARG = argv[3] if len(argv) > 3 else "hero"
SPP_ARG = int(argv[4]) if len(argv) > 4 else None
os.makedirs(OUT_DIR, exist_ok=True)

d = np.load(SIM_PATH)
FPS = int(d["fps"])
N_FRAMES = int(d["n_frames"])
ARENA_W = float(d["arena_w"])
ARENA_H = float(d["arena_h"])
PUCK_W = float(d["puck_w"])
PUCK_H = float(d["puck_h"])
CORNER_FRAME = int(d["corner_frame"])
HERO_STILLS = [int(x) for x in d["hero_stills"]]

PALETTE_HEX = [str(x) for x in d["palette_hex"]]
PALETTE_LIN = [sk.hex_lin(h) for h in PALETTE_HEX]
GOLD_FLASH_LIN = sk.hex_lin("#FFD982")

PUCK_POS = d["puck_pos"]          # (N, 2)
PUCK_RGB = d["puck_rgb"]          # (N, 3) sRGB [0..1]
PUCK_GLOW = d["puck_glow"]        # (N,)
PUCK_SQUASH = d["puck_squash"]    # (N, 2)
RAIL_FLASH = d["rail_flash"]      # (N, 4) [L, R, B, T]
CORNER_GLOW = d["corner_glow"]    # (N, 4) [BL, BR, TL, TR]

TRAIL_PTS = d["trail_pts"]        # (N, 128, 2)
TRAIL_RGB = d["trail_rgb"]        # (N, 128, 3) sRGB [0..1]
TRAIL_ALPHA = d["trail_alpha"]    # (N, 128)

WAVE_POS = d["wave_pos"]          # (N, MAX_WAVES, 2)
WAVE_RAD = d["wave_rad"]          # (N, MAX_WAVES)
WAVE_ALPHA = d["wave_alpha"]      # (N, MAX_WAVES)
WAVE_COL = d["wave_col"]          # (N, MAX_WAVES)

SPARK_POS = d["spark_pos"]        # (N, MAX_SPARKS, 3)
SPARK_RAD = d["spark_rad"]        # (N, MAX_SPARKS)
SPARK_COL = d["spark_col"]        # (N, MAX_SPARKS)
SPARK_ALPHA = d["spark_alpha"]    # (N, MAX_SPARKS)

N_TRAIL_PTS = TRAIL_PTS.shape[1]
N_TRAIL_SEGS = N_TRAIL_PTS - 1
MAX_WAVES = WAVE_RAD.shape[1]
MAX_SPARKS = SPARK_RAD.shape[1]

# Exact non-clipping shallow-relief Y-layering (camera at y=-12.0 looking +Y):
#   Shockwaves: y = -0.044 (shadow-free foreground)
#   Sparks:     y ~ -0.036 (shadow-free foreground)
#   Puck Root:  y = +0.016 (lens front -0.0205, chassis rear +0.042; zero self-occlusion!)
#   Gold Frame: y = +0.036 (thick=0.114 -> spans [-0.021, +0.093], mitered & chamfered)
#   Trail:      y = +0.072 (shadow-free luminous geometric ribbon behind puck & above tray)
#   Obsid Tray: y = +0.095 (thick=0.012 -> spans [+0.089, +0.101])
#   Groove:     y = +0.099 (thick=0.018 -> recessed channel seated on backplate)
#   Stage:      y = +0.108 (honed obsidian architectural backplate)
STAGE_Y = 0.108
GROOVE_Y = 0.099
TRAY_Y = 0.095
TRAIL_Y = 0.072
FRAME_Y = 0.036
FRAME_THICK = 0.114
FRAME_BORDER = 0.058
PUCK_Y = 0.016
WAVE_Y = -0.044
HIDE_LOC = Vector((0.0, 5.0, 0.0))


def srgb_arr_to_lin(rgb: np.ndarray) -> tuple[float, float, float]:
    return sk.srgb_to_linear((float(rgb[0]), float(rgb[1]), float(rgb[2])))


# ---------------------------------------------------------------------------
# 2. Fast Cycles Materials (ZERO ShaderNodeBevel, ZERO Volume, ZERO SSS!)
# ---------------------------------------------------------------------------

def _wire_rail_ignition(mat: bpy.types.Material) -> tuple[bpy.types.ShaderNodeValue, bpy.types.ShaderNodeRGB]:
    """Add lightweight impact-ignition emission layer to a Gabor-brushed 18k gold rail material."""
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    out = next(n for n in N if n.type == "OUTPUT_MATERIAL")
    old_link = out.inputs["Surface"].links[0]
    bsdf_sock = old_link.from_socket
    L.remove(old_link)

    val = N.new("ShaderNodeValue")
    val.outputs[0].default_value = 0.0
    rgb_n = N.new("ShaderNodeRGB")
    rgb_n.outputs[0].default_value = sk.rgba(GOLD_FLASH_LIN)

    # LayerWeight Fresnel boosts glowing sheen along the chamfered gold bevel edges!
    lw = N.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.38
    add_f = N.new("ShaderNodeMath")
    add_f.operation = "ADD"
    add_f.inputs[1].default_value = 0.42
    L.new(lw.outputs["Facing"], add_f.inputs[0])

    mul = N.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    L.new(add_f.outputs["Value"], mul.inputs[0])
    L.new(val.outputs[0], mul.inputs[1])

    em = N.new("ShaderNodeEmission")
    L.new(rgb_n.outputs[0], em.inputs["Color"])
    L.new(mul.outputs["Value"], em.inputs["Strength"])

    add_sh = N.new("ShaderNodeAddShader")
    L.new(bsdf_sock, add_sh.inputs[0])
    L.new(em.outputs["Emission"], add_sh.inputs[1])
    L.new(add_sh.outputs["Shader"], out.inputs["Surface"])
    return val, rgb_n


def mat_instanced_emissive(name: str, max_strength: float = 2.8) -> bpy.types.Material:
    """Shared emissive shader driven per-object via `ob.color = (R_lin, G_lin, B_lin, alpha)`."""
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
    mul.inputs[1].default_value = float(max_strength)

    L.new(oi.outputs["Color"], em.inputs["Color"])
    L.new(oi.outputs["Alpha"], mul.inputs[0])
    L.new(mul.outputs["Value"], em.inputs["Strength"])
    L.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def mat_jewel_pin_emissive(name: str = "CornerPinJewel") -> bpy.types.Material:
    """Glossy obsidian-gold corner target jewel pin with `ob.color` proximity & lock glow."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    bs = N["Principled BSDF"]
    bs.inputs["Metallic"].default_value = 0.25
    bs.inputs["Roughness"].default_value = 0.12
    bs.inputs["Coat Weight"].default_value = 0.90
    bs.inputs["Coat Roughness"].default_value = 0.02

    oi = N.new("ShaderNodeObjectInfo")
    L.new(oi.outputs["Color"], bs.inputs["Base Color"])
    L.new(oi.outputs["Color"], bs.inputs["Emission Color"])

    mul = N.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = 2.60
    L.new(oi.outputs["Alpha"], mul.inputs[0])
    L.new(mul.outputs["Value"], bs.inputs["Emission Strength"])
    return mat


# ---------------------------------------------------------------------------
# 3. Clean Chamfered 2.5D Horological Geometry Builders
# ---------------------------------------------------------------------------

def _shade_smooth_auto(ob: bpy.types.Object, angle_deg: float = 35.0) -> None:
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    try:
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angle_deg), keep_sharp_edges=True)
    except Exception:
        pass
    ob.select_set(False)


def make_mitered_rail(
    sc: bpy.types.Scene,
    name: str,
    pts_2d: list[tuple[float, float]],
    thick: float,
    y_center: float,
    mat: bpy.types.Material,
    bevel_w: float = 0.0085,
) -> bpy.types.Object:
    """Build one 45-deg mitered trapezoid gold bezel rail in XZ plane with 2-seg chamfers."""
    bm = bmesh.new()
    hy = 0.5 * thick
    front = [bm.verts.new((px, y_center - hy, pz)) for px, pz in pts_2d]
    back = [bm.verts.new((px, y_center + hy, pz)) for px, pz in pts_2d]
    bm.faces.new(front)
    bm.faces.new(list(reversed(back)))
    n = len(pts_2d)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((front[i], front[j], back[j], back[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.bevel(
        bm, geom=list(bm.edges), offset=float(bevel_w),
        segments=2, profile=0.58, affect="EDGES", clamp_overlap=True,
    )
    me = bpy.data.meshes.new(name + "_M")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    ob.data.materials.append(mat)
    _shade_smooth_auto(ob)
    return ob


def _rounded_rect_loop(w: float, h: float, r: float, segs_corner: int = 8) -> list[tuple[float, float]]:
    hw = 0.5 * w
    hh = 0.5 * h
    rc = min(r, hw * 0.92, hh * 0.92)
    centers = [
        (hw - rc, hh - rc, 0.0, 0.5 * math.pi),
        (-hw + rc, hh - rc, 0.5 * math.pi, math.pi),
        (-hw + rc, -hh + rc, math.pi, 1.5 * math.pi),
        (hw - rc, -hh + rc, 1.5 * math.pi, 2.0 * math.pi),
    ]
    pts: list[tuple[float, float]] = []
    for cx, cz, a0, a1 in centers:
        for i in range(segs_corner + 1):
            a = a0 + (a1 - a0) * (i / segs_corner)
            pts.append((cx + rc * math.cos(a), cz + rc * math.sin(a)))
    return pts


def build_rounded_lozenge_mesh(
    name: str,
    w: float,
    h: float,
    thick: float,
    corner_r: float,
    bevel_w: float = 0.006,
    segs_corner: int = 8,
) -> bpy.types.Mesh:
    """Build a crisp rounded-rectangle lozenge in XZ plane with 2-seg geometric chamfers."""
    pts = _rounded_rect_loop(w, h, corner_r, segs_corner=segs_corner)
    bm = bmesh.new()
    hy = 0.5 * thick
    front = [bm.verts.new((px, -hy, pz)) for px, pz in pts]
    back = [bm.verts.new((px, +hy, pz)) for px, pz in pts]
    bm.faces.new(front)
    bm.faces.new(list(reversed(back)))
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((front[i], front[j], back[j], back[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    sharp = [e for e in bm.edges if e.calc_face_angle(0.0) > math.radians(38.0)]
    if bevel_w > 0.0 and sharp:
        bmesh.ops.bevel(
            bm, geom=sharp, offset=float(bevel_w),
            segments=2, profile=0.58, affect="EDGES", clamp_overlap=True,
        )
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return me


def build_rounded_bezel_collar_mesh(
    name: str,
    w_out: float,
    h_out: float,
    w_in: float,
    h_in: float,
    thick: float,
    r_out: float,
    r_in: float,
    bevel_w: float = 0.0022,
    segs_corner: int = 8,
) -> bpy.types.Mesh:
    """Build a precision chamfered hollow rounded-rect gold collar framing the puck jewel lens."""
    p_out = _rounded_rect_loop(w_out, h_out, r_out, segs_corner=segs_corner)
    p_in = _rounded_rect_loop(w_in, h_in, r_in, segs_corner=segs_corner)
    bm = bmesh.new()
    hy = 0.5 * thick
    n = len(p_out)
    fo = [bm.verts.new((x, -hy, z)) for x, z in p_out]
    bo = [bm.verts.new((x, +hy, z)) for x, z in p_out]
    fi = [bm.verts.new((x, -hy, z)) for x, z in p_in]
    bi = [bm.verts.new((x, +hy, z)) for x, z in p_in]
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((fo[i], fo[j], fi[j], fi[i]))  # front face
        bm.faces.new((bi[i], bi[j], bo[j], bo[i]))  # back face
        bm.faces.new((fo[i], bo[i], bo[j], fo[j]))  # outer wall
        bm.faces.new((fi[i], fi[j], bi[j], bi[i]))  # inner wall
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    sharp = [e for e in bm.edges if e.calc_face_angle(0.0) > math.radians(38.0)]
    if bevel_w > 0.0 and sharp:
        bmesh.ops.bevel(
            bm, geom=sharp, offset=float(bevel_w),
            segments=2, profile=0.58, affect="EDGES", clamp_overlap=True,
        )
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return me


def build_torus_mesh(name: str, radius: float, tube_r: float, segs_maj: int = 56, segs_min: int = 10) -> bpy.types.Mesh:
    """Crisp thin torus mesh in XZ plane centered at origin."""
    bm = bmesh.new()
    grid = []
    for i in range(segs_maj):
        a = 2.0 * math.pi * i / segs_maj
        ca, sa = math.cos(a), math.sin(a)
        row = []
        for j in range(segs_min):
            b = 2.0 * math.pi * j / segs_min
            rr = radius + tube_r * math.cos(b)
            row.append(bm.verts.new((rr * ca, tube_r * math.sin(b), rr * sa)))
        grid.append(row)
    for i in range(segs_maj):
        r0 = grid[i]
        r1 = grid[(i + 1) % segs_maj]
        for j in range(segs_min):
            jn = (j + 1) % segs_min
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    return me


# ---------------------------------------------------------------------------
# 4. Build Scene Once (Persistent Cycles Data Keeps BVH Across All 2,100 Frames!)
# ---------------------------------------------------------------------------
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

spec = e2d.configure_fast_2d_render(
    sc,
    theme_name="obsidian_gold",
    mode=MODE,
    spp=SPP_ARG,
    res=(1080, 1920),
    fps=FPS,
)
stage_objs = e2d.setup_2d_stage(
    sc,
    theme_name="obsidian_gold",
    arena_shape="none",
    stage_y=STAGE_Y,
    groove_depth=0.018,
    cam_lens=95.0,
    cam_dist=12.0,
    shift_y=0.030,
)

# 1) Custom Recessed Obsidian Stage Groove + Honed Obsidian Interior Tray Bed (`1.84 x 1.32`)
m_groove = e2d.mat_matte_stage("StageGrooveRect", spec.groove_hex, (0.40, 0.52), diff_rough=0.64, bump_s=0.012)
groove_ob = e2d.make_chamfered_frame(
    sc,
    "StageGrooveRect",
    width=ARENA_W,
    height=ARENA_H,
    border=0.096,
    thick=0.018,
    mat=m_groove,
    y_center=GROOVE_Y,
    bevel_w=0.004,
)

m_tray = e2d.mat_matte_stage("ObsidianTrayBed", "#06080D", (0.38, 0.50), diff_rough=0.64, bump_s=0.012)
bm_tray = bmesh.new()
bmesh.ops.create_cube(bm_tray, size=1.0)
for v in bm_tray.verts:
    v.co.x *= ARENA_W + 0.024
    v.co.y *= 0.012
    v.co.z *= ARENA_H + 0.024
me_tray = bpy.data.meshes.new("ObsidianTrayBed_M")
bm_tray.to_mesh(me_tray)
bm_tray.free()
tray_ob = bpy.data.objects.new("ObsidianTrayBed", me_tray)
sc.collection.objects.link(tray_ob)
tray_ob.location = Vector((0.0, TRAY_Y, 0.0))
tray_ob.data.materials.append(m_tray)

# 2) Four Independent 45-Deg Mitered 18k Champagne-Gold Bezel Rails (`L, R, B, T`)
hw, hh = 0.5 * ARENA_W, 0.5 * ARENA_H
bw = FRAME_BORDER
rail_defs = [
    ("GoldRail_L", [(-hw, -hh), (-hw, hh), (-hw - bw, hh + bw), (-hw - bw, -hh - bw)]),
    ("GoldRail_R", [(hw, -hh), (hw + bw, -hh - bw), (hw + bw, hh + bw), (hw, hh)]),
    ("GoldRail_B", [(-hw, -hh), (-hw - bw, -hh - bw), (hw + bw, -hh - bw), (hw, -hh)]),
    ("GoldRail_T", [(-hw, hh), (hw, hh), (hw + bw, hh + bw), (-hw - bw, hh + bw)]),
]

rail_obs: list[bpy.types.Object] = []
rail_em_vals: list[bpy.types.ShaderNodeValue] = []
rail_em_cols: list[bpy.types.ShaderNodeRGB] = []

for rname, rpts in rail_defs:
    rmat = e2d.mat_anodized_metal_fast(
        f"{rname}_Mat",
        spec.metal_base_hex,
        spec.metal_edge_hex,
        r_range=spec.metal_rough,
        anisotropy=0.68,
        gabor_scale=95.0,
        bump_s=0.014,
        radial=False,
    )
    val_n, col_n = _wire_rail_ignition(rmat)
    rob = make_mitered_rail(sc, rname, rpts, thick=FRAME_THICK, y_center=FRAME_Y, mat=rmat, bevel_w=0.0085)
    rail_obs.append(rob)
    rail_em_vals.append(val_n)
    rail_em_cols.append(col_n)

# 3) Four Precision Watchmaking Corner Caliper Target Ticks & Glowing Corner Jewel Pins (`BL, BR, TL, TR`)
m_gold_trim = e2d.mat_anodized_metal_fast(
    "GoldCaliperTrim",
    spec.metal_base_hex,
    spec.metal_edge_hex,
    r_range=(0.12, 0.19),
    anisotropy=0.55,
    gabor_scale=120.0,
    bump_s=0.010,
)
m_corner_pin = mat_jewel_pin_emissive("CornerJewelPinMat")

# Shared precision corner jewel pin mesh (narrow beveled jewel facing -Y camera!)
bm_pin = bmesh.new()
bmesh.ops.create_cone(bm_pin, cap_ends=True, cap_tris=False, segments=28, radius1=0.016, radius2=0.011, depth=0.010)
for v in bm_pin.verts:
    v.co = Vector((v.co.x, -v.co.z, v.co.y))
bmesh.ops.recalc_face_normals(bm_pin, faces=bm_pin.faces)
me_pin = bpy.data.meshes.new("CornerJewelPin_M")
bm_pin.to_mesh(me_pin)
bm_pin.free()
me_pin.materials.append(m_corner_pin)

# Shared tiny corner-target hairline tick bar seated right on the front gold bezel face
bm_tick = bmesh.new()
bmesh.ops.create_cube(bm_tick, size=1.0)
for v in bm_tick.verts:
    v.co.x *= 0.068
    v.co.y *= 0.006
    v.co.z *= 0.0065
bmesh.ops.bevel(bm_tick, geom=list(bm_tick.edges), offset=0.0014, segments=2, profile=0.55, affect="EDGES", clamp_overlap=True)
me_tick = bpy.data.meshes.new("CornerCaliperTick_M")
bm_tick.to_mesh(me_tick)
bm_tick.free()
me_tick.materials.append(m_gold_trim)

corner_signs = [(-1.0, -1.0, "BL"), (1.0, -1.0, "BR"), (-1.0, 1.0, "TL"), (1.0, 1.0, "TR")]
corner_pin_obs: list[bpy.types.Object] = []
front_bezel_y = FRAME_Y - 0.5 * FRAME_THICK

for sx, sz, tag in corner_signs:
    # Luminous watchmaking jewel pin right on the 45-deg miter diagonal (proud of front bezel!)
    p_ob = bpy.data.objects.new(f"CornerPin_{tag}", me_pin)
    sc.collection.objects.link(p_ob)
    p_ob.location = Vector((sx * (hw + 0.029), front_bezel_y - 0.0055, sz * (hh + 0.029)))
    p_ob.color = (*GOLD_FLASH_LIN, 0.12)
    corner_pin_obs.append(p_ob)

    # Crisp L-shaped precision caliper target ticks marking the exact inner 90-deg corner!
    tx_ob = bpy.data.objects.new(f"CornerTickH_{tag}", me_tick)
    sc.collection.objects.link(tx_ob)
    tx_ob.location = Vector((sx * (hw - 0.032), front_bezel_y - 0.0032, sz * (hh + 0.011)))

    tz_ob = bpy.data.objects.new(f"CornerTickV_{tag}", me_tick)
    sc.collection.objects.link(tz_ob)
    tz_ob.location = Vector((sx * (hw + 0.011), front_bezel_y - 0.0032, sz * (hh - 0.032)))
    tz_ob.rotation_euler = (0.0, 0.5 * math.pi, 0.0)

# 4) Luxury Chamfered Anodized-Metal & Luminous-Glass Hero Puck (`0.30 x 0.18 BU`)
hero_root = bpy.data.objects.new("HeroPuckRoot", None)
sc.collection.objects.link(hero_root)
hero_root.location = Vector((0.0, PUCK_Y, 0.0))

# 4A) Brushed dark-titanium anodized chassis (local y in [-0.018, +0.026])
m_puck_body = e2d.mat_anodized_metal_fast(
    "PuckDarkTitanium",
    "#1C222D",
    "#546078",
    r_range=(0.15, 0.23),
    anisotropy=0.72,
    gabor_scale=115.0,
    bump_s=0.012,
    radial=False,
)
me_chassis = build_rounded_lozenge_mesh(
    "PuckChassis_M", w=PUCK_W, h=PUCK_H, thick=0.044, corner_r=0.026, bevel_w=0.0064, segs_corner=9,
)
puck_chassis = bpy.data.objects.new("PuckChassis", me_chassis)
sc.collection.objects.link(puck_chassis)
puck_chassis.location = Vector((0.0, 0.004, 0.0))
puck_chassis.data.materials.append(m_puck_body)
puck_chassis.parent = hero_root
_shade_smooth_auto(puck_chassis)

# 4B) Precision 18k champagne-gold recessed bezel collar (local y in [-0.034, -0.018], flush on chassis!)
me_collar = build_rounded_bezel_collar_mesh(
    "PuckGoldCollar_M",
    w_out=PUCK_W - 0.020, h_out=PUCK_H - 0.020,
    w_in=PUCK_W - 0.056, h_in=PUCK_H - 0.056,
    thick=0.016, r_out=0.022, r_in=0.015, bevel_w=0.0022, segs_corner=9,
)
puck_collar = bpy.data.objects.new("PuckGoldCollar", me_collar)
sc.collection.objects.link(puck_collar)
puck_collar.location = Vector((0.0, -0.0260, 0.0))
puck_collar.data.materials.append(m_gold_trim)
puck_collar.parent = hero_root
_shade_smooth_auto(puck_collar)

# 4C) Luminous Inner Optical Jewel Core + Bright Center Jewel Stripe (strictly in front of chassis!)
m_puck_core = mat_instanced_emissive("PuckJewelCoreMat", max_strength=2.60)
me_core = build_rounded_lozenge_mesh(
    "PuckJewelCore_M", w=PUCK_W - 0.064, h=PUCK_H - 0.064, thick=0.008, corner_r=0.014, bevel_w=0.0016, segs_corner=8,
)
puck_core = bpy.data.objects.new("PuckJewelCore", me_core)
sc.collection.objects.link(puck_core)
puck_core.location = Vector((0.0, -0.0225, 0.0))
puck_core.data.materials.append(m_puck_core)
puck_core.visible_shadow = False
puck_core.parent = hero_root
_shade_smooth_auto(puck_core)

# Sleek luminous horizontal jewel stripe inset cleanly in front of jewel core (local y in [-0.030, -0.027])
me_stripe = build_rounded_lozenge_mesh(
    "PuckJewelStripe_M", w=0.168, h=0.024, thick=0.003, corner_r=0.011, bevel_w=0.0008, segs_corner=6,
)
puck_stripe = bpy.data.objects.new("PuckJewelStripe", me_stripe)
sc.collection.objects.link(puck_stripe)
puck_stripe.location = Vector((0.0, -0.0285, 0.0))
puck_stripe.data.materials.append(m_puck_core)
puck_stripe.visible_shadow = False
puck_stripe.parent = hero_root
_shade_smooth_auto(puck_stripe)

# 4D) Flush Refractive Optical Crystal Cover Lens (local y in [-0.0365, -0.0305], proud cabochon highlight!)
m_puck_lens = e2d.mat_jewel_glass_shell(
    "PuckCrystalLensMat", tint_hex="#FFFFFF", roughness=0.020, ior=1.52, thin_film_nm=315.0,
)
me_lens = build_rounded_lozenge_mesh(
    "PuckCrystalLens_M", w=PUCK_W - 0.058, h=PUCK_H - 0.058, thick=0.006, corner_r=0.015, bevel_w=0.0018, segs_corner=9,
)
puck_lens = bpy.data.objects.new("PuckCrystalLens", me_lens)
sc.collection.objects.link(puck_lens)
puck_lens.location = Vector((0.0, -0.0335, 0.0))
puck_lens.data.materials.append(m_puck_lens)
puck_lens.parent = hero_root
_shade_smooth_auto(puck_lens)

# 5) Pre-Allocated Luminous Geometric Trail Ribbon Pool (`127` Instanced Strip Segments!)
m_trail = mat_instanced_emissive("TrailRibbonInstMat", max_strength=2.10)
bm_tr = bmesh.new()
bmesh.ops.create_cube(bm_tr, size=1.0)
for v in bm_tr.verts:
    v.co.y *= 0.002
me_trail_seg = bpy.data.meshes.new("TrailSegMaster_M")
bm_tr.to_mesh(me_trail_seg)
bm_tr.free()
me_trail_seg.materials.append(m_trail)

trail_obs: list[bpy.types.Object] = []
for k in range(N_TRAIL_SEGS):
    tob = bpy.data.objects.new(f"TrailSeg_{k:03d}", me_trail_seg)
    sc.collection.objects.link(tob)
    tob.location = HIDE_LOC.copy()
    tob.scale = Vector((1e-4, 1e-4, 1e-4))
    tob.color = (1.0, 1.0, 1.0, 0.0)
    tob.visible_shadow = False
    trail_obs.append(tob)

# 6) Pre-Allocated Shockwave Ring Pool (`MAX_WAVES = 6`)
WAVE_BASE_R = 0.30
m_wave = mat_instanced_emissive("ShockwaveInstMat", max_strength=3.20)
me_wave = build_torus_mesh("WaveMaster_M", radius=WAVE_BASE_R, tube_r=0.0046, segs_maj=56, segs_min=8)
me_wave.materials.append(m_wave)

wave_obs: list[bpy.types.Object] = []
for k in range(MAX_WAVES):
    wob = bpy.data.objects.new(f"Shockwave_{k}", me_wave)
    sc.collection.objects.link(wob)
    wob.location = HIDE_LOC.copy()
    wob.scale = Vector((1e-4, 1e-4, 1e-4))
    wob.color = (1.0, 1.0, 1.0, 0.0)
    wob.visible_shadow = False
    wave_obs.append(wob)

# 7) Pre-Allocated Micro-Spark Pool (`MAX_SPARKS = 88`)
m_spark = mat_instanced_emissive("SparkInstMat", max_strength=3.60)
bm_sp = bmesh.new()
bmesh.ops.create_icosphere(bm_sp, subdivisions=2, radius=1.0)
me_spark = bpy.data.meshes.new("SparkMaster_M")
bm_sp.to_mesh(me_spark)
bm_sp.free()
me_spark.polygons.foreach_set("use_smooth", [True] * len(me_spark.polygons))
me_spark.materials.append(m_spark)

spark_obs: list[bpy.types.Object] = []
for k in range(MAX_SPARKS):
    sob = bpy.data.objects.new(f"Spark_{k:02d}", me_spark)
    sc.collection.objects.link(sob)
    sob.location = HIDE_LOC.copy()
    sob.scale = Vector((1e-4, 1e-4, 1e-4))
    sob.color = (1.0, 1.0, 1.0, 0.0)
    sob.visible_shadow = False
    spark_obs.append(sob)


# ---------------------------------------------------------------------------
# 5. Per-Frame Transform & Shader Update (Zero Mesh Rebuilds, Zero BVH Churn!)
# ---------------------------------------------------------------------------

def update_frame(fr: int) -> None:
    sc.frame_set(fr)

    # 1) Hero Puck Position, Tactile Squash, Smooth Hue Shift & Luminous Core Glow
    px, pz = float(PUCK_POS[fr, 0]), float(PUCK_POS[fr, 1])
    sq_x, sq_z = float(PUCK_SQUASH[fr, 0]), float(PUCK_SQUASH[fr, 1])
    p_lin = srgb_arr_to_lin(PUCK_RGB[fr])
    p_glow = float(PUCK_GLOW[fr])

    hero_root.location = Vector((px, PUCK_Y, pz))
    hero_root.scale = Vector((sq_x, 1.0, sq_z))

    # Inner core carries rich jewel hue; center stripe lifts slightly toward warm incandescent white
    core_alpha = float(np.clip(p_glow / 2.60, 0.25, 1.60))
    puck_core.color = (p_lin[0], p_lin[1], p_lin[2], core_alpha)
    stripe_rgb = (
        p_lin[0] * 0.45 + 0.55,
        p_lin[1] * 0.45 + 0.55,
        p_lin[2] * 0.45 + 0.55,
    )
    puck_stripe.color = (*stripe_rgb, float(np.clip(core_alpha * 1.32, 0.45, 1.90)))

    # 2) Independent Ignition of the 4 Chamfered 18k Gold Bezel Rails (`L, R, B, T`)
    is_post_corner = fr >= CORNER_FRAME
    for wi in range(4):
        fl = float(RAIL_FLASH[fr, wi])
        rail_em_vals[wi].outputs[0].default_value = fl * (1.15 if is_post_corner else 0.78)
        if is_post_corner:
            rail_em_cols[wi].outputs[0].default_value = sk.rgba(GOLD_FLASH_LIN)
        else:
            # Blend champagne gold (65%) with the puck's current jewel hue (35%) on rail impact!
            mix_c = (
                GOLD_FLASH_LIN[0] * 0.65 + p_lin[0] * 0.35,
                GOLD_FLASH_LIN[1] * 0.65 + p_lin[1] * 0.35,
                GOLD_FLASH_LIN[2] * 0.65 + p_lin[2] * 0.35,
            )
            rail_em_cols[wi].outputs[0].default_value = sk.rgba(mix_c)

    # 3) 4 Precision Corner Jewel Pins (`BL, BR, TL, TR`)
    for ci in range(4):
        cg = float(CORNER_GLOW[fr, ci])
        if is_post_corner and ci == 3:
            c_col = (1.0, 0.92, 0.62)
        elif cg > 0.75:
            # Warm jewel-gold lock-on highlight
            c_col = (
                GOLD_FLASH_LIN[0] * 0.60 + p_lin[0] * 0.40,
                GOLD_FLASH_LIN[1] * 0.60 + p_lin[1] * 0.40,
                GOLD_FLASH_LIN[2] * 0.60 + p_lin[2] * 0.40,
            )
        else:
            c_col = GOLD_FLASH_LIN
        corner_pin_obs[ci].color = (*c_col, float(np.clip(cg * 0.55, 0.04, 1.80)))

    # 4) Delicate Fading Luminous Geometric Trail Ribbon (`127` Instanced Strip Segments)
    pts_f = TRAIL_PTS[fr]
    rgb_f = TRAIL_RGB[fr]
    alp_f = TRAIL_ALPHA[fr]
    for k in range(N_TRAIL_SEGS):
        tob = trail_obs[k]
        alp = 0.5 * (float(alp_f[k]) + float(alp_f[k + 1]))
        if alp <= 0.010:
            tob.location = HIDE_LOC
            tob.scale = (1e-4, 1e-4, 1e-4)
            tob.color = (0.0, 0.0, 0.0, 0.0)
            continue

        x0, z0 = float(pts_f[k, 0]), float(pts_f[k, 1])
        x1, z1 = float(pts_f[k + 1, 0]), float(pts_f[k + 1, 1])
        dx, dz = x1 - x0, z1 - z0
        seg_len = math.hypot(dx, dz)
        if seg_len < 1e-5:
            tob.location = HIDE_LOC
            tob.scale = (1e-4, 1e-4, 1e-4)
            tob.color = (0.0, 0.0, 0.0, 0.0)
            continue

        u_pos = (k + 0.5) / float(N_TRAIL_SEGS)
        width = (0.0042 + 0.0115 * (u_pos ** 1.15)) * (1.20 if is_post_corner else 1.0)
        ang = math.atan2(dz, dx)
        c_lin = srgb_arr_to_lin(0.5 * (rgb_f[k] + rgb_f[k + 1]))

        tob.location = (0.5 * (x0 + x1), TRAIL_Y, 0.5 * (z0 + z1))
        # Exact +Y Euler rotation aligning local +X -> (cos ang, 0, sin ang) is ry = -ang!
        tob.rotation_euler = (0.0, -ang, 0.0)
        tob.scale = (seg_len + width * 0.65, 1.0, width)
        tob.color = (c_lin[0], c_lin[1], c_lin[2], float(alp * 0.85))

    # 5) Pre-Allocated Shockwave Rings
    for k in range(MAX_WAVES):
        wob = wave_obs[k]
        rad = float(WAVE_RAD[fr, k])
        alp = float(WAVE_ALPHA[fr, k])
        if rad > 0.004 and alp > 0.010:
            wx, wz = float(WAVE_POS[fr, k, 0]), float(WAVE_POS[fr, k, 1])
            cr, cg, cb = PALETTE_LIN[int(WAVE_COL[fr, k])]
            s_xy = rad / WAVE_BASE_R
            wob.location = (wx, WAVE_Y, wz)
            wob.scale = (s_xy, max(0.35, 1.0 / (0.65 + 0.35 * s_xy)), s_xy)
            wob.color = (cr * 0.72 + 0.28, cg * 0.72 + 0.28, cb * 0.72 + 0.28, alp)
        else:
            wob.location = HIDE_LOC
            wob.scale = (1e-4, 1e-4, 1e-4)
            wob.color = (0.0, 0.0, 0.0, 0.0)

    # 6) Pre-Allocated Micro-Sparks
    for k in range(MAX_SPARKS):
        sob = spark_obs[k]
        rad = float(SPARK_RAD[fr, k])
        alp = float(SPARK_ALPHA[fr, k])
        if rad > 0.0008 and alp > 0.015:
            sx = float(SPARK_POS[fr, k, 0])
            sy = float(SPARK_POS[fr, k, 1])
            sz = float(SPARK_POS[fr, k, 2])
            cr, cg, cb = PALETTE_LIN[int(SPARK_COL[fr, k])]
            sob.location = (sx, sy, sz)
            sob.scale = (rad, rad, rad)
            sob.color = (cr * 0.62 + 0.38, cg * 0.62 + 0.38, cb * 0.62 + 0.38, alp)
        else:
            sob.location = HIDE_LOC
            sob.scale = (1e-4, 1e-4, 1e-4)
            sob.color = (0.0, 0.0, 0.0, 0.0)

    bpy.context.view_layer.update()


# ---------------------------------------------------------------------------
# 6. Frame Range Parser & Persistent-Data Render Loop
# ---------------------------------------------------------------------------

def parse_frames(spec_str: str) -> list[int]:
    s_low = spec_str.strip().lower()
    if s_low == "hero":
        return HERO_STILLS
    if s_low == "auto":
        if MODE == "still":
            return HERO_STILLS
        if MODE == "rough":
            return list(range(0, N_FRAMES, 2))
        return list(range(0, N_FRAMES))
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
    return [f for f in out if 0 <= f < N_FRAMES]


frames_to_render = parse_frames(FRAMES_ARG)
print(
    f"[dvd_2d/scene] theme=obsidian_gold mode={MODE} spp={sc.cycles.samples} "
    f"res={sc.render.resolution_x}x{sc.render.resolution_y} ({sc.render.resolution_percentage}%) "
    f"rendering {len(frames_to_render)} frames -> {OUT_DIR}",
    flush=True,
)

for idx, fr in enumerate(frames_to_render):
    fname = f"still_{idx + 1:02d}_f{fr:04d}.png" if MODE == "still" else f"f_{fr:04d}.png"
    out_png = os.path.join(OUT_DIR, fname)
    if os.path.exists(out_png) and os.path.getsize(out_png) > 0:
        print(f"skip existing {fname}", flush=True)
        continue
    t0 = time.time()
    update_frame(fr)
    sc.render.filepath = out_png
    bpy.ops.render.render(write_still=True)
    dt = time.time() - t0
    print(f"rendered {fname} (t={fr / FPS:.2f}s) in {dt:.2f}s", flush=True)
