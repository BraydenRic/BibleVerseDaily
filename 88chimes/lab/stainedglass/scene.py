"""Blender 4.5 Cycles OptiX scene for stainedglass/ — Monumental Gothic Brushed-Gold Cathedral Rose Window.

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
petal_xy = d["petal_xy"]        # (129, 2)
petal_ang = d["petal_ang"]      # (129,)
petal_sz = d["petal_sz"]        # (129, 2)
petal_ring = d["petal_ring"]    # (129,)
petal_scale = d["petal_scale"]  # (T, 129)
petal_glow = d["petal_glow"]    # (T, 129)
rosette_rot = d["rosette_rot"]  # (T,)
TOTAL, N_PETALS = petal_scale.shape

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

world = bpy.data.worlds.new("CathedralWorld")
scene.world = world
world.use_nodes = True
wn = world.node_tree.nodes
wl = world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg_cam = wn.new("ShaderNodeBackground")
w_bg_cam.inputs["Color"].default_value = (0.002, 0.002, 0.006, 1.0)
w_bg_cam.inputs["Strength"].default_value = 1.0
w_bg_env = wn.new("ShaderNodeBackground")
hdri_path = os.path.join(os.path.dirname(SIM_PATH), "studio_small_09_2k.exr")
if os.path.exists(hdri_path):
    tex = wn.new("ShaderNodeTexEnvironment")
    tex.image = bpy.data.images.load(hdri_path)
    wl.new(tex.outputs["Color"], w_bg_env.inputs["Color"])
    w_bg_env.inputs["Strength"].default_value = 0.22
else:
    w_bg_env.inputs["Color"].default_value = (0.05, 0.05, 0.08, 1.0)
    w_bg_env.inputs["Strength"].default_value = 0.22
lp = wn.new("ShaderNodeLightPath")
mix_w = wn.new("ShaderNodeMixShader")
wl.new(lp.outputs["Is Camera Ray"], mix_w.inputs["Fac"])
wl.new(w_bg_env.outputs["Background"], mix_w.inputs[1])
wl.new(w_bg_cam.outputs["Background"], mix_w.inputs[2])
wl.new(mix_w.outputs["Shader"], w_out.inputs["Surface"])

# Generous top HUD clearance: center rose window cleanly at Z=-0.62!
cam_data = bpy.data.cameras.new("Cam")
cam_data.lens = 50.0
cam_ob = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -10.8, 0.35)
cam_ob.rotation_euler = (math.radians(87.2), 0.0, 0.0)
scene.camera = cam_ob

for name, loc, rot, energy, col, sz in [
    ("SunbeamKey",  (4.4, -4.8, 4.4), (math.radians(52), 0.0, math.radians(38)), 560.0, (1.0, 0.86, 0.50), 3.8),
    ("CathedralRim",(-4.6, 2.8, 3.8), (math.radians(66), 0.0, math.radians(-128)), 420.0, (0.48, 0.62, 1.0), 4.2),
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

ROSE_Z = -0.62
root = bpy.data.objects.new("RoseRoot", None)
scene.collection.objects.link(root)
root.location = (0.0, 0.0, ROSE_Z)

# Ornate Brushed-Gold Gothic Lead-Came Tracery Frame (5 concentric rings + 16 radial spokes!)
mat_gold = bpy.data.materials.new("MatGothicGold")
mat_gold.use_nodes = True
gb = mat_gold.node_tree.nodes["Principled BSDF"]
gb.inputs["Base Color"].default_value = (0.94, 0.72, 0.24, 1.0)
gb.inputs["Metallic"].default_value = 0.96
gb.inputs["Roughness"].default_value = 0.18

for rad, minor in [(0.24, 0.025), (0.55, 0.026), (0.90, 0.028), (1.26, 0.030), (1.58, 0.034), (1.92, 0.068)]:
    bpy.ops.mesh.primitive_torus_add(major_radius=rad, minor_radius=minor, major_segments=96, minor_segments=12, location=(0.0, 0.0, 0.0))
    rg = bpy.context.active_object
    rg.rotation_euler = (math.radians(90), 0.0, 0.0)
    rg.data.materials.append(mat_gold)
    rg.parent = root

for k in range(16):
    ang = 2.0 * math.pi * k / 16.0
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.018, depth=1.70, location=(0.0, 0.0, 0.0))
    spk = bpy.context.active_object
    spk.location = (1.05 * math.cos(ang), 0.0, 1.05 * math.sin(ang))
    spk.rotation_euler = (0.0, math.pi * 0.5 - ang, 0.0)
    spk.data.materials.append(mat_gold)
    spk.parent = root

# 6 Rich Stained-Glass Jewel Ring Materials (deep vibrant cathedral colors under AgX!)
RING_COLORS = [
    (1.00, 0.78, 0.20, 1.0),  # 0: 24K Gold Sunburst Center
    (0.95, 0.08, 0.18, 1.0),  # 1: Cathedral Ruby Red
    (0.10, 0.42, 0.98, 1.0),  # 2: Chartres Cobalt Sapphire
    (0.08, 0.82, 0.40, 1.0),  # 3: Cathedral Emerald Green
    (0.68, 0.16, 0.96, 1.0),  # 4: Imperial Amethyst Violet
    (1.00, 0.68, 0.16, 1.0),  # 5: Sunlit Amber-Gold Crown
]

# Vectorized single-mesh 129 beveled diamond stained-glass petals with per-vertex Color + Emission!
# Each petal = 6-vert beveled diamond prism (4 planar diamond corners + front/back jeweled apex!)
N_VERTS_P = 6
PETAL_FACES_BASE = [
    (4, 0, 1), (4, 1, 2), (4, 2, 3), (4, 3, 0),
    (5, 1, 0), (5, 2, 1), (5, 3, 2), (5, 0, 3),
]
faces = []
for i in range(N_PETALS):
    o = i * N_VERTS_P
    for tri in PETAL_FACES_BASE:
        faces.append((o + tri[0], o + tri[1], o + tri[2]))

glass_mesh = bpy.data.meshes.new("RoseGlassMesh")
glass_mesh.from_pydata(np.zeros((N_PETALS * N_VERTS_P, 3), dtype=np.float32).tolist(), [], faces)
glass_ob = bpy.data.objects.new("RoseGlass", glass_mesh)
scene.collection.objects.link(glass_ob)
glass_ob.parent = root

col_attr = glass_mesh.color_attributes.new(name="GlassCol", type="FLOAT_COLOR", domain="POINT")
em_attr = glass_mesh.color_attributes.new(name="GlassEm", type="FLOAT_COLOR", domain="POINT")

mat_glass = bpy.data.materials.new("MatRoseGlass")
mat_glass.use_nodes = True
gn = mat_glass.node_tree.nodes
gl = mat_glass.node_tree.links
gbs = gn["Principled BSDF"]
gbs.inputs["Metallic"].default_value = 0.18
gbs.inputs["Roughness"].default_value = 0.05
gbs.inputs["IOR"].default_value = 1.56
gbs.inputs["Transmission Weight"].default_value = 0.72
gbs.inputs["Coat Weight"].default_value = 1.0
gbs.inputs["Emission Strength"].default_value = 2.45
ca_node = gn.new("ShaderNodeAttribute"); ca_node.attribute_name = "GlassCol"
ea_node = gn.new("ShaderNodeAttribute"); ea_node.attribute_name = "GlassEm"
gl.new(ca_node.outputs["Color"], gbs.inputs["Base Color"])
gl.new(ea_node.outputs["Color"], gbs.inputs["Emission Color"])
glass_ob.data.materials.append(mat_glass)

# Precompute unit local corner offsets for all 129 petals in XZ plane
BASE_COLS = np.array([RING_COLORS[r] for r in petal_ring], dtype=np.float32)  # (129, 4)
cos_a = np.cos(petal_ang)
sin_a = np.sin(petal_ang)

# Warm backlight behind cathedral window
pl_d = bpy.data.lights.new("SunBacklight", "POINT")
pl_d.energy = 320.0
pl_d.color = (1.0, 0.84, 0.48)
pl_d.shadow_soft_size = 0.65
pl_ob = bpy.data.objects.new("SunBacklight", pl_d)
scene.collection.objects.link(pl_ob)
pl_ob.location = (0.0, 1.4, ROSE_Z)

os.makedirs(OUT_DIR, exist_ok=True)

for f in FRAME_LIST:
    scene.frame_set(f)
    root.rotation_euler = (0.0, float(rosette_rot[f]), 0.0)

    sc = petal_scale[f]  # (129,)
    gw = petal_glow[f]   # (129,)

    # Radial axis = (cos_a, sin_a), tangential axis = (-sin_a, cos_a)
    sx = petal_sz[:, 0] * sc  # tangential half-width
    sy = petal_sz[:, 1] * sc  # radial half-length
    thk = 0.055 * sc          # crystal bevel apex depth

    cx = petal_xy[:, 0]
    cz = petal_xy[:, 1]
    v = np.zeros((N_PETALS, N_VERTS_P, 3), dtype=np.float32)
    # 0 = outer radial tip, 1 = +tangential corner, 2 = inner radial tip, 3 = -tangential corner
    v[:, 0, 0] = cx + sy * cos_a;  v[:, 0, 2] = cz + sy * sin_a
    v[:, 1, 0] = cx - sx * sin_a;  v[:, 1, 2] = cz + sx * cos_a
    v[:, 2, 0] = cx - sy * cos_a;  v[:, 2, 2] = cz - sy * sin_a
    v[:, 3, 0] = cx + sx * sin_a;  v[:, 3, 2] = cz - sx * cos_a
    # 4 = front crystal apex (-Y), 5 = back crystal apex (+Y)
    v[:, 4, 0] = cx; v[:, 4, 1] = -thk; v[:, 4, 2] = cz
    v[:, 5, 0] = cx; v[:, 5, 1] =  thk; v[:, 5, 2] = cz

    glass_mesh.vertices.foreach_set("co", v.reshape(-1, 3).ravel())
    glass_mesh.update()

    c_em = BASE_COLS.copy()
    c_em[:, :3] *= gw[:, None]
    col_attr.data.foreach_set("color", np.repeat(BASE_COLS, N_VERTS_P, axis=0).ravel())
    em_attr.data.foreach_set("color", np.repeat(c_em, N_VERTS_P, axis=0).ravel())

    ph = 2.0 * math.pi * (f / TOTAL)
    cam_ob.location = (0.16 * math.sin(ph), -10.80 + 0.22 * math.cos(ph), 0.35 + 0.06 * math.sin(ph))

    scene.render.filepath = os.path.join(OUT_DIR, f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
