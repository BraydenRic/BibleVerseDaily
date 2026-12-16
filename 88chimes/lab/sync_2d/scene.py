r"""Fast Elevated-2.5D Cycles Scene Builder & Frame Renderer for `sync_2d`.

Theme: `midnight_jewel` (Deep Midnight Sapphire + Radial Brushed-Platinum Horological Bezel +
       24 Recessed Concentric Tracks + Brushed-Gold Meridian Chime Bar + 24 Jewel-Ceramic Orbs)
Performance: ZERO ShaderNodeBevel, ZERO VolumeScatter, ZERO SSS, ZERO Glass Refraction,
             ZERO per-frame mesh rebuilds (rigid orbital trail arcs!) -> <0.9 s/frame @ 40 spp
             (1080x1920 Cycles OptiX + OIDN GPU with persistent data).

CLI:
    blender.exe -b --factory-startup --python-exit-code 1 -P scene.py -- \
        <sim.npz> <out_dir> <mode:still|rough|final> <frame_spec> [samples]

Note: Renders in a resumable loop skipping existing non-empty PNGs (`f_0000.png` .. `f_2099.png`).
"""
from __future__ import annotations

import math
import sys
import time
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector

# Ensure parent `88chimes/lab` (or co-located Windows Temp kit dir) is importable
SCRIPT_DIR = Path(__file__).resolve().parent
for cand in (SCRIPT_DIR, SCRIPT_DIR.parent):
    s = str(cand)
    if s not in sys.path:
        sys.path.insert(0, s)

import elevated_2d_kit as e2d  # noqa: E402
import studio_kit as sk  # noqa: E402

THEME_NAME = "midnight_jewel"
CYAN_HEX = "#36D6EA"
ICE_HEX = "#C6E2FF"
GOLD_HEX = "#FFD978"
GOLD_HOT_HEX = "#FFF7DF"
PLAT_HEX = "#E4ECFA"


# ---------------------------------------------------------------------------
# CLI Frame-Spec Parser
# ---------------------------------------------------------------------------

def parse_frames_spec(spec: str, n_frames: int, hero_stills: np.ndarray) -> list[int]:
    """Parse `0-2099`, `0,30,1860`, `hero`, or mixed `0-10,870,1860` into sorted unique indices."""
    s = spec.strip().lower()
    if s == "hero":
        return sorted({int(x) for x in hero_stills if 0 <= int(x) < n_frames})
    out: set[int] = set()
    for part in s.split(","):
        p = part.strip()
        if not p:
            continue
        if "-" in p:
            a_s, b_s = p.split("-", 1)
            a, b = int(a_s), int(b_s)
            lo, hi = max(0, min(a, b)), min(n_frames - 1, max(a, b))
            for fr in range(lo, hi + 1):
                out.add(fr)
        else:
            fr = int(p)
            if 0 <= fr < n_frames:
                out.add(fr)
    return sorted(out)


def _shade_auto_smooth(ob: bpy.types.Object, angle_deg: float = 35.0) -> None:
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    try:
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angle_deg), keep_sharp_edges=True)
    except Exception:
        pass
    ob.select_set(False)


# ---------------------------------------------------------------------------
# Fast Shared Materials (ObjectInfo-Driven -> Single Material Across Pools!)
# ---------------------------------------------------------------------------

def mat_object_color_emissive(name: str, strength_mult: float = 6.5) -> bpy.types.Material:
    """Shared emissive shader driven by per-object `ob.color` (RGB=color, A*mult=strength)."""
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
    mul.inputs[1].default_value = float(strength_mult)

    L.new(oi.outputs["Color"], em.inputs["Color"])
    L.new(oi.outputs["Alpha"], mul.inputs[0])
    L.new(mul.outputs["Value"], em.inputs["Strength"])
    L.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def mat_jewel_ceramic_object_color(name: str = "JewelOrbSharedMat", em_mult: float = 8.0) -> bpy.types.Material:
    """Luxury glossy lacquered jewel-ceramic marble shader reading per-orb `ob.color`.

    RGB -> Base Color & Emission Color; Alpha * em_mult -> Emission Strength.
    High clearcoat + tight specular catches crisp softbox catchlights while glowing on strikes!
    """
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    bs = N["Principled BSDF"]
    bs.inputs["Metallic"].default_value = 0.10
    bs.inputs["Roughness"].default_value = 0.065
    bs.inputs["IOR"].default_value = 1.56
    bs.inputs["Specular IOR Level"].default_value = 0.65
    bs.inputs["Coat Weight"].default_value = 0.95
    bs.inputs["Coat Roughness"].default_value = 0.020
    if "Diffuse Roughness" in bs.inputs:
        bs.inputs["Diffuse Roughness"].default_value = 0.22

    oi = N.new("ShaderNodeObjectInfo")
    mul = N.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = float(em_mult)

    L.new(oi.outputs["Color"], bs.inputs["Base Color"])
    L.new(oi.outputs["Color"], bs.inputs["Emission Color"])
    L.new(oi.outputs["Alpha"], mul.inputs[0])
    L.new(mul.outputs["Value"], bs.inputs["Emission Strength"])
    return mat


def mat_object_trail_ribbon(name: str = "OrbTrailSharedMat", strength: float = 2.9) -> bpy.types.Material:
    """Silky tapered orbital trail shader: UV.x^2.3 * ObjectInfo.Alpha -> Transparent/Emission mix."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    N.clear()

    out = N.new("ShaderNodeOutputMaterial")
    tr = N.new("ShaderNodeBsdfTransparent")
    em = N.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = float(strength)

    oi = N.new("ShaderNodeObjectInfo")
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ")
    pw = N.new("ShaderNodeMath")
    pw.operation = "POWER"
    pw.inputs[1].default_value = 2.35
    mul = N.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"

    mx = N.new("ShaderNodeMixShader")
    L.new(oi.outputs["Color"], em.inputs["Color"])
    L.new(tc.outputs["UV"], sep.inputs["Vector"])
    L.new(sep.outputs["X"], pw.inputs[0])
    L.new(pw.outputs["Value"], mul.inputs[0])
    L.new(oi.outputs["Alpha"], mul.inputs[1])
    L.new(mul.outputs["Value"], mx.inputs["Fac"])
    L.new(tr.outputs["BSDF"], mx.inputs[1])
    L.new(em.outputs["Emission"], mx.inputs[2])
    L.new(mx.outputs["Shader"], out.inputs["Surface"])
    return mat


def get_emission_node(mat: bpy.types.Material) -> bpy.types.ShaderNodeEmission:
    for node in mat.node_tree.nodes:
        if node.type == "EMISSION":
            return node
    raise RuntimeError(f"Material {mat.name!r} has no Emission node")


# ---------------------------------------------------------------------------
# Horological 2.5D Geometry Builders (Pure bmesh, Zero Runtime Rebuild!)
# ---------------------------------------------------------------------------

def make_recessed_dial_disc(
    sc: bpy.types.Scene,
    name: str,
    radius: float,
    y_front: float,
    thick: float,
    mat: bpy.types.Material,
    segs: int = 128,
) -> bpy.types.Object:
    """Deep satin midnight-sapphire horological dial plate sitting inside the bezel."""
    bm = bmesh.new()
    v_f = []
    v_b = []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        ca, sa = math.cos(a), math.sin(a)
        v_f.append(bm.verts.new((radius * ca, y_front, radius * sa)))
        v_b.append(bm.verts.new((radius * ca, y_front + thick, radius * sa)))
    bm.faces.new(list(reversed(v_f)))
    bm.faces.new(v_b)
    for i in range(segs):
        inext = (i + 1) % segs
        bm.faces.new((v_f[i], v_f[inext], v_b[inext], v_b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    me = bpy.data.meshes.new(name + "_M")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    ob.data.materials.append(mat)
    _shade_auto_smooth(ob, angle_deg=35.0)
    return ob


def make_concentric_tracks(
    sc: bpy.types.Scene,
    r_tracks: np.ndarray,
    mat_track: bpy.types.Material,
    y_front: float = 0.056,
    y_back: float = 0.073,
    half_w: float = 0.0021,
    segs: int = 112,
) -> bpy.types.Object:
    """Build all 24 razor-thin brushed-sapphire/platinum circular tracks as ONE static mesh."""
    bm = bmesh.new()
    for r_val in r_tracks:
        r = float(r_val)
        r_in = r - half_w
        r_out = r + half_w
        # Slight chamfered top crown (trapezoidal cross-section catches raking highlights!)
        r_in_f = r - half_w * 0.72
        r_out_f = r + half_w * 0.72
        ring = []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            ca, sa = math.cos(a), math.sin(a)
            v0 = bm.verts.new((r_in_f * ca, y_front, r_in_f * sa))
            v1 = bm.verts.new((r_out_f * ca, y_front, r_out_f * sa))
            v2 = bm.verts.new((r_out * ca, y_back, r_out * sa))
            v3 = bm.verts.new((r_in * ca, y_back, r_in * sa))
            ring.append((v0, v1, v2, v3))
        for i in range(segs):
            a_v = ring[i]
            b_v = ring[(i + 1) % segs]
            for j in range(4):
                jn = (j + 1) % 4
                bm.faces.new((a_v[j], a_v[jn], b_v[jn], b_v[j]))

    # Subtle recessed 6 o'clock meridian mirror-axis hairline (enhances 2-WAVE Yin-Yang read!)
    g = bmesh.ops.create_cube(bm, size=1.0)
    for v in g["verts"]:
        v.co.x = v.co.x * 0.0036
        v.co.y = (y_front + 0.009) + v.co.y * 0.006
        v.co.z = -0.555 + v.co.z * 0.830

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("ConcentricTracks_M")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("ConcentricTracks", me)
    sc.collection.objects.link(ob)
    ob.data.materials.append(mat_track)
    ob.visible_shadow = False
    _shade_auto_smooth(ob, angle_deg=35.0)
    return ob


def make_bezel_index_ticks(
    sc: bpy.types.Scene,
    r_mid: float,
    mat_plat: bpy.types.Material,
    mat_gold: bpy.types.Material,
    y_face: float = -0.015,
) -> tuple[bpy.types.Object, bpy.types.Object]:
    """11 sleek platinum watch-bezel hour indices + bold champagne-gold 12 o'clock alignment chevron."""
    bm_p = bmesh.new()
    for hr in range(1, 12):
        # Clockwise from 12 o'clock (pi/2)
        ang = 0.5 * math.pi - hr * (math.pi / 6.0)
        ca, sa = math.cos(ang), math.sin(ang)
        is_card = (hr % 3 == 0)
        t_len = 0.036 if is_card else 0.024
        t_w = 0.0085 if is_card else 0.0055
        t_d = 0.008
        g = bmesh.ops.create_cube(bm_p, size=1.0)
        for v in g["verts"]:
            lx = v.co.x * t_len
            lz = v.co.z * t_w
            v.co.x = r_mid * ca + lx * ca - lz * sa
            v.co.z = r_mid * sa + lx * sa + lz * ca
            v.co.y = y_face + v.co.y * t_d
    bmesh.ops.recalc_face_normals(bm_p, faces=bm_p.faces)
    me_p = bpy.data.meshes.new("BezelTicks_M")
    bm_p.to_mesh(me_p)
    bm_p.free()
    ob_p = bpy.data.objects.new("BezelTicks", me_p)
    sc.collection.objects.link(ob_p)
    ob_p.data.materials.append(mat_plat)
    ob_p.visible_shadow = False

    # Bold 12 o'clock downward-pointing gold chevron right above the meridian chime bar!
    bm_g = bmesh.new()
    z_top = r_mid + 0.022
    z_tip = r_mid - 0.028
    hw = 0.018
    y0, y1 = y_face - 0.006, y_face + 0.006
    vf = [
        bm_g.verts.new((-hw, y0, z_top)),
        bm_g.verts.new((+hw, y0, z_top)),
        bm_g.verts.new((0.0, y0, z_tip)),
    ]
    vb = [
        bm_g.verts.new((-hw, y1, z_top)),
        bm_g.verts.new((+hw, y1, z_top)),
        bm_g.verts.new((0.0, y1, z_tip)),
    ]
    bm_g.faces.new(list(reversed(vf)))
    bm_g.faces.new(vb)
    for i in range(3):
        inext = (i + 1) % 3
        bm_g.faces.new((vf[i], vf[inext], vb[inext], vb[i]))
    bmesh.ops.recalc_face_normals(bm_g, faces=bm_g.faces)
    sharp = [e for e in bm_g.edges if e.calc_face_angle(0.0) > math.radians(35.0)]
    if sharp:
        bmesh.ops.bevel(bm_g, geom=sharp, offset=0.002, segments=2, profile=0.58, affect="EDGES", clamp_overlap=True)
    me_g = bpy.data.meshes.new("BezelTopChevron_M")
    bm_g.to_mesh(me_g)
    bm_g.free()
    ob_g = bpy.data.objects.new("BezelTopChevron", me_g)
    sc.collection.objects.link(ob_g)
    ob_g.data.materials.append(mat_gold)
    _shade_auto_smooth(ob_g, angle_deg=30.0)
    return ob_p, ob_g


def make_meridian_chime_bar(
    sc: bpy.types.Scene,
    mat_gold: bpy.types.Material,
    z_start: float = 0.105,
    z_end: float = 0.994,
) -> tuple[bpy.types.Object, bpy.types.Object, bpy.types.ShaderNodeEmission]:
    """Machined brushed-gold vertical meridian chime bar + glowing crystal core at 12 o'clock."""
    z_mid = 0.5 * (z_start + z_end)
    z_len = z_end - z_start

    # 1) Chamfered brushed-gold housing rail sitting cleanly behind the orbs (y = 0.018 .. 0.056)
    bm = bmesh.new()
    g = bmesh.ops.create_cube(bm, size=1.0)
    for v in g["verts"]:
        v.co.x *= 0.018
        v.co.y = 0.037 + v.co.y * 0.038
        v.co.z = z_mid + v.co.z * z_len
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0032, segments=2, profile=0.58, affect="EDGES", clamp_overlap=True)
    me = bpy.data.meshes.new("MeridianRail_M")
    bm.to_mesh(me)
    bm.free()
    rail_ob = bpy.data.objects.new("MeridianRail", me)
    sc.collection.objects.link(rail_ob)
    rail_ob.data.materials.append(mat_gold)
    _shade_auto_smooth(rail_ob, angle_deg=32.0)

    # 2) Embedded luminous gold-white crystal filament core running down the center of the rail
    m_core = sk.mat_emissive_filament("MeridianCoreEmissive", sk.hex_lin(GOLD_HEX), strength=1.6)
    bm_c = bmesh.new()
    g_c = bmesh.ops.create_cube(bm_c, size=1.0)
    for v in g_c["verts"]:
        v.co.x *= 0.0056
        v.co.y = 0.014 + v.co.y * 0.012
        v.co.z = z_mid + v.co.z * (z_len - 0.016)
    bmesh.ops.bevel(bm_c, geom=list(bm_c.edges), offset=0.0012, segments=1, profile=0.55, affect="EDGES", clamp_overlap=True)
    me_c = bpy.data.meshes.new("MeridianCore_M")
    bm_c.to_mesh(me_c)
    bm_c.free()
    core_ob = bpy.data.objects.new("MeridianCore", me_c)
    sc.collection.objects.link(core_ob)
    core_ob.data.materials.append(m_core)
    core_ob.visible_shadow = False

    return rail_ob, core_ob, get_emission_node(m_core)


def make_rigid_orbital_trail(
    sc: bpy.types.Scene,
    name: str,
    radius: float,
    arc_rad: float,
    head_half_w: float,
    y_val: float,
    mat: bpy.types.Material,
    n_segs: int = 20,
) -> bpy.types.Object:
    """Pre-built rigid tapered circular arc ribbon trailing behind local angle 0 (a in [+arc_rad -> 0]).

    Rotating around +Y by `-theta_k` places the head (a=0, u=1) at exact angle `theta_k`
    and sweeps the luminous comet tail counter-clockwise behind the clockwise-orbiting marble!
    """
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    v_pairs = []
    for i in range(n_segs + 1):
        u = i / float(n_segs)              # 0=tail tip, 1=orb head
        ang = arc_rad * (1.0 - u)          # sweeps +arc_rad -> 0
        ca, sa = math.cos(ang), math.sin(ang)
        # Soft feather right at head (u > 0.92) so tail nestles cleanly behind marble
        taper = 1.0 if u <= 0.90 else max(0.35, 1.0 - 0.65 * ((u - 0.90) / 0.10))
        hw = max(0.0005, head_half_w * (u ** 1.35) * taper)
        r_in = max(0.02, radius - hw)
        r_out = radius + hw
        v0 = bm.verts.new((r_in * ca, y_val, r_in * sa))
        v1 = bm.verts.new((r_out * ca, y_val, r_out * sa))
        v_pairs.append((v0, v1))

    for i in range(n_segs):
        f = bm.faces.new((v_pairs[i][0], v_pairs[i + 1][0], v_pairs[i + 1][1], v_pairs[i][1]))
        u0 = i / float(n_segs)
        u1 = (i + 1) / float(n_segs)
        for loop, uv in zip(f.loops, ((u0, 0.0), (u1, 0.0), (u1, 1.0), (u0, 1.0))):
            loop[uv_layer].uv = uv

    me = bpy.data.meshes.new(name + "_M")
    bm.to_mesh(me)
    bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    ob.data.materials.append(mat)
    ob.visible_shadow = False
    ob.visible_diffuse = False
    return ob


# ---------------------------------------------------------------------------
# Main Scene Construction & Resumable Frame Render Loop
# ---------------------------------------------------------------------------

def main() -> None:
    if "--" not in sys.argv:
        raise SystemExit("Usage: blender -b -P scene.py -- <sim.npz> <out_dir> <mode> <frame_spec> [samples]")
    argv = sys.argv[sys.argv.index("--") + 1:]
    if len(argv) < 4:
        raise SystemExit("Expected: <sim.npz> <out_dir> <mode:still|rough|final> <frame_spec> [samples]")

    sim_path = Path(argv[0])
    out_dir = Path(argv[1])
    mode = argv[2].strip().lower()
    frames_spec = argv[3].strip()
    spp = int(argv[4]) if len(argv) > 4 and argv[4].strip() else None

    out_dir.mkdir(parents=True, exist_ok=True)
    d = np.load(str(sim_path))

    fps = int(d["fps"])
    n_frames = int(d["n_frames"])
    n_orbs = int(d["n_orbs"])
    r_tracks = d["r_tracks"]
    orb_r = d["orb_r"]
    bezel_r_in = float(d["bezel_r_in"])
    bezel_r_out = float(d["bezel_r_out"])
    laps = d["laps"]
    orb_srgb = d["orb_srgb"]
    hero_stills = d["hero_stills"]

    theta = d["theta"]
    pos = d["pos"]
    speed_factor = d["speed_factor"]
    orb_flash = d["orb_flash"]
    fret_flash = d["fret_flash"]
    bar_glow = d["bar_glow"]
    unison_bloom = d["unison_bloom"]
    cam_zoom = d["cam_zoom"]

    shock_active = d["shock_active"]
    shock_radius = d["shock_radius"]
    shock_strength = d["shock_strength"]
    shock_color_id = d["shock_color_id"]

    halo_active = d["halo_active"]
    halo_z = d["halo_z"]
    halo_radius = d["halo_radius"]
    halo_strength = d["halo_strength"]
    halo_k = d["halo_k"]

    frames_to_render = parse_frames_spec(frames_spec, n_frames, hero_stills)
    if not frames_to_render:
        print("[sync_2d/scene] No valid frames to render.", flush=True)
        return

    # 1) Reset Blender & Configure Blazing-Fast Elevated-2.5D Cycles (`midnight_jewel`)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    spec = e2d.configure_fast_2d_render(
        sc, theme_name=THEME_NAME, mode=mode, spp=spp, res=(1080, 1920), fps=fps,
    )
    bezel_mid = 0.5 * (bezel_r_in + bezel_r_out)
    stage_objs = e2d.setup_2d_stage(
        sc,
        theme_name=THEME_NAME,
        arena_shape="circle",
        arena_radius=bezel_mid,
        stage_y=0.080,
        groove_depth=0.018,
        cam_lens=95.0,
        cam_dist=12.0,
        shift_y=0.030,
    )
    cam = stage_objs["camera"]
    cam_base_y = -12.0

    # 2) Horological Brushed-Platinum Outer Bezel, Sapphire Step, Recessed Dial & Hub
    m_plat = e2d.mat_anodized_metal_fast(
        "BezelPlatinum",
        spec.metal_base_hex,
        spec.metal_edge_hex,
        r_range=spec.metal_rough,
        anisotropy=0.72,
        gabor_scale=115.0,
        bump_s=0.013,
        radial=True,
    )
    m_sapphire_lip = e2d.mat_anodized_metal_fast(
        "SapphireStepLip",
        "#243558",
        "#5D82BE",
        r_range=(0.18, 0.26),
        anisotropy=0.68,
        gabor_scale=120.0,
        bump_s=0.010,
        radial=True,
    )
    m_gold = e2d.mat_anodized_metal_fast(
        "MeridianGold",
        "#E0B96B",
        "#FFF0CA",
        r_range=(0.12, 0.19),
        anisotropy=0.70,
        gabor_scale=120.0,
        bump_s=0.010,
        radial=False,
    )
    m_dial = e2d.mat_matte_stage(
        "SapphireDialPlate",
        "#050914",
        r_range=(0.28, 0.38),
        diff_rough=0.52,
        bump_s=0.010,
    )
    m_tracks = e2d.mat_anodized_metal_fast(
        "TrackSapphirePlatinum",
        "#364D76",
        "#94B6EB",
        r_range=(0.17, 0.26),
        anisotropy=0.74,
        gabor_scale=135.0,
        bump_s=0.008,
        radial=True,
    )

    # Stepped machined outer bezel + recessed sapphire dial
    e2d.make_chamfered_c_ring(
        sc, "OuterBezel",
        r_in=bezel_r_in, r_out=bezel_r_out, thick=0.072, gap_deg=0.0,
        mat=m_plat, y_center=0.022, segs=128, bevel_w=0.008,
    )
    e2d.make_chamfered_c_ring(
        sc, "InnerSapphireLip",
        r_in=bezel_r_in - 0.024, r_out=bezel_r_in + 0.002, thick=0.040, gap_deg=0.0,
        mat=m_sapphire_lip, y_center=0.044, segs=128, bevel_w=0.004,
    )
    make_recessed_dial_disc(
        sc, "SapphireDialDisc", radius=bezel_r_in, y_front=0.072, thick=0.008, mat=m_dial, segs=128,
    )
    make_bezel_index_ticks(sc, bezel_mid, mat_plat=m_plat, mat_gold=m_gold, y_face=-0.015)

    # Central chamfered platinum/sapphire hub medallion anchoring the 24 tracks & meridian bar
    e2d.make_chamfered_c_ring(
        sc, "CenterHubRing",
        r_in=0.084, r_out=0.130, thick=0.052, gap_deg=0.0,
        mat=m_plat, y_center=0.032, segs=64, bevel_w=0.005,
    )
    make_recessed_dial_disc(
        sc, "CenterHubCap", radius=0.088, y_front=0.024, thick=0.048, mat=m_sapphire_lip, segs=64,
    )
    # Central luminous medallion jewel (pulses subtly, blazes gold-white on unison!)
    m_hub_jewel = sk.mat_emissive_filament("CenterHubJewelMat", sk.hex_lin(CYAN_HEX), strength=1.6)
    bm_hj = bmesh.new()
    bmesh.ops.create_icosphere(bm_hj, subdivisions=3, radius=0.026)
    me_hj = bpy.data.meshes.new("CenterHubJewel_M")
    bm_hj.to_mesh(me_hj)
    bm_hj.free()
    me_hj.polygons.foreach_set("use_smooth", [True] * len(me_hj.polygons))
    hub_jewel = bpy.data.objects.new("CenterHubJewel", me_hj)
    sc.collection.objects.link(hub_jewel)
    hub_jewel.location = Vector((0.0, 0.008, 0.0))
    hub_jewel.data.materials.append(m_hub_jewel)
    hub_jewel.visible_shadow = False
    hub_jewel_em = get_emission_node(m_hub_jewel)

    # 3) 24 Concentric Razor-Thin Brushed-Sapphire/Platinum Tracks (Single Combined Static Mesh!)
    make_concentric_tracks(sc, r_tracks, m_tracks, y_front=0.056, y_back=0.073, half_w=0.0021, segs=112)

    # 4) Vertical Brushed-Gold Meridian Chime Bar + Glowing Core + 24 Precision Chime Fret Gems
    _, _, meridian_em = make_meridian_chime_bar(sc, m_gold, z_start=0.105, z_end=bezel_r_in + 0.002)

    m_fret_shared = mat_object_color_emissive("MeridianFretPoolMat", strength_mult=8.0)
    bm_fr = bmesh.new()
    g_fr = bmesh.ops.create_cube(bm_fr, size=1.0)
    for v in g_fr["verts"]:
        v.co.x *= 0.024
        v.co.y *= 0.008
        v.co.z *= 0.0052
    bmesh.ops.bevel(bm_fr, geom=list(bm_fr.edges), offset=0.0012, segments=1, profile=0.55, affect="EDGES", clamp_overlap=True)
    me_fr = bpy.data.meshes.new("MeridianFretShared_M")
    bm_fr.to_mesh(me_fr)
    bm_fr.free()
    me_fr.polygons.foreach_set("use_smooth", [True] * len(me_fr.polygons))
    me_fr.materials.append(m_fret_shared)

    fret_objs: list[bpy.types.Object] = []
    for k in range(n_orbs):
        fr_ob = bpy.data.objects.new(f"MeridianFret_{k:02d}", me_fr)
        sc.collection.objects.link(fr_ob)
        fr_ob.location = Vector((0.0, 0.002, float(r_tracks[k])))
        fr_ob.visible_shadow = False
        fret_objs.append(fr_ob)

    # 5) 24 Glossy Jewel-Ceramic Orbs + 24 Rigid Tapered Orbital Motion-Trail Arcs
    m_orb_shared = mat_jewel_ceramic_object_color("JewelOrbSharedMat", em_mult=8.0)
    bm_orb = bmesh.new()
    bmesh.ops.create_icosphere(bm_orb, subdivisions=4, radius=1.0)
    me_orb = bpy.data.meshes.new("JewelOrbShared_M")
    bm_orb.to_mesh(me_orb)
    bm_orb.free()
    me_orb.polygons.foreach_set("use_smooth", [True] * len(me_orb.polygons))
    me_orb.materials.append(m_orb_shared)

    m_trail_shared = mat_object_trail_ribbon("OrbTrailSharedMat", strength=2.9)

    orb_y = -0.015
    trail_y = -0.002
    orb_objs: list[bpy.types.Object] = []
    trail_objs: list[bpy.types.Object] = []
    lap_max = float(np.max(laps))

    for k in range(n_orbs):
        ob = bpy.data.objects.new(f"Orb_{k:02d}", me_orb)
        sc.collection.objects.link(ob)
        rr = float(orb_r[k])
        ob.scale = Vector((rr, rr, rr))
        orb_objs.append(ob)

        # Rigid arc length scales gracefully with orbital speed (0.24 rad inner -> 0.50 rad outer)
        arc_rad = 0.24 + 0.26 * (float(laps[k]) / lap_max)
        tr_ob = make_rigid_orbital_trail(
            sc, f"OrbTrail_{k:02d}",
            radius=float(r_tracks[k]),
            arc_rad=arc_rad,
            head_half_w=rr * 0.56,
            y_val=trail_y,
            mat=m_trail_shared,
            n_segs=20,
        )
        trail_objs.append(tr_ob)

    # 6) Pre-Allocated Center Shockwave Ring Pool (`e2d.make_shockwave_ring`)
    max_shock = shock_active.shape[1]
    m_vfx_shared = mat_object_color_emissive("ShockwavePoolMat", strength_mult=6.5)
    shock_objs: list[bpy.types.Object] = []
    for k in range(max_shock):
        rg = e2d.make_shockwave_ring(
            sc, f"CenterShock_{k:02d}", radius=1.0, tube_r=0.011,
            loc=(0.0, -0.056, 0.0), hex_col=PLAT_HEX, strength=2.6,
        )
        rg.data.materials[0] = m_vfx_shared
        rg.hide_render = True
        shock_objs.append(rg)

    # 7) Pre-Allocated Localized Meridian Hit-Halo Micro-Ring Pool (`e2d.make_shockwave_ring`)
    max_halos = halo_active.shape[1]
    halo_objs: list[bpy.types.Object] = []
    for k in range(max_halos):
        hg = e2d.make_shockwave_ring(
            sc, f"HitHalo_{k:02d}", radius=1.0, tube_r=0.055,
            loc=(0.0, -0.048, 0.5), hex_col=CYAN_HEX, strength=2.6,
        )
        hg.data.materials[0] = m_vfx_shared
        hg.hide_render = True
        halo_objs.append(hg)

    # Linear RGB LUTs for rapid zero-overhead per-frame updates
    orb_lin = [sk.srgb_to_linear((float(orb_srgb[k, 0]), float(orb_srgb[k, 1]), float(orb_srgb[k, 2]))) for k in range(n_orbs)]
    cyan_lin = sk.hex_lin(CYAN_HEX)
    ice_lin = sk.hex_lin(ICE_HEX)
    gold_lin = sk.hex_lin(GOLD_HEX)
    gold_hot_lin = sk.hex_lin(GOLD_HOT_HEX)
    shock_palette = (cyan_lin, ice_lin, gold_lin, gold_hot_lin)

    def mix3(c0: tuple[float, float, float], c1: tuple[float, float, float], f: float) -> tuple[float, float, float]:
        f = max(0.0, min(1.0, float(f)))
        return (
            c0[0] + (c1[0] - c0[0]) * f,
            c0[1] + (c1[1] - c0[1]) * f,
            c0[2] + (c1[2] - c0[2]) * f,
        )

    # -----------------------------------------------------------------------
    # Resumable Per-Frame Update + Render Loop
    # -----------------------------------------------------------------------
    rendered = 0
    skipped = 0
    t_loop0 = time.time()

    for idx_i, fr in enumerate(frames_to_render):
        out_png = out_dir / f"f_{fr:04d}.png"
        if out_png.exists() and out_png.stat().st_size > 0:
            skipped += 1
            continue

        sc.frame_set(fr)

        # Subtle silky breath zoom-in during final spiral convergence -> release on unison
        cam.location = Vector((0.0, cam_base_y - float(cam_zoom[fr]), 0.0))

        u_bloom = float(unison_bloom[fr])
        b_glow = float(bar_glow[fr])
        spd = float(speed_factor[fr])

        # Meridian chime bar core ignition (warm gold resting -> blazing gold-white on unison!)
        bar_col = mix3(gold_lin, gold_hot_lin, min(1.0, b_glow * 0.55 + u_bloom * 0.75))
        meridian_em.inputs["Color"].default_value = sk.rgba(bar_col)
        meridian_em.inputs["Strength"].default_value = 1.4 + 3.6 * b_glow + 9.5 * (u_bloom ** 1.2)

        # Center hub jewel pulse
        hj_col = mix3(cyan_lin, gold_hot_lin, min(1.0, u_bloom * 0.90 + b_glow * 0.25))
        hub_jewel_em.inputs["Color"].default_value = sk.rgba(hj_col)
        hub_jewel_em.inputs["Strength"].default_value = 1.5 + 2.2 * b_glow + 6.5 * u_bloom

        # Update all 24 orbs, rigid orbital motion trails & meridian fret nodes
        for k in range(n_orbs):
            ox = float(pos[fr, k, 0])
            oz = float(pos[fr, k, 1])
            th = float(theta[fr, k])
            of = float(orb_flash[fr, k])
            ff = float(fret_flash[fr, k])
            base_c = orb_lin[k]

            # Glossy jewel-ceramic orb position, tactile pop scale & dynamic strike glow
            ob = orb_objs[k]
            ob.location = Vector((ox, orb_y, oz))
            rr = float(orb_r[k]) * (1.0 + 0.16 * of + 0.08 * u_bloom)
            ob.scale = Vector((rr, rr, rr))
            o_col = mix3(base_c, gold_hot_lin, min(1.0, of * 0.62 + u_bloom * 0.45))
            o_alpha = min(1.0, 0.11 + 0.58 * of + 0.32 * u_bloom)
            ob.color = (o_col[0], o_col[1], o_col[2], o_alpha)

            # Rigid orbital comet trail (pure Y-rotation, zero mesh rebuild!)
            tr = trail_objs[k]
            tr.rotation_euler = (0.0, -th, 0.0)
            t_col = mix3(base_c, gold_hot_lin, min(1.0, of * 0.45 + u_bloom * 0.55))
            t_alpha = min(0.88, (0.34 + 0.26 * spd) * (0.72 + 0.48 * of + 0.42 * u_bloom))
            tr.color = (t_col[0], t_col[1], t_col[2], t_alpha)

            # Meridian chime fret gem at (0, 0.002, r_k)
            fr_ob = fret_objs[k]
            f_col = mix3(base_c, gold_hot_lin, min(1.0, 0.35 + 0.50 * ff + 0.45 * u_bloom))
            f_alpha = min(1.0, 0.08 + 0.72 * ff + 0.45 * u_bloom)
            fr_ob.color = (f_col[0], f_col[1], f_col[2], f_alpha)

        # Update Center Shockwave Ring Pool
        for s_i in range(max_shock):
            rg = shock_objs[s_i]
            if int(shock_active[fr, s_i]) == 1 and float(shock_strength[fr, s_i]) > 0.08:
                r_s = float(shock_radius[fr, s_i])
                c_s = shock_palette[int(shock_color_id[fr, s_i]) % len(shock_palette)]
                rg.hide_render = False
                rg.scale = Vector((r_s, 1.0, r_s))
                rg.color = (c_s[0], c_s[1], c_s[2], min(1.0, float(shock_strength[fr, s_i]) / 6.5))
            else:
                rg.hide_render = True

        # Update Localized Meridian Hit-Halo Pool
        for h_i in range(max_halos):
            hg = halo_objs[h_i]
            if int(halo_active[fr, h_i]) == 1 and float(halo_strength[fr, h_i]) > 0.08:
                r_h = float(halo_radius[fr, h_i])
                hk_i = int(halo_k[fr, h_i]) % n_orbs
                c_h = mix3(orb_lin[hk_i], gold_hot_lin, min(1.0, 0.30 + 0.65 * u_bloom))
                hg.hide_render = False
                hg.location = Vector((0.0, -0.048, float(halo_z[fr, h_i])))
                hg.scale = Vector((r_h, 1.0, r_h))
                hg.color = (c_h[0], c_h[1], c_h[2], min(1.0, float(halo_strength[fr, h_i]) / 6.5))
            else:
                hg.hide_render = True

        t_f0 = time.time()
        sc.render.filepath = str(out_png)
        bpy.ops.render.render(write_still=True)
        dt_f = time.time() - t_f0
        rendered += 1
        if rendered <= 6 or rendered % 30 == 0 or idx_i == len(frames_to_render) - 1:
            avg = (time.time() - t_loop0) / max(1, rendered)
            print(
                f"[sync_2d/scene] f_{fr:04d}.png ({rendered}/{len(frames_to_render) - skipped}) "
                f"frame={dt_f:.2f}s avg={avg:.2f}s/f",
                flush=True,
            )

    print(
        f"[sync_2d/scene] Done: rendered={rendered}, skipped={skipped}, "
        f"total={time.time() - t_loop0:.1f}s",
        flush=True,
    )


if __name__ == "__main__":
    main()
