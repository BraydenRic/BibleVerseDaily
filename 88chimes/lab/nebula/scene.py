"""Blender 4.5 Cycles OptiX scene for nebula/ — Powers-of-10 Atom -> Solar System -> Golden Nebula.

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
center = d["center"]                # (3,)
pos_arr = d["pos"]                  # (T, 500, 3)
col_arr = d["col"]                  # (T, 500, 3)
pt_size = d["pt_size"]              # (500,)
ring_tilt_fac = d["ring_tilt_fac"]  # (T,)
ring_scale = d["ring_scale"]        # (T,)
TOTAL, N_PTS, _ = pos_arr.shape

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

world = bpy.data.worlds.new("NebulaWorld")
scene.world = world
world.use_nodes = True
wn = world.node_tree.nodes
wl = world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg_cam = wn.new("ShaderNodeBackground")
w_bg_cam.inputs["Color"].default_value = (0.002, 0.003, 0.011, 1.0)
w_bg_cam.inputs["Strength"].default_value = 1.0
w_bg_env = wn.new("ShaderNodeBackground")
hdri_path = os.path.join(os.path.dirname(SIM_PATH), "studio_small_09_2k.exr")
if os.path.exists(hdri_path):
    tex = wn.new("ShaderNodeTexEnvironment")
    tex.image = bpy.data.images.load(hdri_path)
    wl.new(tex.outputs["Color"], w_bg_env.inputs["Color"])
    w_bg_env.inputs["Strength"].default_value = 0.30
else:
    w_bg_env.inputs["Color"].default_value = (0.08, 0.08, 0.16, 1.0)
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
cam_ob.location = (0.0, -11.4, 0.25)
cam_ob.rotation_euler = (math.radians(87.5), 0.0, 0.0)
scene.camera = cam_ob

for name, loc, rot, energy, col, sz in [
    ("GoldKey",  (4.6, -5.2, 4.4),  (math.radians(52), 0.0, math.radians(38)), 580.0, (1.0, 0.84, 0.44), 4.0),
    ("AmethRim", (-4.8, 2.8, 3.6),  (math.radians(66), 0.0, math.radians(-124)), 440.0, (0.58, 0.36, 1.0), 4.6),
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

# 1. Three Brushed-Gold Quantum Bohr / Orbital Ecliptic Rings!
mat_gold = bpy.data.materials.new("MatGold")
mat_gold.use_nodes = True
gb = mat_gold.node_tree.nodes["Principled BSDF"]
gb.inputs["Base Color"].default_value = (0.98, 0.76, 0.28, 1.0)
gb.inputs["Metallic"].default_value = 0.96
gb.inputs["Roughness"].default_value = 0.14
gb.inputs["Coat Weight"].default_value = 0.8
gb.inputs["Emission Color"].default_value = (1.0, 0.74, 0.22, 1.0)
gb.inputs["Emission Strength"].default_value = 0.65

rings = []
RING_RADS = [1.52, 1.52, 1.52]
RING_TILTS = [
    (math.radians(62.0), math.radians(0.0)),
    (math.radians(62.0), math.radians(120.0)),
    (math.radians(62.0), math.radians(240.0)),
]
for k in range(3):
    bpy.ops.mesh.primitive_torus_add(major_radius=RING_RADS[k], minor_radius=0.022, major_segments=96, minor_segments=12, location=(0.0, 0.0, 0.0))
    ro = bpy.context.active_object
    ro.location = (float(center[0]), float(center[1]), float(center[2]))
    bpy.ops.object.shade_smooth()
    ro.data.materials.append(mat_gold)
    rings.append(ro)

# 2. Vectorized 500 Faceted Octahedral Quantum-to-Nebula Crystal Jewels!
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
pts_mesh = bpy.data.meshes.new("NebulaMesh")
pts_ob = bpy.data.objects.new("CosmicParticles", pts_mesh)
scene.collection.objects.link(pts_ob)

faces = []
for i in range(N_PTS):
    o = i * 6
    for tri in OCT_F:
        faces.append((o + tri[0], o + tri[1], o + tri[2]))
pts_mesh.from_pydata(np.zeros((N_PTS * 6, 3), dtype=np.float32).tolist(), [], faces)
col_attr = pts_mesh.color_attributes.new(name="n_col", type="FLOAT_COLOR", domain="POINT")

mat_pt = bpy.data.materials.new("MatCosmic")
mat_pt.use_nodes = True
nt = mat_pt.node_tree
nt.nodes.clear()
o_p = nt.nodes.new("ShaderNodeOutputMaterial")
bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
bs.inputs["Metallic"].default_value = 0.65
bs.inputs["Roughness"].default_value = 0.08
bs.inputs["Coat Weight"].default_value = 1.0
a_c = nt.nodes.new("ShaderNodeAttribute")
a_c.attribute_name = "n_col"
nt.links.new(a_c.outputs["Color"], bs.inputs["Base Color"])
nt.links.new(a_c.outputs["Color"], bs.inputs["Emission Color"])
bs.inputs["Emission Strength"].default_value = 3.2
nt.links.new(bs.outputs["BSDF"], o_p.inputs["Surface"])
pts_ob.data.materials.append(mat_pt)

os.makedirs(OUT_DIR, exist_ok=True)


def update_frame(f):
    P = pos_arr[f]
    C = col_arr[f]
    verts = P[:, None, :] + OCT_V[None, :, :] * pt_size[:, None, None]
    pts_mesh.vertices.foreach_set("co", verts.astype(np.float32).ravel())
    pts_mesh.update()

    cols4 = np.ones((N_PTS, 4), dtype=np.float32)
    cols4[:, :3] = C
    col_attr.data.foreach_set("color", np.repeat(cols4, 6, axis=0).ravel())

    tf_r = float(ring_tilt_fac[f])
    rs = float(ring_scale[f])
    for k, ro in enumerate(rings):
        if rs > 0.08:
            ro.hide_render = False
            tx0, tz0 = RING_TILTS[k]
            # Morph smoothly from 3 intersecting Bohr shells -> 3 concentric ecliptic solar rings!
            tx = tf_r * tx0 + (1.0 - tf_r) * math.radians(48.0)
            tz = tf_r * tz0
            r_mult = tf_r * 1.0 + (1.0 - tf_r) * (0.55 + 0.42 * k)
            s_now = rs * r_mult
            ro.scale = (s_now, s_now, s_now)
            ro.rotation_euler = (tx, 0.0, tz)
        else:
            ro.hide_render = True


for f in FRAME_LIST:
    update_frame(f)
    scene.frame_set(f)
    scene.render.filepath = os.path.join(OUT_DIR, f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {f}", flush=True)
