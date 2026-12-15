"""Blender 4.5 Cycles OptiX scene for jellyfish/ — bioluminescent 3D crystal jellyfish in deep space.

    blender -b --factory-startup -P scene.py -- <sim.npz> <out_dir> <scale%> <spp> <frames>

Uses ultra-fast vectorized Blender mesh geometry + vertex-color bioluminescence:
- 32 glowing curved radial crystal umbrella ribs + translucent refractive glass bell canopy
- Glowing radiant inner heart core pulsing in sync with each swim contraction
- 16 delicate trailing crystal bead tentacles (288 faceted diamond droplets)
- 80 drifting sapphire-gold abyssal stardust motes
"""
import math
import os
import sys
import bpy
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:]
SIM_PATH, OUT_DIR, SCALE, SPP, FRAMES_ARG = argv[0], argv[1], int(argv[2]), int(argv[3]), argv[4]

d = np.load(SIM_PATH)
bell_pos = d["bell_pos"]    # (T, 32, 12, 3)
bell_glow = d["bell_glow"]  # (T, 32, 12)
tent_pos = d["tent_pos"]    # (T, 16, 18, 3)
tent_glow = d["tent_glow"]  # (T, 16, 18)
dust_pos = d["dust_pos"]    # (T, 80, 3)
pulse_arr = d["pulse"]      # (T,)
z_bob = d["z_bob"]          # (T,)
TOTAL, N_RIBS, N_SEG, _ = bell_pos.shape
_, N_TENT, N_BEAD, _ = tent_pos.shape
N_DUST = dust_pos.shape[1]

# Parse frame list
if "," in FRAMES_ARG:
    FRAME_LIST = [int(x) for x in FRAMES_ARG.split(",") if x.strip()]
elif "-" in FRAMES_ARG:
    a, b = FRAMES_ARG.split("-")
    FRAME_LIST = list(range(int(a), int(b) + 1))
else:
    FRAME_LIST = [int(FRAMES_ARG)]

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "OPTIX"
prefs.get_devices()
for dev in prefs.devices:
    dev.use = dev.type in ("OPTIX", "CUDA")
scene.cycles.device = "GPU"
scene.cycles.samples = SPP
scene.cycles.use_denoising = True
scene.cycles.denoiser = "OPTIX"
scene.cycles.max_bounces = 6
scene.cycles.diffuse_bounces = 2
scene.cycles.glossy_bounces = 4
scene.cycles.transmission_bounces = 6
scene.cycles.transparent_max_bounces = 4

scene.render.resolution_x = 1440
scene.render.resolution_y = 2560
scene.render.resolution_percentage = SCALE
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Punchy"
scene.view_settings.exposure = 0.25

# Deep abyssal space world with subtle Studio HDRI reflection sheen
world = bpy.data.worlds.new("AbyssWorld")
scene.world = world
world.use_nodes = True
wn = world.node_tree.nodes
wl = world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg_cam = wn.new("ShaderNodeBackground")
w_bg_cam.inputs["Color"].default_value = (0.002, 0.005, 0.016, 1.0)
w_bg_cam.inputs["Strength"].default_value = 1.0
w_bg_env = wn.new("ShaderNodeBackground")
hdri_path = os.path.join(os.path.dirname(SIM_PATH), "studio_small_09_2k.exr")
if os.path.exists(hdri_path):
    tex = wn.new("ShaderNodeTexEnvironment")
    tex.image = bpy.data.images.load(hdri_path)
    wl.new(tex.outputs["Color"], w_bg_env.inputs["Color"])
    w_bg_env.inputs["Strength"].default_value = 0.28
else:
    w_bg_env.inputs["Color"].default_value = (0.04, 0.08, 0.18, 1.0)
    w_bg_env.inputs["Strength"].default_value = 0.40
lp = wn.new("ShaderNodeLightPath")
mix_w = wn.new("ShaderNodeMixShader")
wl.new(lp.outputs["Is Camera Ray"], mix_w.inputs["Fac"])
wl.new(w_bg_env.outputs["Background"], mix_w.inputs[1])
wl.new(w_bg_cam.outputs["Background"], mix_w.inputs[2])
wl.new(mix_w.outputs["Shader"], w_out.inputs["Surface"])

# Camera framed cleanly so jellyfish sits gracefully BELOW the top HUD!
cam_data = bpy.data.cameras.new("Cam")
cam_data.lens = 50.0
cam_ob = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -11.4, 0.48)
cam_ob.rotation_euler = (math.radians(88.0), 0.0, 0.0)
scene.camera = cam_ob

# Dramatic deep-sea rim lighting (cyan rim + amethyst rim + warm gold zenith highlight)
for name, loc, rot, energy, col, sz in [
    ("KeyCyan",   (3.8, -4.5, 4.2), (math.radians(52), 0.0, math.radians(38)), 420.0, (0.35, 0.85, 1.0), 3.6),
    ("RimViolet", (-4.2, 2.2, 2.5), (math.radians(68), 0.0, math.radians(-125)), 380.0, (0.68, 0.36, 1.0), 4.0),
    ("UnderGlow", (0.0, -2.0, -4.6), (math.radians(155), 0.0, 0.0), 160.0, (0.20, 0.92, 0.96), 4.2),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy
    ld.color = col
    ld.size = sz
    lo = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = rot


def make_emissive_crystal_mat(name, base_col, ior=1.46, rough=0.06, emit_scale=5.5, trans=0.72):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*base_col, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["IOR"].default_value = ior
    bsdf.inputs["Transmission Weight"].default_value = trans
    bsdf.inputs["Coat Weight"].default_value = 0.85
    bsdf.inputs["Coat Roughness"].default_value = 0.04
    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.attribute_name = "biolum"
    nt.links.new(attr.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = emit_scale
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m


# 1. Translucent iridescent crystal bell canopy mesh (N_RIBS x N_SEG quads + apex fan!)
canopy_mesh = bpy.data.meshes.new("BellCanopyMesh")
canopy_ob = bpy.data.objects.new("BellCanopy", canopy_mesh)
scene.collection.objects.link(canopy_ob)

# Build quad topology for bell canopy (vertex 0 = apex, vertices 1..N_RIBS*N_SEG = grid)
c_verts = [(0.0, 0.0, 1.5)] + [(0.0, 0.0, 0.0)] * (N_RIBS * N_SEG)
c_faces = []
for r in range(N_RIBS):
    rn = (r + 1) % N_RIBS
    # Apex triangle
    c_faces.append((0, 1 + r * N_SEG, 1 + rn * N_SEG))
    for s in range(N_SEG - 1):
        v00 = 1 + r * N_SEG + s
        v01 = 1 + r * N_SEG + (s + 1)
        v10 = 1 + rn * N_SEG + s
        v11 = 1 + rn * N_SEG + (s + 1)
        c_faces.append((v00, v01, v11, v10))
canopy_mesh.from_pydata(c_verts, [], c_faces)
for p in canopy_mesh.polygons:
    p.use_smooth = True
canopy_attr = canopy_mesh.color_attributes.new(name="biolum", type="FLOAT_COLOR", domain="POINT")

# Glassy translucent iridescent bell material (Fresnel rim glow!)
mat_canopy = bpy.data.materials.new("MatCanopy")
mat_canopy.use_nodes = True
nt = mat_canopy.node_tree
nt.nodes.clear()
out = nt.nodes.new("ShaderNodeOutputMaterial")
bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
bsdf.inputs["Base Color"].default_value = (0.42, 0.84, 1.0, 1.0)
bsdf.inputs["Roughness"].default_value = 0.04
bsdf.inputs["IOR"].default_value = 1.48
bsdf.inputs["Transmission Weight"].default_value = 0.92
bsdf.inputs["Coat Weight"].default_value = 1.0
bsdf.inputs["Coat Roughness"].default_value = 0.02
lw = nt.nodes.new("ShaderNodeLayerWeight")
lw.inputs["Blend"].default_value = 0.35
attr_c = nt.nodes.new("ShaderNodeAttribute")
attr_c.attribute_name = "biolum"
mul = nt.nodes.new("ShaderNodeVectorMath")
mul.operation = "SCALE"
nt.links.new(attr_c.outputs["Color"], mul.inputs[0])
nt.links.new(lw.outputs["Facing"], mul.inputs["Scale"])
nt.links.new(mul.outputs["Vector"], bsdf.inputs["Emission Color"])
bsdf.inputs["Emission Strength"].default_value = 2.4
nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
canopy_ob.data.materials.append(mat_canopy)

# 2. Vectorized faceted octahedral crystals for ALL bell rib jewels (384) + tentacle pearls (288) + stardust (80)!
OCT_V = np.array([
    [ 0.0,  0.0,  1.25],
    [ 0.0,  0.0, -1.25],
    [ 1.0,  0.0,  0.0],
    [-1.0,  0.0,  0.0],
    [ 0.0,  1.0,  0.0],
    [ 0.0, -1.0,  0.0],
], dtype=np.float32)
OCT_F = [
    (0, 2, 4), (0, 4, 3), (0, 3, 5), (0, 5, 2),
    (1, 4, 2), (1, 3, 4), (1, 5, 3), (1, 2, 5),
]
N_TOTAL_CRYSTALS = N_RIBS * N_SEG + N_TENT * N_BEAD + N_DUST

cryst_mesh = bpy.data.meshes.new("CrystalsMesh")
cryst_ob = bpy.data.objects.new("BiolumCrystals", cryst_mesh)
scene.collection.objects.link(cryst_ob)

init_v = np.zeros((N_TOTAL_CRYSTALS * 6, 3), dtype=np.float32)
cryst_faces = []
for idx in range(N_TOTAL_CRYSTALS):
    off = idx * 6
    for tri in OCT_F:
        cryst_faces.append((off + tri[0], off + tri[1], off + tri[2]))
cryst_mesh.from_pydata(init_v.tolist(), [], cryst_faces)
cryst_attr = cryst_mesh.color_attributes.new(name="biolum", type="FLOAT_COLOR", domain="POINT")
mat_cryst = make_emissive_crystal_mat("MatBiolumCrystals", (0.28, 0.78, 1.0), ior=1.62, rough=0.05, emit_scale=3.1, trans=0.55)
cryst_ob.data.materials.append(mat_cryst)

# 3. Inner radiant bioluminescent heart orb inside the glass bell dome!
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=0.28, location=(0.0, 0.0, 0.0))
core_ob = bpy.context.active_object
core_ob.name = "HeartCore"
bpy.ops.object.shade_smooth()
mat_core = bpy.data.materials.new("MatCore")
mat_core.use_nodes = True
nt_c = mat_core.node_tree
nt_c.nodes.clear()
o_c = nt_c.nodes.new("ShaderNodeOutputMaterial")
em_c = nt_c.nodes.new("ShaderNodeEmission")
em_c.inputs["Color"].default_value = (1.0, 0.62, 0.92, 1.0)
em_c.inputs["Strength"].default_value = 9.5
nt_c.links.new(em_c.outputs["Emission"], o_c.inputs["Surface"])
core_ob.data.materials.append(mat_core)

# Radii for every crystal instance
s_rib_arr = np.linspace(0.06, 1.0, N_SEG, dtype=np.float32)
s_bead_arr = np.linspace(0.0, 1.0, N_BEAD, dtype=np.float32)
radii_bell = np.broadcast_to((0.026 + 0.022 * np.sin(s_rib_arr * np.pi))[None, :], (N_RIBS, N_SEG)).reshape(-1)
radii_tent = np.broadcast_to((0.036 * (1.0 - 0.58 * s_bead_arr) + 0.012)[None, :], (N_TENT, N_BEAD)).reshape(-1)
radii_dust = np.full(N_DUST, 0.020, dtype=np.float32)
ALL_RADII = np.concatenate([radii_bell, radii_tent, radii_dust])  # (N_TOTAL_CRYSTALS,)

# Base jewel color gradients (cyan -> orchid -> liquid gold)
rib_s_flat = np.broadcast_to(s_rib_arr[None, :], (N_RIBS, N_SEG)).reshape(-1)
tent_s_flat = np.broadcast_to(s_bead_arr[None, :], (N_TENT, N_BEAD)).reshape(-1)
tent_is_inner = np.broadcast_to((np.arange(N_TENT) % 2 == 1)[:, None], (N_TENT, N_BEAD)).reshape(-1)

os.makedirs(OUT_DIR, exist_ok=True)


def update_frame(f):
    bp = bell_pos[f]   # (32, 12, 3)
    bg = bell_glow[f]  # (32, 12)
    tp = tent_pos[f]   # (16, 18, 3)
    tg = tent_glow[f]  # (16, 18)
    dp = dust_pos[f]   # (80, 3)
    p = float(pulse_arr[f])
    zb = float(z_bob[f])

    # Update canopy vertices
    apex = np.mean(bp[:, 0, :], axis=0)
    apex[2] += 0.04
    all_canopy_v = np.vstack([apex[None, :], bp.reshape(-1, 3)])
    canopy_mesh.vertices.foreach_set("co", all_canopy_v.astype(np.float32).ravel())
    canopy_mesh.update()

    # Canopy vertex glow colors (electric sapphire -> cyan -> orchid rim)
    c_cols = np.zeros((1 + N_RIBS * N_SEG, 4), dtype=np.float32)
    c_cols[0] = [0.65, 0.45, 1.0, 1.0]
    g_flat = bg.reshape(-1)
    c_cols[1:, 0] = (0.14 + 0.62 * (1.0 - rib_s_flat) + 0.24 * p) * g_flat
    c_cols[1:, 1] = (0.62 + 0.35 * rib_s_flat) * g_flat
    c_cols[1:, 2] = 1.0 * g_flat
    c_cols[1:, 3] = 1.0
    canopy_attr.data.foreach_set("color", c_cols.ravel())

    # Update all crystal centers -> 6 octahedral vertices each!
    centers = np.vstack([bp.reshape(-1, 3), tp.reshape(-1, 3), dp])  # (N_TOT, 3)
    # Pulse-scale bell crystals slightly
    r_now = ALL_RADII.copy()
    r_now[:N_RIBS * N_SEG] *= (0.85 + 0.35 * g_flat)
    tg_flat = tg.reshape(-1)
    r_now[N_RIBS * N_SEG:N_RIBS * N_SEG + N_TENT * N_BEAD] *= (0.80 + 0.48 * tg_flat)

    verts_3d = centers[:, None, :] + OCT_V[None, :, :] * r_now[:, None, None]
    cryst_mesh.vertices.foreach_set("co", verts_3d.astype(np.float32).ravel())
    cryst_mesh.update()

    # Per-crystal bioluminescence colors
    inst_col = np.zeros((N_TOTAL_CRYSTALS, 4), dtype=np.float32)
    # Bell ribs: cyan-sapphire crown -> sparkling turquoise/rose-gold rim
    n1 = N_RIBS * N_SEG
    inst_col[:n1, 0] = (0.18 + 0.72 * (rib_s_flat ** 1.8) * (0.4 + 0.6 * p)) * g_flat
    inst_col[:n1, 1] = (0.72 + 0.28 * rib_s_flat) * g_flat
    inst_col[:n1, 2] = (1.0 - 0.18 * rib_s_flat * p) * g_flat
    inst_col[:n1, 3] = 1.0

    # Tentacles: outer = electric cyan -> violet tips; inner oral arms = warm liquid gold -> rose!
    n2 = N_TENT * N_BEAD
    r_t = np.where(tent_is_inner, 1.0, 0.16 + 0.72 * tent_s_flat) * tg_flat
    g_t = np.where(tent_is_inner, 0.72 - 0.22 * tent_s_flat, 0.88 - 0.44 * tent_s_flat) * tg_flat
    b_t = np.where(tent_is_inner, 0.30 + 0.55 * tent_s_flat, 1.0) * tg_flat
    inst_col[n1:n1 + n2, 0] = r_t
    inst_col[n1:n1 + n2, 1] = g_t
    inst_col[n1:n1 + n2, 2] = b_t
    inst_col[n1:n1 + n2, 3] = 1.0

    # Stardust motes: alternating cyan & warm champagne gold twinkle
    tw = 0.45 + 0.55 * np.sin(2.0 * np.pi * f / TOTAL + np.arange(N_DUST) * 0.7)
    is_gold = (np.arange(N_DUST) % 3 == 0)
    inst_col[n1 + n2:, 0] = np.where(is_gold, 1.0, 0.35) * tw
    inst_col[n1 + n2:, 1] = np.where(is_gold, 0.82, 0.88) * tw
    inst_col[n1 + n2:, 2] = np.where(is_gold, 0.35, 1.0) * tw
    inst_col[n1 + n2:, 3] = 1.0

    # Broadcast each instance color to its 6 vertices
    v_cols = np.repeat(inst_col, 6, axis=0)
    cryst_attr.data.foreach_set("color", v_cols.ravel())

    # Heart core bob + pulse scale + orchid-gold warmth shift
    core_ob.location = (0.0, 0.0, zb + 0.34)
    sc = 0.84 + 0.28 * p
    core_ob.scale = (sc, sc, sc * 0.78)
    em_c.inputs["Color"].default_value = (
        0.58 + 0.36 * p,
        0.16 + 0.28 * p,
        1.0 - 0.15 * p,
        1.0,
    )
    em_c.inputs["Strength"].default_value = 2.8 + 3.0 * p


for f in FRAME_LIST:
    update_frame(f)
    scene.frame_set(f)
    scene.render.filepath = os.path.join(OUT_DIR, f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {f}", flush=True)
