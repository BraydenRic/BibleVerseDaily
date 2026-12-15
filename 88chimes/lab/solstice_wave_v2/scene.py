"""Blender 4.5.5 LTS Cycles OptiX + OIDN GPU scene for `solstice_wave_v2`
("Solstice Harmonic Wave Sanctuary" — Theme 2: Solstice Travertine & Celadon Jade, 32.0s Seamless Loop @ 60fps).

    blender.exe -b --factory-startup --python-exit-code 1 -P scene.py -- <sim.npz> <out_dir> <mode> [frames] [spp] [scale]

Modes:
    stills — renders 6 key narrative story-beat stills (1440x2560, 128 spp, OIDN GPU, MB off)
    rough  — fast motion preview (34% res, 16 spp, 30 fps)
    final  — museum-grade 60fps frames (1440x2560, 96 spp, OIDN GPU, AgX, subtle Bloom glare)

Art Direction (Andreas Wannerstedt x Six N. Five — Theme 2 Solstice Travertine & Celadon Jade):
    - Sun-drenched Roman travertine courtyard bathed in crisp late-afternoon diagonal sun-louver
      light bands (elevation 24 deg, azimuth -114 deg raking across the +45 deg fluted colonnade!)
      balanced by cool sky window fill and crisp glossy specular strip.
    - 2-tier stepped vein-cut Roman travertine plinth with recessed Satin Bronze shadow-gap reveal
      hosting a 9x9 (81) architectural grid of rigid sculpted cylindrical Random-Walk SSS Celadon
      Jade (54) & Carved Alabaster (27) chimes seated in machined 2-step Satin Bronze ferrule collars.
    - Central Carved Alabaster Crown Pillar (4,4) encircled by a Diegetic 24-Segment Bronze &
      Solstice-Amber Halo Ring that fills 0 -> 360 deg as the Act III spiral vortex tightens!
    - Heavy mirror-satin brushed-bronze architectural sphere (r = 0.115 m, anisotropy = 0.0 — zero
      pole pinch!) physically surfing the rising wave crests with zero clipping, depressing &
      warmly back-lighting each struck stone pillar before unleashing the Climax radial shockwave!
    - Periodic 32.0s telephoto cinema crane/orbit (74mm -> 84mm -> 74mm, f/3.4, 7-blade bokeh)
      matching Frame 1920 == Frame 0 with zero seam.
"""
from __future__ import annotations

import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Quaternion, Vector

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
N_PIL = int(d["n_pil"])
CENTER_IDX = int(d["center_idx"])
DECK_Z = float(d["deck_z"])
COLLAR_TOP_Z = float(d["collar_top_z"])
R_ORB = float(d["r_orb"])
R_PIL = float(d["r_pil"])
R_CROWN = float(d["r_crown"])

PX = d["px"]
PY = d["py"]
IS_ALAB = d["is_alabaster"]
HEIGHTS = d["heights"]          # (N_FRAMES, 81)
GLOWS = d["glows"]              # (N_FRAMES, 81)
HALO_FILL = d["halo_fill"]      # (N_FRAMES,)
HALO_PULSE = d["halo_pulse"]    # (N_FRAMES,)
ORB_POS = d["orb_pos"]          # (N_FRAMES, 3)
ORB_QUAT = d["orb_quat"]        # (N_FRAMES, 4)

T_ACT2 = float(d["t_act2"])
T_ACT3 = float(d["t_act3"])
T_CLIMAX = float(d["t_climax"])

# ---------------------------------------------------------------------------
# 1. Scene Setup: Cycles OptiX + OIDN GPU + AgX + Subtle Sunlit Glare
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
    transmission_bounces=5 if MODE == "rough" else 8,
    max_bounces=5 if MODE == "rough" else 8,
)
sk.setup_color(sc, look="AgX - Medium High Contrast", exposure=-0.35)
sk.setup_compositor(
    sc,
    glare_type="BLOOM",
    threshold=2.25,
    smoothness=0.25,
    maximum=5.0,
    strength=0.08,
    size=0.35,
    tint=(1.0, 0.96, 0.90),
)

hero_col = bpy.data.collections.new("HeroCol")
wall_col = bpy.data.collections.new("WallCol")
sc.collection.children.link(hero_col)
sc.collection.children.link(wall_col)

sk.setup_world_hdri_split(
    sc,
    hdri_strength=0.18,
    hdri_rot_deg=110.0,
    cam_bg_bottom=sk.hex_lin("#B7A793"),
    cam_bg_top=sk.hex_lin("#DFD5C5"),
    vignette_min=0.72,
)


# ---------------------------------------------------------------------------
# 2. Museum-Grade Theme 2 Materials (Solstice Travertine, Celadon Jade, Alabaster, Satin Bronze)
# ---------------------------------------------------------------------------
def _wire_pillar_sss_backlight(
    mat: bpy.types.Material,
    em_rgb: tuple[float, float, float],
    max_em_strength: float,
) -> bpy.types.Material:
    """Enhance a shared `sk.mat_sss_stone` material with:
    1. Per-object `ObjectInfo.Random` offset into mineral clouding so shared meshes look organically unique.
    2. Subtle per-object internal honey-gold SSS luminescence driven by `ob.color` (0..1) x vertical Z gradient!
    """
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    bs = N["Principled BSDF"]

    oi = N.new("ShaderNodeObjectInfo")

    # 1) Unique carved-stone mineral veining per pillar (offset noise vector by ObjectInfo.Random * 17.3)
    tc_orig = next((n for n in N if n.type == "TEX_COORD"), None)
    if tc_orig is not None:
        mul_rand = N.new("ShaderNodeVectorMath")
        mul_rand.operation = "SCALE"
        mul_rand.inputs[0].default_value = (17.3, 23.7, 11.1)
        L.new(oi.outputs["Random"], mul_rand.inputs["Scale"])
        add_vec = N.new("ShaderNodeVectorMath")
        add_vec.operation = "ADD"
        L.new(tc_orig.outputs["Object"], add_vec.inputs[0])
        L.new(mul_rand.outputs["Vector"], add_vec.inputs[1])
        # Re-route existing TexCoord.Object links on mineral/roughness noises through the per-pillar offset!
        for lk in list(tc_orig.outputs["Object"].links):
            if lk.to_node is not add_vec:
                dst = lk.to_socket
                L.remove(lk)
                L.new(add_vec.outputs["Vector"], dst)

    # 2) Per-object warm internal honey-gold backlight concentrated gently toward upper translucent shaft!
    bw = N.new("ShaderNodeRGBToBW")
    L.new(oi.outputs["Color"], bw.inputs["Color"])

    tc_gen = N.new("ShaderNodeTexCoord")
    sep_z = N.new("ShaderNodeSeparateXYZ")
    L.new(tc_gen.outputs["Generated"], sep_z.inputs["Vector"])

    mr_z = N.new("ShaderNodeMapRange")
    mr_z.clamp = True
    mr_z.inputs["From Min"].default_value = 0.54
    mr_z.inputs["From Max"].default_value = 0.98
    mr_z.inputs["To Min"].default_value = 0.14
    mr_z.inputs["To Max"].default_value = 1.00
    L.new(sep_z.outputs["Z"], mr_z.inputs["Value"])

    mul_gz = N.new("ShaderNodeMath")
    mul_gz.operation = "MULTIPLY"
    L.new(bw.outputs["Val"], mul_gz.inputs[0])
    L.new(mr_z.outputs["Result"], mul_gz.inputs[1])

    mul_str = N.new("ShaderNodeMath")
    mul_str.operation = "MULTIPLY"
    mul_str.inputs[1].default_value = float(max_em_strength)
    L.new(mul_gz.outputs["Value"], mul_str.inputs[0])

    bs.inputs["Emission Color"].default_value = sk.rgba(em_rgb)
    L.new(mul_str.outputs["Value"], bs.inputs["Emission Strength"])
    return mat


def _mat_solstice_halo_segment() -> bpy.types.Material:
    """Shared material for the 24 beveled segments of the Diegetic Bronze Crown Halo Ring.
    Driven smoothly per-segment by `ob.color` (0.0 = recessed dark bronze, 0.72 = warm lit solstice gold,
    1.0 = radiant Climax honey-gold sun-crown!)."""
    mat = bpy.data.materials.new("SolsticeHaloDial")
    mat.use_nodes = True
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    bs = N["Principled BSDF"]
    bs.inputs["IOR"].default_value = 1.54
    bs.inputs["Coat Weight"].default_value = 0.35
    bs.inputs["Coat Roughness"].default_value = 0.08

    oi = N.new("ShaderNodeObjectInfo")
    bw = N.new("ShaderNodeRGBToBW")
    L.new(oi.outputs["Color"], bw.inputs["Color"])

    # Base color transitions cleanly from dark architectural bronze -> luminous warm honey alabaster-gold
    mix_col = N.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    mix_col.inputs[6].default_value = sk.rgba(sk.hex_lin("#6A4E34"))
    mix_col.inputs[7].default_value = sk.rgba(sk.hex_lin("#FFE09E"))
    L.new(bw.outputs["Val"], mix_col.inputs["Factor"])
    L.new(mix_col.outputs[2], bs.inputs["Base Color"])

    # Metallic transitions from 0.92 (dormant dark bronze inlay) -> 0.25 (backlit warm solstice amber-gold)
    mr_met = N.new("ShaderNodeMapRange")
    mr_met.clamp = True
    mr_met.inputs["From Min"].default_value = 0.0
    mr_met.inputs["From Max"].default_value = 0.75
    mr_met.inputs["To Min"].default_value = 0.92
    mr_met.inputs["To Max"].default_value = 0.22
    L.new(bw.outputs["Val"], mr_met.inputs["Value"])
    L.new(mr_met.outputs["Result"], bs.inputs["Metallic"])

    # Roughness polishes slightly when illuminated
    mr_r = N.new("ShaderNodeMapRange")
    mr_r.clamp = True
    mr_r.inputs["To Min"].default_value = 0.30
    mr_r.inputs["To Max"].default_value = 0.14
    L.new(bw.outputs["Val"], mr_r.inputs["Value"])
    L.new(mr_r.outputs["Result"], bs.inputs["Roughness"])

    # Tasteful warm solstice amber emission (zero harsh neon; reads crisply in sunlight!)
    pow_em = N.new("ShaderNodeMath")
    pow_em.operation = "POWER"
    pow_em.inputs[1].default_value = 1.35
    L.new(bw.outputs["Val"], pow_em.inputs[0])
    mul_em = N.new("ShaderNodeMath")
    mul_em.operation = "MULTIPLY"
    mul_em.inputs[1].default_value = 3.25
    L.new(pow_em.outputs["Value"], mul_em.inputs[0])

    bs.inputs["Emission Color"].default_value = sk.rgba(sk.hex_lin("#FFCE76"))
    L.new(mul_em.outputs["Value"], bs.inputs["Emission Strength"])
    return mat


m_trav = sk.mat_travertine("RomanTravertine")

m_jade = _wire_pillar_sss_backlight(
    sk.mat_sss_stone(
        "CeladonJadeChime",
        base_rgb=sk.hex_lin("#7FA892"),
        sss_weight=0.55,
        sss_scale=0.025,
        sss_radius=(0.65, 1.0, 0.45),
        r_min=0.09,
        r_max=0.16,
        transmission=0.18,
        ior=1.66,
        coat=0.45,
    ),
    em_rgb=sk.hex_lin("#F2DF9A"),
    max_em_strength=0.95,
)

m_alab = _wire_pillar_sss_backlight(
    sk.mat_sss_stone(
        "CarvedAlabasterChime",
        base_rgb=sk.hex_lin("#EDE4D4"),
        sss_weight=0.85,
        sss_scale=0.035,
        sss_radius=(1.0, 0.72, 0.38),
        r_min=0.34,
        r_max=0.46,
        transmission=0.0,
        ior=1.53,
        coat=0.12,
        diffuse_roughness=0.45,
    ),
    em_rgb=sk.hex_lin("#FFD288"),
    max_em_strength=1.35,
)

m_bronze_collar = sk.mat_brushed_metal(
    "SatinBronzeCollar",
    fresnel_type="F82",
    base_rgb=sk.hex_lin("#AD7F52"),
    edge_rgb=(0.74, 0.56, 0.38),
    r_min=0.20,
    r_max=0.30,
    edge_polish_r=0.09,
    anisotropy=0.70,
    radial_tangent=True,
)

# CRITICAL ART-DIRECTOR POLISH: Smooth liquid mirror-satin brushed bronze sphere with anisotropy=0.0!
m_bronze_orb = sk.mat_brushed_metal(
    "HeroMirrorSatinBronze",
    fresnel_type="F82",
    base_rgb=sk.hex_lin("#C89862"),
    edge_rgb=sk.hex_lin("#F6DFBE"),
    r_min=0.08,
    r_max=0.14,
    edge_polish_r=0.04,
    anisotropy=0.0,
    gabor_scale=65.0,
    bump_strength=0.006,
    radial_tangent=False,
)

m_halo_seg = _mat_solstice_halo_segment()

# ---------------------------------------------------------------------------
# 3. Sunlit Roman Travertine Courtyard, 2-Tier Plinth, +45 deg Fluted Wall & Sun Louvers
# ---------------------------------------------------------------------------
# Deep opaque travertine terrace slab (top at exact z=0.0, depth 1.4m hides all retracted rigid pillars!)
sk.make_beveled_box(
    sc, "CourtyardTerrace", (28.0, 28.0, 1.40), (0.0, 0.0, -0.70),
    m_trav, bevel_w=0.015, segments=1, collection=wall_col,
)

# Subtle recessed architectural terrace apron framing the plinth (Six N. Five courtyard proportion!)
sk.make_beveled_box(
    sc, "CourtyardApronTrim", (3.42, 3.42, 0.014), (0.0, 0.0, 0.007),
    m_bronze_collar, bevel_w=0.003, segments=2, collection=wall_col,
)
sk.make_beveled_box(
    sc, "CourtyardApronSlab", (3.36, 3.36, 0.018), (0.0, 0.0, 0.009),
    m_trav, bevel_w=0.006, segments=2, collection=wall_col,
)

# 2-tier stepped vein-cut Roman travertine plinth with recessed Satin Bronze shadow-gap reveal!
sk.make_stepped_plinth(sc, m_trav, m_bronze_collar, width=2.48, depth=2.48, collection=hero_col)

# Hairline Satin Bronze architectural crosshair inlay recessed flush across upper deck into Crown Halo
sk.make_beveled_box(sc, "DeckInlayX", (2.26, 0.007, 0.003), (0.0, 0.0, DECK_Z + 0.0012), m_bronze_collar, bevel_w=0.001, segments=1, collection=hero_col)
sk.make_beveled_box(sc, "DeckInlayY", (0.007, 2.26, 0.003), (0.0, 0.0, DECK_Z + 0.0012), m_bronze_collar, bevel_w=0.001, segments=1, collection=hero_col)

# Fluted Roman travertine gallery wall at exact +45.0 deg perpendicular to camera (zero edge-on artifact!)
# 44 ribs x 0.26m = 11.44m wide x 8.4m tall -> 2.2m+ extra margin on every side throughout entire 32s orbit!
sk.make_fluted_backdrop(
    sc, m_trav, center=(-2.90, 2.90, 3.60), rot_z_deg=45.0,
    n_ribs=44, rib_w=0.26, height=8.4, collection=wall_col,
)

# Off-camera architectural sun louvers casting crisp late-afternoon diagonal golden-hour light bands
# across the fluted travertine colonnade & foreground terrace (while keeping hero sanctuary sunlit!)
for i in range(7):
    louv = sk.make_beveled_box(
        sc, f"WallSunLouver_{i}", (10.5, 0.22, 0.24),
        (-4.83, -1.44, 1.85 + i * 0.80), m_trav, bevel_w=0.006, segments=1, collection=wall_col,
    )
    louv.rotation_euler = (0.0, math.radians(18.0), math.radians(45.0))
    louv.visible_camera = False

# Two wide foreground pergola slats throwing a delicate diagonal shadow band across the bottom terrace apron
for i, z_fg in enumerate((2.15, 3.75)):
    fg_l = sk.make_beveled_box(
        sc, f"ForeSunLouver_{i}", (8.5, 0.24, 0.26),
        (-2.80, -5.20, z_fg), m_trav, bevel_w=0.006, segments=1, collection=wall_col,
    )
    fg_l.rotation_euler = (0.0, math.radians(18.0), math.radians(45.0))
    fg_l.visible_camera = False


# ---------------------------------------------------------------------------
# 4. Sculpted 9x9 Architectural Pillars (Rigid Pistons!) & Machined Satin-Bronze Collars
# ---------------------------------------------------------------------------
L_PILLAR = 1.05  # Fixed sculpted length so bevels & carved mineral veins NEVER stretch!


def _build_cylinder_mesh(name: str, radius: float, depth: float, verts: int = 44, bevel_w: float = 0.009, segments: int = 3) -> bpy.types.Mesh:
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=int(verts),
        radius1=float(radius), radius2=float(radius), depth=float(depth),
    )
    cap_edges = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-4]
    if bevel_w > 0.0 and cap_edges:
        bmesh.ops.bevel(
            bm, geom=cap_edges, offset=float(bevel_w), segments=int(segments),
            profile=0.58, affect="EDGES", clamp_overlap=True,
        )
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    # Clean smooth side shading with crisp top-cap chamfer (angle-weighted via object op after linking)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    return me


def _build_collar_mesh(name: str, r_outer: float, r_lip: float, h_base: float = 0.018, h_lip: float = 0.008) -> bpy.types.Mesh:
    """2-step machined Satin Bronze circular ferrule collar (flange + inner retaining sleeve)."""
    bm = bmesh.new()
    # Lower circular flange seated on travertine deck (z = 0..h_base)
    g1 = bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=40,
        radius1=float(r_outer), radius2=float(r_outer), depth=float(h_base),
    )
    for v in g1["verts"]:
        v.co.z += 0.5 * h_base
    # Upper chamfered retaining lip hugging the stone cylinder (z = h_base..h_base+h_lip)
    g2 = bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=40,
        radius1=float(r_lip), radius2=float(r_lip), depth=float(h_lip),
    )
    for v in g2["verts"]:
        v.co.z += h_base + 0.5 * h_lip
    cap_edges = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-4]
    bmesh.ops.bevel(bm, geom=cap_edges, offset=0.0028, segments=2, profile=0.58, affect="EDGES", clamp_overlap=True)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    return me


def _smooth_angle(ob: bpy.types.Object, angle_deg: float = 38.0) -> None:
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    try:
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angle_deg), keep_sharp_edges=True)
    except Exception:
        pass
    ob.select_set(False)


# Shared ultra-clean beveled stone cylinder & bronze collar mesh datablocks (fast Cycles BVH!)
me_collar_std = _build_collar_mesh("CollarStd_M", r_outer=0.084, r_lip=0.068, h_base=0.017, h_lip=0.007)
me_collar_std.materials.append(m_bronze_collar)

me_collar_crown = _build_collar_mesh("CollarCrown_M", r_outer=0.098, r_lip=0.075, h_base=0.024, h_lip=0.010)
me_collar_crown.materials.append(m_bronze_collar)

me_pil_jade = _build_cylinder_mesh("PillarJade_M", radius=R_PIL, depth=L_PILLAR, verts=42, bevel_w=0.009, segments=3)
me_pil_jade.materials.append(m_jade)

me_pil_alab = _build_cylinder_mesh("PillarAlab_M", radius=R_PIL, depth=L_PILLAR, verts=42, bevel_w=0.009, segments=3)
me_pil_alab.materials.append(m_alab)

me_pil_crown = _build_cylinder_mesh("PillarCrown_M", radius=R_CROWN, depth=L_PILLAR, verts=48, bevel_w=0.010, segments=3)
me_pil_crown.materials.append(m_alab)

pillar_obs: list[bpy.types.Object] = []
smoothed_meshes: set[str] = set()
for idx in range(N_PIL):
    x, y = float(PX[idx]), float(PY[idx])
    is_c = (idx == CENTER_IDX)

    # 1) Machined 2-step Satin Bronze ferrule collar seated cleanly on DECK_Z
    c_me = me_collar_crown if is_c else me_collar_std
    c_ob = bpy.data.objects.new(f"Collar_{idx:02d}", c_me)
    hero_col.objects.link(c_ob)
    c_ob.location = Vector((x, y, DECK_Z))
    if c_me.name not in smoothed_meshes:
        _smooth_angle(c_ob, 36.0)
        smoothed_meshes.add(c_me.name)

    # 2) Rigid sculpted Celadon Jade / Carved Alabaster pillar cylinder
    if is_c:
        p_me = me_pil_crown
    elif int(IS_ALAB[idx]) == 1:
        p_me = me_pil_alab
    else:
        p_me = me_pil_jade
    p_ob = bpy.data.objects.new(f"Pillar_{idx:02d}", p_me)
    hero_col.objects.link(p_ob)
    p_ob.location = Vector((x, y, COLLAR_TOP_Z + float(HEIGHTS[0, idx]) - 0.5 * L_PILLAR))
    p_ob.color = (0.0, 0.0, 0.0, 1.0)
    if p_me.name not in smoothed_meshes:
        _smooth_angle(p_ob, 38.0)
        smoothed_meshes.add(p_me.name)
    pillar_obs.append(p_ob)

# Bespoke recessed Satin Bronze crown inlay band near top cap of Central Alabaster Crown Pillar (4,4)
crown_band = sk.make_beveled_cylinder(
    sc, "CrownTopBand", radius=R_CROWN + 0.0016, depth=0.014,
    loc=(0.0, 0.0, 0.5 * L_PILLAR - 0.054), mat=m_bronze_collar,
    verts=48, bevel_w=0.0022, segments=2, collection=hero_col,
)
crown_band.parent = pillar_obs[CENTER_IDX]


# ---------------------------------------------------------------------------
# 5. Diegetic 24-Segment Bronze & Solstice-Amber Halo Ring around Crown Pillar!
# ---------------------------------------------------------------------------
def _make_horizontal_arc(
    name: str,
    r_in: float,
    r_out: float,
    z_bot: float,
    z_top: float,
    a0_deg: float,
    a1_deg: float,
    mat: bpy.types.Material,
    segs: int = 12,
    bevel_w: float = 0.002,
) -> bpy.types.Object:
    """Build a precision beveled horizontal architectural ring arc centered at (0, 0)."""
    angs = np.linspace(math.radians(a0_deg), math.radians(a1_deg), segs + 1)
    closed = abs((a1_deg - a0_deg) - 360.0) < 0.01
    verts, faces = [], []
    n_pts = segs if closed else (segs + 1)
    for i in range(n_pts):
        ca, sa = math.cos(float(angs[i])), math.sin(float(angs[i]))
        verts.append((r_in * ca, r_in * sa, z_bot))
        verts.append((r_out * ca, r_out * sa, z_bot))
        verts.append((r_out * ca, r_out * sa, z_top))
        verts.append((r_in * ca, r_in * sa, z_top))
    for i in range(segs):
        b0 = i * 4
        b1 = ((i + 1) % n_pts) * 4
        for j in range(4):
            jn = (j + 1) % 4
            faces.append((b0 + j, b1 + j, b1 + jn, b0 + jn))
    if not closed:
        faces.append((0, 1, 2, 3))
        e = segs * 4
        faces.append((e, e + 3, e + 2, e + 1))
    me = bpy.data.meshes.new(name + "_M")
    me.from_pydata(verts, [], faces)
    me.update()
    # Guarantee 100% consistent outward watertight normals before beveling!
    bm_fix = bmesh.new()
    bm_fix.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm_fix, faces=list(bm_fix.faces))
    bm_fix.to_mesh(me)
    bm_fix.free()
    ob = bpy.data.objects.new(name, me)
    hero_col.objects.link(ob)
    ob.data.materials.append(mat)
    sk.apply_bevel_and_smooth(ob, width=bevel_w, segments=2, angle_deg=35.0)
    return ob


# Machined outer Satin Bronze sundial bezel framing the Crown Pillar collar (r=0.098..0.144m -> 17mm clean gap to neighbors!)
_make_horizontal_arc(
    "CrownHaloBezelOuter", r_in=0.136, r_out=0.145,
    z_bot=DECK_Z, z_top=DECK_Z + 0.038, a0_deg=0.0, a1_deg=360.0,
    mat=m_bronze_collar, segs=64, bevel_w=0.0022,
)
_make_horizontal_arc(
    "CrownHaloBezelFloor", r_in=0.096, r_out=0.140,
    z_bot=DECK_Z, z_top=DECK_Z + 0.026, a0_deg=0.0, a1_deg=360.0,
    mat=m_bronze_collar, segs=64, bevel_w=0.0018,
)

# 24 individual beveled dial arc segments filling smoothly clockwise around 360 deg (starting at front -45 deg!)
N_HALO_SEGS = 24
halo_seg_obs: list[bpy.types.Object] = []
for s in range(N_HALO_SEGS):
    # Start right toward camera front (-45 deg) and progress gracefully clockwise!
    a_start = -45.0 - s * (360.0 / N_HALO_SEGS) - 0.9
    a_end = a_start - (360.0 / N_HALO_SEGS - 1.8)
    seg_ob = _make_horizontal_arc(
        f"HaloSeg_{s:02d}", r_in=0.104, r_out=0.134,
        z_bot=DECK_Z + 0.025, z_top=DECK_Z + 0.037,
        a0_deg=a_end, a1_deg=a_start,
        mat=m_halo_seg, segs=6, bevel_w=0.0016,
    )
    seg_ob.color = (0.0, 0.0, 0.0, 1.0)
    halo_seg_obs.append(seg_ob)


# ---------------------------------------------------------------------------
# 6. Heavy Mirror-Satin Brushed-Bronze Surfing Architectural Sphere (anisotropy=0.0!)
# ---------------------------------------------------------------------------
bm_orb = bmesh.new()
bmesh.ops.create_uvsphere(bm_orb, u_segments=64, v_segments=48, radius=R_ORB)
me_orb = bpy.data.meshes.new("HeroBronzeOrb_M")
bm_orb.to_mesh(me_orb)
bm_orb.free()
me_orb.polygons.foreach_set("use_smooth", [True] * len(me_orb.polygons))
orb_ob = bpy.data.objects.new("HeroBronzeOrb", me_orb)
hero_col.objects.link(orb_ob)
orb_ob.data.materials.append(m_bronze_orb)
orb_ob.rotation_mode = "QUATERNION"
orb_ob.location = Vector(tuple(float(v) for v in ORB_POS[0]))
orb_ob.rotation_quaternion = Quaternion(tuple(float(v) for v in ORB_QUAT[0]))

# Localized warm honey-gold bounce lights (real subtle golden caustics onto bronze collars & jade bevels!)
def _add_point_light(name: str, loc: tuple[float, float, float], color: tuple[float, float, float], energy: float, radius: float = 0.09):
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


orb_pt_ob, orb_pt_ld = _add_point_light("OrbHoneyBounce", (0.0, 0.0, 0.7), sk.hex_lin("#FFD082"), energy=0.8, radius=0.09)
crown_pt_ob, crown_pt_ld = _add_point_light("CrownSolsticeGlow", (0.0, 0.0, DECK_Z + 0.30), sk.hex_lin("#FFD080"), energy=0.0, radius=0.14)

# ---------------------------------------------------------------------------
# 7. Sun-Drenched Solstice Architectural Lighting Rig (Zero Harsh Neon!)
# ---------------------------------------------------------------------------
# Late-afternoon golden Solstice Sun (elevation 24 deg, azimuth -114 deg -> rakes front of +45 deg fluted wall!)
sk.add_sun_light(
    sc, "SolsticeSun", elevation_deg=24.0, azimuth_deg=-114.0,
    energy=5.2, color=sk.hex_lin("#FFE0B2"), angle_deg=1.6,
)
# Cool Roman sky window fill from camera-right keeping shadows airy & luminous
sk.add_softbox_light(
    sc, "CoolSkyFill", (4.6, -2.0, 4.8), (0.0, 0.0, 0.60),
    energy=145.0, size_x=5.4, size_y=4.2, color=sk.hex_lin("#C7DCFF"),
    spread_deg=120.0, gradient="NONE", visible_glossy=True, specular_factor=0.18,
)
# Overhead linear architectural skylight reflection strip catching jade & bronze tops cleanly
sk.add_softbox_light(
    sc, "JadeSpecStrip", (2.6, 3.0, 4.0), (0.0, 0.0, 0.70),
    energy=95.0, size_x=0.60, size_y=3.6, color=(1.0, 0.98, 0.94),
    spread_deg=55.0, gradient="LINEAR", visible_glossy=True, visible_diffuse=False,
)
# Subtle off-camera negative-fill flag carving a dark sculpted specular band across the bronze sphere
sk.add_negative_fill(sc, "NegBronzeSculpt", (4.2, 1.4, 2.2), (0.0, 0.0, 0.75), size_x=2.6, size_y=2.6)


# ---------------------------------------------------------------------------
# 8. Smooth Periodic 32.0s Telephoto Cinema Camera Crane/Orbit (74mm -> 84mm -> 74mm, f/3.4, 7-Blade!)
# ---------------------------------------------------------------------------
def _periodic_bump(t: float, center: float, width: float) -> float:
    d_t = ((t - center + 0.5 * DUR) % DUR) - 0.5 * DUR
    return math.exp(-0.5 * (d_t / width) ** 2)


_B_CL_0 = _periodic_bump(0.0, 28.6, 5.2)
_B_MID_0 = _periodic_bump(0.0, 16.2, 5.8)
_B_EL_0 = _periodic_bump(0.0, 23.2, 4.8)


def _eval_camera(t: float):
    """Exact 32.0s periodic telephoto crane/orbit: Frame 1920 == Frame 0 with zero seam!"""
    u = 2.0 * math.pi * (t % DUR) / DUR

    b_cl = max(0.0, _periodic_bump(t, 28.6, 5.2) - _B_CL_0) / (1.0 - _B_CL_0)
    b_mid = max(0.0, _periodic_bump(t, 16.2, 5.8) - _B_MID_0) / (1.0 - _B_MID_0)
    b_el = (_periodic_bump(t, 23.2, 4.8) - _B_EL_0) / (1.0 - _B_EL_0)

    # Graceful gallery azimuth orbit around -45 deg (+/- 10.5 deg), pulling symmetric toward Climax!
    az_deg = -45.0 + 10.5 * math.sin(u) - 2.6 * math.sin(2.0 * u)
    # Smooth elevation rise in Act III so viewer gazes straight into the inward golden spiral & Halo Ring!
    el_deg = 27.5 - 1.7 * math.sin(u) + 3.9 * b_el

    # Silky telephoto compression 74.0mm -> ~78.2mm (Act II/III) -> 84.0mm (Climax!) -> 74.0mm (Loop!)
    lens = 74.0 + 3.2 * b_mid + 9.65 * b_cl
    dist = 11.95 - 0.28 * b_mid - 0.52 * b_cl

    az = math.radians(az_deg)
    el = math.radians(el_deg)
    tgt = Vector((0.0, 0.0, 0.62 + 0.07 * b_cl))
    loc = tgt + Vector((
        dist * math.cos(el) * math.cos(az),
        dist * math.cos(el) * math.sin(az),
        dist * math.sin(el),
    ))
    return loc, tgt, float(lens), 3.4


cam_loc0, cam_tgt0, cam_lens0, cam_fstop0 = _eval_camera(0.0)
cam_rig = sk.CameraRig(
    sc, loc=tuple(cam_loc0), target=tuple(cam_tgt0),
    lens=cam_lens0, shift_y=0.045, fstop=cam_fstop0, blades=7,
)


# ---------------------------------------------------------------------------
# 9. Frame Updater & Render Loop
# ---------------------------------------------------------------------------
def update_frame(fr: int) -> None:
    t = fr / float(FPS)

    # 1) Periodic telephoto camera pose
    cloc, tloc, lens, fstop = _eval_camera(t)
    cam_rig.cam.location = cloc
    cam_rig.target.location = tloc
    cam_rig.cam.data.lens = lens
    cam_rig.cam.data.dof.aperture_fstop = fstop

    # 2) Rigid sculpted pillar pistons & warm internal honey-gold SSS luminescence
    hs = HEIGHTS[fr]
    gs = GLOWS[fr]
    for idx in range(N_PIL):
        ob = pillar_obs[idx]
        ob.location.z = COLLAR_TOP_Z + float(hs[idx]) - 0.5 * L_PILLAR
        g_norm = float(min(1.0, max(0.0, gs[idx] / 1.25)))
        ob.color = (g_norm, g_norm, g_norm, 1.0)

    # 3) Diegetic 24-Segment Bronze & Solstice-Amber Crown Halo Ring
    hf = float(HALO_FILL[fr])
    hp = float(HALO_PULSE[fr])
    f_pos = hf * float(N_HALO_SEGS)
    for s in range(N_HALO_SEGS):
        seg_on = max(0.0, min(1.0, f_pos - float(s)))
        lit = min(1.0, seg_on * 0.72 + hp * 0.28)
        halo_seg_obs[s].color = (lit, lit, lit, 1.0)

    # 4) Mirror-satin brushed-bronze architectural sphere surfing across pillar crests
    op = ORB_POS[fr]
    orb_ob.location = Vector((float(op[0]), float(op[1]), float(op[2])))
    orb_ob.rotation_quaternion = Quaternion(tuple(float(v) for v in ORB_QUAT[fr]))

    # 5) Subtle warm honey-gold physical bounce lights beneath orb & above Crown Halo
    d_orb = np.hypot(PX - op[0], PY - op[1])
    near_g = float(gs[int(np.argmin(d_orb))])
    orb_pt_ob.location = Vector((float(op[0]), float(op[1]), float(op[2]) - R_ORB - 0.015))
    orb_pt_ld.energy = 0.35 + 1.95 * near_g

    crown_pt_ob.location = Vector((0.0, 0.0, COLLAR_TOP_Z + float(hs[CENTER_IDX]) + 0.14))
    crown_pt_ld.energy = 0.25 * hf + 4.20 * hp


def parse_frames(spec: str) -> list[int]:
    if spec == "auto":
        if MODE == "stills":
            # 6 iconic narrative story beats across the 32.0s multi-act seamless loop!
            beats_s = [
                1.68,   # Still 1: Act I — Awakening Planar Ripple & fresh warm honey-gold strike glow
                12.80,  # Still 2: Act II — Interfering Dual Standing-Wave Diamond Lattice + Figure-8 Orb
                22.80,  # Still 3: Act III — Inward-Spiraling Golden Vortex + 74% filled Bronze Halo Ring
                28.63,  # Still 4: Pre-Apex — 360-deg Golden Crown Halo Lock + Bronze Orb Apex Hop over Center!
                29.00,  # Still 5: CLIMAX! — Orb depressing Crown Pillar + Blazing Inner Radial Shockwave!
                29.60,  # Still 6: Full-Sanctuary Radiant Outward Shockwave Crest sweeping all 81 pillars!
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
print(
    f"[solstice_wave_v2/scene] mode={MODE} spp={SPP_ARG} scale={SCALE_ARG}% "
    f"rendering {len(frames_to_render)} frames...",
    flush=True,
)

for idx, fr in enumerate(frames_to_render):
    out_png = os.path.join(OUT_DIR, f"still_{idx+1:02d}_f{fr:04d}.png" if MODE == "stills" else f"f_{fr:04d}.png")
    if os.path.exists(out_png) and os.path.getsize(out_png) > 0:
        print(f"skip existing {os.path.basename(out_png)}", flush=True)
        continue
    update_frame(fr)
    sc.render.filepath = out_png
    bpy.ops.render.render(write_still=True)
    print(f"rendered {os.path.basename(out_png)} (t={fr / FPS:.2f}s)", flush=True)
