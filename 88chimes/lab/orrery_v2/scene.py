"""Blender 4.5.5 LTS Cycles OptiX + OIDN GPU scene for `orrery_v2`
("The Polyrhythm Planetary Orrery" — Theme 3: Horology Atelier, 36.0s True Seamless Loop @ 60fps = 2,160 frames).

    blender.exe -b --factory-startup --python-exit-code 1 -P scene.py -- <sim.npz> <out_dir> <mode> [frames] [spp] [scale]

Modes:
    stills — renders 6 iconic story-beat stills (1440x2560, 128 spp, OIDN GPU, MB off):
               1. Frame 0000 (t= 0.00s): Eclipse Burst (All 9 Unison on +Y Sapphire Meridian)
               2. Frame 0300 (t= 5.00s): Rippling Wave Arc
               3. Frame 0720 (t=12.00s): 3-Arm Triskelion Symmetry
               4. Frame 1080 (t=18.00s): Half-Cycle Opposing Split (5 Platinum +Y vs 4 Gold -Y)
               5. Frame 1860 (t=31.00s): Tense Near-Convergence Spiral
               6. Frame 2148 (t=35.80s): Milliseconds Before Eclipse!
    rough  — fast motion preview (34% res, 16 spp, 30 fps)
    final  — museum-grade 60fps frames (1440x2560, 96 spp, OIDN GPU, AgX, Bloom glare)

Architecture (Swiss Haute Horlogerie — Zero Floating Primitives, Zero Overlaps):
    - Fading oiled-walnut presentation desk + perpendicular fluted dark-slate atelier backdrop
    - Stepped oiled-walnut octagonal horologist's case (R=1.44m) with 8 blued-steel corner micro-bolts
    - 18k rose-gold stepped bezel (r=1.18..1.30m) with 12 synthetic pigeon-blood ruby hour stations,
      12 heat-blued steel bezel micro-bolts, and 12 diegetic glowing ruby-gold countdown progress ticks
    - Recessed Côtes de Genève brushed grade-5 titanium movement plate (DECK_Z=0.175m)
    - Exposed dual counter-rotating 72-tooth chamfered brass/rose-gold perimeter gear rings +
      central skeletonized 3-spoke rose-gold tourbillon bridge with 24-tooth satin-brass balance gear
      and synthetic pigeon-blood ruby capstone jewel
    - 9 concentric machined 18k rose-gold orbital tracks (r=0.24..1.04m)
    - 9 turned metallic planets (alternating mirror-chrome platinum & 18k gold, anisotropy=0.0 — zero
      polar pinch!) with glowing equatorial seams seated cleanly on their tracks
    - Sculpted arched Optical Sapphire & 18k Rose-Gold Meridian Chime Bridge along +Y/-Y (IOR 1.77,
      265nm cobalt AR coat, transparent-when-idle internal optical chime nodes, anchored on twin
      rose-gold end pillars with pigeon-blood ruby jewel bearings)
    - 100% periodic seamless looping cinema camera (Frame 2160 == Frame 0!)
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
N_TRACKS = int(d["n_tracks"])

TRACK_REVS = d["track_revs"]
TRACK_R = d["track_r"]
PLANET_R = d["planet_r"]
TRACK_IS_PLATINUM = d["track_is_platinum"]

PLANET_PHI = d["planet_phi"]
PLANET_XY = d["planet_xy"]
TRACK_FLASH = d["track_flash"]
ECLIPSE_BURST = d["eclipse_burst"]
CONVERGENCE_TENSION = d["convergence_tension"]
BEZEL_TICKS = d["bezel_ticks"]
ORDER_2 = d["order_2"]
ORDER_3 = d["order_3"]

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
    motion_blur=False,
    transmission_bounces=6 if MODE == "rough" else 10,
    max_bounces=6 if MODE == "rough" else 9,
)
sk.setup_color(sc, look="AgX - Medium High Contrast", exposure=-0.08)
sk.setup_compositor(
    sc,
    glare_type="BLOOM",
    threshold=1.55,
    smoothness=0.22,
    maximum=6.0,
    strength=0.15,
    size=0.40,
    tint=(1.0, 0.95, 0.88),
)

hero_col = bpy.data.collections.new("HeroCol")
wall_col = bpy.data.collections.new("WallCol")
sc.collection.children.link(hero_col)
sc.collection.children.link(wall_col)

sk.setup_world_hdri_split(
    sc,
    hdri_strength=0.17,
    hdri_rot_deg=18.0,
    cam_bg_bottom=(0.0020, 0.0018, 0.0022),
    cam_bg_top=(0.0100, 0.0090, 0.0120),
    vignette_min=0.32,
)

# ---------------------------------------------------------------------------
# 2. Museum-Grade Theme 3 Materials (Horology Atelier — Swiss Watchmaker Noir)
# ---------------------------------------------------------------------------
m_walnut = sk.mat_oiled_walnut("HorologyWalnut", scale=0.75)
m_slate = sk.mat_cleft_slate("HorologyBackdropSlate")

# Recessed Côtes de Genève brushed grade-5 titanium movement plate
m_titanium = sk.mat_brushed_metal(
    "Grade5Titanium",
    fresnel_type="PHYSICAL_CONDUCTOR",
    ior_rgb=(1.80, 1.75, 1.65),
    ext_rgb=(2.85, 2.70, 2.50),
    r_min=0.20,
    r_max=0.31,
    edge_polish_r=0.07,
    anisotropy=0.82,
    cotes_de_geneve=True,
    radial_tangent=False,
)

# 18k Rose Gold — radial brushed variant for circular bezel, orbital tracks & collars
m_rosegold_rad = sk.mat_brushed_metal(
    "RoseGold18kRadial",
    fresnel_type="F82",
    base_rgb=sk.hex_lin("#E09C7A"),
    edge_rgb=(0.95, 0.72, 0.58),
    r_min=0.16,
    r_max=0.23,
    edge_polish_r=0.045,
    anisotropy=0.72,
    radial_tangent=True,
)

# 18k Rose Gold — linear brushed variant for pillars, arched bridge spine & spoke clamps (zero pole artifact!)
m_rosegold_lin = sk.mat_brushed_metal(
    "RoseGold18kStruct",
    fresnel_type="F82",
    base_rgb=sk.hex_lin("#E09C7A"),
    edge_rgb=(0.95, 0.72, 0.58),
    r_min=0.15,
    r_max=0.22,
    edge_polish_r=0.045,
    anisotropy=0.52,
    radial_tangent=False,
)

# Chamfered Satin Horology Brass for exposed mechanical perimeter & tourbillon gears
m_brass_gear = sk.mat_brushed_metal(
    "HorologySatinBrass",
    fresnel_type="F82",
    base_rgb=sk.hex_lin("#DFBC72"),
    edge_rgb=sk.hex_lin("#F5E2B8"),
    r_min=0.17,
    r_max=0.25,
    edge_polish_r=0.055,
    anisotropy=0.72,
    radial_tangent=True,
)

# Heat-blued steel micro-bolts & retaining screws
m_blued = sk.mat_brushed_metal(
    "BluedSteel",
    fresnel_type="F82",
    base_rgb=sk.hex_lin("#264A87"),
    edge_rgb=(0.45, 0.65, 0.95),
    r_min=0.08,
    r_max=0.12,
    edge_polish_r=0.04,
    anisotropy=0.25,
    radial_tangent=False,
)

# Turned metallic planet materials: STRICTLY anisotropy=0.0 & radial_tangent=False (zero polar pinch!)
m_planet_plat = sk.mat_brushed_metal(
    "PlanetMirrorPlatinum",
    fresnel_type="F82",
    base_rgb=sk.hex_lin("#DCE6F2"),
    edge_rgb=(0.95, 0.98, 1.0),
    r_min=0.040,
    r_max=0.085,
    edge_polish_r=0.025,
    anisotropy=0.0,
    bump_strength=0.004,
    radial_tangent=False,
)
m_planet_gold = sk.mat_brushed_metal(
    "PlanetGold18k",
    fresnel_type="F82",
    base_rgb=sk.hex_lin("#EAC06A"),
    edge_rgb=sk.hex_lin("#FFF0C8"),
    r_min=0.075,
    r_max=0.125,
    edge_polish_r=0.030,
    anisotropy=0.0,
    bump_strength=0.005,
    radial_tangent=False,
)

# Optical Sapphire crystal (IOR 1.77, 265nm cobalt AR coat, transparent shadow bypass!)
m_sapphire = sk.mat_optical_crystal(
    "OpticalSapphire",
    vol_rgb=sk.hex_lin("#E4EFFC"),
    vol_density=0.9,
    ior=1.77,
    r_top=0.014,
    r_bot=0.036,
    thin_film_nm=265.0,
    thin_film_ior=1.38,
    frost_z_grad=False,
)

# Synthetic Pigeon-Blood Ruby (hour indices, bridge jewel bearings, central tourbillon capstone)
m_ruby = sk.mat_optical_crystal(
    "SyntheticRuby",
    vol_rgb=sk.hex_lin("#A61632"),
    vol_density=24.0,
    ior=1.77,
    r_top=0.018,
    r_bot=0.028,
    thin_film_nm=0.0,
    frost_z_grad=False,
    base_rgb=(0.98, 0.85, 0.88),
)


def _make_dynamic_emission_mat(
    name: str,
    rgb: tuple[float, float, float],
    strength: float = 0.0,
    transparent_when_idle: bool = False,
):
    """Dynamic emission material; when `transparent_when_idle=True`, invisible inside crystal when unlit!"""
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
# 3. Precision Horology Geometry Helpers (Exact Windings, Chamfered Bevels)
# ---------------------------------------------------------------------------

def _shade_smooth_angle(ob: bpy.types.Object, angle_deg: float = 35.0) -> None:
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    try:
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angle_deg), keep_sharp_edges=True)
    except Exception:
        ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    ob.select_set(False)


def _make_octagonal_slab(
    name: str,
    r_outer: float,
    depth: float,
    loc: tuple[float, float, float],
    mat: bpy.types.Material,
    rot_z_deg: float = 22.5,
    bevel_w: float = 0.016,
    segments: int = 3,
) -> bpy.types.Object:
    """Chamfered 8-sided horologist's walnut case slab with flat N/S/E/W faces."""
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=8,
        radius1=float(r_outer),
        radius2=float(r_outer),
        depth=float(depth),
    )
    bmesh.ops.bevel(
        bm,
        geom=list(bm.edges),
        offset=float(bevel_w),
        segments=int(segments),
        profile=0.58,
        affect="EDGES",
        clamp_overlap=True,
    )
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name + "_M")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    hero_col.objects.link(ob)
    ob.location = Vector(loc)
    ob.rotation_euler = (0.0, 0.0, math.radians(rot_z_deg))
    ob.data.materials.append(mat)
    _shade_smooth_angle(ob, 35.0)
    return ob


def _make_beveled_annulus(
    name: str,
    r_in: float,
    r_out: float,
    depth: float,
    loc: tuple[float, float, float],
    mat: bpy.types.Material,
    segs: int = 96,
    bevel_w: float = 0.004,
    segments: int = 2,
) -> bpy.types.Object:
    """Machined circular ring with anglage chamfers strictly on the 4 circular rim loops."""
    bm = bmesh.new()
    hz = 0.5 * depth
    ring_verts = []
    for i in range(segs):
        a = (2.0 * math.pi * i) / segs
        ca, sa = math.cos(a), math.sin(a)
        v0 = bm.verts.new((r_in * ca, r_in * sa, -hz))
        v1 = bm.verts.new((r_out * ca, r_out * sa, -hz))
        v2 = bm.verts.new((r_out * ca, r_out * sa, +hz))
        v3 = bm.verts.new((r_in * ca, r_in * sa, +hz))
        ring_verts.append((v0, v1, v2, v3))

    for i in range(segs):
        a0, a1, a2, a3 = ring_verts[i]
        b0, b1, b2, b3 = ring_verts[(i + 1) % segs]
        bm.faces.new((a1, b1, b2, a2))  # outer wall
        bm.faces.new((a2, b2, b3, a3))  # top cap
        bm.faces.new((a3, b3, b0, a0))  # inner wall
        bm.faces.new((a0, b0, b1, a1))  # bottom cap

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    if bevel_w > 0.0:
        rim_edges = []
        for e in bm.edges:
            va, vb = e.verts[0].co, e.verts[1].co
            if abs(va.z - vb.z) < 1e-4:
                ra = math.hypot(va.x, va.y)
                rb = math.hypot(vb.x, vb.y)
                if abs(ra - rb) < 1e-3:
                    rim_edges.append(e)
        if rim_edges:
            bmesh.ops.bevel(
                bm,
                geom=rim_edges,
                offset=float(bevel_w),
                segments=int(segments),
                profile=0.58,
                affect="EDGES",
                clamp_overlap=True,
            )

    me = bpy.data.meshes.new(name + "_M")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    hero_col.objects.link(ob)
    ob.location = Vector(loc)
    ob.data.materials.append(mat)
    _shade_smooth_angle(ob, 38.0)
    return ob


def _make_gear_ring(
    name: str,
    r_body_in: float,
    r_body_out: float,
    r_tip: float,
    n_teeth: int,
    depth: float,
    loc: tuple[float, float, float],
    mat: bpy.types.Material,
    teeth_outward: bool = True,
    bevel_w: float = 0.0020,
) -> bpy.types.Object:
    """Precision chamfered horological spur or internal ring gear (exact n_teeth symmetry!)."""
    bm = bmesh.new()
    hz = 0.5 * depth
    da = (2.0 * math.pi) / n_teeth
    # 4 angular stations per tooth -> crisp trapezoidal involute-style watch gear tooth!
    fracs = (0.00, 0.34, 0.46, 0.80)
    # Radii on the toothed side vs smooth side
    profile_in: list[tuple[float, float]] = []
    profile_out: list[tuple[float, float]] = []

    for i in range(n_teeth):
        a_base = i * da
        for j, fr in enumerate(fracs):
            ang = a_base + fr * da
            is_tip = j in (2, 3)
            ca, sa = math.cos(ang), math.sin(ang)
            if teeth_outward:
                ri = r_body_in
                ro = r_tip if is_tip else r_body_out
            else:
                ri = r_tip if is_tip else r_body_in
                ro = r_body_out
            profile_in.append((ri * ca, ri * sa))
            profile_out.append((ro * ca, ro * sa))

    n_pts = len(profile_in)
    ring_verts = []
    for k in range(n_pts):
        xi, yi = profile_in[k]
        xo, yo = profile_out[k]
        v0 = bm.verts.new((xi, yi, -hz))
        v1 = bm.verts.new((xo, yo, -hz))
        v2 = bm.verts.new((xo, yo, +hz))
        v3 = bm.verts.new((xi, yi, +hz))
        ring_verts.append((v0, v1, v2, v3))

    for k in range(n_pts):
        a0, a1, a2, a3 = ring_verts[k]
        b0, b1, b2, b3 = ring_verts[(k + 1) % n_pts]
        bm.faces.new((a1, b1, b2, a2))  # outer face
        bm.faces.new((a2, b2, b3, a3))  # top cap
        bm.faces.new((a3, b3, b0, a0))  # inner face
        bm.faces.new((a0, b0, b1, a1))  # bottom cap

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    if bevel_w > 0.0:
        # Bevel perimeter edges (top/bottom horizontal edges that are NOT long radial cap connectors)
        perim_edges = []
        min_rad_span = abs(r_body_out - r_body_in) * 0.55
        for e in bm.edges:
            va, vb = e.verts[0].co, e.verts[1].co
            if abs(va.z - vb.z) < 1e-4:
                ra = math.hypot(va.x, va.y)
                rb = math.hypot(vb.x, vb.y)
                if abs(ra - rb) < min_rad_span:
                    perim_edges.append(e)
        if perim_edges:
            bmesh.ops.bevel(
                bm,
                geom=perim_edges,
                offset=float(bevel_w),
                segments=2,
                profile=0.58,
                affect="EDGES",
                clamp_overlap=True,
            )

    me = bpy.data.meshes.new(name + "_M")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    hero_col.objects.link(ob)
    ob.location = Vector(loc)
    ob.data.materials.append(mat)
    _shade_smooth_angle(ob, 36.0)
    return ob


def _make_sapphire_arch(
    name: str,
    y0: float,
    y1: float,
    z_bot_fn,
    half_w: float,
    height: float,
    chamfer: float,
    mat: bpy.types.Material,
    segs_y: int = 64,
) -> bpy.types.Object:
    """Sculpted chamfered octagonal-section optical arch beam sweeping cleanly along Y at X=0."""
    bm = bmesh.new()
    ys = np.linspace(y0, y1, segs_y + 1)
    hw = float(half_w)
    ch = min(float(chamfer), hw * 0.45, height * 0.35)
    # 8-vertex chamfered rectangular profile in (x, dz)
    prof = [
        (-hw + ch, 0.0),
        (+hw - ch, 0.0),
        (+hw,      ch),
        (+hw,      height - ch),
        (+hw - ch, height),
        (-hw + ch, height),
        (-hw,      height - ch),
        (-hw,      ch),
    ]
    n_p = len(prof)
    rings = []
    for y in ys:
        zb = float(z_bot_fn(float(y)))
        ring = [bm.verts.new((px, float(y), zb + pz)) for px, pz in prof]
        rings.append(ring)

    for i in range(segs_y):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(n_p):
            jn = (j + 1) % n_p
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))

    # Closed planar end caps (tucked inside the twin rose-gold pillars!)
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    me = bpy.data.meshes.new(name + "_M")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    hero_col.objects.link(ob)
    ob.data.materials.append(mat)
    _shade_smooth_angle(ob, 34.0)
    return ob


# ---------------------------------------------------------------------------
# 4. Architectural Atelier Set: Fading Walnut Desk + Perpendicular Fluted Wall
# ---------------------------------------------------------------------------
sk.make_fading_floor(sc, m_walnut, size=44.0, z=0.0, fade_in=3.8, fade_out=10.5)
# Fluted dark-slate atelier backdrop wall perpendicular to camera (-Y view axis, facing -Y!)
sk.make_fluted_backdrop(
    sc,
    m_slate,
    center=(0.0, 3.60, 3.10),
    rot_z_deg=0.0,
    n_ribs=36,
    rib_w=0.25,
    height=7.2,
    collection=wall_col,
)

# ---------------------------------------------------------------------------
# 5. Oiled-Walnut Octagonal Horologist's Case + 18k Rose-Gold Engraved Bezel
# ---------------------------------------------------------------------------
# Exact Z-elevation stack (ZERO unintended overlaps!):
#   z = 0.000..0.042: Stepped walnut octagonal foot skirt (R=1.48m)
#   z = 0.042..0.056: Recessed rose-gold shadow-gap reveal trim (R=1.40m)
#   z = 0.056..0.145: Main oiled-walnut octagonal horologist's case (R=1.44m)
#   z = 0.145..0.175: Recessed Côtes de Genève Grade-5 Titanium movement plate (DECK_Z = 0.175m)
#   z = 0.145..0.215: Stepped 18k Rose-Gold engraved outer bezel (r=1.182..1.300m)
DECK_Z = 0.175
BEZEL_TOP_Z = 0.215
TRACK_TOP_Z = 0.194

_make_octagonal_slab("WalnutCaseFoot", r_outer=1.48, depth=0.044, loc=(0, 0, 0.022), mat=m_walnut, rot_z_deg=22.5, bevel_w=0.010, segments=2)
_make_octagonal_slab("CaseRoseReveal", r_outer=1.40, depth=0.018, loc=(0, 0, 0.050), mat=m_rosegold_lin, rot_z_deg=22.5, bevel_w=0.004, segments=2)
_make_octagonal_slab("WalnutCaseMain", r_outer=1.44, depth=0.092, loc=(0, 0, 0.100), mat=m_walnut, rot_z_deg=22.5, bevel_w=0.015, segments=3)

# 8 Heat-blued steel corner bolts seated cleanly in countersunk rose-gold grommets on the octagonal corners!
for c_idx in range(8):
    ang = math.radians(22.5 + c_idx * 45.0)
    # Corner vertices of rotated octagon sit at R=1.44 -> place micro-bolts snugly at r=1.345m
    bx = 1.345 * math.cos(ang)
    by = 1.345 * math.sin(ang)
    sk.make_beveled_cylinder(sc, f"CaseGrommet_{c_idx}", 0.026, 0.008, (bx, by, 0.149), m_rosegold_rad, 24, 0.002, 1, hero_col)
    sk.make_beveled_cylinder(sc, f"CaseBolt_{c_idx}", 0.016, 0.012, (bx, by, 0.154), m_blued, 20, 0.002, 1, hero_col)

# Recessed Côtes de Genève Grade-5 Titanium Movement Plate (top exactly at DECK_Z = 0.175m)
sk.make_beveled_cylinder(sc, "TitaniumMovementPlate", radius=1.205, depth=0.044, loc=(0, 0, DECK_Z - 0.022), mat=m_titanium, verts=128, bevel_w=0.004, segments=2, collection=hero_col)

# Stepped 18k Rose-Gold Engraved Outer Bezel (two-tier sculpted watchmaker profile!)
_make_beveled_annulus("RoseBezelBase", r_in=1.182, r_out=1.312, depth=0.042, loc=(0, 0, 0.166), mat=m_rosegold_rad, segs=128, bevel_w=0.005, segments=2)
_make_beveled_annulus("RoseBezelCrown", r_in=1.184, r_out=1.288, depth=0.032, loc=(0, 0, BEZEL_TOP_Z - 0.016), mat=m_rosegold_rad, segs=128, bevel_w=0.005, segments=3)

# Recessed hairline bezel alignment halo ring (blazes warmly at Eclipse!)
halo_mat, halo_em, _ = _make_dynamic_emission_mat("BezelEclipseHalo", sk.hex_lin("#FFD088"), 0.10, transparent_when_idle=False)
_make_beveled_annulus("BezelHaloRing", r_in=1.182, r_out=1.190, depth=0.006, loc=(0, 0, BEZEL_TOP_Z + 0.001), mat=halo_mat, segs=128, bevel_w=0.001, segments=1)

# 12 Hour Stations on Rose-Gold Bezel:
#   - Hours 1,2,3,4,5,7,8,9,10,11 -> Raised Synthetic Pigeon-Blood Ruby Baguette Indices in Rose-Gold Cups!
#   - Hours 12 & 6 (+Y / -Y)      -> Monumental Rose-Gold Meridian Bridge Pillars with Ruby Jewel Bearings!
#   - ALL 12 hours (1..12)        -> Diegetic Glowing Ruby-Gold Countdown Progress Ticks right inside bezel!
#   - 12 half-hour angles (15°..345°) -> Heat-blued steel bezel micro-bolts!
tick_ems = []
for idx in range(12):
    hour_num = idx + 1  # 1..12 (1 o'clock -> 12 o'clock clockwise from +Y!)
    phi_h = math.radians(hour_num * 30.0)
    sx, sy = math.sin(phi_h), math.cos(phi_h)  # clockwise from +Y (12 o'clock)
    rot_z = -phi_h  # local +Y points radially outward along clock ray!

    # (a) Synthetic Pigeon-Blood Ruby Hour Index on non-meridian hours (1..5, 7..11)
    if hour_num not in (6, 12):
        is_cardinal = hour_num in (3, 9)
        rx, ry = 1.242 * sx, 1.242 * sy
        cup_w = 0.036 if is_cardinal else 0.026
        cup_l = 0.068 if is_cardinal else 0.054
        cup = sk.make_beveled_box(sc, f"RubyCup_{hour_num}", (cup_w, cup_l, 0.014), (rx, ry, BEZEL_TOP_Z + 0.006), m_rosegold_lin, bevel_w=0.0025, segments=2, collection=hero_col)
        cup.rotation_euler = (0.0, 0.0, rot_z)
        rub = sk.make_beveled_box(sc, f"RubyIndex_{hour_num}", (cup_w - 0.008, cup_l - 0.009, 0.018), (rx, ry, BEZEL_TOP_Z + 0.017), m_ruby, bevel_w=0.003, segments=2, collection=hero_col)
        rub.rotation_euler = (0.0, 0.0, rot_z)

    # (b) Diegetic Glowing Ruby-Gold Countdown Progress Tick (1..12) tucked cleanly along inner bezel rim!
    tx, ty = 1.200 * sx, 1.200 * sy
    tm, tem, _ = _make_dynamic_emission_mat(f"BezelTickMat_{hour_num}", sk.hex_lin("#FF8C5A"), 0.08, transparent_when_idle=False)
    tw = 0.022 if hour_num in (3, 6, 9, 12) else 0.014
    tl = 0.032 if hour_num in (3, 6, 9, 12) else 0.024
    tk_ob = sk.make_beveled_box(sc, f"BezelTick_{hour_num}", (tw, tl, 0.008), (tx, ty, BEZEL_TOP_Z + 0.003), tm, bevel_w=0.0015, segments=1, collection=hero_col)
    tk_ob.rotation_euler = (0.0, 0.0, rot_z)
    tick_ems.append(tem)

    # (c) Heat-Blued Steel Bezel Micro-Bolt at mid-hour angle (15°, 45°, ..., 345°)
    phi_b = math.radians(hour_num * 30.0 - 15.0)
    bx, by = 1.242 * math.sin(phi_b), 1.242 * math.cos(phi_b)
    sk.make_beveled_cylinder(sc, f"BezelBolt_{idx}", 0.012, 0.010, (bx, by, BEZEL_TOP_Z + 0.004), m_blued, 20, 0.002, 1, hero_col)

# ---------------------------------------------------------------------------
# 6. Exposed Slow-Turning Mechanical Gear Rings + Central Tourbillon Hub!
# ---------------------------------------------------------------------------
# Dual counter-rotating 72-tooth perimeter gear rings seated cleanly in r=1.095..1.176m
# (Outermost planet outer edge = 1.04 + 0.036 = 1.076m -> 19mm clean clearance!)
outer_gear_in = _make_gear_ring(
    "PerimeterGearInner",
    r_body_in=1.095, r_body_out=1.122, r_tip=1.132,
    n_teeth=72, depth=0.018, loc=(0, 0, DECK_Z + 0.009),
    mat=m_brass_gear, teeth_outward=True, bevel_w=0.0018,
)
outer_gear_out = _make_gear_ring(
    "PerimeterGearOuter",
    r_body_in=1.150, r_body_out=1.175, r_tip=1.139,
    n_teeth=72, depth=0.018, loc=(0, 0, DECK_Z + 0.009),
    mat=m_rosegold_rad, teeth_outward=False, bevel_w=0.0018,
)

# Central Exposed Tourbillon Assembly (r=0..0.186m -> 26mm clean clearance inside innermost track r=0.24-0.028=0.212m!)
center_balance_gear = _make_gear_ring(
    "CenterBalanceGear",
    r_body_in=0.112, r_body_out=0.168, r_tip=0.186,
    n_teeth=24, depth=0.018, loc=(0, 0, DECK_Z + 0.009),
    mat=m_brass_gear, teeth_outward=True, bevel_w=0.0020,
)

# Rotating 3-spoke skeletonized 18k rose-gold tourbillon cage (120°/36s = exact 3-fold loop symmetry!)
tourbillon_root = bpy.data.objects.new("TourbillonCage_Root", None)
hero_col.objects.link(tourbillon_root)
tourbillon_root.location = (0.0, 0.0, DECK_Z + 0.024)

cage_ring = _make_beveled_annulus("TourbillonRing", 0.088, 0.112, 0.014, (0, 0, 0), m_rosegold_rad, segs=64, bevel_w=0.0025, segments=2)
cage_ring.parent = tourbillon_root
for sp in range(3):
    ang = math.radians(sp * 120.0)
    spoke = sk.make_beveled_box(sc, f"TourbSpoke_{sp}", (0.016, 0.095, 0.010), (0.048 * math.sin(ang), 0.048 * math.cos(ang), 0.0), m_rosegold_lin, bevel_w=0.002, segments=2, collection=hero_col)
    spoke.rotation_euler = (0.0, 0.0, -ang)
    spoke.parent = tourbillon_root
    scr = sk.make_beveled_cylinder(sc, f"TourbScrew_{sp}", 0.009, 0.012, (0.100 * math.sin(ang), 0.100 * math.cos(ang), 0.006), m_blued, 16, 0.0015, 1, hero_col)
    scr.parent = tourbillon_root

# Central Rose-Gold Jewel Setting & Synthetic Pigeon-Blood Ruby Capstone!
sk.make_beveled_cylinder(sc, "CenterHubCollar", 0.062, 0.028, (0, 0, DECK_Z + 0.018), m_rosegold_rad, 48, 0.004, 2, hero_col)
sk.make_beveled_cylinder(sc, "CenterRubyCapstone", 0.044, 0.020, (0, 0, DECK_Z + 0.036), m_ruby, 40, 0.004, 3, hero_col)

# ---------------------------------------------------------------------------
# 7. Nine Concentric Machined 18k Rose-Gold Orbital Tracks (r=0.24..1.04m)
# ---------------------------------------------------------------------------
# Each track is a twin-rail chamfered rose-gold channel cradling its sphere cleanly!
for k in range(N_TRACKS):
    rk = float(TRACK_R[k])
    # Dual chamfered micro-rails (inner lip + outer lip flanking a recessed 12mm machined groove!)
    _make_beveled_annulus(f"TrackRailIn_{k}",  rk - 0.013, rk - 0.005, 0.019, (0, 0, DECK_Z + 0.0095), m_rosegold_rad, segs=128, bevel_w=0.0022, segments=2)
    _make_beveled_annulus(f"TrackRailOut_{k}", rk + 0.005, rk + 0.013, 0.019, (0, 0, DECK_Z + 0.0095), m_rosegold_rad, segs=128, bevel_w=0.0022, segments=2)

# ---------------------------------------------------------------------------
# 8. Sculpted Arched Optical Sapphire & Rose-Gold Meridian Chime Bridge (+Y/-Y)
# ---------------------------------------------------------------------------
# Tallest planet top is TRACK_TOP_Z + 2*0.036 = 0.266m.
# Bridge arch bottom sweeps from z=0.35m at y=±1.26m up to z=0.53m at center y=0.0
# -> >=125mm generous optical headroom above every passing planet!
def arch_bot_z(y: float) -> float:
    return 0.350 + 0.180 * (1.0 - (y / 1.26) ** 2)


# Twin Monumental 18k Rose-Gold End Pillars seated cleanly on outer bezel rim at y=±1.265
# (leaves BezelTick_6 & BezelTick_12 at y=±1.200 100% unobstructed with 9mm clean clearance!)
for p_name, py in (("North12", +1.265), ("South06", -1.265)):
    # Stepped chamfered pillar base & tower
    sk.make_beveled_box(sc, f"BridgeFoot_{p_name}", (0.128, 0.088, 0.042), (0.0, py, BEZEL_TOP_Z + 0.020), m_rosegold_lin, bevel_w=0.005, segments=2, collection=hero_col)
    sk.make_beveled_box(sc, f"BridgeTower_{p_name}", (0.096, 0.076, 0.195), (0.0, py, BEZEL_TOP_Z + 0.040 + 0.0975), m_rosegold_lin, bevel_w=0.006, segments=2, collection=hero_col)
    sk.make_beveled_box(sc, f"BridgeCap_{p_name}", (0.110, 0.090, 0.024), (0.0, py, BEZEL_TOP_Z + 0.242), m_rosegold_lin, bevel_w=0.005, segments=2, collection=hero_col)

    # Synthetic Pigeon-Blood Ruby Jewel Bearings inset on BOTH side cheeks + crown cap of each pillar!
    for sx_side in (-1.0, +1.0):
        # Gold bezel chaton + ruby jewel cylinder oriented along X
        chaton = sk.make_beveled_cylinder(sc, f"PillarChaton_{p_name}_{sx_side:+.0f}", 0.028, 0.012, (sx_side * 0.049, py, BEZEL_TOP_Z + 0.145), m_rosegold_lin, 32, 0.002, 2, hero_col)
        chaton.rotation_euler = (0.0, math.radians(90.0), 0.0)
        jewel = sk.make_beveled_cylinder(sc, f"PillarRuby_{p_name}_{sx_side:+.0f}", 0.020, 0.014, (sx_side * 0.053, py, BEZEL_TOP_Z + 0.145), m_ruby, 32, 0.003, 2, hero_col)
        jewel.rotation_euler = (0.0, math.radians(90.0), 0.0)
    # Crown pigeon-blood ruby capstone + twin blued-steel retaining screws!
    sk.make_beveled_cylinder(sc, f"PillarCrownRuby_{p_name}", 0.026, 0.014, (0.0, py, BEZEL_TOP_Z + 0.261), m_ruby, 32, 0.003, 2, hero_col)
    for bx_s in (-0.036, +0.036):
        sk.make_beveled_cylinder(sc, f"PillarBolt_{p_name}_{bx_s:+.2f}", 0.009, 0.010, (bx_s, py, BEZEL_TOP_Z + 0.255), m_blued, 16, 0.0015, 1, hero_col)

# Main Chamfered Optical Sapphire Meridian Arch Beam (IOR 1.77, 265nm cobalt AR coat!)
_make_sapphire_arch(
    "SapphireMeridianArch",
    y0=-1.255, y1=+1.255,
    z_bot_fn=arch_bot_z,
    half_w=0.034, height=0.074, chamfer=0.011,
    mat=m_sapphire, segs_y=72,
)

# Delicate Chamfered 18k Rose-Gold Dorsal Spine Rail riding 1mm proud atop the sapphire arch (zero coplanar Z-fighting!)
_make_sapphire_arch(
    "BridgeRoseSpine",
    y0=-1.245, y1=+1.245,
    z_bot_fn=lambda y: arch_bot_z(y) + 0.075,
    half_w=0.016, height=0.014, chamfer=0.004,
    mat=m_rosegold_lin, segs_y=72,
)

# Central Crown Medallion atop the apex of the sapphire bridge (y=0.0)
sk.make_beveled_cylinder(sc, "BridgeApexMedallion", 0.046, 0.022, (0.0, 0.0, arch_bot_z(0.0) + 0.089), m_rosegold_rad, 40, 0.004, 2, hero_col)
sk.make_beveled_cylinder(sc, "BridgeApexRuby", 0.026, 0.014, (0.0, 0.0, arch_bot_z(0.0) + 0.1075), m_ruby, 32, 0.003, 2, hero_col)

# 9 Sculpted Rose-Gold Chime Tuning Collars + Internal Optical Sapphire Chime Nodes along +Y (12 o'clock!)
# CRITICAL POLISH: Internal optical filaments use `transparent_when_idle=True` -> ZERO dark sticks when unlit!
sapphire_node_ems = []
for k in range(N_TRACKS):
    yk = float(TRACK_R[k])
    zb = arch_bot_z(yk)

    # Miniature external 18k rose-gold acoustic resonator collar seated cleanly 1mm beneath sapphire underside
    sk.make_beveled_box(sc, f"BridgeCollar_{k}", (0.076, 0.018, 0.015), (0.0, yk, zb - 0.0085), m_rosegold_lin, bevel_w=0.0025, segments=2, collection=hero_col)
    # Tiny pendant optical tuning pin descending 22mm cleanly beneath collar (still >95mm above spheres!)
    sk.make_beveled_cylinder(sc, f"ChimePin_{k}", 0.006, 0.026, (0.0, yk, zb - 0.025), m_rosegold_rad, 16, 0.0015, 1, hero_col)

    # Internal transparent-when-idle optical core embedded cleanly inside the sapphire crystal beam!
    base_col = sk.hex_lin("#B8DCFF") if bool(TRACK_IS_PLATINUM[k]) else sk.hex_lin("#FFD080")
    nm, nem, nfac = _make_dynamic_emission_mat(f"SapphirePulse_{k}", base_col, 0.0, transparent_when_idle=True)
    sk.make_beveled_cylinder(sc, f"SapphireCore_{k}", 0.011, 0.036, (0.0, yk, zb + 0.037), nm, 18, 0.002, 1, hero_col)
    sapphire_node_ems.append((nem, nfac, base_col))

# ---------------------------------------------------------------------------
# 9. Nine Turned Metallic Planets (Alternating Mirror Platinum & 18k Gold)
# ---------------------------------------------------------------------------
planet_roots = []
planet_seam_ems = []
for k in range(N_TRACKS):
    pr = float(PLANET_R[k])
    is_plat = bool(TRACK_IS_PLATINUM[k])
    p_mat = m_planet_plat if is_plat else m_planet_gold
    seam_rgb = sk.hex_lin("#A8D4FF") if is_plat else sk.hex_lin("#FFCA68")

    root = bpy.data.objects.new(f"PlanetRoot_{k}", None)
    hero_col.objects.link(root)

    # High-res smooth metallic sphere (anisotropy=0.0 -> zero polar pinch!)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=32, radius=pr)
    me = bpy.data.meshes.new(f"PlanetSphere_{k}_M")
    bm.to_mesh(me)
    bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    body = bpy.data.objects.new(f"PlanetSphere_{k}", me)
    hero_col.objects.link(body)
    body.data.materials.append(p_mat)
    body.parent = root

    # Subtle glowing equatorial seam ring inset cleanly around equator (tilted 15° like an armillary sphere!)
    sm, sem, _ = _make_dynamic_emission_mat(f"PlanetSeamMat_{k}", seam_rgb, 0.22, transparent_when_idle=False)
    seam = sk.make_beveled_cylinder(sc, f"PlanetSeam_{k}", pr * 1.022, pr * 0.145, (0, 0, 0), sm, 44, 0.0012, 1, hero_col)
    seam.rotation_euler = (math.radians(15.0), math.radians(-10.0), 0.0)
    seam.parent = root

    # Delicate chamfered metallic collar framing the equatorial seam on top/bottom
    trim_mat = m_rosegold_lin if is_plat else m_planet_plat
    cap_top = sk.make_beveled_cylinder(sc, f"PlanetTrim_{k}", pr * 0.34, pr * 0.12, (0, 0, pr * 0.94), trim_mat, 28, 0.0015, 1, hero_col)
    cap_top.parent = root

    planet_roots.append(root)
    planet_seam_ems.append((sem, seam_rgb))

# ---------------------------------------------------------------------------
# 10. Dynamic Localized Meridian & Eclipse Caustic Point Lights (Real Metal Reflections!)
# ---------------------------------------------------------------------------
def _add_point_light(name: str, loc: tuple[float, float, float], color: tuple[float, float, float], energy: float, radius: float = 0.05):
    ld = bpy.data.lights.new(name, "POINT")
    ld.color = color
    ld.energy = float(energy)
    ld.shadow_soft_size = float(radius)
    if hasattr(ld, "volume_factor"):
        ld.volume_factor = 0.0
    ob = bpy.data.objects.new(name, ld)
    hero_col.objects.link(ob)
    ob.location = Vector(loc)
    return ob, ld


# 3 localized caustic zone lights nestled beneath the +Y optical sapphire bridge (tracks 0..2, 3..5, 6..8)
_, mer_light_outer = _add_point_light("MeridianPtOuter", (0.0, 0.94, arch_bot_z(0.94) - 0.045), sk.hex_lin("#FFD492"), 0.0, radius=0.065)
_, mer_light_mid   = _add_point_light("MeridianPtMid",   (0.0, 0.64, arch_bot_z(0.64) - 0.045), sk.hex_lin("#D8EAFF"), 0.0, radius=0.065)
_, mer_light_inner = _add_point_light("MeridianPtInner", (0.0, 0.34, arch_bot_z(0.34) - 0.045), sk.hex_lin("#FFD492"), 0.0, radius=0.055)
# Crown eclipse halo light bursting cleanly on Frame 0 (t=0.0 == 36.0)
_, eclipse_light   = _add_point_light("EclipseBurstPt",  (0.0, 0.64, 0.68),                     sk.hex_lin("#FFD694"), 0.0, radius=0.140)

# ---------------------------------------------------------------------------
# 11. Horology Atelier Studio Lighting Rig (Theme 3 Swiss Watchmaker Noir)
# ---------------------------------------------------------------------------
# Classic Watch Studio Strip Tent + Left Cool / Right Warm Strips + Pin-Spot + Wall Graze + Dual Negative Fill
overhead_ob = sk.add_softbox_light(
    sc, "OverheadTent", (0.0, -1.25, 5.20), (0.0, 0.0, 0.24),
    energy=250, size_x=2.2, size_y=3.0, color=(0.98, 0.98, 1.0),
    spread_deg=58, gradient="LINEAR", visible_glossy=True,
)
left_cool_ob = sk.add_softbox_light(
    sc, "LeftCoolStrip", (-3.60, -1.20, 2.50), (0.0, 0.0, 0.28),
    energy=220, size_x=0.35, size_y=3.6, color=sk.hex_lin("#CBE2FF"),
    spread_deg=44, gradient="LINEAR", visible_glossy=True, receiver_collection=hero_col,
)
right_warm_ob = sk.add_softbox_light(
    sc, "RightWarmStrip", (3.60, 1.20, 2.50), (0.0, 0.0, 0.28),
    energy=210, size_x=0.35, size_y=3.6, color=sk.hex_lin("#FFD7A2"),
    spread_deg=44, gradient="LINEAR", visible_glossy=True, receiver_collection=hero_col,
)
pin_spot_ob = sk.add_spot_light(
    sc, "WarmPinSpot", (-1.30, -2.60, 4.40), (0.0, 0.15, 0.24),
    energy=360, color=sk.hex_lin("#FFD299"), spot_deg=32, spot_blend=0.52, radius=0.09, volume_factor=0.0,
)
sk.add_softbox_light(
    sc, "AtelierWallGraze", (0.0, 1.80, 5.80), (0.0, 3.60, 1.80),
    energy=155, size_x=5.6, size_y=0.55, color=sk.hex_lin("#B4C6DF"),
    spread_deg=38, gradient="NONE", visible_glossy=False, volume_factor=0.0,
    receiver_collection=wall_col,
)
# Dual matte-black negative fill studio cards carving crisp contrast bands into mirror platinum & gold spheres!
sk.add_negative_fill(sc, "NegFrontLeft",  (-2.85, -3.20, 1.45), (0.0, 0.0, 0.25), 3.0, 3.0)
sk.add_negative_fill(sc, "NegFrontRight", ( 2.85, -3.20, 1.45), (0.0, 0.0, 0.25), 3.0, 3.0)

# ---------------------------------------------------------------------------
# 12. True Seamless Periodic 36s Cinema Camera Rig (Frame 2160 == Frame 0!)
# ---------------------------------------------------------------------------
cam_rig = sk.CameraRig(sc, loc=(1.70, -5.20, 5.80), target=(0.0, 0.04, 0.24), lens=52.0, shift_y=0.032, fstop=3.2, blades=9)


def _eval_camera(t: float):
    """100% periodic (cos/sin) 36s horology camera orbit + gentle lens breathing (f(0) == f(36)!)."""
    u = 2.0 * math.pi * (t / DUR)
    # 3/4 oblique right (+18°) at Eclipse -> sweeps through center -> 3/4 left (-18°) at Triskelion & Half-Cycle -> back!
    az_deg = 18.0 * math.cos(u) - 10.0 * math.sin(u)
    elev_deg = 44.0 + 3.2 * math.cos(u)
    dist = 8.45 - 0.45 * math.cos(u)          # 8.00m intimate hero at Eclipse, 8.90m majestic wide at Half-Cycle
    lens = 50.0 + 2.2 * math.cos(u)           # subtle optical breathing (52.2mm <-> 47.8mm)
    fstop = 3.0 + 0.30 * math.cos(u)          # crisp dial, creamy fluted-wall bokeh

    target = (0.0, 0.04 * math.cos(u), 0.24)
    az = math.radians(az_deg)
    el = math.radians(elev_deg)
    horiz = dist * math.cos(el)
    cloc = (
        target[0] + horiz * math.sin(az),
        target[1] - horiz * math.cos(az),
        target[2] + dist * math.sin(el),
    )
    return cloc, target, lens, fstop


# ---------------------------------------------------------------------------
# 13. Frame Updater & Render Loop
# ---------------------------------------------------------------------------
COL_TICK_RUBY = np.array(sk.hex_lin("#E84858"), dtype=np.float64)
COL_TICK_GOLD = np.array(sk.hex_lin("#FFD482"), dtype=np.float64)
COL_ECLIPSE_GOLD = np.array(sk.hex_lin("#FFD68A"), dtype=np.float64)


def update_frame(fr: int) -> None:
    t = fr / float(FPS)
    u_cyc = t / DUR  # 0..1 exact cycle fraction

    # 1) Periodic seamless cinema camera pose & DOF
    cloc, tloc, lens, fstop = _eval_camera(t)
    cam_rig.cam.location = Vector(cloc)
    cam_rig.target.location = Vector(tloc)
    cam_rig.cam.data.lens = float(lens)
    cam_rig.cam.data.dof.aperture_fstop = float(fstop)

    # 2) Exposed slow-turning mechanical gear rings (exact tooth-symmetry integer turn over 36.0s!)
    #    72-tooth rings turn ±60° (12 teeth), 24-tooth balance gear turns -180° (12 teeth), 3-spoke cage turns +120°!
    outer_gear_in.rotation_euler  = (0.0, 0.0, -math.radians(60.0) * u_cyc)
    outer_gear_out.rotation_euler = (0.0, 0.0, +math.radians(60.0) * u_cyc)
    center_balance_gear.rotation_euler = (0.0, 0.0, +math.radians(180.0) * u_cyc)
    tourbillon_root.rotation_euler = (0.0, 0.0, -math.radians(120.0) * u_cyc)

    eb = float(ECLIPSE_BURST[fr])
    ten = float(CONVERGENCE_TENSION[fr])
    o2 = float(ORDER_2[fr])
    o3 = float(ORDER_3[fr])

    # 3) Diegetic 12-hour outer bezel countdown progress ticks + eclipse alignment halo ring!
    halo_em.inputs["Strength"].default_value = 0.08 + 0.45 * ten + 3.4 * eb
    for idx in range(12):
        val = float(BEZEL_TICKS[fr, idx])
        # Transition smoothly from deep glowing ruby ember -> warm molten ruby-gold on Eclipse burst!
        mix_g = min(1.0, max(0.0, eb * 0.85 + 0.25 * max(0.0, val - 0.5)))
        c_tk = COL_TICK_RUBY * (1.0 - mix_g) + COL_TICK_GOLD * mix_g
        tick_ems[idx].inputs["Color"].default_value = (float(c_tk[0]), float(c_tk[1]), float(c_tk[2]), 1.0)
        tick_ems[idx].inputs["Strength"].default_value = 0.06 + 1.55 * val

    # 4) Nine Turned Metallic Planets + Internal Optical Sapphire Meridian Chime Nodes!
    flashes = TRACK_FLASH[fr]
    for k in range(N_TRACKS):
        px = float(PLANET_XY[fr, k, 0])
        py = float(PLANET_XY[fr, k, 1])
        pz = TRACK_TOP_Z + float(PLANET_R[k]) - 0.0025  # cradled snugly inside recessed rose-gold track channel!
        phi = float(PLANET_PHI[fr, k])
        fl = float(flashes[k])

        planet_roots[k].location = (px, py, pz)
        # Smooth exact-integer rotation synced to orbital progress (Frame 2160 == Frame 0!)
        planet_roots[k].rotation_euler = (0.0, 0.0, -phi)

        # Glowing equatorial seam surges cleanly on meridian crossing & Eclipse burst!
        s_em, s_rgb = planet_seam_ems[k]
        s_col = np.array(s_rgb, dtype=np.float64) * (1.0 - 0.55 * eb) + COL_ECLIPSE_GOLD * (0.55 * eb)
        s_em.inputs["Color"].default_value = (float(s_col[0]), float(s_col[1]), float(s_col[2]), 1.0)
        s_em.inputs["Strength"].default_value = 0.22 + 3.4 * fl + 1.4 * eb

        # Internal Optical Sapphire chime node: 100% transparent when unlit (ZERO dark sticks!)
        n_em, n_fac, n_rgb = sapphire_node_ems[k]
        glow = 3.6 * fl + 1.8 * eb
        n_col = np.array(n_rgb, dtype=np.float64) * (1.0 - 0.60 * eb) + COL_ECLIPSE_GOLD * (0.60 * eb)
        n_em.inputs["Color"].default_value = (float(n_col[0]), float(n_col[1]), float(n_col[2]), 1.0)
        n_em.inputs["Strength"].default_value = glow
        if n_fac is not None:
            n_fac.default_value = float(min(1.0, fl * 1.55 + eb * 1.1))

    # 5) Dynamic Localized Caustic Lights & Subtle Symmetry Accent Boost!
    f_out = float(np.max(flashes[0:3]))
    f_mid = float(np.max(flashes[3:6]))
    f_in  = float(np.max(flashes[6:9]))
    mer_light_outer.energy = 10.5 * f_out + 8.0 * eb
    mer_light_mid.energy   = 10.5 * f_mid + 10.0 * eb
    mer_light_inner.energy =  9.5 * f_in  + 8.0 * eb
    eclipse_light.energy   = 26.0 * eb + 4.5 * ten

    # Subtle watchmaker pin-spot & warm rim lift on Eclipse Burst & major geometric symmetries
    sym_lift = max(eb, 0.35 * max(0.0, o2 - 0.75) * 4.0, 0.25 * max(0.0, o3 - 0.80) * 5.0)
    pin_spot_ob.data.energy = 355.0 + 115.0 * sym_lift
    right_warm_ob.data.energy = 205.0 + 75.0 * eb + 25.0 * ten


def parse_frames(spec: str) -> list[int]:
    if spec == "auto":
        if MODE == "stills":
            # 6 iconic narrative story beats across the 36.0s true seamless loop!
            beats_s = [
                0.00,   # Still 1 (f=0000): Eclipse Burst (All 9 Unison blazing on +Y Sapphire Meridian!)
                5.00,   # Still 2 (f=0300): Rippling Wave Arc
                12.00,  # Still 3 (f=0720): 3-Arm Triskelion Symmetry
                18.00,  # Still 4 (f=1080): Half-Cycle Opposing Split (5 Platinum +Y vs 4 Gold -Y!)
                31.00,  # Still 5 (f=1860): Tense Near-Convergence Spiral
                35.80,  # Still 6 (f=2148): Milliseconds Before Eclipse!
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
print(f"[orrery_v2/scene] mode={MODE} spp={SPP_ARG} scale={SCALE_ARG}% rendering {len(frames_to_render)} frames...", flush=True)

for idx, fr in enumerate(frames_to_render):
    out_png = os.path.join(OUT_DIR, f"still_{idx+1:02d}_f{fr:04d}.png" if MODE == "stills" else f"f_{fr:04d}.png")
    if os.path.exists(out_png) and os.path.getsize(out_png) > 0:
        print(f"skip existing {os.path.basename(out_png)}", flush=True)
        continue
    update_frame(fr)
    sc.render.filepath = out_png
    bpy.ops.render.render(write_still=True)
    print(f"rendered {os.path.basename(out_png)} (t={fr/FPS:.2f}s)", flush=True)
