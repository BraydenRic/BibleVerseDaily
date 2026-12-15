r"""Blazing-Fast Elevated-2.5D Cycles Scene for `twins_2d`
("Red grows to break it — Blue shrinks to escape", 35.0s @ 60fps, `travertine_studio`).

    blender.exe -b --factory-startup --python-exit-code 1 \
      -P scene.py -- <sim.npz> <out_dir> <mode:still|rough|final> <frames:0-N|csv|hero> [spp]

Design & Performance Architecture (< 1.2 s/frame @ 40 spp OIDN GPU, 1080x1920):
  - Sunlit Andreas Wannerstedt `travertine_studio` backplate (`stage_y=+0.220m`) + recessed Roman
    travertine circular shadow groove (`arena_radius=1.00`) + straight-on 95mm telephoto camera
    (`cam_lens=95.0, cam_dist=12.0, shift_y=0.030`).
  - Heavy chamfered anodized dark-titanium C-ring (`#2B3038`, `r_in=0.95, r_out=1.045, gap=16°`)
    with procedural amber-gold hairline stress-crack shader + 11 aligned radial fracture seam
    filaments, AND 12 matching pre-built chamfered titanium arc segments (hidden behind camera
    until `shatter_frame` if `winner == 1`, then swapped seamlessly with ZERO mesh rebuilds!).
  - Glossy lacquered terracotta RED ceramic marble (`#D9634A`) + glossy lacquered cobalt BLUE
    ceramic marble (`#476EA4`), each built with `e2d.make_ceramic_orb`, enriched with subtle
    hand-thrown mineral sheen, symmetric normal-aligned squash-stretch rigs, and smooth 2.5D
    cabochon depth so giant Red NEVER clips the travertine backplate even at 100% fill!
  - Pre-allocated shockwave ring pool (6: 2 Red, 2 Blue, 2 Gold) + micro-spark droplet pool (60).
  - ZERO ShaderNodeBevel, ZERO VolumeScatter, ZERO Random-Walk SSS.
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

import studio_kit as sk  # noqa: E402
import elevated_2d_kit as e2d  # noqa: E402

# ---------------------------------------------------------------------------
# 1. CLI Parsing & Simulation Load
# ---------------------------------------------------------------------------
argv = sys.argv[sys.argv.index("--") + 1:]
SIM_PATH = argv[0]
OUT_DIR = argv[1]
MODE_RAW = argv[2].lower() if len(argv) > 2 else "final"
MODE = "still" if MODE_RAW in ("still", "stills") else MODE_RAW
FRAMES_ARG = argv[3] if len(argv) > 3 else "hero"
SPP_ARG = int(argv[4]) if len(argv) > 4 else None
os.makedirs(OUT_DIR, exist_ok=True)

d = np.load(SIM_PATH)
FPS = int(d["fps"])
N_FRAMES = int(d["n_frames"])
R_IN = float(d["r_in"])
R_OUT = float(d["r_out"])
GAP_DEG = float(d["gap_deg"])
RING_Y_CENTER = float(d["ring_y_center"])
WINNER = int(d["winner"])                # 1 = RED SHATTERS, 2 = BLUE ESCAPES
SHATTER_FRAME = int(d["shatter_frame"])
HERO_STILLS = [int(f) for f in d["hero_stills"]]

RED_POS = d["red_pos"]
RED_RAD = d["red_rad"]
RED_SPIN = d["red_spin"]
RED_SQUASH = d["red_squash"]
RED_SQUASH_ANG = d["red_squash_ang"]

BLUE_POS = d["blue_pos"]
BLUE_RAD = d["blue_rad"]
BLUE_SPIN = d["blue_spin"]
BLUE_SQUASH = d["blue_squash"]
BLUE_SQUASH_ANG = d["blue_squash_ang"]

RING_ANG = d["ring_ang"]
RING_JITTER = d["ring_jitter"]
RING_STRESS = d["ring_stress"]
RING_FLASH = d["ring_flash"]

SHARD_A0_DEG = d["shard_a0_deg"]
SHARD_A1_DEG = d["shard_a1_deg"]
SHARD_SPLIT_DEG = d["shard_split_deg"]
SHARD_CENTROID_LOCAL = d["shard_centroid_local"]
SHARD_POS = d["shard_pos"]
SHARD_ROT = d["shard_rot"]
SHARD_EMBER = d["shard_ember"]

WAVE_T = d["wave_t"]
WAVE_X = d["wave_x"]
WAVE_Z = d["wave_z"]
WAVE_MAX_R = d["wave_max_r"]
WAVE_DUR = d["wave_dur"]
WAVE_KIND = d["wave_kind"]

SP_T = d["sp_t"]
SP_X = d["sp_x"]
SP_Z = d["sp_z"]
SP_VX = d["sp_vx"]
SP_VZ = d["sp_vz"]
SP_R = d["sp_r"]
SP_LIFE = d["sp_life"]
SP_KIND = d["sp_kind"]

STAGE_Y = 0.220
RING_THICK = 0.172  # y: +0.030 (front) .. +0.202 (back, nested right above groove at 0.205!)
HIDE_LOC = Vector((0.0, -25.0, 0.0))

# Color kinds (matching sim.py)
KIND_RED = 0
KIND_BLUE = 1
KIND_GOLD = 2

# ---------------------------------------------------------------------------
# 2. Scene, Stage, Lighting & Camera (`travertine_studio`)
# ---------------------------------------------------------------------------
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
spec = e2d.configure_fast_2d_render(
    sc,
    theme_name="travertine_studio",
    mode=MODE,
    spp=SPP_ARG,
    res=(1080, 1920),
    fps=FPS,
)
stage_objs = e2d.setup_2d_stage(
    sc,
    theme_name="travertine_studio",
    arena_shape="circle",
    arena_radius=1.00,
    stage_y=STAGE_Y,
    groove_depth=0.018,
    cam_lens=95.0,
    cam_dist=12.0,
    shift_y=0.030,
)

# ---------------------------------------------------------------------------
# 3. Fast Tactile Materials (ZERO ShaderNodeBevel, ZERO SSS, ZERO Volume!)
# ---------------------------------------------------------------------------

def _add_stress_crack_glow(
    mat: bpy.types.Material,
    glow_hex: str = "#FFA838",
    crack_scale: float = 10.5,
    crack_width: float = 0.055,
    uniform_ember: bool = False,
) -> bpy.types.ShaderNodeValue:
    """Wire a zero-overhead animated amber-gold stress-crack or cooling-ember glow into an anodized metal mat."""
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    out = next(n for n in N if n.type == "OUTPUT_MATERIAL")
    old_link = out.inputs["Surface"].links[0]
    bsdf_sock = old_link.from_socket
    L.remove(old_link)

    val = N.new("ShaderNodeValue")
    val.outputs[0].default_value = 0.0

    em = N.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = sk.rgba(sk.hex_lin(glow_hex))

    if uniform_ember:
        fres = N.new("ShaderNodeLayerWeight")
        fres.inputs["Blend"].default_value = 0.35
        mul = N.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        L.new(fres.outputs["Facing"], mul.inputs[0])
        L.new(val.outputs[0], mul.inputs[1])
        L.new(mul.outputs["Value"], em.inputs["Strength"])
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

        mul = N.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        L.new(mr.outputs["Result"], mul.inputs[0])
        L.new(val.outputs[0], mul.inputs[1])
        L.new(mul.outputs["Value"], em.inputs["Strength"])

    add_sh = N.new("ShaderNodeAddShader")
    L.new(bsdf_sock, add_sh.inputs[0])
    L.new(em.outputs["Emission"], add_sh.inputs[1])
    L.new(add_sh.outputs["Shader"], out.inputs["Surface"])
    return val


def _enhance_ceramic_glaze(
    mat: bpy.types.Material,
    deep_hex: str,
    hero_hex: str,
    hi_hex: str,
) -> None:
    """Enrich glossy ceramic orb with subtle hand-thrown kiln mineral tonal variation (zero SSS!)."""
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    bs = N["Principled BSDF"]
    bs.inputs["Coat Weight"].default_value = 0.94
    bs.inputs["Coat Roughness"].default_value = 0.022
    bs.inputs["Specular IOR Level"].default_value = 0.56

    tc = N.new("ShaderNodeTexCoord")
    n_col = N.new("ShaderNodeTexNoise")
    n_col.inputs["Scale"].default_value = 2.8
    n_col.inputs["Detail"].default_value = 5.0
    n_col.inputs["Roughness"].default_value = 0.55
    L.new(tc.outputs["Object"], n_col.inputs["Vector"])

    cr = N.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].position = 0.22
    cr.color_ramp.elements[0].color = sk.rgba(sk.hex_lin(deep_hex))
    e_mid = cr.color_ramp.elements.new(0.55)
    e_mid.color = sk.rgba(sk.hex_lin(hero_hex))
    cr.color_ramp.elements[2].position = 0.86
    cr.color_ramp.elements[2].color = sk.rgba(sk.hex_lin(hi_hex))
    L.new(n_col.outputs["Fac"], cr.inputs["Fac"])
    L.new(cr.outputs["Color"], bs.inputs["Base Color"])


m_ring = e2d.mat_anodized_metal_fast(
    "TitaniumMainRing",
    spec.metal_base_hex,
    spec.metal_edge_hex,
    r_range=spec.metal_rough,
    anisotropy=0.65,
    radial=True,
)
ring_stress_val = _add_stress_crack_glow(m_ring, glow_hex="#FFA838", crack_scale=10.5, crack_width=0.055, uniform_ember=False)

m_shard = e2d.mat_anodized_metal_fast(
    "TitaniumShard",
    spec.metal_base_hex,
    spec.metal_edge_hex,
    r_range=spec.metal_rough,
    anisotropy=0.65,
    radial=False,
)
shard_ember_val = _add_stress_crack_glow(m_shard, glow_hex="#FF9C30", uniform_ember=True)

m_crack = sk.mat_emissive_filament("StressCrackGlow", sk.hex_lin("#FFB040"), strength=0.0)
crack_em_node = next(n for n in m_crack.node_tree.nodes if n.type == "EMISSION")

# ---------------------------------------------------------------------------
# 4. Main Anodized Dark-Titanium C-Ring (16° Gap) + 11 Glowing Seam Filaments
# ---------------------------------------------------------------------------
main_ring = e2d.make_chamfered_c_ring(
    sc,
    "MainRing",
    r_in=R_IN,
    r_out=R_OUT,
    thick=RING_THICK,
    gap_deg=GAP_DEG,
    mat=m_ring,
    y_center=RING_Y_CENTER,
    segs=120,
    bevel_w=0.008,
)

# 11 hairline radial fracture seam filaments sitting flush on MainRing's front face at exact shard splits!
crack_obs: list[bpy.types.Object] = []
crack_y = RING_Y_CENTER - RING_THICK * 0.5 - 0.0008
for idx, ang_deg in enumerate(SHARD_SPLIT_DEG):
    a = math.radians(float(ang_deg))
    bm = bmesh.new()
    hw = 0.0032
    hy = 0.0022
    pts = [
        (R_IN + 0.005, 0.0),
        (R_IN + (R_OUT - R_IN) * 0.35, 0.0045 if idx % 2 == 0 else -0.0045),
        (R_IN + (R_OUT - R_IN) * 0.70, -0.0038 if idx % 2 == 0 else 0.0038),
        (R_OUT - 0.005, 0.0),
    ]
    ca, sa = math.cos(a), math.sin(a)
    tx, tz = -sa, ca
    ring_loops = []
    for rr, off in pts:
        cx_p = rr * ca + off * tx
        cz_p = rr * sa + off * tz
        v0 = bm.verts.new((cx_p - hw * tx, crack_y - hy, cz_p - hw * tz))
        v1 = bm.verts.new((cx_p + hw * tx, crack_y - hy, cz_p + hw * tz))
        v2 = bm.verts.new((cx_p + hw * tx, crack_y + hy, cz_p + hw * tz))
        v3 = bm.verts.new((cx_p - hw * tx, crack_y + hy, cz_p - hw * tz))
        ring_loops.append((v0, v1, v2, v3))
    for j in range(len(ring_loops) - 1):
        p0, p1 = ring_loops[j], ring_loops[j + 1]
        for q in range(4):
            qn = (q + 1) % 4
            bm.faces.new((p0[q], p0[qn], p1[qn], p1[q]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(f"Crack_{idx:02d}_M")
    bm.to_mesh(me)
    bm.free()
    c_ob = bpy.data.objects.new(f"Crack_{idx:02d}", me)
    sc.collection.objects.link(c_ob)
    c_ob.data.materials.append(m_crack)
    c_ob.parent = main_ring
    c_ob.visible_shadow = False
    crack_obs.append(c_ob)

# ---------------------------------------------------------------------------
# 5. Pre-Built 12 Matching Chamfered Titanium Arc Segments (Zero Rebuild!)
# ---------------------------------------------------------------------------

def make_chamfered_arc_shard(
    name: str,
    a0_deg: float,
    a1_deg: float,
    cx_l: float,
    cz_l: float,
    mat: bpy.types.Material,
    bevel_w: float = 0.008,
) -> bpy.types.Object:
    """Build one beveled dark-titanium arc segment centered at (cx_l, 0, cz_l) matching MainRing 1:1."""
    a0 = math.radians(float(a0_deg))
    a1 = math.radians(float(a1_deg))
    n_steps = max(8, int(round((a1_deg - a0_deg) / 2.5)))
    hy = 0.5 * RING_THICK

    bm = bmesh.new()
    rings = []
    for i in range(n_steps + 1):
        ang = a0 + (a1 - a0) * (i / n_steps)
        ca, sa = math.cos(ang), math.sin(ang)
        v0 = bm.verts.new((R_IN * ca - cx_l, -hy, R_IN * sa - cz_l))
        v1 = bm.verts.new((R_OUT * ca - cx_l, -hy, R_OUT * sa - cz_l))
        v2 = bm.verts.new((R_OUT * ca - cx_l, +hy, R_OUT * sa - cz_l))
        v3 = bm.verts.new((R_IN * ca - cx_l, +hy, R_IN * sa - cz_l))
        rings.append((v0, v1, v2, v3))

    for i in range(n_steps):
        a = rings[i]
        b = rings[i + 1]
        for j in range(4):
            jn = (j + 1) % 4
            bm.faces.new((a[j], a[jn], b[jn], b[j]))

    bm.faces.new((rings[0][0], rings[0][3], rings[0][2], rings[0][1]))
    bm.faces.new((rings[-1][0], rings[-1][1], rings[-1][2], rings[-1][3]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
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
    ob.location = HIDE_LOC.copy()
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    try:
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35.0), keep_sharp_edges=True)
    except Exception:
        pass
    ob.select_set(False)
    return ob


shard_obs: list[bpy.types.Object] = []
for k in range(len(SHARD_A0_DEG)):
    sh = make_chamfered_arc_shard(
        f"Shard_{k:02d}",
        float(SHARD_A0_DEG[k]),
        float(SHARD_A1_DEG[k]),
        float(SHARD_CENTROID_LOCAL[k, 0]),
        float(SHARD_CENTROID_LOCAL[k, 1]),
        m_shard,
        bevel_w=0.008,
    )
    shard_obs.append(sh)

# ---------------------------------------------------------------------------
# 6. Twin Glossy Ceramic Marbles: Terracotta RED (#D9634A) & Cobalt BLUE (#476EA4)
# ---------------------------------------------------------------------------
red_squash = bpy.data.objects.new("RedSquash", None)
sc.collection.objects.link(red_squash)
red_marble = e2d.make_ceramic_orb(
    sc,
    "RedMarble",
    radius=1.0,
    loc=(0.0, 0.0, 0.0),
    hex_col="#D9634A",
    coat=0.94,
)
_enhance_ceramic_glaze(red_marble.data.materials[0], "#C45139", "#D9634A", "#E88066")
red_marble.parent = red_squash

blue_squash = bpy.data.objects.new("BlueSquash", None)
sc.collection.objects.link(blue_squash)
blue_marble = e2d.make_ceramic_orb(
    sc,
    "BlueMarble",
    radius=1.0,
    loc=(0.0, 0.0, 0.0),
    hex_col="#476EA4",
    coat=0.94,
)
_enhance_ceramic_glaze(blue_marble.data.materials[0], "#325385", "#476EA4", "#6B93CC")
blue_marble.parent = blue_squash

# ---------------------------------------------------------------------------
# 7. Pre-Built Shockwave Pool (6 Rings) & Micro-Spark Droplet Pool (60)
# ---------------------------------------------------------------------------
WAVE_HEX = {KIND_RED: "#D9634A", KIND_BLUE: "#476EA4", KIND_GOLD: "#E8AE3E"}
wave_pools: dict[int, list[tuple[bpy.types.Object, bpy.types.ShaderNodeEmission]]] = {
    KIND_RED: [],
    KIND_BLUE: [],
    KIND_GOLD: [],
}
for wk in (KIND_RED, KIND_BLUE, KIND_GOLD):
    for wi in range(2):
        wob = e2d.make_shockwave_ring(
            sc,
            f"Shock_k{wk}_{wi}",
            radius=1.0,
            tube_r=0.018 if wk == KIND_GOLD else 0.020,
            loc=(0.0, -25.0, 0.0),
            hex_col=WAVE_HEX[wk],
            strength=1.6,
        )
        em_n = next(n for n in wob.data.materials[0].node_tree.nodes if n.type == "EMISSION")
        wave_pools[wk].append((wob, em_n))

m_sp_red = e2d.mat_ceramic("SparkRed", "#D9634A", r_range=(0.08, 0.14), coat=0.85, emission_strength=0.28)
m_sp_blue = e2d.mat_ceramic("SparkBlue", "#476EA4", r_range=(0.08, 0.14), coat=0.85, emission_strength=0.32)
m_sp_gold = sk.mat_emissive_filament("SparkGold", sk.hex_lin("#F2B649"), strength=1.80)
SPARK_MATS = {KIND_RED: m_sp_red, KIND_BLUE: m_sp_blue, KIND_GOLD: m_sp_gold}

bm_sp = bmesh.new()
bmesh.ops.create_icosphere(bm_sp, subdivisions=2, radius=1.0)
me_sp = bpy.data.meshes.new("SparkDot_M")
bm_sp.to_mesh(me_sp)
bm_sp.free()
me_sp.polygons.foreach_set("use_smooth", [True] * len(me_sp.polygons))

spark_pools: dict[int, list[bpy.types.Object]] = {KIND_RED: [], KIND_BLUE: [], KIND_GOLD: []}
for sk_kind in (KIND_RED, KIND_BLUE, KIND_GOLD):
    for si in range(20):
        sob = bpy.data.objects.new(f"Spark_k{sk_kind}_{si:02d}", me_sp.copy())
        sc.collection.objects.link(sob)
        sob.data.materials.append(SPARK_MATS[sk_kind])
        sob.location = HIDE_LOC.copy()
        sob.scale = (0.01, 0.01, 0.01)
        sob.visible_shadow = False
        spark_pools[sk_kind].append(sob)

# ---------------------------------------------------------------------------
# 8. Per-Frame Transform & Material Update (Zero Geometry Rebuild!)
# ---------------------------------------------------------------------------

def _pose_marble(
    squash_rig: bpy.types.Object,
    marble_ob: bpy.types.Object,
    bx: float,
    bz: float,
    br: float,
    bsp: float,
    sq: float,
    sq_ang: float,
) -> None:
    """Pose ceramic marble with smooth 2.5D cabochon depth (NEVER clips backplate at stage_y=0.220!)."""
    r_y = br / math.sqrt(1.0 + (br / 0.205) ** 2)
    y_ball = STAGE_Y - r_y - 0.006
    squash_rig.location = Vector((bx, y_ball, bz))
    squash_rig.rotation_euler = (0.0, -sq_ang, 0.0)
    squash_rig.scale = (1.0 - sq, 1.0 + 0.35 * sq, 1.0 + 0.65 * sq)
    marble_ob.rotation_euler = (0.0, sq_ang - bsp, 0.0)
    marble_ob.scale = (br, r_y, br)


def update_frame(fr: int) -> None:
    tv = fr / float(FPS)

    # 1) Twin Glossy Ceramic Marbles (RED + BLUE)
    _pose_marble(
        red_squash, red_marble,
        float(RED_POS[fr, 0]), float(RED_POS[fr, 1]),
        float(RED_RAD[fr]), float(RED_SPIN[fr]),
        float(RED_SQUASH[fr]), float(RED_SQUASH_ANG[fr]),
    )
    _pose_marble(
        blue_squash, blue_marble,
        float(BLUE_POS[fr, 0]), float(BLUE_POS[fr, 1]),
        float(BLUE_RAD[fr]), float(BLUE_SPIN[fr]),
        float(BLUE_SQUASH[fr]), float(BLUE_SQUASH_ANG[fr]),
    )

    # 2) Dark-Titanium C-Ring <-> 12 Shattered Arc Segments Swap (when WINNER == 1!)
    stress = float(RING_STRESS[fr])
    r_flash = float(RING_FLASH[fr])
    shattered_now = (WINNER == 1) and (fr >= SHATTER_FRAME)

    if not shattered_now:
        jx, jz = float(RING_JITTER[fr, 0]), float(RING_JITTER[fr, 1])
        rang = float(RING_ANG[fr])
        main_ring.location = Vector((jx, 0.0, jz))
        main_ring.rotation_euler = (0.0, -rang, 0.0)

        ring_stress_val.outputs[0].default_value = float(stress * 3.5 + 0.22 * r_flash * stress)
        crack_strength = max(0.0, (stress - 0.08) / 0.92) ** 1.25 * 5.4
        crack_em_node.inputs["Strength"].default_value = float(crack_strength)
        c_vis = crack_strength > 0.04
        for cob in crack_obs:
            cob.scale = (1.0, 1.0, 1.0) if c_vis else (0.0001, 0.0001, 0.0001)
            cob.location = Vector((0.0, 0.0, 0.0)) if c_vis else HIDE_LOC

        for sh in shard_obs:
            sh.location = HIDE_LOC
    else:
        main_ring.location = HIDE_LOC
        ring_stress_val.outputs[0].default_value = 0.0
        crack_em_node.inputs["Strength"].default_value = 0.0
        shard_ember_val.outputs[0].default_value = float(SHARD_EMBER[fr]) * 2.3
        for k, sh in enumerate(shard_obs):
            px, py, pz = float(SHARD_POS[fr, k, 0]), float(SHARD_POS[fr, k, 1]), float(SHARD_POS[fr, k, 2])
            rx, ry, rz = float(SHARD_ROT[fr, k, 0]), float(SHARD_ROT[fr, k, 1]), float(SHARD_ROT[fr, k, 2])
            sh.location = Vector((px, py, pz))
            sh.rotation_euler = (rx, ry, rz)

    # 3) Active Localized Impact Shockwaves (up to 2 per color simultaneously)
    active_w: dict[int, list] = {KIND_RED: [], KIND_BLUE: [], KIND_GOLD: []}
    idx_w = int(np.searchsorted(WAVE_T, tv, side="right")) - 1
    k_scan = idx_w
    while k_scan >= 0 and (tv - float(WAVE_T[k_scan])) < 0.72:
        age = tv - float(WAVE_T[k_scan])
        wdur = float(WAVE_DUR[k_scan])
        if 0.0 <= age < wdur:
            wk = int(WAVE_KIND[k_scan])
            if wk in active_w and len(active_w[wk]) < 2:
                active_w[wk].append((age, wdur, float(WAVE_X[k_scan]), float(WAVE_Z[k_scan]), float(WAVE_MAX_R[k_scan])))
        k_scan -= 1

    for wk, pool in wave_pools.items():
        lst = active_w[wk]
        for slot_i, (wob, em_n) in enumerate(pool):
            if slot_i < len(lst):
                age, wdur, wx, wz, wmax = lst[slot_i]
                u = age / wdur
                rad_now = 0.04 + (wmax - 0.04) * (1.0 - (1.0 - u) ** 2.4)
                fade = (1.0 - u) ** 1.8
                wob.location = Vector((wx, 0.018, wz))
                wob.scale = (rad_now, max(0.25, 1.0 - 0.65 * u), rad_now)
                base_s = 2.6 if wk == KIND_GOLD else 1.45
                em_n.inputs["Strength"].default_value = float(base_s * fade)
            else:
                wob.location = HIDE_LOC
                em_n.inputs["Strength"].default_value = 0.0

    # 4) Active Tactile Micro-Spark Droplets (zero mesh rebuild!)
    alive_mask = (SP_T <= tv) & (tv < (SP_T + SP_LIFE))
    alive_idx = np.nonzero(alive_mask)[0]
    used = {KIND_RED: 0, KIND_BLUE: 0, KIND_GOLD: 0}
    for s_id in alive_idx[::-1]:
        sk_k = int(SP_KIND[s_id])
        pool = spark_pools.get(sk_k)
        if pool is None or used[sk_k] >= len(pool):
            continue
        sob = pool[used[sk_k]]
        used[sk_k] += 1
        age = tv - float(SP_T[s_id])
        life = float(SP_LIFE[s_id])
        u = age / max(life, 1e-4)
        drag = 1.0 - math.exp(-age * 2.4)
        sx = float(SP_X[s_id]) + float(SP_VX[s_id]) * (drag / 2.4)
        sz = float(SP_Z[s_id]) + float(SP_VZ[s_id]) * (drag / 2.4) - 0.5 * 1.4 * (age * age)
        sr = float(SP_R[s_id]) * max(0.05, 1.0 - u * 0.88)
        sob.location = Vector((sx, 0.014, sz))
        sob.scale = (sr, sr, sr)

    for sk_k, pool in spark_pools.items():
        for j in range(used[sk_k], len(pool)):
            pool[j].location = HIDE_LOC


# ---------------------------------------------------------------------------
# 9. Frame Parser & Persistent-Data Render Loop
# ---------------------------------------------------------------------------

def parse_frames(spec_str: str) -> list[int]:
    if spec_str in ("hero", "auto"):
        if MODE == "still" or spec_str == "hero":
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
    f"[twins_2d/scene] theme=travertine_studio mode={MODE} spp={sc.cycles.samples} "
    f"res={sc.render.resolution_x}x{sc.render.resolution_y} ({sc.render.resolution_percentage}%) "
    f"rendering {len(frames_to_render)} frames...",
    flush=True,
)

for idx, fr in enumerate(frames_to_render):
    fname = f"still_{idx+1:02d}_f{fr:04d}.png" if MODE == "still" else f"f_{fr:04d}.png"
    out_png = os.path.join(OUT_DIR, fname)
    if os.path.exists(out_png) and os.path.getsize(out_png) > 0:
        print(f"skip existing {fname}", flush=True)
        continue
    t0 = time.time()
    update_frame(fr)
    sc.render.filepath = out_png
    bpy.ops.render.render(write_still=True)
    dt = time.time() - t0
    print(f"rendered {fname} (t={fr/FPS:.2f}s) in {dt:.2f}s", flush=True)
