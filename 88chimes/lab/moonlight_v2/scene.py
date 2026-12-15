"""Blender 4.5.5 LTS Cycles OptiX + OIDN GPU scene for `moonlight_v2`
("The Lunar Chime Observatory" — Beethoven Moonlight Sonata Mvt. 1, mm. 1–15, 42.5s @ 60fps).

    blender.exe -b --factory-startup --python-exit-code 1 -P scene.py -- <sim.npz> <out_dir> <mode> [frames] [spp] [scale]

Modes:
    stills — renders 6 key narrative story-beat stills (1440x2560, 128 spp, OIDN GPU, MB off)
    rough  — fast motion preview (34% res, 16 spp, 30 fps)
    final  — museum-grade 60fps frames (1440x2560, 96 spp, OIDN GPU, AgX, Bloom glare)

Architecture (Zero Floating Primitives — 3-Voice Vertical Concert Automaton):
    - Stepped honed-obsidian plinth + satin champagne-brass reveal + fluted basalt gallery colonnade
    - Tier 1 (Bass):   10 antique-bronze bass resonators in brass collars + curved brass rail & striker
    - Tier 2 (Harp):   Oiled-walnut & champagne-brass twin columns + curved soundbox + 14 beveled
                       Lunar-Quartz anchor prisms + 14 physically vibrating strings + knurled tuning pegs
                       + glowing crystal Moon-Pearl orb
    - Tier 3 (Melody): Diegetic mechanical Lunar Brass Crescent Lock (closes shut at Bar 5 beat 4!)
                       + arched champagne-brass celestial gantry + 8 frosted Lunar-Quartz melody chimes
                       + molten-gold Melody Orb awakening on the haunting G#4 entrance!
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

BASS_X = d["bass_x"]
BASS_T = d["bass_t"]
BASS_IDX = d["bass_idx"]
BASS_VEL = d["bass_vel"]
N_BASS = len(BASS_X)

HARP_X = d["harp_x"]
TRIP_T = d["trip_t"]
TRIP_IDX = d["trip_idx"]
TRIP_VEL = d["trip_vel"]
N_HARP = len(HARP_X)

MEL_X = d["mel_x"]
MEL_T = d["mel_t"]
MEL_IDX = d["mel_idx"]
MEL_VEL = d["mel_vel"]
N_MEL = len(MEL_X)

PEARL_POS = d["pearl_pos"]
MEL_ORB_POS = d["mel_orb_pos"]
MEL_ORB_VIS = d["mel_orb_vis"]
LOCK_ANGLE = d["lock_angle_deg"]
LOCK_FLASH = d["lock_flash"]
WARMTH = d["warmth"]

T_AWAKEN = float(d["t_awaken"])
T_EMAJOR = float(d["t_emajor"])
T_EMINOR = float(d["t_eminor"])
T_CLIMAX = float(d["t_climax"])
T_BMAJOR = float(d["t_bmajor"])
T_RESOLVE = float(d["t_resolve"])
HARP_PITCHES = d["harp_pitches"]

# Pre-index hit timestamps per element (include final B-major resolving chord on B3/D#4/F#4!)
bass_hits = [BASS_T[BASS_IDX == k] for k in range(N_BASS)]
harp_hits = []
for k in range(N_HARP):
    arr = TRIP_T[TRIP_IDX == k]
    if int(HARP_PITCHES[k]) in (59, 63, 66):
        arr = np.append(arr, T_RESOLVE)
    harp_hits.append(arr)
mel_hits = [MEL_T[MEL_IDX == k] for k in range(N_MEL)]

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
    motion_blur=False,
    transmission_bounces=5 if MODE == "rough" else 6,
    max_bounces=5 if MODE == "rough" else 6,
)
if MODE == "final":
    sc.cycles.diffuse_bounces = 2
    sc.cycles.adaptive_threshold = 0.020
    sc.cycles.sample_clamp_indirect = 6.0
sk.setup_color(sc, look="AgX - Medium High Contrast", exposure=-0.10)
sk.setup_compositor(
    sc,
    glare_type="BLOOM",
    threshold=1.65,
    smoothness=0.26,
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
    hdri_strength=0.18,
    hdri_rot_deg=25.0,
    cam_bg_bottom=(0.0014, 0.0020, 0.0044),
    cam_bg_top=(0.0055, 0.0095, 0.022),
    vignette_min=0.35,
)

# ---------------------------------------------------------------------------
# 2. Museum-Grade Materials (Nocturne Observatory Palette)
# ---------------------------------------------------------------------------
m_obsidian = sk.mat_obsidian("ObsObsidian", "#0F1218", r_min=0.07, r_max=0.15, coat=0.25)
m_slate = sk.mat_cleft_slate("ObsBackdropSlate")
m_walnut = sk.mat_oiled_walnut("ObsOiledWalnut", scale=0.85)
m_brass = sk.mat_brushed_metal(
    "ObsChampagneBrass",
    fresnel_type="F82",
    base_rgb=sk.hex_lin("#DFBC72"),
    edge_rgb=sk.hex_lin("#F5E2B8"),
    r_min=0.16,
    r_max=0.24,
    edge_polish_r=0.055,
    anisotropy=0.76,
    radial_tangent=True,
)
m_bronze = sk.mat_brushed_metal(
    "ObsAntiqueBronze",
    fresnel_type="F82",
    base_rgb=sk.hex_lin("#9B7248"),
    edge_rgb=sk.hex_lin("#D8B484"),
    r_min=0.19,
    r_max=0.29,
    edge_polish_r=0.08,
    anisotropy=0.72,
    radial_tangent=True,
)
m_crystal = sk.mat_optical_crystal(
    "ObsLunarQuartz",
    vol_rgb=sk.hex_lin("#B8D4F0"),
    vol_density=2.1,
    ior=1.544,
    r_top=0.028,
    r_bot=0.20,
    thin_film_nm=340.0,
    thin_film_ior=1.38,
    frost_z_grad=True,
)
m_spire_crystal = sk.mat_optical_crystal(
    "ObsSpireSelenite",
    vol_rgb=sk.hex_lin("#CCE0F5"),
    vol_density=1.7,
    ior=1.544,
    r_top=0.09,
    r_bot=0.24,
    thin_film_nm=360.0,
    thin_film_ior=1.38,
    frosted_bump=0.025,
    frost_z_grad=True,
    sss_weight=0.22,
    sss_scale=0.018,
    sss_radius=(0.88, 0.92, 1.0),
)
m_orb_glass = sk.mat_optical_crystal(
    "PearlGlassShell",
    vol_rgb=(0.90, 0.95, 1.0),
    vol_density=0.5,
    ior=1.54,
    r_top=0.012,
    r_bot=0.02,
    thin_film_nm=290.0,
    frost_z_grad=False,
)
m_pearl_metal = sk.mat_brushed_metal(
    "MoonPearlPlatinum",
    fresnel_type="F82",
    base_rgb=sk.hex_lin("#D8E4F2"),
    edge_rgb=(0.94, 0.97, 1.0),
    r_min=0.06,
    r_max=0.11,
    edge_polish_r=0.03,
    anisotropy=0.0,
    bump_strength=0.006,
)
m_mel_gold = sk.mat_brushed_metal(
    "MelSphereGold18k",
    fresnel_type="F82",
    base_rgb=sk.hex_lin("#ECC268"),
    edge_rgb=sk.hex_lin("#FFF0C8"),
    r_min=0.07,
    r_max=0.12,
    edge_polish_r=0.03,
    anisotropy=0.0,
    bump_strength=0.006,
)
m_pearl_core = sk.mat_emissive_filament("PearlCore", sk.hex_lin("#A6D0FF"), strength=2.6)
m_mel_core = sk.mat_emissive_filament("MelGoldCore", sk.hex_lin("#FFCA68"), strength=3.2)


def _make_dynamic_emission_mat(name: str, rgb: tuple[float, float, float], strength: float = 0.0, transparent_when_idle: bool = True):
    """Emission core that becomes 100% invisible/transparent when idle (zero dark sticks in clear crystal!)."""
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
# 3. Architectural Set: Fading Obsidian Mirror Floor, Stepped Plinth & Fluted Colonnade
# ---------------------------------------------------------------------------
sk.make_fading_floor(sc, m_obsidian, size=48.0, z=0.0, fade_in=3.8, fade_out=12.5)
sk.make_stepped_plinth(sc, m_obsidian, m_brass, width=2.55, depth=1.55, collection=hero_col)
sk.make_fluted_backdrop(sc, m_slate, center=(0.0, 3.8, 2.6), rot_z_deg=0.0, n_ribs=32, rib_w=0.24, height=8.2, collection=wall_col)

# ---------------------------------------------------------------------------
# 4. Sculpted Observatory Hardware: Twin Columns, Arched Harp Bridges & Celestial Gantry
# ---------------------------------------------------------------------------
DECK_Z = 0.24


def lower_bridge_z(x: float) -> float:
    return 0.80 + 0.045 * math.cos(x * 1.9)


def upper_bridge_z(x: float) -> float:
    # Graceful classical concert harp S-neck (higher on left bass, sweeping gracefully right!)
    return 1.94 - 0.14 * (x / 0.95) + 0.075 * math.cos(x * 2.0)


def gantry_z(x: float) -> float:
    # Soaring celestial arch crowning the upper soprano melody chimes (clear headroom above Lunar Lock!)
    return 3.36 - 0.17 * (x / 0.88) ** 2


# Twin fluted walnut & champagne-brass architectural side columns anchoring ALL 3 tiers!
for side_name, sx in (("Left", -1.06), ("Right", 1.06)):
    # Molded obsidian-and-brass plinth foot
    sk.make_beveled_cylinder(sc, f"ColBase_{side_name}", 0.115, 0.055, (sx, 0.0, DECK_Z + 0.028), m_brass, 36, 0.006, 2, hero_col)
    sk.make_beveled_cylinder(sc, f"ColShaft_{side_name}", 0.072, 2.89, (sx, 0.0, DECK_Z + 0.055 + 1.445), m_walnut, 32, 0.006, 2, hero_col)
    # Decorative satin brass structural collar rings at each tier transition!
    for rz in (0.78, 1.92, 3.16):
        sk.make_beveled_cylinder(sc, f"ColRing_{side_name}_{rz:.2f}", 0.092, 0.036, (sx, 0.0, rz), m_brass, 36, 0.005, 2, hero_col)
    # Turned finial cap atop column
    sk.make_beveled_cylinder(sc, f"ColCap_{side_name}", 0.105, 0.048, (sx, 0.0, 3.22), m_brass, 36, 0.007, 2, hero_col)


def _make_curved_beam(name: str, x0: float, x1: float, z_fn, rx: float, rz: float, mat: bpy.types.Material, y0: float = 0.0, segs_x: int = 44):
    """Build a sculpted smooth rectangular-beveled or oval curved architectural beam."""
    xs = np.linspace(x0, x1, segs_x)
    segs_t = 20
    thetas = np.linspace(0, 2 * math.pi, segs_t, endpoint=False)
    verts, faces = [], []
    for x in xs:
        zc = z_fn(float(x))
        for th in thetas:
            verts.append((float(x), y0 + rx * math.sin(th), zc + rz * math.cos(th)))
    for i in range(len(xs) - 1):
        r0, r1 = i * segs_t, (i + 1) * segs_t
        for j in range(segs_t):
            jn = (j + 1) % segs_t
            faces.append((r0 + j, r0 + jn, r1 + jn, r1 + j))
    me = bpy.data.meshes.new(name + "_M")
    me.from_pydata(verts, [], faces)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.update()
    ob = bpy.data.objects.new(name, me)
    hero_col.objects.link(ob)
    ob.data.materials.append(mat)
    return ob


# Lower oiled-walnut soundbox rail + brass trim lip
_make_curved_beam("HarpSoundbox", -1.04, 1.04, lower_bridge_z, rx=0.068, rz=0.048, mat=m_walnut)
_make_curved_beam("HarpSoundboxTrim", -1.04, 1.04, lambda x: lower_bridge_z(x) + 0.046, rx=0.072, rz=0.011, mat=m_brass)
# Upper brushed champagne-brass S-arched concert harp neck
_make_curved_beam("HarpNeck", -1.04, 1.04, upper_bridge_z, rx=0.044, rz=0.040, mat=m_brass)
# Soaring upper Celestial Gantry Arch holding the 8 soprano melody chimes
_make_curved_beam("CelestialArch", -1.04, 1.04, gantry_z, rx=0.036, rz=0.032, mat=m_brass)

# ---------------------------------------------------------------------------
# 5. TIER 1: Lower Bass Resonator Arc (10 Antique-Bronze Pillars + Glow Rings + Rail)
# ---------------------------------------------------------------------------
bass_fil_ems = []
bass_obs = []
bass_base_zs = []
bass_top_pts = []
for k in range(N_BASS):
    bx = float(BASS_X[k])
    # Gentle forward arc across the front deck
    by = -0.34 + 0.14 * (bx / 0.80) ** 2
    # Taller on low left bass (F#1), graduated down toward G2!
    bh = 0.44 - 0.14 * (k / max(1, N_BASS - 1))
    sk.make_beveled_cylinder(sc, f"BassCollar_{k}", 0.056, 0.022, (bx, by, DECK_Z + 0.011), m_brass, 32, 0.003, 2, hero_col)
    res_ob = sk.make_beveled_cylinder(sc, f"BassRes_{k}", 0.040, bh, (bx, by, DECK_Z + 0.022 + 0.5 * bh), m_bronze, 32, 0.005, 2, hero_col)
    bass_obs.append(res_ob)
    bass_base_zs.append(DECK_Z + 0.022 + 0.5 * bh)
    bass_top_pts.append((bx, by, DECK_Z + 0.022 + bh + 0.046))

    # Glowing amber ring collar at top crown of each bass resonator
    fm, fem, _ = _make_dynamic_emission_mat(f"BassRingMat_{k}", sk.hex_lin("#FFB85C"), 0.06, transparent_when_idle=False)
    sk.make_beveled_cylinder(sc, f"BassRing_{k}", 0.043, 0.014, (bx, by, DECK_Z + 0.022 + bh - 0.022), fm, 28, 0.002, 1, hero_col)
    bass_fil_ems.append(fem)

# ---------------------------------------------------------------------------
# 6. TIER 2: 14 Beveled Lunar-Quartz Anchor Prisms + Knurled Tuning Pins + Vibrating Strings
# ---------------------------------------------------------------------------
prism_fil_ems = []
for k in range(N_HARP):
    hx = float(HARP_X[k])
    zb = lower_bridge_z(hx) + 0.052
    zt = upper_bridge_z(hx) - 0.020
    ph = 0.125 + 0.055 * (1.0 - k / max(1, N_HARP - 1))

    # Machined brass collar + beveled Lunar-Quartz anchor prism at string base
    sk.make_beveled_cylinder(sc, f"HarpCollar_{k}", 0.044, 0.016, (hx, 0.0, zb + 0.008), m_brass, 28, 0.0025, 2, hero_col)
    sk.make_beveled_box(sc, f"HarpPrism_{k}", (0.058, 0.058, ph), (hx, 0.0, zb + 0.014 + 0.5 * ph), m_crystal, bevel_w=0.006, segments=2, collection=hero_col)

    fm, fem, ffac = _make_dynamic_emission_mat(f"PrismFil_{k}", sk.hex_lin("#7EB4F0"), 0.0, transparent_when_idle=True)
    sk.make_beveled_cylinder(sc, f"PrismCore_{k}", 0.009, ph * 0.65, (hx, 0.0, zb + 0.020 + 0.34 * ph), fm, 14, 0.002, 1, hero_col)
    prism_fil_ems.append((fem, ffac))

    # Visible knurled brass tuning peg & grommet along the upper harp neck!
    sk.make_beveled_cylinder(sc, f"TuningGrommet_{k}", 0.018, 0.022, (hx, 0.0, zt + 0.014), m_brass, 20, 0.003, 1, hero_col)
    peg = sk.make_beveled_cylinder(sc, f"TuningPeg_{k}", 0.011, 0.068, (hx, -0.042, zt + 0.026), m_brass, 16, 0.002, 1, hero_col)
    peg.rotation_euler = (math.radians(90.0), 0.0, 0.0)

# Geometry Nodes vibrating harp string mesh (per-string color & subtle glow!)
str_mat = bpy.data.materials.new("ObsHarpString")
str_mat.use_nodes = True
sn, sl = str_mat.node_tree.nodes, str_mat.node_tree.links
sbs = sn["Principled BSDF"]
sbs.inputs["Metallic"].default_value = 0.85
sbs.inputs["Roughness"].default_value = 0.14
a_col = sn.new("ShaderNodeAttribute"); a_col.attribute_name = "pcol"
a_glo = sn.new("ShaderNodeAttribute"); a_glo.attribute_name = "pglo"
sl.new(a_col.outputs["Color"], sbs.inputs["Base Color"])
sl.new(a_col.outputs["Color"], sbs.inputs["Emission Color"])
sl.new(a_glo.outputs["Fac"], sbs.inputs["Emission Strength"])

str_mesh = bpy.data.meshes.new("Strings_M")
str_ob = bpy.data.objects.new("Strings", str_mesh)
hero_col.objects.link(str_ob)
st_mod = str_ob.modifiers.new("StrGN", "NODES")
st_ng = bpy.data.node_groups.new("Str_GN", "GeometryNodeTree")
st_ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
st_ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
gn, gl = st_ng.nodes, st_ng.links
gi, go = gn.new("NodeGroupInput"), gn.new("NodeGroupOutput")
m2c = gn.new("GeometryNodeMeshToCurve")
c_prof = gn.new("GeometryNodeCurvePrimitiveCircle")
c_prof.inputs["Resolution"].default_value = 10
c_prof.inputs["Radius"].default_value = 0.0046
c2m = gn.new("GeometryNodeCurveToMesh"); c2m.inputs["Fill Caps"].default_value = True
sm = gn.new("GeometryNodeSetMaterial"); sm.inputs["Material"].default_value = str_mat
gl.new(gi.outputs["Geometry"], m2c.inputs["Mesh"])
gl.new(m2c.outputs["Curve"], c2m.inputs["Curve"])
gl.new(c_prof.outputs["Curve"], c2m.inputs["Profile Curve"])
gl.new(c2m.outputs["Mesh"], sm.inputs["Geometry"])
gl.new(sm.outputs["Geometry"], go.inputs["Geometry"])
st_mod.node_group = st_ng

# ---------------------------------------------------------------------------
# 7. TIER 3: Diegetic Mechanical Lunar Brass Lock + 8 Suspended Crystal Melody Chimes!
# ---------------------------------------------------------------------------
# Seated cleanly ABOVE the HarpNeck crest (z=2.015) on a sculpted brass cradle — ZERO overlap!
LOCK_CENTER = Vector((0.0, 0.0, 2.265))
sk.make_beveled_box(sc, "LunarCradle", (0.14, 0.068, 0.095), (0.0, 0.0, 2.045), m_brass, bevel_w=0.006, segments=2, collection=hero_col)


def _make_crescent_arc(name: str, r_in: float, r_out: float, thick: float, a0_deg: float, a1_deg: float, mat: bpy.types.Material):
    """Build a sculpted beveled horological brass crescent arc centered at origin (in XZ plane)."""
    segs = 32
    angs = np.linspace(math.radians(a0_deg), math.radians(a1_deg), segs + 1)
    verts, faces = [], []
    hy = 0.5 * thick
    for a in angs:
        ca, sa = math.cos(a), math.sin(a)
        verts.append((r_in * ca, -hy, r_in * sa))
        verts.append((r_out * ca, -hy, r_out * sa))
        verts.append((r_out * ca, hy, r_out * sa))
        verts.append((r_in * ca, hy, r_in * sa))
    for i in range(segs):
        b0, b1 = i * 4, (i + 1) * 4
        for j in range(4):
            jn = (j + 1) % 4
            faces.append((b0 + j, b0 + jn, b1 + jn, b1 + j))
    # End caps
    faces.append((0, 3, 2, 1))
    e = segs * 4
    faces.append((e, e + 1, e + 2, e + 3))
    me = bpy.data.meshes.new(name + "_M")
    me.from_pydata(verts, [], faces)
    me.update()
    ob = bpy.data.objects.new(name, me)
    hero_col.objects.link(ob)
    ob.data.materials.append(mat)
    sk.apply_bevel_and_smooth(ob, width=0.004, segments=2)
    return ob


# Outer engraved brass housing ring + 2 opposing rotating crescent jaws that snap shut at Bar 5 b4!
lock_bezel = _make_crescent_arc("LunarBezel", 0.165, 0.190, 0.036, 0, 359.5, m_brass)
lock_bezel.location = LOCK_CENTER
lock_jaw_l = _make_crescent_arc("LunarJawL", 0.115, 0.158, 0.030, 94, 266, m_brass)
lock_jaw_l.location = LOCK_CENTER
lock_jaw_r = _make_crescent_arc("LunarJawR", 0.115, 0.158, 0.030, -86, 86, m_brass)
lock_jaw_r.location = LOCK_CENTER

lock_glow_mat, lock_glow_em, _ = _make_dynamic_emission_mat("LunarLockRingGlow", sk.hex_lin("#FFD382"), 0.08, transparent_when_idle=False)
lock_inner_ring = _make_crescent_arc("LunarGlowRing", 0.105, 0.114, 0.016, 0, 359.5, lock_glow_mat)
lock_inner_ring.location = LOCK_CENTER

# 8 Vertical Graduated Frosted Selenite/Quartz Melody Chimes suspended from the Celestial Arch!
mel_fil_ems = []
mel_chime_obs = []
mel_base_zs = []
for k in range(N_MEL):
    mx = float(MEL_X[k])
    z_top = gantry_z(mx) - 0.032
    # Graduated lengths (longer for B3 on left, crisp shorter treble for B4 on right!)
    ch_len = 0.62 - 0.22 * (k / max(1, N_MEL - 1))
    z_mid = z_top - 0.08 - 0.5 * ch_len

    # Suspension mounting collar on gantry + hairline brushed-brass hanger rod
    sk.make_beveled_cylinder(sc, f"MelMount_{k}", 0.026, 0.024, (mx, 0.0, z_top), m_brass, 24, 0.003, 1, hero_col)
    sk.make_beveled_cylinder(sc, f"MelRod_{k}", 0.0045, 0.082, (mx, 0.0, z_top - 0.042), m_brass, 12, 0.001, 1, hero_col)
    # Brushed brass top & bottom end ferrules framing the frosted crystal chime
    sk.make_beveled_cylinder(sc, f"MelCapTop_{k}", 0.036, 0.022, (mx, 0.0, z_mid + 0.5 * ch_len + 0.008), m_brass, 28, 0.003, 2, hero_col)

    ch_ob = sk.make_beveled_cylinder(sc, f"MelChime_{k}", 0.032, ch_len, (mx, 0.0, z_mid), m_spire_crystal, 28, 0.006, 2, hero_col)
    mel_chime_obs.append(ch_ob)
    mel_base_zs.append(z_mid)

    # Internal golden optical filament (invisible when idle so frosted selenite stays pure!)
    fm, fem, ffac = _make_dynamic_emission_mat(f"MelFil_{k}", sk.hex_lin("#FFD078"), 0.0, transparent_when_idle=True)
    sk.make_beveled_cylinder(sc, f"MelCore_{k}", 0.009, ch_len * 0.72, (mx, 0.0, z_mid), fm, 14, 0.002, 1, hero_col)
    mel_fil_ems.append((fem, ffac))

# ---------------------------------------------------------------------------
# 8. Sculpted Luxury Horology Orbs (Satin Platinum / 18k Gold + Equatorial Light Meridian!)
# ---------------------------------------------------------------------------
def _make_luxury_orb(name: str, radius: float, mat_body: bpy.types.Material, mat_ring: bpy.types.Material):
    """Turned luxury metallic sphere with recessed luminous equatorial meridian band (zero flat sticker look!)."""
    root = bpy.data.objects.new(name + "_Root", None)
    hero_col.objects.link(root)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=32, radius=radius)
    me = bpy.data.meshes.new(f"{name}_Body_M")
    bm.to_mesh(me)
    bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    body = bpy.data.objects.new(f"{name}_Body", me)
    hero_col.objects.link(body)
    body.data.materials.append(mat_body)
    body.parent = root

    # Delicate luminous meridian ring inset cleanly around equator!
    ring = sk.make_beveled_cylinder(sc, f"{name}_Meridian", radius * 1.03, radius * 0.16, (0, 0, 0), mat_ring, 40, 0.0015, 1, hero_col)
    ring.parent = root
    ring.rotation_euler = (math.radians(18.0), math.radians(-12.0), 0.0)
    return root


pearl_root = _make_luxury_orb("MoonPearl", 0.048, m_pearl_metal, m_pearl_core)
mel_orb_root = _make_luxury_orb("MelGoldOrb", 0.056, m_mel_gold, m_mel_core)
bass_orb_root = _make_luxury_orb("BassBronzeOrb", 0.042, m_bronze, m_mel_core)

# Dynamic localized point lights carried by orbs so real caustics & reflections sweep across brass!
def _add_orb_light(name: str, color: tuple[float, float, float], energy: float, parent_ob):
    ld = bpy.data.lights.new(name, "POINT")
    ld.color = color
    ld.energy = energy
    ld.shadow_soft_size = 0.045
    if hasattr(ld, "volume_factor"):
        ld.volume_factor = 0.0
    ob = bpy.data.objects.new(name, ld)
    hero_col.objects.link(ob)
    ob.parent = parent_ob
    return ob, ld


_, pearl_light = _add_orb_light("PearlPt", sk.hex_lin("#A8CCFF"), 4.0, pearl_root)
_, mel_light = _add_orb_light("MelPt", sk.hex_lin("#FFCA70"), 0.0, mel_orb_root)
_, bass_light = _add_orb_light("BassPt", sk.hex_lin("#FFB258"), 3.2, bass_orb_root)

# ---------------------------------------------------------------------------
# 9. Observatory Studio Lighting Rig (Clean Fast Fluted Architecture Lighting!)
# ---------------------------------------------------------------------------
if MODE == "stills":
    sk.add_volume_domain(sc, center=(0.0, 0.2, 1.85), scale=(4.8, 4.4, 4.8), density=0.0075, anisotropy=0.75, color=(0.82, 0.90, 1.0))

key_ob = sk.add_softbox_light(
    sc, "MoonlightKey", (-2.9, -2.6, 5.2), (0.0, 0.0, 1.55),
    energy=420, size_x=1.2, size_y=3.2, color=sk.hex_lin("#C4DCFF"),
    spread_deg=44, gradient="QUADRATIC_SPHERE", visible_glossy=True, volume_factor=1.0,
)
key_em = next(n for n in key_ob.data.node_tree.nodes if n.type == "EMISSION")

rim_warm_ob = sk.add_softbox_light(
    sc, "ChampagneRim", (3.2, 1.6, 2.8), (0.0, 0.0, 1.65),
    energy=260, size_x=0.45, size_y=3.8, color=sk.hex_lin("#FFD69B"),
    spread_deg=50, gradient="LINEAR", visible_glossy=True, volume_factor=0.0,
    receiver_collection=hero_col,
)
rim_cool_ob = sk.add_softbox_light(
    sc, "SapphireRim", (-3.1, 1.8, 2.6), (0.0, 0.0, 1.60),
    energy=180, size_x=0.40, size_y=3.6, color=sk.hex_lin("#8CB8FF"),
    spread_deg=48, gradient="LINEAR", visible_glossy=True, volume_factor=0.0,
    receiver_collection=hero_col,
)
sk.add_softbox_light(
    sc, "ColonnadeGraze", (0.0, 2.2, 5.8), (0.0, 3.8, 1.8),
    energy=175, size_x=4.8, size_y=0.55, color=sk.hex_lin("#7FA6DC"),
    spread_deg=38, gradient="NONE", visible_glossy=False, volume_factor=0.0,
    receiver_collection=wall_col,
)
sk.add_negative_fill(sc, "NegFrontRight", (2.6, -2.6, 1.6), (0, 0, 1.5), 2.8, 3.2)

# ---------------------------------------------------------------------------
# 10. 4-Act MoCo Cinema Camera Rig (Smoothly Choreographed Across 42.5s!)
# ---------------------------------------------------------------------------
cam_rig = sk.CameraRig(sc, loc=(1.15, -4.15, 1.55), target=(0.0, 0.0, 1.48), lens=78.0, shift_y=0.04, fstop=2.8, blades=9)


def _eval_camera(t: float):
    """Smooth piecewise-Hermite 4-Act MoCo cinema camera choreography."""
    # Key poses: (t_s, cam_loc, target_loc, lens, fstop)
    keys = [
        (0.0,            ( 1.20, -4.20, 1.62), (0.00, 0.0, 1.54), 76.0, 2.8),  # Act I: Intimate macro on harp strings & lunar lock above
        (5.5,            ( 0.80, -4.15, 1.78), (0.00, 0.0, 1.66), 78.0, 2.8),  # Bar 3: Subtle push-in on Neapolitan glow
        (10.8,           ( 0.42, -4.65, 2.02), (0.00, 0.0, 1.88), 72.0, 3.0),  # Pre-Awaken: Framing lunar crescent closing shut!
        (T_AWAKEN + 1.8, (-0.35, -5.85, 2.18), (0.00, 0.0, 1.94), 64.0, 3.2),  # Act II Reveal: Crane back unveiling upper Melody Spire!
        (T_EMAJOR + 1.5, (-1.65, -6.10, 2.24), (0.00, 0.0, 1.84), 62.0, 3.3),  # Bar 9: Radiant E-major sweeping left parallax!
        (T_CLIMAX,       ( 1.45, -6.20, 2.26), (0.00, 0.0, 1.84), 62.0, 3.4),  # Bar 13: Dramatic right-side concert parallax!
        (T_BMAJOR + 1.5, ( 0.30, -6.95, 2.04), (0.00, 0.0, 1.76), 58.0, 3.6),  # Act IV: Majestic full observatory hero frame with breathing room!
        (DUR,            ( 0.15, -7.10, 2.02), (0.00, 0.0, 1.76), 58.0, 3.8),  # Poised B-major fade-out hold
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
COL_WARM_KEY = np.array(sk.hex_lin("#FFE4BA"), dtype=np.float64)
COL_STR_IDLE = np.array(sk.hex_lin("#B8C8DF"), dtype=np.float32)
COL_STR_COOL = np.array(sk.hex_lin("#8CC4FF"), dtype=np.float32)
COL_STR_GOLD = np.array(sk.hex_lin("#FFD27E"), dtype=np.float32)


def update_frame(fr: int):
    t = fr / float(FPS)
    w = float(WARMTH[fr])

    # 1) Camera pose & DOF
    cloc, tloc, lens, fstop = _eval_camera(t)
    cam_rig.cam.location = Vector(cloc)
    cam_rig.target.location = Vector(tloc)
    cam_rig.cam.data.lens = float(lens)
    cam_rig.cam.data.dof.aperture_fstop = float(fstop)

    # 2) Subtle harmonic lighting warmth shift (moonlit sapphire -> warm E-major/B-major gold!)
    kcol = COL_COOL_KEY * (1.0 - 0.55 * w) + COL_WARM_KEY * (0.55 * w)
    key_em.inputs["Color"].default_value = (float(kcol[0]), float(kcol[1]), float(kcol[2]), 1.0)
    rim_warm_ob.data.energy = 210.0 + 170.0 * w

    # 3) Diegetic Mechanical Lunar Brass Lock rotation + snap flash
    ang_rad = math.radians(float(LOCK_ANGLE[fr]))
    lock_jaw_l.rotation_euler = (0.0, ang_rad, 0.0)
    lock_jaw_r.rotation_euler = (0.0, -ang_rad, 0.0)
    lf = float(LOCK_FLASH[fr])
    lock_glow_em.inputs["Strength"].default_value = 0.08 + 0.35 * (1.0 - float(LOCK_ANGLE[fr]) / 56.0) + 3.2 * lf

    # 4) Tier 1 — Bass Resonators glow & gentle vertical recoil
    for k in range(N_BASS):
        ht = bass_hits[k]
        past = ht[ht <= t]
        age = float(t - past[-1]) if len(past) else 99.0
        fl = math.exp(-age / 0.85) if age < 6.0 else 0.0
        recoil = -0.008 * math.exp(-age / 0.22) * math.cos(age * 24.0) if age < 1.5 else 0.0
        bass_obs[k].location.z = bass_base_zs[k] + recoil
        bass_fil_ems[k].inputs["Strength"].default_value = 0.06 + 2.4 * fl

    # 5) Tier 2 — Vibrating Harp Strings + Lunar-Quartz Anchor Prism Filaments
    verts, edges, v_cols, v_glos = [], [], [], []
    SEGS_S = 28
    for k in range(N_HARP):
        sx = float(HARP_X[k])
        z_bot = lower_bridge_z(sx) + 0.065
        z_top = upper_bridge_z(sx) - 0.015
        ht = harp_hits[k]
        past = ht[ht <= t]
        age = float(t - past[-1]) if len(past) else 99.0
        fl = math.exp(-age / 0.55) if age < 5.0 else 0.0
        amp = (0.024 * math.exp(-age / 0.38) * math.sin(age * (58.0 + k * 4.2))) if age < 2.2 else 0.0

        # Quartz prism core stays invisible when unlit, blooms warm gold/sapphire from within on strike!
        p_col = COL_STR_COOL * (1.0 - 0.68 * fl) + COL_STR_GOLD * (0.68 * fl)
        p_em, p_fac = prism_fil_ems[k]
        p_em.inputs["Color"].default_value = (float(p_col[0]), float(p_col[1]), float(p_col[2]), 1.0)
        p_em.inputs["Strength"].default_value = 2.8 * fl
        if p_fac is not None:
            p_fac.default_value = float(min(1.0, fl * 1.45))

        s_col = COL_STR_IDLE * (1.0 - fl) + (COL_STR_COOL * (1.0 - w) + COL_STR_GOLD * w) * fl
        s_glo = 0.06 + 1.85 * fl

        vi0 = len(verts)
        for j in range(SEGS_S + 1):
            u = j / float(SEGS_S)
            zz = z_bot + (z_top - z_bot) * u
            disp = amp * (math.sin(u * math.pi) + 0.22 * math.sin(2.0 * u * math.pi))
            verts.append((sx + disp, 0.0, zz))
            v_cols.append(s_col)
            v_glos.append(s_glo)
        for j in range(SEGS_S):
            edges.append((vi0 + j, vi0 + j + 1))

    str_mesh.clear_geometry()
    str_mesh.from_pydata(verts, edges, [])
    str_mesh.attributes.new("pglo", "FLOAT", "POINT").data.foreach_set("value", np.array(v_glos, np.float32))
    rgba_s = np.ones((len(v_cols), 4), np.float32)
    rgba_s[:, :3] = np.array(v_cols, np.float32)
    str_mesh.attributes.new("pcol", "FLOAT_COLOR", "POINT").data.foreach_set("color", rgba_s.ravel())
    str_mesh.update()

    # 6) Tier 3 — Upper Celestial Melody Crystal Chimes + Molten-Gold Melody Orb
    vis = float(MEL_ORB_VIS[fr])
    for k in range(N_MEL):
        ht = mel_hits[k]
        past = ht[ht <= t]
        age = float(t - past[-1]) if len(past) else 99.0
        fl = math.exp(-age / 1.15) if age < 8.0 else 0.0
        # Gentle vertical pendulum shimmer when struck
        sway = 0.012 * math.exp(-age / 0.45) * math.sin(age * 28.0) if age < 2.5 else 0.0
        mel_chime_obs[k].location.z = mel_base_zs[k] + sway
        # Pure frosted selenite when dormant, bursting with warm molten-gold light on strike!
        m_em, m_fac = mel_fil_ems[k]
        glow_str = 3.2 * fl + (0.35 * max(0.0, w - 0.52) * vis)
        m_em.inputs["Strength"].default_value = glow_str
        if m_fac is not None:
            m_fac.default_value = float(min(1.0, fl * 1.6 + 0.18 * max(0.0, w - 0.55) * vis))

    # 7) Position All 3 Tier Hero Orbs (Bass Bronze Orb, Middle Platinum Pearl, Upper 18k Gold Orb!)
    if t <= BASS_T[0]:
        p0 = bass_top_pts[int(BASS_IDX[0])]
        u = max(0.0, min(1.0, t / max(BASS_T[0], 1e-4)))
        bass_orb_root.location = Vector((p0[0], p0[1], p0[2] + 0.10 * (1.0 - u)))
    elif t >= BASS_T[-1]:
        p1 = bass_top_pts[int(BASS_IDX[-1])]
        u = min(1.0, (t - BASS_T[-1]) / 2.2)
        bass_orb_root.location = Vector((p1[0], p1[1], p1[2] + 0.06 * (u * u * (3 - 2 * u))))
    else:
        bk = int(np.searchsorted(BASS_T, t, side="right")) - 1
        bk = max(0, min(len(BASS_T) - 2, bk))
        bt0, bt1 = float(BASS_T[bk]), float(BASS_T[bk + 1])
        bu = (t - bt0) / max(bt1 - bt0, 1e-5)
        bsu = bu * bu * (3.0 - 2.0 * bu)
        p0, p1 = bass_top_pts[int(BASS_IDX[bk])], bass_top_pts[int(BASS_IDX[bk + 1])]
        bx_o = p0[0] + (p1[0] - p0[0]) * bsu
        by_o = p0[1] + (p1[1] - p0[1]) * bsu
        bz_o = p0[2] + (p1[2] - p0[2]) * bsu + 0.13 * math.sin(math.pi * bu)
        bass_orb_root.location = Vector((bx_o, by_o, bz_o))

    pearl_root.location = Vector(PEARL_POS[fr])
    pearl_light.energy = 4.2 + 1.8 * w

    mp = MEL_ORB_POS[fr]
    mel_orb_root.location = Vector((float(mp[0]), float(mp[1]), float(mp[2]) + 0.24))
    s_m = max(0.001, vis)
    mel_orb_root.scale = (s_m, s_m, s_m)
    mel_light.energy = 7.2 * vis * (0.8 + 0.4 * w)


def parse_frames(spec: str) -> list[int]:
    if spec == "auto":
        if MODE == "stills":
            # 6 key narrative story beats across the 42.5s arc!
            beats_s = [
                1.8,              # Still 1: Act I — Intimate macro on harp strings & quartz prisms (Bar 1)
                9.8,              # Still 2: Bar 4 — Lunar Crescent Lock moments from snapping shut!
                T_AWAKEN + 0.18,  # Still 3: Bar 5 b4 — THE AWAKENING! Lunar Lock flashes & gold orb hits G#4!
                T_EMAJOR + 0.65,  # Still 4: Bar 9 — Radiant E-Major warm golden bloom across all 3 tiers!
                T_CLIMAX + 0.55,  # Still 5: Bar 13 — Dramatic right-angle concert parallax at B-minor climax!
                T_BMAJOR + 1.10,  # Still 6: Bar 15b — Majestic full observatory radiant B-Major resolution!
            ]
            return [max(0, min(N_FRAMES - 1, int(round(s * FPS)))) for s in beats_s]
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
print(f"[moonlight_v2/scene] mode={MODE} spp={SPP_ARG} scale={SCALE_ARG}% rendering {len(frames_to_render)} frames...", flush=True)

for idx, fr in enumerate(frames_to_render):
    out_png = os.path.join(OUT_DIR, f"still_{idx+1:02d}_f{fr:04d}.png" if MODE == "stills" else f"f_{fr:04d}.png")
    if os.path.exists(out_png) and os.path.getsize(out_png) > 0:
        print(f"skip existing {os.path.basename(out_png)}", flush=True)
        continue
    update_frame(fr)
    sc.render.filepath = out_png
    bpy.ops.render.render(write_still=True)
    print(f"rendered {os.path.basename(out_png)} (t={fr/FPS:.2f}s)", flush=True)
