"""Blender 4.5.5 LTS Cycles OptiX + OIDN GPU scene for `mountain_king_v2`
("Nested Crystal Resonance Vault" — Edvard Grieg, *In the Hall of the Mountain King*,
Peer Gynt Op. 46 No. 4, 1875 PD — 36.50s @ 60fps = 2,190 frames, Theme 1: Nocturne Observatory).

    blender.exe -b --factory-startup --python-exit-code 1 -P scene.py -- <sim.npz> <out_dir> <mode> [frames] [spp] [scale]

Modes:
    stills — renders 6 iconic narrative story-beat stills (1440x2560, 128 spp, OIDN GPU, MB off)
    rough  — fast motion preview (34% res, 16 spp, 30 fps)
    final  — museum-grade 60fps frames (1440x2560, 96 spp, OIDN GPU, AgX, Bloom glare)

Architecture (Zero Floating Primitives — Luxury Museum Gimbaled Astrolabe Sculpture):
    - Fading honed-obsidian mirror floor + 2-tier stepped obsidian plinth w/ champagne-brass reveal
      + fluted dark basalt gallery colonnade directly perpendicular to camera (`rot_z_deg=0.0`).
    - Monumental Champagne-Brass & Honed-Obsidian Gimbaled Astrolabe Mount standing solidly on plinth:
      central pedestal turret + twin curved bolted buttresses + outer stationary Meridian Ring
      (R=1.33m) + horizontal gimbal trunnions + turned observatory crown finial + rear bronze spider
      & concentric brass bearing carriages cradling all 6 rotating rings (zero floating geometry!).
    - 6 Concentric Beveled Optical Lunar-Quartz & Brushed-Brass Resonance Rings (R = 0.34..1.18m)
      with engraved golden graduation ticks, precision Acoustic Gate brass jaws, and localized
      distance-falloff Transparent-to-Emission impact wave filaments (zero dark sticks when unlit!).
    - 176 Pre-Simulated Beveled Refractive Quartz Shatter Shards (24..36 per ring) matching exact
      fracture seams on shatter frames and tumbling/bouncing onto the Honed Obsidian plinth.
    - 3 Turned Brushed-Metal Striker Orbs (Isotropic subdivided icospheres, anisotropy=0.0 -> zero
      polar pinch!) with recessed luminous amber meridian bands & dynamic localized point lights.
    - Bounded single-scatter volumetric moonlight shaft (zero speckled dust dots!).
"""
from __future__ import annotations

import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector

LAB_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if LAB_DIR not in sys.path:
    sys.path.insert(0, LAB_DIR)

import studio_kit as sk  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:]
SIM_PATH = argv[0]
OUT_DIR = argv[1]
MODE = argv[2] if len(argv) > 2 else "stills"
FRAMES_ARG = argv[3] if len(argv) > 3 else "auto"
SPP_ARG = int(argv[4]) if len(argv) > 4 else (128 if MODE == "stills" else (16 if MODE == "rough" else 96))
SCALE_ARG = int(argv[5]) if len(argv) > 5 else (34 if MODE == "rough" else 100)
os.makedirs(OUT_DIR, exist_ok=True)

d = np.load(SIM_PATH)
FPS = int(d["fps"])
DUR = float(d["dur"])
N_FRAMES = int(d["n_frames"])
VAULT_CENTER = Vector(tuple(float(v) for v in d["vault_center"]))
DECK_Z = float(d["deck_z"])

N_RINGS = int(d["n_rings"])
RING_RADII = d["ring_radii"]
RING_THICK = d["ring_thick"]
RING_DEPTH = d["ring_depth"]
GATE_HALF_RAD = d["gate_half_rad"]
RING_ANGLE = d["ring_angle"]
T_BREAK = d["t_break"]
PASS_START_T = d["pass_start_t"]

ORB_RADII = d["orb_radii"]
ORB_POS = d["orb_pos"]
ORB_VIS = d["orb_vis"]

SHARDS_PER_RING = d["shards_per_ring"]
SHARD_RING_ID = d["shard_ring_id"]
SHARD_A0_LOC = d["shard_a0_loc"]
SHARD_A1_LOC = d["shard_a1_loc"]
SHARD_TILT = d["shard_tilt"]
SHARD_POS = d["shard_pos"]
SHARD_ROT = d["shard_rot"]
TOTAL_SHARDS = len(SHARD_RING_ID)

RING_HIT_LOCAL = d["ring_hit_local"]
RING_HIT_ENERGY = d["ring_hit_energy"]
RING_GLOBAL_CHARGE = d["ring_global_charge"]
SHATTER_FLASH_POS = d["shatter_flash_pos"]
SHATTER_FLASH_ENERGY = d["shatter_flash_energy"]
ESCALATION = d["escalation"]
CAM_SHAKE = d["cam_shake"]
STILL_BEATS_S = d["still_beats_s"]

# ---------------------------------------------------------------------------
# 1. Scene Setup: Cycles OptiX + OIDN GPU + AgX + Restrained Bloom Glare
# ---------------------------------------------------------------------------
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sk.configure_render(
    sc,
    mode="still" if MODE == "stills" else MODE,
    spp=SPP_ARG,
    scale=SCALE_ARG,
    fps=FPS,
    motion_blur=False if MODE == "stills" else (True if MODE == "final" else False),
    shutter=0.20,
    transmission_bounces=6 if MODE == "rough" else 10,
    max_bounces=6 if MODE == "rough" else 10,
)
sk.setup_color(sc, look="AgX - Medium High Contrast", exposure=-0.08)
sk.setup_compositor(
    sc,
    glare_type="BLOOM",
    threshold=1.60,
    smoothness=0.26,
    maximum=6.5,
    strength=0.15,
    size=0.45,
    tint=(1.0, 0.94, 0.85),
)

hero_col = bpy.data.collections.new("HeroCol")
wall_col = bpy.data.collections.new("WallCol")
shard_col = bpy.data.collections.new("ShardCol")
sc.collection.children.link(hero_col)
sc.collection.children.link(wall_col)
sc.collection.children.link(shard_col)

sk.setup_world_hdri_split(
    sc,
    hdri_strength=0.20,
    hdri_rot_deg=22.0,
    cam_bg_bottom=(0.0014, 0.0020, 0.0044),
    cam_bg_top=(0.0058, 0.0102, 0.0235),
    vignette_min=0.35,
)

# ---------------------------------------------------------------------------
# 2. Theme 1: Nocturne Observatory Material Library
#    (Honed Obsidian + Champagne Brass + Optical Lunar Quartz Crystal)
# ---------------------------------------------------------------------------
m_obsidian = sk.mat_obsidian("VaultObsidian", "#0F1218", r_min=0.065, r_max=0.145, coat=0.26)
m_slate = sk.mat_cleft_slate("VaultBackdropBasalt")
m_brass = sk.mat_brushed_metal(
    "VaultChampagneBrass",
    fresnel_type="F82",
    base_rgb=sk.hex_lin("#DFBC72"),
    edge_rgb=sk.hex_lin("#F6E4BA"),
    r_min=0.15,
    r_max=0.23,
    edge_polish_r=0.05,
    anisotropy=0.72,
    radial_tangent=True,
)
m_brass_iso = sk.mat_brushed_metal(
    "VaultBrassHardware",
    fresnel_type="F82",
    base_rgb=sk.hex_lin("#E4C37A"),
    edge_rgb=sk.hex_lin("#FAF0D2"),
    r_min=0.14,
    r_max=0.21,
    edge_polish_r=0.045,
    anisotropy=0.25,
    radial_tangent=False,
)
m_bronze = sk.mat_brushed_metal(
    "VaultAntiqueBronze",
    fresnel_type="F82",
    base_rgb=sk.hex_lin("#7E5D3B"),
    edge_rgb=sk.hex_lin("#C49D6E"),
    r_min=0.20,
    r_max=0.30,
    edge_polish_r=0.08,
    anisotropy=0.55,
    radial_tangent=False,
)
m_crystal_ring = sk.mat_optical_crystal(
    "VaultLunarQuartzRing",
    vol_rgb=sk.hex_lin("#B8D4F2"),
    vol_density=2.0,
    ior=1.544,
    r_top=0.024,
    r_bot=0.095,
    thin_film_nm=350.0,
    thin_film_ior=1.38,
    frost_z_grad=False,
)
m_crystal_shard = sk.mat_optical_crystal(
    "VaultLunarQuartzShard",
    vol_rgb=sk.hex_lin("#C8DFFA"),
    vol_density=1.8,
    ior=1.544,
    r_top=0.016,
    r_bot=0.055,
    thin_film_nm=390.0,
    thin_film_ior=1.38,
    frost_z_grad=False,
)

# Turned Luxury Striker Orbs — strictly anisotropy=0.0 & radial_tangent=False (ZERO polar pinch!)
m_orb_gold = sk.mat_brushed_metal(
    "StrikerGold18k",
    fresnel_type="F82",
    base_rgb=sk.hex_lin("#ECC268"),
    edge_rgb=sk.hex_lin("#FFF2CE"),
    r_min=0.065,
    r_max=0.115,
    edge_polish_r=0.03,
    anisotropy=0.0,
    bump_strength=0.006,
    radial_tangent=False,
)
m_orb_plat = sk.mat_brushed_metal(
    "StrikerLunarPlatinum",
    fresnel_type="F82",
    base_rgb=sk.hex_lin("#D8E5F4"),
    edge_rgb=(0.95, 0.98, 1.0),
    r_min=0.06,
    r_max=0.105,
    edge_polish_r=0.03,
    anisotropy=0.0,
    bump_strength=0.005,
    radial_tangent=False,
)
m_orb_rose = sk.mat_brushed_metal(
    "StrikerRoseGold18k",
    fresnel_type="F82",
    base_rgb=sk.hex_lin("#E6A67E"),
    edge_rgb=sk.hex_lin("#FFE5CE"),
    r_min=0.065,
    r_max=0.115,
    edge_polish_r=0.03,
    anisotropy=0.0,
    bump_strength=0.006,
    radial_tangent=False,
)

m_meridian_gold = sk.mat_emissive_filament("MeridianGoldAmber", sk.hex_lin("#FFCA68"), strength=3.4)
m_meridian_plat = sk.mat_emissive_filament("MeridianLunarIce", sk.hex_lin("#AED4FF"), strength=2.9)
m_meridian_rose = sk.mat_emissive_filament("MeridianMoltenAmber", sk.hex_lin("#FFA648"), strength=3.3)


def _make_localized_ring_glow_mat(name: str, ring_radius: float):
    """Localized distance-falloff Transparent<->Emission shader for crystal ring bounce waves.

    100% Transparent when unlit (ZERO dark sticks in clear optical quartz!).
    Blooms with a localized champagne-gold ripple radiating symmetrically from the exact orb impact!
    """
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    N.clear()

    out = N.new("ShaderNodeOutputMaterial")
    tr = N.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)

    em = N.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = sk.rgba(sk.hex_lin("#FFD27E"))
    em.inputs["Strength"].default_value = 0.0

    tc = N.new("ShaderNodeTexCoord")
    hit_xyz = N.new("ShaderNodeCombineXYZ")
    hit_xyz.inputs["X"].default_value = float(ring_radius)
    hit_xyz.inputs["Y"].default_value = 0.0
    hit_xyz.inputs["Z"].default_value = 0.0

    dist = N.new("ShaderNodeVectorMath")
    dist.operation = "DISTANCE"
    L.new(tc.outputs["Object"], dist.inputs[0])
    L.new(hit_xyz.outputs["Vector"], dist.inputs[1])

    # Smooth localized radial envelope (~0.55 * R arc spread around impact point)
    mr = N.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs["From Min"].default_value = 0.0
    mr.inputs["From Max"].default_value = float(max(0.22, ring_radius * 0.62))
    mr.inputs["To Min"].default_value = 1.0
    mr.inputs["To Max"].default_value = 0.0
    L.new(dist.outputs["Value"], mr.inputs["Value"])

    pw = N.new("ShaderNodeMath")
    pw.operation = "POWER"
    pw.use_clamp = True
    pw.inputs[1].default_value = 2.2
    L.new(mr.outputs["Result"], pw.inputs[0])

    v_hit = N.new("ShaderNodeValue")
    v_hit.outputs[0].default_value = 0.0

    v_chg = N.new("ShaderNodeValue")
    v_chg.outputs[0].default_value = 0.0

    mul_loc = N.new("ShaderNodeMath")
    mul_loc.operation = "MULTIPLY"
    L.new(pw.outputs["Value"], mul_loc.inputs[0])
    L.new(v_hit.outputs[0], mul_loc.inputs[1])

    add_sig = N.new("ShaderNodeMath")
    add_sig.operation = "ADD"
    add_sig.use_clamp = True
    L.new(mul_loc.outputs["Value"], add_sig.inputs[0])
    L.new(v_chg.outputs[0], add_sig.inputs[1])

    # Strength = 4.6 * signal; Mix Fac = clamp(signal * 1.8, 0, 1) -> 0.0 means 100% invisible!
    mul_str = N.new("ShaderNodeMath")
    mul_str.operation = "MULTIPLY"
    mul_str.inputs[1].default_value = 4.8
    L.new(add_sig.outputs["Value"], mul_str.inputs[0])
    L.new(mul_str.outputs["Value"], em.inputs["Strength"])

    mul_fac = N.new("ShaderNodeMath")
    mul_fac.operation = "MULTIPLY"
    mul_fac.use_clamp = True
    mul_fac.inputs[1].default_value = 1.85
    L.new(add_sig.outputs["Value"], mul_fac.inputs[0])

    mx = N.new("ShaderNodeMixShader")
    L.new(mul_fac.outputs["Value"], mx.inputs["Fac"])
    L.new(tr.outputs["BSDF"], mx.inputs[1])
    L.new(em.outputs["Emission"], mx.inputs[2])
    L.new(mx.outputs["Shader"], out.inputs["Surface"])

    return mat, em, hit_xyz, v_hit, v_chg


def _make_simple_em_mat(name: str, rgb: tuple[float, float, float], strength: float = 0.2):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    N.clear()
    out = N.new("ShaderNodeOutputMaterial")
    em = N.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = sk.rgba(rgb)
    em.inputs["Strength"].default_value = float(strength)
    L.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat, em


# ---------------------------------------------------------------------------
# 3. Architectural Set: Obsidian Mirror Floor, Stepped Plinth & Fluted Colonnade
# ---------------------------------------------------------------------------
sk.make_fading_floor(sc, m_obsidian, size=52.0, z=0.0, fade_in=4.0, fade_out=13.8)
sk.make_stepped_plinth(sc, m_obsidian, m_brass, width=2.76, depth=1.64, collection=hero_col)
# Fluted basalt colonnade strictly perpendicular to camera (rot_z_deg=0.0, normal along -Y)!
sk.make_fluted_backdrop(
    sc, m_slate, center=(0.0, 4.35, 2.85), rot_z_deg=0.0,
    n_ribs=36, rib_w=0.25, height=9.4, collection=wall_col,
)

# ---------------------------------------------------------------------------
# 4. Custom Sculpted Chamfered Arc & Astrolabe Mesh Builders (Zero Bad Normals!)
# ---------------------------------------------------------------------------

def _add_chamfered_arc_to_bm(
    bm: bmesh.types.BMesh,
    r_in: float,
    r_out: float,
    depth_y: float,
    a0: float,
    a1: float,
    segs: int,
    chamfer: float,
    y_center: float = 0.0,
    cap_ends: bool = True,
    tilt0: float = 0.0,
    tilt1: float = 0.0,
    offset_vec: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> None:
    """Add a closed, beveled octagonal-profile C-arc (or full 360 ring) in the XZ plane to `bm`."""
    c = min(chamfer, 0.38 * (r_out - r_in), 0.38 * depth_y)
    hy = 0.5 * depth_y
    # 8-point chamfered cross-section in (r, y) plane (CCW order)
    prof = [
        (r_in + c, -hy),
        (r_out - c, -hy),
        (r_out, -hy + c),
        (r_out, hy - c),
        (r_out - c, hy),
        (r_in + c, hy),
        (r_in, hy - c),
        (r_in, -hy + c),
    ]
    n_p = len(prof)
    is_closed = (abs((a1 - a0) - 2.0 * math.pi) < 1e-3) and (not cap_ends)
    n_steps = segs if is_closed else (segs + 1)
    angs = np.linspace(a0, a1, n_steps, endpoint=not is_closed)
    r_mid = 0.5 * (r_in + r_out)
    ox, oy, oz = offset_vec

    rings = []
    for i, a in enumerate(angs):
        # Optional organic fracture tilt on shard cut faces (interpolated across shard arc)
        u = i / max(1, n_steps - 1)
        t_ang = tilt0 * (1.0 - u) + tilt1 * u
        ring_v = []
        for r_pt, y_pt in prof:
            # Slight angular skew proportional to radial offset for natural fracture faces
            a_eff = float(a) + t_ang * ((r_pt - r_mid) / max(0.01, r_out - r_in))
            ca, sa = math.cos(a_eff), math.sin(a_eff)
            v = bm.verts.new((r_pt * ca - ox, y_center + y_pt - oy, r_pt * sa - oz))
            ring_v.append(v)
        rings.append(ring_v)

    n_seg_faces = segs if is_closed else (len(rings) - 1)
    for i in range(n_seg_faces):
        r0 = rings[i]
        r1 = rings[(i + 1) % len(rings)]
        for j in range(n_p):
            jn = (j + 1) % n_p
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))

    if cap_ends and not is_closed:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])


def _finalize_bm_obj(
    name: str,
    bm: bmesh.types.BMesh,
    mat: bpy.types.Material,
    loc: Vector | tuple[float, float, float],
    collection: bpy.types.Collection,
    angle_deg: float = 36.0,
) -> bpy.types.Object:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name + "_M")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    collection.objects.link(ob)
    ob.location = Vector(loc)
    ob.data.materials.append(mat)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    try:
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angle_deg), keep_sharp_edges=True)
    except Exception:
        ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    ob.select_set(False)
    return ob


# ---------------------------------------------------------------------------
# 5. Monumental Champagne-Brass & Honed-Obsidian Gimbaled Astrolabe Mount
#    (100% Grounded on Stepped Plinth — Zero Floating Primitives!)
# ---------------------------------------------------------------------------
OUTER_MERIDIAN_RIN = 1.29
OUTER_MERIDIAN_ROUT = 1.365
OUTER_MERIDIAN_DEPTH = 0.140

# A) Central Tiered Obsidian & Brass Pedestal Turret anchoring Outer Meridian Ring to Plinth Deck!
sk.make_beveled_cylinder(sc, "PedestalFootBrass", 0.36, 0.042, (0.0, 0.0, DECK_Z + 0.021), m_brass, 48, 0.005, 2, hero_col)
sk.make_beveled_cylinder(sc, "PedestalDrumObs", 0.29, 0.210, (0.0, 0.0, DECK_Z + 0.042 + 0.105), m_obsidian, 48, 0.008, 3, hero_col)
sk.make_beveled_cylinder(sc, "PedestalCrownBrass", 0.31, 0.036, (0.0, 0.0, DECK_Z + 0.252 + 0.018), m_brass, 48, 0.005, 2, hero_col)
# Sculpted brass saddle block gripping the bottom of the Outer Meridian Ring (z = 1.88 - 1.365 = 0.515)!
sk.make_beveled_box(sc, "PedestalSaddle", (0.34, 0.22, 0.115), (0.0, 0.0, 0.535), m_brass_iso, bevel_w=0.008, segments=2, collection=hero_col)

# B) Twin Curved Structural Buttresses + Bolted Deck Footplates flanking the Pedestal!
for side_name, sgn in (("L", -1.0), ("R", 1.0)):
    fx = sgn * 0.94
    sk.make_beveled_cylinder(sc, f"ButtressPlate_{side_name}", 0.145, 0.032, (fx, 0.0, DECK_Z + 0.016), m_brass, 36, 0.004, 2, hero_col)
    for bi in range(6):
        ba = bi * math.pi / 3.0
        sk.make_beveled_cylinder(
            sc, f"ButtressBolt_{side_name}_{bi}", 0.013, 0.014,
            (fx + 0.112 * math.cos(ba), 0.112 * math.sin(ba), DECK_Z + 0.035),
            m_bronze, 12, 0.002, 1, hero_col,
        )
    # Sculpted curved buttress strut sweeping cleanly from footplate (fx, 0, DECK_Z+0.025)
    # into Outer Meridian Ring haunch at angle -90 + sgn*46 deg!
    haunch_ang = math.radians(-90.0 + sgn * 45.0)
    p_foot = Vector((fx, 0.0, DECK_Z + 0.025))
    p_haunch = Vector((
        VAULT_CENTER.x + (OUTER_MERIDIAN_ROUT - 0.015) * math.cos(haunch_ang),
        0.0,
        VAULT_CENTER.z + (OUTER_MERIDIAN_ROUT - 0.015) * math.sin(haunch_ang),
    ))
    p_ctrl = Vector((sgn * 0.88, 0.0, 0.66))
    bm_b = bmesh.new()
    segs_b = 20
    prof_b = [(-0.044, -0.052), (0.044, -0.052), (0.052, -0.044), (0.052, 0.044),
              (0.044, 0.052), (-0.044, 0.052), (-0.052, 0.044), (-0.052, -0.044)]
    b_rings = []
    for i in range(segs_b + 1):
        u = i / float(segs_b)
        pt = ((1 - u) ** 2) * p_foot + 2 * (1 - u) * u * p_ctrl + (u ** 2) * p_haunch
        tan = (2 * (1 - u) * (p_ctrl - p_foot) + 2 * u * (p_haunch - p_ctrl)).normalized()
        nrm = Vector((-tan.z, 0.0, tan.x)).normalized()
        taper = 1.0 - 0.24 * u
        rv = []
        for dn, dy in prof_b:
            pos = pt + nrm * (dn * taper) + Vector((0.0, dy * taper, 0.0))
            rv.append(bm_b.verts.new(pos))
        b_rings.append(rv)
    for i in range(segs_b):
        for j in range(len(prof_b)):
            jn = (j + 1) % len(prof_b)
            bm_b.faces.new((b_rings[i][j], b_rings[i][jn], b_rings[i + 1][jn], b_rings[i + 1][j]))
    bm_b.faces.new(list(reversed(b_rings[0])))
    bm_b.faces.new(b_rings[-1])
    _finalize_bm_obj(f"ButtressArch_{side_name}", bm_b, m_bronze, (0, 0, 0), hero_col, 36.0)
    # Machined brass collar cuff where buttress joins Outer Meridian Ring!
    cuff = sk.make_beveled_cylinder(sc, f"ButtressCuff_{side_name}", 0.068, 0.058, tuple(p_haunch), m_brass_iso, 28, 0.005, 2, hero_col)
    cuff.rotation_euler = (0.0, math.radians(-sgn * 45.0), 0.0)

# C) Outer Stationary Champagne-Brass Astrolabe Meridian Ring + Degree Ticks + Crown Finial + Trunnions!
bm_mer = bmesh.new()
_add_chamfered_arc_to_bm(
    bm_mer, OUTER_MERIDIAN_RIN, OUTER_MERIDIAN_ROUT, OUTER_MERIDIAN_DEPTH,
    0.0, 2.0 * math.pi, segs=128, chamfer=0.011, y_center=0.0, cap_ends=False,
)
# 36 sculpted radial observatory graduation ticks along front Meridian face!
for ti in range(36):
    ta = ti * (2.0 * math.pi / 36.0)
    is_major = (ti % 3 == 0)
    tick_len = 0.052 if is_major else 0.028
    tick_w = 0.012 if is_major else 0.006
    g = bmesh.ops.create_cube(bm_mer, size=1.0)
    ca, sa = math.cos(ta), math.sin(ta)
    r_c = 0.5 * (OUTER_MERIDIAN_RIN + OUTER_MERIDIAN_ROUT)
    for v in g["verts"]:
        lx, ly, lz = v.co.x * tick_len, v.co.y * 0.014, v.co.z * tick_w
        v.co.x = (r_c + lx) * ca - lz * sa
        v.co.y = -0.5 * OUTER_MERIDIAN_DEPTH - 0.004 + ly
        v.co.z = (r_c + lx) * sa + lz * ca
_finalize_bm_obj("AstrolabeMeridianRing", bm_mer, m_brass, VAULT_CENTER, hero_col, 36.0)

# Recessed antique-bronze inner shadow track inside Outer Meridian Ring
bm_mer_in = bmesh.new()
_add_chamfered_arc_to_bm(
    bm_mer_in, OUTER_MERIDIAN_RIN - 0.016, OUTER_MERIDIAN_RIN + 0.002, 0.068,
    0.0, 2.0 * math.pi, segs=96, chamfer=0.004, y_center=0.04, cap_ends=False,
)
_finalize_bm_obj("AstrolabeInnerTrack", bm_mer_in, m_bronze, VAULT_CENTER, hero_col, 36.0)

# Twin Horizontal Machined Gimbal Trunnion Bosses (left & right meridian pivots!)
for side_name, sgn in (("L", -1.0), ("R", 1.0)):
    tx = sgn * (OUTER_MERIDIAN_ROUT + 0.042)
    trun = sk.make_beveled_cylinder(sc, f"GimbalTrunnion_{side_name}", 0.064, 0.095, (tx, 0.0, VAULT_CENTER.z), m_brass_iso, 32, 0.006, 2, hero_col)
    trun.rotation_euler = (0.0, math.radians(90.0), 0.0)
    cap = sk.make_beveled_cylinder(sc, f"GimbalCap_{side_name}", 0.036, 0.046, (sgn * (OUTER_MERIDIAN_ROUT + 0.096), 0.0, VAULT_CENTER.z), m_bronze, 24, 0.005, 2, hero_col)
    cap.rotation_euler = (0.0, math.radians(90.0), 0.0)

# Soaring Turned Observatory Crown Finial atop Outer Meridian Ring (z = 3.24..3.53m)!
z_crown_base = VAULT_CENTER.z + OUTER_MERIDIAN_ROUT
sk.make_beveled_cylinder(sc, "CrownCollar", 0.088, 0.044, (0.0, 0.0, z_crown_base + 0.016), m_brass_iso, 36, 0.005, 2, hero_col)
sk.make_beveled_cylinder(sc, "CrownNeck", 0.044, 0.095, (0.0, 0.0, z_crown_base + 0.082), m_bronze, 28, 0.004, 2, hero_col)
sk.make_beveled_cylinder(sc, "CrownOrbRing", 0.068, 0.022, (0.0, 0.0, z_crown_base + 0.140), m_brass_iso, 32, 0.004, 2, hero_col)
bm_fin = bmesh.new()
bmesh.ops.create_icosphere(bm_fin, subdivisions=3, radius=0.052)
_finalize_bm_obj("CrownFinialOrb", bm_fin, m_orb_gold, (0.0, 0.0, z_crown_base + 0.195), hero_col, 60.0)
sk.make_beveled_cylinder(sc, "CrownSpire", 0.012, 0.095, (0.0, 0.0, z_crown_base + 0.275), m_brass_iso, 20, 0.003, 1, hero_col)

# D) Rear Horological Spider & Concentric Bearing Carriage (y = +0.185m, safely behind orb plane y = 0!)
#    Physically mounts ALL 6 rotating Crystal Resonance Rings on machined brass cantilever bearings!
REAR_Y = 0.185
# Central Rear Astrolabe Hub Medallion
hub_back = sk.make_beveled_cylinder(sc, "RearHubDrum", 0.165, 0.058, (0.0, REAR_Y, VAULT_CENTER.z), m_obsidian, 40, 0.006, 2, hero_col)
hub_back.rotation_euler = (math.radians(90.0), 0.0, 0.0)
hub_rim = sk.make_beveled_cylinder(sc, "RearHubBezel", 0.182, 0.030, (0.0, REAR_Y - 0.016, VAULT_CENTER.z), m_brass_iso, 40, 0.004, 2, hero_col)
hub_rim.rotation_euler = (math.radians(90.0), 0.0, 0.0)
hub_eye_mat, hub_eye_em = _make_simple_em_mat("RearHubEyeGlow", sk.hex_lin("#88B8F0"), strength=0.35)
hub_eye = sk.make_beveled_cylinder(sc, "RearHubEye", 0.048, 0.018, (0.0, REAR_Y - 0.032, VAULT_CENTER.z), hub_eye_mat, 28, 0.003, 1, hero_col)
hub_eye.rotation_euler = (math.radians(90.0), 0.0, 0.0)

# 4 Tapered Rear Structural Spider Struts spanning Hub -> Outer Meridian Ring
for si, ang_deg in enumerate((0.0, 90.0, 180.0, 270.0)):
    ang = math.radians(ang_deg)
    ca, sa = math.cos(ang), math.sin(ang)
    span_len = OUTER_MERIDIAN_RIN - 0.14
    r_mid_s = 0.15 + 0.5 * span_len
    strut = sk.make_beveled_box(
        sc, f"RearSpiderArm_{si}", (span_len, 0.036, 0.032),
        (VAULT_CENTER.x + r_mid_s * ca, REAR_Y + 0.01, VAULT_CENTER.z + r_mid_s * sa),
        m_bronze, bevel_w=0.004, segments=2, collection=hero_col,
    )
    strut.rotation_euler = (0.0, -ang, 0.0)
    # Forward stub locking the rear spider arm straight into the back of the Outer Meridian Ring!
    stub = sk.make_beveled_box(
        sc, f"RearSpiderBridge_{si}", (0.048, 0.15, 0.042),
        (VAULT_CENTER.x + (OUTER_MERIDIAN_RIN + 0.02) * ca, REAR_Y * 0.65, VAULT_CENTER.z + (OUTER_MERIDIAN_RIN + 0.02) * sa),
        m_brass_iso, bevel_w=0.004, segments=2, collection=hero_col,
    )
    stub.rotation_euler = (0.0, -ang, 0.0)

# Concentric Rear Brass Bearing Races & 3 Machined Cantilever Bearing Rollers per Crystal Ring!
bm_races = bmesh.new()
for k in range(N_RINGS):
    rk = float(RING_RADII[k])
    dk = float(RING_DEPTH[k])
    _add_chamfered_arc_to_bm(
        bm_races, rk - 0.010, rk + 0.010, 0.022,
        0.0, 2.0 * math.pi, segs=72, chamfer=0.003, y_center=REAR_Y, cap_ends=False,
    )
    # 3 forward cantilever bearing pins reaching from REAR_Y to the rear face of Ring k (y = +0.5*dk)!
    pin_y_back = REAR_Y - 0.008
    pin_y_front = 0.5 * dk + 0.004
    pin_len = max(0.03, pin_y_back - pin_y_front)
    pin_yc = 0.5 * (pin_y_back + pin_y_front)
    for bi in range(3):
        ba = math.radians(30.0 + 120.0 * bi + 18.0 * k)
        ca, sa = math.cos(ba), math.sin(ba)
        g = bmesh.ops.create_cube(bm_races, size=1.0)
        for v in g["verts"]:
            v.co.x = rk * ca + v.co.x * 0.016
            v.co.y = pin_yc + v.co.y * pin_len
            v.co.z = rk * sa + v.co.z * 0.016
_finalize_bm_obj("RearBearingRaces", bm_races, m_bronze, VAULT_CENTER, hero_col, 36.0)

# E) Diegetic Plinth Countdown Medallions (6 Seated Brass/Quartz Jewels across Front Deck Edge!)
plinth_jewel_ems = []
for k in range(N_RINGS):
    jx = -0.75 + 1.50 * (k / max(1, N_RINGS - 1))
    jy = -0.62
    sk.make_beveled_cylinder(sc, f"CountBezel_{k}", 0.048, 0.020, (jx, jy, DECK_Z + 0.010), m_brass_iso, 28, 0.003, 2, hero_col)
    jm, jem = _make_simple_em_mat(f"CountJewelMat_{k}", sk.hex_lin("#8CC4FF"), strength=0.65)
    sk.make_beveled_cylinder(sc, f"CountJewel_{k}", 0.032, 0.014, (jx, jy, DECK_Z + 0.022), jm, 24, 0.004, 2, hero_col)
    plinth_jewel_ems.append(jem)

# ---------------------------------------------------------------------------
# 6. 6 Concentric Beveled Optical Lunar-Quartz & Brushed-Brass Resonance Rings
# ---------------------------------------------------------------------------
ring_roots: list[bpy.types.Object] = []
ring_children: list[list[bpy.types.Object]] = []
ring_glow_ctrls = []  # (em_node, hit_xyz_node, v_hit_node, v_chg_node)

for k in range(N_RINGS):
    rk = float(RING_RADII[k])
    tk = float(RING_THICK[k])
    dk = float(RING_DEPTH[k])
    r_in = rk - 0.5 * tk
    r_out = rk + 0.5 * tk
    gh = float(GATE_HALF_RAD[k])

    root = bpy.data.objects.new(f"RingRoot_{k}", None)
    hero_col.objects.link(root)
    root.location = VAULT_CENTER
    ring_roots.append(root)
    ch_obs = []

    # 1) Beveled Optical Lunar-Quartz Crystal C-Arc (local angle +gh .. 2*pi - gh, gate centered at 0!)
    bm_c = bmesh.new()
    _add_chamfered_arc_to_bm(
        bm_c, r_in, r_out, dk,
        gh, 2.0 * math.pi - gh, segs=96 + 8 * k, chamfer=0.0085, y_center=0.0, cap_ends=True,
    )
    ob_c = _finalize_bm_obj(f"RingCrystal_{k}", bm_c, m_crystal_ring, (0, 0, 0), hero_col, 36.0)
    ob_c.parent = root
    ch_obs.append(ob_c)

    # 2) Brushed Champagne-Brass Outer Trim Rim + Acoustic Gate Jaw Endcaps + Engraved Golden Ticks!
    bm_b = bmesh.new()
    # Outer metallic rim band wrapping spine of crystal arc
    _add_chamfered_arc_to_bm(
        bm_b, r_out - 0.002, r_out + 0.011, dk * 0.54,
        gh, 2.0 * math.pi - gh, segs=84 + 6 * k, chamfer=0.0025, y_center=0.0, cap_ends=True,
    )
    # Twin sculpted Acoustic Gate Jaw Endcaps framing the exact escape notch at a = +gh & a = -gh!
    jaw_span = math.radians(3.4 - 0.25 * k)
    for jaw_a0, jaw_a1 in ((gh - 0.004, gh + jaw_span), (2.0 * math.pi - gh - jaw_span, 2.0 * math.pi - gh + 0.004)):
        _add_chamfered_arc_to_bm(
            bm_b, r_in - 0.004, r_out + 0.013, dk + 0.008,
            jaw_a0, jaw_a1, segs=6, chamfer=0.0035, y_center=0.0, cap_ends=True,
        )
    # Engraved Golden Graduation Ticks around the front crystal bevel face!
    n_ticks = 14 + 4 * k
    for ti in range(n_ticks):
        ta = (ti / float(n_ticks)) * 2.0 * math.pi
        if ta < gh + jaw_span + 0.04 or ta > 2.0 * math.pi - gh - jaw_span - 0.04:
            continue
        is_maj = (ti % 2 == 0)
        t_len = tk * (0.68 if is_maj else 0.42)
        t_w = 0.0075 if is_maj else 0.0042
        g = bmesh.ops.create_cube(bm_b, size=1.0)
        ca, sa = math.cos(ta), math.sin(ta)
        for v in g["verts"]:
            lx, ly, lz = v.co.x * t_len, v.co.y * 0.007, v.co.z * t_w
            v.co.x = (rk + lx) * ca - lz * sa
            v.co.y = -0.5 * dk - 0.001 + ly
            v.co.z = (rk + lx) * sa + lz * ca
    ob_b = _finalize_bm_obj(f"RingBrass_{k}", bm_b, m_brass_iso, (0, 0, 0), hero_col, 36.0)
    ob_b.parent = root
    ch_obs.append(ob_b)

    # 3) Localized Impact-Wave Optical Filament (100% invisible when idle — ZERO dark sticks!)
    glow_mat, em_n, hit_xyz_n, v_hit_n, v_chg_n = _make_localized_ring_glow_mat(f"RingGlowMat_{k}", rk)
    bm_g = bmesh.new()
    _add_chamfered_arc_to_bm(
        bm_g, r_in + 0.004, r_in + 0.011, dk * 0.34,
        gh + 0.015, 2.0 * math.pi - gh - 0.015, segs=80 + 6 * k, chamfer=0.0015, y_center=0.0, cap_ends=True,
    )
    ob_g = _finalize_bm_obj(f"RingGlowFil_{k}", bm_g, glow_mat, (0, 0, 0), hero_col, 45.0)
    ob_g.parent = root
    ob_g.visible_shadow = False
    ch_obs.append(ob_g)

    ring_children.append(ch_obs)
    ring_glow_ctrls.append((em_n, hit_xyz_n, v_hit_n, v_chg_n))

# ---------------------------------------------------------------------------
# 7. 176 Pre-Simulated Beveled Refractive Quartz Shatter Shards
# ---------------------------------------------------------------------------
shard_objs: list[bpy.types.Object] = []
for gid in range(TOTAL_SHARDS):
    k = int(SHARD_RING_ID[gid])
    rk = float(RING_RADII[k])
    tk = float(RING_THICK[k])
    dk = float(RING_DEPTH[k])
    r_in = rk - 0.5 * tk
    r_out = rk + 0.5 * tk
    a0 = float(SHARD_A0_LOC[gid])
    a1 = float(SHARD_A1_LOC[gid])
    amid = 0.5 * (a0 + a1)
    tilt = float(SHARD_TILT[gid])

    # Local centroid offset matching sim.py exact shatter seam (0.000 mm pop!)
    cx = rk * math.cos(amid)
    cz = rk * math.sin(amid)

    # Clamp organic fracture tilt strictly relative to shard arc width (zero self-intersection!)
    arc_span = max(0.02, (a1 - a0) - 0.004)
    t_eff = float(np.clip(tilt, -0.20 * arc_span, 0.20 * arc_span))

    bm_s = bmesh.new()
    _add_chamfered_arc_to_bm(
        bm_s, r_in, r_out, dk * 0.96,
        a0 + 0.002, a1 - 0.002, segs=5, chamfer=0.007, y_center=0.0,
        cap_ends=True, tilt0=t_eff, tilt1=-t_eff * 0.7,
        offset_vec=(cx, 0.0, cz),
    )
    ob_s = _finalize_bm_obj(f"QuartzShard_{k}_{gid:03d}", bm_s, m_crystal_shard, (0.0, 0.0, -10.0), shard_col, 34.0)
    ob_s.hide_render = True
    ob_s.hide_viewport = True
    shard_objs.append(ob_s)

# ---------------------------------------------------------------------------
# 8. 3 Turned Luxury Striker Orbs (Subdivided Icospheres -> Zero Polar Pinch!)
# ---------------------------------------------------------------------------
def _make_striker_orb(name: str, radius: float, mat_body: bpy.types.Material, mat_band: bpy.types.Material, light_rgb: tuple[float, float, float]):
    root = bpy.data.objects.new(name + "_Root", None)
    hero_col.objects.link(root)

    # Isotropic subdivided icosphere (2,562 faces, ZERO UV polar pinch!)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=4, radius=float(radius))
    me = bpy.data.meshes.new(name + "_Body_M")
    bm.to_mesh(me)
    bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    body = bpy.data.objects.new(name + "_Body", me)
    hero_col.objects.link(body)
    body.data.materials.append(mat_body)
    body.parent = root

    # Recessed glowing amber meridian band circling the orb
    band = sk.make_beveled_cylinder(sc, f"{name}_Meridian", radius * 1.035, radius * 0.17, (0, 0, 0), mat_band, 44, 0.0015, 1, hero_col)
    band.parent = root
    band.rotation_euler = (math.radians(22.0), math.radians(-14.0), 0.0)

    # Secondary crossed brushed-brass gimbal collar ring for watchmaking detail
    collar = sk.make_beveled_cylinder(sc, f"{name}_Collar", radius * 1.018, radius * 0.09, (0, 0, 0), m_brass_iso, 40, 0.0012, 1, hero_col)
    collar.parent = root
    collar.rotation_euler = (math.radians(-68.0), math.radians(16.0), 0.0)

    ld = bpy.data.lights.new(name + "_Pt", "POINT")
    ld.color = light_rgb
    ld.energy = 0.0
    ld.shadow_soft_size = float(radius * 1.1)
    if hasattr(ld, "volume_factor"):
        ld.volume_factor = 0.0
    lob = bpy.data.objects.new(name + "_Pt", ld)
    hero_col.objects.link(lob)
    lob.parent = root
    return root, ld


orb0_root, orb0_light = _make_striker_orb("HeroGoldOrb", float(ORB_RADII[0]), m_orb_gold, m_meridian_gold, sk.hex_lin("#FFCC70"))
orb1_root, orb1_light = _make_striker_orb("SatPlatOrb",  float(ORB_RADII[1]), m_orb_plat, m_meridian_plat, sk.hex_lin("#B4D6FF"))
orb2_root, orb2_light = _make_striker_orb("SatRoseOrb",  float(ORB_RADII[2]), m_orb_rose, m_meridian_rose, sk.hex_lin("#FFB058"))
orb_roots = [orb0_root, orb1_root, orb2_root]
orb_lights = [orb0_light, orb1_light, orb2_light]

# Dynamic Shatter Flash Point Light (illuminates exploding quartz shards & brass gimbal on every ring break!)
shatter_ld = bpy.data.lights.new("ShatterBurstPt", "POINT")
shatter_ld.color = sk.hex_lin("#FFD27E")
shatter_ld.energy = 0.0
shatter_ld.shadow_soft_size = 0.14
if hasattr(shatter_ld, "volume_factor"):
    shatter_ld.volume_factor = 0.25
shatter_light_ob = bpy.data.objects.new("ShatterBurstPt", shatter_ld)
hero_col.objects.link(shatter_light_ob)
shatter_light_ob.location = VAULT_CENTER

# ---------------------------------------------------------------------------
# 9. Nocturne Observatory Studio Lighting Rig (Volumetric Moonlight Shaft!)
# ---------------------------------------------------------------------------
if MODE != "rough":
    sk.add_volume_domain(
        sc, center=(0.0, 0.2, 1.95), scale=(5.4, 4.8, 5.4),
        density=0.0072, anisotropy=0.76, color=(0.82, 0.90, 1.0),
    )

key_ob = sk.add_softbox_light(
    sc, "MoonlightKey", (-3.1, -2.9, 5.8), (0.0, 0.0, 1.85),
    energy=460, size_x=1.25, size_y=3.4, color=sk.hex_lin("#C4DCFF"),
    spread_deg=44, gradient="QUADRATIC_SPHERE", visible_glossy=True, volume_factor=1.0,
)
key_em = next(n for n in key_ob.data.node_tree.nodes if n.type == "EMISSION")

rim_warm_ob = sk.add_softbox_light(
    sc, "ChampagneRim", (3.6, 1.4, 3.0), (0.0, 0.0, 1.88),
    energy=280, size_x=0.48, size_y=4.0, color=sk.hex_lin("#FFD69B"),
    spread_deg=50, gradient="LINEAR", visible_glossy=True, volume_factor=0.0,
    receiver_collection=hero_col,
)
rim_cool_ob = sk.add_softbox_light(
    sc, "SapphireRim", (-3.6, 1.6, 2.8), (0.0, 0.0, 1.85),
    energy=210, size_x=0.44, size_y=3.8, color=sk.hex_lin("#8CB8FF"),
    spread_deg=48, gradient="LINEAR", visible_glossy=True, volume_factor=0.0,
    receiver_collection=hero_col,
)
# Dedicated crystal rim kick behind the rings to make refractive quartz bevels & flying shards sparkle!
sk.add_softbox_light(
    sc, "CrystalBackSparkle", (0.0, 2.2, 2.7), (0.0, 0.0, 1.88),
    energy=220, size_x=2.6, size_y=2.6, color=sk.hex_lin("#CCE2FF"),
    spread_deg=52, gradient="QUADRATIC_SPHERE", visible_glossy=True, visible_diffuse=False, volume_factor=0.0,
    receiver_collection=hero_col,
)
# Subtle warm plinth uplight catching fallen quartz shards on the obsidian deck!
sk.add_softbox_light(
    sc, "PlinthAccentFill", (0.0, -2.4, 0.85), (0.0, 0.0, 0.35),
    energy=55, size_x=2.2, size_y=0.45, color=sk.hex_lin("#FFE2B8"),
    spread_deg=55, gradient="LINEAR", visible_glossy=True, volume_factor=0.0,
    receiver_collection=hero_col,
)
sk.add_softbox_light(
    sc, "ColonnadeGraze", (0.0, 2.5, 6.2), (0.0, 4.35, 2.1),
    energy=205, size_x=5.4, size_y=0.60, color=sk.hex_lin("#7FA6DC"),
    spread_deg=38, gradient="NONE", visible_glossy=False, volume_factor=0.0,
    receiver_collection=wall_col,
)
sk.add_negative_fill(sc, "NegFrontRight", (3.0, -3.0, 1.85), (0.0, 0.0, 1.85), 3.0, 3.6)

# ---------------------------------------------------------------------------
# 10. Escalating MoCo Cinema Camera Choreography (Pulls Back With Every Ring!)
# ---------------------------------------------------------------------------
cam_rig = sk.CameraRig(sc, loc=(0.45, -3.25, 1.92), target=(0.0, 0.0, 1.88), lens=62.0, shift_y=0.01, fstop=2.8, blades=9)


def _eval_camera(t: float):
    """Smooth piecewise-Hermite cinema camera accelerating & pulling back as all 6 crystal rings shatter!

    Portrait 1440x2560 with sensor_fit='AUTO' (36mm vertical):
      W_half = D * 10.125 / lens | H_half = D * 18.0 / lens
    """
    tb = T_BREAK
    keys = [
        # (t_s, cam_loc, target_loc, lens, fstop)
        (0.00,          ( 0.45, -3.20, 1.92), (0.00, 0.0, 1.88), 62.0, 2.8),  # Pass 1: Stealth macro on Ring 1 (R=0.34m) & inner rings!
        (tb[0] - 0.80,  (-0.32, -3.55, 1.90), (0.00, 0.0, 1.88), 60.0, 2.9),  # Pre Ring 1 break: smooth orbital glide
        (tb[0] + 0.60,  (-0.58, -4.45, 1.92), (0.00, 0.0, 1.86), 56.0, 3.0),  # Pass 2: Pull back unveiling Ring 2 + falling Ring 1 shards!
        (tb[1] + 0.60,  ( 0.88, -5.35, 1.96), (0.00, 0.0, 1.85), 54.0, 3.2),  # Pass 3: Sweeping right parallax (2 orbs inside Ring 3!)
        (tb[2] + 0.60,  (-1.18, -6.15, 2.00), (0.00, 0.0, 1.84), 52.0, 3.4),  # Pass 4: Dramatic left parallax framing Ring 4 Near-Miss Gate!
        (tb[3] + 0.50,  ( 0.78, -7.15, 1.86), (0.00, 0.0, 1.80), 50.0, 3.6),  # Pass 5: Monumental low-angle hero framing 3-Orb Fury & Plinth!
        (tb[4] + 0.35,  ( 0.14, -7.85, 1.84), (0.00, 0.0, 1.78), 48.0, 3.8),  # Finale: Full Astrolabe Observatory centered hero frame!
        (DUR,           ( 0.00, -8.05, 1.82), (0.00, 0.0, 1.78), 48.0, 4.0),  # Majestic Cathedral Shatter settle & breathing room!
    ]
    if t <= keys[0][0]:
        return keys[0][1:]
    if t >= keys[-1][0]:
        return keys[-1][1:]
    for i in range(len(keys) - 1):
        t0, c0, g0, l0, f0 = keys[i]
        t1, c1, g1, l1, f1 = keys[i + 1]
        if t0 <= t <= t1:
            u = (t - t0) / max(t1 - t0, 1e-5)
            su = u * u * (3.0 - 2.0 * u)
            cl = tuple(c0[j] + (c1[j] - c0[j]) * su for j in range(3))
            gl = tuple(g0[j] + (g1[j] - g0[j]) * su for j in range(3))
            ln = l0 + (l1 - l0) * su
            fs = f0 + (f1 - f0) * su
            return cl, gl, ln, fs
    return keys[-1][1:]


# ---------------------------------------------------------------------------
# 11. Frame Updater & Render Loop
# ---------------------------------------------------------------------------
COL_COOL_KEY = np.array(sk.hex_lin("#C4DCFF"), dtype=np.float64)
COL_WARM_KEY = np.array(sk.hex_lin("#FFE2B0"), dtype=np.float64)
COL_RING_COOL = np.array(sk.hex_lin("#A6D4FF"), dtype=np.float64)
COL_RING_GOLD = np.array(sk.hex_lin("#FFD074"), dtype=np.float64)
COL_RING_HOT = np.array(sk.hex_lin("#FFF0C8"), dtype=np.float64)
COL_JEWEL_INTACT = sk.rgba(sk.hex_lin("#86BEFF"))
COL_JEWEL_BROKEN = sk.rgba(sk.hex_lin("#FFBE5C"))


def update_frame(fr: int) -> None:
    t = fr / float(FPS)
    esc = float(ESCALATION[fr])

    # 1) Camera pose + subtle damped shockwave impulse on ring shatters
    cloc, tloc, lens, fstop = _eval_camera(t)
    shk = CAM_SHAKE[fr]
    cam_rig.cam.location = Vector((cloc[0] + float(shk[0]), cloc[1], cloc[2] + float(shk[2])))
    cam_rig.target.location = Vector(tloc)
    cam_rig.cam.data.lens = float(lens)
    cam_rig.cam.data.dof.aperture_fstop = float(fstop)

    # 2) Escalating studio lighting mood (cool stealth moonlight -> molten champagne observatory!)
    kcol = COL_COOL_KEY * (1.0 - 0.58 * esc) + COL_WARM_KEY * (0.58 * esc)
    key_em.inputs["Color"].default_value = (float(kcol[0]), float(kcol[1]), float(kcol[2]), 1.0)
    rim_warm_ob.data.energy = 260.0 + 230.0 * esc
    hub_eye_em.inputs["Strength"].default_value = 0.25 + 2.2 * esc

    # 3) Dynamic Shatter Burst Point Light
    se = float(SHATTER_FLASH_ENERGY[fr])
    shatter_light_ob.location = Vector(tuple(float(v) for v in SHATTER_FLASH_POS[fr]))
    shatter_ld.energy = 68.0 * se

    # 4) 6 Concentric Crystal Rings: rotation, localized impact waves, intact vs shattered swap!
    for k in range(N_RINGS):
        is_intact = (t < float(T_BREAK[k]))
        for ob_c in ring_children[k]:
            ob_c.hide_render = (not is_intact)
            ob_c.hide_viewport = (not is_intact)

        if is_intact:
            # Blender right-handed +Y rotation maps local angle a -> world angle (a - ry), so ry = -ring_angle!
            ring_roots[k].rotation_euler = (0.0, -float(RING_ANGLE[fr, k]), 0.0)
            em_n, hit_xyz_n, v_hit_n, v_chg_n = ring_glow_ctrls[k]
            hl = RING_HIT_LOCAL[fr, k]
            hit_xyz_n.inputs["X"].default_value = float(hl[0])
            hit_xyz_n.inputs["Y"].default_value = float(hl[1])
            hit_xyz_n.inputs["Z"].default_value = float(hl[2])

            he = float(RING_HIT_ENERGY[fr, k])
            chg = float(RING_GLOBAL_CHARGE[fr, k])
            v_hit_n.outputs[0].default_value = he
            v_chg_n.outputs[0].default_value = 0.55 * chg

            # Color shifts cool sapphire-gold -> warm champagne gold -> white-gold right before shatter!
            rc = COL_RING_COOL * (1.0 - esc) + COL_RING_GOLD * esc
            rc = rc * (1.0 - 0.65 * chg) + COL_RING_HOT * (0.65 * chg)
            em_n.inputs["Color"].default_value = (float(rc[0]), float(rc[1]), float(rc[2]), 1.0)

            plinth_jewel_ems[k].inputs["Color"].default_value = COL_JEWEL_INTACT
            plinth_jewel_ems[k].inputs["Strength"].default_value = 0.55 + 1.4 * he
        else:
            age_b = t - float(T_BREAK[k])
            plinth_jewel_ems[k].inputs["Color"].default_value = COL_JEWEL_BROKEN
            plinth_jewel_ems[k].inputs["Strength"].default_value = 0.45 + 3.2 * math.exp(-age_b / 0.35)

    # 5) 176 Pre-Simulated Refractive Quartz Shatter Shards
    for gid in range(TOTAL_SHARDS):
        k = int(SHARD_RING_ID[gid])
        active = (t >= float(T_BREAK[k]))
        ob_s = shard_objs[gid]
        ob_s.hide_render = (not active)
        ob_s.hide_viewport = (not active)
        if active:
            ob_s.location = Vector(tuple(float(v) for v in SHARD_POS[fr, gid]))
            r_eu = SHARD_ROT[fr, gid]
            ob_s.rotation_euler = (float(r_eu[0]), float(r_eu[1]), float(r_eu[2]))

    # 6) 3 Turned Brushed-Metal Striker Orbs (with natural kinetic roll spin!)
    #    Explicitly toggle hide_render on mesh children (Empty hide_render does not cascade in Cycles!)
    base_light_e = (6.8 + 4.5 * esc, 5.2, 5.6)
    for o in range(3):
        vis = float(ORB_VIS[fr, o])
        ob_r = orb_roots[o]
        is_vis = (vis > 0.01)
        ob_r.hide_render = (not is_vis)
        ob_r.hide_viewport = (not is_vis)
        for ch_ob in ob_r.children:
            ch_ob.hide_render = (not is_vis)
            ch_ob.hide_viewport = (not is_vis)
        if is_vis:
            ob_r.location = Vector(tuple(float(v) for v in ORB_POS[fr, o]))
            ob_r.scale = (vis, vis, vis)
            # Subtle horological tumble spin so the glowing amber meridian band sweeps gracefully!
            spin = t * (2.6 + 1.1 * o + 2.4 * esc)
            ob_r.rotation_euler = (spin * 0.7, spin * (1.0 if o % 2 == 0 else -1.0), spin * 0.4)
            orb_lights[o].energy = base_light_e[o] * vis
        else:
            orb_lights[o].energy = 0.0


def parse_frames(spec: str) -> list[int]:
    if spec == "auto":
        if MODE == "stills":
            # 6 iconic narrative story beats computed directly from sim.npz!
            return [max(0, min(N_FRAMES - 1, int(round(float(s) * FPS)))) for s in STILL_BEATS_S]
        if MODE == "rough":
            return list(range(0, N_FRAMES, 2))
        return list(range(0, N_FRAMES))
    out = []
    for part in spec.split(","):
        if "-" in part:
            a, b = part.split("-")
            out.extend(range(int(a), int(b) + 1))
        else:
            out.append(int(part))
    return [f for f in out if 0 <= f < N_FRAMES]


frames_to_render = parse_frames(FRAMES_ARG)
print(
    f"[mountain_king_v2/scene] mode={MODE} spp={SPP_ARG} scale={SCALE_ARG}% "
    f"rendering {len(frames_to_render)} frames...",
    flush=True,
)

for idx, fr in enumerate(frames_to_render):
    out_png = os.path.join(
        OUT_DIR,
        f"still_{idx+1:02d}_f{fr:04d}.png" if MODE == "stills" else f"f_{fr:04d}.png",
    )
    if os.path.exists(out_png) and os.path.getsize(out_png) > 0:
        print(f"skip existing {os.path.basename(out_png)}", flush=True)
        continue
    update_frame(fr)
    sc.render.filepath = out_png
    bpy.ops.render.render(write_still=True)
    print(f"rendered {os.path.basename(out_png)} (t={fr/FPS:.2f}s)", flush=True)
