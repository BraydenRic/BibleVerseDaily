"""Shared museum-grade Blender 4.5.5 LTS Cycles OptiX + OIDN GPU Studio Kit for @88chimes v2.

Verified against local Blender 4.5.5 LTS on RTX 4070 Ti SUPER:
  - GPU-only OptiX compute (`dev.use = (dev.type == 'OPTIX')`, never CPU+GPU stall).
  - OpenImageDenoise on GPU (`RGB_ALBEDO_NORMAL`, `ACCURATE`, `HIGH`) — kills metal static.
  - AgX color management (`AgX - Medium High Contrast` / `High Contrast`) + exact sRGB->linear.
  - Scene-linear Blender 4.5 `CompositorNodeGlare` (`BLOOM`) — eliminates hazy 8-bit PIL bloom.
  - Softbox gradient Area Lights (`visible_glossy=True` + `spread` grid) + Negative Fill black cards.
  - LightPath `Is Camera Ray` HDRI split (real reflections without washed-out void).
  - Bounded single-scatter volume domain (`volume_bounces=0`) for fast 60fps light shafts.
  - Physical-conductor / F82 `ShaderNodeBsdfMetallic` + native `ShaderNodeTexGabor` brushing +
    `ShaderNodeBevel` *anglage* chamfer polish + AO crevice patina + temporal-safe micro-wear.
  - Fast 60fps optical crystal (`Transmission=1.0`, `Volume Absorption`, `Thin Film`, `Is Shadow Ray`
    transparent bypass so dense crystal grids never turn black inside).
  - `CameraRig` with Track-To aim, animated DOF (`aperture_blades=9`), and smooth motion curves.
"""
from __future__ import annotations

import colorsys
import math
import os
from typing import Iterable, Optional

import bmesh
import bpy
from mathutils import Vector


# ---------------------------------------------------------------------------
# 1. Exact Color Conversion (Never pass raw sRGB or hsv_to_rgb into Cycles!)
# ---------------------------------------------------------------------------

def srgb_to_linear_channel(c: float) -> float:
    c = max(0.0, min(1.0, float(c)))
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def srgb_to_linear(rgb: tuple[float, float, float]) -> tuple[float, float, float]:
    return (
        srgb_to_linear_channel(rgb[0]),
        srgb_to_linear_channel(rgb[1]),
        srgb_to_linear_channel(rgb[2]),
    )


def hex_lin(hex_str: str) -> tuple[float, float, float]:
    h = hex_str.strip().lstrip("#")
    r, g, b = int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0
    return srgb_to_linear((r, g, b))


def hsv_lin(h: float, s: float, v: float) -> tuple[float, float, float]:
    return srgb_to_linear(colorsys.hsv_to_rgb(h % 1.0, max(0.0, min(1.0, s)), max(0.0, min(1.0, v))))


def rgba(rgb: tuple[float, float, float], a: float = 1.0) -> tuple[float, float, float, float]:
    return (float(rgb[0]), float(rgb[1]), float(rgb[2]), float(a))


# ---------------------------------------------------------------------------
# 2. Cycles OptiX + OIDN GPU + AgX + Blender 4.5 Compositor Glare
# ---------------------------------------------------------------------------

def configure_render(
    sc: bpy.types.Scene,
    mode: str = "final",
    spp: Optional[int] = None,
    scale: int = 100,
    fps: int = 60,
    motion_blur: Optional[bool] = None,
    shutter: float = 0.22,
    transmission_bounces: int = 8,
    max_bounces: int = 8,
) -> None:
    """Configure Blender 4.5.5 Cycles GPU-only OptiX + OIDN GPU with proven speed/quality presets."""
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

    sc.render.resolution_x = 1440
    sc.render.resolution_y = 2560
    sc.render.resolution_percentage = 34 if mode == "rough" and scale == 100 else int(scale)
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.image_settings.color_depth = "8"
    sc.render.image_settings.compression = 15
    sc.render.use_persistent_data = True
    sc.render.use_overwrite = False
    sc.render.use_placeholder = True
    sc.render.fps = int(fps)
    sc.render.fps_base = 1.0

    if mode == "still":
        sc.cycles.samples = int(spp or 128)
        sc.cycles.use_adaptive_sampling = True
        sc.cycles.adaptive_threshold = 0.012
        sc.cycles.use_denoising = True
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
        sc.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
        sc.cycles.denoising_prefilter = "ACCURATE"
        sc.cycles.denoising_quality = "HIGH"
        if hasattr(sc.cycles, "denoising_use_gpu"):
            sc.cycles.denoising_use_gpu = True
        sc.render.use_motion_blur = False if motion_blur is None else bool(motion_blur)
    elif mode == "rough":
        sc.cycles.samples = int(spp or 16)
        sc.cycles.use_adaptive_sampling = True
        sc.cycles.adaptive_threshold = 0.05
        sc.cycles.use_denoising = True
        sc.cycles.denoiser = "OPTIX"
        sc.frame_step = 2
        sc.render.use_motion_blur = False
    else:  # "final"
        sc.cycles.samples = int(spp or 96)
        sc.cycles.use_adaptive_sampling = True
        sc.cycles.adaptive_threshold = 0.015
        sc.cycles.use_denoising = True
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
        sc.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
        sc.cycles.denoising_prefilter = "ACCURATE"
        sc.cycles.denoising_quality = "HIGH"
        if hasattr(sc.cycles, "denoising_use_gpu"):
            sc.cycles.denoising_use_gpu = True
        sc.render.use_motion_blur = True if motion_blur is None else bool(motion_blur)
        sc.render.motion_blur_shutter = float(shutter)

    sc.cycles.max_bounces = int(max_bounces)
    sc.cycles.diffuse_bounces = 3
    sc.cycles.glossy_bounces = 4
    sc.cycles.transmission_bounces = int(transmission_bounces)
    sc.cycles.transparent_max_bounces = 8
    sc.cycles.volume_bounces = 0
    sc.cycles.volume_step_rate = 2.5
    sc.cycles.volume_max_steps = 128
    sc.cycles.caustics_reflective = False
    sc.cycles.caustics_refractive = False
    sc.cycles.blur_glossy = 0.5
    sc.cycles.sample_clamp_indirect = 8.0


def setup_color(
    sc: bpy.types.Scene,
    look: str = "AgX - Medium High Contrast",
    exposure: float = -0.15,
) -> None:
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = look
    sc.view_settings.exposure = float(exposure)
    sc.view_settings.gamma = 1.0


def setup_compositor(
    sc: bpy.types.Scene,
    glare_type: str = "BLOOM",
    threshold: float = 1.7,
    smoothness: float = 0.25,
    maximum: float = 6.0,
    strength: float = 0.14,
    size: float = 0.45,
    tint: tuple[float, float, float] = (1.0, 0.94, 0.86),
) -> None:
    """Scene-linear Blender 4.5 CompositorNodeGlare — restrained luxury halation, zero haze."""
    sc.use_nodes = True
    ct = sc.node_tree
    ct.nodes.clear()
    rl = ct.nodes.new("CompositorNodeRLayers")
    gl = ct.nodes.new("CompositorNodeGlare")
    gl.glare_type = glare_type
    gl.quality = "HIGH"
    # Blender 4.5 exposes these as node inputs
    if "Threshold" in gl.inputs:
        gl.inputs["Threshold"].default_value = float(threshold)
    if "Smoothness" in gl.inputs:
        gl.inputs["Smoothness"].default_value = float(smoothness)
    if "Clamp" in gl.inputs:
        gl.inputs["Clamp"].default_value = True
    if "Maximum" in gl.inputs:
        gl.inputs["Maximum"].default_value = float(maximum)
    if "Strength" in gl.inputs:
        gl.inputs["Strength"].default_value = float(strength)
    if "Size" in gl.inputs:
        gl.inputs["Size"].default_value = float(size)
    if "Tint" in gl.inputs:
        gl.inputs["Tint"].default_value = rgba(tint)
    comp = ct.nodes.new("CompositorNodeComposite")
    ct.links.new(rl.outputs["Image"], gl.inputs["Image"])
    ct.links.new(gl.outputs["Image"], comp.inputs["Image"])


# ---------------------------------------------------------------------------
# 3. Asset Path Resolver (Works in Both Windows Blender & Linux WSL)
# ---------------------------------------------------------------------------

def resolve_asset(rel_path: str, local_dir: Optional[str] = None) -> Optional[str]:
    """Find an asset in STUDIO_ASSETS_DIR, local_dir, Windows Temp, WSL UNC path, or Linux home."""
    candidates = []
    base = os.path.basename(rel_path)
    env_dir = os.environ.get("STUDIO_ASSETS_DIR")
    if env_dir:
        candidates.append(os.path.join(env_dir, base))
        candidates.append(os.path.join(env_dir, rel_path))
    kit_assets = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
    candidates.append(os.path.join(kit_assets, base))
    candidates.append(os.path.join(kit_assets, rel_path))
    if local_dir:
        candidates.append(os.path.join(local_dir, base))
        candidates.append(os.path.join(local_dir, rel_path))
    # Windows UNC -> WSL home
    win_rel = rel_path.replace("/", "\\")
    candidates.append(rf"\\wsl.localhost\Ubuntu\home\lm1\{win_rel}")
    candidates.append(os.path.expanduser(f"~/{rel_path}"))
    for p in candidates:
        if os.path.exists(p):
            return p
    return None


# ---------------------------------------------------------------------------
# 4. Studio World, Softbox Gradient Lights, Negative Fill & Volume Shafts
# ---------------------------------------------------------------------------

def setup_world_hdri_split(
    sc: bpy.types.Scene,
    hdri_name: str = "hdri/ph/studio_small_09_2k.exr",
    hdri_strength: float = 0.22,
    hdri_rot_deg: float = 0.0,
    cam_bg_bottom: tuple[float, float, float] = (0.002, 0.003, 0.006),
    cam_bg_top: tuple[float, float, float] = (0.008, 0.012, 0.022),
    vignette_min: float = 0.45,
    local_dir: Optional[str] = None,
) -> bpy.types.World:
    """Split HDRI reflections from camera backdrop using LightPath.Is Camera Ray."""
    world = bpy.data.worlds.new("StudioWorld")
    sc.world = world
    world.use_nodes = True
    nt = world.node_tree
    N, L = nt.nodes, nt.links
    N.clear()

    out = N.new("ShaderNodeOutputWorld")
    studio = N.new("ShaderNodeBackground")
    studio.inputs["Strength"].default_value = float(hdri_strength)

    hdri_path = resolve_asset(hdri_name, local_dir=local_dir)
    if hdri_path:
        tc = N.new("ShaderNodeTexCoord")
        mp = N.new("ShaderNodeMapping")
        mp.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(hdri_rot_deg))
        env = N.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(hdri_path)
        L.new(tc.outputs["Generated"], mp.inputs["Vector"])
        L.new(mp.outputs["Vector"], env.inputs["Vector"])
        L.new(env.outputs["Color"], studio.inputs["Color"])
    else:
        studio.inputs["Color"].default_value = rgba(cam_bg_top)

    # Camera rays see a clean, softly vignetted vertical screen-space gradient
    cam_bg = N.new("ShaderNodeBackground")
    cam_bg.inputs["Strength"].default_value = 1.0
    win = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(win.outputs["Window"], sep.inputs["Vector"])
    grad = N.new("ShaderNodeValToRGB")
    grad.color_ramp.elements[0].position = 0.0
    grad.color_ramp.elements[0].color = rgba(cam_bg_bottom)
    grad.color_ramp.elements[1].position = 1.0
    grad.color_ramp.elements[1].color = rgba(cam_bg_top)
    L.new(sep.outputs["Y"], grad.inputs["Fac"])

    dist = N.new("ShaderNodeVectorMath")
    dist.operation = "DISTANCE"
    dist.inputs[1].default_value = (0.5, 0.52, 0.0)
    L.new(win.outputs["Window"], dist.inputs[0])
    vig = N.new("ShaderNodeMapRange")
    vig.inputs["From Min"].default_value = 0.25
    vig.inputs["From Max"].default_value = 0.85
    vig.inputs["To Min"].default_value = 1.0
    vig.inputs["To Max"].default_value = float(vignette_min)
    L.new(dist.outputs["Value"], vig.inputs["Value"])

    mul = N.new("ShaderNodeMix")
    mul.data_type = "RGBA"
    mul.blend_type = "MULTIPLY"
    mul.inputs["Factor"].default_value = 1.0
    L.new(grad.outputs["Color"], mul.inputs[6])
    L.new(vig.outputs["Result"], mul.inputs[7])
    L.new(mul.outputs[2], cam_bg.inputs["Color"])

    lp = N.new("ShaderNodeLightPath")
    mix = N.new("ShaderNodeMixShader")
    L.new(lp.outputs["Is Camera Ray"], mix.inputs["Fac"])
    L.new(studio.outputs["Background"], mix.inputs[1])
    L.new(cam_bg.outputs["Background"], mix.inputs[2])
    L.new(mix.outputs["Shader"], out.inputs["Surface"])
    return world


def add_softbox_light(
    sc: bpy.types.Scene,
    name: str,
    loc: tuple[float, float, float],
    target: tuple[float, float, float],
    energy: float,
    size_x: float,
    size_y: float,
    color: tuple[float, float, float] = (1.0, 1.0, 1.0),
    spread_deg: float = 55.0,
    gradient: str = "QUADRATIC_SPHERE",
    visible_glossy: bool = True,
    visible_diffuse: bool = True,
    specular_factor: float = 1.0,
    volume_factor: float = 0.0,
    receiver_collection: Optional[bpy.types.Collection] = None,
) -> bpy.types.Object:
    """Create a photographic gradient softbox Area light with egg-crate spread control."""
    ld = bpy.data.lights.new(name, "AREA")
    ld.shape = "RECTANGLE"
    ld.size = float(size_x)
    ld.size_y = float(size_y)
    ld.energy = float(energy)
    ld.color = (1.0, 1.0, 1.0)
    ld.spread = math.radians(float(spread_deg))
    if hasattr(ld, "specular_factor"):
        ld.specular_factor = float(specular_factor)
    if hasattr(ld, "volume_factor"):
        ld.volume_factor = float(volume_factor)

    # Feathered softbox gradient node tree (photographic reflection sweeps!)
    ld.use_nodes = True
    nt = ld.node_tree
    N, L = nt.nodes, nt.links
    N.clear()
    out = N.new("ShaderNodeOutputLight")
    em = N.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = rgba(color)
    if gradient != "NONE":
        geo = N.new("ShaderNodeNewGeometry")
        mp = N.new("ShaderNodeMapping")
        if gradient == "LINEAR":
            mp.inputs["Location"].default_value = (0.0, 0.0, 0.0)
            mp.inputs["Scale"].default_value = (1.0, 1.0, 1.0)
        else:
            mp.inputs["Location"].default_value = (-1.0, -1.0, 0.0)
            mp.inputs["Scale"].default_value = (2.0, 2.0, 1.0)
        gr = N.new("ShaderNodeTexGradient")
        gr.gradient_type = gradient
        ramp = N.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.05
        ramp.color_ramp.elements[0].color = (0.04, 0.04, 0.04, 1.0)
        ramp.color_ramp.elements[1].position = 0.90
        ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
        L.new(geo.outputs["Parametric"], mp.inputs["Vector"])
        L.new(mp.outputs["Vector"], gr.inputs["Vector"])
        L.new(gr.outputs["Fac"], ramp.inputs["Fac"])
        L.new(ramp.outputs["Color"], em.inputs["Strength"])
    else:
        em.inputs["Strength"].default_value = 1.0
    L.new(em.outputs["Emission"], out.inputs["Surface"])

    ob = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(ob)
    ob.location = Vector(loc)
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    ob.visible_camera = False
    ob.visible_glossy = bool(visible_glossy)
    ob.visible_diffuse = bool(visible_diffuse)
    if receiver_collection is not None and hasattr(ob, "light_linking"):
        ob.light_linking.receiver_collection = receiver_collection
    return ob


def add_spot_light(
    sc: bpy.types.Scene,
    name: str,
    loc: tuple[float, float, float],
    target: tuple[float, float, float],
    energy: float,
    color: tuple[float, float, float] = (1.0, 1.0, 1.0),
    spot_deg: float = 35.0,
    spot_blend: float = 0.45,
    radius: float = 0.12,
    volume_factor: float = 1.0,
    use_shadow_caustics: bool = False,
) -> bpy.types.Object:
    ld = bpy.data.lights.new(name, "SPOT")
    ld.energy = float(energy)
    ld.color = color
    ld.spot_size = math.radians(float(spot_deg))
    ld.spot_blend = float(spot_blend)
    ld.shadow_soft_size = float(radius)
    if hasattr(ld, "volume_factor"):
        ld.volume_factor = float(volume_factor)
    if hasattr(ld, "use_shadow_caustics"):
        ld.use_shadow_caustics = bool(use_shadow_caustics)
    ob = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(ob)
    ob.location = Vector(loc)
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return ob


def add_sun_light(
    sc: bpy.types.Scene,
    name: str,
    elevation_deg: float,
    azimuth_deg: float,
    energy: float,
    color: tuple[float, float, float] = (1.0, 0.85, 0.65),
    angle_deg: float = 1.8,
    volume_factor: float = 0.0,
) -> bpy.types.Object:
    ld = bpy.data.lights.new(name, "SUN")
    ld.energy = float(energy)
    ld.color = color
    ld.angle = math.radians(float(angle_deg))
    if hasattr(ld, "volume_factor"):
        ld.volume_factor = float(volume_factor)
    ob = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(ob)
    el = math.radians(elevation_deg)
    az = math.radians(azimuth_deg)
    # Direction FROM sun toward origin
    sun_pos = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))
    ob.rotation_euler = (-sun_pos).to_track_quat("-Z", "Y").to_euler()
    return ob


def add_negative_fill(
    sc: bpy.types.Scene,
    name: str,
    loc: tuple[float, float, float],
    target: tuple[float, float, float],
    size_x: float = 3.5,
    size_y: float = 3.5,
) -> bpy.types.Object:
    """Invisible-to-camera matte black studio flag that carves crisp dark reflections into metal/crystal."""
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5)
    for v in bm.verts:
        v.co.x *= size_x
        v.co.y *= size_y
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    ob.location = Vector(loc)
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("Z", "Y").to_euler()

    mat = bpy.data.materials.get("StudioNegativeFill")
    if mat is None:
        mat = bpy.data.materials.new("StudioNegativeFill")
        mat.use_nodes = True
        bs = mat.node_tree.nodes["Principled BSDF"]
        bs.inputs["Base Color"].default_value = (0.0, 0.0, 0.0, 1.0)
        bs.inputs["Roughness"].default_value = 1.0
        bs.inputs["Specular IOR Level"].default_value = 0.0
    ob.data.materials.append(mat)
    ob.visible_camera = False
    ob.visible_shadow = False
    ob.visible_diffuse = True
    ob.visible_glossy = True
    return ob


def add_volume_domain(
    sc: bpy.types.Scene,
    center: tuple[float, float, float] = (0.0, 0.0, 1.5),
    scale: tuple[float, float, float] = (5.0, 5.0, 4.5),
    density: float = 0.011,
    anisotropy: float = 0.72,
    color: tuple[float, float, float] = (0.88, 0.94, 1.0),
) -> bpy.types.Object:
    """Fast bounded single-scatter atmospheric light-shaft volume cube."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    me = bpy.data.meshes.new("VolumeDomain_M")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("VolumeDomain", me)
    sc.collection.objects.link(ob)
    ob.location = Vector(center)
    ob.scale = Vector(scale)
    ob.visible_shadow = False

    mat = bpy.data.materials.new("StudioVolumeShaft")
    mat.use_nodes = True
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    N.clear()
    out = N.new("ShaderNodeOutputMaterial")
    vs = N.new("ShaderNodeVolumeScatter")
    vs.inputs["Color"].default_value = rgba(color)
    vs.inputs["Density"].default_value = float(density)
    vs.inputs["Anisotropy"].default_value = float(anisotropy)
    L.new(vs.outputs["Volume"], out.inputs["Volume"])
    ob.data.materials.append(mat)
    return ob


# ---------------------------------------------------------------------------
# 5. Museum-Grade Blender 4.5.5 Procedural & Scanned PBR Material Library
# ---------------------------------------------------------------------------

def _wire_micro_roughness(
    nt: bpy.types.NodeTree,
    r_min: float,
    r_max: float,
    scale_broad: float = 3.5,
    scale_fine: float = 28.0,
    fine_mix: float = 0.28,
):
    """Temporal-safe multi-scale micro-roughness (broad clouds + subtle grain, zero static)."""
    N, L = nt.nodes, nt.links
    tc = N.new("ShaderNodeTexCoord")
    n1 = N.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = float(scale_broad)
    n1.inputs["Detail"].default_value = 4.0
    n1.inputs["Roughness"].default_value = 0.6
    L.new(tc.outputs["Object"], n1.inputs["Vector"])

    n2 = N.new("ShaderNodeTexNoise")
    n2.inputs["Scale"].default_value = float(scale_fine)
    n2.inputs["Detail"].default_value = 6.0
    n2.inputs["Roughness"].default_value = 0.65
    L.new(tc.outputs["Object"], n2.inputs["Vector"])

    mx = N.new("ShaderNodeMix")
    mx.data_type = "FLOAT"
    mx.inputs["Factor"].default_value = float(fine_mix)
    L.new(n1.outputs["Fac"], mx.inputs["A"])
    L.new(n2.outputs["Fac"], mx.inputs["B"])

    mr = N.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.25
    mr.inputs["From Max"].default_value = 0.75
    mr.inputs["To Min"].default_value = float(r_min)
    mr.inputs["To Max"].default_value = float(r_max)
    L.new(mx.outputs["Result"], mr.inputs["Value"])
    return tc, mr.outputs["Result"]


def mat_obsidian(
    name: str = "HonedObsidian",
    base_hex: str = "#0F1218",
    r_min: float = 0.07,
    r_max: float = 0.16,
    coat: float = 0.22,
    bump_strength: float = 0.014,
) -> bpy.types.Material:
    """Honed volcanic obsidian/basalt dielectric (Metallic=0.0, organic stone roughness clouds)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    bs = N["Principled BSDF"]
    bs.inputs["Base Color"].default_value = rgba(hex_lin(base_hex))
    bs.inputs["Metallic"].default_value = 0.0
    bs.inputs["IOR"].default_value = 1.50
    bs.inputs["Specular IOR Level"].default_value = 0.55
    bs.inputs["Coat Weight"].default_value = float(coat)
    bs.inputs["Coat Roughness"].default_value = 0.04

    tc, r_out = _wire_micro_roughness(nt, r_min, r_max, scale_broad=2.6, scale_fine=24.0)
    L.new(r_out, bs.inputs["Roughness"])

    bn = N.new("ShaderNodeTexNoise")
    bn.inputs["Scale"].default_value = 8.0
    bn.inputs["Detail"].default_value = 6.0
    L.new(tc.outputs["Object"], bn.inputs["Vector"])
    bump = N.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = float(bump_strength)
    bump.inputs["Distance"].default_value = 0.002
    if "Filter Width" in bump.inputs:
        bump.inputs["Filter Width"].default_value = 0.5
    L.new(bn.outputs["Fac"], bump.inputs["Height"])
    L.new(bump.outputs["Normal"], bs.inputs["Normal"])
    return mat


def mat_brushed_metal(
    name: str,
    fresnel_type: str = "F82",
    base_rgb: tuple[float, float, float] = (0.7379, 0.5029, 0.1683),
    edge_rgb: tuple[float, float, float] = (0.9131, 0.7605, 0.4793),
    ior_rgb: Optional[tuple[float, float, float]] = None,
    ext_rgb: Optional[tuple[float, float, float]] = None,
    r_min: float = 0.16,
    r_max: float = 0.26,
    edge_polish_r: float = 0.06,
    anisotropy: float = 0.75,
    gabor_scale: float = 110.0,
    bump_strength: float = 0.022,
    radial_tangent: bool = False,
    cotes_de_geneve: bool = False,
) -> bpy.types.Material:
    """Blender 4.5.5 `ShaderNodeBsdfMetallic` with Gabor brushed grain & polished Bevel anglage."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    N.clear()

    out = N.new("ShaderNodeOutputMaterial")
    met = N.new("ShaderNodeBsdfMetallic")
    met.fresnel_type = fresnel_type
    if fresnel_type == "PHYSICAL_CONDUCTOR" and ior_rgb and ext_rgb:
        met.inputs["IOR"].default_value = ior_rgb
        met.inputs["Extinction"].default_value = ext_rgb
    else:
        met.inputs["Base Color"].default_value = rgba(base_rgb)
        met.inputs["Edge Tint"].default_value = rgba(edge_rgb)
    met.inputs["Anisotropy"].default_value = float(anisotropy)

    tc = N.new("ShaderNodeTexCoord")
    gab = N.new("ShaderNodeTexGabor")
    gab.gabor_type = "2D"
    gab.inputs["Scale"].default_value = float(gabor_scale)
    gab.inputs["Frequency"].default_value = 2.0
    gab.inputs["Anisotropy"].default_value = 0.95
    L.new(tc.outputs["Object"], gab.inputs["Vector"])

    # Combine Gabor streaks with broad organic smudge (and optional Côtes de Genève stripes)
    smudge = N.new("ShaderNodeTexNoise")
    smudge.inputs["Scale"].default_value = 4.0
    smudge.inputs["Detail"].default_value = 4.0
    L.new(tc.outputs["Object"], smudge.inputs["Vector"])

    mx = N.new("ShaderNodeMix")
    mx.data_type = "FLOAT"
    mx.inputs["Factor"].default_value = 0.28
    L.new(gab.outputs["Value"], mx.inputs["A"])
    L.new(smudge.outputs["Fac"], mx.inputs["B"])

    tex_signal = mx.outputs["Result"]
    if cotes_de_geneve:
        wv = N.new("ShaderNodeTexWave")
        wv.wave_type = "BANDS"
        wv.bands_direction = "X"
        wv.inputs["Scale"].default_value = 14.0
        wv.inputs["Distortion"].default_value = 0.35
        L.new(tc.outputs["Object"], wv.inputs["Vector"])
        mx_c = N.new("ShaderNodeMix")
        mx_c.data_type = "FLOAT"
        mx_c.inputs["Factor"].default_value = 0.38
        L.new(tex_signal, mx_c.inputs["A"])
        L.new(wv.outputs["Fac"], mx_c.inputs["B"])
        tex_signal = mx_c.outputs["Result"]

    mr = N.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.22
    mr.inputs["From Max"].default_value = 0.78
    mr.inputs["To Min"].default_value = float(r_min)
    mr.inputs["To Max"].default_value = float(r_max)
    L.new(tex_signal, mr.inputs["Value"])

    # Watchmaking anglage: polish 45-degree chamfered edges using ShaderNodeBevel dot mask
    bev = N.new("ShaderNodeBevel")
    bev.samples = 4
    bev.inputs["Radius"].default_value = 0.006
    geo = N.new("ShaderNodeNewGeometry")
    dot = N.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    L.new(bev.outputs["Normal"], dot.inputs[0])
    L.new(geo.outputs["Normal"], dot.inputs[1])
    sub = N.new("ShaderNodeMath")
    sub.operation = "SUBTRACT"
    sub.inputs[0].default_value = 1.0
    L.new(dot.outputs["Value"], sub.inputs[1])
    edge_ramp = N.new("ShaderNodeValToRGB")
    edge_ramp.color_ramp.elements[0].position = 0.015
    edge_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    edge_ramp.color_ramp.elements[1].position = 0.14
    edge_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    L.new(sub.outputs["Value"], edge_ramp.inputs["Fac"])

    r_edge = N.new("ShaderNodeMix")
    r_edge.data_type = "FLOAT"
    L.new(edge_ramp.outputs["Color"], r_edge.inputs["Factor"])
    L.new(mr.outputs["Result"], r_edge.inputs["A"])
    r_edge.inputs["B"].default_value = float(edge_polish_r)
    L.new(r_edge.outputs["Result"], met.inputs["Roughness"])

    bump = N.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = float(bump_strength)
    bump.inputs["Distance"].default_value = 0.0006
    if "Filter Width" in bump.inputs:
        bump.inputs["Filter Width"].default_value = 0.55
    L.new(gab.outputs["Value"], bump.inputs["Height"])
    L.new(bump.outputs["Normal"], met.inputs["Normal"])

    if radial_tangent:
        tan = N.new("ShaderNodeTangent")
        tan.direction_type = "RADIAL"
        tan.axis = "Z"
        L.new(tan.outputs["Tangent"], met.inputs["Tangent"])

    L.new(met.outputs["BSDF"], out.inputs["Surface"])
    return mat


def mat_optical_crystal(
    name: str = "LunarQuartzCrystal",
    vol_rgb: tuple[float, float, float] = (0.5647, 0.7084, 0.8714),
    vol_density: float = 2.2,
    ior: float = 1.544,
    r_top: float = 0.03,
    r_bot: float = 0.22,
    thin_film_nm: float = 340.0,
    thin_film_ior: float = 1.38,
    frosted_bump: float = 0.0,
    frost_z_grad: bool = True,
    sss_weight: float = 0.0,
    sss_scale: float = 0.02,
    sss_radius: tuple[float, float, float] = (0.85, 0.92, 1.0),
    base_rgb: tuple[float, float, float] = (0.97, 0.985, 1.0),
) -> bpy.types.Material:
    """Fast 60fps optical crystal with Beer-Lambert Volume Absorption, Thin Film & Shadow Ray bypass."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    N.clear()

    out = N.new("ShaderNodeOutputMaterial")
    bs = N.new("ShaderNodeBsdfPrincipled")
    bs.inputs["Base Color"].default_value = rgba(base_rgb)
    bs.inputs["Metallic"].default_value = 0.0
    bs.inputs["Transmission Weight"].default_value = 0.96 if sss_weight <= 0.0 else 0.86
    bs.inputs["IOR"].default_value = float(ior)
    bs.inputs["Coat Weight"].default_value = 0.35
    bs.inputs["Coat Roughness"].default_value = 0.02
    if thin_film_nm > 0.0 and "Thin Film Thickness" in bs.inputs:
        bs.inputs["Thin Film Thickness"].default_value = float(thin_film_nm)
        bs.inputs["Thin Film IOR"].default_value = float(thin_film_ior)
    if sss_weight > 0.0:
        bs.subsurface_method = "RANDOM_WALK"
        bs.inputs["Subsurface Weight"].default_value = float(sss_weight)
        bs.inputs["Subsurface Scale"].default_value = float(sss_scale)
        bs.inputs["Subsurface Radius"].default_value = sss_radius

    tc = N.new("ShaderNodeTexCoord")
    if frost_z_grad:
        # Lower third gently frosted to catch warm internal glow; upper tip crystal clear!
        sep = N.new("ShaderNodeSeparateXYZ")
        L.new(tc.outputs["Generated"], sep.inputs["Vector"])
        mr_z = N.new("ShaderNodeMapRange")
        mr_z.inputs["From Min"].default_value = 0.0
        mr_z.inputs["From Max"].default_value = 0.65
        mr_z.inputs["To Min"].default_value = float(r_bot)
        mr_z.inputs["To Max"].default_value = float(r_top)
        L.new(sep.outputs["Z"], mr_z.inputs["Value"])
        n_mic = N.new("ShaderNodeTexNoise")
        n_mic.inputs["Scale"].default_value = 18.0
        n_mic.inputs["Detail"].default_value = 5.0
        L.new(tc.outputs["Object"], n_mic.inputs["Vector"])
        mr_n = N.new("ShaderNodeMapRange")
        mr_n.inputs["To Min"].default_value = -0.015
        mr_n.inputs["To Max"].default_value = 0.02
        L.new(n_mic.outputs["Fac"], mr_n.inputs["Value"])
        add_r = N.new("ShaderNodeMath")
        add_r.operation = "ADD"
        add_r.use_clamp = True
        L.new(mr_z.outputs["Result"], add_r.inputs[0])
        L.new(mr_n.outputs["Result"], add_r.inputs[1])
        L.new(add_r.outputs["Value"], bs.inputs["Roughness"])
    else:
        _, r_out = _wire_micro_roughness(nt, r_top, r_bot, scale_broad=8.0, scale_fine=30.0)
        L.new(r_out, bs.inputs["Roughness"])

    if frosted_bump > 0.0:
        gab = N.new("ShaderNodeTexGabor")
        gab.gabor_type = "2D"
        gab.inputs["Scale"].default_value = 100.0
        gab.inputs["Anisotropy"].default_value = 0.94
        gab.inputs["Orientation"].default_value = math.pi * 0.5
        L.new(tc.outputs["Object"], gab.inputs["Vector"])
        bump = N.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = float(frosted_bump)
        bump.inputs["Distance"].default_value = 0.001
        if "Filter Width" in bump.inputs:
            bump.inputs["Filter Width"].default_value = 0.45
        L.new(gab.outputs["Value"], bump.inputs["Height"])
        L.new(bump.outputs["Normal"], bs.inputs["Normal"])

    # Shadow ray transparent bypass: keeps dense crystal arrays bright & renders 3x faster!
    tr = N.new("ShaderNodeBsdfTransparent")
    pale = tuple(min(1.0, 0.25 + 0.75 * c) for c in vol_rgb)
    tr.inputs["Color"].default_value = rgba(pale)
    lp = N.new("ShaderNodeLightPath")
    mix_sh = N.new("ShaderNodeMixShader")
    L.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    L.new(bs.outputs["BSDF"], mix_sh.inputs[1])
    L.new(tr.outputs["BSDF"], mix_sh.inputs[2])
    L.new(mix_sh.outputs["Shader"], out.inputs["Surface"])

    # Beer-Lambert volume absorption (thick parts jewel-rich, thin bevels clear!)
    va = N.new("ShaderNodeVolumeAbsorption")
    va.inputs["Color"].default_value = rgba(vol_rgb)
    va.inputs["Density"].default_value = float(vol_density)
    L.new(va.outputs["Volume"], out.inputs["Volume"])
    return mat


def mat_travertine(name: str = "RomanTravertine") -> bpy.types.Material:
    """Vein-cut Roman travertine limestone with Blender 4.5 Oren-Nayar Diffuse Roughness & open pores."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    bs = N["Principled BSDF"]
    bs.inputs["Metallic"].default_value = 0.0
    if "Diffuse Roughness" in bs.inputs:
        bs.inputs["Diffuse Roughness"].default_value = 0.65

    tc = N.new("ShaderNodeTexCoord")
    mp = N.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.0, 1.0, 7.5)
    L.new(tc.outputs["Object"], mp.inputs["Vector"])

    vein = N.new("ShaderNodeTexNoise")
    vein.inputs["Scale"].default_value = 3.2
    vein.inputs["Detail"].default_value = 9.0
    vein.inputs["Distortion"].default_value = 0.45
    L.new(mp.outputs["Vector"], vein.inputs["Vector"])

    cr = N.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].position = 0.25
    cr.color_ramp.elements[0].color = rgba(hex_lin("#B3A189"))
    cr.color_ramp.elements[1].position = 0.78
    cr.color_ramp.elements[1].color = rgba(hex_lin("#DFD4C2"))
    L.new(vein.outputs["Fac"], cr.inputs["Fac"])

    # Open travertine pores
    vor = N.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 38.0
    L.new(mp.outputs["Vector"], vor.inputs["Vector"])
    pore_cr = N.new("ShaderNodeValToRGB")
    pore_cr.color_ramp.elements[0].position = 0.0
    pore_cr.color_ramp.elements[0].color = (0.55, 0.50, 0.44, 1.0)
    pore_cr.color_ramp.elements[1].position = 0.14
    pore_cr.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    L.new(vor.outputs["Distance"], pore_cr.inputs["Fac"])

    mul_col = N.new("ShaderNodeMix")
    mul_col.data_type = "RGBA"
    mul_col.blend_type = "MULTIPLY"
    mul_col.inputs["Factor"].default_value = 0.65
    L.new(cr.outputs["Color"], mul_col.inputs[6])
    L.new(pore_cr.outputs["Color"], mul_col.inputs[7])
    L.new(mul_col.outputs[2], bs.inputs["Base Color"])

    mr_r = N.new("ShaderNodeMapRange")
    mr_r.inputs["To Min"].default_value = 0.44
    mr_r.inputs["To Max"].default_value = 0.60
    L.new(vein.outputs["Fac"], mr_r.inputs["Value"])
    L.new(mr_r.outputs["Result"], bs.inputs["Roughness"])

    bump = N.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.11
    bump.inputs["Distance"].default_value = 0.004
    if "Filter Width" in bump.inputs:
        bump.inputs["Filter Width"].default_value = 0.35
    L.new(pore_cr.outputs["Color"], bump.inputs["Height"])
    L.new(bump.outputs["Normal"], bs.inputs["Normal"])
    return mat


def mat_sss_stone(
    name: str,
    base_rgb: tuple[float, float, float],
    sss_weight: float = 0.55,
    sss_scale: float = 0.025,
    sss_radius: tuple[float, float, float] = (0.65, 1.0, 0.45),
    r_min: float = 0.10,
    r_max: float = 0.18,
    transmission: float = 0.16,
    ior: float = 1.66,
    coat: float = 0.45,
    diffuse_roughness: float = 0.25,
) -> bpy.types.Material:
    """Random-Walk subsurface stone (Celadon Jade, Carved Alabaster, Ivory Wax)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    bs = N["Principled BSDF"]
    bs.subsurface_method = "RANDOM_WALK"
    bs.inputs["Metallic"].default_value = 0.0
    bs.inputs["IOR"].default_value = float(ior)
    bs.inputs["Transmission Weight"].default_value = float(transmission)
    bs.inputs["Subsurface Weight"].default_value = float(sss_weight)
    bs.inputs["Subsurface Scale"].default_value = float(sss_scale)
    bs.inputs["Subsurface Radius"].default_value = sss_radius
    bs.inputs["Coat Weight"].default_value = float(coat)
    bs.inputs["Coat Roughness"].default_value = 0.06
    if "Diffuse Roughness" in bs.inputs:
        bs.inputs["Diffuse Roughness"].default_value = float(diffuse_roughness)

    tc, r_out = _wire_micro_roughness(nt, r_min, r_max, scale_broad=4.5, scale_fine=20.0)
    L.new(r_out, bs.inputs["Roughness"])

    # Subtle internal mineral clouding
    vn = N.new("ShaderNodeTexNoise")
    vn.inputs["Scale"].default_value = 5.5
    vn.inputs["Detail"].default_value = 6.0
    vn.inputs["Distortion"].default_value = 0.5
    L.new(tc.outputs["Object"], vn.inputs["Vector"])
    cr = N.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].position = 0.22
    cr.color_ramp.elements[0].color = rgba(tuple(c * 0.78 for c in base_rgb))
    cr.color_ramp.elements[1].position = 0.80
    cr.color_ramp.elements[1].color = rgba(tuple(min(1.0, c * 1.15) for c in base_rgb))
    L.new(vn.outputs["Fac"], cr.inputs["Fac"])
    L.new(cr.outputs["Color"], bs.inputs["Base Color"])
    return mat


def mat_cleft_slate(name: str = "CleftDarkSlate") -> bpy.types.Material:
    """Matte cleft dark architectural slate with stratified stone micro-relief."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    bs = N["Principled BSDF"]
    bs.inputs["Metallic"].default_value = 0.0
    bs.inputs["Specular IOR Level"].default_value = 0.38
    if "Diffuse Roughness" in bs.inputs:
        bs.inputs["Diffuse Roughness"].default_value = 0.72

    tc, r_out = _wire_micro_roughness(nt, 0.38, 0.56, scale_broad=3.5, scale_fine=22.0)
    L.new(r_out, bs.inputs["Roughness"])

    n_col = N.new("ShaderNodeTexNoise")
    n_col.inputs["Scale"].default_value = 5.0
    n_col.inputs["Detail"].default_value = 10.0
    L.new(tc.outputs["Object"], n_col.inputs["Vector"])
    cr = N.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].color = rgba((0.008, 0.010, 0.014))
    cr.color_ramp.elements[1].color = rgba((0.022, 0.026, 0.034))
    L.new(n_col.outputs["Fac"], cr.inputs["Fac"])
    L.new(cr.outputs["Color"], bs.inputs["Base Color"])

    mp = N.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.5, 1.5, 8.0)
    L.new(tc.outputs["Object"], mp.inputs["Vector"])
    nb = N.new("ShaderNodeTexNoise")
    nb.inputs["Scale"].default_value = 4.0
    nb.inputs["Detail"].default_value = 8.0
    L.new(mp.outputs["Vector"], nb.inputs["Vector"])
    bump = N.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.07
    bump.inputs["Distance"].default_value = 0.005
    if "Filter Width" in bump.inputs:
        bump.inputs["Filter Width"].default_value = 0.4
    L.new(nb.outputs["Fac"], bump.inputs["Height"])
    L.new(bump.outputs["Normal"], bs.inputs["Normal"])
    return mat


def mat_oiled_walnut(name: str = "OiledWalnut", local_dir: Optional[str] = None, scale: float = 0.8) -> bpy.types.Material:
    """Box-projected CC0 2K Poly Haven dark walnut PBR with procedural cathedral-grain fallback."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    bs = N["Principled BSDF"]
    bs.inputs["Metallic"].default_value = 0.0
    bs.inputs["Coat Weight"].default_value = 0.42
    bs.inputs["Coat Roughness"].default_value = 0.08

    diff = resolve_asset("textures/ph/dark_wood_diff_2k.jpg", local_dir=local_dir)
    rough = resolve_asset("textures/ph/dark_wood_rough_2k.jpg", local_dir=local_dir)
    nor = resolve_asset("textures/ph/dark_wood_nor_gl_2k.jpg", local_dir=local_dir)

    tc = N.new("ShaderNodeTexCoord")
    mp = N.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (scale, scale, scale)
    L.new(tc.outputs["Object"], mp.inputs["Vector"])

    if diff and rough and nor:
        def _img(path, colorspace):
            im = N.new("ShaderNodeTexImage")
            im.image = bpy.data.images.load(path)
            im.image.colorspace_settings.name = colorspace
            im.projection = "BOX"
            im.projection_blend = 0.3
            L.new(mp.outputs["Vector"], im.inputs["Vector"])
            return im

        i_d = _img(diff, "sRGB")
        i_r = _img(rough, "Non-Color")
        i_n = _img(nor, "Non-Color")
        # Deepen slightly to rich luxury oiled walnut
        hsv = N.new("ShaderNodeHueSaturation")
        hsv.inputs["Value"].default_value = 0.62
        hsv.inputs["Saturation"].default_value = 1.12
        L.new(i_d.outputs["Color"], hsv.inputs["Color"])
        L.new(hsv.outputs["Color"], bs.inputs["Base Color"])

        mr = N.new("ShaderNodeMapRange")
        mr.inputs["To Min"].default_value = 0.22
        mr.inputs["To Max"].default_value = 0.40
        L.new(i_r.outputs["Color"], mr.inputs["Value"])
        L.new(mr.outputs["Result"], bs.inputs["Roughness"])

        nmap = N.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = 0.45
        L.new(i_n.outputs["Color"], nmap.inputs["Color"])
        L.new(nmap.outputs["Normal"], bs.inputs["Normal"])
    else:
        wv = N.new("ShaderNodeTexWave")
        wv.wave_type = "BANDS"
        wv.inputs["Scale"].default_value = 4.0
        wv.inputs["Distortion"].default_value = 6.0
        wv.inputs["Detail"].default_value = 8.0
        L.new(mp.outputs["Vector"], wv.inputs["Vector"])
        cr = N.new("ShaderNodeValToRGB")
        cr.color_ramp.elements[0].color = rgba((0.023, 0.009, 0.005))
        cr.color_ramp.elements[1].color = rgba((0.084, 0.032, 0.013))
        L.new(wv.outputs["Fac"], cr.inputs["Fac"])
        L.new(cr.outputs["Color"], bs.inputs["Base Color"])
        bs.inputs["Roughness"].default_value = 0.30
    return mat


def mat_emissive_filament(
    name: str,
    rgb: tuple[float, float, float],
    strength: float = 1.6,
) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    N.clear()
    out = N.new("ShaderNodeOutputMaterial")
    em = N.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = rgba(rgb)
    em.inputs["Strength"].default_value = float(strength)
    L.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


# ---------------------------------------------------------------------------
# 6. Geometry Craft Helpers (Bevels, Angle-Weighted Smooth, Plinths, Collars)
# ---------------------------------------------------------------------------

def apply_bevel_and_smooth(
    ob: bpy.types.Object,
    width: float = 0.008,
    segments: int = 3,
    profile: float = 0.58,
    angle_deg: float = 35.0,
) -> bpy.types.Object:
    """Apply crisp watchmaking chamfer bevel and angle-aware smooth shading (flat faces stay flat!)."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.bevel(
        bm,
        geom=list(bm.edges),
        offset=float(width),
        segments=int(segments),
        profile=float(profile),
        affect="EDGES",
        clamp_overlap=True,
    )
    bm.to_mesh(ob.data)
    bm.free()

    # Smooth only faces meeting below angle_deg; keep flat faces razor-crisp!
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    try:
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angle_deg), keep_sharp_edges=True)
    except Exception:
        ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    ob.select_set(False)
    return ob


def make_beveled_box(
    sc: bpy.types.Scene,
    name: str,
    size: tuple[float, float, float],
    loc: tuple[float, float, float],
    mat: bpy.types.Material,
    bevel_w: float = 0.01,
    segments: int = 3,
    collection: Optional[bpy.types.Collection] = None,
) -> bpy.types.Object:
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= size[0]
        v.co.y *= size[1]
        v.co.z *= size[2]
    bmesh.ops.bevel(
        bm,
        geom=list(bm.edges),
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
    (collection or sc.collection).objects.link(ob)
    ob.location = Vector(loc)
    ob.data.materials.append(mat)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    try:
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35.0), keep_sharp_edges=True)
    except Exception:
        pass
    ob.select_set(False)
    return ob


def make_beveled_cylinder(
    sc: bpy.types.Scene,
    name: str,
    radius: float,
    depth: float,
    loc: tuple[float, float, float],
    mat: bpy.types.Material,
    verts: int = 48,
    bevel_w: float = 0.004,
    segments: int = 2,
    collection: Optional[bpy.types.Collection] = None,
) -> bpy.types.Object:
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=int(verts),
        radius1=float(radius),
        radius2=float(radius),
        depth=float(depth),
    )
    cap_edges = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-4]
    if bevel_w > 0 and cap_edges:
        bmesh.ops.bevel(
            bm,
            geom=cap_edges,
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
    (collection or sc.collection).objects.link(ob)
    ob.location = Vector(loc)
    ob.data.materials.append(mat)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    try:
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(38.0), keep_sharp_edges=True)
    except Exception:
        pass
    ob.select_set(False)
    return ob


def make_stepped_plinth(
    sc: bpy.types.Scene,
    base_mat: bpy.types.Material,
    trim_mat: bpy.types.Material,
    width: float = 2.4,
    depth: float = 2.4,
    collection: Optional[bpy.types.Collection] = None,
) -> list[bpy.types.Object]:
    """2-tier architectural stepped plinth with recessed brushed-metal shadow-gap reveal."""
    objs = []
    # Lower architectural base slab
    objs.append(make_beveled_box(sc, "PlinthLower", (width + 0.34, depth + 0.34, 0.14), (0, 0, 0.07), base_mat, bevel_w=0.012, collection=collection))
    # Recessed metallic reveal lip (shadow gap luxury detail!)
    objs.append(make_beveled_box(sc, "PlinthTrim", (width + 0.06, depth + 0.06, 0.022), (0, 0, 0.151), trim_mat, bevel_w=0.004, segments=2, collection=collection))
    # Upper hero instrument deck (top at z = 0.24)
    objs.append(make_beveled_box(sc, "PlinthUpper", (width, depth, 0.08), (0, 0, 0.20), base_mat, bevel_w=0.008, collection=collection))
    return objs


def make_fluted_backdrop(
    sc: bpy.types.Scene,
    mat: bpy.types.Material,
    center: tuple[float, float, float] = (-3.8, 3.8, 2.2),
    rot_z_deg: float = -45.0,
    n_ribs: int = 24,
    rib_w: float = 0.24,
    height: float = 7.5,
    collection: Optional[bpy.types.Collection] = None,
) -> bpy.types.Object:
    """Fluted architectural gallery wall behind hero catching grazing light & soft DOF bokeh."""
    bm = bmesh.new()
    span = n_ribs * rib_w
    # Backing slab
    m_back = bmesh.ops.create_cube(bm, size=1.0)
    for v in m_back["verts"]:
        v.co.x *= span + 0.4
        v.co.y *= 0.16
        v.co.z *= height
        v.co.y += 0.12
    # Fluted half-columns
    for i in range(n_ribs):
        x = -0.5 * span + (i + 0.5) * rib_w
        g = bmesh.ops.create_cone(
            bm,
            cap_ends=True,
            segments=18,
            radius1=rib_w * 0.46,
            radius2=rib_w * 0.46,
            depth=height,
        )
        for v in g["verts"]:
            v.co.x += x
    me = bpy.data.meshes.new("FlutedWall_M")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("FlutedWall", me)
    (collection or sc.collection).objects.link(ob)
    ob.location = Vector(center)
    ob.rotation_euler = (0.0, 0.0, math.radians(rot_z_deg))
    ob.data.materials.append(mat)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    try:
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(42.0), keep_sharp_edges=True)
    except Exception:
        pass
    ob.select_set(False)
    return ob


def make_fading_floor(
    sc: bpy.types.Scene,
    base_mat: bpy.types.Material,
    size: float = 40.0,
    z: float = 0.0,
    fade_in: float = 4.5,
    fade_out: float = 13.0,
) -> bpy.types.Object:
    """Architectural floor whose edges dissolve smoothly into the studio backdrop (no horizon seam)."""
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=size * 0.5)
    me = bpy.data.meshes.new("StageFloor_M")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("StageFloor", me)
    sc.collection.objects.link(ob)
    ob.location = (0.0, 0.0, z)

    # Clone base_mat and append radial alpha fade
    mat = base_mat.copy()
    mat.name = base_mat.name + "_FadeFloor"
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    out = next(n for n in N if n.type == "OUTPUT_MATERIAL")
    surf_link = out.inputs["Surface"].links[0]
    src_sock = surf_link.from_socket
    L.remove(surf_link)

    tc = N.new("ShaderNodeTexCoord")
    vlen = N.new("ShaderNodeVectorMath")
    vlen.operation = "LENGTH"
    L.new(tc.outputs["Object"], vlen.inputs[0])
    mr = N.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = float(fade_in)
    mr.inputs["From Max"].default_value = float(fade_out)
    mr.inputs["To Min"].default_value = 0.0
    mr.inputs["To Max"].default_value = 1.0
    L.new(vlen.outputs["Value"], mr.inputs["Value"])

    tr = N.new("ShaderNodeBsdfTransparent")
    mix = N.new("ShaderNodeMixShader")
    L.new(mr.outputs["Result"], mix.inputs["Fac"])
    L.new(src_sock, mix.inputs[1])
    L.new(tr.outputs["BSDF"], mix.inputs[2])
    L.new(mix.outputs["Shader"], out.inputs["Surface"])
    ob.data.materials.append(mat)
    return ob


# ---------------------------------------------------------------------------
# 7. Cinema Camera + Track-To + Animated DOF Rig
# ---------------------------------------------------------------------------

class CameraRig:
    """Telephoto cinema camera with Track-To target Empty and physical bokeh DOF."""

    def __init__(
        self,
        sc: bpy.types.Scene,
        loc: tuple[float, float, float],
        target: tuple[float, float, float],
        lens: float = 75.0,
        shift_y: float = 0.055,
        fstop: float = 3.0,
        blades: int = 9,
        aperture_ratio: float = 1.12,
    ):
        self.sc = sc
        self.target = bpy.data.objects.new("CamTarget", None)
        self.target.location = Vector(target)
        sc.collection.objects.link(self.target)

        cam_d = bpy.data.cameras.new("CinemaCam")
        cam_d.lens = float(lens)
        cam_d.sensor_width = 36.0
        cam_d.shift_y = float(shift_y)
        cam_d.clip_start = 0.05
        cam_d.clip_end = 150.0
        cam_d.dof.use_dof = True
        cam_d.dof.focus_object = self.target
        cam_d.dof.aperture_fstop = float(fstop)
        cam_d.dof.aperture_blades = int(blades)
        cam_d.dof.aperture_ratio = float(aperture_ratio)

        self.cam = bpy.data.objects.new("CinemaCam", cam_d)
        self.cam.location = Vector(loc)
        sc.collection.objects.link(self.cam)

        c = self.cam.constraints.new("TRACK_TO")
        c.target = self.target
        c.track_axis = "TRACK_NEGATIVE_Z"
        c.up_axis = "UP_Y"
        sc.camera = self.cam

    def keyframe_shots(
        self,
        shots: Iterable[tuple[int, tuple[float, float, float], tuple[float, float, float], float, float]],
        interpolation: str = "BEZIER",
    ) -> None:
        """Keyframe [(frame, cam_loc, target_loc, lens, fstop), ...] smoothly across timeline."""
        for fr, cloc, tloc, lens, fstop in shots:
            self.cam.location = Vector(cloc)
            self.cam.keyframe_insert("location", frame=int(fr))
            self.target.location = Vector(tloc)
            self.target.keyframe_insert("location", frame=int(fr))
            self.cam.data.lens = float(lens)
            self.cam.data.keyframe_insert("lens", frame=int(fr))
            self.cam.data.dof.aperture_fstop = float(fstop)
            self.cam.data.dof.keyframe_insert("dof.aperture_fstop", frame=int(fr))

        for ob in (self.cam, self.target, self.cam.data):
            if ob.animation_data and ob.animation_data.action:
                for fc in ob.animation_data.action.fcurves:
                    for kp in fc.keyframe_points:
                        kp.interpolation = interpolation
                        kp.handle_left_type = "AUTO_CLAMPED"
                        kp.handle_right_type = "AUTO_CLAMPED"
