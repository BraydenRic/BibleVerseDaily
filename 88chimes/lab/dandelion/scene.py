"""Blender 4.5 Cycles OptiX scene for dandelion/ — "1 wish · 400 glowing golden seeds".

    blender -b --factory-startup -P scene.py -- <sim.npz> <out_dir> <scale%> <spp> <frames>

Vectorized 3D luminous spun-gold crystal dandelion clock:
- Graceful emerald-gold stem & radiant amber core receptacle
- 400 glowing crystal pappus star-umbrellas + slender gossamer gold seed filaments (single fast vectorized mesh!)
- Soft moonlit twilight backdrop so every soaring golden seed sparkles with cinematic bloom!
"""
import math
import os
import sys
import bpy
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:]
SIM_PATH, OUT_DIR, SCALE, SPP, FRAMES_ARG = argv[0], argv[1], int(argv[2]), int(argv[3]), argv[4]

d = np.load(SIM_PATH)
tip_pos = d["tip_pos"]      # (T, 400, 3)
base_pos = d["base_pos"]    # (T, 400, 3)
glow_arr = d["glow"]        # (T, 400)
stem_sway = d["stem_sway"]  # (T,)
center = d["center"]        # (3,)
TOTAL, N_SEEDS, _ = tip_pos.shape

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
scene.cycles.max_bounces = 5
scene.cycles.diffuse_bounces = 2
scene.cycles.glossy_bounces = 4
scene.cycles.transmission_bounces = 4

scene.render.resolution_x = 1440
scene.render.resolution_y = 2560
scene.render.resolution_percentage = SCALE
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Punchy"
scene.view_settings.exposure = 0.28

# Deep velvety midnight-navy meadow twilight backdrop + studio specular HDRI
world = bpy.data.worlds.new("WishWorld")
scene.world = world
world.use_nodes = True
wn = world.node_tree.nodes
wl = world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg_cam = wn.new("ShaderNodeBackground")
w_bg_cam.inputs["Color"].default_value = (0.003, 0.006, 0.018, 1.0)
w_bg_cam.inputs["Strength"].default_value = 1.0
w_bg_env = wn.new("ShaderNodeBackground")
hdri_path = os.path.join(os.path.dirname(SIM_PATH), "studio_small_09_2k.exr")
if os.path.exists(hdri_path):
    tex = wn.new("ShaderNodeTexEnvironment")
    tex.image = bpy.data.images.load(hdri_path)
    wl.new(tex.outputs["Color"], w_bg_env.inputs["Color"])
    w_bg_env.inputs["Strength"].default_value = 0.42
else:
    w_bg_env.inputs["Color"].default_value = (0.10, 0.14, 0.24, 1.0)
    w_bg_env.inputs["Strength"].default_value = 0.5
lp = wn.new("ShaderNodeLightPath")
mix_w = wn.new("ShaderNodeMixShader")
wl.new(lp.outputs["Is Camera Ray"], mix_w.inputs["Fac"])
wl.new(w_bg_env.outputs["Background"], mix_w.inputs[1])
wl.new(w_bg_cam.outputs["Background"], mix_w.inputs[2])
wl.new(mix_w.outputs["Shader"], w_out.inputs["Surface"])

# Camera framing dandelion clock & soaring wish seeds cleanly BELOW the top HUD!
cam_data = bpy.data.cameras.new("Cam")
cam_data.lens = 50.0
cam_ob = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -12.0, 0.65)
cam_ob.rotation_euler = (math.radians(90.0), 0.0, 0.0)
scene.camera = cam_ob

# Warm golden hour rim light + cool moonlight fill
for name, loc, rot, energy, col, sz in [
    ("GoldKey",  (4.5, -4.8, 3.8),  (math.radians(55), 0.0, math.radians(38)), 560.0, (1.0, 0.84, 0.42), 4.0),
    ("MoonRim",  (-4.6, 3.0, 3.2),  (math.radians(68), 0.0, math.radians(-124)), 380.0, (0.38, 0.68, 1.0), 4.5),
    ("WarmLow",  (-1.0, -3.5, -4.2),(math.radians(145), 0.0, 0.0), 200.0, (1.0, 0.72, 0.30), 3.6),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy
    ld.color = col
    ld.size = sz
    lo = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = rot

# 1. Dandelion stem + glowing amber core receptacle (pivoted at bottom so it sways gently!)
stem_pivot = bpy.data.objects.new("StemPivot", None)
scene.collection.objects.link(stem_pivot)
stem_pivot.location = (float(center[0]), float(center[1]), -3.65)

stem_h = float(center[2] - (-3.65))
bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.052, depth=stem_h, location=(0.0, 0.0, 0.0))
stem_ob = bpy.context.active_object
stem_ob.name = "DandelionStem"
stem_ob.parent = stem_pivot
stem_ob.location = (0.0, 0.0, 0.5 * stem_h)
bpy.ops.object.shade_smooth()
mat_stem = bpy.data.materials.new("MatStem")
mat_stem.use_nodes = True
sb = mat_stem.node_tree.nodes["Principled BSDF"]
sb.inputs["Base Color"].default_value = (0.14, 0.48, 0.28, 1.0)
sb.inputs["Metallic"].default_value = 0.72
sb.inputs["Roughness"].default_value = 0.24
sb.inputs["Coat Weight"].default_value = 0.8
stem_ob.data.materials.append(mat_stem)

# Glowing brushed-gold core receptacle at top of stem
bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=0.25, location=(0.0, 0.0, 0.0))
core_ob = bpy.context.active_object
core_ob.name = "DandelionCore"
core_ob.parent = stem_pivot
core_ob.location = (0.0, 0.0, stem_h)
bpy.ops.object.shade_smooth()
mat_core = bpy.data.materials.new("MatCore")
mat_core.use_nodes = True
cb = mat_core.node_tree.nodes["Principled BSDF"]
cb.inputs["Base Color"].default_value = (1.0, 0.78, 0.28, 1.0)
cb.inputs["Metallic"].default_value = 0.90
cb.inputs["Roughness"].default_value = 0.16
cb.inputs["Emission Color"].default_value = (1.0, 0.76, 0.26, 1.0)
cb.inputs["Emission Strength"].default_value = 2.8
core_ob.data.materials.append(mat_core)

# 2. Vectorized mesh for ALL 400 glowing crystal dandelion seeds (each seed = gossamer stem prism + 6-vert crystal star umbrella = 10 verts!)
# Per seed:
#   0..5 = octahedral diamond pappus umbrella crown at tip_pos
#   6..8 = 3-sided tapered gold filament base triangle around base_pos
#   9    = apex connector just below tip_pos
SEED_F = [
    # Octahedral star crown (0=top, 1=bot, 2..5=equator)
    (0, 2, 4), (0, 4, 3), (0, 3, 5), (0, 5, 2),
    (1, 4, 2), (1, 3, 4), (1, 5, 3), (1, 2, 5),
    # Slender gossamer filament needle connecting base (6,7,8) to tip neck (1)
    (6, 7, 1), (7, 8, 1), (8, 6, 1), (6, 8, 7),
]

seeds_mesh = bpy.data.meshes.new("SeedsMesh")
seeds_ob = bpy.data.objects.new("GoldenSeeds", seeds_mesh)
scene.collection.objects.link(seeds_ob)

init_v = np.zeros((N_SEEDS * 9, 3), dtype=np.float32)
s_faces = []
for i in range(N_SEEDS):
    off = i * 9
    for tri in SEED_F:
        s_faces.append((off + tri[0], off + tri[1], off + tri[2]))
seeds_mesh.from_pydata(init_v.tolist(), [], s_faces)

col_attr = seeds_mesh.color_attributes.new(name="seed_col", type="FLOAT_COLOR", domain="POINT")

mat_seed = bpy.data.materials.new("MatGoldenSeed")
mat_seed.use_nodes = True
nt = mat_seed.node_tree
nt.nodes.clear()
o_s = nt.nodes.new("ShaderNodeOutputMaterial")
bsdf_s = nt.nodes.new("ShaderNodeBsdfPrincipled")
bsdf_s.inputs["Base Color"].default_value = (1.0, 0.92, 0.72, 1.0)
bsdf_s.inputs["Metallic"].default_value = 0.65
bsdf_s.inputs["Roughness"].default_value = 0.12
bsdf_s.inputs["Transmission Weight"].default_value = 0.45
bsdf_s.inputs["Coat Weight"].default_value = 1.0
a_sc = nt.nodes.new("ShaderNodeAttribute")
a_sc.attribute_name = "seed_col"
nt.links.new(a_sc.outputs["Color"], bsdf_s.inputs["Emission Color"])
bsdf_s.inputs["Emission Strength"].default_value = 3.1
nt.links.new(bsdf_s.outputs["BSDF"], o_s.inputs["Surface"])
seeds_ob.data.materials.append(mat_seed)

# Precompute 3-fold base ring offsets
ANG3 = np.array([0.0, 2.0 * np.pi / 3.0, 4.0 * np.pi / 3.0], dtype=np.float32)
COS3 = np.cos(ANG3)
SIN3 = np.sin(ANG3)

os.makedirs(OUT_DIR, exist_ok=True)


def update_frame(f):
    sw = float(stem_sway[f])
    stem_pivot.rotation_euler = (0.0, sw * 0.42, 0.0)

    T_p = tip_pos[f]   # (400, 3)
    B_p = base_pos[f]  # (400, 3)
    G = glow_arr[f]    # (400,)

    # Axis vector from base -> tip
    ax = T_p - B_p
    ax_len = np.linalg.norm(ax, axis=1, keepdims=True) + 1e-6
    U = ax / ax_len

    ref = np.zeros_like(U)
    ref[:, 2] = 1.0
    near_z = np.abs(U[:, 2]) > 0.94
    ref[near_z] = [1.0, 0.0, 0.0]
    R1 = np.cross(U, ref)
    R1 /= (np.linalg.norm(R1, axis=1, keepdims=True) + 1e-6)
    R2 = np.cross(U, R1)

    # Crown star umbrella geometry (wider flat star-disc + delicate point!)
    r_crown = (0.068 * (0.85 + 0.30 * G))[:, None]
    h_crown = (0.036 * (0.85 + 0.25 * G))[:, None]
    r_fil = 0.0085

    v0 = T_p + U * h_crown
    v1 = T_p - U * h_crown
    v2 = T_p + R1 * r_crown
    v3 = T_p - R1 * r_crown
    v4 = T_p + R2 * r_crown
    v5 = T_p - R2 * r_crown

    # Slender filament base triangle at B_p
    v6 = B_p + (R1 * COS3[0] + R2 * SIN3[0]) * r_fil
    v7 = B_p + (R1 * COS3[1] + R2 * SIN3[1]) * r_fil
    v8 = B_p + (R1 * COS3[2] + R2 * SIN3[2]) * r_fil

    verts = np.stack([v0, v1, v2, v3, v4, v5, v6, v7, v8], axis=1)  # (400, 9, 3)
    seeds_mesh.vertices.foreach_set("co", verts.astype(np.float32).ravel())
    seeds_mesh.update()

    # Rich warm honey-gold crown glowing cleanly without white burnout!
    v_col = np.zeros((N_SEEDS, 9, 4), dtype=np.float32)
    v_col[:, :6, 0] = 1.0 * G[:, None]
    v_col[:, :6, 1] = (0.68 + 0.12 * np.minimum(1.0, G))[:, None] * G[:, None]
    v_col[:, :6, 2] = (0.14 + 0.14 * np.minimum(1.0, G))[:, None] * G[:, None]
    v_col[:, :6, 3] = 1.0

    v_col[:, 6:, 0] = 0.85 * G[:, None] * 0.45
    v_col[:, 6:, 1] = 0.62 * G[:, None] * 0.45
    v_col[:, 6:, 2] = 0.22 * G[:, None] * 0.45
    v_col[:, 6:, 3] = 1.0

    col_attr.data.foreach_set("color", v_col.ravel())


for f in FRAME_LIST:
    update_frame(f)
    scene.frame_set(f)
    scene.render.filepath = os.path.join(OUT_DIR, f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {f}", flush=True)
