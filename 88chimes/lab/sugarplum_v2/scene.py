"""Blender 4.5.5 LTS Cycles OptiX + OIDN GPU scene for `sugarplum_v2`
("The Fabergé Clockwork Celesta Tower" — Pyotr Ilyich Tchaikovsky,
 *Dance of the Sugar Plum Fairy* from *The Nutcracker*, Op. 71, 1892, Public Domain).

Theme 3: Horology Atelier (Swiss Watchmaker Noir — Brushed Grade-5 Titanium +
18k Rose Gold *anglage* + Optical Sapphire + Synthetic Pigeon-Blood Ruby Bearings + Oiled Walnut).

    blender.exe -b --factory-startup --python-exit-code 1 -P scene.py -- <sim.npz> <out_dir> <mode> [frames] [spp] [scale]

Modes:
    stills — renders 6 iconic story-beat stills (1440x2560, 128 spp, OIDN GPU, MB off):
               1. Frame 0063 (t= 1.05s): Act I  — Iconic Celesta Hook Macro (Sapphire Icicles & Crown)
               2. Frame 0489 (t= 8.15s): Act I  — Exposed Titanium Deck, Meshing Gears & Phrase A2 Peak
               3. Frame 0807 (t=13.45s): Act II — Mechanical Clutch Engaged & Twin Orbs Awaken
               4. Frame 1467 (t=24.45s): Act II — Pre-Cadenza Tension Peak (98% Wound Ruby-Gold Crown)
               5. Frame 1674 (t=27.90s): Act III — Wide-Open Ruby Iris & 32nd-Note Cadenza Waterfall!
               6. Frame 2145 (t=35.75s): Finale — Full-Tower E-Minor Fabergé Bell Chord Radiance!
    rough  — fast motion preview (34% res, 16 spp, 30 fps)
    final  — museum-grade 60fps frames (1440x2560, 96 spp, OIDN GPU, AgX, Bloom glare)

Architecture (Swiss Haute Horlogerie — Zero Floating Primitives, Zero Overlaps):
    - Fading oiled-walnut horologist's desk + perpendicular fluted dark-slate gallery wall (rot_z_deg=0.0)
    - Stepped oiled-walnut & 18k rose-gold shadow-gap plinth with 8 heat-blued corner micro-bolts
    - Lower Tier: Recessed Côtes de Genève Grade-5 Titanium movement deck carrying 5 real meshing
                  procedural involute-style 18k rose-gold & satin-brass gears with synthetic
                  pigeon-blood ruby jewel bearings, heat-blued micro-screws, a physically pivoting
                  mechanical clutch arm, and 8 dark-bronze bass pizzicato/bass-clarinet resonators
                  struck by a turned antique-bronze orb (anisotropy=0.0!)
    - Middle Tier: Twin fluted titanium & rose-gold columns supporting a curved symmetrical arch of
                   16 graduated faceted Optical Sapphire icicle-celesta chimes (IOR 1.77, 265nm
                   cobalt AR coat, rose-gold suspension crowns, `transparent_when_idle=True`
                   champagne-gold internal light cores!) struck by agile turned Mirror Platinum
                   & 18k Rose-Gold orbs (`anisotropy=0.0` — zero polar pinch!)
    - Upper Crown: Rotating 18k rose-gold Tourbillon Escapement Ring + 60-tooth brass perimeter
                   gear + 12 diegetic ruby-and-gold tension indicator jewels winding cleanly to
                   100% + diegetic 8-petal ruby-jeweled mechanical iris unlocking at t=25.00s to
                   unveil a cut Optical Sapphire sunburst crown core & golden cadenza cascade!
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

T_CLUTCH = float(d["t_clutch"])
T_CADENZA = float(d["t_cadenza"])
T_REPRISE = float(d["t_reprise"])
T_FINALE = float(d["t_finale"])

CHIME_X = d["chime_x"]
CHIME_Y = d["chime_y"]
CHIME_LEN = d["chime_len"]
CHIME_Z_TOP = d["chime_z_top"]
CHIME_Z_MID = d["chime_z_mid"]
N_CHIMES = len(CHIME_X)

BASS_X = d["bass_x"]
BASS_Y = d["bass_y"]
BASS_H = d["bass_h"]
N_BASS = len(BASS_X)

ORB1_POS = d["orb1_pos"]
ORB2_POS = d["orb2_pos"]
ORB2_VIS = d["orb2_vis"]
BASS_ORB_POS = d["bass_orb_pos"]

CHIME_GLOW = d["chime_glow"]
CHIME_SWAY = d["chime_sway"]
BASS_GLOW = d["bass_glow"]
BASS_RECOIL = d["bass_recoil"]

GEAR_ANGLE = d["gear_angle"]
CLUTCH_ENGAGE = d["clutch_engage"]
CLUTCH_FLASH = d["clutch_flash"]
TENSION = d["tension"]
TENSION_TICKS = d["tension_ticks"]
IRIS_OPEN = d["iris_open"]
IRIS_FLASH = d["iris_flash"]
FINALE_BURST = d["finale_burst"]
WARMTH = d["warmth"]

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
if MODE == "final":
    sc.cycles.diffuse_bounces = 2
    sc.cycles.adaptive_threshold = 0.018
    sc.cycles.sample_clamp_indirect = 6.5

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
    cam_bg_bottom=(0.0018, 0.0018, 0.0026),
    cam_bg_top=(0.0085, 0.0095, 0.0145),
    vignette_min=0.32,
)

# ---------------------------------------------------------------------------
# 2. Museum-Grade Theme 3 Materials (Horology Atelier — Swiss Watchmaker Noir)
# ---------------------------------------------------------------------------
m_walnut = sk.mat_oiled_walnut("HorologyWalnut", scale=0.78)
m_slate = sk.mat_cleft_slate("HorologyBackdropSlate")

# Recessed Côtes de Genève brushed Grade-5 Titanium movement deck & structural plates
m_titanium = sk.mat_brushed_metal(
    "Grade5Titanium",
    fresnel_type="PHYSICAL_CONDUCTOR",
    ior_rgb=(1.80, 1.75, 1.65),
    ext_rgb=(2.85, 2.70, 2.50),
    r_min=0.19,
    r_max=0.30,
    edge_polish_r=0.065,
    anisotropy=0.82,
    cotes_de_geneve=True,
    radial_tangent=False,
)

# Linear brushed Grade-5 Titanium for fluted columns, bridges & arch backing
m_titanium_struct = sk.mat_brushed_metal(
    "Grade5TitaniumStruct",
    fresnel_type="PHYSICAL_CONDUCTOR",
    ior_rgb=(1.80, 1.75, 1.65),
    ext_rgb=(2.85, 2.70, 2.50),
    r_min=0.18,
    r_max=0.28,
    edge_polish_r=0.06,
    anisotropy=0.58,
    cotes_de_geneve=False,
    radial_tangent=False,
)

# 18k Rose Gold — radial brushed variant for circular gears, bezels & suspension crowns
m_rosegold_rad = sk.mat_brushed_metal(
    "RoseGold18kRadial",
    fresnel_type="F82",
    base_rgb=sk.hex_lin("#E09C7A"),
    edge_rgb=(0.95, 0.72, 0.58),
    r_min=0.15,
    r_max=0.22,
    edge_polish_r=0.042,
    anisotropy=0.72,
    radial_tangent=True,
)

# 18k Rose Gold — linear brushed variant for pillars, arch trim, iris petals & clutch arm
m_rosegold_lin = sk.mat_brushed_metal(
    "RoseGold18kStruct",
    fresnel_type="F82",
    base_rgb=sk.hex_lin("#E09C7A"),
    edge_rgb=(0.95, 0.72, 0.58),
    r_min=0.14,
    r_max=0.21,
    edge_polish_r=0.042,
    anisotropy=0.52,
    radial_tangent=False,
)

# Chamfered Satin Horology Brass for meshing secondary drive gears & 60-tooth crown ring
m_brass_gear = sk.mat_brushed_metal(
    "HorologySatinBrass",
    fresnel_type="F82",
    base_rgb=sk.hex_lin("#DFBC72"),
    edge_rgb=sk.hex_lin("#F5E2B8"),
    r_min=0.16,
    r_max=0.24,
    edge_polish_r=0.052,
    anisotropy=0.72,
    radial_tangent=True,
)

# Dark Antique Horology Bronze for lower bass pizzicato & bass-clarinet resonator bars
m_dark_bronze = sk.mat_brushed_metal(
    "HorologyDarkBronze",
    fresnel_type="F82",
    base_rgb=sk.hex_lin("#8B643E"),
    edge_rgb=sk.hex_lin("#D0A978"),
    r_min=0.18,
    r_max=0.28,
    edge_polish_r=0.070,
    anisotropy=0.66,
    radial_tangent=False,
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

# Turned metallic Hero Orb materials: STRICTLY anisotropy=0.0 & radial_tangent=False (zero polar pinch!)
m_orb_plat = sk.mat_brushed_metal(
    "OrbMirrorPlatinum",
    fresnel_type="F82",
    base_rgb=sk.hex_lin("#DCE6F2"),
    edge_rgb=(0.95, 0.98, 1.0),
    r_min=0.038,
    r_max=0.082,
    edge_polish_r=0.024,
    anisotropy=0.0,
    bump_strength=0.004,
    radial_tangent=False,
)
m_orb_rosegold = sk.mat_brushed_metal(
    "OrbRoseGold18k",
    fresnel_type="F82",
    base_rgb=sk.hex_lin("#E8A784"),
    edge_rgb=sk.hex_lin("#FFE6D2"),
    r_min=0.058,
    r_max=0.105,
    edge_polish_r=0.028,
    anisotropy=0.0,
    bump_strength=0.005,
    radial_tangent=False,
)
m_orb_bronze = sk.mat_brushed_metal(
    "OrbAntiqueBronze",
    fresnel_type="F82",
    base_rgb=sk.hex_lin("#AD8252"),
    edge_rgb=sk.hex_lin("#E8C89C"),
    r_min=0.085,
    r_max=0.135,
    edge_polish_r=0.035,
    anisotropy=0.0,
    bump_strength=0.005,
    radial_tangent=False,
)

# Optical Sapphire crystal (IOR 1.77, 265nm cobalt AR coat, transparent shadow bypass!)
m_sapphire = sk.mat_optical_crystal(
    "OpticalSapphire",
    vol_rgb=sk.hex_lin("#E4EFFC"),
    vol_density=0.92,
    ior=1.77,
    r_top=0.012,
    r_bot=0.034,
    thin_film_nm=265.0,
    thin_film_ior=1.38,
    frost_z_grad=False,
)

# Synthetic Pigeon-Blood Ruby (gear axle bearings, bezel jewel cups, iris cabochons, finial crown)
m_ruby = sk.mat_optical_crystal(
    "SyntheticRuby",
    vol_rgb=sk.hex_lin("#A61632"),
    vol_density=24.0,
    ior=1.77,
    r_top=0.016,
    r_bot=0.026,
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
    """Dynamic emission material; when `transparent_when_idle=True`, 100% invisible inside crystal when unlit!"""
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
# 3. Precision Swiss Horology Procedural Geometry Builders
# ---------------------------------------------------------------------------

def _shade_smooth_angle(ob: bpy.types.Object, angle_deg: float = 35.0) -> None:
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    try:
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angle_deg), keep_sharp_edges=True)
    except Exception:
        ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    ob.select_set(False)


def _make_beveled_annulus(
    name: str,
    r_in: float,
    r_out: float,
    depth: float,
    loc: tuple[float, float, float],
    mat: bpy.types.Material,
    segs: int = 96,
    bevel_w: float = 0.0035,
    segments: int = 2,
    rot_euler: tuple[float, float, float] = (0.0, 0.0, 0.0),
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
        bm.faces.new((a1, b1, b2, a2))
        bm.faces.new((a2, b2, b3, a3))
        bm.faces.new((a3, b3, b0, a0))
        bm.faces.new((a0, b0, b1, a1))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel_w > 0.0:
        rim_edges = []
        for e in bm.edges:
            va, vb = e.verts[0].co, e.verts[1].co
            if abs(va.z - vb.z) < 1e-4:
                if abs(math.hypot(va.x, va.y) - math.hypot(vb.x, vb.y)) < 1e-3:
                    rim_edges.append(e)
        if rim_edges:
            bmesh.ops.bevel(
                bm, geom=rim_edges, offset=float(bevel_w), segments=int(segments),
                profile=0.58, affect="EDGES", clamp_overlap=True,
            )

    me = bpy.data.meshes.new(name + "_M")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    hero_col.objects.link(ob)
    ob.location = Vector(loc)
    ob.rotation_euler = rot_euler
    ob.data.materials.append(mat)
    _shade_smooth_angle(ob, 38.0)
    return ob


def _make_involute_spoked_gear(
    name: str,
    r_hub_out: float,
    r_rim_in: float,
    r_root: float,
    r_tip: float,
    n_teeth: int,
    n_spokes: int,
    depth: float,
    loc: tuple[float, float, float],
    mat_gear: bpy.types.Material,
    mat_spoke: bpy.types.Material,
    mat_ruby: bpy.types.Material,
    mat_blued: bpy.types.Material,
    ruby_r: float = 0.032,
    bevel_w: float = 0.0018,
    rot_euler: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> bpy.types.Object:
    """Real procedural involute-style watchmaking toothed gear + spokes + ruby axle bearing!"""
    root = bpy.data.objects.new(name + "_Root", None)
    hero_col.objects.link(root)
    root.location = Vector(loc)
    root.rotation_euler = rot_euler

    # 1) Precision toothed gear rim with 6 angular stations per tooth (tapered involute flank!)
    bm = bmesh.new()
    hz = 0.5 * depth
    da = (2.0 * math.pi) / n_teeth
    r_mid = 0.5 * (r_root + r_tip)
    # (angular_fraction, radius) -> realistic curved involute flank profile!
    tooth_prof = (
        (0.00, r_root),
        (0.24, r_root),
        (0.32, r_mid),
        (0.39, r_tip),
        (0.61, r_tip),
        (0.68, r_mid),
        (0.76, r_root),
    )
    prof_in, prof_out = [], []
    for i in range(n_teeth):
        a0 = i * da
        for fr, r_o in tooth_prof:
            ang = a0 + fr * da
            ca, sa = math.cos(ang), math.sin(ang)
            prof_in.append((r_rim_in * ca, r_rim_in * sa))
            prof_out.append((r_o * ca, r_o * sa))

    n_pts = len(prof_in)
    ring_verts = []
    for k in range(n_pts):
        xi, yi = prof_in[k]
        xo, yo = prof_out[k]
        ring_verts.append((
            bm.verts.new((xi, yi, -hz)),
            bm.verts.new((xo, yo, -hz)),
            bm.verts.new((xo, yo, +hz)),
            bm.verts.new((xi, yi, +hz)),
        ))
    for k in range(n_pts):
        a0, a1, a2, a3 = ring_verts[k]
        b0, b1, b2, b3 = ring_verts[(k + 1) % n_pts]
        bm.faces.new((a1, b1, b2, a2))
        bm.faces.new((a2, b2, b3, a3))
        bm.faces.new((a3, b3, b0, a0))
        bm.faces.new((a0, b0, b1, a1))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    if bevel_w > 0.0:
        min_span = max(0.012, (r_root - r_rim_in) * 0.55)
        perim_edges = [
            e for e in bm.edges
            if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-4
            and abs(math.hypot(e.verts[0].co.x, e.verts[0].co.y) - math.hypot(e.verts[1].co.x, e.verts[1].co.y)) < min_span
        ]
        if perim_edges:
            bmesh.ops.bevel(
                bm, geom=perim_edges, offset=float(bevel_w), segments=2,
                profile=0.58, affect="EDGES", clamp_overlap=True,
            )

    me = bpy.data.meshes.new(name + "_Rim_M")
    bm.to_mesh(me)
    bm.free()
    rim_ob = bpy.data.objects.new(name + "_Rim", me)
    hero_col.objects.link(rim_ob)
    rim_ob.data.materials.append(mat_gear)
    _shade_smooth_angle(rim_ob, 36.0)
    rim_ob.parent = root

    # 2) Skeletonized radial watchmaker spokes connecting hub to toothed rim
    if n_spokes > 0 and r_rim_in > r_hub_out + 0.01:
        spoke_len = (r_rim_in - r_hub_out) + 0.018
        spoke_mid = 0.5 * (r_rim_in + r_hub_out)
        spoke_w = max(0.014, min(0.028, r_hub_out * 0.34))
        for sp in range(n_spokes):
            ang = (2.0 * math.pi * sp) / n_spokes
            sx, sy = spoke_mid * math.cos(ang), spoke_mid * math.sin(ang)
            s_ob = sk.make_beveled_box(
                sc, f"{name}_Spoke_{sp}", (spoke_len, spoke_w, depth * 0.68),
                (sx, sy, 0.0), mat_spoke, bevel_w=0.0018, segments=2, collection=hero_col,
            )
            s_ob.rotation_euler = (0.0, 0.0, ang)
            s_ob.parent = root

        # 3) Stepped central rose-gold hub collar + pigeon-blood ruby bearing + blued micro-screws!
        hub = sk.make_beveled_cylinder(
            sc, f"{name}_Hub", r_hub_out, depth * 1.25, (0.0, 0.0, depth * 0.10),
            mat_spoke, verts=36, bevel_w=0.0025, segments=2, collection=hero_col,
        )
        hub.parent = root

        # Synthetic Pigeon-Blood Ruby bearing seated cleanly in hub chaton
        if ruby_r > 0.0:
            chaton = sk.make_beveled_cylinder(
                sc, f"{name}_Chaton", ruby_r * 1.26, depth * 0.55, (0.0, 0.0, depth * 0.72),
                mat_gear, verts=32, bevel_w=0.0018, segments=2, collection=hero_col,
            )
            chaton.parent = root
            jewel = sk.make_beveled_cylinder(
                sc, f"{name}_RubyBearing", ruby_r, depth * 0.65, (0.0, 0.0, depth * 0.88),
                mat_ruby, verts=32, bevel_w=0.0028, segments=2, collection=hero_col,
            )
            jewel.parent = root

            # Heat-blued retaining micro-screws seated around the hub flange
            if r_hub_out > ruby_r * 1.65:
                r_scr = 0.5 * (r_hub_out + ruby_r * 1.26)
                for bs_i in range(min(n_spokes, 4)):
                    ang_s = (2.0 * math.pi * bs_i) / min(n_spokes, 4) + math.pi / max(1, n_spokes)
                    scr = sk.make_beveled_cylinder(
                        sc, f"{name}_Bolt_{bs_i}", 0.007, 0.008,
                        (r_scr * math.cos(ang_s), r_scr * math.sin(ang_s), depth * 0.76),
                        mat_blued, verts=14, bevel_w=0.0012, segments=1, collection=hero_col,
                    )
                    scr.parent = root

    return root


def _make_sapphire_icicle(
    name: str,
    length: float,
    r_top: float,
    r_waist: float,
    r_tip: float,
    loc: tuple[float, float, float],
    mat: bpy.types.Material,
    sides: int = 8,
) -> bpy.types.Object:
    """Faceted octagonal Optical Sapphire icicle-celesta chime with crisp lapidary crown & tapered point."""
    bm = bmesh.new()
    # Local Z runs from +0.5*length (top seated inside rose-gold ferrule) down to -0.5*length (icicle point!)
    ht = 0.5 * length
    # 5 axial lapidary stations: top bevel -> upper shaft -> lower taper -> crystal point!
    z_levels = (
        (+ht,              r_top * 0.84),
        (+ht - 0.016,      r_top),
        (-ht + 0.14 * length, r_waist),
        (-ht + 0.025,      r_tip * 1.35),
        (-ht,              r_tip * 0.25),
    )
    rings = []
    for zl, rad in z_levels:
        ring = []
        for i in range(sides):
            ang = (2.0 * math.pi * i) / sides + (math.pi / sides)
            ring.append(bm.verts.new((rad * math.cos(ang), rad * math.sin(ang), zl)))
        rings.append(ring)

    for r_i in range(len(rings) - 1):
        r0, r1 = rings[r_i], rings[r_i + 1]
        for j in range(sides):
            jn = (j + 1) % sides
            bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
    # Top & bottom crystal facet caps
    bm.faces.new(rings[0])
    bm.faces.new(list(reversed(rings[-1])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    # Crisp micro-chamfer on the crystal ridges so optical specular lines catch the rim softboxes!
    bmesh.ops.bevel(
        bm, geom=list(bm.edges), offset=0.0014, segments=1,
        profile=0.5, affect="EDGES", clamp_overlap=True,
    )

    me = bpy.data.meshes.new(name + "_M")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    hero_col.objects.link(ob)
    ob.location = Vector(loc)
    ob.data.materials.append(mat)
    # Keep facets razor-crisp (low smooth angle!) so icicles sparkle like cut sapphire!
    _shade_smooth_angle(ob, 18.0)
    return ob


def _make_curved_gantry_beam(
    name: str,
    x0: float,
    x1: float,
    y_fn,
    z_fn,
    half_y: float,
    height_z: float,
    chamfer: float,
    mat: bpy.types.Material,
    segs_x: int = 56,
) -> bpy.types.Object:
    """Sculpted chamfered octagonal-section horological beam sweeping gracefully in X/Y/Z."""
    bm = bmesh.new()
    xs = np.linspace(x0, x1, segs_x + 1)
    hy = float(half_y)
    hz = 0.5 * float(height_z)
    ch = min(float(chamfer), hy * 0.45, hz * 0.45)
    prof = [
        (-hy + ch, -hz),
        (+hy - ch, -hz),
        (+hy,      -hz + ch),
        (+hy,      +hz - ch),
        (+hy - ch, +hz),
        (-hy + ch, +hz),
        (-hy,      +hz - ch),
        (-hy,      -hz + ch),
    ]
    n_p = len(prof)
    rings = []
    for x in xs:
        xf = float(x)
        yc = float(y_fn(xf))
        zc = float(z_fn(xf))
        rings.append([bm.verts.new((xf, yc + py, zc + pz)) for py, pz in prof])

    for i in range(segs_x):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(n_p):
            jn = (j + 1) % n_p
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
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


def _make_iris_petal(
    name: str,
    length: float,
    width: float,
    thick: float,
    mat_metal: bpy.types.Material,
    mat_ruby: bpy.types.Material,
    pivot_loc: tuple[float, float, float],
    base_angle_rad: float,
) -> bpy.types.Object:
    """Sculpted Fabergé curved 18k rose-gold mechanical iris petal inlaid with a pigeon-blood ruby."""
    pivot = bpy.data.objects.new(name + "_Pivot", None)
    hero_col.objects.link(pivot)
    pivot.location = Vector(pivot_loc)

    # Local +X sweeps inward from pivot toward iris center; thickness lies along local Y!
    bm = bmesh.new()
    hy = 0.5 * thick
    # Elegant pointed leaf/petal contour in local (X, Z)
    contour = [
        (0.00,          -0.28 * width),
        (0.28 * length, -0.52 * width),
        (0.72 * length, -0.36 * width),
        (1.00 * length,  0.00),
        (0.76 * length, +0.26 * width),
        (0.26 * length, +0.34 * width),
        (0.00,          +0.24 * width),
    ]
    n_c = len(contour)
    front_v = [bm.verts.new((px, -hy, pz)) for px, pz in contour]
    back_v = [bm.verts.new((px, +hy, pz)) for px, pz in contour]
    bm.faces.new(front_v)
    bm.faces.new(list(reversed(back_v)))
    for i in range(n_c):
        in_ = (i + 1) % n_c
        bm.faces.new((front_v[i], back_v[i], back_v[in_], front_v[in_]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.bevel(
        bm, geom=list(bm.edges), offset=0.0022, segments=2,
        profile=0.58, affect="EDGES", clamp_overlap=True,
    )

    me = bpy.data.meshes.new(name + "_Blade_M")
    bm.to_mesh(me)
    bm.free()
    blade = bpy.data.objects.new(name + "_Blade", me)
    hero_col.objects.link(blade)
    blade.data.materials.append(mat_metal)
    _shade_smooth_angle(blade, 34.0)
    blade.parent = pivot

    # Pivot pin & inlaid pigeon-blood ruby teardrop cabochon seated on the front face of each blade!
    pin = sk.make_beveled_cylinder(
        sc, f"{name}_Pin", 0.012, thick * 1.45, (0.015, 0.0, 0.0),
        m_blued, verts=16, bevel_w=0.0015, segments=1, collection=hero_col,
    )
    pin.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    pin.parent = pivot

    chaton = sk.make_beveled_cylinder(
        sc, f"{name}_RubyCup", 0.022, 0.010, (0.48 * length, -hy - 0.003, -0.06 * width),
        mat_metal, verts=24, bevel_w=0.0018, segments=2, collection=hero_col,
    )
    chaton.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    chaton.parent = pivot

    ruby_gem = sk.make_beveled_cylinder(
        sc, f"{name}_RubyGem", 0.016, 0.012, (0.48 * length, -hy - 0.007, -0.06 * width),
        mat_ruby, verts=24, bevel_w=0.0026, segments=2, collection=hero_col,
    )
    ruby_gem.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    ruby_gem.parent = pivot

    pivot.rotation_euler = (0.0, base_angle_rad, 0.0)
    return pivot


def _make_luxury_orb(
    name: str,
    radius: float,
    mat_body: bpy.types.Material,
    seam_rgb: tuple[float, float, float],
    mat_cap: bpy.types.Material,
):
    """Turned luxury metallic sphere (anisotropy=0.0 — zero polar pinch!) + glowing equatorial seam."""
    root = bpy.data.objects.new(name + "_Root", None)
    hero_col.objects.link(root)

    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=32, radius=float(radius))
    me = bpy.data.meshes.new(f"{name}_Body_M")
    bm.to_mesh(me)
    bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    body = bpy.data.objects.new(f"{name}_Body", me)
    hero_col.objects.link(body)
    body.data.materials.append(mat_body)
    body.parent = root

    sm, sem, _ = _make_dynamic_emission_mat(f"{name}_SeamMat", seam_rgb, 0.35, transparent_when_idle=False)
    seam = sk.make_beveled_cylinder(
        sc, f"{name}_Seam", radius * 1.024, radius * 0.145, (0, 0, 0),
        sm, verts=44, bevel_w=0.0012, segments=1, collection=hero_col,
    )
    seam.rotation_euler = (math.radians(16.0), math.radians(-12.0), 0.0)
    seam.parent = root

    cap = sk.make_beveled_cylinder(
        sc, f"{name}_PoleCap", radius * 0.34, radius * 0.12, (0, 0, radius * 0.94),
        mat_cap, verts=28, bevel_w=0.0014, segments=1, collection=hero_col,
    )
    cap.parent = root
    return root, sem


# ---------------------------------------------------------------------------
# 4. Architectural Atelier Set: Fading Oiled-Walnut Desk + Perpendicular Fluted Wall
# ---------------------------------------------------------------------------
sk.make_fading_floor(sc, m_walnut, size=44.0, z=0.0, fade_in=3.8, fade_out=11.0)
# Perpendicular fluted dark-slate gallery wall facing -Y cleanly behind the tower!
sk.make_fluted_backdrop(
    sc,
    m_slate,
    center=(0.0, 3.70, 2.70),
    rot_z_deg=0.0,
    n_ribs=36,
    rib_w=0.24,
    height=7.8,
    collection=wall_col,
)

# ---------------------------------------------------------------------------
# 5. Stepped Oiled-Walnut & 18k Rose-Gold Plinth + Côtes de Genève Titanium Deck
# ---------------------------------------------------------------------------
DECK_Z = 0.240

sk.make_beveled_box(sc, "PlinthLower", (2.64, 1.66, 0.094), (0.0, 0.0, 0.047), m_walnut, bevel_w=0.012, segments=3, collection=hero_col)
sk.make_beveled_box(sc, "PlinthRoseReveal", (2.46, 1.48, 0.024), (0.0, 0.0, 0.106), m_rosegold_lin, bevel_w=0.004, segments=2, collection=hero_col)
sk.make_beveled_box(sc, "PlinthUpper", (2.40, 1.42, 0.088), (0.0, 0.0, 0.162), m_walnut, bevel_w=0.010, segments=3, collection=hero_col)

# 8 Heat-blued steel corner micro-bolts seated in rose-gold grommets on the oiled-walnut plinth lip
for bx in (-1.12, +1.12):
    for by in (-0.63, +0.63):
        sk.make_beveled_cylinder(sc, f"PlinthGrom_{bx:+.2f}_{by:+.2f}", 0.024, 0.008, (bx, by, 0.208), m_rosegold_rad, 24, 0.002, 1, hero_col)
        sk.make_beveled_cylinder(sc, f"PlinthBolt_{bx:+.2f}_{by:+.2f}", 0.014, 0.012, (bx, by, 0.213), m_blued, 20, 0.002, 1, hero_col)

# Recessed Côtes de Genève Grade-5 Titanium Movement Deck (top cleanly at DECK_Z = 0.240m!)
sk.make_beveled_box(sc, "TitaniumMovementDeck", (2.14, 1.20, 0.036), (0.0, 0.0, DECK_Z - 0.018), m_titanium, bevel_w=0.004, segments=2, collection=hero_col)

# Chamfered 18k Rose-Gold Bezel Frame enclosing the Titanium Movement Deck (4 mitered bars, zero Z-fight!)
sk.make_beveled_box(sc, "DeckFrameFront", (2.22, 0.052, 0.048), (0.0, -0.605, 0.230), m_rosegold_lin, bevel_w=0.005, segments=2, collection=hero_col)
sk.make_beveled_box(sc, "DeckFrameBack",  (2.22, 0.052, 0.048), (0.0, +0.605, 0.230), m_rosegold_lin, bevel_w=0.005, segments=2, collection=hero_col)
sk.make_beveled_box(sc, "DeckFrameLeft",  (0.052, 1.18, 0.048), (-1.084, 0.0, 0.230), m_rosegold_lin, bevel_w=0.005, segments=2, collection=hero_col)
sk.make_beveled_box(sc, "DeckFrameRight", (0.052, 1.18, 0.048), (+1.084, 0.0, 0.230), m_rosegold_lin, bevel_w=0.005, segments=2, collection=hero_col)

# ---------------------------------------------------------------------------
# 6. LOWER TIER: Exposed Horizontal Meshing Involute Gear Train + Clutch + 8 Bronze Bars
# ---------------------------------------------------------------------------
GEAR_Y = 0.060
GEAR_Z = DECK_Z + 0.018

# Exact pitch-circle meshing module m = 0.0165m:
#   Gear A (36T, R=0.297) <-> Gear B/C (24T, R=0.198, x=±0.495) <-> Gear D/E (16T, R=0.132, x=±0.825)
gear_a = _make_involute_spoked_gear(
    "GearMainBarrel_36T", r_hub_out=0.095, r_rim_in=0.228, r_root=0.279, r_tip=0.312,
    n_teeth=36, n_spokes=6, depth=0.022, loc=(0.0, GEAR_Y, GEAR_Z),
    mat_gear=m_rosegold_rad, mat_spoke=m_rosegold_lin, mat_ruby=m_ruby, mat_blued=m_blued, ruby_r=0.042,
)
gear_b = _make_involute_spoked_gear(
    "GearDriveLeft_24T", r_hub_out=0.068, r_rim_in=0.146, r_root=0.181, r_tip=0.213,
    n_teeth=24, n_spokes=4, depth=0.022, loc=(-0.495, GEAR_Y, GEAR_Z),
    mat_gear=m_brass_gear, mat_spoke=m_rosegold_lin, mat_ruby=m_ruby, mat_blued=m_blued, ruby_r=0.030,
)
gear_c = _make_involute_spoked_gear(
    "GearDriveRight_24T", r_hub_out=0.068, r_rim_in=0.146, r_root=0.181, r_tip=0.213,
    n_teeth=24, n_spokes=4, depth=0.022, loc=(+0.495, GEAR_Y, GEAR_Z),
    mat_gear=m_brass_gear, mat_spoke=m_rosegold_lin, mat_ruby=m_ruby, mat_blued=m_blued, ruby_r=0.030,
)
gear_d = _make_involute_spoked_gear(
    "GearPinionLeft_16T", r_hub_out=0.046, r_rim_in=0.088, r_root=0.116, r_tip=0.146,
    n_teeth=16, n_spokes=3, depth=0.022, loc=(-0.825, GEAR_Y, GEAR_Z),
    mat_gear=m_rosegold_rad, mat_spoke=m_rosegold_lin, mat_ruby=m_ruby, mat_blued=m_blued, ruby_r=0.022,
)
gear_e = _make_involute_spoked_gear(
    "GearPinionRight_16T", r_hub_out=0.046, r_rim_in=0.088, r_root=0.116, r_tip=0.146,
    n_teeth=16, n_spokes=3, depth=0.022, loc=(+0.825, GEAR_Y, GEAR_Z),
    mat_gear=m_rosegold_rad, mat_spoke=m_rosegold_lin, mat_ruby=m_ruby, mat_blued=m_blued, ruby_r=0.022,
)

# Sculpted Horological Bridge Bar spanning behind the gear axles (anchors axles cleanly to deck!)
sk.make_beveled_box(sc, "GearTrainBridgeBack", (1.84, 0.065, 0.020), (0.0, GEAR_Y + 0.365, DECK_Z + 0.012), m_titanium_struct, bevel_w=0.003, segments=2, collection=hero_col)
for gx in (-0.825, -0.495, 0.0, +0.495, +0.825):
    sk.make_beveled_cylinder(sc, f"DeckBridgeBolt_{gx:+.2f}", 0.011, 0.012, (gx, GEAR_Y + 0.365, DECK_Z + 0.023), m_blued, 16, 0.0018, 1, hero_col)

# Mechanical Gear Clutch Engagement Lever (pivots -14° -> +14° cleanly over Gear A rim at T_CLUTCH = 12.90s!)
clutch_pivot = bpy.data.objects.new("MechClutch_Pivot", None)
hero_col.objects.link(clutch_pivot)
clutch_pivot.location = Vector((-0.34, -0.22, DECK_Z + 0.037))
sk.make_beveled_cylinder(sc, "ClutchPost", 0.028, 0.038, (-0.34, -0.22, DECK_Z + 0.019), m_rosegold_rad, 24, 0.003, 2, hero_col)
sk.make_beveled_cylinder(sc, "ClutchPostBolt", 0.012, 0.012, (-0.34, -0.22, DECK_Z + 0.046), m_blued, 16, 0.0018, 1, hero_col)

clutch_arm = sk.make_beveled_box(sc, "ClutchLeverArm", (0.27, 0.028, 0.014), (0.125, 0.0, 0.0), m_rosegold_lin, bevel_w=0.0025, segments=2, collection=hero_col)
clutch_arm.parent = clutch_pivot
clutch_jewel_mat, clutch_jewel_em, _ = _make_dynamic_emission_mat("ClutchIndicatorGlow", sk.hex_lin("#FF6452"), 0.12, transparent_when_idle=False)
clutch_jewel = sk.make_beveled_cylinder(sc, "ClutchRubyJewel", 0.016, 0.014, (0.245, 0.0, 0.009), clutch_jewel_mat, 24, 0.0025, 2, hero_col)
clutch_jewel.parent = clutch_pivot

# 8 Dark-Bronze Bass Pizzicato & Bass-Clarinet Resonator Bars seated along front curved deck arc
bass_bar_obs = []
bass_base_zs = []
bass_ring_ems = []
for k in range(N_BASS):
    bx, by, bh = float(BASS_X[k]), float(BASS_Y[k]), float(BASS_H[k])
    sk.make_beveled_cylinder(sc, f"BassCollar_{k}", 0.052, 0.022, (bx, by, DECK_Z + 0.011), m_rosegold_rad, 32, 0.003, 2, hero_col)
    # Faceted 8-sided machined dark-bronze resonator bar!
    bar_ob = sk.make_beveled_cylinder(sc, f"BassBronzeBar_{k}", 0.036, bh, (bx, by, DECK_Z + 0.022 + 0.5 * bh), m_dark_bronze, 8, 0.0045, 2, hero_col)
    bass_bar_obs.append(bar_ob)
    bass_base_zs.append(DECK_Z + 0.022 + 0.5 * bh)

    # Subtle glowing ruby-amber crown ring inlaid near top of each dark-bronze bar
    bm_m, bm_em, _ = _make_dynamic_emission_mat(f"BassGlowRing_{k}", sk.hex_lin("#FFAA58"), 0.05, transparent_when_idle=False)
    ring_ob = sk.make_beveled_cylinder(sc, f"BassRing_{k}", 0.039, 0.013, (bx, by, DECK_Z + 0.022 + bh - 0.022), bm_m, 24, 0.0018, 1, hero_col)
    ring_ob.parent = None
    bass_ring_ems.append((bm_em, ring_ob, DECK_Z + 0.022 + bh - 0.022))

# ---------------------------------------------------------------------------
# 7. Structural Horology Frame: Twin Columns + Lower Cross-Bridge + Arched Gantry
# ---------------------------------------------------------------------------
def arch_y(x: float) -> float:
    return 0.04 - 0.14 * max(0.0, 1.0 - (x / 0.88) ** 2)


def arch_z(x: float) -> float:
    return 2.42 - 0.24 * (x / 1.06) ** 2


def lower_bridge_z(x: float) -> float:
    return 0.90 - 0.035 * (x / 1.10) ** 2


# Twin fluted Grade-5 Titanium & 18k Rose-Gold Architectural Side Columns (X = ±1.10m, Y = 0.04m)
for side_name, sx in (("Left", -1.10), ("Right", +1.10)):
    sk.make_beveled_cylinder(sc, f"ColBase_{side_name}", 0.112, 0.052, (sx, 0.04, DECK_Z + 0.026), m_rosegold_rad, 36, 0.005, 2, hero_col)
    for b_ang in (45, 135, 225, 315):
        ar = math.radians(b_ang)
        sk.make_beveled_cylinder(sc, f"ColFootBolt_{side_name}_{b_ang}", 0.010, 0.010, (sx + 0.088 * math.cos(ar), 0.04 + 0.088 * math.sin(ar), DECK_Z + 0.054), m_blued, 14, 0.0015, 1, hero_col)
    # Fluted 16-sided Grade-5 Titanium column shaft (Z = 0.29..2.54)
    sk.make_beveled_cylinder(sc, f"ColShaft_{side_name}", 0.066, 2.26, (sx, 0.04, DECK_Z + 0.052 + 1.13), m_titanium_struct, 16, 0.005, 2, hero_col)
    # 3 Sculpted 18k Rose-Gold Tier Collars with Synthetic Pigeon-Blood Ruby side cabochons!
    for rz in (0.87, 1.66, 2.19):
        sk.make_beveled_cylinder(sc, f"ColCollar_{side_name}_{rz:.2f}", 0.088, 0.042, (sx, 0.04, rz), m_rosegold_rad, 36, 0.005, 2, hero_col)
        cab = sk.make_beveled_cylinder(sc, f"ColRuby_{side_name}_{rz:.2f}", 0.016, 0.014, (sx, 0.04 - 0.089, rz), m_ruby, 24, 0.0025, 2, hero_col)
        cab.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    # Turned 18k Rose-Gold Finial Cap + Pigeon-Blood Ruby Jewel Capstone!
    sk.make_beveled_cylinder(sc, f"ColCap_{side_name}", 0.098, 0.046, (sx, 0.04, 2.57), m_rosegold_rad, 36, 0.006, 2, hero_col)
    sk.make_beveled_cylinder(sc, f"ColFinialRuby_{side_name}", 0.032, 0.026, (sx, 0.04, 2.608), m_ruby, 32, 0.005, 3, hero_col)

# Lower Structural Cross-Bridge spanning between columns (Z = 0.90m, cleanly clear of gears & bass bars!)
_make_curved_gantry_beam(
    "LowerBridgeTitanium", -1.08, +1.08,
    y_fn=lambda x: arch_y(x) + 0.02, z_fn=lower_bridge_z,
    half_y=0.058, height_z=0.046, chamfer=0.008, mat=m_titanium_struct,
)
_make_curved_gantry_beam(
    "LowerBridgeRoseTrim", -1.06, +1.06,
    y_fn=lambda x: arch_y(x) + 0.02, z_fn=lambda x: lower_bridge_z(x) + 0.028,
    half_y=0.064, height_z=0.014, chamfer=0.004, mat=m_rosegold_lin,
)

# Sculpted central Rose-Gold Cradle Nest atop Lower Cross-Bridge holding Rose-Gold Orb during Act I!
sk.make_beveled_cylinder(sc, "Orb2CradleFoot", 0.058, 0.026, (0.0, -0.10, 0.922), m_rosegold_rad, 32, 0.004, 2, hero_col)
_make_beveled_annulus("Orb2CradleRim", 0.036, 0.052, 0.018, (0.0, -0.10, 0.942), m_rosegold_rad, segs=40, bevel_w=0.0025, segments=2)

# Upper Symmetrical Curved Celesta Arch Gantry (Dual-layer Titanium Spine + 18k Rose-Gold Crown Rail!)
_make_curved_gantry_beam(
    "CelestaArchTitanium", -1.08, +1.08,
    y_fn=arch_y, z_fn=arch_z,
    half_y=0.052, height_z=0.060, chamfer=0.010, mat=m_titanium_struct,
)
_make_curved_gantry_beam(
    "CelestaArchRoseTrim", -1.06, +1.06,
    y_fn=arch_y, z_fn=lambda x: arch_z(x) - 0.036,
    half_y=0.056, height_z=0.016, chamfer=0.004, mat=m_rosegold_lin,
)
_make_curved_gantry_beam(
    "CelestaArchDorsalGold", -1.05, +1.05,
    y_fn=arch_y, z_fn=lambda x: arch_z(x) + 0.036,
    half_y=0.034, height_z=0.014, chamfer=0.0035, mat=m_rosegold_lin,
)

# ---------------------------------------------------------------------------
# 8. MIDDLE TIER: 16 Graduated Faceted Optical Sapphire Icicle-Celesta Chimes!
# ---------------------------------------------------------------------------
# CRITICAL POLISH: Internal optical light cores use `transparent_when_idle=True` -> ZERO dark sticks!
chime_roots = []
chime_core_ems = []
for k in range(N_CHIMES):
    cx = float(CHIME_X[k])
    cy = float(CHIME_Y[k])
    clen = float(CHIME_LEN[k])
    z_top = float(CHIME_Z_TOP[k])
    z_mid = float(CHIME_Z_MID[k])
    z_arch = arch_z(cx) - 0.052

    # Fixed 18k Rose-Gold Suspension Crown seated cleanly into the underside of CelestaArchRoseTrim
    sk.make_beveled_cylinder(sc, f"ChimeCrown_{k}", 0.025, 0.022, (cx, cy, z_arch), m_rosegold_rad, 24, 0.003, 2, hero_col)
    # Tiny Pigeon-Blood Ruby eyelet jewel on front face of each suspension crown!
    eye = sk.make_beveled_cylinder(sc, f"ChimeCrownRuby_{k}", 0.007, 0.008, (cx, cy - 0.024, z_arch), m_ruby, 16, 0.0015, 1, hero_col)
    eye.rotation_euler = (math.radians(90.0), 0.0, 0.0)

    # Pendulum pivot right at the rose-gold eyelet so struck sapphire icicle shimmers naturally!
    ch_root = bpy.data.objects.new(f"ChimePivot_{k}", None)
    hero_col.objects.link(ch_root)
    ch_root.location = Vector((cx, cy, z_arch - 0.010))
    chime_roots.append(ch_root)

    # Hairline 18k rose-gold hanger pin + faceted top ferrule cap
    rod_len = max(0.024, (z_arch - 0.010) - z_top + 0.006)
    rod = sk.make_beveled_cylinder(sc, f"ChimeRod_{k}", 0.0042, rod_len, (0.0, 0.0, -0.5 * rod_len), m_rosegold_rad, 12, 0.0008, 1, hero_col)
    rod.parent = ch_root

    r_top = 0.0255 - 0.0045 * (k / max(1, N_CHIMES - 1))
    cap = sk.make_beveled_cylinder(sc, f"ChimeCap_{k}", r_top * 1.18, 0.022, (0.0, 0.0, z_top - (z_arch - 0.010) + 0.006), m_rosegold_rad, 8, 0.0025, 2, hero_col)
    cap.parent = ch_root

    # Faceted Octagonal Optical Sapphire Icicle Prism!
    icicle = _make_sapphire_icicle(
        f"SapphireIcicle_{k}",
        length=clen, r_top=r_top, r_waist=r_top * 0.72, r_tip=0.0065,
        loc=(0.0, 0.0, z_mid - (z_arch - 0.010)), mat=m_sapphire, sides=8,
    )
    icicle.parent = ch_root

    # Champagne-gold internal optical light core (`transparent_when_idle=True` -> 100% pure clear sapphire when unlit!)
    cm, cem, cfac = _make_dynamic_emission_mat(f"ChimeCoreMat_{k}", sk.hex_lin("#FFD684"), 0.0, transparent_when_idle=True)
    core = _make_sapphire_icicle(
        f"SapphireCore_{k}",
        length=clen * 0.76, r_top=r_top * 0.34, r_waist=r_top * 0.24, r_tip=0.0025,
        loc=(0.0, 0.0, z_mid - (z_arch - 0.010) + 0.02), mat=cm, sides=8,
    )
    core.parent = ch_root
    chime_core_ems.append((cem, cfac))

# ---------------------------------------------------------------------------
# 9. UPPER CROWN: Rotating Rose-Gold Tourbillon Ring + 12 Tension Jewels + 8-Petal Ruby Iris!
# ---------------------------------------------------------------------------
CROWN_CENTER = Vector((0.0, -0.10, 2.92))

# Sculpted Fabergé Yoke Saddle anchoring the Tourbillon Crown solidly onto the Celesta Arch apex (ZERO floating!)
# Depth along Y matches CrownBezelOuter (-0.134..-0.068) so the rear 60T brass gear clears cleanly behind!
sk.make_beveled_box(sc, "CrownYokeBase", (0.28, 0.066, 0.095), (0.0, -0.101, 2.475), m_rosegold_lin, bevel_w=0.007, segments=2, collection=hero_col)
sk.make_beveled_box(sc, "CrownYokeNeck", (0.19, 0.062, 0.085), (0.0, -0.101, 2.535), m_titanium_struct, bevel_w=0.005, segments=2, collection=hero_col)
for bx_y in (-0.068, +0.068):
    yb = sk.make_beveled_cylinder(sc, f"CrownYokeBolt_{bx_y:+.2f}", 0.011, 0.012, (bx_y, -0.136, 2.475), m_blued, 16, 0.0016, 1, hero_col)
    yb.rotation_euler = (math.radians(90.0), 0.0, 0.0)

# Outer Fixed 18k Rose-Gold Tourbillon Bezel Ring (vertical in XZ plane facing camera, y = -0.134..-0.066!)
_make_beveled_annulus(
    "CrownBezelOuter", r_in=0.335, r_out=0.405, depth=0.068,
    loc=tuple(CROWN_CENTER), mat=m_rosegold_rad, segs=96, bevel_w=0.0055, segments=3,
    rot_euler=(math.radians(90.0), 0.0, 0.0),
)
# Inner recessed Grade-5 Titanium bezel liner & rear bearing race carrying the 60-tooth escapement gear
_make_beveled_annulus(
    "CrownBezelInner", r_in=0.312, r_out=0.338, depth=0.056,
    loc=tuple(CROWN_CENTER), mat=m_titanium_struct, segs=96, bevel_w=0.003, segments=2,
    rot_euler=(math.radians(90.0), 0.0, 0.0),
)
_make_beveled_annulus(
    "CrownRearRace", r_in=0.340, r_out=0.398, depth=0.026,
    loc=(0.0, -0.054, 2.92), mat=m_titanium_struct, segs=96, bevel_w=0.0025, segments=2,
    rot_euler=(math.radians(90.0), 0.0, 0.0),
)

# Rotating 60-Tooth Satin-Brass Fabergé Tourbillon Escapement Ring riding cleanly behind bezel (y = -0.063..-0.041!)
crown_gear_ring = _make_involute_spoked_gear(
    "CrownTourbillonGear_60T", r_hub_out=0.0, r_rim_in=0.395, r_root=0.416, r_tip=0.438,
    n_teeth=60, n_spokes=0, depth=0.022, loc=(0.0, -0.052, 2.92),
    mat_gear=m_brass_gear, mat_spoke=m_rosegold_lin, mat_ruby=m_ruby, mat_blued=m_blued, ruby_r=0.0,
    bevel_w=0.0018, rot_euler=(math.radians(90.0), 0.0, 0.0),
)

# Subtle Rotating Rear 3-Spoke Rose-Gold Tourbillon Balance Cage visible behind the open sapphire core!
crown_cage_root = bpy.data.objects.new("CrownTourbCage_Root", None)
hero_col.objects.link(crown_cage_root)
crown_cage_root.location = Vector((0.0, -0.065, 2.92))
cage_rim = _make_beveled_annulus("CrownCageRim", 0.255, 0.285, 0.014, (0, 0, 0), m_rosegold_rad, 64, 0.002, 2, (math.radians(90.0), 0.0, 0.0))
cage_rim.parent = crown_cage_root
for sp in range(3):
    ang = math.radians(sp * 120.0)
    sp_ob = sk.make_beveled_box(sc, f"CrownCageSpoke_{sp}", (0.018, 0.012, 0.275), (0.135 * math.sin(ang), 0.0, 0.135 * math.cos(ang)), m_rosegold_lin, bevel_w=0.002, segments=2, collection=hero_col)
    sp_ob.rotation_euler = (0.0, ang, 0.0)
    sp_ob.parent = crown_cage_root

# 12 Diegetic Ruby-and-Gold Tension Indicator Jewels embedded clockwise (1..12) around front bezel!
tension_jewel_ems = []
for idx in range(12):
    hour = idx + 1  # 1 o'clock -> 12 o'clock clockwise from +Z!
    phi = math.radians(hour * 30.0)
    jx = 0.370 * math.sin(phi)
    jz = 2.92 + 0.370 * math.cos(phi)
    # Rose-gold bezel chaton cup
    jcup = sk.make_beveled_cylinder(sc, f"TensionCup_{hour}", 0.024 if hour % 3 == 0 else 0.019, 0.016, (jx, -0.136, jz), m_rosegold_rad, 24, 0.002, 2, hero_col)
    jcup.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    # Dynamic ruby-to-gold emissive jewel cabochon winding cleanly to 100% right before Act III Cadenza!
    jm, jem, _ = _make_dynamic_emission_mat(f"TensionJewelMat_{hour}", sk.hex_lin("#E83C52"), 0.08, transparent_when_idle=False)
    jgem = sk.make_beveled_cylinder(sc, f"TensionJewel_{hour}", 0.016 if hour % 3 == 0 else 0.013, 0.018, (jx, -0.142, jz), jm, 24, 0.003, 2, hero_col)
    jgem.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    tension_jewel_ems.append(jem)

    # Heat-blued bezel retaining micro-screw at mid-hour stations (15°, 45°, ..., 345°)
    phi_b = math.radians(hour * 30.0 - 15.0)
    sb = sk.make_beveled_cylinder(sc, f"CrownBezelBolt_{idx}", 0.009, 0.012, (0.370 * math.sin(phi_b), -0.136, 2.92 + 0.370 * math.cos(phi_b)), m_blued, 16, 0.0015, 1, hero_col)
    sb.rotation_euler = (math.radians(90.0), 0.0, 0.0)

# Diegetic 8-Petal Ruby-Jeweled Mechanical Iris nested cleanly inside the Tourbillon Bezel!
# Closed at Act I-II (delta=12° rosette!) -> smoothly pivots +62° open (delta=74°, tucked cleanly inside bezel!)
# at T_CADENZA = 25.00s unveiling the faceted Optical Sapphire Sunburst Core!
N_PETALS = 8
iris_petals = []
iris_base_angles = []
for p_i in range(N_PETALS):
    ang = (2.0 * math.pi * p_i) / N_PETALS
    px = 0.298 * math.cos(ang)
    pz = 2.92 + 0.298 * math.sin(ang)
    # Tiny staggered Y depth (1.8mm step) so overlapping iris blades NEVER coplanar-clip!
    py = -0.118 + 0.0018 * (p_i % 2)
    # In right-hand Ry(beta), local +X maps to (cos(beta), 0, -sin(beta)); inward = -(ang + pi).
    # Adding +12° gives a tight swirled closed Fabergé rosette; adding +62° opens cleanly to 74°!
    inward_ang = -(ang + math.pi) + math.radians(12.0)
    p_ob = _make_iris_petal(
        f"RubyIrisPetal_{p_i}",
        length=0.275, width=0.145, thick=0.010,
        mat_metal=m_rosegold_lin, mat_ruby=m_ruby,
        pivot_loc=(px, py, pz), base_angle_rad=inward_ang,
    )
    iris_petals.append(p_ob)
    iris_base_angles.append(inward_ang)

# Unveiled Faceted Optical Sapphire Sunburst Crystal Medallion seated cleanly 12mm behind the iris blades!
crown_crystal = _make_sapphire_icicle(
    "CrownSapphireStar", length=0.056, r_top=0.135, r_waist=0.155, r_tip=0.085,
    loc=(0.0, -0.078, 2.92), mat=m_sapphire, sides=12,
)
crown_crystal.rotation_euler = (math.radians(90.0), 0.0, 0.0)

# Transparent-when-idle blazing champagne-gold sunburst core nestled cleanly inside the Sapphire Medallion!
crown_core_mat, crown_core_em, crown_core_fac = _make_dynamic_emission_mat(
    "CrownSunburstCore", sk.hex_lin("#FFD684"), 0.0, transparent_when_idle=True,
)
crown_star_core = sk.make_beveled_cylinder(
    sc, "CrownCoreFilament", 0.072, 0.028, (0.0, -0.078, 2.92),
    crown_core_mat, verts=12, bevel_w=0.006, segments=2, collection=hero_col,
)
crown_star_core.rotation_euler = (math.radians(90.0), 0.0, 0.0)

# Crowning Fabergé 18k Rose-Gold Finial Pedestal & Synthetic Pigeon-Blood Ruby Capstone (flush on bezel, clears rear 60T gear!)
sk.make_beveled_cylinder(sc, "CrownFinialBase", 0.034, 0.034, (0.0, -0.102, 3.336), m_rosegold_rad, 32, 0.004, 2, hero_col)
sk.make_beveled_cylinder(sc, "CrownFinialNeck", 0.024, 0.040, (0.0, -0.102, 3.372), m_rosegold_rad, 28, 0.0035, 2, hero_col)
sk.make_beveled_cylinder(sc, "CrownFinialCup",  0.036, 0.022, (0.0, -0.102, 3.402), m_rosegold_rad, 32, 0.004, 2, hero_col)
sk.make_beveled_cylinder(sc, "CrownFinialRuby", 0.028, 0.056, (0.0, -0.102, 3.440), m_ruby, 12, 0.007, 2, hero_col)

# ---------------------------------------------------------------------------
# 10. Three Turned Luxury Metallic Orbs (`anisotropy=0.0` — Zero Polar Pinch!)
# ---------------------------------------------------------------------------
orb1_root, orb1_seam_em = _make_luxury_orb("PlatinumCelestaOrb", 0.042, m_orb_plat,     sk.hex_lin("#B4DCFF"), m_rosegold_lin)
orb2_root, orb2_seam_em = _make_luxury_orb("RoseGoldCounterOrb", 0.040, m_orb_rosegold, sk.hex_lin("#FFD27E"), m_orb_plat)
bass_root, bass_seam_em = _make_luxury_orb("BronzeBassOrb",      0.038, m_orb_bronze,   sk.hex_lin("#FFAE58"), m_rosegold_lin)


def _add_point_light(name: str, loc: tuple[float, float, float], color: tuple[float, float, float], energy: float, radius: float = 0.05, parent_ob=None):
    ld = bpy.data.lights.new(name, "POINT")
    ld.color = color
    ld.energy = float(energy)
    ld.shadow_soft_size = float(radius)
    if hasattr(ld, "volume_factor"):
        ld.volume_factor = 0.0
    ob = bpy.data.objects.new(name, ld)
    hero_col.objects.link(ob)
    if parent_ob is not None:
        ob.parent = parent_ob
    else:
        ob.location = Vector(loc)
    return ob, ld


# Dynamic localized caustic point lights carried by hero orbs + unveiled Act III Crown Cascade!
_, orb1_pt = _add_point_light("Orb1Pt", (0, 0, 0), sk.hex_lin("#B8DCFF"), 4.2, radius=0.042, parent_ob=orb1_root)
_, orb2_pt = _add_point_light("Orb2Pt", (0, 0, 0), sk.hex_lin("#FFD282"), 0.0, radius=0.042, parent_ob=orb2_root)
_, bass_pt = _add_point_light("BassPt", (0, 0, 0), sk.hex_lin("#FFB058"), 3.0, radius=0.045, parent_ob=bass_root)
_, crown_cascade_pt = _add_point_light("CadenzaCrownPt", (0.0, -0.22, 2.88), sk.hex_lin("#FFD58A"), 0.0, radius=0.14)
_, chime_wash_pt = _add_point_light("ChimeUpWashPt", (0.0, -0.18, 1.15), sk.hex_lin("#FFE0A8"), 2.5, radius=0.18)

# ---------------------------------------------------------------------------
# 11. Horology Atelier Studio Lighting Rig (Theme 3 Swiss Watchmaker Noir)
# ---------------------------------------------------------------------------
overhead_ob = sk.add_softbox_light(
    sc, "OverheadStripTent", (0.0, -1.65, 5.60), (0.0, 0.0, 1.55),
    energy=320, size_x=2.2, size_y=3.2, color=(0.98, 0.98, 1.0),
    spread_deg=54, gradient="LINEAR", visible_glossy=True,
)
left_cool_ob = sk.add_softbox_light(
    sc, "LeftSapphireStrip", (-3.55, -1.10, 2.40), (0.0, 0.0, 1.65),
    energy=260, size_x=0.38, size_y=4.2, color=sk.hex_lin("#C4DEFF"),
    spread_deg=44, gradient="LINEAR", visible_glossy=True, receiver_collection=hero_col,
)
right_warm_ob = sk.add_softbox_light(
    sc, "RightRoseGoldStrip", (3.55, 1.25, 2.55), (0.0, 0.0, 1.65),
    energy=255, size_x=0.38, size_y=4.2, color=sk.hex_lin("#FFD59E"),
    spread_deg=44, gradient="LINEAR", visible_glossy=True, receiver_collection=hero_col,
)
pin_spot_ob = sk.add_spot_light(
    sc, "HorologyPinSpot", (-1.45, -3.10, 4.70), (0.0, 0.0, 1.45),
    energy=410, color=sk.hex_lin("#FFD59C"), spot_deg=34, spot_blend=0.52, radius=0.10, volume_factor=0.0,
)
sk.add_softbox_light(
    sc, "FlutedWallGraze", (0.0, 1.95, 6.20), (0.0, 3.70, 2.10),
    energy=185, size_x=5.8, size_y=0.55, color=sk.hex_lin("#A8BEDC"),
    spread_deg=38, gradient="NONE", visible_glossy=False, volume_factor=0.0,
    receiver_collection=wall_col,
)
# Dual matte-black negative fill flags carving crisp dark specular bands into platinum/gold/sapphire!
sk.add_negative_fill(sc, "NegFrontLeft",  (-2.90, -3.30, 1.75), (0.0, 0.0, 1.65), 3.0, 3.8)
sk.add_negative_fill(sc, "NegFrontRight", ( 2.90, -3.30, 1.75), (0.0, 0.0, 1.65), 3.0, 3.8)

# ---------------------------------------------------------------------------
# 12. 3-Act MoCo Cinema Camera Choreography (9:16 Portrait Museum Framing!)
# ---------------------------------------------------------------------------
cam_rig = sk.CameraRig(sc, loc=(1.15, -4.55, 2.25), target=(0.0, -0.04, 2.12), lens=68.0, shift_y=0.025, fstop=2.8, blades=9)


def _eval_camera(t: float):
    """Smooth piecewise-Hermite 3-Act MoCo cinema choreography across the 38.0s arc."""
    # (t_s, cam_loc, target_loc, lens, fstop)
    keys = [
        (0.00,  ( 1.25, -4.55, 2.28), (0.00, -0.04, 2.14), 68.0, 2.8),  # Act I Hook: Intimate sapphire icicles & rose-gold crown!
        (4.80,  ( 0.45, -4.45, 2.08), (0.00, -0.04, 1.86), 66.0, 2.9),  # Act I A1: Glide across chromatic sapphire descent
        (8.15,  (-1.65, -4.35, 1.65), (0.00, -0.04, 1.08), 64.0, 3.0),  # Act I A2: Low-oblique showcase of titanium deck & meshing gears!
        (12.20, ( 1.10, -5.25, 1.72), (0.00, -0.04, 1.28), 60.0, 3.1),  # Pre-Clutch: Angling cleanly onto mechanical clutch & bronze bars
        (14.50, ( 1.55, -5.95, 1.96), (0.00, -0.04, 1.60), 58.0, 3.2),  # Act II Counterpoint: Twin Platinum & Rose-Gold orbs + bronze bass!
        (20.50, ( 0.35, -5.45, 2.24), (0.00, -0.05, 1.98), 62.0, 3.1),  # Act II Climb: Pushing upward toward the winding tourbillon crown
        (24.45, (-0.85, -4.20, 2.68), (0.00, -0.05, 2.58), 68.0, 2.8),  # Pre-Cadenza 98%: Dramatic macro on ruby-gold crown & closed iris!
        (27.90, (-1.35, -6.95, 2.15), (0.00, -0.04, 1.82), 55.0, 3.4),  # Act III Cadenza: Crane back unveiling wide-open iris & 16-chime waterfall!
        (32.50, ( 0.95, -7.30, 2.08), (0.00, -0.04, 1.78), 54.0, 3.5),  # Sparkling Reprise: Majestic right-to-center royal sweep
        (35.75, ( 0.28, -7.65, 2.02), (0.00, -0.04, 1.72), 54.0, 3.6),  # Finale Bell Chord: Full-tower museum portrait with generous margins!
        (DUR,   ( 0.12, -7.80, 2.00), (0.00, -0.04, 1.72), 54.0, 3.7),  # Poised 2.45s cathedral decay settle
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
# 13. Frame Updater & Render Loop
# ---------------------------------------------------------------------------
COL_CHIME_COOL = np.array(sk.hex_lin("#B8DCFF"), dtype=np.float64)
COL_CHIME_GOLD = np.array(sk.hex_lin("#FFD47E"), dtype=np.float64)
COL_TICK_RUBY = np.array(sk.hex_lin("#E83C52"), dtype=np.float64)
COL_TICK_GOLD = np.array(sk.hex_lin("#FFD482"), dtype=np.float64)


def update_frame(fr: int) -> None:
    t = fr / float(FPS)
    w = float(WARMTH[fr])
    io = float(IRIS_OPEN[fr])
    ifl = float(IRIS_FLASH[fr])
    fb = float(FINALE_BURST[fr])
    ce = float(CLUTCH_ENGAGE[fr])
    cfl = float(CLUTCH_FLASH[fr])
    ten = float(TENSION[fr])

    # 1) Camera Pose & Physical Bokeh DOF
    cloc, tloc, lens, fstop = _eval_camera(t)
    cam_rig.cam.location = Vector(cloc)
    cam_rig.target.location = Vector(tloc)
    cam_rig.cam.data.lens = float(lens)
    cam_rig.cam.data.dof.aperture_fstop = float(fstop)

    # 2) Exact Pitch-Circle Meshing Clockwork Gear Train Kinematics!
    #    N_A=36, N_B=N_C=24 (ratio -1.5 + half-tooth phase offset!), N_D=N_E=16 (ratio +2.25!)
    th_a = float(GEAR_ANGLE[fr])
    th_bc = -1.5 * th_a + (math.pi / 24.0)
    th_de = +2.25 * th_a
    gear_a.rotation_euler = (0.0, 0.0, th_a)
    gear_b.rotation_euler = (0.0, 0.0, th_bc)
    gear_c.rotation_euler = (0.0, 0.0, th_bc)
    gear_d.rotation_euler = (0.0, 0.0, th_de)
    gear_e.rotation_euler = (0.0, 0.0, th_de)

    # Upper Tourbillon Escapement 60T Ring & Inner 3-Spoke Cage turn cleanly in the XZ plane (around Y!)
    crown_gear_ring.rotation_euler = (math.radians(90.0), -0.60 * th_a, 0.0)
    crown_cage_root.rotation_euler = (0.0, +0.90 * th_a, 0.0)

    # 3) Mechanical Gear Clutch Engagement Arm (Act II Payoff at T_CLUTCH = 12.90s!)
    clutch_pivot.rotation_euler = (0.0, 0.0, math.radians(-14.0 + 28.0 * ce))
    clutch_jewel_em.inputs["Strength"].default_value = 0.12 + 1.10 * ce + 3.4 * cfl

    # 4) Upper Crown: 12 Diegetic Ruby-Gold Tension Jewels + 8-Petal Ruby Mechanical Iris!
    for idx in range(12):
        val = float(TENSION_TICKS[fr, idx])
        mix_g = min(1.0, max(0.0, io * 0.72 + fb * 0.65 + 0.30 * max(0.0, val - 0.65)))
        c_tk = COL_TICK_RUBY * (1.0 - mix_g) + COL_TICK_GOLD * mix_g
        tension_jewel_ems[idx].inputs["Color"].default_value = (float(c_tk[0]), float(c_tk[1]), float(c_tk[2]), 1.0)
        tension_jewel_ems[idx].inputs["Strength"].default_value = 0.08 + 1.85 * val + 2.2 * ifl + 1.8 * fb

    # 8-Petal Ruby Mechanical Iris opens cleanly by +62° (delta 12° -> 74°) at T_CADENZA = 25.00s!
    # Tiny pre-unlock horological tremble when tension > 0.90!
    tremble = math.radians(1.1) * math.sin(2.0 * math.pi * 12.0 * t) * max(0.0, (ten - 0.90) / 0.10) * (1.0 - io)
    open_rad = math.radians(62.0) * io + tremble
    for p_i in range(N_PETALS):
        iris_petals[p_i].rotation_euler = (0.0, iris_base_angles[p_i] + open_rad, 0.0)

    # Unveiled Optical Sapphire Sunburst Core (100% transparent when iris is closed -> blazes in Act III!)
    crown_str = (3.4 * io + 4.8 * ifl + 3.2 * fb)
    crown_core_em.inputs["Strength"].default_value = crown_str
    if crown_core_fac is not None:
        crown_core_fac.default_value = float(min(1.0, io * 1.4 + ifl))
    crown_cascade_pt.energy = 24.0 * io + 32.0 * ifl + 22.0 * fb

    # 5) 16 Optical Sapphire Icicle-Celesta Chimes (`transparent_when_idle=True` -> ZERO dark sticks!)
    cg = CHIME_GLOW[fr]
    cs = CHIME_SWAY[fr]
    for k in range(N_CHIMES):
        fl = float(cg[k])
        sw = float(cs[k])
        # Subtle acoustic pendulum shimmer around X/Y pivot!
        chime_roots[k].rotation_euler = (math.radians(1.4) * sw, math.radians(0.8) * sw, 0.0)

        # Blend from crisp frost-sapphire into warm champagne gold as warmth/cadenza rises!
        g_mix = min(1.0, 0.45 + 0.45 * w + 0.25 * fl)
        c_ch = COL_CHIME_COOL * (1.0 - g_mix) + COL_CHIME_GOLD * g_mix
        cem, cfac = chime_core_ems[k]
        cem.inputs["Color"].default_value = (float(c_ch[0]), float(c_ch[1]), float(c_ch[2]), 1.0)
        cem.inputs["Strength"].default_value = 3.8 * fl + 0.28 * fb
        if cfac is not None:
            cfac.default_value = float(min(1.0, fl * 1.55 + 0.15 * fb))

    # 6) 8 Lower Dark-Bronze Bass Resonator Bars (recoil + ruby-amber crown ring bloom!)
    bg = BASS_GLOW[fr]
    br = BASS_RECOIL[fr]
    for k in range(N_BASS):
        b_fl = float(bg[k])
        dz = float(br[k])
        bass_bar_obs[k].location.z = bass_base_zs[k] + dz
        bem, ring_ob, ring_z0 = bass_ring_ems[k]
        ring_ob.location.z = ring_z0 + dz
        bem.inputs["Strength"].default_value = 0.06 + 2.6 * b_fl + 0.8 * fb

    # 7) Position All 3 Turned Hero Orbs + Dynamic Caustic Point Lights!
    orb1_root.location = Vector(ORB1_POS[fr])
    orb1_root.rotation_euler = (0.0, 0.0, t * 1.6)
    max_ch_fl = float(np.max(cg))
    orb1_seam_em.inputs["Strength"].default_value = 0.35 + 2.6 * max_ch_fl + 1.2 * fb
    orb1_pt.energy = 4.6 + 6.5 * max_ch_fl + 4.0 * fb

    v2 = float(ORB2_VIS[fr])
    orb2_root.location = Vector(ORB2_POS[fr])
    orb2_root.rotation_euler = (0.0, 0.0, -t * 1.8)
    s2 = 0.82 + 0.18 * v2  # Rests physically inside cradle at 82% poise -> expands smoothly to 100% upon wake!
    orb2_root.scale = (s2, s2, s2)
    orb2_seam_em.inputs["Strength"].default_value = 0.15 + 0.30 * v2 + 2.8 * max_ch_fl * v2 + 1.4 * fb
    orb2_pt.energy = (5.0 + 6.5 * max_ch_fl) * v2 + 4.5 * fb

    bass_root.location = Vector(BASS_ORB_POS[fr])
    bass_root.rotation_euler = (0.0, 0.0, t * 1.2)
    max_b_fl = float(np.max(bg))
    bass_seam_em.inputs["Strength"].default_value = 0.24 + 2.4 * max_b_fl
    bass_pt.energy = 2.8 + 5.2 * max_b_fl

    # 8) Dynamic Studio Lighting Warmth & Cadenza Uplift
    chime_wash_pt.energy = 2.2 + 9.5 * io + 6.0 * max_ch_fl + 10.0 * fb
    right_warm_ob.data.energy = 245.0 + 95.0 * w + 75.0 * fb
    pin_spot_ob.data.energy = 395.0 + 90.0 * io + 85.0 * fb


def parse_frames(spec: str) -> list[int]:
    if spec == "auto":
        if MODE == "stills":
            # 6 iconic narrative story beats across the 38.0s 3-Act Holiday Masterpiece!
            beats_s = [
                1.05,   # Still 1 (f=0063): Act I  — Iconic Celesta Hook Macro (Sapphire Icicles & Crown)
                8.15,   # Still 2 (f=0489): Act I  — Exposed Titanium Deck, Meshing Gears & Phrase A2 Peak
                13.45,  # Still 3 (f=0807): Act II — Mechanical Clutch Engaged & Twin Orbs Awaken
                24.45,  # Still 4 (f=1467): Act II — Pre-Cadenza Tension Peak (98% Wound Ruby-Gold Crown)
                27.90,  # Still 5 (f=1674): Act III — Wide-Open Ruby Iris & 32nd-Note Cadenza Waterfall!
                35.75,  # Still 6 (f=2145): Finale — Full-Tower E-Minor Fabergé Bell Chord Radiance!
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
print(f"[sugarplum_v2/scene] mode={MODE} spp={SPP_ARG} scale={SCALE_ARG}% rendering {len(frames_to_render)} frames...", flush=True)

for idx, fr in enumerate(frames_to_render):
    out_png = os.path.join(OUT_DIR, f"still_{idx+1:02d}_f{fr:04d}.png" if MODE == "stills" else f"f_{fr:04d}.png")
    if os.path.exists(out_png) and os.path.getsize(out_png) > 0:
        print(f"skip existing {os.path.basename(out_png)}", flush=True)
        continue
    update_frame(fr)
    sc.render.filepath = out_png
    bpy.ops.render.render(write_still=True)
    print(f"rendered {os.path.basename(out_png)} (t={fr/FPS:.2f}s)", flush=True)
