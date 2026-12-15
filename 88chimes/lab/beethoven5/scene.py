"""Blender 4.5 Cycles OptiX scene for beethoven5/ — Beethoven's Symphony No. 5 Classical Crystal Colonnade.

    blender -b --factory-startup -P scene.py -- <sim.npz> <out_dir> <scale%> <spp> <frames>

12 towering fluted classical crystal & brushed-gold temple pillars arranged in a curved amphitheater
over a mirror-polished obsidian floor, struck by a blazing molten-gold fate comet orb!
"""
import math
import os
import sys
import bpy
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:]
SIM_PATH, OUT_DIR, SCALE, SPP, FRAMES_ARG = argv[0], argv[1], int(argv[2]), int(argv[3]), argv[4]

d = np.load(SIM_PATH)
pillar_pos = d["pillar_pos"]    # (12, 3)
pillar_h = d["pillar_h"]        # (12,)
pillar_glow = d["pillar_glow"]  # (T, 12)
orb_pos = d["orb_pos"]          # (T, 3)
orb_glow = d["orb_glow"]        # (T,)
cam_shake = d["cam_shake"]      # (T,)
N_PILLARS = len(pillar_h)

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

# Dramatic storm-velvet concert hall backdrop + Studio HDRI reflections
world = bpy.data.worlds.new("FateWorld")
scene.world = world
world.use_nodes = True
wn = world.node_tree.nodes
wl = world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg_cam = wn.new("ShaderNodeBackground")
w_bg_cam.inputs["Color"].default_value = (0.004, 0.004, 0.010, 1.0)
w_bg_cam.inputs["Strength"].default_value = 1.0
w_bg_env = wn.new("ShaderNodeBackground")
hdri_path = os.path.join(os.path.dirname(SIM_PATH), "studio_small_09_2k.exr")
if os.path.exists(hdri_path):
    tex = wn.new("ShaderNodeTexEnvironment")
    tex.image = bpy.data.images.load(hdri_path)
    wl.new(tex.outputs["Color"], w_bg_env.inputs["Color"])
    w_bg_env.inputs["Strength"].default_value = 0.48
else:
    w_bg_env.inputs["Color"].default_value = (0.12, 0.12, 0.18, 1.0)
    w_bg_env.inputs["Strength"].default_value = 0.5
lp = wn.new("ShaderNodeLightPath")
mix_w = wn.new("ShaderNodeMixShader")
wl.new(lp.outputs["Is Camera Ray"], mix_w.inputs["Fac"])
wl.new(w_bg_env.outputs["Background"], mix_w.inputs[1])
wl.new(w_bg_cam.outputs["Background"], mix_w.inputs[2])
wl.new(mix_w.outputs["Shader"], w_out.inputs["Surface"])

# Hero low-angle monumental framing looking slightly up at the 12 crystal colonnade pillars!
cam_data = bpy.data.cameras.new("Cam")
cam_data.lens = 48.0
cam_ob = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam_ob)
cam_ob.location = (0.0, -9.2, -0.15)
cam_ob.rotation_euler = (math.radians(88.0), 0.0, 0.0)
scene.camera = cam_ob

# Dramatic lightning-gold & crimson-sapphire concert lights
for name, loc, rot, energy, col, sz in [
    ("HeroGold",  (4.8, -5.2, 4.5),  (math.radians(52), 0.0, math.radians(38)), 640.0, (1.0, 0.80, 0.42), 4.0),
    ("StormRim",  (-5.0, 2.5, 4.2),  (math.radians(66), 0.0, math.radians(-122)), 480.0, (0.36, 0.58, 1.0), 4.8),
    ("CrimsonLow",(0.0, -3.5, -2.2), (math.radians(110), 0.0, 0.0), 220.0, (1.0, 0.34, 0.22), 4.2),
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

# Polished black marble / obsidian amphitheater floor stage
bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=6.2, depth=0.14, location=(0.0, 0.0, 0.0))
floor_ob = bpy.context.active_object
floor_ob.location = (0.0, 1.5, -1.72)
bpy.ops.object.shade_smooth()
mat_floor = bpy.data.materials.new("MatMarbleFloor")
mat_floor.use_nodes = True
fb = mat_floor.node_tree.nodes["Principled BSDF"]
fb.inputs["Base Color"].default_value = (0.010, 0.010, 0.016, 1.0)
fb.inputs["Metallic"].default_value = 0.22
fb.inputs["Roughness"].default_value = 0.05
fb.inputs["Coat Weight"].default_value = 1.0
fb.inputs["Coat Roughness"].default_value = 0.02
floor_ob.data.materials.append(mat_floor)

# Brushed classical gold material for plinths & Corinthian capitals
mat_gold = bpy.data.materials.new("MatGold")
mat_gold.use_nodes = True
gb = mat_gold.node_tree.nodes["Principled BSDF"]
gb.inputs["Base Color"].default_value = (0.96, 0.72, 0.26, 1.0)
gb.inputs["Metallic"].default_value = 0.96
gb.inputs["Roughness"].default_value = 0.16
gb.inputs["Coat Weight"].default_value = 0.7

# Curved gold stage rim strip beneath the 12 columns
bpy.ops.mesh.primitive_torus_add(major_radius=2.55, minor_radius=0.025, major_segments=96, minor_segments=12, location=(0.0, 0.0, 0.0))
arc_ob = bpy.context.active_object
arc_ob.location = (0.0, 3.40, -1.64)
bpy.ops.object.shade_smooth()
arc_ob.data.materials.append(mat_gold)

# Build 12 classical crystal-and-gold chime columns!
pillar_bsdfs = []
pillar_cols = []
for k in range(N_PILLARS):
    u = k / (N_PILLARS - 1.0)
    px, py, pz = float(pillar_pos[k, 0]), float(pillar_pos[k, 1]), float(pillar_pos[k, 2])
    hk = float(pillar_h[k])
    z_bot = -1.65
    z_top = z_bot + hk

    # Deep dramatic Fate palette: deep crimson-gold -> molten gold -> blazing electric amber-white!
    col = (
        1.0,
        0.24 + 0.62 * u,
        0.12 + 0.32 * (u ** 1.6),
    )
    pillar_cols.append(col)

    # Fluted 12-sided crystal chime shaft!
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.145, depth=hk, location=(0.0, 0.0, 0.0))
    col_ob = bpy.context.active_object
    col_ob.name = f"Pillar_{k:02d}"
    col_ob.location = (px, py, pz)

    mp = bpy.data.materials.new(f"MatPillar_{k:02d}")
    mp.use_nodes = True
    pb = mp.node_tree.nodes["Principled BSDF"]
    pb.inputs["Base Color"].default_value = (0.88, 0.78, 0.72, 1.0)
    pb.inputs["Roughness"].default_value = 0.07
    pb.inputs["IOR"].default_value = 1.56
    pb.inputs["Transmission Weight"].default_value = 0.76
    pb.inputs["Coat Weight"].default_value = 1.0
    pb.inputs["Emission Color"].default_value = (*col, 1.0)
    pb.inputs["Emission Strength"].default_value = 0.25
    col_ob.data.materials.append(mp)
    pillar_bsdfs.append(pb)

    # Classical brushed-gold plinth base & capital crown!
    for zc, rad, dp in [(z_bot + 0.05, 0.21, 0.10), (z_top - 0.04, 0.20, 0.08)]:
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=rad, depth=dp, location=(0.0, 0.0, 0.0))
        cap = bpy.context.active_object
        cap.location = (px, py, zc)
        cap.data.materials.append(mat_gold)

# Molten-Gold Lightning Striker Orb!
bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=0.18, location=(0.0, 0.0, 0.0))
orb_ob = bpy.context.active_object
orb_ob.name = "FateOrb"
bpy.ops.object.shade_smooth()
mat_orb = bpy.data.materials.new("MatFateOrb")
mat_orb.use_nodes = True
orb_bsdf = mat_orb.node_tree.nodes["Principled BSDF"]
orb_bsdf.inputs["Base Color"].default_value = (1.0, 0.92, 0.65, 1.0)
orb_bsdf.inputs["Emission Color"].default_value = (1.0, 0.80, 0.30, 1.0)
orb_bsdf.inputs["Emission Strength"].default_value = 18.0
orb_ob.data.materials.append(mat_orb)

orb_ld = bpy.data.lights.new("OrbLight", "POINT")
orb_ld.color = (1.0, 0.78, 0.34)
orb_ld.energy = 160.0
orb_ld.shadow_soft_size = 0.20
orb_lo = bpy.data.objects.new("OrbLight", orb_ld)
scene.collection.objects.link(orb_lo)
orb_lo.parent = orb_ob

os.makedirs(OUT_DIR, exist_ok=True)


def update_frame(f):
    pg = pillar_glow[f]
    for k in range(N_PILLARS):
        g = float(pg[k])
        col = pillar_cols[k]
        w = min(0.65, max(0.0, (g - 0.8) * 0.65))
        ec = (col[0] + (1.0 - col[0]) * w, col[1] + (1.0 - col[1]) * w, col[2] + (1.0 - col[2]) * w, 1.0)
        pillar_bsdfs[k].inputs["Emission Color"].default_value = ec
        pillar_bsdfs[k].inputs["Emission Strength"].default_value = 0.22 + 12.0 * g

    op = orb_pos[f]
    og = float(orb_glow[f])
    orb_ob.location = (float(op[0]), float(op[1]), float(op[2]))
    sc = 0.88 + 0.32 * og
    orb_ob.scale = (sc, sc, sc)
    orb_bsdf.inputs["Emission Strength"].default_value = 14.0 * og
    orb_ld.energy = 150.0 * og

    # Subtle dramatic fate impact micro-shake on iconic fermata hits!
    sh = float(cam_shake[f])
    cam_ob.location = (sh * 0.6, -9.2, -0.15 + sh)


for f in FRAME_LIST:
    update_frame(f)
    scene.frame_set(f)
    scene.render.filepath = os.path.join(OUT_DIR, f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"frame {f}", flush=True)
