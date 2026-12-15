"""Blender 4.5 Cycles OptiX scene for waterfall/ — 5-tier luxury brushed-gold crystal fountain cascade.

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
tier_z = d["tier_z"]      # (6,)
tier_y = d["tier_y"]      # (6,)
tier_w = d["tier_w"]      # (6,)
pos_arr = d["pos"]        # (T, 500, 3)
glow_arr = d["glow"]      # (T, 500)
drop_rad = d["drop_rad"]  # (500,)
is_gold = d["is_gold"]    # (500,)
TOTAL, N_DROPS, _ = pos_arr.shape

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
scene.cycles.transmission_bounces = 5

scene.render.resolution_x = 1440
scene.render.resolution_y = 2560
scene.render.resolution_percentage = SCALE
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Punchy"
scene.view_settings.exposure = 0.25

world = bpy.data.worlds.new("FountainWorld")
scene.world = world
world.use_nodes = True
wn = world.node_tree.nodes
wl = world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg_cam = wn.new("ShaderNodeBackground")
w_bg_cam.inputs["Color"].default_value = (0.002, 0.005, 0.014, 1.0)
w_bg_cam.inputs["Strength"].default_value = 1.0
w_bg_env = wn.new("ShaderNodeBackground")
hdri_path = os.path.join(os.path.dirname(SIM_PATH), "studio_small_09_2k.exr")
if os.path.exists(hdri_path):
    tex = wn.new("ShaderNodeTexEnvironment")
    tex.image = bpy.data.images.load(hdri_path)
    wl.new(tex.outputs["Color"], w_bg_env.inputs["Color"])
    w_bg_env.inputs["Strength"].default_value = 0.05
else:
    w_bg_env.inputs["Color"].default_value = (0.08, 0.12, 0.20, 1.0)
    w_bg_env.inputs["Strength"].default_value = 0.5
lp = wn.new("ShaderNodeLightPath")
mix_w = wn.new("ShaderNodeMixShader")
wl.new(lp.outputs["Is Camera Ray"], mix_w.inputs["Fac"])
wl.new(w_bg_env.outputs["Background"], mix_w.inputs[1])
wl.new(w_bg_cam.outputs["Background"], mix_w.inputs[2])
wl.new(mix_w.outputs["Shader"], w_out.inputs["Surface"])

# Graceful elevated front-facing camera looking cleanly at all 5 terraced golden ledges + mirror pool!
cam_data = bpy.data.cameras.new("Cam")
cam_data.lens = 50.0
cam_ob = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -9.8, 1.95)
cam_ob.rotation_euler = (math.radians(78.5), 0.0, 0.0)
scene.camera = cam_ob

for name, loc, rot, energy, col, sz in [
    ("SunGold",  (4.6, -5.2, 5.0),  (math.radians(52), 0.0, math.radians(38)), 560.0, (1.0, 0.86, 0.52), 4.2),
    ("AquaRim",  (-4.8, 2.5, 4.2),  (math.radians(66), 0.0, math.radians(-125)), 480.0, (0.20, 0.88, 1.0), 4.6),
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

mat_obs = bpy.data.materials.new("MatObs")
mat_obs.use_nodes = True
ob = mat_obs.node_tree.nodes["Principled BSDF"]
ob.inputs["Base Color"].default_value = (0.008, 0.012, 0.022, 1.0)
ob.inputs["Metallic"].default_value = 0.25
ob.inputs["Roughness"].default_value = 0.05
ob.inputs["Coat Weight"].default_value = 1.0

mat_gold = bpy.data.materials.new("MatGold")
mat_gold.use_nodes = True
gb = mat_gold.node_tree.nodes["Principled BSDF"]
gb.inputs["Base Color"].default_value = (0.96, 0.74, 0.28, 1.0)
gb.inputs["Metallic"].default_value = 0.96
gb.inputs["Roughness"].default_value = 0.16
gb.inputs["Coat Weight"].default_value = 0.8

# 1. Build 5 sleek obsidian & brushed-gold stepped fountain ledges + dark mirror bottom basin!
for k in range(5):
    tz = float(tier_z[k])
    ty = float(tier_y[k])
    tw = float(tier_w[k]) * 2.15
    # Obsidian ledge body
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.0))
    ledge = bpy.context.active_object
    ledge.scale = (tw, 0.56, 0.12)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    ledge.location = (0.0, ty + 0.18, tz - 0.08)
    ledge.data.materials.append(mat_obs)

    # Brushed-gold glowing front weir lip strip!
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.0))
    lip = bpy.context.active_object
    lip.scale = (tw + 0.04, 0.06, 0.05)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    lip.location = (0.0, ty - 0.10, tz - 0.04)
    lip.data.materials.append(mat_gold)

# Mirror reflection basin at bottom (Z = -2.14)
bpy.ops.mesh.primitive_plane_add(size=16.0, location=(0.0, 0.0, -2.14))
pool = bpy.context.active_object
pool.data.materials.append(mat_obs)

# 2. Vectorized 500 faceted octahedral crystal water drops!
OCT_V = np.array([
    [ 0.0,  0.0,  1.25],
    [ 0.0,  0.0, -1.25],
    [ 0.95, 0.0,  0.0],
    [-0.95, 0.0,  0.0],
    [ 0.0,  0.95, 0.0],
    [ 0.0, -0.95, 0.0],
], dtype=np.float32)
OCT_F = [
    (0, 2, 4), (0, 4, 3), (0, 3, 5), (0, 5, 2),
    (1, 4, 2), (1, 3, 4), (1, 5, 3), (1, 2, 5),
]
drops_mesh = bpy.data.meshes.new("CascadeMesh")
drops_ob = bpy.data.objects.new("CascadeDrops", drops_mesh)
scene.collection.objects.link(drops_ob)

d_faces = []
for i in range(N_DROPS):
    o = i * 6
    for tri in OCT_F:
        d_faces.append((o + tri[0], o + tri[1], o + tri[2]))
drops_mesh.from_pydata(np.zeros((N_DROPS * 6, 3), dtype=np.float32).tolist(), [], d_faces)
col_attr = drops_mesh.color_attributes.new(name="w_col", type="FLOAT_COLOR", domain="POINT")

mat_w = bpy.data.materials.new("MatCrystalWater")
mat_w.use_nodes = True
nt = mat_w.node_tree
nt.nodes.clear()
o_w = nt.nodes.new("ShaderNodeOutputMaterial")
bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
bs.inputs["Roughness"].default_value = 0.04
bs.inputs["IOR"].default_value = 1.44
bs.inputs["Transmission Weight"].default_value = 0.72
bs.inputs["Coat Weight"].default_value = 1.0
a_c = nt.nodes.new("ShaderNodeAttribute")
a_c.attribute_name = "w_col"
nt.links.new(a_c.outputs["Color"], bs.inputs["Base Color"])
nt.links.new(a_c.outputs["Color"], bs.inputs["Emission Color"])
bs.inputs["Emission Strength"].default_value = 3.6
nt.links.new(bs.outputs["BSDF"], o_w.inputs["Surface"])
drops_ob.data.materials.append(mat_w)

BASE_RGB = np.where(
    is_gold[:, None] > 0.5,
    np.array([[1.0, 0.78, 0.24]], dtype=np.float32),
    np.array([[0.18, 0.86, 1.0]], dtype=np.float32),
)

os.makedirs(OUT_DIR, exist_ok=True)


def update_frame(f):
    P = pos_arr[f]
    G = glow_arr[f]

    r_now = drop_rad * (0.85 + 0.30 * G)
    verts = P[:, None, :] + OCT_V[None, :, :] * r_now[:, None, None]
    drops_mesh.vertices.foreach_set("co", verts.astype(np.float32).ravel())
    drops_mesh.update()

    cols = np.zeros((N_DROPS, 4), dtype=np.float32)
    cols[:, :3] = BASE_RGB * G[:, None]
    cols[:, 3] = 1.0
    col_attr.data.foreach_set("color", np.repeat(cols, 6, axis=0).ravel())


for f in FRAME_LIST:
    update_frame(f)
    scene.frame_set(f)
    scene.render.filepath = os.path.join(OUT_DIR, f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {f}", flush=True)
