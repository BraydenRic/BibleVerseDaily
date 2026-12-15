"""Blender 4.5 Cycles OptiX scene for butterfly/ — 100 twin-wing crystal butterflies emerging from an emerald-gold chrysalis.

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
center = d["center"]            # (3,)
pos_arr = d["pos"]              # (T, 100, 3)
fwd_arr = d["fwd"]              # (T, 100, 3)
wing_ang = d["wing_ang"]        # (T, 100)
bfly_scale = d["bfly_scale"]    # (T, 100)
bfly_type = d["bfly_type"]      # (100,)
cocoon_scale = d["cocoon_scale"]# (T,)
TOTAL, N_BFLY, _ = pos_arr.shape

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

world = bpy.data.worlds.new("MorphoWorld")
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
    w_bg_env.inputs["Strength"].default_value = 0.35
else:
    w_bg_env.inputs["Color"].default_value = (0.08, 0.10, 0.20, 1.0)
    w_bg_env.inputs["Strength"].default_value = 0.4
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
cam_ob.location = (0.0, -11.4, 0.30)
cam_ob.rotation_euler = (math.radians(87.5), 0.0, 0.0)
scene.camera = cam_ob

for name, loc, rot, energy, col, sz in [
    ("GoldKey",  (4.6, -5.2, 4.4),  (math.radians(52), 0.0, math.radians(38)), 560.0, (1.0, 0.86, 0.48), 4.0),
    ("MorphoRim",(-4.8, 2.8, 3.6),  (math.radians(66), 0.0, math.radians(-124)), 440.0, (0.28, 0.72, 1.0), 4.6),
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

# 1. Sculpted Emerald-Gold Faceted Crystal Chrysalis at center!
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.45, location=(0.0, 0.0, 0.0))
coc_ob = bpy.context.active_object
coc_ob.name = "Chrysalis"
coc_ob.scale = (0.78, 0.78, 1.55)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
coc_ob.location = (float(center[0]), float(center[1]), float(center[2]))
mat_coc = bpy.data.materials.new("MatChrysalis")
mat_coc.use_nodes = True
cb = mat_coc.node_tree.nodes["Principled BSDF"]
cb.inputs["Base Color"].default_value = (0.14, 0.86, 0.56, 1.0)
cb.inputs["Metallic"].default_value = 0.55
cb.inputs["Roughness"].default_value = 0.08
cb.inputs["IOR"].default_value = 1.56
cb.inputs["Transmission Weight"].default_value = 0.72
cb.inputs["Coat Weight"].default_value = 1.0
cb.inputs["Emission Color"].default_value = (0.22, 0.92, 0.62, 1.0)
cb.inputs["Emission Strength"].default_value = 1.8
coc_ob.data.materials.append(mat_coc)

# 2. Vectorized 100 Articulated 4-Wing Crystal Morpho Butterflies (10 verts per butterfly: thorax front/back + 4 fore/hind wingtips!)
# Verts per butterfly:
#   0 = head, 1 = abdomen tail, 2 = left forewing tip, 3 = left forewing outer, 4 = left hindwing tip
#   5 = right forewing tip, 6 = right forewing outer, 7 = right hindwing tip
BFLY_F = [
    (0, 2, 3), (0, 3, 1), (1, 3, 4),  # sculpted left twin-wing silhouette!
    (0, 6, 5), (0, 1, 6), (1, 7, 6),  # sculpted right twin-wing silhouette!
]
bfly_mesh = bpy.data.meshes.new("ButterflyMesh")
bfly_ob = bpy.data.objects.new("CrystalButterflies", bfly_mesh)
scene.collection.objects.link(bfly_ob)

faces = []
for i in range(N_BFLY):
    o = i * 8
    for tri in BFLY_F:
        faces.append((o + tri[0], o + tri[1], o + tri[2]))
bfly_mesh.from_pydata(np.zeros((N_BFLY * 8, 3), dtype=np.float32).tolist(), [], faces)
col_attr = bfly_mesh.color_attributes.new(name="b_col", type="FLOAT_COLOR", domain="POINT")

mat_b = bpy.data.materials.new("MatMorpho")
mat_b.use_nodes = True
nt = mat_b.node_tree
nt.nodes.clear()
o_m = nt.nodes.new("ShaderNodeOutputMaterial")
bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
bs.inputs["Metallic"].default_value = 0.75
bs.inputs["Roughness"].default_value = 0.10
bs.inputs["Coat Weight"].default_value = 1.0
a_c = nt.nodes.new("ShaderNodeAttribute")
a_c.attribute_name = "b_col"
nt.links.new(a_c.outputs["Color"], bs.inputs["Base Color"])
nt.links.new(a_c.outputs["Color"], bs.inputs["Emission Color"])
bs.inputs["Emission Strength"].default_value = 2.4
nt.links.new(bs.outputs["BSDF"], o_m.inputs["Surface"])
bfly_ob.data.materials.append(mat_b)

# 3 Vivid Morpho Jewel Palettes: Morpho Sapphire-Cyan, Royal Amethyst-Violet, 24K Liquid Gold!
PAL = np.array([
    [0.14, 0.76, 1.00],  # Electric Morpho Blue
    [0.74, 0.34, 1.00],  # Royal Amethyst
    [1.00, 0.74, 0.18],  # Liquid Monarch Gold
], dtype=np.float32)
B_RGB = PAL[bfly_type]  # (100, 3)

os.makedirs(OUT_DIR, exist_ok=True)


def update_frame(f):
    cs = float(cocoon_scale[f])
    coc_ob.scale = (cs, cs, cs)
    coc_ob.rotation_euler = (0.0, 0.0, 2.0 * math.pi * (f / 720.0))

    P = pos_arr[f]        # (100, 3)
    F = fwd_arr[f]        # (100, 3)
    WA = wing_ang[f]      # (100,)
    S = bfly_scale[f][:, None]

    up_ref = np.zeros_like(F)
    up_ref[:, 2] = 1.0
    near_z = np.abs(F[:, 2]) > 0.94
    up_ref[near_z] = [1.0, 0.0, 0.0]
    R = np.cross(F, up_ref)
    R /= (np.linalg.norm(R, axis=1, keepdims=True) + 1e-6)
    U = np.cross(R, F)

    cw = np.cos(WA)[:, None]
    sw = np.sin(WA)[:, None]

    # Articulated twin wing vectors hinging cleanly along thorax axis F!
    L_vec = -R * cw + U * sw
    R_vec =  R * cw + U * sw

    v0 = P + F * (0.75 * S)
    v1 = P - F * (0.85 * S)
    v2 = P + F * (0.95 * S) + L_vec * (1.35 * S)
    v3 = P - F * (0.12 * S) + L_vec * (1.45 * S)
    v4 = P - F * (1.15 * S) + L_vec * (0.85 * S)
    v5 = P + F * (0.95 * S) + R_vec * (1.35 * S)
    v6 = P - F * (0.12 * S) + R_vec * (1.45 * S)
    v7 = P - F * (1.15 * S) + R_vec * (0.85 * S)

    verts = np.stack([v0, v1, v2, v3, v4, v5, v6, v7], axis=1)  # (100, 8, 3)
    bfly_mesh.vertices.foreach_set("co", verts.astype(np.float32).ravel())
    bfly_mesh.update()

    cols4 = np.ones((N_BFLY, 4), dtype=np.float32)
    cols4[:, :3] = B_RGB
    col_attr.data.foreach_set("color", np.repeat(cols4, 8, axis=0).ravel())


for f in FRAME_LIST:
    update_frame(f)
    scene.frame_set(f)
    scene.render.filepath = os.path.join(OUT_DIR, f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {f}", flush=True)
