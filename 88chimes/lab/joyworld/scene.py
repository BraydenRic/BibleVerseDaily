"""Blender 4.5 Cycles OptiX scene for joyworld/ — Royal Christmas Emerald-Ruby-Gold Crystal Bell Staircase.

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
bell_pos = d["bell_pos"]    # (8, 3)
bell_glow = d["bell_glow"]  # (T, 8)
orb_pos = d["orb_pos"]      # (T, 3)
orb_glow = d["orb_glow"]    # (T,)
N_BELLS = len(bell_pos)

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

world = bpy.data.worlds.new("ChristmasWorld")
scene.world = world
world.use_nodes = True
wn = world.node_tree.nodes
wl = world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg_cam = wn.new("ShaderNodeBackground")
w_bg_cam.inputs["Color"].default_value = (0.003, 0.007, 0.012, 1.0)
w_bg_cam.inputs["Strength"].default_value = 1.0
w_bg_env = wn.new("ShaderNodeBackground")
hdri_path = os.path.join(os.path.dirname(SIM_PATH), "studio_small_09_2k.exr")
if os.path.exists(hdri_path):
    tex = wn.new("ShaderNodeTexEnvironment")
    tex.image = bpy.data.images.load(hdri_path)
    wl.new(tex.outputs["Color"], w_bg_env.inputs["Color"])
    w_bg_env.inputs["Strength"].default_value = 0.06
else:
    w_bg_env.inputs["Color"].default_value = (0.12, 0.14, 0.18, 1.0)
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
cam_ob.location = (0.0, -9.8, 0.25)
cam_ob.rotation_euler = (math.radians(87.0), 0.0, 0.0)
scene.camera = cam_ob

for name, loc, rot, energy, col, sz in [
    ("WarmGold",   (4.5, -5.2, 4.6),  (math.radians(52), 0.0, math.radians(38)), 620.0, (1.0, 0.84, 0.44), 4.0),
    ("EmeraldRim", (-4.8, 2.8, 3.8),  (math.radians(66), 0.0, math.radians(-124)), 400.0, (0.20, 0.92, 0.52), 4.4),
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

# Dark mirror holiday floor stage
bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=5.6, depth=0.14, location=(0.0, 0.0, 0.0))
fl = bpy.context.active_object
fl.location = (0.0, 0.4, -2.05)
bpy.ops.object.shade_smooth()
mat_fl = bpy.data.materials.new("MatStage")
mat_fl.use_nodes = True
fb = mat_fl.node_tree.nodes["Principled BSDF"]
fb.inputs["Base Color"].default_value = (0.008, 0.012, 0.018, 1.0)
fb.inputs["Metallic"].default_value = 0.25
fb.inputs["Roughness"].default_value = 0.05
fb.inputs["Coat Weight"].default_value = 1.0
fl.data.materials.append(mat_fl)

# Glowing Christmas Emerald-Gold-Ruby 8-step Crystal Bell Staircase!
# Alternating luxury Christmas jewel palette: Ruby, Emerald, Gold, Emerald, Ruby, Gold, Emerald, Star-Gold!
PALETTE = [
    (0.96, 0.16, 0.24),  # D5 Ruby
    (0.14, 0.88, 0.46),  # E5 Emerald
    (1.00, 0.78, 0.22),  # F#5 Gold
    (0.96, 0.16, 0.24),  # G5 Ruby
    (0.14, 0.88, 0.46),  # A5 Emerald
    (1.00, 0.78, 0.22),  # B5 Gold
    (0.96, 0.16, 0.24),  # C#6 Ruby
    (1.00, 0.86, 0.34),  # D6 Star Gold!
]

bell_bsdfs = []
for k in range(N_BELLS):
    bx, by, bz = float(bell_pos[k, 0]), float(bell_pos[k, 1]), float(bell_pos[k, 2])
    col = PALETTE[k]

    # Chamfered crystal chime staircase block
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.0))
    step = bpy.context.active_object
    step.scale = (0.42, 0.72, 0.22)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    step.location = (bx, by, bz)

    mb = bpy.data.materials.new(f"MatBell_{k:02d}")
    mb.use_nodes = True
    pb = mb.node_tree.nodes["Principled BSDF"]
    pb.inputs["Base Color"].default_value = (*col, 1.0)
    pb.inputs["Roughness"].default_value = 0.06
    pb.inputs["IOR"].default_value = 1.56
    pb.inputs["Transmission Weight"].default_value = 0.72
    pb.inputs["Coat Weight"].default_value = 1.0
    pb.inputs["Emission Color"].default_value = (*col, 1.0)
    pb.inputs["Emission Strength"].default_value = 0.35
    step.data.materials.append(mb)
    bell_bsdfs.append(pb)

    # Brushed-gold architectural column supporting each crystal bell stair down to mirror floor!
    h_col = (bz - 0.11) - (-1.98)
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.048, depth=h_col, location=(0.0, 0.0, 0.0))
    col_ob = bpy.context.active_object
    col_ob.location = (bx, by, -1.98 + 0.5 * h_col)
    col_ob.data.materials.append(mat_gold)

    # Gold trim collar around crystal stair top
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.0))
    rim = bpy.context.active_object
    rim.scale = (0.45, 0.75, 0.04)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    rim.location = (bx, by, bz - 0.12)
    rim.data.materials.append(mat_gold)

# Radiant Christmas Star of Bethlehem hovering gently above the upper-left D6 summit (Z=+1.35, below HUD!)
star_piv = bpy.data.objects.new("StarPivot", None)
scene.collection.objects.link(star_piv)
star_piv.location = (-1.78, 0.0, 1.25)
mat_star = bpy.data.materials.new("MatBethlehem")
mat_star.use_nodes = True
sb = mat_star.node_tree.nodes["Principled BSDF"]
sb.inputs["Emission Color"].default_value = (1.0, 0.88, 0.42, 1.0)
sb.inputs["Emission Strength"].default_value = 7.5
for ang_s, sy_s in [(0.0, 0.42), (math.pi * 0.5, 0.42), (math.pi * 0.25, 0.28), (-math.pi * 0.25, 0.28)]:
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.06, radius2=0.005, depth=sy_s, location=(0.0, 0.0, 0.0))
    ray1 = bpy.context.active_object
    ray1.parent = star_piv
    ray1.location = (0.5 * sy_s * math.sin(ang_s), 0.0, 0.5 * sy_s * math.cos(ang_s))
    ray1.rotation_euler = (0.0, ang_s, 0.0)
    ray1.data.materials.append(mat_star)
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.06, radius2=0.005, depth=sy_s, location=(0.0, 0.0, 0.0))
    ray2 = bpy.context.active_object
    ray2.parent = star_piv
    ray2.location = (-0.5 * sy_s * math.sin(ang_s), 0.0, -0.5 * sy_s * math.cos(ang_s))
    ray2.rotation_euler = (0.0, ang_s + math.pi, 0.0)
    ray2.data.materials.append(mat_star)

# Blazing Golden Christmas Chime Striker Orb!
bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=0.175, location=(0.0, 0.0, 0.0))
orb_ob = bpy.context.active_object
bpy.ops.object.shade_smooth()
mat_orb = bpy.data.materials.new("MatOrb")
mat_orb.use_nodes = True
orb_b = mat_orb.node_tree.nodes["Principled BSDF"]
orb_b.inputs["Emission Color"].default_value = (1.0, 0.88, 0.42, 1.0)
orb_b.inputs["Emission Strength"].default_value = 14.0
orb_ob.data.materials.append(mat_orb)

orb_ld = bpy.data.lights.new("OrbLight", "POINT")
orb_ld.color = (1.0, 0.84, 0.42)
orb_ld.energy = 150.0
orb_ld.shadow_soft_size = 0.18
orb_lo = bpy.data.objects.new("OrbLight", orb_ld)
scene.collection.objects.link(orb_lo)
orb_lo.parent = orb_ob

os.makedirs(OUT_DIR, exist_ok=True)


def update_frame(f):
    bg = bell_glow[f]
    for k in range(N_BELLS):
        bell_bsdfs[k].inputs["Emission Strength"].default_value = 0.35 + 6.5 * float(bg[k])

    op = orb_pos[f]
    og = float(orb_glow[f])
    orb_ob.location = (float(op[0]), float(op[1]), float(op[2]))
    sc = 0.90 + 0.22 * og
    orb_ob.scale = (sc, sc, sc)
    orb_b.inputs["Emission Strength"].default_value = 11.0 * og
    orb_ld.energy = 130.0 * og
    star_piv.rotation_euler = (0.0, 0.0, 2.0 * math.pi * (f / 720.0))


for f in FRAME_LIST:
    update_frame(f)
    scene.frame_set(f)
    scene.render.filepath = os.path.join(OUT_DIR, f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {f}", flush=True)
