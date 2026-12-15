"""Blender 4.5 Cycles OptiX scene for williamtell/ — Rossini William Tell Royal Ruby-Gold Hurdle Gallery.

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
bar_pos = d["bar_pos"]    # (12, 3)
bar_glow = d["bar_glow"]  # (T, 12)
orb_pos = d["orb_pos"]    # (T, 3)
orb_glow = d["orb_glow"]  # (T,)
N_BARS = len(bar_pos)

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

world = bpy.data.worlds.new("OperaWorld")
scene.world = world
world.use_nodes = True
wn = world.node_tree.nodes
wl = world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg_cam = wn.new("ShaderNodeBackground")
w_bg_cam.inputs["Color"].default_value = (0.006, 0.003, 0.010, 1.0)
w_bg_cam.inputs["Strength"].default_value = 1.0
w_bg_env = wn.new("ShaderNodeBackground")
hdri_path = os.path.join(os.path.dirname(SIM_PATH), "studio_small_09_2k.exr")
if os.path.exists(hdri_path):
    tex = wn.new("ShaderNodeTexEnvironment")
    tex.image = bpy.data.images.load(hdri_path)
    wl.new(tex.outputs["Color"], w_bg_env.inputs["Color"])
    w_bg_env.inputs["Strength"].default_value = 0.06
else:
    w_bg_env.inputs["Color"].default_value = (0.14, 0.10, 0.14, 1.0)
    w_bg_env.inputs["Strength"].default_value = 0.5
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
cam_ob.location = (0.0, -9.8, 0.55)
cam_ob.rotation_euler = (math.radians(85.0), 0.0, 0.0)
scene.camera = cam_ob

for name, loc, rot, energy, col, sz in [
    ("GoldKey",  (4.6, -5.4, 4.8),  (math.radians(52), 0.0, math.radians(38)), 620.0, (1.0, 0.84, 0.46), 4.0),
    ("RubyRim",  (-4.8, 2.8, 3.8),  (math.radians(66), 0.0, math.radians(-124)), 440.0, (1.0, 0.24, 0.36), 4.4),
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

mat_gold = bpy.data.materials.new("MatGold")
mat_gold.use_nodes = True
gb = mat_gold.node_tree.nodes["Principled BSDF"]
gb.inputs["Base Color"].default_value = (0.96, 0.74, 0.26, 1.0)
gb.inputs["Metallic"].default_value = 0.96
gb.inputs["Roughness"].default_value = 0.15
gb.inputs["Coat Weight"].default_value = 0.8

# Sweeping curved gold rail spine supporting all 12 crystal chimes!
curve_d = bpy.data.curves.new("TrackSpine", type="CURVE")
curve_d.dimensions = "3D"
curve_d.bevel_depth = 0.042
curve_d.bevel_resolution = 6
sp = curve_d.splines.new("POLY")
sp.points.add(N_BARS - 1)
for k in range(N_BARS):
    sp.points[k].co = (float(bar_pos[k, 0]), float(bar_pos[k, 1]), float(bar_pos[k, 2] - 0.16), 1.0)
spine_ob = bpy.data.objects.new("TrackSpine", curve_d)
scene.collection.objects.link(spine_ob)
spine_ob.data.materials.append(mat_gold)

# Mirror floor beneath the sweeping wave bridge
bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=5.6, depth=0.14, location=(0.0, 0.0, 0.0))
floor_ob = bpy.context.active_object
floor_ob.location = (0.0, 0.5, -2.05)
bpy.ops.object.shade_smooth()
mat_fl = bpy.data.materials.new("MatFloor")
mat_fl.use_nodes = True
fb = mat_fl.node_tree.nodes["Principled BSDF"]
fb.inputs["Base Color"].default_value = (0.012, 0.008, 0.016, 1.0)
fb.inputs["Metallic"].default_value = 0.25
fb.inputs["Roughness"].default_value = 0.05
fb.inputs["Coat Weight"].default_value = 1.0
floor_ob.data.materials.append(mat_fl)

# 12 Royal Ruby-to-Gold Crystal Chime Hurdle Blocks + vertical brushed-gold support struts!
bar_bsdfs = []
bar_cols = []
for k in range(N_BARS):
    u = k / (N_BARS - 1.0)
    bx, by, bz = float(bar_pos[k, 0]), float(bar_pos[k, 1]), float(bar_pos[k, 2])
    col = (1.0, 0.18 + 0.66 * u, 0.26 - 0.10 * u)  # Royal opera crimson -> molten gold!
    bar_cols.append(col)

    # Crystal chime bar block (created at origin, scale applied safely!)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.0))
    bar = bpy.context.active_object
    bar.scale = (0.28, 0.68, 0.18)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bar.location = (bx, by, bz)

    mb = bpy.data.materials.new(f"MatBar_{k:02d}")
    mb.use_nodes = True
    pb = mb.node_tree.nodes["Principled BSDF"]
    pb.inputs["Base Color"].default_value = (*col, 1.0)
    pb.inputs["Roughness"].default_value = 0.06
    pb.inputs["IOR"].default_value = 1.56
    pb.inputs["Transmission Weight"].default_value = 0.72
    pb.inputs["Coat Weight"].default_value = 1.0
    pb.inputs["Emission Color"].default_value = (*col, 1.0)
    pb.inputs["Emission Strength"].default_value = 0.30
    bar.data.materials.append(mb)
    bar_bsdfs.append(pb)

    # Slender brushed-gold support strut down to mirror stage
    h_st = bz - 0.16 - (-1.98)
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.022, depth=h_st, location=(0.0, 0.0, 0.0))
    st = bpy.context.active_object
    st.location = (bx, by, -1.98 + 0.5 * h_st)
    st.data.materials.append(mat_gold)

# Blazing Diamond-Gold Galloping Comet Orb!
bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=0.165, location=(0.0, 0.0, 0.0))
orb_ob = bpy.context.active_object
bpy.ops.object.shade_smooth()
mat_orb = bpy.data.materials.new("MatOrb")
mat_orb.use_nodes = True
orb_b = mat_orb.node_tree.nodes["Principled BSDF"]
orb_b.inputs["Emission Color"].default_value = (1.0, 0.88, 0.45, 1.0)
orb_b.inputs["Emission Strength"].default_value = 14.0
orb_ob.data.materials.append(mat_orb)

orb_ld = bpy.data.lights.new("OrbLight", "POINT")
orb_ld.color = (1.0, 0.82, 0.42)
orb_ld.energy = 140.0
orb_ld.shadow_soft_size = 0.18
orb_lo = bpy.data.objects.new("OrbLight", orb_ld)
scene.collection.objects.link(orb_lo)
orb_lo.parent = orb_ob

os.makedirs(OUT_DIR, exist_ok=True)


def update_frame(f):
    bg = bar_glow[f]
    for k in range(N_BARS):
        g = float(bg[k])
        bar_bsdfs[k].inputs["Emission Strength"].default_value = 0.30 + 6.8 * g

    op = orb_pos[f]
    og = float(orb_glow[f])
    orb_ob.location = (float(op[0]), float(op[1]), float(op[2]))
    sc = 0.90 + 0.22 * og
    orb_ob.scale = (sc, sc, sc)
    orb_b.inputs["Emission Strength"].default_value = 11.0 * og
    orb_ld.energy = 120.0 * og


for f in FRAME_LIST:
    update_frame(f)
    scene.frame_set(f)
    scene.render.filepath = os.path.join(OUT_DIR, f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {f}", flush=True)
