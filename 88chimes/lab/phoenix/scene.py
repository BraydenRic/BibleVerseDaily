"""Blender 4.5 Cycles OptiX scene for phoenix/ — 360-feather 3D Golden-Ruby Crystal Phoenix rising from ashes.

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
pos_arr = d["pos"]            # (T, 360, 3)
heat_arr = d["heat"]          # (T, 360)
part_id = d["part_id"]        # (360,)
f_size = d["feather_size"]    # (360,)
TOTAL, N_SHARDS, _ = pos_arr.shape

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

world = bpy.data.worlds.new("PhoenixWorld")
scene.world = world
world.use_nodes = True
wn = world.node_tree.nodes
wl = world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg_cam = wn.new("ShaderNodeBackground")
w_bg_cam.inputs["Color"].default_value = (0.005, 0.002, 0.004, 1.0)
w_bg_cam.inputs["Strength"].default_value = 1.0
w_bg_env = wn.new("ShaderNodeBackground")
hdri_path = os.path.join(os.path.dirname(SIM_PATH), "studio_small_09_2k.exr")
if os.path.exists(hdri_path):
    tex = wn.new("ShaderNodeTexEnvironment")
    tex.image = bpy.data.images.load(hdri_path)
    wl.new(tex.outputs["Color"], w_bg_env.inputs["Color"])
    w_bg_env.inputs["Strength"].default_value = 0.45
else:
    w_bg_env.inputs["Color"].default_value = (0.14, 0.08, 0.06, 1.0)
    w_bg_env.inputs["Strength"].default_value = 0.5
lp = wn.new("ShaderNodeLightPath")
mix_w = wn.new("ShaderNodeMixShader")
wl.new(lp.outputs["Is Camera Ray"], mix_w.inputs["Fac"])
wl.new(w_bg_env.outputs["Background"], mix_w.inputs[1])
wl.new(w_bg_cam.outputs["Background"], mix_w.inputs[2])
wl.new(mix_w.outputs["Shader"], w_out.inputs["Surface"])

# Hero portrait camera framing soaring spread-winged Phoenix cleanly below top HUD!
cam_data = bpy.data.cameras.new("Cam")
cam_data.lens = 50.0
cam_ob = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -11.4, 0.20)
cam_ob.rotation_euler = (math.radians(88.5), 0.0, 0.0)
scene.camera = cam_ob

for name, loc, rot, energy, col, sz in [
    ("FireGold", (4.8, -5.2, 4.2),  (math.radians(52), 0.0, math.radians(38)), 640.0, (1.0, 0.72, 0.24), 4.2),
    ("RubyRim",  (-4.8, 3.0, 3.5),  (math.radians(68), 0.0, math.radians(-124)), 460.0, (1.0, 0.20, 0.14), 4.6),
]:
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy
    ld.color = col
    ld.size = sz
    lo = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = rot

# Vectorized 360 elongated faceted crystal feather plumes (6-vertex diamond feathers!)
FEATH_V = np.array([
    [ 0.0,  0.0,  1.85],
    [ 0.0,  0.0, -1.55],
    [ 0.85, 0.0,  0.0],
    [-0.85, 0.0,  0.0],
    [ 0.0,  0.38, 0.0],
    [ 0.0, -0.38, 0.0],
], dtype=np.float32)
FEATH_F = [
    (0, 2, 4), (0, 4, 3), (0, 3, 5), (0, 5, 2),
    (1, 4, 2), (1, 3, 4), (1, 5, 3), (1, 2, 5),
]

phx_mesh = bpy.data.meshes.new("PhoenixMesh")
phx_ob = bpy.data.objects.new("GoldenPhoenix", phx_mesh)
scene.collection.objects.link(phx_ob)

faces = []
for i in range(N_SHARDS):
    o = i * 6
    for tri in FEATH_F:
        faces.append((o + tri[0], o + tri[1], o + tri[2]))
phx_mesh.from_pydata(np.zeros((N_SHARDS * 6, 3), dtype=np.float32).tolist(), [], faces)
col_attr = phx_mesh.color_attributes.new(name="p_col", type="FLOAT_COLOR", domain="POINT")
em_attr = phx_mesh.color_attributes.new(name="p_emit", type="FLOAT_COLOR", domain="POINT")

mat_phx = bpy.data.materials.new("MatPhoenix")
mat_phx.use_nodes = True
nt = mat_phx.node_tree
nt.nodes.clear()
o_m = nt.nodes.new("ShaderNodeOutputMaterial")
bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
bs.inputs["Metallic"].default_value = 0.86
bs.inputs["Roughness"].default_value = 0.14
bs.inputs["Coat Weight"].default_value = 1.0
a_c = nt.nodes.new("ShaderNodeAttribute")
a_c.attribute_name = "p_col"
a_e = nt.nodes.new("ShaderNodeAttribute")
a_e.attribute_name = "p_emit"
nt.links.new(a_c.outputs["Color"], bs.inputs["Base Color"])
nt.links.new(a_e.outputs["Color"], bs.inputs["Emission Color"])
bs.inputs["Emission Strength"].default_value = 1.65
nt.links.new(bs.outputs["BSDF"], o_m.inputs["Surface"])
phx_ob.data.materials.append(mat_phx)

# Warm blazing heart orb inside Phoenix chest!
bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=0.22, location=(0.0, 0.0, 0.0))
heart_ob = bpy.context.active_object
heart_ob.location = (0.0, -0.10, -0.10)
bpy.ops.object.shade_smooth()
mat_h = bpy.data.materials.new("MatHeart")
mat_h.use_nodes = True
hb = mat_h.node_tree.nodes["Principled BSDF"]
hb.inputs["Emission Color"].default_value = (1.0, 0.72, 0.18, 1.0)
hb.inputs["Emission Strength"].default_value = 6.0
heart_ob.data.materials.append(mat_h)

# Feather color accent: body=molten gold, wing tips & tail plumes=fiery ruby-orange -> gold!
IS_TAIL_OR_TIP = ((part_id == 2) | (np.abs(pos_arr[480, :, 0]) > 1.35)).astype(np.float32)

os.makedirs(OUT_DIR, exist_ok=True)


def update_frame(f):
    P = pos_arr[f]
    H = heat_arr[f]

    # Orient wing feathers gently outward along wing arch
    r_now = f_size * (0.72 + 0.45 * H)
    verts = P[:, None, :] + FEATH_V[None, :, :] * r_now[:, None, None]
    phx_mesh.vertices.foreach_set("co", verts.astype(np.float32).ravel())
    phx_mesh.update()

    # Base color: dark charcoal volcanic ash (H~0.08) -> blazing 24K gold & ruby flame (H=1.0)!
    c_base = np.zeros((N_SHARDS, 4), dtype=np.float32)
    c_base[:, 0] = 0.12 + 0.88 * H
    c_base[:, 1] = 0.06 + (0.68 - 0.36 * IS_TAIL_OR_TIP) * (H ** 1.2)
    c_base[:, 2] = 0.05 + (0.14 - 0.08 * IS_TAIL_OR_TIP) * (H ** 1.8)
    c_base[:, 3] = 1.0

    c_em = np.zeros((N_SHARDS, 4), dtype=np.float32)
    g_e = (H ** 1.45)
    c_em[:, 0] = 0.95 * g_e
    c_em[:, 1] = (0.58 - 0.38 * IS_TAIL_OR_TIP) * g_e
    c_em[:, 2] = 0.08 * g_e
    c_em[:, 3] = 1.0

    col_attr.data.foreach_set("color", np.repeat(c_base, 6, axis=0).ravel())
    em_attr.data.foreach_set("color", np.repeat(c_em, 6, axis=0).ravel())

    mean_h = float(np.mean(H))
    if mean_h > 0.35:
        heart_ob.hide_render = False
        sc = 0.55 + 0.75 * mean_h
        heart_ob.scale = (sc, sc, sc)
        hb.inputs["Emission Strength"].default_value = 7.0 * mean_h
    else:
        heart_ob.hide_render = True


for f in FRAME_LIST:
    update_frame(f)
    scene.frame_set(f)
    scene.render.filepath = os.path.join(OUT_DIR, f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {f}", flush=True)
