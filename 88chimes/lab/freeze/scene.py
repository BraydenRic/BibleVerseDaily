"""Blender 4.5 Cycles OptiX scene for freeze/ — 331-cell 6-fold dendritic supercooled ice crystal mirror.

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
coords = d["coords"]              # (331, 2)
max_r = float(d["max_r"])
frozen_frac = d["frozen_frac"]    # (T, 331)
frost_flash = d["frost_flash"]    # (T, 331)
seed_pos = d["seed_pos"]          # (T, 3)
seed_vis = d["seed_vis"]          # (T,)
TOTAL, N_HEX = frozen_frac.shape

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

world = bpy.data.worlds.new("ArcticWorld")
scene.world = world
world.use_nodes = True
wn = world.node_tree.nodes
wl = world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg_cam = wn.new("ShaderNodeBackground")
w_bg_cam.inputs["Color"].default_value = (0.002, 0.005, 0.015, 1.0)
w_bg_cam.inputs["Strength"].default_value = 1.0
w_bg_env = wn.new("ShaderNodeBackground")
w_bg_env.inputs["Color"].default_value = (0.012, 0.024, 0.055, 1.0)
w_bg_env.inputs["Strength"].default_value = 0.06
lp = wn.new("ShaderNodeLightPath")
mix_w = wn.new("ShaderNodeMixShader")
wl.new(lp.outputs["Is Camera Ray"], mix_w.inputs["Fac"])
wl.new(w_bg_env.outputs["Background"], mix_w.inputs[1])
wl.new(w_bg_cam.outputs["Background"], mix_w.inputs[2])
wl.new(mix_w.outputs["Shader"], w_out.inputs["Surface"])

Z_CENTER = -0.92
root = bpy.data.objects.new("FreezeRoot", None)
scene.collection.objects.link(root)
root.location = (0.0, 0.0, Z_CENTER)

cam_data = bpy.data.cameras.new("Cam")
cam_data.lens = 50.0
cam_ob = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -12.6, 0.65)
cam_ob.rotation_euler = (math.radians(86.5), 0.0, 0.0)
scene.camera = cam_ob

for name, loc, rot, energy, col, sz in [
    ("ArcticKey", (4.6, -5.8, 4.4),  (math.radians(52), 0.0, math.radians(38)), 580.0, (0.68, 0.92, 1.0), 4.2),
    ("GoldRim",   (-4.8, -4.4, -3.0),(math.radians(108), 0.0, math.radians(-38)), 420.0, (1.0, 0.84, 0.44), 4.4),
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

# 1. Brushed-gold hexagonal-framed circular crystal mirror bezel!
mat_gold = bpy.data.materials.new("MatGold")
mat_gold.use_nodes = True
gb = mat_gold.node_tree.nodes["Principled BSDF"]
gb.inputs["Base Color"].default_value = (0.96, 0.76, 0.30, 1.0)
gb.inputs["Metallic"].default_value = 0.96
gb.inputs["Roughness"].default_value = 0.15
gb.inputs["Coat Weight"].default_value = 0.8

bpy.ops.mesh.primitive_torus_add(major_radius=max_r + 0.16, minor_radius=0.095, major_segments=96, minor_segments=16, location=(0.0, 0.0, 0.0))
bezel = bpy.context.active_object
bezel.parent = root
bezel.rotation_euler = (math.radians(90.0), 0.0, 0.0)
bpy.ops.object.shade_smooth()
bezel.data.materials.append(mat_gold)

# Deep supercooled midnight-sapphire mirror backing disk!
bpy.ops.mesh.primitive_cylinder_add(vertices=72, radius=max_r + 0.14, depth=0.08, location=(0.0, 0.0, 0.0))
back = bpy.context.active_object
back.parent = root
back.location = (0.0, 0.08, 0.0)
back.rotation_euler = (math.radians(90.0), 0.0, 0.0)
bpy.ops.object.shade_smooth()
mat_liq = bpy.data.materials.new("MatSupercooled")
mat_liq.use_nodes = True
lb = mat_liq.node_tree.nodes["Principled BSDF"]
lb.inputs["Base Color"].default_value = (0.006, 0.018, 0.055, 1.0)
lb.inputs["Metallic"].default_value = 0.25
lb.inputs["Roughness"].default_value = 0.04
lb.inputs["Coat Weight"].default_value = 1.0
back.data.materials.append(mat_liq)

# 2. Vectorized 331 Faceted Hexagonal Crystal Ice Prisms (7 verts per pointed hex crystal gem: 6 base ring + 1 pointed apex!)
HEX_ANG = np.linspace(0.0, 2.0 * np.pi, 6, endpoint=False, dtype=np.float32) + np.pi / 6.0
HEX_C = np.cos(HEX_ANG)
HEX_S = np.sin(HEX_ANG)

HEX_F = []
for k in range(6):
    kn = (k + 1) % 6
    HEX_F.append((6, k, kn))  # 6 crystal pyramid facets pointing out toward camera (-Y)!

ice_mesh = bpy.data.meshes.new("IceMesh")
ice_ob = bpy.data.objects.new("FrostCrystals", ice_mesh)
scene.collection.objects.link(ice_ob)
ice_ob.parent = root

i_faces = []
for i in range(N_HEX):
    o = i * 7
    for tri in HEX_F:
        i_faces.append((o + tri[0], o + tri[1], o + tri[2]))
ice_mesh.from_pydata(np.zeros((N_HEX * 7, 3), dtype=np.float32).tolist(), [], i_faces)
col_attr = ice_mesh.color_attributes.new(name="ice_col", type="FLOAT_COLOR", domain="POINT")
em_attr = ice_mesh.color_attributes.new(name="ice_em", type="FLOAT_COLOR", domain="POINT")

mat_ice = bpy.data.materials.new("MatArcticIce")
mat_ice.use_nodes = True
nt = mat_ice.node_tree
nt.nodes.clear()
o_i = nt.nodes.new("ShaderNodeOutputMaterial")
bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
bs.inputs["Roughness"].default_value = 0.06
bs.inputs["IOR"].default_value = 1.48
bs.inputs["Transmission Weight"].default_value = 0.68
bs.inputs["Coat Weight"].default_value = 1.0
a_c = nt.nodes.new("ShaderNodeAttribute")
a_c.attribute_name = "ice_col"
a_e = nt.nodes.new("ShaderNodeAttribute")
a_e.attribute_name = "ice_em"
nt.links.new(a_c.outputs["Color"], bs.inputs["Base Color"])
nt.links.new(a_e.outputs["Color"], bs.inputs["Emission Color"])
bs.inputs["Emission Strength"].default_value = 3.2
nt.links.new(bs.outputs["BSDF"], o_i.inputs["Surface"])
ice_ob.data.materials.append(mat_ice)

# 3. Falling Diamond Ice-Seed Nucleation Crystal!
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.14, location=(0.0, 0.0, 0.0))
seed_ob = bpy.context.active_object
seed_ob.parent = root
mat_sd = bpy.data.materials.new("MatSeed")
mat_sd.use_nodes = True
sb = mat_sd.node_tree.nodes["Principled BSDF"]
sb.inputs["Emission Color"].default_value = (0.68, 0.96, 1.0, 1.0)
sb.inputs["Emission Strength"].default_value = 12.0
seed_ob.data.materials.append(mat_sd)

# Subtle 6-fold radial sapphire -> ice-cyan -> diamond-white color gradient
RAD_NORM = (np.linalg.norm(coords, axis=1) / max_r).astype(np.float32)

os.makedirs(OUT_DIR, exist_ok=True)


def update_frame(f):
    fr = frozen_frac[f]  # (331,)
    fl = frost_flash[f]  # (331,)

    # Each hex prism pops smoothly outward toward camera (-Y) as it crystallizes!
    r_hex = 0.105 * (0.12 + 0.88 * fr)  # expands tightly to seal the hex crystal mosaic!
    h_apex = 0.01 + 0.24 * fr * (1.0 - 0.30 * RAD_NORM) + 0.08 * fl

    v = np.zeros((N_HEX, 7, 3), dtype=np.float32)
    # 6 base vertices lying on mirror surface Y = 0.03
    v[:, :6, 0] = coords[:, 0:1] + r_hex[:, None] * HEX_C[None, :]
    v[:, :6, 1] = 0.035
    v[:, :6, 2] = coords[:, 1:2] + r_hex[:, None] * HEX_S[None, :]
    # Pointed crystal apex rising toward camera (-Y)!
    v[:, 6, 0] = coords[:, 0]
    v[:, 6, 1] = 0.035 - h_apex
    v[:, 6, 2] = coords[:, 1]

    ice_mesh.vertices.foreach_set("co", v.reshape(-1, 3).ravel())
    ice_mesh.update()

    # Color: liquid dark navy (fr=0) -> gleaming glacier cyan-sapphire crystal (fr=1) + blazing white-cyan front flash!
    c_base = np.zeros((N_HEX, 4), dtype=np.float32)
    c_base[:, 0] = 0.04 + (0.28 + 0.45 * (1.0 - RAD_NORM)) * fr
    c_base[:, 1] = 0.12 + 0.78 * fr
    c_base[:, 2] = 0.35 + 0.65 * fr
    c_base[:, 3] = 1.0

    c_em = np.zeros((N_HEX, 4), dtype=np.float32)
    e_s = 0.28 * fr + 0.95 * fl
    c_em[:, 0] = (0.22 + 0.68 * fl) * e_s
    c_em[:, 1] = (0.78 + 0.22 * fl) * e_s
    c_em[:, 2] = 1.00 * e_s
    c_em[:, 3] = 1.0

    col_attr.data.foreach_set("color", np.repeat(c_base, 7, axis=0).ravel())
    em_attr.data.foreach_set("color", np.repeat(c_em, 7, axis=0).ravel())

    sv = float(seed_vis[f])
    if sv > 0.02:
        seed_ob.hide_render = False
        sp = seed_pos[f]
        seed_ob.location = (float(sp[0]), float(sp[1]), float(sp[2]))
        seed_ob.scale = (sv, sv, sv)
        seed_ob.rotation_euler = (f * 0.08, f * 0.12, 0.0)
    else:
        seed_ob.hide_render = True


for f in FRAME_LIST:
    update_frame(f)
    scene.frame_set(f)
    scene.render.filepath = os.path.join(OUT_DIR, f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {f}", flush=True)
