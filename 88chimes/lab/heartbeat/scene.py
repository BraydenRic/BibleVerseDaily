"""Blender 4.5 Cycles OptiX scene for heartbeat/ — 240-gem 3D Ruby-Gold Crystal Heart + Live 3D ECG Pulse Ribbon.

    blender -b --factory-startup -P scene.py -- <sim.npz> <out_dir> <scale%> <spp> <frames>
"""
import math
import os
import sys
import bpy
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:]
SIM_PATH, OUT_DIR, SCALE, SPP, FRAMES_ARG = argv[0], argv[1], int(argv[2]), int(argv[3]), argv[4]

d = np.load(SIM_PATH)
gem_pos = d["gem_pos"]        # (T, 240, 3)
gem_size = d["gem_size"]      # (240,)
gem_warm = d["gem_warm"]      # (T,)
heart_pulse = d["heart_pulse"]# (T,)
spark_pos = d["spark_pos"]    # (T, 3)
spark_vis = d["spark_vis"]    # (T,)
ecg_x = d["ecg_x"]            # (120,)
ecg_z = d["ecg_z"]            # (T, 120)
TOTAL, N_GEMS, _ = gem_pos.shape
N_ECG = len(ecg_x)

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
scene.view_settings.exposure = 0.25

world = bpy.data.worlds.new("HeartWorld")
scene.world = world
world.use_nodes = True
wn = world.node_tree.nodes
wl = world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg_cam = wn.new("ShaderNodeBackground")
w_bg_cam.inputs["Color"].default_value = (0.005, 0.002, 0.008, 1.0)
w_bg_cam.inputs["Strength"].default_value = 1.0
w_bg_env = wn.new("ShaderNodeBackground")
hdri_path = os.path.join(os.path.dirname(SIM_PATH), "studio_small_09_2k.exr")
if os.path.exists(hdri_path):
    tex = wn.new("ShaderNodeTexEnvironment")
    tex.image = bpy.data.images.load(hdri_path)
    wl.new(tex.outputs["Color"], w_bg_env.inputs["Color"])
    w_bg_env.inputs["Strength"].default_value = 0.28
else:
    w_bg_env.inputs["Color"].default_value = (0.12, 0.06, 0.12, 1.0)
    w_bg_env.inputs["Strength"].default_value = 0.35
lp = wn.new("ShaderNodeLightPath")
mix_w = wn.new("ShaderNodeMixShader")
wl.new(lp.outputs["Is Camera Ray"], mix_w.inputs["Fac"])
wl.new(w_bg_env.outputs["Background"], mix_w.inputs[1])
wl.new(w_bg_cam.outputs["Background"], mix_w.inputs[2])
wl.new(mix_w.outputs["Shader"], w_out.inputs["Surface"])

cam_data = bpy.data.cameras.new("Cam")
cam_data.lens = 50.0
cam_ob = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -11.0, 0.10)
cam_ob.rotation_euler = (math.radians(88.5), 0.0, 0.0)
scene.camera = cam_ob

for name, loc, rot, energy, col, sz in [
    ("RoseKey", (4.6, -5.2, 4.4),  (math.radians(52), 0.0, math.radians(38)), 580.0, (1.0, 0.56, 0.68), 4.2),
    ("GoldRim", (-4.8, 2.8, 3.6),  (math.radians(66), 0.0, math.radians(-124)), 440.0, (1.0, 0.80, 0.36), 4.6),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy
    ld.color = col
    ld.size = sz
    lo = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = rot
    lo.visible_glossy = False

# 1. Vectorized 240 Faceted Ruby-to-Rose-Gold Crystal Heart Jewels!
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
heart_mesh = bpy.data.meshes.new("HeartMesh")
heart_ob = bpy.data.objects.new("CrystalHeart", heart_mesh)
scene.collection.objects.link(heart_ob)

faces = []
for i in range(N_GEMS):
    o = i * 6
    for tri in OCT_F:
        faces.append((o + tri[0], o + tri[1], o + tri[2]))
heart_mesh.from_pydata(np.zeros((N_GEMS * 6, 3), dtype=np.float32).tolist(), [], faces)

mat_ht = bpy.data.materials.new("MatHeartGem")
mat_ht.use_nodes = True
ht_b = mat_ht.node_tree.nodes["Principled BSDF"]
ht_b.inputs["Base Color"].default_value = (1.0, 0.18, 0.42, 1.0)
ht_b.inputs["Metallic"].default_value = 0.55
ht_b.inputs["Roughness"].default_value = 0.08
ht_b.inputs["Transmission Weight"].default_value = 0.55
ht_b.inputs["Coat Weight"].default_value = 1.0
ht_b.inputs["Emission Color"].default_value = (1.0, 0.22, 0.44, 1.0)
ht_b.inputs["Emission Strength"].default_value = 1.8
heart_ob.data.materials.append(mat_ht)

# 2. Live 3D Glowing ECG Pulse Ribbon (119 ribbon quad segments sweeping cleanly below the heart!)
ecg_mesh = bpy.data.meshes.new("EcgMesh")
ecg_ob = bpy.data.objects.new("EcgRibbon", ecg_mesh)
scene.collection.objects.link(ecg_ob)
e_faces = []
for k in range(N_ECG - 1):
    v00, v01 = k * 2, k * 2 + 1
    v10, v11 = (k + 1) * 2, (k + 1) * 2 + 1
    e_faces.append((v00, v01, v11, v10))
ecg_mesh.from_pydata(np.zeros((N_ECG * 2, 3), dtype=np.float32).tolist(), [], e_faces)

mat_ecg = bpy.data.materials.new("MatEcg")
mat_ecg.use_nodes = True
ecg_b = mat_ecg.node_tree.nodes["Principled BSDF"]
ecg_b.inputs["Emission Color"].default_value = (1.0, 0.42, 0.62, 1.0)
ecg_b.inputs["Emission Strength"].default_value = 5.5
ecg_ob.data.materials.append(mat_ecg)

# Live glowing bead right at leading right tip of the ECG ribbon!
bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=0.068, location=(0.0, 0.0, 0.0))
tip_ob = bpy.context.active_object
bpy.ops.object.shade_smooth()
mat_tip = bpy.data.materials.new("MatTip")
mat_tip.use_nodes = True
mat_tip.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (1.0, 0.90, 0.68, 1.0)
mat_tip.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 10.0
tip_ob.data.materials.append(mat_tip)

# 3. Companion Molten-Gold Spark Orb!
bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=0.175, location=(0.0, 0.0, 0.0))
spk_ob = bpy.context.active_object
bpy.ops.object.shade_smooth()
mat_spk = bpy.data.materials.new("MatSpark")
mat_spk.use_nodes = True
spk_b = mat_spk.node_tree.nodes["Principled BSDF"]
spk_b.inputs["Emission Color"].default_value = (1.0, 0.84, 0.36, 1.0)
spk_b.inputs["Emission Strength"].default_value = 11.0
spk_ob.data.materials.append(mat_spk)

os.makedirs(OUT_DIR, exist_ok=True)


def update_frame(f):
    P = gem_pos[f]
    w = float(gem_warm[f])
    hp = float(heart_pulse[f])

    verts = P[:, None, :] + OCT_V[None, :, :] * (gem_size * (0.95 + 0.14 * hp))[:, None, None]
    heart_mesh.vertices.foreach_set("co", verts.astype(np.float32).ravel())
    heart_mesh.update()

    # Heart shifts smoothly from deep velvety ruby-rose -> radiant sunlit rose-gold on companion arrival!
    ec = (1.0, 0.16 + 0.42 * w, 0.42 - 0.10 * w, 1.0)
    ht_b.inputs["Base Color"].default_value = ec
    ht_b.inputs["Emission Color"].default_value = ec
    ht_b.inputs["Emission Strength"].default_value = 0.78 + 1.05 * hp + 0.55 * w

    # Update live 3D ECG ribbon vertices
    ez = ecg_z[f]
    v_e = np.zeros((N_ECG, 2, 3), dtype=np.float32)
    v_e[:, 0, 0] = ecg_x
    v_e[:, 0, 1] = -0.25
    v_e[:, 0, 2] = ez - 0.026
    v_e[:, 1, 0] = ecg_x
    v_e[:, 1, 1] = -0.25
    v_e[:, 1, 2] = ez + 0.026
    ecg_mesh.vertices.foreach_set("co", v_e.reshape(-1, 3).ravel())
    ecg_mesh.update()
    ecg_b.inputs["Emission Color"].default_value = (1.0, 0.34 + 0.48 * w, 0.56 - 0.24 * w, 1.0)
    ecg_b.inputs["Emission Strength"].default_value = 4.2 + 3.2 * hp
    tip_ob.location = (float(ecg_x[-1]), -0.28, float(ez[-1]))

    sv = float(spark_vis[f])
    if sv > 0.01:
        spk_ob.hide_render = False
        sp = spark_pos[f]
        spk_ob.location = (float(sp[0]), float(sp[1]), float(sp[2]))
        sc = 0.25 + 0.78 * sv
        spk_ob.scale = (sc, sc, sc)
        spk_b.inputs["Emission Strength"].default_value = 10.5 * sv
    else:
        spk_ob.hide_render = True


for f in FRAME_LIST:
    update_frame(f)
    scene.frame_set(f)
    scene.render.filepath = os.path.join(OUT_DIR, f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {f}", flush=True)
