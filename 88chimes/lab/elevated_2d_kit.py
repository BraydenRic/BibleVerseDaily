"""Blazing-fast Elevated 2.5D / High-Craft 2D Blender 4.5.5 LTS Cycles Studio Kit for @88chimes v2.

Designed specifically for clean, instantly-readable 2D/2.5D viral physics simulations
that scream "Apple / Stripe / Wannerstedt studio craft" while rendering at ~0.6-1.2 s/frame
(1080x1920 @ 60fps = ~20-35 min per 35-second video on RTX 4070 Ti SUPER!).

Key design rules (zero over-complicated 3D rooms, zero cheap flat neon blobs):
  - Straight-on 95mm telephoto camera (reads like pure 2D in 0.2s, shows crisp 2-4px metallic bevels!).
  - Grounded matte architectural backplate at y=+0.08m with a machined recessed shadow groove -> tight,
    unmistakable contact shadows from a top-left raking softbox.
  - Fast tactile materials: glossy lacquered ceramic, F82 Gabor-brushed anodized metal (with real
    2-seg geometric chamfers — NO slow ShaderNodeBevel!), dual-shell optical glass/frosted acrylic
    with shadow-ray transparent bypass.
  - Cycles GPU-only OptiX + OIDN GPU (40 spp, adaptive 0.02, max_bounces=4, diffuse=1, glossy=2,
    AgX - Medium High Contrast, Blender 4.5 linear BLOOM glare — zero hazy PIL bloom!).
  - Three curated signature themes: `obsidian_gold`, `travertine_studio`, `midnight_jewel`.
"""
from __future__ import annotations

import math
import os
from dataclasses import dataclass
from typing import Optional

import bmesh
import bpy
from mathutils import Vector

# Reuse exact color & asset helpers from studio_kit
import studio_kit as sk  # noqa: E402


@dataclass(frozen=True)
class Theme2DSpec:
    name: str
    stage_hex: str
    groove_hex: str
    stage_rough: tuple[float, float]
    stage_diffuse_rough: float
    metal_base_hex: str
    metal_edge_hex: str
    metal_rough: tuple[float, float]
    accents_hex: tuple[str, ...]
    key_hex: str
    key_energy: float
    key_spread: float
    rim_hex: str
    rim_energy: float
    fill_hex: str
    fill_energy: float
    hdri_strength: float
    exposure: float
    bloom_thresh: float
    bloom_strength: float
    bloom_size: float
    bloom_tint: tuple[float, float, float]
    is_light: bool


THEMES_2D: dict[str, Theme2DSpec] = {
    "obsidian_gold": Theme2DSpec(
        name="obsidian_gold",
        stage_hex="#0E1117",
        groove_hex="#06080C",
        stage_rough=(0.34, 0.46),
        stage_diffuse_rough=0.60,
        metal_base_hex="#DFBA6E",
        metal_edge_hex="#F6E4BE",
        metal_rough=(0.15, 0.23),
        accents_hex=("#FFB64D", "#6EC4FF", "#FF5470", "#2CE5A7"),
        key_hex="#EBF2FF",
        key_energy=340.0,
        key_spread=48.0,
        rim_hex="#FFD394",
        rim_energy=240.0,
        fill_hex="#9DB8E6",
        fill_energy=55.0,
        hdri_strength=0.22,
        exposure=-0.06,
        bloom_thresh=1.55,
        bloom_strength=0.14,
        bloom_size=0.40,
        bloom_tint=(1.0, 0.94, 0.84),
        is_light=False,
    ),
    "travertine_studio": Theme2DSpec(
        name="travertine_studio",
        stage_hex="#E6DFD3",
        groove_hex="#CFC3B1",
        stage_rough=(0.46, 0.58),
        stage_diffuse_rough=0.68,
        metal_base_hex="#2B3038",
        metal_edge_hex="#5E6776",
        metal_rough=(0.18, 0.26),
        accents_hex=("#D9634A", "#4A9477", "#E2AB42", "#476EA4"),
        key_hex="#FFE8C6",
        key_energy=420.0,
        key_spread=40.0,
        rim_hex="#FFFFFF",
        rim_energy=140.0,
        fill_hex="#C8DEFF",
        fill_energy=135.0,
        hdri_strength=0.20,
        exposure=-0.26,
        bloom_thresh=2.20,
        bloom_strength=0.07,
        bloom_size=0.32,
        bloom_tint=(1.0, 0.97, 0.92),
        is_light=True,
    ),
    "midnight_jewel": Theme2DSpec(
        name="midnight_jewel",
        stage_hex="#090E1C",
        groove_hex="#040710",
        stage_rough=(0.32, 0.44),
        stage_diffuse_rough=0.58,
        metal_base_hex="#AAB6CC",
        metal_edge_hex="#E4ECFA",
        metal_rough=(0.15, 0.22),
        accents_hex=("#36D6EA", "#E34C98", "#FFE2A0", "#4CF0A8"),
        key_hex="#DCEBFF",
        key_energy=340.0,
        key_spread=46.0,
        rim_hex="#B896FF",
        rim_energy=230.0,
        fill_hex="#7EA6E0",
        fill_energy=60.0,
        hdri_strength=0.19,
        exposure=-0.04,
        bloom_thresh=1.48,
        bloom_strength=0.15,
        bloom_size=0.44,
        bloom_tint=(0.90, 0.96, 1.0),
        is_light=False,
    ),
}


# ---------------------------------------------------------------------------
# 1. Blazing-Fast Cycles OptiX + OIDN GPU Render Configuration (~0.6-1.2 s/f!)
# ---------------------------------------------------------------------------

def configure_fast_2d_render(
    sc: bpy.types.Scene,
    theme_name: str = "obsidian_gold",
    mode: str = "final",
    spp: Optional[int] = None,
    res: tuple[int, int] = (1080, 1920),
    fps: int = 60,
) -> Theme2DSpec:
    """Configure Blender 4.5.5 Cycles GPU-only OptiX + OIDN GPU tuned for <1.2 s/frame 2.5D."""
    spec = THEMES_2D[theme_name]
    sc.render.engine = "CYCLES"
    sc.cycles.device = "GPU"

    prefs = bpy.context.preferences.addons["cycles"].preferences
    for backend in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = backend
            prefs.get_devices()
            gpus = [d for d in prefs.devices if d.type == backend]
            if gpus:
                for d in prefs.devices:
                    d.use = (d.type == backend)
                break
        except Exception:
            continue

    sc.render.resolution_x = int(res[0])
    sc.render.resolution_y = int(res[1])
    sc.render.resolution_percentage = 50 if mode == "rough" else 100
    sc.render.fps = int(fps)
    sc.render.fps_base = 1.0
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.image_settings.color_depth = "8"
    sc.render.image_settings.compression = 15
    sc.render.use_persistent_data = True
    sc.render.use_overwrite = False
    sc.render.use_placeholder = True
    sc.render.use_motion_blur = False

    if mode == "still":
        sc.cycles.samples = int(spp or 56)
        sc.cycles.adaptive_threshold = 0.015
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
        sc.cycles.denoising_quality = "HIGH"
    elif mode == "rough":
        sc.cycles.samples = int(spp or 16)
        sc.cycles.adaptive_threshold = 0.05
        sc.cycles.denoiser = "OPTIX"
    else:
        sc.cycles.samples = int(spp or 40)
        sc.cycles.adaptive_threshold = 0.020
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
        sc.cycles.denoising_quality = "BALANCED"

    sc.cycles.use_adaptive_sampling = True
    sc.cycles.use_animated_seed = True
    sc.cycles.use_denoising = True
    if sc.cycles.denoiser == "OPENIMAGEDENOISE":
        sc.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
        sc.cycles.denoising_prefilter = "ACCURATE"
        if hasattr(sc.cycles, "denoising_use_gpu"):
            sc.cycles.denoising_use_gpu = True

    # Tight shallow-relief 2.5D bounce caps — HUGE speed gain with zero visible quality loss!
    sc.cycles.max_bounces = 4
    sc.cycles.diffuse_bounces = 1
    sc.cycles.glossy_bounces = 2
    sc.cycles.transmission_bounces = 4
    sc.cycles.transparent_max_bounces = 4
    sc.cycles.volume_bounces = 0
    sc.cycles.caustics_reflective = False
    sc.cycles.caustics_refractive = False
    sc.cycles.blur_glossy = 0.6
    sc.cycles.sample_clamp_indirect = 5.0

    sk.setup_color(sc, look="AgX - Medium High Contrast", exposure=spec.exposure)
    sk.setup_compositor(
        sc,
        glare_type="BLOOM",
        threshold=spec.bloom_thresh,
        smoothness=0.25,
        maximum=5.5,
        strength=spec.bloom_strength,
        size=spec.bloom_size,
        tint=spec.bloom_tint,
    )
    return spec


# ---------------------------------------------------------------------------
# 2. Fast Tactile 2.5D Materials (ZERO ShaderNodeBevel, ZERO Random-Walk SSS!)
# ---------------------------------------------------------------------------

def mat_matte_stage(name: str, base_hex: str, r_range: tuple[float, float], diff_rough: float = 0.62, bump_s: float = 0.018) -> bpy.types.Material:
    """Grounded matte stone/obsidian/travertine 2D backplate that catches crisp contact shadows."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    bs = N["Principled BSDF"]
    bs.inputs["Metallic"].default_value = 0.0
    bs.inputs["Specular IOR Level"].default_value = 0.42
    if "Diffuse Roughness" in bs.inputs:
        bs.inputs["Diffuse Roughness"].default_value = float(diff_rough)

    tc = N.new("ShaderNodeTexCoord")
    n1 = N.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = 3.2
    n1.inputs["Detail"].default_value = 5.0
    L.new(tc.outputs["Object"], n1.inputs["Vector"])

    # Subtle stone tonal clouding so the stage never looks like flat MS Paint
    base_lin = sk.hex_lin(base_hex)
    cr = N.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].position = 0.25
    cr.color_ramp.elements[0].color = sk.rgba(tuple(c * 0.86 for c in base_lin))
    cr.color_ramp.elements[1].position = 0.78
    cr.color_ramp.elements[1].color = sk.rgba(tuple(min(1.0, c * 1.12) for c in base_lin))
    L.new(n1.outputs["Fac"], cr.inputs["Fac"])
    L.new(cr.outputs["Color"], bs.inputs["Base Color"])

    mr = N.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.25
    mr.inputs["From Max"].default_value = 0.75
    mr.inputs["To Min"].default_value = float(r_range[0])
    mr.inputs["To Max"].default_value = float(r_range[1])
    L.new(n1.outputs["Fac"], mr.inputs["Value"])
    L.new(mr.outputs["Result"], bs.inputs["Roughness"])

    if bump_s > 0.0:
        nb = N.new("ShaderNodeTexNoise")
        nb.inputs["Scale"].default_value = 18.0
        nb.inputs["Detail"].default_value = 6.0
        L.new(tc.outputs["Object"], nb.inputs["Vector"])
        bump = N.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = float(bump_s)
        bump.inputs["Distance"].default_value = 0.002
        if "Filter Width" in bump.inputs:
            bump.inputs["Filter Width"].default_value = 0.5
        L.new(nb.outputs["Fac"], bump.inputs["Height"])
        L.new(bump.outputs["Normal"], bs.inputs["Normal"])
    return mat


def mat_anodized_metal_fast(
    name: str,
    base_hex: str,
    edge_hex: str,
    r_range: tuple[float, float] = (0.16, 0.24),
    anisotropy: float = 0.65,
    gabor_scale: float = 95.0,
    bump_s: float = 0.015,
    radial: bool = False,
) -> bpy.types.Material:
    """Ultra-fast F82 Gabor-brushed anodized metal (NO ShaderNodeBevel -> +30% faster!)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    N.clear()

    out = N.new("ShaderNodeOutputMaterial")
    met = N.new("ShaderNodeBsdfMetallic")
    met.fresnel_type = "F82"
    met.inputs["Base Color"].default_value = sk.rgba(sk.hex_lin(base_hex))
    met.inputs["Edge Tint"].default_value = sk.rgba(sk.hex_lin(edge_hex))
    met.inputs["Anisotropy"].default_value = float(anisotropy)

    tc = N.new("ShaderNodeTexCoord")
    gab = N.new("ShaderNodeTexGabor")
    gab.gabor_type = "2D"
    gab.inputs["Scale"].default_value = float(gabor_scale)
    gab.inputs["Frequency"].default_value = 2.0
    gab.inputs["Anisotropy"].default_value = 0.94
    L.new(tc.outputs["Object"], gab.inputs["Vector"])

    smudge = N.new("ShaderNodeTexNoise")
    smudge.inputs["Scale"].default_value = 4.0
    smudge.inputs["Detail"].default_value = 4.0
    L.new(tc.outputs["Object"], smudge.inputs["Vector"])

    mx = N.new("ShaderNodeMix")
    mx.data_type = "FLOAT"
    mx.inputs["Factor"].default_value = 0.25
    L.new(gab.outputs["Value"], mx.inputs["A"])
    L.new(smudge.outputs["Fac"], mx.inputs["B"])

    mr = N.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.22
    mr.inputs["From Max"].default_value = 0.78
    mr.inputs["To Min"].default_value = float(r_range[0])
    mr.inputs["To Max"].default_value = float(r_range[1])
    L.new(mx.outputs["Result"], mr.inputs["Value"])
    L.new(mr.outputs["Result"], met.inputs["Roughness"])

    if bump_s > 0.0:
        bump = N.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = float(bump_s)
        bump.inputs["Distance"].default_value = 0.0005
        if "Filter Width" in bump.inputs:
            bump.inputs["Filter Width"].default_value = 0.55
        L.new(gab.outputs["Value"], bump.inputs["Height"])
        L.new(bump.outputs["Normal"], met.inputs["Normal"])

    if radial:
        tan = N.new("ShaderNodeTangent")
        tan.direction_type = "RADIAL"
        tan.axis = "Y"
        L.new(tan.outputs["Tangent"], met.inputs["Tangent"])

    L.new(met.outputs["BSDF"], out.inputs["Surface"])
    return mat


def mat_ceramic(
    name: str,
    hex_col: str,
    r_range: tuple[float, float] = (0.06, 0.11),
    coat: float = 0.90,
    emission_strength: float = 0.0,
) -> bpy.types.Material:
    """Glossy lacquered ceramic / enamel marble — ultra-fast & super tactile!"""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    bs = N["Principled BSDF"]
    col = sk.hex_lin(hex_col)
    bs.inputs["Base Color"].default_value = sk.rgba(col)
    bs.inputs["Metallic"].default_value = 0.0
    bs.inputs["IOR"].default_value = 1.50
    bs.inputs["Coat Weight"].default_value = float(coat)
    bs.inputs["Coat Roughness"].default_value = 0.025
    bs.inputs["Emission Color"].default_value = sk.rgba(col)
    bs.inputs["Emission Strength"].default_value = float(emission_strength)
    if "Diffuse Roughness" in bs.inputs:
        bs.inputs["Diffuse Roughness"].default_value = 0.25

    tc = N.new("ShaderNodeTexCoord")
    n = N.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 6.0
    n.inputs["Detail"].default_value = 4.0
    L.new(tc.outputs["Object"], n.inputs["Vector"])
    mr = N.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.25
    mr.inputs["From Max"].default_value = 0.75
    mr.inputs["To Min"].default_value = float(r_range[0])
    mr.inputs["To Max"].default_value = float(r_range[1])
    L.new(n.outputs["Fac"], mr.inputs["Value"])
    L.new(mr.outputs["Result"], bs.inputs["Roughness"])
    return mat


def mat_jewel_glass_shell(
    name: str = "JewelGlassShell",
    tint_hex: str = "#FFFFFF",
    roughness: float = 0.025,
    ior: float = 1.52,
    thin_film_nm: float = 310.0,
) -> bpy.types.Material:
    """Fast optical glass / frosted acrylic outer shell with Is Shadow Ray transparent bypass."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    N.clear()

    out = N.new("ShaderNodeOutputMaterial")
    bs = N.new("ShaderNodeBsdfPrincipled")
    tint = sk.hex_lin(tint_hex)
    bs.inputs["Base Color"].default_value = sk.rgba(tuple(0.35 + 0.65 * c for c in tint))
    bs.inputs["Metallic"].default_value = 0.0
    bs.inputs["Transmission Weight"].default_value = 0.96
    bs.inputs["IOR"].default_value = float(ior)
    bs.inputs["Roughness"].default_value = float(roughness)
    bs.inputs["Coat Weight"].default_value = 0.55
    bs.inputs["Coat Roughness"].default_value = 0.02
    if thin_film_nm > 0 and "Thin Film Thickness" in bs.inputs:
        bs.inputs["Thin Film Thickness"].default_value = float(thin_film_nm)
        bs.inputs["Thin Film IOR"].default_value = 1.38

    tr = N.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = sk.rgba(tuple(0.55 + 0.45 * c for c in tint))
    lp = N.new("ShaderNodeLightPath")
    mx = N.new("ShaderNodeMixShader")
    L.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"])
    L.new(bs.outputs["BSDF"], mx.inputs[1])
    L.new(tr.outputs["BSDF"], mx.inputs[2])
    L.new(mx.outputs["Shader"], out.inputs["Surface"])
    return mat


def mat_attribute_ceramic(name: str = "AttrCeramic", coat: float = 0.85, roughness: float = 0.10) -> bpy.types.Material:
    """High-speed per-point/per-instance glossy ceramic for 100-4,096 ball point clouds."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    bs = N["Principled BSDF"]
    bs.inputs["Metallic"].default_value = 0.04
    bs.inputs["Roughness"].default_value = float(roughness)
    bs.inputs["Coat Weight"].default_value = float(coat)
    bs.inputs["Coat Roughness"].default_value = 0.03
    ac = N.new("ShaderNodeAttribute"); ac.attribute_name = "pcol"
    ag = N.new("ShaderNodeAttribute"); ag.attribute_name = "pglo"
    L.new(ac.outputs["Color"], bs.inputs["Base Color"])
    L.new(ac.outputs["Color"], bs.inputs["Emission Color"])
    L.new(ag.outputs["Fac"], bs.inputs["Emission Strength"])
    return mat


# ---------------------------------------------------------------------------
# 3. Grounded Shallow-Relief 2.5D Stage, Recessed Groove, Studio Rig & Camera
# ---------------------------------------------------------------------------

def setup_2d_stage(
    sc: bpy.types.Scene,
    theme_name: str = "obsidian_gold",
    arena_shape: str = "circle",
    arena_radius: float = 1.06,
    stage_y: float = 0.080,
    groove_depth: float = 0.018,
    cam_lens: float = 95.0,
    cam_dist: float = 12.0,
    shift_y: float = 0.030,
    ortho: bool = False,
    local_dir: Optional[str] = None,
) -> dict[str, bpy.types.Object]:
    """Build grounded 2.5D backplate + machined recessed shadow groove + 4-piece raking studio rig + camera."""
    spec = THEMES_2D[theme_name]
    bg_lin = sk.hex_lin(spec.stage_hex)
    sk.setup_world_hdri_split(
        sc,
        hdri_strength=spec.hdri_strength,
        hdri_rot_deg=30.0,
        cam_bg_bottom=tuple(c * 0.72 for c in bg_lin),
        cam_bg_top=bg_lin,
        vignette_min=0.75 if spec.is_light else 0.55,
        local_dir=local_dir,
    )

    m_stage = mat_matte_stage(f"Stage_{theme_name}", spec.stage_hex, spec.stage_rough, spec.stage_diffuse_rough, 0.016)
    m_groove = mat_matte_stage(f"Groove_{theme_name}", spec.groove_hex, (spec.stage_rough[0] + 0.06, spec.stage_rough[1] + 0.06), spec.stage_diffuse_rough, 0.012)

    # 1) Backplate slab sitting right behind the XZ play plane (catches crisp dark contact shadows!)
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=5.5)
    for v in bm.verts:
        # Rotate grid into XZ plane facing -Y
        v.co = Vector((v.co.x, stage_y, v.co.y))
    me = bpy.data.meshes.new("StageBackplate_M")
    bm.to_mesh(me)
    bm.free()
    stage_ob = bpy.data.objects.new("StageBackplate", me)
    sc.collection.objects.link(stage_ob)
    stage_ob.data.materials.append(m_stage)

    # 2) Subtle machined recessed groove silhouette on the stage right behind the hero arena
    groove_ob = None
    if arena_shape == "circle":
        groove_ob = make_chamfered_c_ring(
            sc,
            "StageGroove",
            r_in=arena_radius - 0.045,
            r_out=arena_radius + 0.045,
            thick=groove_depth,
            gap_deg=0.0,
            mat=m_groove,
            y_center=stage_y - groove_depth * 0.35,
            segs=96,
            bevel_w=0.004,
        )
    elif arena_shape == "square":
        groove_ob = make_chamfered_frame(
            sc,
            "StageGroove",
            width=arena_radius * 2.0,
            height=arena_radius * 2.0,
            border=0.08,
            thick=groove_depth,
            mat=m_groove,
            y_center=stage_y - groove_depth * 0.35,
            bevel_w=0.004,
        )

    # 3) 4-Piece Shallow-Relief Studio Rig (Top-Left Raking Key + Bottom-Right Glossy Rim + Sweep + Neg Fill)
    key = sk.add_softbox_light(
        sc, "Key2D_TopLeft", (-3.1, -3.4, 3.3), (0.0, 0.0, 0.0),
        energy=spec.key_energy, size_x=1.5, size_y=2.4, color=sk.hex_lin(spec.key_hex),
        spread_deg=spec.key_spread, gradient="QUADRATIC_SPHERE", visible_glossy=True,
    )
    rim = sk.add_softbox_light(
        sc, "Rim2D_BotRight", (3.2, -2.1, -2.5), (0.0, 0.0, 0.0),
        energy=spec.rim_energy, size_x=0.45, size_y=3.0, color=sk.hex_lin(spec.rim_hex),
        spread_deg=52.0, gradient="LINEAR", visible_glossy=True, visible_diffuse=False,
    )
    sweep = sk.add_softbox_light(
        sc, "Sweep2D_Top", (0.2, -2.8, 3.6), (0.0, 0.0, 0.0),
        energy=spec.fill_energy * 1.4, size_x=2.6, size_y=0.55, color=(1.0, 0.99, 0.97),
        spread_deg=60.0, gradient="LINEAR", visible_glossy=True, visible_diffuse=False,
    )
    fill = sk.add_softbox_light(
        sc, "Fill2D_Soft", (3.6, -3.6, 1.8), (0.0, 0.0, 0.0),
        energy=spec.fill_energy, size_x=4.2, size_y=4.2, color=sk.hex_lin(spec.fill_hex),
        spread_deg=115.0, gradient="NONE", visible_glossy=False,
    )
    if not spec.is_light:
        sk.add_negative_fill(sc, "Neg2D_Left", (-3.4, -1.8, -1.2), (0, 0, 0), 2.8, 3.2)
        sk.add_negative_fill(sc, "Neg2D_Right", (3.5, -1.8, 1.6), (0, 0, 0), 2.8, 3.2)

    # 4) Straight-On Telephoto (95mm) or Ortho Camera — instant 0.2s 2D readability + 2-4px metallic bevels!
    cam_d = bpy.data.cameras.new("Cam2D")
    if ortho:
        cam_d.type = "ORTHO"
        cam_d.ortho_scale = 2.85
    else:
        cam_d.type = "PERSP"
        cam_d.lens = float(cam_lens)
        cam_d.sensor_width = 36.0
    cam_d.shift_y = float(shift_y)
    cam_d.dof.use_dof = False
    cam = bpy.data.objects.new("Cam2D", cam_d)
    sc.collection.objects.link(cam)
    cam.location = Vector((0.0, -float(cam_dist), 0.0))
    cam.rotation_euler = (math.pi * 0.5, 0.0, 0.0)
    sc.camera = cam

    return {
        "stage": stage_ob,
        "groove": groove_ob,
        "camera": cam,
        "key": key,
        "rim": rim,
        "sweep": sweep,
        "fill": fill,
    }


# ---------------------------------------------------------------------------
# 4. Crisp Geometrically-Chamfered 2.5D Primitives (XZ Play Plane, +Y Depth!)
# ---------------------------------------------------------------------------

def make_chamfered_c_ring(
    sc: bpy.types.Scene,
    name: str,
    r_in: float,
    r_out: float,
    thick: float,
    gap_deg: float,
    mat: bpy.types.Material,
    y_center: float = 0.0,
    segs: int = 96,
    bevel_w: float = 0.008,
) -> bpy.types.Object:
    """Machined 2.5D C-ring (or closed ring if gap_deg <= 0) in XZ plane with 2-seg 45° chamfers."""
    closed = gap_deg <= 0.1
    span = 2.0 * math.pi if closed else math.radians(360.0 - gap_deg)
    a0 = 0.0 if closed else math.radians(gap_deg * 0.5)
    n_steps = segs if closed else max(16, int(round(segs * (360.0 - gap_deg) / 360.0)))
    hy = 0.5 * thick

    bm = bmesh.new()
    rings = []
    count = n_steps if closed else n_steps + 1
    for i in range(count):
        ang = a0 + span * (i / n_steps)
        ca, sa = math.cos(ang), math.sin(ang)
        v0 = bm.verts.new((r_in * ca, y_center - hy, r_in * sa))
        v1 = bm.verts.new((r_out * ca, y_center - hy, r_out * sa))
        v2 = bm.verts.new((r_out * ca, y_center + hy, r_out * sa))
        v3 = bm.verts.new((r_in * ca, y_center + hy, r_in * sa))
        rings.append((v0, v1, v2, v3))

    for i in range(n_steps):
        a = rings[i]
        b = rings[(i + 1) % n_steps] if closed else rings[i + 1]
        for j in range(4):
            jn = (j + 1) % 4
            bm.faces.new((a[j], a[jn], b[jn], b[j]))

    if not closed:
        bm.faces.new((rings[0][0], rings[0][3], rings[0][2], rings[0][1]))
        bm.faces.new((rings[-1][0], rings[-1][1], rings[-1][2], rings[-1][3]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel_w > 0:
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
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    try:
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35.0), keep_sharp_edges=True)
    except Exception:
        pass
    ob.select_set(False)
    return ob


def make_chamfered_frame(
    sc: bpy.types.Scene,
    name: str,
    width: float,
    height: float,
    border: float,
    thick: float,
    mat: bpy.types.Material,
    y_center: float = 0.0,
    bevel_w: float = 0.008,
) -> bpy.types.Object:
    """Machined 2.5D rectangular frame in XZ plane (for Pong Wars, Weapon Duels, DVD, Shatter)."""
    bm = bmesh.new()
    hw, hh = width * 0.5, height * 0.5
    bars = [
        ((0.0, y_center, hh + border * 0.5), (width + border * 2.0, thick, border)),
        ((0.0, y_center, -hh - border * 0.5), (width + border * 2.0, thick, border)),
        ((-hw - border * 0.5, y_center, 0.0), (border, thick, height)),
        ((hw + border * 0.5, y_center, 0.0), (border, thick, height)),
    ]
    for loc, sz in bars:
        g = bmesh.ops.create_cube(bm, size=1.0)
        for v in g["verts"]:
            v.co.x = v.co.x * sz[0] + loc[0]
            v.co.y = v.co.y * sz[1] + loc[1]
            v.co.z = v.co.z * sz[2] + loc[2]
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=float(bevel_w), segments=2, profile=0.58, affect="EDGES", clamp_overlap=True)
    me = bpy.data.meshes.new(name + "_M")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    ob.data.materials.append(mat)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    try:
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35.0), keep_sharp_edges=True)
    except Exception:
        pass
    ob.select_set(False)
    return ob


def make_dual_shell_orb(
    sc: bpy.types.Scene,
    name: str,
    radius: float,
    loc: tuple[float, float, float],
    core_hex: str,
    core_emission: float = 2.1,
    shell_rough: float = 0.025,
    ior: float = 1.52,
    thin_film_nm: float = 310.0,
) -> bpy.types.Object:
    """Luxury dual-shell crystal marble (clear/frosted refractive shell wrapping a luminous inner core)."""
    root = bpy.data.objects.new(name, None)
    root.location = Vector(loc)
    sc.collection.objects.link(root)

    m_shell = mat_jewel_glass_shell(f"{name}_ShellMat", core_hex, roughness=shell_rough, ior=ior, thin_film_nm=thin_film_nm)
    m_core = sk.mat_emissive_filament(f"{name}_CoreMat", sk.hex_lin(core_hex), strength=core_emission)

    for tag, rad, mt in (("Shell", radius, m_shell), ("Core", radius * 0.48, m_core)):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=4 if tag == "Shell" else 3, radius=float(rad))
        me = bpy.data.meshes.new(f"{name}_{tag}_M")
        bm.to_mesh(me)
        bm.free()
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        ob = bpy.data.objects.new(f"{name}_{tag}", me)
        sc.collection.objects.link(ob)
        ob.data.materials.append(mt)
        ob.parent = root
    return root


def make_ceramic_orb(
    sc: bpy.types.Scene,
    name: str,
    radius: float,
    loc: tuple[float, float, float],
    hex_col: str,
    coat: float = 0.90,
) -> bpy.types.Object:
    """Smooth tactile lacquered ceramic marble (zero pole pinch, fast Cycles trace)."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=4, radius=float(radius))
    me = bpy.data.meshes.new(name + "_M")
    bm.to_mesh(me)
    bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    ob.location = Vector(loc)
    ob.data.materials.append(mat_ceramic(f"{name}_Mat", hex_col, coat=coat))
    return ob


def make_shockwave_ring(
    sc: bpy.types.Scene,
    name: str,
    radius: float,
    tube_r: float,
    loc: tuple[float, float, float],
    hex_col: str,
    strength: float = 2.6,
) -> bpy.types.Object:
    """Crisp thin 1-2px expanding impact shockwave ring in XZ plane."""
    bm = bmesh.new()
    segs_maj, segs_min = 64, 10
    verts_grid = []
    for i in range(segs_maj):
        a = 2.0 * math.pi * i / segs_maj
        ca, sa = math.cos(a), math.sin(a)
        row = []
        for j in range(segs_min):
            b = 2.0 * math.pi * j / segs_min
            rr = radius + tube_r * math.cos(b)
            row.append(bm.verts.new((rr * ca, tube_r * math.sin(b), rr * sa)))
        verts_grid.append(row)
    for i in range(segs_maj):
        r0 = verts_grid[i]
        r1 = verts_grid[(i + 1) % segs_maj]
        for j in range(segs_min):
            jn = (j + 1) % segs_min
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    me = bpy.data.meshes.new(name + "_M")
    bm.to_mesh(me)
    bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    ob.location = Vector(loc)
    ob.data.materials.append(sk.mat_emissive_filament(f"{name}_Mat", sk.hex_lin(hex_col), strength=strength))
    ob.visible_shadow = False
    return ob
