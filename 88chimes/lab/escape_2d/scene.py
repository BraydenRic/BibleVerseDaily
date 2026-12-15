r"""Blazing-Fast Elevated-2.5D Cycles Scene for `escape_2d`
("20 rings — wait for the final one", 35.0s @ 60fps, `obsidian_gold`).

    blender.exe -b --factory-startup --python-exit-code 1 \
      -P scene.py -- <sim.npz> <out_dir> <mode:still|rough|final> <frames:0-N|csv|hero> [spp]

Design & Performance Architecture (< 1.2 s/frame @ 40 spp OIDN GPU, 1080x1920):
  - Honed Obsidian studio backplate (`stage_y=0.080`) + machined circular recessed shadow
    groove (`arena_radius=1.06`) + straight-on 95mm telephoto camera (`cam_dist=12.0, shift_y=0.030`).
  - 19 chamfered 18k champagne-gold C-rings (`r = 0.20..0.95`, 2-seg geometric chamfers) with
    individual flash + smooth outward shatter/dissolve opacity nodes (parked behind camera once
    dissolved so later frames render even faster!).
  - 1 heavy outer SOLID TITANIUM BOSS RING (`#5E6776`, `r = 0.99..1.06`, ZERO GAP!) with 16
    individually animated molten-gold jagged hairline fracture seams + procedural stress craze,
    AND 16 matching pre-built chamfered titanium arc shards (parked behind camera until
    `shatter_frame`, then swapped seamlessly 1:1 with ZERO mesh rebuilds!).
  - 2 luxury dual-shell optical jewel orbs: Amber Gold (`#FFB64D`) + Glacier Cyan (`#36D6EA`,
    parked behind camera until Ring 10 Twin Split!), each on a normal-aligned squash-stretch rig
    with 6 tapered luminous motion-trail droplets.
  - Pre-allocated shockwave ring pool (6) + micro-spark droplet pool (60).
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
for p in (LAB_DIR, SCRIPT_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

import studio_kit as sk  # noqa: E402
import elevated_2d_kit as e2d  # noqa: E402


# ---------------------------------------------------------------------------
# 1. CLI Parsing & Simulation Load
# ---------------------------------------------------------------------------

def parse_cli() -> tuple[str, str, str, str, int | None]:
    if "--" not in sys.argv:
        raise SystemExit(
            "Usage: blender -b --factory-startup -P scene.py -- "
            "<sim.npz> <out_dir> <mode:still|rough|final> <frames:0-N|csv|hero> [spp]"
        )
    argv = sys.argv[sys.argv.index("--") + 1:]
    if len(argv) < 2:
        raise SystemExit(f"Expected at least <sim.npz> <out_dir> after '--', got {argv}")
    sim_path = argv[0]
    out_dir = argv[1]
    mode_raw = argv[2].lower() if len(argv) > 2 else "final"
    mode = "still" if mode_raw in ("still", "stills") else mode_raw
    if mode not in ("still", "rough", "final"):
        raise ValueError(f"Unknown mode {mode!r}; expected still|rough|final")
    frames_spec = argv[3] if len(argv) > 3 else "hero"
    spp = int(argv[4]) if len(argv) > 4 else None
    return sim_path, out_dir, mode, frames_spec, spp


SIM_PATH, OUT_DIR, MODE, FRAMES_ARG, SPP_ARG = parse_cli()
os.makedirs(OUT_DIR, exist_ok=True)

d = np.load(SIM_PATH)
FPS = int(d["fps"])
N_FRAMES = int(d["n_frames"])
N_GOLD_RINGS = int(d["n_gold_rings"])
N_SHARDS = int(d["n_shards"])

R_GOLD_MID = d["r_gold_mid"]
GOLD_WALL = float(d["gold_wall"])
GOLD_HALF_W = 0.5 * GOLD_WALL
GAP_DEG = d["gap_deg"]

BOSS_R_IN = float(d["boss_r_in"])
BOSS_R_OUT = float(d["boss_r_out"])
BOSS_Y_CENTER = float(d["boss_y_center"])
BOSS_THICK = float(d["boss_thick"])
BALL_R = float(d["ball_r"])

SPLIT_FRAME = int(d["split_frame"])
SHATTER_FRAME = int(d["shatter_frame"])
HERO_STILLS = [int(f) for f in d["hero_stills"]]

ORB_POS = d["orb_pos"]                # (N, 2, 2)
ORB_ACTIVE = d["orb_active"]          # (N, 2)
ORB_SQUASH = d["orb_squash"]          # (N, 2)
ORB_SQUASH_ANG = d["orb_squash_ang"]  # (N, 2)
ORB_GLOW = d["orb_glow"]              # (N, 2)
ORB_TRAIL = d["orb_trail"]            # (N, 2, 6, 2)

RING_PHI = d["ring_phi"]              # (N, 19)
RING_STATE = d["ring_state"]          # (N, 19)  0=intact, 1=dissolving, 2=gone
RING_DISSOLVE = d["ring_dissolve"]    # (N, 19)  0..1
RING_FLASH = d["ring_flash"]          # (N, 19)

BOSS_PHI = d["boss_phi"]              # (N,)
BOSS_JITTER = d["boss_jitter"]        # (N, 2)
BOSS_FLASH = d["boss_flash"]          # (N,)
BOSS_CRACK_GLOW = d["boss_crack_glow"]  # (N, 16)
BOSS_STRESS = d["boss_stress"]        # (N,)

SHARD_A0_DEG = d["shard_a0_deg"]
SHARD_A1_DEG = d["shard_a1_deg"]
SHARD_SPLIT_DEG = d["shard_split_deg"]
SHARD_CENTROID_LOCAL = d["shard_centroid_local"]
SHARD_POS = d["shard_pos"]            # (N, 16, 3)
SHARD_ROT = d["shard_rot"]            # (N, 16, 3)
SHARD_EMBER = d["shard_ember"]        # (N,)

WAVE_T = d["wave_t"]
WAVE_X = d["wave_x"]
WAVE_Z = d["wave_z"]
WAVE_R0 = d["wave_r0"]
WAVE_R1 = d["wave_r1"]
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

STAGE_Y = 0.080
GOLD_Y_CENTER = 0.018
GOLD_THICK = 0.050
ORB_Y = 0.002
HIDE_LOC = Vector((0.0, -25.0, 0.0))


# ---------------------------------------------------------------------------
# 2. Scene, Stage, Lighting & Camera (`obsidian_gold`)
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
    arena_shape="circle",
    arena_radius=1.06,
    stage_y=STAGE_Y,
    groove_depth=0.018,
    cam_lens=95.0,
    cam_dist=12.0,
    shift_y=0.030,
)


# ---------------------------------------------------------------------------
# 3. Fast Tactile Materials (ZERO ShaderNodeBevel, ZERO SSS, ZERO Volume!)
# ---------------------------------------------------------------------------

def make_gold_ring_material(
    name: str,
    base_hex: str,
    edge_hex: str,
    r_range: tuple[float, float],
) -> tuple[bpy.types.Material, bpy.types.Node, bpy.types.Node]:
    """F82 Gabor-brushed 18k champagne gold + additive flash + lightweight dissolve transparency."""
    mat = e2d.mat_anodized_metal_fast(
        name, base_hex, edge_hex, r_range=r_range,
        anisotropy=0.65, gabor_scale=95.0, bump_s=0.014, radial=True,
    )
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    out = next(n for n in N if n.type == "OUTPUT_MATERIAL")
    met = next(n for n in N if n.type == "BSDF_METALLIC")

    for lk in list(out.inputs["Surface"].links):
        L.remove(lk)

    em = N.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = sk.rgba(sk.hex_lin("#FFE6A6"))
    em.inputs["Strength"].default_value = 0.0

    add_sh = N.new("ShaderNodeAddShader")
    L.new(met.outputs["BSDF"], add_sh.inputs[0])
    L.new(em.outputs["Emission"], add_sh.inputs[1])

    tr = N.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)

    fade_val = N.new("ShaderNodeValue")
    fade_val.outputs[0].default_value = 0.0  # 0.0 = opaque metal, 1.0 = fully dissolved

    mx = N.new("ShaderNodeMixShader")
    L.new(fade_val.outputs[0], mx.inputs["Fac"])
    L.new(add_sh.outputs["Shader"], mx.inputs[1])
    L.new(tr.outputs["BSDF"], mx.inputs[2])
    L.new(mx.outputs["Shader"], out.inputs["Surface"])
    return mat, em, fade_val


def _wire_boss_titanium_fx(
    mat: bpy.types.Material,
    glow_hex: str = "#FFB444",
    uniform_ember: bool = False,
) -> tuple[bpy.types.Node, bpy.types.Node | None]:
    """Add molten-gold hairline stress craze + impact flash (or cooling Fresnel ember on shards)."""
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    out = next(n for n in N if n.type == "OUTPUT_MATERIAL")
    old_link = out.inputs["Surface"].links[0]
    bsdf_sock = old_link.from_socket
    L.remove(old_link)

    val_stress = N.new("ShaderNodeValue")
    val_stress.outputs[0].default_value = 0.0

    em = N.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = sk.rgba(sk.hex_lin(glow_hex))

    val_flash = None
    if uniform_ember:
        fres = N.new("ShaderNodeLayerWeight")
        fres.inputs["Blend"].default_value = 0.36
        mul = N.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        L.new(fres.outputs["Facing"], mul.inputs[0])
        L.new(val_stress.outputs[0], mul.inputs[1])
        L.new(mul.outputs["Value"], em.inputs["Strength"])
    else:
        tc = N.new("ShaderNodeTexCoord")
        vor = N.new("ShaderNodeTexVoronoi")
        vor.feature = "DISTANCE_TO_EDGE"
        vor.inputs["Scale"].default_value = 11.5
        L.new(tc.outputs["Object"], vor.inputs["Vector"])

        mr = N.new("ShaderNodeMapRange")
        mr.clamp = True
        mr.inputs["From Min"].default_value = 0.0
        mr.inputs["From Max"].default_value = 0.052
        mr.inputs["To Min"].default_value = 1.0
        mr.inputs["To Max"].default_value = 0.0
        L.new(vor.outputs["Distance"], mr.inputs["Value"])

        mul = N.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        L.new(mr.outputs["Result"], mul.inputs[0])
        L.new(val_stress.outputs[0], mul.inputs[1])

        val_flash = N.new("ShaderNodeValue")
        val_flash.outputs[0].default_value = 0.0

        add_e = N.new("ShaderNodeMath")
        add_e.operation = "ADD"
        L.new(mul.outputs["Value"], add_e.inputs[0])
        L.new(val_flash.outputs[0], add_e.inputs[1])
        L.new(add_e.outputs["Value"], em.inputs["Strength"])

    add_sh = N.new("ShaderNodeAddShader")
    L.new(bsdf_sock, add_sh.inputs[0])
    L.new(em.outputs["Emission"], add_sh.inputs[1])
    L.new(add_sh.outputs["Shader"], out.inputs["Surface"])
    return val_stress, val_flash


# ---------------------------------------------------------------------------
# 4. 19 Chamfered 18k Champagne-Gold C-Rings (r = 0.20 .. 0.95)
# ---------------------------------------------------------------------------
gold_ring_obs: list[bpy.types.Object] = []
gold_ring_em: list[bpy.types.Node] = []
gold_ring_fade: list[bpy.types.Node] = []

for k in range(N_GOLD_RINGS):
    rk = float(R_GOLD_MID[k])
    # Subtle warm champagne gradient from bright inner rings to deeper rich 18k outer rings
    m_g, em_n, fade_n = make_gold_ring_material(
        f"GoldRingMat_{k:02d}",
        spec.metal_base_hex,
        spec.metal_edge_hex,
        r_range=spec.metal_rough,
    )
    ob = e2d.make_chamfered_c_ring(
        sc,
        f"GoldRing_{k:02d}",
        r_in=rk - GOLD_HALF_W,
        r_out=rk + GOLD_HALF_W,
        thick=GOLD_THICK,
        gap_deg=float(GAP_DEG[k]),
        mat=m_g,
        y_center=GOLD_Y_CENTER,
        segs=72 if k < 8 else 96,
        bevel_w=0.0024,
    )
    gold_ring_obs.append(ob)
    gold_ring_em.append(em_n)
    gold_ring_fade.append(fade_n)


# ---------------------------------------------------------------------------
# 5. Heavy Outer SOLID TITANIUM BOSS RING (#5E6776, r = 0.99..1.06, ZERO GAP!)
#    + 16 Jagged Molten-Gold Fracture Seam Filaments + 16 Pre-Built Arc Shards
# ---------------------------------------------------------------------------
m_boss = e2d.mat_anodized_metal_fast(
    "TitaniumBossRing",
    base_hex="#434B59",
    edge_hex="#848FA3",
    r_range=(0.17, 0.26),
    anisotropy=0.68,
    gabor_scale=110.0,
    bump_s=0.018,
    radial=True,
)
boss_stress_val, boss_flash_val = _wire_boss_titanium_fx(m_boss, glow_hex="#FFB444", uniform_ember=False)

m_boss_shard = e2d.mat_anodized_metal_fast(
    "TitaniumBossShard",
    base_hex="#434B59",
    edge_hex="#848FA3",
    r_range=(0.17, 0.26),
    anisotropy=0.68,
    gabor_scale=110.0,
    bump_s=0.018,
    radial=False,
)
shard_ember_val, _ = _wire_boss_titanium_fx(m_boss_shard, glow_hex="#FFAA38", uniform_ember=True)

boss_ring = e2d.make_chamfered_c_ring(
    sc,
    "BossRing",
    r_in=BOSS_R_IN,
    r_out=BOSS_R_OUT,
    thick=BOSS_THICK,
    gap_deg=0.0,  # ZERO GAP!
    mat=m_boss,
    y_center=BOSS_Y_CENTER,
    segs=128,
    bevel_w=0.008,
)

# 16 individually animated jagged golden fracture seam filaments flush on BossRing's front face!
crack_obs: list[bpy.types.Object] = []
crack_em_nodes: list[bpy.types.Node] = []
crack_y = BOSS_Y_CENTER - BOSS_THICK * 0.5 - 0.0009

for idx in range(N_SHARDS):
    a = math.radians(float(SHARD_SPLIT_DEG[idx]))
    ca, sa = math.cos(a), math.sin(a)
    tx, tz = -sa, ca
    hw = 0.0034
    hy = 0.0020
    # Slight organic zigzag fracture kink across the 70mm titanium wall
    sign = 1.0 if (idx % 2 == 0) else -1.0
    pts = [
        (BOSS_R_IN + 0.004, 0.0),
        (BOSS_R_IN + (BOSS_R_OUT - BOSS_R_IN) * 0.34, sign * 0.0042),
        (BOSS_R_IN + (BOSS_R_OUT - BOSS_R_IN) * 0.68, -sign * 0.0036),
        (BOSS_R_OUT - 0.004, 0.0),
    ]
    bm = bmesh.new()
    loops = []
    for rr, off in pts:
        cx_p = rr * ca + off * tx
        cz_p = rr * sa + off * tz
        v0 = bm.verts.new((cx_p - hw * tx, crack_y - hy, cz_p - hw * tz))
        v1 = bm.verts.new((cx_p + hw * tx, crack_y - hy, cz_p + hw * tz))
        v2 = bm.verts.new((cx_p + hw * tx, crack_y + hy, cz_p + hw * tz))
        v3 = bm.verts.new((cx_p - hw * tx, crack_y + hy, cz_p - hw * tz))
        loops.append((v0, v1, v2, v3))
    for j in range(len(loops) - 1):
        p0, p1 = loops[j], loops[j + 1]
        for q in range(4):
            qn = (q + 1) % 4
            bm.faces.new((p0[q], p0[qn], p1[qn], p1[q]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(f"BossCrack_{idx:02d}_M")
    bm.to_mesh(me)
    bm.free()

    m_ck = sk.mat_emissive_filament(f"BossCrackMat_{idx:02d}", sk.hex_lin("#FFBC4C"), strength=0.0)
    em_ck = next(n for n in m_ck.node_tree.nodes if n.type == "EMISSION")
    c_ob = bpy.data.objects.new(f"BossCrack_{idx:02d}", me)
    sc.collection.objects.link(c_ob)
    c_ob.data.materials.append(m_ck)
    c_ob.parent = boss_ring
    c_ob.visible_shadow = False
    c_ob.location = HIDE_LOC.copy()
    crack_obs.append(c_ob)
    crack_em_nodes.append(em_ck)


def make_chamfered_boss_shard(
    name: str,
    a0_deg: float,
    a1_deg: float,
    cx_l: float,
    cz_l: float,
    mat: bpy.types.Material,
    bevel_w: float = 0.008,
) -> bpy.types.Object:
    """Build one chamfered titanium Boss Ring arc shard centered at (cx_l, 0, cz_l) -> 1:1 match!"""
    a0 = math.radians(float(a0_deg))
    a1 = math.radians(float(a1_deg))
    n_steps = max(8, int(round((a1_deg - a0_deg) / 2.2)))
    hy = 0.5 * BOSS_THICK

    bm = bmesh.new()
    rings = []
    for i in range(n_steps + 1):
        ang = a0 + (a1 - a0) * (i / n_steps)
        ca, sa = math.cos(ang), math.sin(ang)
        v0 = bm.verts.new((BOSS_R_IN * ca - cx_l, -hy, BOSS_R_IN * sa - cz_l))
        v1 = bm.verts.new((BOSS_R_OUT * ca - cx_l, -hy, BOSS_R_OUT * sa - cz_l))
        v2 = bm.verts.new((BOSS_R_OUT * ca - cx_l, +hy, BOSS_R_OUT * sa - cz_l))
        v3 = bm.verts.new((BOSS_R_IN * ca - cx_l, +hy, BOSS_R_IN * sa - cz_l))
        rings.append((v0, v1, v2, v3))

    for i in range(n_steps):
        a_l, b_l = rings[i], rings[i + 1]
        for j in range(4):
            jn = (j + 1) % 4
            bm.faces.new((a_l[j], a_l[jn], b_l[jn], b_l[j]))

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
for k in range(N_SHARDS):
    sh = make_chamfered_boss_shard(
        f"BossShard_{k:02d}",
        float(SHARD_A0_DEG[k]),
        float(SHARD_A1_DEG[k]),
        float(SHARD_CENTROID_LOCAL[k, 0]),
        float(SHARD_CENTROID_LOCAL[k, 1]),
        m_boss_shard,
        bevel_w=0.008,
    )
    shard_obs.append(sh)


# ---------------------------------------------------------------------------
# 6. Dual-Shell Jewel Orbs (Amber Gold #FFB64D & Glacier Cyan #36D6EA) + Trails
# ---------------------------------------------------------------------------
ORB_SPECS = [
    ("OrbGold", "#FFB64D", 310.0),
    ("OrbCyan", "#36D6EA", 260.0),
]
orb_rigs: list[bpy.types.Object] = []
orb_core_em: list[bpy.types.Node] = []

for name, hex_c, tf_nm in ORB_SPECS:
    rig = bpy.data.objects.new(f"{name}_Rig", None)
    rig.location = HIDE_LOC.copy()
    sc.collection.objects.link(rig)
    orb_root = e2d.make_dual_shell_orb(
        sc,
        name,
        radius=BALL_R,
        loc=(0.0, 0.0, 0.0),
        core_hex=hex_c,
        core_emission=2.4,
        shell_rough=0.025,
        ior=1.52,
        thin_film_nm=tf_nm,
    )
    orb_root.parent = rig
    core_mat = bpy.data.materials[f"{name}_CoreMat"]
    core_em = next(n for n in core_mat.node_tree.nodes if n.type == "EMISSION")
    orb_rigs.append(rig)
    orb_core_em.append(core_em)

# Tapered glowing motion-trail droplets (6 per orb, shared low-poly icosphere mesh)
bm_tr = bmesh.new()
bmesh.ops.create_icosphere(bm_tr, subdivisions=2, radius=1.0)
me_tr = bpy.data.meshes.new("TrailDot_M")
bm_tr.to_mesh(me_tr)
bm_tr.free()
me_tr.polygons.foreach_set("use_smooth", [True] * len(me_tr.polygons))

TRAIL_LEN = ORB_TRAIL.shape[2]
trail_obs: list[list[bpy.types.Object]] = [[], []]
for oi, (_, hex_c, _) in enumerate(ORB_SPECS):
    for ti in range(TRAIL_LEN):
        frac = 1.0 - (ti + 1) / (TRAIL_LEN + 1.0)
        m_t = sk.mat_emissive_filament(f"TrailMat_{oi}_{ti}", sk.hex_lin(hex_c), strength=1.5 * (frac ** 1.4))
        tob = bpy.data.objects.new(f"Trail_{oi}_{ti}", me_tr)
        sc.collection.objects.link(tob)
        tob.data.materials.append(m_t)
        tob.location = HIDE_LOC.copy()
        tr_r = BALL_R * (0.46 * (frac ** 0.85))
        tob.scale = (tr_r, tr_r, tr_r)
        tob.visible_shadow = False
        trail_obs[oi].append(tob)


# ---------------------------------------------------------------------------
# 7. Pre-Allocated Shockwave Pool (6 Rings) & Micro-Spark Pool (60 Droplets)
# ---------------------------------------------------------------------------
# Kinds: 0=Gold (#FFB64D), 1=Cyan (#36D6EA), 2=Mega Champagne-White (#FFF1CC)
WAVE_POOL_SPECS = [
    (0, "#FFB64D", 0.014),
    (0, "#FFB64D", 0.014),
    (0, "#FFB64D", 0.014),
    (1, "#36D6EA", 0.014),
    (1, "#36D6EA", 0.014),
    (2, "#FFF0C8", 0.020),
]
wave_pools: dict[int, list[tuple[bpy.types.Object, bpy.types.Node]]] = {0: [], 1: [], 2: []}
for wi, (wk, whex, wtube) in enumerate(WAVE_POOL_SPECS):
    wob = e2d.make_shockwave_ring(
        sc,
        f"Shock_{wi:02d}",
        radius=1.0,
        tube_r=wtube,
        loc=(0.0, -25.0, 0.0),
        hex_col=whex,
        strength=2.4,
    )
    em_n = next(n for n in wob.data.materials[0].node_tree.nodes if n.type == "EMISSION")
    wave_pools[wk].append((wob, em_n))

m_sp_gold = sk.mat_emissive_filament("SparkGold", sk.hex_lin("#FFC864"), strength=2.3)
m_sp_cyan = sk.mat_emissive_filament("SparkCyan", sk.hex_lin("#4AE8FF"), strength=2.4)
m_sp_hot = sk.mat_emissive_filament("SparkHot", sk.hex_lin("#FFF5DD"), strength=3.0)

SPARK_POOLS_CFG = [
    (0, 24, m_sp_gold),
    (1, 18, m_sp_cyan),
    (2, 18, m_sp_hot),
]
spark_pools: dict[int, list[bpy.types.Object]] = {0: [], 1: [], 2: []}
for skind, cnt, smat in SPARK_POOLS_CFG:
    for si in range(cnt):
        sob = bpy.data.objects.new(f"Spark_{skind}_{si:02d}", me_tr)
        sc.collection.objects.link(sob)
        sob.data.materials.append(smat)
        sob.location = HIDE_LOC.copy()
        sob.scale = (0.01, 0.01, 0.01)
        sob.visible_shadow = False
        spark_pools[skind].append(sob)


# ---------------------------------------------------------------------------
# 8. Per-Frame Transform & Material Update (Zero Geometry Rebuild!)
# ---------------------------------------------------------------------------

def update_frame(fr: int) -> None:
    tv = fr / float(FPS)

    # 1) 19 Champagne-Gold C-Rings (Intact -> Expanding Shatter/Dissolve -> Parked!)
    for k in range(N_GOLD_RINGS):
        st = int(RING_STATE[fr, k])
        rob = gold_ring_obs[k]
        if st == 2:
            rob.location = HIDE_LOC
            gold_ring_fade[k].outputs[0].default_value = 1.0
            gold_ring_em[k].inputs["Strength"].default_value = 0.0
        elif st == 0:
            rob.location = Vector((0.0, 0.0, 0.0))
            rob.rotation_euler = (0.0, -float(RING_PHI[fr, k]), 0.0)
            rob.scale = (1.0, 1.0, 1.0)
            rob.visible_shadow = True
            gold_ring_fade[k].outputs[0].default_value = 0.0
            gold_ring_em[k].inputs["Strength"].default_value = float(RING_FLASH[fr, k]) * 2.2
        else:
            # Smooth outward dissolve burst!
            u = float(RING_DISSOLVE[fr, k])
            ease = 1.0 - (1.0 - u) ** 2.2
            sc_r = 1.0 + 0.24 * ease
            rob.location = Vector((0.0, -0.010 * ease, 0.0))
            rob.rotation_euler = (0.0, -float(RING_PHI[fr, k]) - 0.16 * ease, 0.0)
            rob.scale = (sc_r, max(0.30, 1.0 - 0.65 * u), sc_r)
            rob.visible_shadow = False
            gold_ring_fade[k].outputs[0].default_value = float(min(1.0, u ** 0.85))
            gold_ring_em[k].inputs["Strength"].default_value = float((1.0 - u) ** 1.4) * 3.0

    # 2) Solid Titanium Boss Ring <-> 16 Chamfered Metallic Arc Shards Swap!
    if fr < SHATTER_FRAME:
        jx, jz = float(BOSS_JITTER[fr, 0]), float(BOSS_JITTER[fr, 1])
        bphi = float(BOSS_PHI[fr])
        boss_ring.location = Vector((jx, 0.0, jz))
        boss_ring.rotation_euler = (0.0, -bphi, 0.0)
        boss_stress_val.outputs[0].default_value = float(BOSS_STRESS[fr]) * 3.2
        if boss_flash_val is not None:
            boss_flash_val.outputs[0].default_value = float(BOSS_FLASH[fr]) * 1.1

        for si in range(N_SHARDS):
            cg = float(BOSS_CRACK_GLOW[fr, si])
            cob = crack_obs[si]
            if cg > 0.02:
                cob.location = Vector((0.0, 0.0, 0.0))
                cob.scale = (1.0, 1.0, 1.0)
                crack_em_nodes[si].inputs["Strength"].default_value = float(cg * 4.8)
            else:
                cob.location = HIDE_LOC
                crack_em_nodes[si].inputs["Strength"].default_value = 0.0

        for sh in shard_obs:
            sh.location = HIDE_LOC
    else:
        boss_ring.location = HIDE_LOC
        boss_stress_val.outputs[0].default_value = 0.0
        if boss_flash_val is not None:
            boss_flash_val.outputs[0].default_value = 0.0
        for si in range(N_SHARDS):
            crack_obs[si].location = HIDE_LOC
            crack_em_nodes[si].inputs["Strength"].default_value = 0.0

        shard_ember_val.outputs[0].default_value = float(SHARD_EMBER[fr]) * 2.8
        for k, sh in enumerate(shard_obs):
            px, py, pz = float(SHARD_POS[fr, k, 0]), float(SHARD_POS[fr, k, 1]), float(SHARD_POS[fr, k, 2])
            rx, ry, rz = float(SHARD_ROT[fr, k, 0]), float(SHARD_ROT[fr, k, 1]), float(SHARD_ROT[fr, k, 2])
            sh.location = Vector((px, py, pz))
            sh.rotation_euler = (rx, ry, rz)

    # 3) Dual-Shell Jewel Orbs (Gold + Glacier Cyan) & Luminous Motion Trails
    for oi in range(2):
        rig = orb_rigs[oi]
        if bool(ORB_ACTIVE[fr, oi]):
            ox, oz = float(ORB_POS[fr, oi, 0]), float(ORB_POS[fr, oi, 1])
            sq = float(ORB_SQUASH[fr, oi])
            sq_ang = float(ORB_SQUASH_ANG[fr, oi])
            rig.location = Vector((ox, ORB_Y, oz))
            rig.rotation_euler = (0.0, -sq_ang, 0.0)
            rig.scale = (1.0 - sq, 1.0 + 0.35 * sq, 1.0 + 0.65 * sq)
            orb_core_em[oi].inputs["Strength"].default_value = float(2.35 + 2.2 * float(ORB_GLOW[fr, oi]))
            for ti in range(TRAIL_LEN):
                tx, tz = float(ORB_TRAIL[fr, oi, ti, 0]), float(ORB_TRAIL[fr, oi, ti, 1])
                dist = math.hypot(tx - ox, tz - oz)
                if dist > 0.004:
                    trail_obs[oi][ti].location = Vector((tx, ORB_Y + 0.008 + 0.002 * ti, tz))
                else:
                    trail_obs[oi][ti].location = HIDE_LOC
        else:
            rig.location = HIDE_LOC
            for ti in range(TRAIL_LEN):
                trail_obs[oi][ti].location = HIDE_LOC

    # 4) Active Shockwave Rings (pooled by kind: 0=Gold, 1=Cyan, 2=Mega)
    active_w: dict[int, list[tuple[float, float, float, float, float, float]]] = {0: [], 1: [], 2: []}
    idx_w = int(np.searchsorted(WAVE_T, tv, side="right")) - 1
    k_scan = idx_w
    while k_scan >= 0 and (tv - float(WAVE_T[k_scan])) < 0.85:
        age = tv - float(WAVE_T[k_scan])
        wdur = float(WAVE_DUR[k_scan])
        if 0.0 <= age < wdur:
            wk = int(WAVE_KIND[k_scan])
            if len(active_w[wk]) < len(wave_pools[wk]):
                active_w[wk].append(
                    (age, wdur, float(WAVE_X[k_scan]), float(WAVE_Z[k_scan]), float(WAVE_R0[k_scan]), float(WAVE_R1[k_scan]))
                )
        k_scan -= 1

    for wk, pool in wave_pools.items():
        lst = active_w[wk]
        for idx_p, (wob, em_n) in enumerate(pool):
            if idx_p < len(lst):
                age, wdur, wx, wz, r0, r1 = lst[idx_p]
                u = age / max(wdur, 1e-4)
                rad_now = r0 + (r1 - r0) * (1.0 - (1.0 - u) ** 2.3)
                fade = (1.0 - u) ** 1.7
                wob.location = Vector((wx, 0.005, wz))
                wob.scale = (rad_now, max(0.25, 1.0 - 0.65 * u), rad_now)
                base_s = 3.2 if wk == 2 else 2.2
                em_n.inputs["Strength"].default_value = float(base_s * fade)
            else:
                wob.location = HIDE_LOC
                em_n.inputs["Strength"].default_value = 0.0

    # 5) Active Micro-Spark Droplets (pooled by kind: 0=Gold, 1=Cyan, 2=White-Hot)
    alive_mask = (SP_T <= tv) & (tv < (SP_T + SP_LIFE))
    alive_idx = np.nonzero(alive_mask)[0]
    used = {0: 0, 1: 0, 2: 0}
    for s_id in alive_idx[::-1]:
        skind = int(SP_KIND[s_id])
        pool = spark_pools[skind]
        if used[skind] >= len(pool):
            continue
        sob = pool[used[skind]]
        used[skind] += 1
        age = tv - float(SP_T[s_id])
        life = float(SP_LIFE[s_id])
        u = age / max(life, 1e-4)
        drag = 1.0 - math.exp(-age * 2.4)
        sx = float(SP_X[s_id]) + float(SP_VX[s_id]) * (drag / 2.4)
        sz = float(SP_Z[s_id]) + float(SP_VZ[s_id]) * (drag / 2.4) - 0.5 * 1.15 * (age * age)
        sr = float(SP_R[s_id]) * max(0.08, 1.0 - u * 0.88)
        sob.location = Vector((sx, 0.004, sz))
        sob.scale = (sr, sr, sr)

    for skind, pool in spark_pools.items():
        for j in range(used[skind], len(pool)):
            pool[j].location = HIDE_LOC


# ---------------------------------------------------------------------------
# 9. Frame Spec Parser & Resumable Persistent-Data Render Loop
# ---------------------------------------------------------------------------

def parse_frames(spec_str: str) -> list[int]:
    s = spec_str.strip().lower()
    if s in ("hero", "stills"):
        return [f for f in HERO_STILLS if 0 <= f < N_FRAMES]
    if s == "auto":
        if MODE == "still":
            return [f for f in HERO_STILLS if 0 <= f < N_FRAMES]
        if MODE == "rough":
            return list(range(0, N_FRAMES, 2))
        return list(range(0, N_FRAMES))
    if s == "all":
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
    seen: set[int] = set()
    uniq: list[int] = []
    for f in out:
        if 0 <= f < N_FRAMES and f not in seen:
            seen.add(f)
            uniq.append(f)
    return uniq


frames_to_render = parse_frames(FRAMES_ARG)
print(
    f"[escape_2d/scene] theme=obsidian_gold mode={MODE} spp={sc.cycles.samples} "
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
