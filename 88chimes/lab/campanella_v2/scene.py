"""Blender 4.5.5 LTS Cycles OptiX + OIDN GPU scene for `campanella_v2`
("The Suspended Diamond Bell & Ricochet Arc" — Franz Liszt / Niccolò Paganini,
*La Campanella*, Grandes études de Paganini S. 141 No. 3, 1851 PD — 36.00s @ 60fps = 2,160 frames).

    blender.exe -b --factory-startup --python-exit-code 1 -P scene.py -- <sim.npz> <out_dir> <mode> [frames] [spp] [scale]

Modes:
    stills — renders 6 iconic narrative story-beat stills (1440x2560, 128 spp, OIDN GPU, MB off)
    rough  — fast motion preview (34% res, 16 spp, 30 fps)
    final  — museum-grade 60fps frames (1440x2560, 96 spp, OIDN GPU, AgX, Bloom glare)

Architecture (Theme 1: Nocturne Observatory — Zero Floating Primitives, Zero Artifacts):
    - Fading honed-obsidian mirror floor + 2-tier stepped obsidian & satin champagne-brass plinth
      + fluted dark basalt gallery colonnade strictly perpendicular to camera (`rot_z_deg=0.0`).
    - Twin fluted oiled-walnut & satin champagne-brass cathedral columns supporting a double-ribbed
      pointed observatory arch, turned brass keystone finial, forward cantilever bracket, and twin-rod
      gimbal yoke suspending the single Apex Diamond Bell.
    - Apex Diamond Bell (`D#6`, center z=2.68m, pivot z=2.94m): hollow 16-facet optical diamond-cut
      crystal bell with crisp flat facets, 8 brushed-brass shoulder filigree ribs, inlaid brass
      sound-bow strike rim, physically swinging damped pendulum motion, and an internal champagne-gold
      optical core (`transparent_when_idle=True` -> zero dark sticks when unlit!).
    - Curved Semicircular Lower Resonator Amphitheater Arc (`z=0.55..1.16m`, R=1.24m): honed obsidian
      curb + champagne-brass deck plate + 19 machined brass ferrule collars holding 19 graduated
      beveled Optical Lunar-Quartz chime bars (`G#3..E5`) arranged center-out like a cathedral organ
      facade (each with `transparent_when_idle=True` optical core & vertical spring recoil on strike!).
    - Diegetic 27-Segment Engraved Brass Leap Meter embedded along the front amphitheater rim with
      machined interval marker lugs (`1 OCT -> 1.5 OCT -> 2 OCT+`) illuminating progressively outward
      from center as Liszt's leaps stretch wider across the cathedral frame!
    - Turned 18k Brushed-Gold Striker Orb (subdivided icosphere, `anisotropy=0.0` -> zero polar pinch!)
      with recessed luminous amber meridian band & dynamic localized point light, tracing refined
      fading golden parabolic energy filament arcs (Geometry Nodes `CurveToMesh`, shadow-free).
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

DECK_Z = float(d["deck_z"])
ARC_CENTER_Y = float(d["arc_center_y"])
ARC_RADIUS = float(d["arc_radius"])
ARC_HALF_DEG = float(d["arc_half_deg"])
FERRULE_TOP_Z = float(d["ferrule_top_z"])

BELL_PIVOT = Vector(tuple(float(v) for v in d["bell_pivot"]))
BELL_CENTER_Z = float(d["bell_center_z"])
BELL_RIM_Z = float(d["bell_rim_z"])
BELL_RIM_R = float(d["bell_rim_r"])
ORB_RADIUS = float(d["orb_radius"])

BAR_PITCHES = d["bar_pitches"]
BAR_THETA_DEG = d["bar_theta_deg"]
BAR_X = d["bar_x"]
BAR_Y = d["bar_y"]
BAR_HEIGHT = d["bar_height"]
BAR_TOP_Z = d["bar_top_z"]
N_BARS = len(BAR_X)

EV_T = d["ev_t"]
EV_IS_APEX = d["ev_is_apex"]
EV_BAR_IDX = d["ev_bar_idx"]
EV_VEL = d["ev_vel"]
EV_POS = d["ev_pos"]
ENTRY_P0 = d["entry_p0"]

ORB_POS = d["orb_pos"]
ORB_VEL_VEC = d["orb_vel_vec"]
ORB_ACTIVE_SEG = d["orb_active_seg"]
ORB_SEG_U = d["orb_seg_u"]

BELL_SWING_Y = d["bell_swing_y"]
BELL_SWING_X = d["bell_swing_x"]
BELL_GLOW = d["bell_glow"]
LEAP_METER = d["leap_meter"]
TRILL_ENERGY = d["trill_energy"]
ESCALATION = d["escalation"]

T_FIRST_BELL = float(d["t_first_bell"])
T_ACT1_THEME = float(d["t_act1_theme"])
T_ACT1_CADENCE = float(d["t_act1_cadence"])
T_ACT2_ORNAMENT = float(d["t_act2_ornament"])
T_ACT2_DEEP2OCT = float(d["t_act2_deep2oct"])
T_ACT3_CHROMATIC = float(d["t_act3_chromatic"])
T_ACT3_TRILL = float(d["t_act3_trill"])
T_FINAL_HIT = float(d["t_final_hit"])
STILL_BEATS_S = d["still_beats_s"]

# Pre-index hit timestamps & velocities per quartz bar (for fast O(log N) strike glow & recoil!)
bar_hit_t = [EV_T[(EV_IS_APEX == 0) & (EV_BAR_IDX == k)] for k in range(N_BARS)]
bar_hit_v = [EV_VEL[(EV_IS_APEX == 0) & (EV_BAR_IDX == k)] for k in range(N_BARS)]

# ---------------------------------------------------------------------------
# 1. Scene Setup: Cycles OptiX + OIDN GPU + AgX + Restrained Luxury Bloom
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
    shutter=0.18,
    transmission_bounces=6 if MODE == "rough" else 10,
    max_bounces=6 if MODE == "rough" else 10,
)
if MODE == "final":
    sc.cycles.diffuse_bounces = 2
    sc.cycles.adaptive_threshold = 0.018
    sc.cycles.sample_clamp_indirect = 7.0

sk.setup_color(sc, look="AgX - Medium High Contrast", exposure=-0.08)
sk.setup_compositor(
    sc,
    glare_type="BLOOM",
    threshold=1.65,
    smoothness=0.25,
    maximum=6.0,
    strength=0.14,
    size=0.44,
    tint=(1.0, 0.94, 0.86),
)

hero_col = bpy.data.collections.new("HeroCol")
wall_col = bpy.data.collections.new("WallCol")
sc.collection.children.link(hero_col)
sc.collection.children.link(wall_col)

sk.setup_world_hdri_split(
    sc,
    hdri_strength=0.19,
    hdri_rot_deg=24.0,
    cam_bg_bottom=(0.0014, 0.0020, 0.0044),
    cam_bg_top=(0.0056, 0.0098, 0.0225),
    vignette_min=0.35,
)

# ---------------------------------------------------------------------------
# 2. Museum-Grade Theme 1 Materials (Nocturne Observatory)
# ---------------------------------------------------------------------------
m_obsidian = sk.mat_obsidian("CampObsidian", "#0F1218", r_min=0.068, r_max=0.148, coat=0.26)
m_slate = sk.mat_cleft_slate("CampBackdropBasalt")
m_walnut = sk.mat_oiled_walnut("CampOiledWalnut", scale=0.85)

m_brass = sk.mat_brushed_metal(
    "CampChampagneBrass",
    fresnel_type="F82",
    base_rgb=sk.hex_lin("#DFBC72"),
    edge_rgb=sk.hex_lin("#F6E4BA"),
    r_min=0.15,
    r_max=0.23,
    edge_polish_r=0.05,
    anisotropy=0.74,
    radial_tangent=True,
)
m_brass_iso = sk.mat_brushed_metal(
    "CampBrassFiligree",
    fresnel_type="F82",
    base_rgb=sk.hex_lin("#E4C47C"),
    edge_rgb=sk.hex_lin("#FAF0D2"),
    r_min=0.13,
    r_max=0.20,
    edge_polish_r=0.045,
    anisotropy=0.22,
    radial_tangent=False,
)
m_bronze = sk.mat_brushed_metal(
    "CampAntiqueBronze",
    fresnel_type="F82",
    base_rgb=sk.hex_lin("#85633F"),
    edge_rgb=sk.hex_lin("#CCA678"),
    r_min=0.20,
    r_max=0.30,
    edge_polish_r=0.075,
    anisotropy=0.45,
    radial_tangent=False,
)
m_quartz = sk.mat_optical_crystal(
    "CampLunarQuartz",
    vol_rgb=sk.hex_lin("#B8D4F0"),
    vol_density=2.05,
    ior=1.544,
    r_top=0.025,
    r_bot=0.19,
    thin_film_nm=340.0,
    thin_film_ior=1.38,
    frost_z_grad=True,
)
# High-dispersion faceted Optical Diamond/Quartz Crystal for the hero Apex Bell!
m_diamond_bell = sk.mat_optical_crystal(
    "CampApexDiamondCrystal",
    vol_rgb=sk.hex_lin("#D6E8FF"),
    vol_density=1.15,
    ior=1.82,
    r_top=0.012,
    r_bot=0.032,
    thin_film_nm=410.0,
    thin_film_ior=1.42,
    frost_z_grad=False,
    base_rgb=(0.985, 0.992, 1.0),
)
# Turned 18k Brushed-Gold Striker Orb — strictly anisotropy=0.0 (ZERO polar pinch!)
m_orb_gold = sk.mat_brushed_metal(
    "CampStrikerGold18k",
    fresnel_type="F82",
    base_rgb=sk.hex_lin("#EFC66C"),
    edge_rgb=sk.hex_lin("#FFF2CE"),
    r_min=0.06,
    r_max=0.11,
    edge_polish_r=0.028,
    anisotropy=0.0,
    bump_strength=0.005,
    radial_tangent=False,
)
m_orb_meridian = sk.mat_emissive_filament("CampOrbMeridian", sk.hex_lin("#FFD272"), strength=3.6)


def _make_dynamic_emission_mat(
    name: str,
    rgb: tuple[float, float, float],
    strength: float = 0.0,
    transparent_when_idle: bool = True,
):
    """Emission core that becomes 100% transparent when idle (zero dark sticks in clear crystal!)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    N.clear()
    out = N.new("ShaderNodeOutputMaterial")
    em = N.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = sk.rgba(rgb)
    em.inputs["Strength"].default_value = float(strength)
    if transparent_when_idle:
        tr = N.new("ShaderNodeBsdfTransparent")
        tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
        mx = N.new("ShaderNodeMixShader")
        mx.inputs["Fac"].default_value = min(1.0, strength)
        L.new(tr.outputs["BSDF"], mx.inputs[1])
        L.new(em.outputs["Emission"], mx.inputs[2])
        L.new(mx.outputs["Shader"], out.inputs["Surface"])
        return mat, em, mx.inputs["Fac"]
    L.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat, em, None


# ---------------------------------------------------------------------------
# 3. Architectural Set: Obsidian Mirror Floor, 2-Tier Stepped Plinth & Colonnade
# ---------------------------------------------------------------------------
sk.make_fading_floor(sc, m_obsidian, size=50.0, z=0.0, fade_in=4.0, fade_out=13.5)
sk.make_stepped_plinth(sc, m_obsidian, m_brass, width=2.96, depth=1.88, collection=hero_col)
# Fluted basalt colonnade strictly perpendicular to camera (rot_z_deg=0.0 -> normal along -Y)!
sk.make_fluted_backdrop(
    sc, m_slate, center=(0.0, 4.2, 2.8), rot_z_deg=0.0,
    n_ribs=36, rib_w=0.24, height=9.2, collection=wall_col,
)

# ---------------------------------------------------------------------------
# 4. Twin-Column Oiled-Walnut & Champagne-Brass Cathedral Arch + Cantilever Yoke
# ---------------------------------------------------------------------------
COL_X = 1.28
COL_Y = 0.32


def arch_z(x: float) -> float:
    """Pointed-parabolic cathedral observatory arch rising cleanly from capitals (z=2.78) to apex (z=3.48)."""
    u = min(1.0, abs(x) / COL_X)
    return 2.78 + 0.70 * (1.0 - (u ** 1.65))


def _make_curved_arch_beam(
    name: str,
    x0: float,
    x1: float,
    z_fn,
    ry: float,
    rz: float,
    mat: bpy.types.Material,
    y0: float = COL_Y,
    segs_x: int = 56,
) -> bpy.types.Object:
    """Sweep a chamfered oval-octagonal architectural arch beam with clean outward normals."""
    xs = np.linspace(x0, x1, segs_x)
    segs_t = 20
    thetas = np.linspace(0.0, 2.0 * math.pi, segs_t, endpoint=False)
    bm = bmesh.new()
    rings = []
    for x in xs:
        zc = float(z_fn(float(x)))
        # Compute local tangent in XZ to orient cross-section perpendicular to arch curve!
        eps = 1e-3
        dzdx = (float(z_fn(min(x1, float(x) + eps))) - float(z_fn(max(x0, float(x) - eps)))) / (
            min(x1, float(x) + eps) - max(x0, float(x) - eps) + 1e-9
        )
        t_len = math.hypot(1.0, dzdx)
        nx, nz = -dzdx / t_len, 1.0 / t_len  # upward-pointing normal in XZ
        ring = []
        for th in thetas:
            cy, cz = ry * math.sin(th), rz * math.cos(th)
            ring.append(bm.verts.new((float(x) + cz * nx, y0 + cy, zc + cz * nz)))
        rings.append(ring)
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(segs_t):
            jn = (j + 1) % segs_t
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name + "_M")
    bm.to_mesh(me)
    bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.update()
    ob = bpy.data.objects.new(name, me)
    hero_col.objects.link(ob)
    ob.data.materials.append(mat)
    return ob


# Twin monumental fluted walnut & brass cathedral columns anchored squarely on plinth deck (z=0.24)
for side_name, sx in (("Left", -COL_X), ("Right", COL_X)):
    # Stepped brass plinth collar foot
    sk.make_beveled_cylinder(sc, f"ColPlinthFoot_{side_name}", 0.132, 0.032, (sx, COL_Y, DECK_Z + 0.016), m_brass, 40, 0.005, 2, hero_col)
    sk.make_beveled_cylinder(sc, f"ColBase_{side_name}", 0.108, 0.042, (sx, COL_Y, DECK_Z + 0.052), m_brass, 40, 0.006, 2, hero_col)
    # Main oiled-walnut column shaft (z = 0.31..2.73)
    sk.make_beveled_cylinder(sc, f"ColShaft_{side_name}", 0.076, 2.42, (sx, COL_Y, 1.52), m_walnut, 36, 0.006, 2, hero_col)
    # 4 Subtle satin brass vertical flute inlay splines hugging the walnut shaft
    for fi in range(4):
        fa = math.radians(fi * 90.0 + 45.0)
        fx = sx + 0.074 * math.cos(fa)
        fy = COL_Y + 0.074 * math.sin(fa)
        sk.make_beveled_cylinder(sc, f"ColSpline_{side_name}_{fi}", 0.007, 2.34, (fx, fy, 1.52), m_brass_iso, 12, 0.0015, 1, hero_col)
    # Precision brass structural collar bands along shaft
    for rz in (0.78, 1.54, 2.30):
        sk.make_beveled_cylinder(sc, f"ColRing_{side_name}_{rz:.2f}", 0.094, 0.032, (sx, COL_Y, rz), m_brass, 40, 0.005, 2, hero_col)
    # Sculpted champagne-brass column capital receiving the cathedral arch
    sk.make_beveled_cylinder(sc, f"ColCapLow_{side_name}", 0.104, 0.045, (sx, COL_Y, 2.74), m_brass, 40, 0.006, 2, hero_col)
    sk.make_beveled_cylinder(sc, f"ColCapTop_{side_name}", 0.122, 0.044, (sx, COL_Y, 2.79), m_brass, 40, 0.006, 2, hero_col)

# Soaring Double-Ribbed Cathedral Observatory Arch (Walnut outer rib + Champagne-Brass inner soffit!)
_make_curved_arch_beam("ArchOuterWalnut", -COL_X, COL_X, arch_z, ry=0.068, rz=0.056, mat=m_walnut, y0=COL_Y)
_make_curved_arch_beam("ArchInnerBrass", -COL_X, COL_X, lambda x: arch_z(x) - 0.056, ry=0.048, rz=0.022, mat=m_brass_iso, y0=COL_Y)
# Decorative upper brass crest spline crowning the walnut arch
_make_curved_arch_beam("ArchCrestBrass", -COL_X, COL_X, lambda x: arch_z(x) + 0.055, ry=0.032, rz=0.015, mat=m_brass_iso, y0=COL_Y)

# Keystone Crown Housing & Turned Observatory Finial at (0.0, COL_Y, 3.48)
sk.make_beveled_box(sc, "ArchKeystone", (0.16, 0.17, 0.15), (0.0, COL_Y, 3.47), m_brass_iso, bevel_w=0.010, segments=3, collection=hero_col)
sk.make_beveled_cylinder(sc, "ArchFinialBase", 0.052, 0.055, (0.0, COL_Y, 3.57), m_brass, 32, 0.005, 2, hero_col)
sk.make_beveled_cylinder(sc, "ArchFinialSpire", 0.018, 0.12, (0.0, COL_Y, 3.65), m_brass, 24, 0.004, 2, hero_col)

# Forward Cantilever Suspension Arm anchoring the Apex Bell cleanly at y = 0.0 (zero floating parts!)
sk.make_beveled_box(sc, "CantileverArm", (0.068, 0.38, 0.064), (0.0, 0.15, 3.39), m_brass_iso, bevel_w=0.007, segments=2, collection=hero_col)
sk.make_beveled_box(sc, "CantileverBrace", (0.044, 0.28, 0.036), (0.0, 0.18, 3.34), m_bronze, bevel_w=0.004, segments=2, collection=hero_col)
# Turned Suspension Rose & Dual Precision Suspension Rods down to Bell Gimbal Pivot (z = 2.94m)
sk.make_beveled_cylinder(sc, "BellRose", 0.072, 0.042, (0.0, 0.0, 3.35), m_brass, 36, 0.005, 2, hero_col)
for side_r, rx in (("L", -0.024), ("R", 0.024)):
    sk.make_beveled_cylinder(sc, f"BellSuspRod_{side_r}", 0.0075, 0.39, (rx, 0.0, 3.145), m_brass_iso, 16, 0.0015, 1, hero_col)
# Machined Gimbal Yoke Collar & Horizontal Trunnion Pin at BELL_PIVOT (0.0, 0.0, 2.94)
sk.make_beveled_box(sc, "BellGimbalYoke", (0.088, 0.046, 0.036), (0.0, 0.0, 2.955), m_brass_iso, bevel_w=0.004, segments=2, collection=hero_col)
trunnion = sk.make_beveled_cylinder(sc, "BellTrunnionPin", 0.011, 0.11, (0.0, 0.0, 2.94), m_bronze, 20, 0.002, 1, hero_col)
trunnion.rotation_euler = (math.radians(90.0), 0.0, 0.0)

# ---------------------------------------------------------------------------
# 5. HERO CENTERPIECE: The Suspended Faceted Optical Diamond Bell (D#6, z=2.68m)
# ---------------------------------------------------------------------------
bell_pivot_ob = bpy.data.objects.new("ApexBell_Pivot", None)
bell_pivot_ob.location = BELL_PIVOT
hero_col.objects.link(bell_pivot_ob)


def _make_faceted_diamond_bell(name: str, mat: bpy.types.Material, n_facets: int = 16) -> bpy.types.Object:
    """Sculpt a hollow 16-facet diamond-cut optical cathedral bell in local pivot space (z=-0.06..-0.44)."""
    # Profile rings: (z_local, r_outer, r_inner)
    profile = [
        (-0.070, 0.080, 0.050),  # Crown shoulder seat
        (-0.108, 0.122, 0.090),  # Brilliant diamond crown girdle
        (-0.175, 0.130, 0.100),  # Sculpted waist
        (-0.265, 0.162, 0.130),  # Mid-bell flare
        (-0.375, 0.214, 0.182),  # Lower diamond sound-bow shoulder
        (-0.436, 0.232, 0.200),  # Flared diamond mouth lip (world z = 2.504m)
    ]
    bm = bmesh.new()
    outer_rings, inner_rings = [], []
    angs = np.linspace(0.0, 2.0 * math.pi, n_facets, endpoint=False)
    for zl, ro, ri in profile:
        o_r, i_r = [], []
        for a in angs:
            ca, sa = math.cos(a), math.sin(a)
            o_r.append(bm.verts.new((ro * ca, ro * sa, zl)))
            i_r.append(bm.verts.new((ri * ca, ri * sa, zl)))
        outer_rings.append(o_r)
        inner_rings.append(i_r)

    # Outer faceted diamond shell
    for i in range(len(profile) - 1):
        r0, r1 = outer_rings[i], outer_rings[i + 1]
        for j in range(n_facets):
            jn = (j + 1) % n_facets
            bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
    # Inner hollow cavity wall
    for i in range(len(profile) - 1):
        r0, r1 = inner_rings[i], inner_rings[i + 1]
        for j in range(n_facets):
            jn = (j + 1) % n_facets
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    # Top annular crown cap & bottom flared sound-bow lip
    for j in range(n_facets):
        jn = (j + 1) % n_facets
        bm.faces.new((outer_rings[0][j], outer_rings[0][jn], inner_rings[0][jn], inner_rings[0][j]))
        bm.faces.new((outer_rings[-1][j], inner_rings[-1][j], inner_rings[-1][jn], outer_rings[-1][jn]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.bevel(
        bm,
        geom=list(bm.edges),
        offset=0.0022,
        segments=2,
        profile=0.60,
        affect="EDGES",
        clamp_overlap=True,
    )
    me = bpy.data.meshes.new(name + "_M")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    hero_col.objects.link(ob)
    ob.data.materials.append(mat)
    # Keep all 16 diamond facets RAZOR-FLAT while micro-bevels catch specular highlights!
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    try:
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(15.0), keep_sharp_edges=True)
    except Exception:
        pass
    ob.select_set(False)
    ob.parent = bell_pivot_ob
    return ob


def _make_faceted_diamond_core(name: str, mat: bpy.types.Material) -> bpy.types.Object:
    """Internal faceted champagne-gold teardrop crystal core (100% transparent when idle!)."""
    bm = bmesh.new()
    n_s = 12
    angs = np.linspace(0.0, 2.0 * math.pi, n_s, endpoint=False)
    v_top = bm.verts.new((0.0, 0.0, -0.135))
    v_bot = bm.verts.new((0.0, 0.0, -0.375))
    r1 = [bm.verts.new((0.036 * math.cos(a), 0.036 * math.sin(a), -0.200)) for a in angs]
    r2 = [bm.verts.new((0.052 * math.cos(a), 0.052 * math.sin(a), -0.290)) for a in angs]
    for j in range(n_s):
        jn = (j + 1) % n_s
        bm.faces.new((v_top, r1[j], r1[jn]))
        bm.faces.new((r1[j], r2[j], r2[jn], r1[jn]))
        bm.faces.new((r2[j], v_bot, r2[jn]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name + "_M")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    hero_col.objects.link(ob)
    ob.data.materials.append(mat)
    ob.visible_shadow = False
    ob.parent = bell_pivot_ob
    return ob


# Main 16-Facet Optical Diamond Bell Body
apex_bell_ob = _make_faceted_diamond_bell("ApexDiamondBell", m_diamond_bell, n_facets=16)

# Machined Brushed-Brass Crown Cap & Filigree Arch Ribs Embracing the Diamond Bell!
c_top = sk.make_beveled_cylinder(sc, "BellCrownHub", 0.044, 0.055, (0.0, 0.0, -0.025), m_brass, 32, 0.005, 2, hero_col)
c_top.parent = bell_pivot_ob
c_col = sk.make_beveled_cylinder(sc, "BellCrownCollar", 0.092, 0.032, (0.0, 0.0, -0.066), m_brass, 36, 0.004, 2, hero_col)
c_col.parent = bell_pivot_ob

# 8 Sculpted Brushed-Brass Filigree Shoulder Ribs hugging the outer crystal bell crown
bm_fil = bmesh.new()
fil_prof = [(-0.072, 0.086), (-0.108, 0.127), (-0.175, 0.135), (-0.250, 0.160)]
for ri_k in range(8):
    a_c = ri_k * (2.0 * math.pi / 8.0)
    ca, sa = math.cos(a_c), math.sin(a_c)
    tx, ty = -sa, ca
    w_rib = 0.0065
    t_rib = 0.0075
    sec_rings = []
    for zl, rr in fil_prof:
        cx, cy = rr * ca, rr * sa
        p0 = bm_fil.verts.new((cx - w_rib * tx, cy - w_rib * ty, zl))
        p1 = bm_fil.verts.new((cx + w_rib * tx, cy + w_rib * ty, zl))
        p2 = bm_fil.verts.new((cx + t_rib * ca + w_rib * tx, cy + t_rib * sa + w_rib * ty, zl))
        p3 = bm_fil.verts.new((cx + t_rib * ca - w_rib * tx, cy + t_rib * sa - w_rib * ty, zl))
        sec_rings.append((p0, p1, p2, p3))
    for i in range(len(sec_rings) - 1):
        a0, a1 = sec_rings[i], sec_rings[i + 1]
        for j in range(4):
            jn = (j + 1) % 4
            bm_fil.faces.new((a0[j], a0[jn], a1[jn], a1[j]))
    bm_fil.faces.new(sec_rings[0][::-1])
    bm_fil.faces.new(sec_rings[-1])
bmesh.ops.recalc_face_normals(bm_fil, faces=bm_fil.faces)
bmesh.ops.bevel(bm_fil, geom=list(bm_fil.edges), offset=0.0014, segments=2, affect="EDGES", clamp_overlap=True)
me_fil = bpy.data.meshes.new("BellFiligreeRibs_M")
bm_fil.to_mesh(me_fil)
bm_fil.free()
bell_fil_ob = bpy.data.objects.new("BellFiligreeRibs", me_fil)
hero_col.objects.link(bell_fil_ob)
bell_fil_ob.data.materials.append(m_brass_iso)
bell_fil_ob.parent = bell_pivot_ob

# Lower Machined Champagne-Brass Sound-Bow Rim Ring (the gleaming strike target rim at z = -0.438!)
bm_rim = bmesh.new()
n_rseg = 48
r_angs = np.linspace(0.0, 2.0 * math.pi, n_rseg, endpoint=False)
r_in_l, r_out_l = 0.228, 0.239
z_hi_l, z_lo_l = -0.427, -0.440
rim_rings = []
for a in r_angs:
    ca, sa = math.cos(a), math.sin(a)
    rim_rings.append((
        bm_rim.verts.new((r_in_l * ca, r_in_l * sa, z_hi_l)),
        bm_rim.verts.new((r_out_l * ca, r_out_l * sa, z_hi_l)),
        bm_rim.verts.new((r_out_l * ca, r_out_l * sa, z_lo_l)),
        bm_rim.verts.new((r_in_l * ca, r_in_l * sa, z_lo_l)),
    ))
for i in range(n_rseg):
    a0, a1 = rim_rings[i], rim_rings[(i + 1) % n_rseg]
    for j in range(4):
        jn = (j + 1) % 4
        bm_rim.faces.new((a0[j], a0[jn], a1[jn], a1[j]))
bmesh.ops.recalc_face_normals(bm_rim, faces=bm_rim.faces)
bmesh.ops.bevel(bm_rim, geom=list(bm_rim.edges), offset=0.0018, segments=2, affect="EDGES", clamp_overlap=True)
me_rim = bpy.data.meshes.new("BellSoundBowRim_M")
bm_rim.to_mesh(me_rim)
bm_rim.free()
bell_rim_ob = bpy.data.objects.new("BellSoundBowRim", me_rim)
hero_col.objects.link(bell_rim_ob)
bell_rim_ob.data.materials.append(m_brass)
bell_rim_ob.parent = bell_pivot_ob

# Internal Champagne-Gold Optical Core (transparent_when_idle=True -> zero dark sticks!)
bell_core_mat, bell_core_em, bell_core_fac = _make_dynamic_emission_mat(
    "ApexBellCoreMat", sk.hex_lin("#FFD984"), strength=0.0, transparent_when_idle=True,
)
bell_core_ob = _make_faceted_diamond_core("ApexBellCore", bell_core_mat)

# Dynamic Point Light inside the Apex Diamond Bell casting golden caustics on every D#6 toll!
bell_pt_d = bpy.data.lights.new("ApexBellPt", "POINT")
bell_pt_d.color = sk.hex_lin("#FFD482")
bell_pt_d.energy = 0.5
bell_pt_d.shadow_soft_size = 0.08
if hasattr(bell_pt_d, "volume_factor"):
    bell_pt_d.volume_factor = 0.0
bell_pt_ob = bpy.data.objects.new("ApexBellPt", bell_pt_d)
bell_pt_ob.location = Vector((0.0, 0.0, -0.28))
hero_col.objects.link(bell_pt_ob)
bell_pt_ob.parent = bell_pivot_ob

# ---------------------------------------------------------------------------
# 6. Curved Semicircular Lower Resonator Amphitheater Arc + 19 Quartz Chime Bars
# ---------------------------------------------------------------------------
def _make_horizontal_arc_slab(
    name: str,
    r_in: float,
    r_out: float,
    z0: float,
    z1: float,
    half_deg: float,
    mat: bpy.types.Material,
    segs: int = 64,
    bevel_w: float = 0.006,
) -> bpy.types.Object:
    """Build a crisp beveled horizontal semicircular amphitheater arc centered at (0, ARC_CENTER_Y)."""
    angs = np.linspace(math.radians(-half_deg), math.radians(half_deg), segs + 1)
    bm = bmesh.new()
    rings = []
    for th in angs:
        sx, sy = math.sin(th), -math.cos(th)
        rings.append((
            bm.verts.new((r_in * sx, ARC_CENTER_Y + r_in * sy, z0)),
            bm.verts.new((r_out * sx, ARC_CENTER_Y + r_out * sy, z0)),
            bm.verts.new((r_out * sx, ARC_CENTER_Y + r_out * sy, z1)),
            bm.verts.new((r_in * sx, ARC_CENTER_Y + r_in * sy, z1)),
        ))
    for i in range(segs):
        a0, a1 = rings[i], rings[i + 1]
        for j in range(4):
            jn = (j + 1) % 4
            bm.faces.new((a0[j], a0[jn], a1[jn], a1[j]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel_w > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=float(bevel_w), segments=2, profile=0.58, affect="EDGES", clamp_overlap=True)
    me = bpy.data.meshes.new(name + "_M")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    hero_col.objects.link(ob)
    ob.data.materials.append(mat)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    try:
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(36.0), keep_sharp_edges=True)
    except Exception:
        pass
    ob.select_set(False)
    return ob


# Stepped Obsidian Amphitheater Base Curb & Satin Champagne-Brass Deck Plate (seated on DECK_Z=0.24!)
_make_horizontal_arc_slab("AmphitheaterObsidianCurb", 1.08, 1.39, DECK_Z, 0.40, 71.0, m_obsidian, segs=72, bevel_w=0.008)
_make_horizontal_arc_slab("AmphitheaterBrassDeck", 1.11, 1.36, 0.40, 0.425, 70.0, m_brass_iso, segs=72, bevel_w=0.004)
# Subtle recessed bronze trim band framing the Diegetic Leap Meter channel along front rim!
_make_horizontal_arc_slab("MeterChannelUpperLip", 1.385, 1.404, 0.368, 0.382, 69.0, m_brass_iso, segs=64, bevel_w=0.002)
_make_horizontal_arc_slab("MeterChannelLowerLip", 1.385, 1.404, 0.312, 0.326, 69.0, m_brass_iso, segs=64, bevel_w=0.002)

# 19 Machined Brass Ferrule Collars + 19 Beveled Lunar-Quartz Chime Bars + Transparent-When-Idle Cores!
bar_obs = []
bar_core_ems = []
bar_base_zs = []
for k in range(N_BARS):
    bx = float(BAR_X[k])
    by = float(BAR_Y[k])
    bh = float(BAR_HEIGHT[k])
    rot_z = math.radians(float(BAR_THETA_DEG[k]))

    # Machined 2-step Satin Champagne-Brass Ferrule Collar seating each quartz prism
    col_ob = sk.make_beveled_box(
        sc, f"QuartzCollar_{k:02d}", (0.094, 0.104, 0.036), (bx, by, 0.443),
        m_brass, bevel_w=0.004, segments=2, collection=hero_col,
    )
    col_ob.rotation_euler = (0.0, 0.0, rot_z)

    # Beveled Optical Lunar-Quartz Chime Bar (cathedral-organ graduated height!)
    z_mid = FERRULE_TOP_Z + 0.5 * bh
    bar_ob = sk.make_beveled_box(
        sc, f"QuartzBar_{k:02d}", (0.072, 0.082, bh), (bx, by, z_mid),
        m_quartz, bevel_w=0.007, segments=3, collection=hero_col,
    )
    bar_ob.rotation_euler = (0.0, 0.0, rot_z)
    bar_obs.append(bar_ob)
    bar_base_zs.append(z_mid)

    # Internal Optical Filament Core (100% invisible when unlit -> ZERO dark sticks!)
    fm, fem, ffac = _make_dynamic_emission_mat(
        f"QuartzCoreMat_{k:02d}", sk.hex_lin("#FFD27C"), strength=0.0, transparent_when_idle=True,
    )
    core_ob = sk.make_beveled_cylinder(
        sc, f"QuartzCore_{k:02d}", 0.011, bh * 0.74, (bx, by, z_mid),
        fm, 16, 0.002, 1, hero_col,
    )
    core_ob.visible_shadow = False
    core_ob.parent = bar_ob
    core_ob.location = Vector((0.0, 0.0, 0.0))
    bar_core_ems.append((fem, ffac))

# ---------------------------------------------------------------------------
# 7. Diegetic Leap Meter Along Front Amphitheater Rim (1 OCT -> 1.5 OCT -> 2 OCT+)
# ---------------------------------------------------------------------------
N_METER = 27  # Symmetrical m=0..26, center m=13 at theta=0 deg!
meter_ems = []
meter_d_norms = []
m_span = 66.0
m_step = (2.0 * m_span) / N_METER

for m_i in range(N_METER):
    a_mid_deg = -m_span + (m_i + 0.5) * m_step
    d_norm = abs(m_i - 13) / 13.0
    meter_d_norms.append(d_norm)

    # Build individual curved glowing brass/amber inlay tick bar in the front channel (R=1.390..1.404, z=0.330..0.364)
    a0 = math.radians(a_mid_deg - 0.39 * m_step)
    a1 = math.radians(a_mid_deg + 0.39 * m_step)
    bm = bmesh.new()
    segs_m = 4
    angs_m = np.linspace(a0, a1, segs_m + 1)
    rings_m = []
    for th in angs_m:
        sx, sy = math.sin(th), -math.cos(th)
        rings_m.append((
            bm.verts.new((1.388 * sx, ARC_CENTER_Y + 1.388 * sy, 0.331)),
            bm.verts.new((1.403 * sx, ARC_CENTER_Y + 1.403 * sy, 0.331)),
            bm.verts.new((1.403 * sx, ARC_CENTER_Y + 1.403 * sy, 0.363)),
            bm.verts.new((1.388 * sx, ARC_CENTER_Y + 1.388 * sy, 0.363)),
        ))
    for i in range(segs_m):
        r0, r1 = rings_m[i], rings_m[i + 1]
        for j in range(4):
            jn = (j + 1) % 4
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    bm.faces.new(rings_m[0][::-1])
    bm.faces.new(rings_m[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me_m = bpy.data.meshes.new(f"MeterSeg_{m_i:02d}_M")
    bm.to_mesh(me_m)
    bm.free()
    ob_m = bpy.data.objects.new(f"MeterSeg_{m_i:02d}", me_m)
    hero_col.objects.link(ob_m)

    # Color shifts subtly outward: 1 OCT pale lunar champagne -> 1.5 OCT warm gold -> 2 OCT+ rich amber!
    seg_hex = "#FFE4AA" if d_norm < 0.38 else ("#FFCA6E" if d_norm < 0.72 else "#FFA948")
    mm_mat, mm_em, _ = _make_dynamic_emission_mat(f"MeterMat_{m_i:02d}", sk.hex_lin(seg_hex), strength=0.05, transparent_when_idle=False)
    ob_m.data.materials.append(mm_mat)
    meter_ems.append(mm_em)

# Raised Machined Brass Interval Graduation Lugs marking 1 OCT (+-22 deg), 1.5 OCT (+-44 deg), 2 OCT (+-66 deg)!
for deg_mark in (-66.0, -44.0, -22.0, 0.0, 22.0, 44.0, 66.0):
    th = math.radians(deg_mark)
    lx = 1.406 * math.sin(th)
    ly = ARC_CENTER_Y - 1.406 * math.cos(th)
    lug_h = 0.088 if abs(deg_mark) in (0.0, 66.0) else 0.074
    lug = sk.make_beveled_box(
        sc, f"MeterLug_{deg_mark:+.0f}", (0.018, 0.024, lug_h), (lx, ly, 0.348),
        m_brass, bevel_w=0.0025, segments=2, collection=hero_col,
    )
    lug.rotation_euler = (0.0, 0.0, th)

# ---------------------------------------------------------------------------
# 8. Turned 18k Brushed-Gold Striker Orb (Subdivided Icosphere — ZERO Polar Pinch!)
# ---------------------------------------------------------------------------
orb_root = bpy.data.objects.new("StrikerOrb_Root", None)
hero_col.objects.link(orb_root)

bm_orb = bmesh.new()
bmesh.ops.create_icosphere(bm_orb, subdivisions=4, radius=ORB_RADIUS)
me_orb = bpy.data.meshes.new("StrikerOrb_Body_M")
bm_orb.to_mesh(me_orb)
bm_orb.free()
me_orb.polygons.foreach_set("use_smooth", [True] * len(me_orb.polygons))
orb_body = bpy.data.objects.new("StrikerOrb_Body", me_orb)
hero_col.objects.link(orb_body)
orb_body.data.materials.append(m_orb_gold)
orb_body.parent = orb_root

# Recessed glowing amber meridian ring encircling the gold orb
orb_ring = sk.make_beveled_cylinder(
    sc, "StrikerOrb_Meridian", ORB_RADIUS * 1.032, ORB_RADIUS * 0.16,
    (0.0, 0.0, 0.0), m_orb_meridian, 44, 0.0015, 1, hero_col,
)
orb_ring.parent = orb_root
orb_ring.rotation_euler = (math.radians(20.0), math.radians(-14.0), 0.0)

# Dynamic Point Light carried by Striker Orb (illuminates struck quartz keys & obsidian plinth!)
orb_pt_d = bpy.data.lights.new("StrikerOrbPt", "POINT")
orb_pt_d.color = sk.hex_lin("#FFD074")
orb_pt_d.energy = 6.5
orb_pt_d.shadow_soft_size = 0.05
if hasattr(orb_pt_d, "volume_factor"):
    orb_pt_d.volume_factor = 0.0
orb_pt_ob = bpy.data.objects.new("StrikerOrbPt", orb_pt_d)
hero_col.objects.link(orb_pt_ob)
orb_pt_ob.parent = orb_root

# ---------------------------------------------------------------------------
# 9. Refined Fading Golden Parabolic Energy Filament Arcs (Geometry Nodes CurveToMesh)
# ---------------------------------------------------------------------------
trail_mat = bpy.data.materials.new("ParabolicGoldenFilament")
trail_mat.use_nodes = True
tn, tl = trail_mat.node_tree.nodes, trail_mat.node_tree.links
tn.clear()
t_out = tn.new("ShaderNodeOutputMaterial")
t_tr = tn.new("ShaderNodeBsdfTransparent")
t_tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
t_em = tn.new("ShaderNodeEmission")
t_acol = tn.new("ShaderNodeAttribute"); t_acol.attribute_name = "pcol"
t_aglo = tn.new("ShaderNodeAttribute"); t_aglo.attribute_name = "pglo"
tl.new(t_acol.outputs["Color"], t_em.inputs["Color"])

t_mul = tn.new("ShaderNodeMath")
t_mul.operation = "MULTIPLY"
t_mul.inputs[1].default_value = 3.2
tl.new(t_aglo.outputs["Fac"], t_mul.inputs[0])
tl.new(t_mul.outputs["Value"], t_em.inputs["Strength"])

t_fac = tn.new("ShaderNodeMapRange")
t_fac.clamp = True
t_fac.inputs["From Min"].default_value = 0.0
t_fac.inputs["From Max"].default_value = 0.65
t_fac.inputs["To Min"].default_value = 0.0
t_fac.inputs["To Max"].default_value = 0.92
tl.new(t_aglo.outputs["Fac"], t_fac.inputs["Value"])

t_mix = tn.new("ShaderNodeMixShader")
tl.new(t_fac.outputs["Result"], t_mix.inputs["Fac"])
tl.new(t_tr.outputs["BSDF"], t_mix.inputs[1])
tl.new(t_em.outputs["Emission"], t_mix.inputs[2])
tl.new(t_mix.outputs["Shader"], t_out.inputs["Surface"])

trail_mesh = bpy.data.meshes.new("RicochetTrails_M")
trail_ob = bpy.data.objects.new("RicochetTrails", trail_mesh)
trail_ob.visible_shadow = False  # Hairline optical filaments never cast harsh dark shadows!
hero_col.objects.link(trail_ob)

tr_mod = trail_ob.modifiers.new("TrailGN", "NODES")
tr_ng = bpy.data.node_groups.new("Trail_GN", "GeometryNodeTree")
tr_ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
tr_ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
gn, gl = tr_ng.nodes, tr_ng.links
gi, go = gn.new("NodeGroupInput"), gn.new("NodeGroupOutput")
m2c = gn.new("GeometryNodeMeshToCurve")
c_prof = gn.new("GeometryNodeCurvePrimitiveCircle")
c_prof.inputs["Resolution"].default_value = 8
c_prof.inputs["Radius"].default_value = 0.0036
c2m = gn.new("GeometryNodeCurveToMesh"); c2m.inputs["Fill Caps"].default_value = True
sm = gn.new("GeometryNodeSetMaterial"); sm.inputs["Material"].default_value = trail_mat
gl.new(gi.outputs["Geometry"], m2c.inputs["Mesh"])
gl.new(m2c.outputs["Curve"], c2m.inputs["Curve"])
gl.new(c_prof.outputs["Curve"], c2m.inputs["Profile Curve"])
gl.new(c2m.outputs["Mesh"], sm.inputs["Geometry"])
gl.new(sm.outputs["Geometry"], go.inputs["Geometry"])
tr_mod.node_group = tr_ng

# ---------------------------------------------------------------------------
# 10. Observatory Studio Lighting Rig (Clean Volumetric Shaft, ZERO Speckled Dust!)
# ---------------------------------------------------------------------------
if MODE == "stills":
    sk.add_volume_domain(
        sc, center=(0.0, 0.15, 1.90), scale=(5.2, 4.6, 5.2),
        density=0.0068, anisotropy=0.76, color=(0.84, 0.91, 1.0),
    )

key_ob = sk.add_softbox_light(
    sc, "MoonlightKey", (-3.2, -3.0, 5.6), (0.0, 0.0, 1.85),
    energy=450, size_x=1.25, size_y=3.4, color=sk.hex_lin("#C4DCFF"),
    spread_deg=44, gradient="QUADRATIC_SPHERE", visible_glossy=True, volume_factor=1.0,
)
key_em = next(n for n in key_ob.data.node_tree.nodes if n.type == "EMISSION")

# Sculpted heavenly moonlight beam crowning the suspended Apex Diamond Bell!
apex_spot_ob = sk.add_spot_light(
    sc, "ApexCrownSpot", (0.0, -1.65, 5.5), (0.0, 0.0, 2.68),
    energy=320, color=sk.hex_lin("#E8F2FF"), spot_deg=26.0, spot_blend=0.55,
    radius=0.14, volume_factor=1.0,
)

rim_warm_ob = sk.add_softbox_light(
    sc, "ChampagneRim", (3.6, 1.6, 2.9), (0.0, 0.0, 1.78),
    energy=270, size_x=0.46, size_y=4.0, color=sk.hex_lin("#FFD69B"),
    spread_deg=48, gradient="LINEAR", visible_glossy=True, volume_factor=0.0,
    receiver_collection=hero_col,
)
rim_cool_ob = sk.add_softbox_light(
    sc, "SapphireRim", (-3.6, 1.8, 2.7), (0.0, 0.0, 1.72),
    energy=205, size_x=0.42, size_y=3.8, color=sk.hex_lin("#8CB8FF"),
    spread_deg=46, gradient="LINEAR", visible_glossy=True, volume_factor=0.0,
    receiver_collection=hero_col,
)
# Top grazing softbox lighting the perpendicular fluted basalt colonnade!
sk.add_softbox_light(
    sc, "ColonnadeGraze", (0.0, 2.4, 6.2), (0.0, 4.2, 2.1),
    energy=185, size_x=5.2, size_y=0.58, color=sk.hex_lin("#7EA6DC"),
    spread_deg=38, gradient="NONE", visible_glossy=False, volume_factor=0.0,
    receiver_collection=wall_col,
)
sk.add_negative_fill(sc, "NegFrontRight", (2.8, -2.8, 1.7), (0.0, 0.0, 1.6), 3.0, 3.4)

# ---------------------------------------------------------------------------
# 11. 3-Act MoCo Cinema Camera Rig (Iconic Vertical Cathedral Framing!)
# ---------------------------------------------------------------------------
cam_rig = sk.CameraRig(
    sc, loc=(1.25, -7.20, 2.05), target=(0.0, -0.05, 1.85),
    lens=64.0, shift_y=0.025, fstop=2.8, blades=9,
)


def _eval_camera(t: float):
    """Smooth piecewise-Hermite 3-Act MoCo cinema camera choreography.

    Keeps BOTH the suspended Apex Diamond Bell (z=2.68m) AND the curved lower quartz
    resonator arc (z=0.55..1.16m) framed with luxury architectural headroom on every frame!
    """
    keys = [
        (0.0,               ( 1.25, -7.20, 2.05), (0.00, -0.05, 1.85), 64.0, 2.8),  # Intro: Poised right-3/4 vertical dialogue!
        (T_ACT1_THEME,      ( 0.95, -7.65, 1.98), (0.00, -0.05, 1.80), 62.0, 3.0),  # Act I: Main theme enters!
        (T_ACT1_CADENCE,    (-1.15, -7.85, 2.06), (0.00, -0.05, 1.80), 60.0, 3.0),  # Act I Cadence: Silky left observatory orbit!
        (T_ACT2_DEEP2OCT,   (-1.62, -8.55, 2.22), (0.00, -0.05, 1.78), 56.0, 3.2),  # Act II: Wide pullback unveiling 2.6-OCT wings!
        (T_ACT3_TRILL,      ( 1.52, -8.45, 2.26), (0.00, -0.05, 1.84), 56.0, 3.2),  # Act III: Dramatic right hero crane for Bell Trill!
        (T_FINAL_HIT - 0.5, ( 0.14, -8.85, 2.08), (0.00, -0.05, 1.82), 56.0, 3.5),  # Finale: Majestic dead-center cathedral crown!
        (DUR,               ( 0.04, -9.00, 2.06), (0.00, -0.05, 1.82), 56.0, 3.6),  # Poised final crystal decay hold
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
# 12. Parabolic Filament Evaluator (Matches sim.py Kinematics Exactly!)
# ---------------------------------------------------------------------------
def _parabolic_arc_pt(p0: np.ndarray, p1: np.ndarray, is_apex0: int, is_apex1: int, u: float):
    x = float(p0[0] + (p1[0] - p0[0]) * u)
    y = float(p0[1] + (p1[1] - p0[1]) * u)
    dz = float(p1[2] - p0[2])
    dxy = math.hypot(float(p1[0] - p0[0]), float(p1[1] - p0[1]))
    if is_apex0 == 1 and is_apex1 == 1:
        z = float(p0[2]) + dz * u - 4.0 * 0.24 * u * (1.0 - u)
        y -= 0.04 * math.sin(math.pi * u)
    elif is_apex0 == 0 and is_apex1 == 0:
        hop = 0.22 + 0.16 * min(1.0, dxy / 0.8)
        z = float(p0[2]) + dz * u + 4.0 * hop * u * (1.0 - u)
    else:
        h_arc = min(0.24, 0.17 * abs(dz))
        bow_sign = 1.0 if is_apex1 == 1 else -1.0
        z = float(p0[2]) + dz * u + 4.0 * h_arc * u * (1.0 - u)
        y += -0.055 * bow_sign * math.sin(math.pi * u)
    return (x, y, z)


# ---------------------------------------------------------------------------
# 13. Frame Updater & Render Loop
# ---------------------------------------------------------------------------
COL_COOL_KEY = np.array(sk.hex_lin("#C4DCFF"), dtype=np.float64)
COL_WARM_KEY = np.array(sk.hex_lin("#FFE2B4"), dtype=np.float64)
COL_BAR_COOL = np.array(sk.hex_lin("#9ECBFF"), dtype=np.float32)
COL_BAR_GOLD = np.array(sk.hex_lin("#FFD178"), dtype=np.float32)
COL_TRAIL_HOT = np.array(sk.hex_lin("#FFE29E"), dtype=np.float32)
COL_TRAIL_FADE = np.array(sk.hex_lin("#FFAC4E"), dtype=np.float32)


def update_frame(fr: int):
    t = fr / float(FPS)
    esc = float(ESCALATION[fr])
    bg = float(BELL_GLOW[fr])
    lm = float(LEAP_METER[fr])
    tr_e = float(TRILL_ENERGY[fr])

    # 1) Camera pose & DOF
    cloc, tloc, lens, fstop = _eval_camera(t)
    cam_rig.cam.location = Vector(cloc)
    cam_rig.target.location = Vector(tloc)
    cam_rig.cam.data.lens = float(lens)
    cam_rig.cam.data.dof.aperture_fstop = float(fstop)

    # 2) Subtle 3-Act lighting warmth shift (moonlit sapphire -> incandescent champagne-gold climax!)
    kcol = COL_COOL_KEY * (1.0 - 0.50 * esc) + COL_WARM_KEY * (0.50 * esc)
    key_em.inputs["Color"].default_value = (float(kcol[0]), float(kcol[1]), float(kcol[2]), 1.0)
    rim_warm_ob.data.energy = 240.0 + 185.0 * esc
    apex_spot_ob.data.energy = 300.0 + 160.0 * min(1.0, bg)

    # 3) Suspended Apex Diamond Bell: damped pendulum swing + transparent-when-idle golden optical core!
    bell_pivot_ob.rotation_euler = (float(BELL_SWING_X[fr]), float(BELL_SWING_Y[fr]), 0.0)
    bell_core_em.inputs["Strength"].default_value = 4.6 * bg + 1.2 * tr_e
    if bell_core_fac is not None:
        bell_core_fac.default_value = float(min(1.0, bg * 1.45 + 0.35 * tr_e))
    bell_pt_d.energy = 0.4 + 24.0 * bg + 6.0 * tr_e

    # 4) 19 Beveled Lunar-Quartz Chime Bars: vertical spring recoil + internal optical bloom!
    for k in range(N_BARS):
        ht = bar_hit_t[k]
        if len(ht):
            idx = int(np.searchsorted(ht, t, side="right")) - 1
            if idx >= 0:
                age = float(t - ht[idx])
                vel = float(bar_hit_v[k][idx])
            else:
                age, vel = 99.0, 0.0
        else:
            age, vel = 99.0, 0.0

        fl = vel * math.exp(-age / 0.62) if age < 4.5 else 0.0
        recoil = (-0.011 * vel * math.exp(-age / 0.16) * math.cos(age * 34.0)) if age < 1.2 else 0.0
        bar_obs[k].location.z = bar_base_zs[k] + recoil

        # Transparent when idle -> molten gold strike -> cooling lunar-sapphire crystal decay!
        p_col = COL_BAR_COOL * (1.0 - min(1.0, fl * 1.15)) + COL_BAR_GOLD * min(1.0, fl * 1.15)
        b_em, b_fac = bar_core_ems[k]
        b_em.inputs["Color"].default_value = (float(p_col[0]), float(p_col[1]), float(p_col[2]), 1.0)
        b_em.inputs["Strength"].default_value = 3.4 * fl
        if b_fac is not None:
            b_fac.default_value = float(min(1.0, fl * 1.55))

    # 5) Diegetic 27-Segment Engraved Leap Meter illuminating progressively outward from center!
    for m_i in range(N_METER):
        dn = meter_d_norms[m_i]
        # Smooth feathered front edge expanding outward from center (1 OCT -> 1.5 OCT -> 2 OCT+)
        lit = float(np.clip((lm - dn + 0.06) / 0.10, 0.0, 1.0))
        pulse = 1.0 + 0.25 * min(1.0, bg) + 0.20 * tr_e
        meter_ems[m_i].inputs["Strength"].default_value = 0.05 + (1.85 + 1.15 * dn) * lit * pulse

    # 6) Turned 18k Brushed-Gold Striker Orb position, ballistic spin & dynamic glow
    opos = ORB_POS[fr]
    orb_root.location = Vector((float(opos[0]), float(opos[1]), float(opos[2])))
    vel_v = ORB_VEL_VEC[fr]
    spd = float(np.linalg.norm(vel_v))
    orb_root.rotation_euler = (
        float(vel_v[1]) * 0.12 + t * 0.9,
        float(-vel_v[0]) * 0.14 + t * 1.4,
        t * 0.7,
    )
    orb_pt_d.energy = 6.2 + 3.2 * min(1.0, spd / 8.0) + 3.0 * min(1.0, bg)

    # 7) Fading Parabolic Golden Energy Filament Arcs (last 5 completed flights + active flight!)
    verts, edges, v_cols, v_glos = [], [], [], []
    act_seg = int(ORB_ACTIVE_SEG[fr])
    seg_u = float(ORB_SEG_U[fr])
    TRAIL_DECAY_S = 0.62 if esc < 0.75 else 0.78  # Slightly richer butterfly fan during Act III climax!
    N_SUB = 18

    def _append_curve(pts_list, g_vals):
        if len(pts_list) < 2:
            return
        vi0 = len(verts)
        for pt, gv in zip(pts_list, g_vals):
            gv_c = float(np.clip(gv, 0.0, 1.0))
            col = COL_TRAIL_FADE * (1.0 - gv_c) + COL_TRAIL_HOT * gv_c
            verts.append(pt)
            v_cols.append(col)
            v_glos.append(gv_c)
        for j in range(len(pts_list) - 1):
            edges.append((vi0 + j, vi0 + j + 1))

    if act_seg < 0:
        # Frame 0..5 entry plunge arc onto D#5!
        n_p = max(2, int(round(N_SUB * max(0.08, seg_u))))
        us = np.linspace(0.0, max(0.02, seg_u), n_p)
        pts = [
            (
                float(ENTRY_P0[0] + (EV_POS[0, 0] - ENTRY_P0[0]) * u),
                float(ENTRY_P0[1] + (EV_POS[0, 1] - ENTRY_P0[1]) * u),
                float(ENTRY_P0[2] + (EV_POS[0, 2] - ENTRY_P0[2]) * u + 0.16 * u * (1.0 - u)),
            )
            for u in us
        ]
        gs = [0.55 * (u / max(seg_u, 1e-3)) ** 1.4 for u in us]
        _append_curve(pts, gs)
    else:
        # Completed recent arcs (up to 6 back) fading smoothly with age!
        first_k = max(0, act_seg - 6)
        last_completed = min(len(EV_T) - 2, act_seg - 1)
        for k in range(first_k, last_completed + 1):
            age_end = t - float(EV_T[k + 1])
            if age_end > TRAIL_DECAY_S * 2.4:
                continue
            base_fade = math.exp(-max(0.0, age_end) / TRAIL_DECAY_S)
            if base_fade < 0.03:
                continue
            p0, p1 = EV_POS[k], EV_POS[k + 1]
            a0, a1 = int(EV_IS_APEX[k]), int(EV_IS_APEX[k + 1])
            us = np.linspace(0.0, 1.0, N_SUB + 1)
            pts = [_parabolic_arc_pt(p0, p1, a0, a1, float(u)) for u in us]
            # Taper brightness delicately at launch/impact endpoints for jewel-like elegance
            gs = [base_fade * 0.72 * (0.28 + 0.72 * math.sin(math.pi * float(u)) ** 0.55) for u in us]
            _append_curve(pts, gs)

        # Active live arc currently being traced up to the Golden Striker Orb!
        if act_seg <= len(EV_T) - 2 and seg_u > 0.02:
            p0, p1 = EV_POS[act_seg], EV_POS[act_seg + 1]
            a0, a1 = int(EV_IS_APEX[act_seg]), int(EV_IS_APEX[act_seg + 1])
            n_p = max(2, int(round(N_SUB * seg_u)) + 1)
            us = np.linspace(0.0, seg_u, n_p)
            pts = [_parabolic_arc_pt(p0, p1, a0, a1, float(u)) for u in us]
            gs = [0.25 + 0.75 * ((float(u) / max(seg_u, 1e-4)) ** 1.3) for u in us]
            _append_curve(pts, gs)

    # Guarantee non-empty degenerate safety segment during late post-finale fade if all trails expired
    if len(verts) < 2:
        verts = [(0.0, 0.0, 2.02), (0.0, 0.0, 2.021)]
        edges = [(0, 1)]
        v_cols = [COL_TRAIL_FADE, COL_TRAIL_FADE]
        v_glos = [0.0, 0.0]

    trail_mesh.clear_geometry()
    trail_mesh.from_pydata(verts, edges, [])
    trail_mesh.attributes.new("pglo", "FLOAT", "POINT").data.foreach_set("value", np.array(v_glos, np.float32))
    rgba_t = np.ones((len(v_cols), 4), np.float32)
    rgba_t[:, :3] = np.array(v_cols, np.float32)
    trail_mesh.attributes.new("pcol", "FLOAT_COLOR", "POINT").data.foreach_set("color", rgba_t.ravel())
    trail_mesh.update()


def parse_frames(spec: str) -> list[int]:
    if spec == "auto":
        if MODE == "stills":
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
    f"[campanella_v2/scene] mode={MODE} spp={SPP_ARG} scale={SCALE_ARG}% "
    f"rendering {len(frames_to_render)} frames...",
    flush=True,
)

for idx, fr in enumerate(frames_to_render):
    out_png = os.path.join(
        OUT_DIR,
        f"still_{idx + 1:02d}_f{fr:04d}.png" if MODE == "stills" else f"f_{fr:04d}.png",
    )
    if os.path.exists(out_png) and os.path.getsize(out_png) > 0:
        print(f"skip existing {os.path.basename(out_png)}", flush=True)
        continue
    update_frame(fr)
    sc.render.filepath = out_png
    bpy.ops.render.render(write_still=True)
    print(f"rendered {os.path.basename(out_png)} (t={fr / FPS:.2f}s)", flush=True)
